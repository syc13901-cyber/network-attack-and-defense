import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const c = await launchChrome({ width: 1600, height: 1300 });
try {
  await c.cdp.navigate('http://127.0.0.1:8777/library.html', 1600);
  await c.cdp.eval(`document.getElementById('schedule').scrollIntoView({block:'start'})`);
  await delay(500);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_library_schedule_trim2.png');
  console.log(await c.cdp.eval(`JSON.stringify({top:document.getElementById('schedule').getBoundingClientRect().top, text:document.querySelector('#schedule h2').textContent})`));
} finally { await c.cdp.close(); await delay(200); try{c.proc.kill();}catch{} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
