import assert from 'node:assert/strict';
import { chromium, firefox, webkit } from 'playwright';
const engines={chromium,firefox,webkit};
const browser = await engines[process.env.QFT8_BROWSER||'chromium'].launch({headless:true});
try {
  const page = await browser.newPage({viewport:{width:390,height:844}});
  const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.on('dialog',d=>d.accept());
  await page.goto('http://127.0.0.1:8765/');
  await page.locator('#live').filter({hasText:/^Live$/}).waitFor();
  for (const tab of ['Overview','Performance','Network & power','Radio & system','Time & sync','Maintenance','Settings']) {
    await page.getByRole('button',{name:tab,exact:true}).click();
    assert.equal(await page.getByRole('button',{name:tab,exact:true}).getAttribute('aria-pressed'),'true');
  }
  await page.getByText('Nominal battery capacity (mAh)',{exact:true}).waitFor();
  await page.getByRole('button',{name:'Portable',exact:true}).click();
  assert.equal(await page.getByLabel('Backlight timeout (seconds; 0 = always on)').inputValue(),'60');
  assert.equal(await page.getByLabel('Check and install qFT8 updates on home Wi-Fi').isChecked(),false);
  const capacity=page.getByLabel('Nominal battery capacity (mAh)');
  await capacity.fill('1200');
  const saved=page.waitForRequest(req=>req.url().endsWith('/api/action')&&req.method()==='POST');
  await page.getByRole('button',{name:'Save settings',exact:true}).click();
  assert.equal((await saved).postDataJSON().settings.battery_mah,1200);
  await page.getByLabel('Home Wi-Fi profile (next boot)').selectOption('Other');
  const advanced=page.waitForRequest(req=>req.url().endsWith('/api/action')&&req.method()==='POST');
  await page.getByRole('button',{name:'Save installation settings',exact:true}).click();
  assert.equal((await advanced).postDataJSON().settings.HOME_PROFILE,'Other');
  await page.getByRole('button',{name:'Maintenance',exact:true}).click();
  const restart=page.waitForRequest(req=>req.url().endsWith('/api/action')&&req.method()==='POST');
  await page.getByRole('button',{name:'Restart qFT8 bridge',exact:true}).click();
  assert.equal((await restart).postDataJSON().action,'restart-bridge');
  const check=page.waitForRequest(req=>req.url().endsWith('/api/action')&&req.method()==='POST');
  await page.getByRole('button',{name:'Check appliance release',exact:true}).click();
  assert.equal((await check).postDataJSON().action,'scan-appliance');
  await page.getByRole('button',{name:'Time & sync',exact:true}).click();
  await page.getByRole('button',{name:'Measure clock difference',exact:true}).click();
  await page.getByText('Comparison complete.',{exact:false}).waitFor({timeout:15000});
  await page.getByRole('button',{name:'Dark mode',exact:true}).click();
  assert.equal(await page.locator('html').getAttribute('data-theme'),'dark');
  await page.getByRole('link',{name:'User manual',exact:true}).click();
  await page.waitForURL('**/manual/');
  await page.getByRole('heading',{name:'qFT8 Pi Bridge user manual',exact:true}).waitFor();
  await page.getByLabel('Search manual').fill('watchdog');
  await page.locator('#results').getByRole('link',{name:'Power and battery',exact:true}).click();
  await page.getByRole('heading',{name:'Power, battery and hardware health',exact:true}).waitFor();
  await page.getByRole('link',{name:'Back to console',exact:true}).click();
  await page.locator('#live').filter({hasText:/^Live$/}).waitFor();
  assert.deepEqual(errors,[]);
  console.log('PASS: mobile browser, seven tabs, schema-driven settings, maintenance request, clock comparison, theme');
} finally {
  await browser.close();
}
