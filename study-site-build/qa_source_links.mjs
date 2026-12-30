import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const cases = [
  { date: '2026-12-18', files: ['01-S.py', '02-F.py'], day: 'Day 02' },
  { date: '2026-12-25', files: ['exploit_L1.py', 'exploit_L2.py'], day: 'Day 09' },
  { date: '2026-12-31', files: ['synflood.py', 'rst.py', 'hijack.py', 'reverseshell.py'], day: 'Day 15' },
];
const c = await launchChrome({ width: 1500, height: 1050 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  for (const kase of cases) {
    await c.cdp.navigate(BASE + '?date=' + kase.date, 1300);
    const info = await c.cdp.eval(`(() => ({
      day: document.getElementById('daySelect')?.selectedOptions?.[0]?.textContent || '',
      links: [...document.querySelectorAll('a[href*="network-attack-and-defense/blob/main"]')].map(a => ({text:a.textContent.trim(), href:a.getAttribute('href'), target:a.getAttribute('target') || '', rel:a.getAttribute('rel') || ''})),
    }))()`);
    console.log(kase.date, JSON.stringify({day: info.day, links: info.links.map(l=>({text:l.text,href:l.href.split('/').slice(-3).join('/')}))}));
    check(kase.date + ' renders the expected day', info.day.includes(kase.day), info.day);
    const byText = new Map(info.links.map(l => [l.text, l.href]));
    for (const f of kase.files) {
      const href = byText.get(f) || '';
      check(kase.date + ' has clickable source link ' + f, href.startsWith('https://github.com/syc13901-cyber/network-attack-and-defense/blob/main/') && href.endsWith('/' + f), href);
    }
    check(kase.date + ' links open in a new tab', info.links.filter(l => kase.files.includes(l.text)).every(l => l.target === '_blank' && l.rel.includes('noopener')));
    if (kase.date === '2026-12-18') {
      // Make sure the Friday task line itself now contains the links.
      const taskHasLinks = await c.cdp.eval(`(() => {
        const nodes=[...document.querySelectorAll('li')].filter(li=>li.textContent.includes('关键行') && li.textContent.includes('01-S.py') && li.textContent.includes('02-F.py'));
        return nodes.some(li=>[...li.querySelectorAll('a')].length>=2);
      })()`);
      check('Friday task line itself contains the two file links', taskHasLinks === true);
      await c.cdp.eval(`document.querySelector('a[href*="01-S.py"]')?.scrollIntoView({block:'center'})`);
      await delay(350);
      await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_source_links.png');
    }
  }
  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {} await fs.rm(c.profile, {recursive:true,force:true}).catch(()=>{}); }
