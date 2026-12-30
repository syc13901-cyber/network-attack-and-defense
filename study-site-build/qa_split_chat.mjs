import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const DATE = '2026-12-22';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const selectionHelper = `(() => {
  window.__qaSelectNeedle = function (selector, needle) {
    var root = document.querySelector(selector);
    if (!root) return {ok:false, reason:'no root'};
    var total = root.textContent;
    var start = total.indexOf(needle);
    if (start < 0) return {ok:false, reason:'needle not found', sample: total.slice(0,200)};
    var end = start + needle.length;
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var pos=0, startNode=null, startOffset=0, endNode=null, endOffset=0, n;
    while ((n = walker.nextNode())) {
      var next = pos + n.nodeValue.length;
      if (!startNode && start >= pos && start <= next) { startNode = n; startOffset = start - pos; }
      if (end >= pos && end <= next) { endNode = n; endOffset = end - pos; break; }
      pos = next;
    }
    var r=document.createRange(); r.setStart(startNode,startOffset); r.setEnd(endNode,endOffset);
    var sel=getSelection(); sel.removeAllRanges(); sel.addRange(r);
    document.dispatchEvent(new Event('selectionchange'));
    return {ok:true, selected:r.toString(), start:start, end:end};
  };
  return true;
})()`;

const answer1 = '### CSRF 速记\n**核心**：CSRF 不是 XSS。\n\n- 只讲到第一问。\n\n```text\nSameSite=Lax\n```';
const answer2 = '第二问的回答：**可高光片段**在这里。\n\n> 这是助手回复中的一句。';

const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);

