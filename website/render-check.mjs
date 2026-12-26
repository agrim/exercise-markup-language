// Exercise every clip through the real player. Use a local release build.
import {createRequire} from 'node:module';
const require = createRequire(new URL('../integrations/web/package.json', import.meta.url));
const {chromium} = require('playwright');
// Headless Chromium defaults to SwiftShader even on Macs with a Metal GPU.
const browser = await chromium.launch(process.platform === 'darwin'
  ? {args:['--enable-gpu','--use-angle=metal']} : {});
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
    const [model, vertices, indices, kit, rows] = await Promise.all([
      read('model.json'), read('vertices.bin',true), read('indices.bin',true),
      read('equipment.json'), read('catalog.json'),
    ]);
    const atlas = new Atlas(canvas, model, vertices, indices, kit);
    const gl = canvas.getContext('webgl2');
    const detailed = model.correctiveFormat === 1;
    const surface = detailed
      ? await (await import('./surface.js')).readSurface('./', model, vertices, indices) : null;
    const variants = detailed ? ['standard','narrow','broad'] : ['standard'];
    const ids = new Set();
    let samples = 0;
    for (const {id} of rows) {
      const clip = await read('clips/' + id + '.json');
      if (clip.id !== id || ids.has(id)) throw new Error(id);
      ids.add(id);
      atlas.setClip(clip);
      const frames = [0, 0.43, 1].map(fraction => ({fraction, images: []}));
      for (const shape of variants) {
        if (surface) atlas.replaceBind(await surface.bind(clip.surfaceKey, shape));
        for (const {fraction, images} of frames) {
          atlas.time = clip.duration * fraction;
          atlas.draw();
          const image = new Uint8Array(canvas.width * canvas.height * 4);
          gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, image);
          if (!atlas.frame || gl.isContextLost() || gl.getError() !== gl.NO_ERROR ||
              !image.some(v => v !== 0) || images.some(previous => image.every((v,i) => v === previous[i]))) {
            throw new Error(id + ' ' + shape + ' at ' + fraction);
          }
          images.push(image);
          samples++;
        }
      }
    }
    atlas.dispose();
    return {clips:ids.size, variants, samples};
  });
  console.log(results);
} finally {
  await browser.close();
}
