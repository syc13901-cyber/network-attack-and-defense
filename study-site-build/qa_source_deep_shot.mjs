import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const c = await launchChrome({ width: 1500, height: 1100 });
try {
  await c.cdp.navigate(BASE + 'source-reading.html?date=2026-12-18#lab02', 1200);
  await c.cdp.eval(`document.querySelector('.deep-section')?.scrollIntoView({block:'start'})`);
  await delay(250);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_source_deep.png');
  console.log(await c.cdp.eval(`({tables:document.querySelectorAll('.sr-param-table').length,snippets:document.querySelectorAll('.sr-snippet').length, overflow:document.documentElement.scrollWidth-window.innerWidth})`));
} finally { await c.cdp.close(); await delay(150); try{c.proc.kill();}catch{} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
