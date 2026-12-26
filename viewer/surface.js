// A V5 layer is optional. Keep the 40-byte V4 bind records and all corrective
// data immutable, even across rapid changes of clip or body shape.
const factors = {narrow: -1.5, standard: 0, broad: 1.5};

async function verify(bytes, expected) {
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  if (Array.from(digest, b => b.toString(16).padStart(2, '0')).join('') !== expected)
    throw new Error('Body surface checksum mismatch');
}

export async function readSurface(root, model, vertices, indices) {
  const response = await fetch(root + 'surface.json');
  if (!response.ok) throw new Error('Missing surface index');
  const info = await response.json();
  if (model.correctiveFormat !== 1 || info.format !== 1 || !Array.isArray(info.ranges) ||
      !info.ranges.length || !info.keys || info.vertexCount !== model.vertexCount ||
      info.indexCount !== model.indexCount || !Number.isInteger(info.slotCount) ||
      info.slotCount < 1 || info.slotCount > 65535 || indices.byteLength !== 4 * info.indexCount ||
      vertices.byteLength !== 88 * info.vertexCount) throw new Error('Incompatible surface');
  await Promise.all([verify(vertices, info.vertexSHA256), verify(indices, info.indexSHA256)]);

  async function load() {
    const response = await fetch(root + 'surface.bin');
    if (!response.ok) throw new Error('Missing shape data');
    const data = await response.arrayBuffer();
    await verify(data, info.dataSHA256);
    let end = 2 * info.vertexCount + 6 * info.slotCount;
    for (const [start, length] of info.ranges) {
      if (start !== end || !Number.isSafeInteger(length) || length < 1)
        throw new Error('Invalid mask range');
      end += length;
    }
    if (end !== data.byteLength) throw new Error('Incomplete body surface');
    const slots = new Uint16Array(data, 0, info.vertexCount);
    const mode = new Int16Array(data, 2 * info.vertexCount, info.slotCount * 3);
    if (slots.some(slot => slot > info.slotCount)) throw new Error('Invalid vertex slot');
    return {data, slots, mode};
  }

  let payload;
  const has = key => typeof key === 'string' && Object.hasOwn(info.keys, key) &&
    Number.isInteger(info.keys[key]) && info.keys[key] >= 0 && info.keys[key] < info.ranges.length;
  return {
    has,
    async bind(key, shape) {
      if (!has(key) || !Object.hasOwn(factors, shape)) throw new Error('Unknown surface');
      if (shape === 'standard') return new Uint8Array(vertices, 0, info.vertexCount * 40);
      // Defer the binary download until an alternate shape is actually used.
      const {data, slots, mode} = await (payload ??= load());
      const [offset, length] = info.ranges[info.keys[key]];
      const blob = new Blob([new Uint8Array(data, offset, length)]);
      const stream = blob.stream().pipeThrough(new DecompressionStream('deflate'));
      const bytes = await new Response(stream).arrayBuffer();
      if (bytes.byteLength !== info.slotCount * 2) throw new Error('Invalid contact mask');
      return deformedBind(vertices, new Uint32Array(indices), slots, mode,
                          new Uint16Array(bytes), factors[shape]);
    },
  };
}

export function deformedBind(vertices, faces, slots, mode, mask, factor) {
  const original = new Float32Array(vertices, 0, slots.length * 10);
  const bind = new Float32Array(vertices.slice(0, slots.length * 40));
  const before = new Float64Array((mask.length + 1) * 3);
  const after = new Float64Array(before.length);
  for (let i = 0; i < slots.length; ++i) {
    const slot = slots[i] - 1;
    if (slot < 0) continue;
    const weight = Math.fround(mask[slot] * factor * 1e-6 / 65535);
    for (let j = 0; j < 3; ++j)
      bind[i*10+j] += Math.fround(mode[3*slot+j] * weight);
  }
  function accumulate(buffer, areas, a, b, c) {
    const i = 10*a, j = 10*b, k = 10*c;
    const x = buffer[j]-buffer[i], y = buffer[j+1]-buffer[i+1], z = buffer[j+2]-buffer[i+2];
    const u = buffer[k]-buffer[i], v = buffer[k+1]-buffer[i+1], w = buffer[k+2]-buffer[i+2];
    const nx = y*w-z*v, ny = z*u-x*w, nz = x*v-y*u;
    for (const vertex of [a,b,c]) {
      const n = 3 * slots[vertex];
      areas[n] += nx; areas[n+1] += ny; areas[n+2] += nz;
    }
  }
  for (let i = 0; i < faces.length; i += 3) {
    const a = faces[i], b = faces[i+1], c = faces[i+2];
    if (!(slots[a] | slots[b] | slots[c])) continue;
    accumulate(original, before, a, b, c);
    accumulate(bind, after, a, b, c);
  }
  for (let i = 0; i < slots.length; ++i) {
    if (!slots[i]) continue;
    const s = 3 * slots[i], n = 10*i+3;
    const a = Math.hypot(before[s], before[s+1], before[s+2]);
    const b = Math.hypot(after[s], after[s+1], after[s+2]);
    if (a <= 1e-11 || b <= 1e-11) continue;
    const x = original[n] + (after[s]/b - before[s]/a);
    const y = original[n+1] + (after[s+1]/b - before[s+1]/a);
    const z = original[n+2] + (after[s+2]/b - before[s+2]/a);
    const norm = Math.hypot(x,y,z);
    if (norm > 1e-6) {
      bind[n] = x/norm; bind[n+1] = y/norm; bind[n+2] = z/norm;
    }
  }
  return bind;
}

export function enableBodyShapes(atlas, panel, root, vertices, indices) {
  if (atlas.model.correctiveFormat !== 1 || !globalThis.crypto?.subtle ||
      !globalThis.DecompressionStream) return;
  const select = panel.querySelector('select');
  const status = panel.querySelector('[role=status]');
  let generation = 0, preferred = 'standard', current = 'standard', archive;
  const restore = () => {
    if (current !== 'standard') {
      atlas.replaceBind(new Uint8Array(vertices, 0, atlas.model.vertexCount * 40));
      current = 'standard';
    }
  };
  async function update(clip, changedClip) {
    const request = ++generation;
    if (changedClip) {
      restore();
      panel.hidden = true;
    }
    status.textContent = '';
    try {
      if (!clip.surfaceKey) return;
      // A retry has to fetch the index again. Mark it busy before the first
      // await, including when the user has already opened this control.
      select.setAttribute('aria-busy', 'true');
      const surface = await (archive ??= readSurface(root, atlas.model, vertices, indices));
      if (request !== generation || !surface.has(clip.surfaceKey)) return;
      panel.hidden = false;
      select.value = preferred;
      if (preferred !== current) {
        const bind = await surface.bind(clip.surfaceKey, preferred);
        if (request !== generation) return;
        atlas.replaceBind(bind);
        current = preferred;
        atlas.draw();
      }
    } catch {
      if (request !== generation) return;
      restore();
      archive = null;
      select.value = preferred = 'standard';
      panel.hidden = false;
      status.textContent = 'Using the standard body. Shape data could not load.';
      atlas.draw();
    } finally {
      if (request === generation) select.removeAttribute('aria-busy');
    }
  }
  select.onchange = () => {
    preferred = select.value;
    return update(atlas.clip, false);
  };
  atlas.surface = {
    select: clip => update(clip, true),
    dispose() { ++generation; select.onchange = null; archive = null; },
  };
}
