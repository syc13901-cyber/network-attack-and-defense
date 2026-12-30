import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const DATE = '2026-12-22';
const IMG1 = 'D:\\forcollege\\wlgfjs\\_build\\qa_test_image_1.png';
const IMG2 = 'D:\\forcollege\\wlgfjs\\_build\\qa_test_image_2.png';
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
async function setFiles(selector, files) {
  const res = await c.cdp.send('Runtime.evaluate', { expression: `document.querySelector(${JSON.stringify(selector)})`, returnByValue: false });
  await c.cdp.send('DOM.setFileInputFiles', { files, objectId: res.result.objectId });
  await delay(250);
  let count = await c.cdp.eval(`document.querySelectorAll('.nb-editor-image-item').length`);
  if (count === 0) {
    await c.cdp.eval(`document.getElementById('nb-image-input').dispatchEvent(new Event('change',{bubbles:true}))`);
    await delay(250);
  }
  return count;
}
async function waitFor(expr, timeout = 2500) {
  const t0 = Date.now();
  while (Date.now() - t0 < timeout) {
    if (await c.cdp.eval(expr)) return true;
    await delay(100);
  }
  return false;
}
try {
  await c.cdp.send('DOM.enable').catch(() => {});
  await c.cdp.navigate(BASE + '?date=' + DATE, 1200);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:highlights:v1'); location.reload()`);
  await delay(1100);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(150);
  await c.cdp.eval(`document.getElementById('nb-new-note').click()`);
  await delay(150);
  let editor = await c.cdp.eval(`({backdrop:!document.getElementById('nb-editor-backdrop').hidden, imagesHidden:document.getElementById('nb-editor-images').hidden, hint:document.querySelector('.nb-editor-image-hint')?.innerText, addBtn:document.getElementById('nb-add-images')?.innerText})`);
  check('new note editor offers image upload and paste', editor.backdrop && editor.imagesHidden && editor.addBtn.includes('添加图片') && editor.hint.includes('Ctrl+V'), JSON.stringify(editor));

  await setFiles('#nb-image-input', [IMG1, IMG2]);
  const imgCount = Number(await c.cdp.eval(`document.querySelectorAll('.nb-editor-image-item').length`));
  let previews = await c.cdp.eval(`[...document.querySelectorAll('.nb-editor-image-item img')].map(i=>({src:i.getAttribute('src')||'',alt:i.alt}))`);
  console.log('editor images:', imgCount, JSON.stringify(previews.map(x=>x.alt)));
  check('two images can be attached in one picker selection', imgCount === 2 && previews.every(x=>x.src.startsWith('blob:')) && previews.every(x=>x.alt), JSON.stringify(previews.map(x=>({src:x.src.slice(0,5),alt:x.alt}))));

  await c.cdp.eval(`document.getElementById('nb-note-title').value='图片笔记'; document.getElementById('nb-editor-save').click()`);
  await waitFor(`document.getElementById('nb-editor-backdrop').hidden`);
  await delay(500);
  let note = await c.cdp.eval(`(() => { const n=StudyTools.getNotebook(); const e=n[0]; return {count:n.length, source:e?.source||'', title:e?.title||'', text:e?.text??'<missing>', images:(e?.images||[]).map(x=>({id:x.id,name:x.name})), cardImgs:[...document.querySelectorAll('.nb-note-title')].map(x=>x.innerText), pictureCount:document.querySelectorAll('.nb-picture').length, pictureSrcs:[...document.querySelectorAll('.nb-picture')].map(i=>i.getAttribute('src')||''), toast:document.getElementById('nb-toast')?.innerText||''}; })()`);
  console.log('image note:', JSON.stringify({count:note.count,title:note.title,text:note.text,images:note.images,cardImgs:note.cardImgs,pictureCount:note.pictureCount,srcs:note.pictureSrcs.map(x=>x.slice(0,5))}));
  check('image-only note saves with two images', note.count === 1 && note.source === 'manual' && note.title === '图片笔记' && note.text === '' && note.images.length === 2 && note.images.every(x=>x.id && x.name), JSON.stringify(note.images));
  await waitFor(`[...document.querySelectorAll('.nb-picture')].length===2 && [...document.querySelectorAll('.nb-picture')].every(i=>i.src.startsWith('blob:'))`, 3000);
  note = await c.cdp.eval(`({pictureCount:document.querySelectorAll('.nb-picture').length, srcs:[...document.querySelectorAll('.nb-picture')].map(i=>i.getAttribute('src')||''), noEmptyQuote: !document.querySelector('.nb-quote'), editBtn:!!document.querySelector('[data-nb-edit]')})`);
  check('image-only note card shows images without an empty quote', note.pictureCount === 2 && note.srcs.every(x=>x.startsWith('blob:')) && note.noEmptyQuote && note.editBtn, JSON.stringify({n:note.pictureCount,noEmptyQuote:note.noEmptyQuote}));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_image_note.png');

  // Reload → images should still be restored from IndexedDB.
  await c.cdp.navigate(BASE + '?date=' + DATE, 1100);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  await waitFor(`document.querySelectorAll('.nb-picture').length===2 && [...document.querySelectorAll('.nb-picture')].every(i=>i.src.startsWith('blob:'))`, 3000);
  let afterReload = await c.cdp.eval(`({pictureCount:document.querySelectorAll('.nb-picture').length, srcs:[...document.querySelectorAll('.nb-picture')].map(i=>i.src), count:StudyTools.getNotebook().length, images:StudyTools.getNotebook()[0].images.length})`);
  check('image note and images persist after reload', afterReload.count === 1 && afterReload.images === 2 && afterReload.pictureCount === 2 && afterReload.srcs.every(x=>x.startsWith('blob:')), JSON.stringify({count:afterReload.count,images:afterReload.images,pictures:afterReload.pictureCount}));

  // Edit: remove one image, add text; save.
  await c.cdp.eval(`document.querySelector('[data-nb-edit]').click()`);
  await delay(250);
  let editCount = await c.cdp.eval(`document.querySelectorAll('.nb-editor-image-item').length`);
  check('editing note shows attached images', editCount === 2, String(editCount));
  await c.cdp.eval(`document.querySelector('[data-editor-image-remove]').click()`);
  await delay(200);
  editCount = await c.cdp.eval(`document.querySelectorAll('.nb-editor-image-item').length`);
  check('image can be removed in editor', editCount === 1);
  await c.cdp.eval(`document.getElementById('nb-note-body').value='补充文字说明，保留一张图片。'; document.getElementById('nb-editor-save').click()`);
  await waitFor(`document.getElementById('nb-editor-backdrop').hidden`);
  await delay(500);
  let afterEdit = await c.cdp.eval(`(() => { const e=StudyTools.getNotebook()[0]; return {count:StudyTools.getNotebook().length,text:e.text||'',images:e.images.length,pictureCount:document.querySelectorAll('.nb-picture').length,quotes:document.querySelectorAll('.nb-quote').length}; })()`);
  check('editing keeps one image plus text', afterEdit.count === 1 && afterEdit.text.includes('补充文字说明') && afterEdit.images === 1 && afterEdit.pictureCount === 1 && afterEdit.quotes === 1, JSON.stringify(afterEdit));

  // Excerpt + annotation with an image.
  await c.cdp.eval(`document.getElementById('nb-close').click()`);
  await c.cdp.eval(selectionHelper);
  await c.cdp.eval(`window.__qaSelectNeedle('#teacherBody', 'CSRF 防御：Anti-CSRF Token')`);
  await delay(300);
  await c.cdp.eval(`document.getElementById('nb-notebook-button').click()`);
  await delay(200);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  await c.cdp.eval(`document.querySelector('[data-nb-annotate]').click()`);
  await delay(150);
  await setFiles('#nb-image-input', [IMG1]);
  let annImgCount = await c.cdp.eval(`document.querySelectorAll('.nb-editor-image-item').length`);
  check('annotation editor accepts images', annImgCount === 1, String(annImgCount));
  await c.cdp.eval(`document.getElementById('nb-note-annotation').value='带图批注：看这张图。'; document.getElementById('nb-editor-save').click()`);
  await waitFor(`document.getElementById('nb-editor-backdrop').hidden`);
  await delay(500);
  let ann = await c.cdp.eval(`(() => { const e=StudyTools.getNotebook().find(x=>x.source==='summary'); return {count:StudyTools.getNotebook().length,ann:e?.annotation||'',imgs:e?.annotationImages?.length||0,cardImgs:document.querySelectorAll('.nb-annotation .nb-picture').length,srcs:[...document.querySelectorAll('.nb-annotation .nb-picture')].map(i=>i.src),btn:document.querySelector('[data-nb-annotate]')?.innerText||''}; })()`);
  console.log('annotation images:', JSON.stringify({count:ann.count,ann:ann.ann,imgs:ann.imgs,cardImgs:ann.cardImgs,btn:ann.btn}));
  check('annotation can include text and an image', ann.imgs === 1 && ann.ann.includes('带图批注') && ann.cardImgs === 1 && ann.srcs.every(x=>x.startsWith('blob:')) && ann.btn === '编辑批注', JSON.stringify(ann));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_image_annotation.png');

  await c.cdp.navigate(BASE + '?date=' + DATE, 1100);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(350);
  await waitFor(`document.querySelectorAll('.nb-annotation .nb-picture').length===1 && document.querySelector('.nb-annotation .nb-picture').src.startsWith('blob:')`, 3000);
  let persist = await c.cdp.eval(`({count:StudyTools.getNotebook().length, manual:eval('StudyTools.getNotebook().find(x=>x.source==="manual")').images.length, ann:eval('StudyTools.getNotebook().find(x=>x.source==="summary")').annotationImages.length, pic:document.querySelectorAll('.nb-annotation .nb-picture').length})`);
  check('image in annotation persists after reload', persist.count === 2 && persist.manual === 1 && persist.ann === 1 && persist.pic === 1, JSON.stringify(persist));

  console.log('exceptions:', JSON.stringify(exceptions.slice(0, 5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
