import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const c = await launchChrome({ width: 1600, height: 1100 });
try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1200);
  const oldEntry = { id:'nb-old-1', source:'summary', key:'2026-12-22', title:'出题老师总结 · Day 06', url:'./?date=2026-12-22#teacherTitle', text:'CSRF 防御：Anti-CSRF Token', start:66, end:89, studyDate:'2026-12-22', page:null, createdAt:'2026-12-20T07:00:00.000Z' };
  await c.cdp.eval(`localStorage.setItem('wlgfjs:notebook:v1', ${JSON.stringify(JSON.stringify([oldEntry]))}); localStorage.removeItem('wlgfjs:highlights:v1'); location.reload()`);
  await delay(1300);
  const r = await c.cdp.eval(`(() => { const h=CSS.highlights.get('study-notes'); return {nb:StudyTools.getNotebook().length,hl:StudyTools.getHighlights().length,hlText:StudyTools.getHighlights()[0]?.text||'',css:h?Array.from(h).map(x=>x.toString()).join('|'):''}; })()`);
  console.log('migration:', JSON.stringify(r));
  check('old combined entries migrate to notebook and highlight lists', r.nb === 1 && r.hl === 1 && r.hlText === oldEntry.text && r.css === oldEntry.text, JSON.stringify(r));
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1200);
  const r2 = await c.cdp.eval(`({nb:StudyTools.getNotebook().length,hl:StudyTools.getHighlights().length})`);
  check('migration runs only once', r2.nb === 1 && r2.hl === 1, JSON.stringify(r2));
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try{c.proc.kill();}catch{} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
