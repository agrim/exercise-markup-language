// Exercise every clip through the real player. Use a local release build.
import {createRequire} from 'node:module';
const require = createRequire(new URL('../integrations/web/package.json', import.meta.url));
const {chromium} = require('playwright');
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  await page.goto(process.argv[2] || 'http://127.0.0.1:8943/exercise-markup-language/');
  await page.waitForSelector('#play:enabled');
  const results = await page.evaluate(async () => {
    const {Atlas} = await import('./mesh.js');
    const read = async (path, binary = false) => {
      const response = await fetch(path);
      if (!response.ok) throw new Error(path);
      return binary ? response.arrayBuffer() : response.json();
    };
    const canvas = document.createElement('canvas');
    canvas.style.cssText = 'width:240px;height:240px';
    document.body.append(canvas);
    const atlas = new Atlas(canvas, await read('model.json'), await read('vertices.bin',true),
      await read('indices.bin',true), await read('equipment.json'));
    const gl = canvas.getContext('webgl2');
    const rows = await read('catalog.json');
    const ids = new Set();
    let samples = 0;
    for (const {id} of rows) {
      const clip = await read('clips/' + id + '.json');
      if (clip.id !== id || ids.has(id)) throw new Error(id);
      ids.add(id);
      atlas.setClip(clip);
      for (const fraction of [0, 0.43, 1]) {
        atlas.time = clip.duration * fraction;
        atlas.draw();
        if (!atlas.frame || gl.isContextLost() || gl.getError() !== gl.NO_ERROR) {
          throw new Error(id + ' at ' + fraction);
        }
        samples++;
      }
    }
    atlas.dispose();
    return {clips:ids.size, samples};
  });
  console.log(results);
} finally {
  await browser.close();
}
