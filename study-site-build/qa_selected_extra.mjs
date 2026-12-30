import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const c = await launchChrome({ width: 1600, height: 1100 });
try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1300);
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(300);
  const ds = await c.cdp.eval(`({head: document.querySelector('.ds-head-sub')?.textContent, first: document.querySelector('#ds-messages .ds-msg')?.textContent, setup: !document.getElementById('ds-setup').hidden})`);
  check('DeepSeek header/welcome use selected date', ds.head.includes('Day 06') && ds.first.includes('Day 06') && ds.setup, JSON.stringify(ds));
  await c.cdp.eval(`document.getElementById('ds-key-input').value='sk-local-selected'; document.getElementById('ds-key-save').click()`);
  await delay(100);
  await c.cdp.eval(`(() => {
    window.fetch = async (url, opts) => {
      window.__lastDSCall = JSON.parse(opts.body);
      return new Response(JSON.stringify({choices:[{message:{content:'测试回复'}}]}), {status:200, headers:{'Content-Type':'application/json'}});
    };
    document.getElementById('ds-input').value='CSRF 怎么防？';
    document.getElementById('ds-form').requestSubmit();
  })()`);
  await delay(300);
  const call = await c.cdp.eval(`({system: window.__lastDSCall?.messages?.[0]?.content || '', user: window.__lastDSCall?.messages?.[1]?.content || ''})`);
  check('DeepSeek context follows selected day', call.system.includes('CSRF') && call.system.includes('Day 06') && call.user === 'CSRF 怎么防？', call.system.slice(0, 150));
  await c.cdp.eval(`document.getElementById('ds-close-btn').click()`);
  await delay(100);

  // Mobile viewport: date switcher and task list should not overflow.
  await c.cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:task-window-collapsed:v1')`);
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1200);
  const mobile = await c.cdp.eval(`(() => {
    const sw=document.querySelector('.day-switcher').getBoundingClientRect();
    const sel=document.getElementById('daySelect').getBoundingClientRect();
    return {overflow: document.documentElement.scrollWidth, viewport: innerWidth, switcher: {left:sw.left,right:sw.right,top:sw.top,bottom:sw.bottom}, select: {left:sel.left,right:sel.right,width:sel.width,top:sel.top,bottom:sel.bottom}, selectValue: document.getElementById('daySelect').value, taskCollapsed: document.getElementById('today-task-window').classList.contains('is-collapsed')};
  })()`);
  console.log('mobile date-switch:', JSON.stringify(mobile));
  check('mobile date switcher fits and task window defaults collapsed', mobile.overflow <= 390 && mobile.switcher.left >= 0 && mobile.switcher.right <= 390 && mobile.select.right <= 390 && mobile.select.width > 250 && mobile.selectValue === '2026-12-22' && mobile.taskCollapsed, JSON.stringify(mobile));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_mobile_date_switcher.png');
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
