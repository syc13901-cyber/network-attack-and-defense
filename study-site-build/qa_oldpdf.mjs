import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const c = await launchChrome({ width: 1400, height: 950 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + 'viewer.html?old=ch1-1&date=2026-12-22', 1600);
  for (let i = 0; i < 60; i++) {
    if (await c.cdp.eval(`!!document.querySelector('.textLayer span')`)) break;
    await delay(250);
  }
  const r = await c.cdp.eval(`({title:document.title, spans:document.querySelectorAll('.textLayer span').length, pages:document.getElementById('pdfPageCount')?.textContent, err:document.querySelector('.viewer-error')?.innerText || '', key:document.querySelector('.textLayer')?.getAttribute('data-note-key')})`);
  console.log(JSON.stringify(r));
  console.log('exceptions', JSON.stringify(exceptions.slice(0,4)));
  if (r.spans <= 0 || r.err || exceptions.length) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
