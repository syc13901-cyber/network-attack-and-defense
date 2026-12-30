import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';

const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, condition, detail = '') {
  if (!condition) failures++;
  console.log((condition ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : ''));
}

const c = await launchChrome({ width: 1600, height: 1100 });

try {
  // ---------- main page ----------
  await c.cdp.navigate(BASE, 1800);
  console.log('title:', await c.cdp.eval('document.title'));
  const main = await c.cdp.eval(`(() => ({
    day: window.DailyWidget && window.DailyWidget.getToday().day.day,
    date: window.DailyWidget && window.DailyWidget.getToday().day.date,
    sections: [...document.querySelectorAll('.day-section h2')].map(h => h.textContent),
    teacherFirst: document.querySelector('.day-section')?.classList.contains('teacher-section'),
    heroTitle: document.querySelector('.today-title')?.textContent,
    taskWindow: !!document.querySelector('#today-task-window'),
    taskCount: document.querySelectorAll('.tn-task').length,
    taskProgress: document.querySelector('[data-tn-progress]')?.textContent,
    ball: !!document.querySelector('#ds-ball'),
    panelHidden: document.querySelector('#ds-panel').hidden,
    setupHidden: document.querySelector('#ds-setup').hidden,
    formHidden: document.querySelector('#ds-form').hidden,
    bodyDays: document.body.dataset.day || null,
    hasOldSidebar: !!document.querySelector('.sidebar'),
    pageHasOldScheduleHeading: [...document.querySelectorAll('h2')].some(h => h.textContent.includes('12.17–1.5')),
    taskStyle: (() => { const e=document.querySelector('#today-task-window'); const s=getComputedStyle(e); return {position:s.position, top:s.top, right:s.right, zIndex:s.zIndex}; })(),
    outerViewerLink: document.querySelector('.rich a[href*="viewer.html"]')?.getAttribute('href'),
  }))()`);
  console.log('main:', JSON.stringify(main));
  check('today is Day 01', main.day === 1 && main.date === '2026-12-17', JSON.stringify({day:main.day,date:main.date}));
  check('section order teacher → PPT → report', main.teacherFirst && main.sections.join('|') === '出题老师总结|需要看的 PPT|需要看的实验报告', main.sections.join('|'));
  check('today task window exists on main', main.taskWindow && main.taskCount > 0);
  check('DeepSeek panel is hidden initially', main.ball && main.panelHidden && main.setupHidden && main.formHidden);
  check('main has no old sidebar/schedule', !main.hasOldSidebar && !main.pageHasOldScheduleHeading);
  check('task window uses fixed position / top right', main.taskStyle.position === 'fixed' && main.taskStyle.zIndex === '1400', JSON.stringify(main.taskStyle));
  check('PPT links point to viewer', !!main.outerViewerLink && main.outerViewerLink.startsWith('viewer.html?pdf='), main.outerViewerLink);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_home_final.png');

  // task checkboxes + persistence across reload and viewer
  await c.cdp.eval(`document.querySelector('.tn-task input[type=checkbox]').click()`);
  await delay(200);
  const afterTask = await c.cdp.eval(`({progress: document.querySelector('[data-tn-progress]').textContent, count: document.querySelector('[data-tn-count]').textContent, stored: JSON.parse(localStorage.getItem('wlgfjs:task-progress:v1'))})`);
  console.log('after check:', JSON.stringify(afterTask));
  check('task checkbox updates progress and localStorage', afterTask.progress === '1 / 6' && afterTask.count === '1/6' && Object.keys(afterTask.stored).length === 1);
  await c.cdp.navigate(BASE, 1300);
  const persisted = await c.cdp.eval(`({checked: document.querySelector('.tn-task input[type=checkbox]').checked, progress: document.querySelector('[data-tn-progress]').textContent})`);
  check('task progress survives reload', persisted.checked && persisted.progress === '1 / 6', JSON.stringify(persisted));

  // ---------- DeepSeek widget interactions ----------
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(400);
  const ds = await c.cdp.eval(`({panel: !document.getElementById('ds-panel').hidden, setup: !document.getElementById('ds-setup').hidden, form: !document.getElementById('ds-form').hidden, messages: document.getElementById('ds-messages').innerText})`);
  console.log('ds opened:', JSON.stringify(ds));
  check('ball opens chat panel without key', ds.panel && ds.setup && !ds.form);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_deepseek_setup.png');
  await c.cdp.eval(`(() => { const i=document.getElementById('ds-key-input'); i.value='sk-local-test-key'; document.getElementById('ds-key-save').click(); })()`);
  await delay(200);
  const keySaved = await c.cdp.eval(`({key: localStorage.getItem('wlgfjs:deepseek-api-key:v1'), setup: !document.getElementById('ds-setup').hidden, form: !document.getElementById('ds-form').hidden})`);
  check('saving API key hides setup and shows composer', keySaved.key === 'sk-local-test-key' && !keySaved.setup && keySaved.form, JSON.stringify({setup:keySaved.setup,form:keySaved.form}));

  // Stub fetch so the chat flow can be tested without a real API key.
  await c.cdp.eval(`(() => {
    window.fetch = async function (url, opts) {
      window.__lastDSCall = {url, auth: opts.headers.Authorization, body: JSON.parse(opts.body)};
      return new Response(JSON.stringify({choices:[{message:{content:'模拟回答：五步法是情报收集、扫描探测、获得权限、维持访问、痕迹清除。'}}]}), {status:200, headers:{'Content-Type':'application/json'}});
    };
    const i=document.getElementById('ds-input'); i.value='五步法是什么？'; document.getElementById('ds-input').dispatchEvent(new Event('input'));
    document.getElementById('ds-form').requestSubmit();
  })()`);
  await delay(500);
  const chatState = await c.cdp.eval(`({called: window.__lastDSCall, bubbles: [...document.querySelectorAll('#ds-messages .ds-msg')].map(e=>({role:e.className,text:e.textContent.slice(0,100)})), status: document.getElementById('ds-status').textContent, sendDisabled: document.getElementById('ds-send').disabled})`);
  console.log('chat call:', JSON.stringify({url: chatState.called?.url, auth: chatState.called?.auth, model: chatState.called?.body?.model, messageCount: chatState.called?.body?.messages?.length, sysHasSummary: chatState.called?.body?.messages?.[0]?.content?.includes('出题老师总结'), bubbles: chatState.bubbles.map(b=>b.role)}));
  check('chat sends to DeepSeek API with model and today context', chatState.called?.url === 'https://api.deepseek.com/chat/completions' && chatState.called?.body?.model === 'deepseek-chat' && Array.isArray(chatState.called?.body?.messages) && chatState.called?.body?.messages?.[0]?.content?.includes('出题老师总结') && chatState.called?.body?.messages?.some(m => m.role === 'user' && m.content === '五步法是什么？'));
  check('assistant response is rendered', chatState.bubbles.some(b => b.role.includes('assistant') && b.text.includes('模拟回答')), JSON.stringify(chatState.bubbles.map(b=>b.text.slice(0,30))));
  const layout = await c.cdp.eval(`(() => { const t=document.querySelector('#today-task-window').getBoundingClientRect(); const p=document.querySelector('#ds-panel').getBoundingClientRect(); return {taskRight:t.right, panelRight:p.right, noOverlap: p.right <= t.left, taskZ:getComputedStyle(document.querySelector('#today-task-window')).zIndex, panelZ:getComputedStyle(document.querySelector('#ds-panel')).zIndex}; })()`);
  console.log('floating layout:', JSON.stringify(layout));
  check('chat panel sits beside task window (no overlap)', layout.noOverlap === true && Number(layout.taskZ) > Number(layout.panelZ), JSON.stringify(layout));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_deepseek_chat.png');

  // clear key + close panel
  await c.cdp.eval(`document.getElementById('ds-key-btn').click()`);
  await delay(150);
  await c.cdp.eval(`document.getElementById('ds-key-clear').click()`);
  await delay(150);
  const cleared = await c.cdp.eval(`({key: localStorage.getItem('wlgfjs:deepseek-api-key:v1'), setup: !document.getElementById('ds-setup').hidden, form: !document.getElementById('ds-form').hidden})`);
  check('clearing key removes it and shows setup again', cleared.key === null && cleared.setup && !cleared.form, JSON.stringify(cleared));
  await c.cdp.eval(`document.getElementById('ds-close-btn').click()`);
  await delay(150);
  check('close button hides chat panel', await c.cdp.eval(`document.getElementById('ds-panel').hidden`));

  // ---------- PDF viewer ----------
  await c.cdp.navigate(BASE + 'viewer.html?pdf=p01&page=32', 2200);
  await delay(4000);
  const pdfViewer = await c.cdp.eval(`(() => { const f=document.querySelector('.viewer-frame'); return {title: document.title, heading: document.getElementById('viewerTitle')?.textContent, frameSrc: f?.src, taskWindow: !!document.querySelector('#today-task-window'), taskChecked: document.querySelector('.tn-task input[type=checkbox]')?.checked, taskProgress: document.querySelector('[data-tn-progress]')?.textContent, dsBall: !!document.querySelector('#ds-ball'), panelHidden: document.getElementById('ds-panel')?.hidden, openHref: document.getElementById('viewerOpen')?.getAttribute('href')}; })()`);
  console.log('pdf viewer:', JSON.stringify(pdfViewer));
  check('PDF viewer shows correct title and frame', pdfViewer.title.includes('PPT 01') && pdfViewer.frameSrc.includes('files/pdf/p01.pdf') && pdfViewer.frameSrc.includes('#page=32'), JSON.stringify({title:pdfViewer.title,src:pdfViewer.frameSrc}));
  check('PDF viewer keeps task window and progress', pdfViewer.taskWindow && pdfViewer.taskChecked && pdfViewer.taskProgress === '1 / 6' && pdfViewer.dsBall);
  const tree = await c.cdp.send('Page.getFrameTree');
  const frames = JSON.stringify(tree);
  check('PDF child frame loaded as application/pdf', frames.includes('application/pdf') && frames.includes('p01.pdf'));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_viewer_pdf_final.png');

  // ---------- report viewer ----------
  await c.cdp.navigate(BASE + 'viewer.html?report=lab02', 1600);
  const reportViewer = await c.cdp.eval(`(() => { const f=document.querySelector('.viewer-frame'); let txt=''; try { txt=f.contentDocument.body.innerText.slice(0,500); } catch(e) { txt='ERR '+e.message; } return {heading: document.getElementById('viewerTitle')?.textContent, frameSrc:f?.src, inner:txt, taskWindow: !!document.querySelector('#today-task-window'), taskChecked: document.querySelector('.tn-task input[type=checkbox]')?.checked}; })()`);
  console.log('report viewer:', JSON.stringify({heading:reportViewer.heading, frameSrc:reportViewer.frameSrc, inner:reportViewer.inner.slice(0,200), taskWindow:reportViewer.taskWindow, taskChecked:reportViewer.taskChecked}));
  check('report viewer renders report HTML', reportViewer.frameSrc.includes('reports/lab02.html') && /端口扫描|课程实践报告/.test(reportViewer.inner), reportViewer.inner.slice(0,80));
  check('report viewer keeps task window and tasks', reportViewer.taskWindow && reportViewer.taskChecked);

  // ---------- library entry and transformed links ----------
  await c.cdp.navigate(BASE + 'library.html', 2200);
  const lib = await c.cdp.eval(`({title: document.title, back: [...document.querySelectorAll('a')].some(a=>a.getAttribute('href')==='index.html' && a.textContent.includes('今日学习')), hasTask: !!document.querySelector('#today-task-window'), hasBall: !!document.querySelector('#ds-ball'), rawPdfLinks: [...document.querySelectorAll('a[href]')].filter(a=>a.getAttribute('href').startsWith('files/pdf')).length, viewerLinks: document.querySelectorAll('a[href*="viewer.html"]').length, taskChecked: document.querySelector('.tn-task input[type=checkbox]')?.checked})`);
  console.log('library:', JSON.stringify(lib));
  check('library keeps task widget and links back', lib.hasTask && lib.hasBall && lib.back && lib.rawPdfLinks === 0 && lib.viewerLinks > 0, JSON.stringify(lib));

  // ---------- date selection logic ----------
  const dateChecks = await c.cdp.eval(`({d2: window.DailyWidget.pickDay('2026-12-18').day.day, d6: window.DailyWidget.pickDay('2026-12-22').day.day, d20: window.DailyWidget.pickDay('2027-01-05').day.day, after: window.DailyWidget.pickDay('2027-01-06').mode, before: window.DailyWidget.pickDay('2026-12-16').mode})`);
  console.log('date checks:', JSON.stringify(dateChecks));
  check('date mapping includes light days and boundaries', dateChecks.d2 === 2 && dateChecks.d6 === 6 && dateChecks.d20 === 20 && dateChecks.after === 'after' && dateChecks.before === 'before');

  // ---------- mobile layout ----------
  await c.cdp.send('Emulation.setDeviceMetricsOverride', { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:task-window-collapsed:v1')`);
  await c.cdp.navigate(BASE, 1400);
  const mobile = await c.cdp.eval(`({collapsed: document.querySelector('#today-task-window').classList.contains('is-collapsed'), taskRect: (() => { const r=document.querySelector('#today-task-window').getBoundingClientRect(); return {top:r.top,bottom:r.bottom,left:r.left,width:r.width,height:r.height}; })(), bodyWidth: document.documentElement.scrollWidth, viewport: innerWidth, teacherWidth: document.querySelector('.teacher-section').getBoundingClientRect().width})`);
  console.log('mobile:', JSON.stringify(mobile));
  check('mobile starts with collapsed task window and no horizontal overflow', mobile.collapsed && mobile.taskRect.width <= 366 && mobile.bodyWidth <= 390, JSON.stringify(mobile));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_mobile_final.png');

  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close();
  await delay(300);
  try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
