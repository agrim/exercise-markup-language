import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {test} from 'node:test';
import {deflateSync} from 'node:zlib';
import {enableBodyShapes, readSurface} from './surface.js';

const digest = bytes => createHash('sha256').update(new Uint8Array(bytes)).digest('hex');

function fixture(t, beforeDownload) {
  // Two material copies of one vertex, one protected vertex and one masked slot.
  const model = {correctiveFormat:1, vertexCount:4, indexCount:6};
  const vertices = new ArrayBuffer(4 * 88);
  const base = new Float32Array(vertices, 0, 40);
  for (const start of [0,10,20,30]) base.set([0,0,0,0,0,1,2,3,4,5], start);
  base[10] = base[30] = base[21] = 1;
  new Uint8Array(vertices,160).fill(37);
  const indices = new Uint32Array([0,1,2,0,3,2]).buffer;
  const mask = deflateSync(new Uint16Array([65535,0]));
  const data = new Uint8Array(20 + mask.byteLength);
  new Uint16Array(data.buffer, 0, 4).set([0,1,2,1]);
  new Int16Array(data.buffer, 8, 6).set([0,0,30000,20000,5000,6000]);
  data.set(mask,20);
  const info = {...model, format:1, slotCount:2, ranges:[[20,mask.byteLength]], keys:{known:0},
    vertexSHA256:digest(vertices), indexSHA256:digest(indices), dataSHA256:digest(data)};
  let downloads = 0;
  t.mock.method(globalThis, 'fetch', async path => {
    if (path === 'assets/surface.json') return Response.json(info);
    assert.equal(path, 'assets/surface.bin');
    downloads++;
    await beforeDownload?.();
    return new Response(data);
  });
  return {vertices, indices, info, data, base, downloads:() => downloads,
    open:() => readSurface('assets/',model,vertices,indices), model};
}

test('both V5 endpoints respect welded and fixed vertices, packed normals and immutable V4 bytes', async t => {
  const f = fixture(t);
  const surface = await f.open();
  assert.equal(surface.has('toString'), false);
  assert.equal(surface.has(undefined), false);
  await assert.rejects(surface.bind('other','narrow'), /Unknown surface/);
  await assert.rejects(surface.bind('known','constructor'), /Unknown surface/);
  const original = await surface.bind('known','standard');
  assert.equal(original.byteLength,160);
  assert.equal(f.downloads(),0);
  for (const [shape, direction] of [['narrow',-1],['broad',1]]) {
    const bind = await surface.bind('known',shape);
    assert.equal(bind.byteLength,160);
    assert.deepEqual(bind.slice(0,10), f.base.slice(0,10));
    assert.deepEqual(bind.slice(10,20), bind.slice(30,40));
    assert.deepEqual(bind.slice(20,23), f.base.slice(20,23));
    assert.ok(Math.abs(bind[12] - direction * .045) < 1e-7);
    assert.ok(direction * bind[13] < 0);
    assert.ok(Math.abs(Math.hypot(...bind.slice(13,16)) - 1) < 1e-6);
    for (const i of [6,16,26,36]) assert.deepEqual(bind.slice(i,i+4), f.base.slice(i,i+4));
  }
  assert.equal(f.downloads(),1);
  assert.equal(digest(f.vertices),f.info.vertexSHA256);
});

test('mismatched or malformed assets cannot be applied', async t => {
  const f = fixture(t);
  f.data[0] ^= 1;
  await assert.rejects((await f.open()).bind('known','broad'), /checksum/);
  f.data[0] ^= 1;
  f.info.ranges[0][0]++;
  await assert.rejects((await f.open()).bind('known','broad'), /range/);
  f.base[0]++;
  await assert.rejects(f.open(), /checksum/);
});

test('late shape loads never leak into an edited motion and preference returns on a verified clip', async t => {
  let release;
  const pending = new Promise(resolve => { release = resolve; });
  const f = fixture(t, () => pending);
  const attributes = new Set();
  const select = {setAttribute:name => attributes.add(name), removeAttribute:name => attributes.delete(name)};
  const status = {};
  const panel = {hidden:true, querySelector:selector => selector === 'select' ? select : status};
  const uploads = [];
  const clip = {surfaceKey:'known'};
  const atlas = {model:f.model, clip, replaceBind:bytes => uploads.push(bytes), draw() {}};
  enableBodyShapes(atlas,panel,'assets/',f.vertices,f.indices);
  await atlas.surface.select(clip);
  assert.equal(select.value,'standard');
  select.value = 'broad';
  const loading = select.onchange();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(f.downloads(),1);
  assert(attributes.has('aria-busy'));
  await atlas.surface.select({});
  release();
  await loading;
  assert(panel.hidden);
  assert.equal(uploads.length,0);
  assert(!attributes.has('aria-busy'));
  await atlas.surface.select(clip);
  assert(!panel.hidden);
  assert.equal(select.value,'broad');
  assert.equal(uploads.length,1);
  await atlas.surface.select({surfaceKey:'edited'});
  assert(panel.hidden);
  assert.deepEqual(uploads.at(-1),new Uint8Array(f.vertices,0,160));
  atlas.surface.dispose();
  assert.equal(select.onchange,null);
});
