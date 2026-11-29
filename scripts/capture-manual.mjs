// Capture console screens against simulated data for documentation.
// Capture the actual portal against the unprivileged simulated appliance fixture.
import { chromium } from 'playwright';
import { mkdir, readFile, writeFile } from 'node:fs/promises';

const out = 'docs/assets/screenshots';
const gallery = 'docs/manual/screenshots.md';
const tabs = [
  ['Overview', 'overview', 'Station readiness and summary cards.'],
  ['Performance', 'performance', 'CPU, memory, storage and temperature.'],
  ['Network & power', 'network-power', 'Local network and battery measurements.'],
  ['Radio & system', 'radio-system', 'Passive USB inventory and system health.'],
  ['Time & sync', 'time-sync', 'Clock comparison and manual synchronisation controls.'],
  ['Maintenance', 'maintenance', 'Independent software channels and maintenance jobs.'],
  ['Settings', 'settings', 'Server-defined non-secret configuration form.']
];
const browser = await chromium.launch({headless:true});
try {
  await mkdir(out, {recursive:true});
  const page = await browser.newPage({viewport:{width:1440,height:960}, deviceScaleFactor:1});
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('http://127.0.0.1:8765/', {waitUntil:'domcontentloaded'});
  await page.waitForFunction(() => document.querySelector('#live')?.textContent === 'Live');
  const sections = [];
  for (const [tab, name, caption] of tabs) {
    await page.getByRole('button', {name:tab, exact:true}).click();
    if (tab === 'Settings') {
      await page.getByText('Nominal battery capacity (mAh)', {exact:true}).waitFor();
    }
    await page.screenshot({path:out+'/'+name+'.png', fullPage:true, animations:'disabled'});
    sections.push('## '+tab+'\n\n'+caption+' (simulated appliance.)\n\n!['+caption+'](../assets/screenshots/'+name+'.png)\n');
  }
  if(errors.length) throw new Error(errors.join('; '));
  const intro = (await readFile(gallery,'utf8')).split('<!-- SCREENSHOT_GALLERY -->')[0];
  await writeFile(gallery,intro+'<!-- SCREENSHOT_GALLERY -->\n\n'+sections.join('\n'));
  console.log('Captured '+tabs.length+' actual console views with simulated telemetry.');
} finally {
  await browser.close();
}