try {
  await c.cdp.navigate(BASE + '?date=' + DATE, 1300);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:highlights:v1'); localStorage.removeItem('wlgfjs:deepseek-chatlog:v1'); localStorage.removeItem('wlgfjs:deepseek-api-key:v1'); location.reload()`);
  await delay(1300);
  await c.cdp.eval(selectionHelper);

  // ---------- separate actions from one selection ----------
  const sel = await c.cdp.eval(`window.__qaSelectNeedle('#teacherBody', 'CSRF 防御：Anti-CSRF Token')`);
  check('teacher text select works', sel.ok === true && sel.selected === 'CSRF 防御：Anti-CSRF Token');
  await delay(300);
  const bubble = await c.cdp.eval(`(() => { const b=document.getElementById('nb-selection-bubble'); return {hidden:b?.hidden, labels:[...document.querySelectorAll('#nb-selection-bubble button')].map(x=>x.textContent), text:b?.innerText||''}; })()`);
  console.log('bubble:', JSON.stringify(bubble));
  check('selection bubble has separate 高光 and 加入笔记本 buttons', bubble.hidden === false && bubble.labels.length === 2 && bubble.labels.includes('高光') && bubble.labels.includes('加入笔记本') && !bubble.text.includes('高光并记入'), JSON.stringify(bubble));

  // Simulate pointerdown + click should trigger the highlight only once.
  await c.cdp.eval(`(() => { const b=document.getElementById('nb-highlight-button'); b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true,cancelable:true})); b.click(); })()`);
  await delay(200);
  const afterHighlight = await c.cdp.eval(`(() => { const hl=StudyTools.getHighlights(); const nb=StudyTools.getNotebook(); const h=CSS.highlights.get('study-notes'); return {hl:hl.length,nb:nb.length,hlText:hl[0]?.text||'',css:h?Array.from(h).length:-1, bubbleHidden:document.getElementById('nb-selection-bubble')?.hidden, sel:getSelection().toString()}; })()`);
  console.log('after highlight:', JSON.stringify(afterHighlight));
  check('高光 only adds to highlights (not notebook) and does not duplicate', afterHighlight.hl === 1 && afterHighlight.nb === 0 && afterHighlight.hlText === sel.selected && afterHighlight.css === 1, JSON.stringify(afterHighlight));
  check('selection/bubble stay available for the other action', afterHighlight.bubbleHidden === false && afterHighlight.sel === sel.selected, JSON.stringify(afterHighlight));

  await c.cdp.eval(`document.getElementById('nb-notebook-button').click()`);
  await delay(200);
  const afterNotebook = await c.cdp.eval(`(() => { const hl=StudyTools.getHighlights(); const nb=StudyTools.getNotebook(); const h=CSS.highlights.get('study-notes'); return {hl:hl.length,nb:nb.length,nbText:nb[0]?.text||'',nbSource:nb[0]?.source||'',css:h?Array.from(h).length:-1}; })()`);
  console.log('after notebook:', JSON.stringify(afterNotebook));
  check('加入笔记本 only adds notebook (高光 stays independent)', afterNotebook.hl === 1 && afterNotebook.nb === 1 && afterNotebook.nbText === sel.selected && afterNotebook.nbSource === 'summary' && afterNotebook.css === 1, JSON.stringify(afterNotebook));

  await c.cdp.navigate(BASE + '?date=' + DATE, 1300);
  const afterReload = await c.cdp.eval(`({hl:StudyTools.getHighlights().length,nb:StudyTools.getNotebook().length,css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)})`);
  check('separate highlight/notebook survive reload', afterReload.hl === 1 && afterReload.nb === 1 && afterReload.css === 1, JSON.stringify(afterReload));

  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  const tabs = await c.cdp.eval(`({visible:!document.getElementById('notebook-panel').hidden, labels:[...document.querySelectorAll('.nb-tab')].map(x=>x.textContent.trim()), active:document.querySelector('.nb-tab.is-active')?.id})`);
  console.log('tabs:', JSON.stringify(tabs));
  check('notebook drawer has independent 笔记本 and 高光 tabs', tabs.visible && tabs.labels.length === 2 && tabs.labels[0].startsWith('笔记本') && tabs.labels[1].startsWith('高光'));
  await c.cdp.eval(`window.confirm = function(){ return true; }; document.getElementById('nb-tab-highlights').click()`);
  await delay(150);
  const highlightTab = await c.cdp.eval(`({cards:document.querySelectorAll('.nb-item').length, quote:document.querySelector('.nb-quote')?.textContent||'', tab:document.querySelector('.nb-tab.is-active')?.id})`);
  check('highlights tab lists only highlights', highlightTab.tab === 'nb-tab-highlights' && highlightTab.cards === 1 && highlightTab.quote === sel.selected, JSON.stringify(highlightTab));
  await c.cdp.eval(`document.querySelector('[data-hl-del]').click()`);
  await delay(200);
  const afterDelHl = await c.cdp.eval(`({hl:StudyTools.getHighlights().length,nb:StudyTools.getNotebook().length,css:CSS.highlights.has('study-notes'),cards:document.querySelectorAll('.nb-item').length})`);
  check('deleting a highlight leaves notebook untouched', afterDelHl.hl === 0 && afterDelHl.nb === 1 && afterDelHl.css === false, JSON.stringify(afterDelHl));
  await c.cdp.eval(`document.getElementById('nb-tab-notebook').click()`);
  await delay(150);
  const afterSwitch = await c.cdp.eval(`({cards:document.querySelectorAll('.nb-item').length,quote:document.querySelector('.nb-quote')?.textContent||'',hasHlDel:!!document.querySelector('[data-hl-del]')})`);
  check('notebook tab still shows notebook entry after highlight deletion', afterSwitch.cards === 1 && afterSwitch.quote === sel.selected && !afterSwitch.hasHlDel, JSON.stringify(afterSwitch));
  await c.cdp.eval(`document.getElementById('nb-close').click()`);

  // ---------- persistent chat ----------
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(250);
  await c.cdp.eval(`document.getElementById('ds-key-input').value='sk-persist-test'; document.getElementById('ds-key-save').click()`);
  await delay(100);
  await c.cdp.eval(`(() => {
    window.fetch = async function(url, opts) {
      window.__lastDSCall = JSON.parse(opts.body);
      return new Response(JSON.stringify({choices:[{message:{content:${JSON.stringify(answer1)}}}]}), {status:200, headers:{'Content-Type':'application/json'}});
    };
    document.getElementById('ds-input').value='第一问：CSRF 是什么？';
    document.getElementById('ds-form').requestSubmit();
  })()`);
  await delay(400);
  const chat1 = await c.cdp.eval(`(() => { const log=JSON.parse(localStorage.getItem('wlgfjs:deepseek-chatlog:v1')||'{}'); const arr=log['${DATE}']||[]; return {stored:arr.length, roles:arr.map(m=>m.role), ids:arr.map(m=>m.id), domCount:document.querySelectorAll('#ds-messages .ds-msg').length, rendered:!!document.querySelector('#ds-messages .ds-md'), text:document.getElementById('ds-messages').innerText.slice(-80)}; })()`);
  console.log('chat1:', JSON.stringify(chat1));
  check('chat turn is persisted to localStorage', chat1.stored === 2 && chat1.roles.join(',') === 'user,assistant' && chat1.ids.every(Boolean) && chat1.rendered, JSON.stringify(chat1));

  await c.cdp.navigate(BASE + '?date=' + DATE, 1300);
  const restored = await c.cdp.eval(`(() => { const msgs=[...document.querySelectorAll('#ds-messages .ds-msg')]; return {count:msgs.length, texts:msgs.map(m=>m.innerText.slice(0,60)), hasQuestion:document.getElementById('ds-messages').innerText.includes('第一问：CSRF 是什么？'), hasAnswer:document.getElementById('ds-messages').innerText.includes('CSRF 速记'), stored:JSON.parse(localStorage.getItem('wlgfjs:deepseek-chatlog:v1')||'{}')['${DATE}']?.length||0}; })()`);
  console.log('restored:', JSON.stringify(restored));
  check('chat records are visible again after reload', restored.count === 3 && restored.hasQuestion && restored.hasAnswer && restored.stored === 2, JSON.stringify(restored));

  // Continue the restored conversation and verify previous context is sent.
  await c.cdp.eval(selectionHelper);
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(200);
  await c.cdp.eval(`(() => {
    window.fetch = async function(url, opts) {
      window.__lastDSCall = JSON.parse(opts.body);
      return new Response(JSON.stringify({choices:[{message:{content:${JSON.stringify(answer2)}}}]}), {status:200, headers:{'Content-Type':'application/json'}});
    };
    document.getElementById('ds-input').value='第二问：继续';
    document.getElementById('ds-form').requestSubmit();
  })()`);
  await delay(400);
  const chat2 = await c.cdp.eval(`(() => { const log=JSON.parse(localStorage.getItem('wlgfjs:deepseek-chatlog:v1')||'{}'); const msgs=window.__lastDSCall?.messages||[]; return {stored:(log['${DATE}']||[]).length, sent:msgs.map(m=>({role:m.role,content:m.content.slice(0,40)})), domCount:document.querySelectorAll('#ds-messages .ds-msg').length}; })()`);
  console.log('chat2:', JSON.stringify({stored:chat2.stored,sentRoles:chat2.sent.map(x=>x.role),sentHasFirst:chat2.sent.some(x=>x.content.includes('第一问')),domCount:chat2.domCount}));
  check('follow-up sends previous user/assistant context', chat2.stored === 4 && chat2.sent.length === 4 && chat2.sent.some(x=>x.role==='user' && x.content.includes('第一问')) && chat2.sent.some(x=>x.role==='assistant' && x.content.includes('CSRF 速记')) && chat2.sent[chat2.sent.length-1].role === 'user', JSON.stringify(chat2.sent.map(x=>x.role)));

  // Highlight only the assistant answer, then reload and verify chat + highlight persist independently.
  await c.cdp.eval(`(() => { const all=document.querySelectorAll('#ds-messages [data-note-source="chat"]'); const last=all[all.length-1]; last.id='qa-last-answer'; })()`);
  const chatSel = await c.cdp.eval(`window.__qaSelectNeedle('#qa-last-answer', '可高光片段')`);
  check('assistant reply selectable', chatSel.ok === true && chatSel.selected === '可高光片段', JSON.stringify(chatSel));
  await delay(300);
  await c.cdp.eval(`document.getElementById('nb-highlight-button').click()`);
  await delay(200);
  const chatHighlight = await c.cdp.eval(`({hl:StudyTools.getHighlights().length, nb:StudyTools.getNotebook().length, hlText:StudyTools.getHighlights()[StudyTools.getHighlights().length-1]?.text, key:StudyTools.getHighlights()[StudyTools.getHighlights().length-1]?.key, css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)})`);
  console.log('chat highlight:', JSON.stringify(chatHighlight));
  check('assistant text can be highlighted without adding notebook', chatHighlight.hl === 1 && chatHighlight.nb === 1 && chatHighlight.hlText === '可高光片段' && chatHighlight.css === 1, JSON.stringify(chatHighlight));

  await c.cdp.navigate(BASE + '?date=' + DATE, 1400);
  const afterChatReload = await c.cdp.eval(`(() => { const log=JSON.parse(localStorage.getItem('wlgfjs:deepseek-chatlog:v1')||'{}'); const h=CSS.highlights.get('study-notes'); return {stored:(log['${DATE}']||[]).length, domCount:document.querySelectorAll('#ds-messages .ds-msg').length, hl:StudyTools.getHighlights().length, css:h?Array.from(h).map(r=>r.toString()).join('|'):'', nb:StudyTools.getNotebook().length}; })()`);
  console.log('after chat reload:', JSON.stringify(afterChatReload));
  check('chat history and chat highlight both survive reload', afterChatReload.stored === 4 && afterChatReload.domCount === 5 && afterChatReload.hl === 1 && afterChatReload.css === '可高光片段' && afterChatReload.nb === 1, JSON.stringify(afterChatReload));

  // Clear chat: messages + chat highlights removed, notebook entry stays.
  await c.cdp.eval(`window.confirm = function(){ return true; }; document.getElementById('ds-clear-btn').click()`);
  await delay(300);
  const afterClear = await c.cdp.eval(`(() => { const log=JSON.parse(localStorage.getItem('wlgfjs:deepseek-chatlog:v1')||'{}'); return {stored:log['${DATE}']?.length || 0, domCount:document.querySelectorAll('#ds-messages .ds-msg').length, hl:StudyTools.getHighlights().length, nb:StudyTools.getNotebook().length, css:CSS.highlights.has('study-notes'), welcome:document.getElementById('ds-messages').innerText.includes('DeepSeek 助教')}; })()`);
  console.log('after clear:', JSON.stringify(afterClear));
  check('clearing chat removes that date chat + chat highlights but not notebook', afterClear.stored === 0 && afterClear.hl === 0 && afterClear.nb === 1 && afterClear.css === false && afterClear.welcome, JSON.stringify(afterClear));

  console.log('exceptions:', JSON.stringify(exceptions.slice(0, 5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
