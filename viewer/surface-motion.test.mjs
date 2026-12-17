import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFile} from 'node:fs/promises';
import {runInNewContext} from 'node:vm';

const source = await readFile(new URL('./mesh.js', import.meta.url), 'utf8');
const motion = runInNewContext(source.slice(0, source.indexOf('const common =')) + '\nsurfaceMotion');
const model = JSON.parse(await readFile(new URL('../anatomy/model.json', import.meta.url), 'utf8'));
const pose = Object.fromEntries(model.joints.map(j => [j.name, j.position]));

test('held poses breathe independently of frame rate and loop without a seam', () => {
  const start = motion(pose, 0, 12), end = motion(pose, 12, 12);
  const exhale = motion(pose, 2, 12);
  assert.deepEqual(start.left, exhale.left);
  for(let i=0; i<2; i++){
    assert.ok(Math.abs(start.breath[i] - end.breath[i]) < 1e-6);
    assert.ok(start.breath[i] - exhale.breath[i] > .85);
  }
  assert.ok(start.breath[1] > start.breath[0]);
  assert.deepEqual(start, motion(pose, 0, 12));
});

test('elbow flexion changes the corresponding arm in any world orientation', () => {
  const p = {...pose, leftHand:pose.leftUpperArm};
  const turned = Object.fromEntries(Object.entries(p).map(([k,[x,y,z]]) => [k,[x,z,-y]]));
  const bent = motion(p, 0, 3);
  assert.ok(bent.left[0] > .99 && bent.right[0] < .05);
  assert.deepEqual(bent.right, motion(pose, 0, 3).right);
  assert.deepEqual(bent.left, motion(turned, 0, 3).left);
});

test('anterior support redirects breathing into the lateral shape only when prone', () => {
  const prone = Object.fromEntries(Object.entries(pose).map(([k,[x,y,z]]) => [k,[x,-z,y]]));
  const pad = [{body:'chest',surface:'bench'}];
  const free = motion(prone,0,4,true);
  const supported = motion(prone,0,4,true,pad);
  assert.equal(free.supported,0);
  assert.equal(supported.breath[0],0);
  assert.equal(supported.supported,free.breath[0]);
  assert.equal(motion(pose,0,4,true,pad).supported,0);
  assert.ok(supported.breath[1] < free.breath[1]);
  assert.ok(Math.abs(supported.supported-motion(prone,4,4,true,pad).supported)<1e-6);
});

test('sample simulated controls at fractional time, with legacy fallback', () => {
  const track=[[0,.5,1,0,0,0,0,0,0,1],[1,0,0,0,0,0,1,1,0,0]];
  const m=motion(pose,1,4,true,[],track);
  assert.deepEqual([...m.breath],[.25,.375]);
  assert.deepEqual([...m.left],[.75,0,0,0]);
  assert.deepEqual([...m.right],[.25,.25,0,.75]);
  assert.equal(motion(pose,4,4,true,[],track).breath[0],1);
  track[0][0]=NaN;
  assert.deepEqual(motion(pose,1,4,true,[],track),motion(pose,1,4,true));
});
