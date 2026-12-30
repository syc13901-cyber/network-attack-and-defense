import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const DATE = '2026-12-22';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const selectionHelper = `(() => {
  window.__qaSelectNeedle = function (selector, needle) {
    var root = document.querySelector(selector); if (!root) return {ok:false,reason:'no root'};
    var total=root.textContent, start=total.indexOf(needle); if(start<0)return {ok:false,reason:'needle'};
    var end=start+needle.length; var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null),pos=0,sn=null,so=0,en=null,eo=0,n;
    while((n=walker.nextNode())){var next=pos+n.nodeValue.length;if(!sn&&start>=pos&&start<=next){sn=n;so=start-pos;}if(end>=pos&&end<=next){en=n;eo=end-pos;break;}pos=next;}
    var r=document.createRange();r.setStart(sn,so);r.setEnd(en,eo);var sel=getSelection();sel.removeAllRanges();sel.addRange(r);document.dispatchEvent(new Event('selectionchange'));
    return {ok:true,selected:r.toString()};
  }; return true;
})()`;

const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + '?date=' + DATE, 1200);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:highlights:v1'); location.reload()`);
  await delay(1100);

  // Open notebook, new-note button visible on notebook tab only.
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  let ui = await c.cdp.eval(`({panel:!document.getElementById('notebook-panel').hidden, newHidden:document.getElementById('nb-new-note').hidden, newText:document.getElementById('nb-new-note').innerText, empty:!!document.querySelector('.nb-empty')})`);
  check('notebook tab exposes a new-note button', ui.panel && !ui.newHidden && ui.newText.includes('新建笔记') && ui.empty, JSON.stringify(ui));
  await c.cdp.eval(`document.getElementById('nb-tab-highlights').click()`);
  await delay(100);
  ui = await c.cdp.eval(`({newHidden:document.getElementById('nb-note-tools').hidden, title:document.getElementById('nb-tab-highlights').innerText})`);
  check('new-note button is hidden on highlights tab', ui.newHidden === true, JSON.stringify(ui));
  await c.cdp.eval(`document.getElementById('nb-tab-notebook').click()`);
  await delay(100);
  check('new-note button comes back on notebook tab', await c.cdp.eval(`document.getElementById('nb-new-note').hidden === false`));

  // New note, empty body validation.
  await c.cdp.eval(`document.getElementById('nb-new-note').click()`);
  await delay(150);
  let editor = await c.cdp.eval(`({backdrop:!document.getElementById('nb-editor-backdrop').hidden, title:document.getElementById('nb-editor-title').innerText, save:document.getElementById('nb-editor-save').innerText})`);
  check('new note editor opens', editor.backdrop && editor.title === '新建笔记' && editor.save === '保存笔记', JSON.stringify(editor));
  await c.cdp.eval(`document.getElementById('nb-editor-save').click()`);
  await delay(100);
  check('empty note body is rejected with inline error', await c.cdp.eval(`document.getElementById('nb-editor-error').innerText.includes('正文不能为空') && !document.getElementById('nb-editor-backdrop').hidden`));
  await c.cdp.eval(`(() => { document.getElementById('nb-note-title').value='我的手写笔记'; document.getElementById('nb-note-body').value='第一行笔记。\\n第二行：自己添加的笔记本记录。'; document.getElementById('nb-editor-save').click(); })()`);
  await delay(200);
  let manual = await c.cdp.eval(`(() => { const n=StudyTools.getNotebook(); const e=n[0]; return {count:n.length, id:e?.id, source:e?.source, title:e?.title, text:e?.text, date:e?.studyDate, editorHidden:document.getElementById('nb-editor-backdrop').hidden, cardTitle:document.querySelector('.nb-note-title')?.innerText||'', editBtn:!!document.querySelector('[data-nb-edit]'), toast:document.getElementById('nb-toast')?.innerText||''}; })()`);
  console.log('manual note:', JSON.stringify(manual));
  check('new note is saved with manual source and date', manual.count === 1 && manual.source === 'manual' && manual.title === '我的手写笔记' && manual.text.includes('自己添加的笔记本记录') && manual.date === DATE && manual.editorHidden, JSON.stringify({source:manual.source,title:manual.title,date:manual.date}));
  check('manual note card shows editable title/text', manual.cardTitle === '我的手写笔记' && manual.editBtn);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_new_note_card.png');

  // Reload persistence, then edit.
  await c.cdp.navigate(BASE + '?date=' + DATE, 1100);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  check('manual note persists after reload', await c.cdp.eval(`StudyTools.getNotebook().length === 1 && StudyTools.getNotebook()[0].title === '我的手写笔记'`));
  await c.cdp.eval(`document.querySelector('[data-nb-edit]').click()`);
  await delay(150);
  editor = await c.cdp.eval(`({title:document.getElementById('nb-editor-title').innerText, noteTitle:document.getElementById('nb-note-title').value, body:document.getElementById('nb-note-body').value})`);
  check('edit note editor is prefilled', editor.title === '编辑笔记' && editor.noteTitle === '我的手写笔记' && editor.body.includes('第二行'), JSON.stringify(editor));
  await c.cdp.eval(`(() => { document.getElementById('nb-note-title').value='我的手写笔记（改）'; document.getElementById('nb-note-body').value='修订后的笔记正文。'; document.getElementById('nb-editor-save').click(); })()`);
  await delay(200);
  manual = await c.cdp.eval(`({count:StudyTools.getNotebook().length,title:StudyTools.getNotebook()[0].title,text:StudyTools.getNotebook()[0].text,toast:document.getElementById('nb-toast')?.innerText||''})`);
  check('editing note updates in place', manual.count === 1 && manual.title === '我的手写笔记（改）' && manual.text === '修订后的笔记正文。', JSON.stringify(manual));
  await c.cdp.eval(`document.getElementById('nb-close').click()`);
  await delay(100);

  // Create an excerpt, then add an annotation to it.
  await c.cdp.eval(selectionHelper);
  const sel = await c.cdp.eval(`window.__qaSelectNeedle('#teacherBody', 'CSRF 防御：Anti-CSRF Token')`);
  check('excerpt selection works', sel.ok === true);
  await delay(300);
  await c.cdp.eval(`document.getElementById('nb-notebook-button').click()`);
  await delay(200);
  const excerpt = await c.cdp.eval(`(() => { const n=StudyTools.getNotebook(); const e=n.find(x=>x.source==='summary'); return {count:n.length, id:e?.id||'', text:e?.text||'', source:e?.source||''}; })()`);
  check('excerpt added while manual note remains', excerpt.count === 2 && excerpt.text === 'CSRF 防御：Anti-CSRF Token' && excerpt.source === 'summary', JSON.stringify(excerpt));
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  const buttons = await c.cdp.eval(`[...document.querySelectorAll('[data-nb-annotate]')].map(x=>({id:x.getAttribute('data-nb-annotate'),text:x.innerText}))`);
  check('excerpt card has annotation button', buttons.length === 1 && buttons[0].text.includes('加批注'), JSON.stringify(buttons));
  await c.cdp.eval(`document.querySelector('[data-nb-annotate]').click()`);
  await delay(150);
  editor = await c.cdp.eval(`({title:document.getElementById('nb-editor-title').innerText, meta:document.getElementById('nb-editor-excerpt-meta').innerText, excerpt:document.getElementById('nb-editor-excerpt-text').innerText, save:document.getElementById('nb-editor-save').innerText})`);
  check('annotation editor shows source excerpt', editor.title === '给摘录加批注' && editor.excerpt === 'CSRF 防御：Anti-CSRF Token' && editor.meta.includes('出题老师总结') && editor.save === '保存批注', JSON.stringify(editor));
  await c.cdp.eval(`(() => { document.getElementById('nb-note-annotation').value='考点：Token 要随机且和会话绑定。\\n易错：不要只写 SameSite。'; document.getElementById('nb-editor-save').click(); })()`);
  await delay(200);
  const annotated = await c.cdp.eval(`(() => { const e=StudyTools.getNotebook().find(x=>x.source==='summary'); const ann=document.querySelector('.nb-annotation-text'); const btn=document.querySelector('[data-nb-annotate]'); return {annotation:e?.annotation||'', cardAnn:ann?.innerText||'', btn:btn?.innerText||'', count:StudyTools.getNotebook().length, highlighterCount:StudyTools.getHighlights().length}; })()`);
  console.log('annotated:', JSON.stringify(annotated));
  check('annotation saves and appears under excerpt', annotated.annotation.includes('Token 要随机') && annotated.annotation.includes('易错') && annotated.cardAnn.includes('Token 要随机') && annotated.btn === '编辑批注' && annotated.highlighterCount === 0, JSON.stringify(annotated));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_annotation_card.png');

  await c.cdp.navigate(BASE + '?date=' + DATE, 1100);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  const persist = await c.cdp.eval(`(() => { const ann=document.querySelector('.nb-annotation-text'); const e=StudyTools.getNotebook().find(x=>x.source==='summary'); return {text:ann?.innerText||'',entry:e?.annotation||'',count:StudyTools.getNotebook().length,manual:StudyTools.getNotebook().find(x=>x.source==='manual')?.title||''}; })()`);
  console.log('persisted annotation:', JSON.stringify(persist));
  check('annotation persists after reload', persist.text.includes('Token 要随机') && persist.entry.includes('易错') && persist.count === 2 && persist.manual === '我的手写笔记（改）', JSON.stringify(persist));

  // Clear annotation and verify excerpt remains.
  await c.cdp.eval(`document.querySelector('[data-nb-annotate]').click()`);
  await delay(100);
  await c.cdp.eval(`(() => { document.getElementById('nb-note-annotation').value=''; document.getElementById('nb-editor-save').click(); })()`);
  await delay(200);
  const cleared = await c.cdp.eval(`(() => { const e=StudyTools.getNotebook().find(x=>x.source==='summary'); return {ann:e?.annotation||'', count:StudyTools.getNotebook().length, annotationNode:!!document.querySelector('.nb-annotation'), btn:document.querySelector('[data-nb-annotate]')?.innerText||''}; })()`);
  check('clearing annotation keeps excerpt', cleared.ann === '' && cleared.count === 2 && !cleared.annotationNode && cleared.btn.includes('加批注'), JSON.stringify(cleared));

  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
