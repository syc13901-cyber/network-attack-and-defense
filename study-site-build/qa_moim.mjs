import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + 'moim.html?date=2026-12-22', 1400);
  let info = await c.cdp.eval(`(() => ({
    title: document.title,
    chapters: document.querySelectorAll('.moim-chapter').length,
    tableRows: document.querySelectorAll('.moim-priority-table tbody tr').length,
    toc: document.querySelectorAll('.moim-toc-item').length,
    hasNav: !!document.querySelector('.daily-nav a[href*="moim.html"]'),
    hasSourceNav: !!document.querySelector('.daily-nav a[href*="network-attack-and-defense"]'),
    taskTitle: document.querySelector('.tn-head-title')?.textContent || '',
    taskDay: !!document.querySelector('#today-task-window'),
    moimNavHref: [...document.querySelectorAll('.daily-nav a')].find(a=>a.getAttribute('href')?.includes('moim.html'))?.getAttribute('href') || '',
    viewerLinks: [...document.querySelectorAll('a[href^="viewer.html?moim=1"]')].map(a=>a.getAttribute('href')),
    hasDates: [...document.querySelectorAll('a[href^="viewer.html?moim=1"]')].every(a=>a.getAttribute('href').includes('date=2026-12-22')),
    hasDownload: !!document.querySelector('a[download][href$=".pdf"]'),
    chapterTitles: [...document.querySelectorAll('.moim-chapter h2')].map(x=>x.textContent),
    summaryLen: document.querySelector('.moim-main')?.innerText.length || 0
  }))()`);
  console.log('moim page:', JSON.stringify({title:info.title,chapters:info.chapters,tableRows:info.tableRows,toc:info.toc,hasNav:info.hasNav,taskTitle:info.taskTitle,taskDay:info.taskDay,viewerLinks:info.viewerLinks.slice(0,2),hasDownload:info.hasDownload,viewerLinkCount:info.viewerLinks.length,hasDates:info.hasDates,summaryLen:info.summaryLen}));
  check('moim guide page has 8 chapters, 8 priority rows, TOC', info.chapters === 8 && info.tableRows === 8 && info.toc === 8);
  check('moim page shows floating task for selected date', info.taskDay && info.taskTitle.startsWith('当日任务 Day 06'));
  check('moim original PDF links keep selected date', info.viewerLinks.length === 9 && info.hasDates && info.viewerLinks.some(h=>h.includes('page=1')) && info.viewerLinks.some(h=>h.includes('page=48')), JSON.stringify(info.viewerLinks.slice(0,3)));
  check('moim page has download link and navigation', info.hasDownload && info.hasNav);
  check('moim page topbar links to the lab source repository', info.hasSourceNav);
  check('moim guide contains substantially more than a bare PDF link', info.summaryLen > 4000, String(info.summaryLen));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_moim_page.png');

  const firstLink = info.viewerLinks[0];
  await c.cdp.navigate(new URL(firstLink, BASE).href, 1800);
  for (let i=0;i<60;i++){ if(await c.cdp.eval(`!!document.querySelector('.textLayer span')`)) break; await delay(250); }
  let pdf = await c.cdp.eval(`(() => ({title:document.title, pages:document.getElementById('pdfPageCount')?.textContent, page:document.getElementById('pdfPageInput')?.value, spans:document.querySelectorAll('.textLayer span').length, text:document.querySelector('.textLayer')?.textContent.slice(0,120)||'', noteKey:document.querySelector('.textLayer')?.getAttribute('data-note-key'), noteUrl:document.querySelector('.textLayer')?.getAttribute('data-note-url'), err:document.querySelector('.viewer-error')?.innerText||''}))()`);
  console.log('moim PDF:', JSON.stringify(pdf));
  check('moim PDF opens in PDF.js with 57 pages', pdf.pages === '57' && pdf.page === '1' && pdf.spans > 10 && !pdf.err && pdf.title.includes('moim 网络攻防复习提纲'));
  check('moim PDF text layer has page-1 study content', pdf.text.includes('网络攻击技术') || pdf.text.includes('攻击分类'), pdf.text.slice(0,60));
  check('moim PDF notebook attributes carry moim URL', pdf.noteKey === 'moim-1' && pdf.noteUrl === 'viewer.html?moim=1&page=1&date=2026-12-22', JSON.stringify({key:pdf.noteKey,url:pdf.noteUrl}));

  // Jump to chapter 7 page and verify new content is searchable/visible.
  await c.cdp.navigate(BASE + 'viewer.html?moim=1&page=46&date=2026-12-22', 1800);
  for (let i=0;i<60;i++){ if(await c.cdp.eval(`!!document.querySelector('.textLayer span')`)) break; await delay(250); }
  const p46 = await c.cdp.eval(`({page:document.getElementById('pdfPageInput')?.value, text:document.querySelector('.textLayer')?.textContent.slice(0,220)||'', key:document.querySelector('.textLayer')?.getAttribute('data-note-key')})`);
  console.log('moim page 46:', JSON.stringify(p46).slice(0,500));
  check('moim chapter 7 starts at PDF page 46', p46.page === '46' && p46.key === 'moim-46' && /熔断|幽灵|缓存/.test(p46.text), p46.text.slice(0,80));

  // Entry point on the daily page should carry the selected date.
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1200);
  const navHref = await c.cdp.eval(`document.getElementById('navMoim')?.getAttribute('href') || ''`);
  check('daily page moim nav link carries the selected date', navHref === 'moim.html?date=2026-12-22', navHref);
  const sourceNav = await c.cdp.eval(`document.querySelector('.daily-nav a[href*="network-attack-and-defense"]')?.href || ''`);
  check('daily page links to the lab source repository', sourceNav === 'https://github.com/syc13901-cyber/network-attack-and-defense', sourceNav);
  const libraryNav = await c.cdp.eval(`fetch('library.html').then(r=>r.text()).then(t=>({moim:t.includes('href="moim.html"'),source:t.includes('github.com/syc13901-cyber/network-attack-and-defense')}))`);
  check('library page links to moim guide and source code', libraryNav.moim === true && libraryNav.source === true, JSON.stringify(libraryNav));

  // Mobile layout check.
  await c.cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await c.cdp.navigate(BASE + 'moim.html?date=2026-12-22', 1300);
  const mob = await c.cdp.eval(`({innerWidth:window.innerWidth, scrollWidth:document.documentElement.scrollWidth, chapters:document.querySelectorAll('.moim-chapter').length, tocCols:getComputedStyle(document.querySelector('.moim-toc')).gridTemplateColumns})`);
  check('moim guide has no horizontal overflow on mobile', mob.chapters === 8 && mob.scrollWidth <= mob.innerWidth + 1, JSON.stringify(mob));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_moim_mobile.png');
  await c.cdp.send('Emulation.clearDeviceMetricsOverride').catch(()=>{});

  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {} await fs.rm(c.profile, {recursive:true,force:true}).catch(()=>{}); }
