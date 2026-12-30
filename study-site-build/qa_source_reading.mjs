import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const tasks = [
  ['2026-12-18', 'lab02'], ['2026-12-20', 'lab04'], ['2026-12-21', 'lab05'],
  ['2026-12-25', 'lab07'], ['2026-12-26', 'lab08'], ['2026-12-28', 'lab11'],
  ['2026-12-31', 'lab12'], ['2027-01-01', 'lab13'],
];
const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + 'source-reading.html', 1300);
  const info = await c.cdp.eval(`(() => ({
    title: document.title,
    coreGroups: document.querySelectorAll('.source-group:not(.source-extra)').length,
    extras: document.querySelectorAll('.source-group.source-extra').length,
    files: document.querySelectorAll('.source-file').length,
    lineItems: document.querySelectorAll('.source-lines li').length,
    deepSections: document.querySelectorAll('.deep-section').length,
    snippets: document.querySelectorAll('.sr-snippet').length,
    tables: document.querySelectorAll('.sr-param-table').length,
    quickDetails: document.querySelectorAll('.source-quick-details').length,
    lineLinks: [...document.querySelectorAll('.source-lines a.source-line')].map(a => a.getAttribute('href')),
    toc: [...document.querySelectorAll('.source-toc-item')].map(a => a.getAttribute('href')),
    topSource: !!document.querySelector('.daily-nav a[attr]'), // placeholder, never used
    topGuide: !!document.querySelector('.daily-nav a[href="source-reading.html"]'),
    textLength: document.querySelector('.source-main')?.innerText.length || 0,
    hasSourceRepo: [...document.querySelectorAll('a')].some(a => a.href === 'https://github.com/syc13901-cyber/network-attack-and-defense'),
    hasLab13Link: [...document.querySelectorAll('.source-lines a.source-line')].some(a => a.href.includes('lab13-dns-spoofing/code/attack.c#L90-L106')),
  }))()`);
  console.log('source reading page:', JSON.stringify({title: info.title, coreGroups: info.coreGroups, extras: info.extras, files: info.files, lineItems: info.lineItems, deepSections: info.deepSections, snippets: info.snippets, tables: info.tables, toc: info.toc, textLength: info.textLength, hasSourceRepo: info.hasSourceRepo, hasLab13Link: info.hasLab13Link}));
  check('guide has 6 core task groups plus 2 related groups', info.coreGroups === 6 && info.extras === 2);
  check('guide has line guides for every source file', info.files >= 18 && info.lineItems >= 45, JSON.stringify({files:info.files, lineItems:info.lineItems}));
  check('guide has deep syntax/parameter explanation for every group', info.deepSections === 8 && info.snippets >= 35 && info.tables >= 30, JSON.stringify({deep:info.deepSections,snippets:info.snippets,tables:info.tables}));
  check('quick line links are folded behind details blocks', info.quickDetails === 8);
  check('guide is a real detailed explanation, not a link list', info.textLength > 50000, String(info.textLength));
  check('TOC covers every core group', ['lab02','lab04','lab07','lab08','lab12','lab13'].every(id => info.toc.includes('#'+id)), JSON.stringify(info.toc));
  check('all line links are direct GitHub line anchors', info.lineLinks.length === info.lineItems && info.lineLinks.every(h => h.includes('/blob/main/') && /#L\d+(-L\d+)?$/.test(h)));
  check('guide includes newly hosted lab13 source links', info.hasLab13Link);
  check('guide links the source repository', info.hasSourceRepo);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_source_reading.png');

  // All schedule links to guide anchors must point at actual sections.
  const ids = await c.cdp.eval(`[...document.querySelectorAll('.source-group[id]')].map(x=>x.id)`);
  for (const [date, anchor] of tasks) {
    await c.cdp.navigate(BASE + '?date=' + date, 1200);
    const got = await c.cdp.eval(`(() => ({
      day: document.getElementById('daySelect')?.selectedOptions?.[0]?.textContent || '',
      guideLinks: [...document.querySelectorAll('a[href^="source-reading.html"]')].filter(a=>a.hash).map(a=>a.getAttribute('href')),
      dateLink: document.getElementById('navSourceReading')?.getAttribute('href') || ''
    }))()`);
    check(date + ' has guide anchor #' + anchor + ' in the task list', got.guideLinks.some(h => h.endsWith('#' + anchor)), JSON.stringify(got.guideLinks.slice(0,3)));
    check(date + ' task guide links keep the selected date', got.guideLinks.length > 0 && got.guideLinks.every(h => h.includes('date=' + date)));
    check(date + ' schedule anchor #' + anchor + ' exists on guide page', ids.includes(anchor));
    check(date + ' topbar guide link carries selected date', got.dateLink === 'source-reading.html?date=' + date, got.dateLink);
  }

  // Guide page should keep selected date for the task window and back links.
  await c.cdp.navigate(BASE + 'source-reading.html?date=2026-12-25', 1300);
  const dated = await c.cdp.eval(`({taskTitle: document.querySelector('.tn-head-title')?.textContent || '', back: document.getElementById('sourceBackToPlan')?.getAttribute('href') || '', brand: document.getElementById('sourceBrand')?.getAttribute('href') || '', lib: [...document.querySelectorAll('.daily-nav a')].find(a=>a.getAttribute('href')?.startsWith('library.html'))?.getAttribute('href') || ''})`);
  check('guide keeps the selected date in task window and back links', dated.taskTitle.startsWith('当日任务 Day 09') && dated.back.includes('date=2026-12-25') && dated.brand.includes('date=2026-12-25') && dated.lib.includes('date=2026-12-25'), JSON.stringify(dated));
  await c.cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await c.cdp.navigate(BASE + 'source-reading.html?date=2026-12-25', 1200);
  const mob = await c.cdp.eval(`({innerWidth: window.innerWidth, scrollWidth: document.documentElement.scrollWidth, core: document.querySelectorAll('.source-group:not(.source-extra)').length})`);
  check('guide has no horizontal overflow on mobile', mob.innerWidth === 390 && mob.scrollWidth <= 391 && mob.core === 6, JSON.stringify(mob));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_source_reading_mobile.png');
  await c.cdp.send('Emulation.clearDeviceMetricsOverride').catch(()=>{});

  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {} await fs.rm(c.profile, {recursive:true,force:true}).catch(()=>{}); }
