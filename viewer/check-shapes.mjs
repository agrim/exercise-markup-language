// Run against 3D-HEM's V5 local preview. Only loopback hosts accept local recipes.
import {createRequire} from 'node:module';
import assert from 'node:assert/strict';
const require = createRequire(new URL('../integrations/web/package.json', import.meta.url));
const {chromium, webkit} = require('playwright');
const address = new URL(process.argv[2] || 'http://127.0.0.1:8766/');
assert(['127.0.0.1','localhost','[::1]'].includes(address.hostname));
address.searchParams.set('id', 'goblet-squat');

for (const engine of [chromium, webkit]) {
  const browser = await engine.launch();
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.goto(address.href);
    const select = page.locator('#body-shape');
    const ready = page.locator('#body-shape:not([aria-busy])');
    const input = page.locator('#fields [name=depth]');
    await ready.waitFor();
    const depth = await input.inputValue();
    const frame = () => page.locator('#anatomy').evaluate(canvas => canvas.toDataURL());
    const base = await frame();
    async function apply(value) {
      await input.fill(value);
      const response = page.waitForResponse(r => r.url().endsWith('/api/parameters'));
      await page.click('#params button');
      assert((await response).ok());
      if (value !== depth) await select.waitFor({state:'hidden'});
      else await ready.waitFor();
    }
    // Squat depth changes the camera fit. Compare the same edit from both
    // starting shapes to prove the renderer reverted to the original bind.
    await apply('0.65');
    const edited = await frame();
    await apply(depth);
    assert(base === await frame(), 'restored Standard');
    await select.selectOption('broad');
    await ready.waitFor();
    const broad = await frame();
    assert(base !== broad);
    await apply('0.65');
    assert(edited === await frame(), 'identical changed depth from Standard or Broad');
    await apply(depth);
    assert.equal(await select.inputValue(), 'broad');
    assert(broad === await frame(), 'restored Broad');
    // Download failures leave a playable display and the user can retry.
    await page.route('**/anatomy/surface.bin', route => route.fulfill({status:503}), {times:1});
    await page.reload();
    await ready.waitFor();
    await select.selectOption('narrow');
    await page.getByText('Using the standard body.', {exact:false}).waitFor();
    assert.equal(await select.inputValue(), 'standard');
    assert(base === await frame(), 'standard fallback after missing download');
    await select.selectOption('narrow');
    await ready.waitFor();
    assert.equal(await select.inputValue(), 'narrow');
    assert(base !== await frame());
    assert.deepEqual(errors, []);
    console.log(engine.name(), 'verified edits, restoration and retry');
  } finally {
    await browser.close();
  }
}
