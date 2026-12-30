import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1800);
  await delay(900);
  console.log('report style:', JSON.stringify(await c.cdp.eval(`(() => { const d=document.querySelector('.report-doc'); const h=document.querySelector('.report-head h1'); const cs=d?getComputedStyle(d):null; return {bg: d?getComputedStyle(d).backgroundColor:null, color:cs?cs.color:null, font:cs?cs.fontSize:null, h1:h?h.textContent:null, h1size:h?getComputedStyle(h).fontSize:null, hint:document.querySelector('.viewer-hint')?.textContent, fab:!!document.getElementById('notebook-fab'), scrollable:document.getElementById('viewerMain').scrollHeight > document.getElementById('viewerMain').clientHeight}; })()`)));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_report_inline.png');

  await c.cdp.navigate(BASE + 'library.html', 1800);
  console.log('library:', JSON.stringify(await c.cdp.eval(`({title:document.title, fab:!!document.getElementById('notebook-fab'), tools:!!window.StudyTools, marked:!!window.marked, purify:!!window.DOMPurify, hasSchedule:!!document.getElementById('schedule')})`)));
  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
