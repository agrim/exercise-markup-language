// Run from the EML checkout after installing integrations/web dev dependencies.
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require = createRequire(new URL('../integrations/web/package.json', import.meta.url));
const {chromium, webkit} = require('playwright');
const base = process.argv[2] || 'http://127.0.0.1:8943';
for (const engine of [chromium, webkit]) {
  const browser = await engine.launch();
  try {
    for (const [name,count] of [['exercise-markup-language',716],['3d-human-exercise-model',717]]) {
      const page = await browser.newPage({viewport:{width:1360,height:870}});
      const errors = [];
      const downloads = [];
      page.on('pageerror', error => errors.push(error.message));
      page.on('request', request => {
        if (request.url().endsWith('/surface.bin')) downloads.push(request.url());
      });
      const root = base + '/' + name + '/';
      await page.goto(root);
      await page.locator('#play:enabled').waitFor({timeout:20000});
      assert.equal(await page.locator('#results a').count(), count);
      assert.equal(await page.evaluate(() => scrollY), 0);
      const shapes = page.locator('#body-shape');
      if (name.startsWith('3d')) {
        await shapes.waitFor();
        assert.equal(await shapes.inputValue(), 'standard');
      } else {
        assert(await shapes.isHidden());
      }
      assert.equal(downloads.length, 0);
      await page.screenshot({path:'out/' + name + '-' + engine.name() + '.png'});
      if (name.startsWith('3d')) {
        const canvas = page.locator('#canvas');
        const before = await canvas.screenshot();
        const time = await page.inputValue('#time');
        for (const shape of ['broad','standard','narrow']) {
          await shapes.selectOption(shape);
          await page.waitForSelector('#body-shape:not([aria-busy])');
          assert.equal(await shapes.inputValue(), shape);
          assert.equal(await page.textContent('#body-control [role=status]'), '');
          assert.equal(await page.inputValue('#time'), time);
          const image = await canvas.screenshot();
          assert.equal(before.equals(image), shape === 'standard');
        }
        assert.equal(downloads.length, 1);
      }
      await page.click('#play');
      await page.waitForFunction(() => document.querySelector('#play').textContent === 'Pause' &&
        Number(document.querySelector('#time').value) > .05);
      await page.click('#steps button:first-child');
      assert.equal(await page.textContent('#play'), 'Play');
      await page.click('[data-camera="side"]');
      if (name.startsWith('3d')) {
        await page.selectOption('#group','biceps');
        assert.match(await page.textContent('#inspect'), /shown in red/);
      } else {
        await page.click('#inspect summary');
        assert.equal(JSON.parse(await page.textContent('#inspect pre')).id, 'goblet-squat');
      }
      await page.check('#linked');
      assert.equal(await page.locator('#results a').count(),697);
      await page.fill('#search','pause squat');
      await page.click('#results a[href="?id=pause-squat"]');
      await page.waitForSelector('#steps button[data-phase="hold"]');
      await page.click('#steps button[data-phase="hold"]');
      assert.equal(await page.textContent('#phase'),'Hold');
      if (name.startsWith('3d')) {
        await page.waitForSelector('#body-shape:not([aria-busy])');
        assert.equal(await shapes.inputValue(), 'narrow');
        assert.equal(downloads.length, 1);
      }
      await page.setViewportSize({width:375,height:812});
      await page.goto(root + '?movekit=357');
      await page.waitForSelector('#play:enabled');
      assert.match(await page.textContent('#title'), /Two-Dumbbell/);
      if (name.startsWith('3d')) {
        await shapes.waitFor();
        assert((await shapes.boundingBox()).height >= 44, 'Body shape needs a full-height touch target');
      }
      await page.screenshot({path:'out/' + name + '-mobile-' + engine.name() + '.png',fullPage:true});
      assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.click('#mobile');
      await page.fill('#search','dead hang');
      await page.click('#results a[href="?id=dead-hang"]');
      await page.waitForSelector('#play:enabled');
      assert.equal(await page.textContent('#title'),'Dead Hang');
      await page.goBack();
      await page.waitForSelector('#play:enabled');
      assert.match(await page.textContent('#title'), /Two-Dumbbell/);
      await page.goto(root + '?movekit=106&slug=dumbbell-goblet-squat');
      await page.waitForSelector('#play:enabled');
      assert.match(await page.textContent('#title'), /Dumbbell Goblet Squat/i);
      await page.goto(root + '?id=studio-lever-hip-flexion');
      await page.waitForSelector('#play:enabled');
      assert.equal(await page.textContent('#title'), 'Lever Hip Flexion');
      assert.equal(await page.locator('#links a').count(), 0);
      await page.goto(root + '?movekit=106&slug=reassigned');
      await page.waitForSelector('text=No linked recipe');
      assert(await page.isDisabled('#play'));
      await page.goto(root + '?movekit=9999');
      await page.waitForSelector('text=No linked recipe');
      assert(await page.isDisabled('#play'));
      assert.deepEqual(errors, []);
      console.log(engine.name(),name,'passed');
      await page.close();
    }
  } finally { await browser.close(); }
}
