import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';

const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const c = await launchChrome({ width: 1600, height: 1100 });
try {
  await c.cdp.navigate(BASE, 1200);
  const vis = await c.cdp.eval(`({text: document.querySelector('.day-article').innerText, onlyDay1: !document.querySelector('.day-article').innerText.includes('第 2 章 信息收集'), hasTodaySummary: document.querySelector('.day-article').innerText.includes('出题老师总结'), hasPpt02: document.querySelector('.day-article').innerText.includes('PPT02')})`);
  check('main renders only today content (not Day 02)', vis.onlyDay1 && vis.hasTodaySummary && !vis.hasPpt02 && vis.text.length > 500, JSON.stringify({onlyDay1:vis.onlyDay1,hasTodaySummary:vis.hasTodaySummary,hasPpt02:vis.hasPpt02,len:vis.text.length}));

  // collapse open -> reload persists -> expand
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:task-window-collapsed:v1')`);
  await c.cdp.navigate(BASE, 800);
  check('desktop task window starts expanded', !(await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed')`)));
  await c.cdp.eval(`document.querySelector('[data-tn-toggle]').click()`);
  await delay(150);
  check('collapse toggle hides task body', await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed') && document.querySelector('.tn-body').offsetParent === null`));
  await c.cdp.navigate(BASE, 800);
  check('collapsed state persists across reload', await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed')`));
  await c.cdp.eval(`document.querySelector('[data-tn-toggle]').click()`);
  await delay(150);

  // library screenshot
  await c.cdp.navigate(BASE + 'library.html', 1800);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_library_final.png');
  console.log('library visited');

  // mobile: default collapsed -> expand -> open chat auto-collapses -> close restores
  await c.cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:task-window-collapsed:v1')`);
  await c.cdp.navigate(BASE, 1000);
  check('mobile default task window collapsed', await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed')`));
  await c.cdp.eval(`document.querySelector('[data-tn-toggle]').click()`);
  await delay(150);
  check('mobile task window expands', !(await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed')`)));
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(300);
  check('mobile chat open auto-collapses task list', await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed') && !document.getElementById('ds-panel').hidden`));
  const mobilePanel = await c.cdp.eval(`(() => { const p=document.getElementById('ds-panel').getBoundingClientRect(); const t=document.querySelector('#today-task-window').getBoundingClientRect(); return {panel:{left:p.left,right:p.right,top:p.top,bottom:p.bottom},task:{top:t.top,bottom:t.bottom},overflow:document.documentElement.scrollWidth}; })()`);
  console.log('mobile chat geometry:', JSON.stringify(mobilePanel));
  check('mobile chat fits viewport and sits below task header', mobilePanel.panel.left >= 0 && mobilePanel.panel.right <= 390 && mobilePanel.panel.top > mobilePanel.task.bottom && mobilePanel.overflow <= 390, JSON.stringify(mobilePanel));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_mobile_chat.png');
  await c.cdp.eval(`document.getElementById('ds-close-btn').click()`);
  await delay(150);
  check('closing chat restores expanded task window', !(await c.cdp.eval(`document.querySelector('#today-task-window').classList.contains('is-collapsed')`)));

  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(300); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
