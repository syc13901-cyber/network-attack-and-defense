import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
const helper = `(() => {
  window.__qaSelectPart = function (selector, start, length) {
    var root = document.querySelector(selector); if (!root) return {ok:false, reason:'no root'};
    var total=root.textContent; var end=Math.min(total.length,start+length);
    var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,null); var pos=0,sn=null,so=0,en=null,eo=0,n;
    while((n=walker.nextNode())){var next=pos+n.nodeValue.length;if(!sn&&start>=pos&&start<=next){sn=n;so=start-pos;}if(end>=pos&&end<=next){en=n;eo=end-pos;break;}pos=next;}
    if(!sn||!en)return {ok:false,reason:'nodes'};
    var r=document.createRange();r.setStart(sn,so);r.setEnd(en,eo);var sel=getSelection();sel.removeAllRanges();sel.addRange(r);document.dispatchEvent(new Event('selectionchange'));
    return {ok:true,selected:r.toString(),start:start,end:end};
  }; return true;
})()`;
try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1000);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:highlights:v1'); location.reload()`);
  await delay(1000);
  // report
  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1500);
  await delay(700);
  await c.cdp.eval(helper);
  const start = Number(await c.cdp.eval(`document.querySelector('.report-doc').textContent.search(/\\S/)`));
  const reportSel = await c.cdp.eval(`window.__qaSelectPart('.report-doc', ${start}, 28)`);
  check('report select', reportSel.ok === true, JSON.stringify(reportSel).slice(0,120));
  await delay(300);
  await c.cdp.eval(`document.getElementById('nb-highlight-button').click()`);
  await delay(200);
  const reportH = await c.cdp.eval(`(() => { const h=StudyTools.getHighlights(); const n=StudyTools.getNotebook(); return {h:h.length,n:n.length,hn:h[0]?.source,hn2:h[0]?.key,css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)}; })()`);
  console.log('report highlight:', JSON.stringify(reportH));
  check('report highlight independent from notebook', reportH.h === 1 && reportH.n === 0 && reportH.hn === 'report' && reportH.hn2 === 'lab02' && reportH.css === 1, JSON.stringify(reportH));
  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1400);
  await delay(400);
  const reportReload = await c.cdp.eval(`({h:StudyTools.getHighlights().length,css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)})`);
  check('report highlight survives reload', reportReload.h === 1 && reportReload.css === 1, JSON.stringify(reportReload));

  // PDF
  await c.cdp.navigate(BASE + 'viewer.html?pdf=p01&page=32&date=2026-12-22', 1800);
  await c.cdp.eval(helper);
  for (let i=0;i<60;i++){ if(await c.cdp.eval(`!!document.querySelector('.textLayer span')`)) break; await delay(250); }
  const pdfSel = await c.cdp.eval(`window.__qaSelectPart('.textLayer', 20, 30)`);
  check('pdf select', pdfSel.ok === true, JSON.stringify(pdfSel).slice(0,160));
  await delay(300);
  await c.cdp.eval(`document.getElementById('nb-highlight-button').click()`);
  await delay(200);
  const afterH = await c.cdp.eval(`(() => { const h=StudyTools.getHighlights(); const n=StudyTools.getNotebook(); return {h:h.length,n:n.length,last:h[h.length-1],css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0),sel:getSelection().toString()}; })()`);
  console.log('pdf highlight:', JSON.stringify({h:afterH.h,n:afterH.n,last:afterH.last?.key,page:afterH.last?.page,source:afterH.last?.source,css:afterH.css,sel:afterH.sel}));
  check('PDF highlight stored separately with page', afterH.h === 2 && afterH.n === 0 && afterH.last?.source === 'pdf' && afterH.last?.key === 'p01-32' && afterH.last?.page === 32 && afterH.css === 1 && afterH.sel.replace(/\s+/g, '') === pdfSel.selected.replace(/\s+/g, ''), JSON.stringify(afterH.last));
  await c.cdp.eval(`document.getElementById('nb-notebook-button').click()`);
  await delay(200);
  const afterN = await c.cdp.eval(`({h:StudyTools.getHighlights().length,n:StudyTools.getNotebook().length,nText:StudyTools.getNotebook()[0]?.text||'',source:StudyTools.getNotebook()[0]?.source||'',css:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)})`);
  console.log('pdf notebook:', JSON.stringify(afterN));
  check('PDF 加入笔记本 action is independent', afterN.h === 2 && afterN.n === 1 && afterN.nText === pdfSel.selected && afterN.source === 'pdf' && afterN.css === 1, JSON.stringify(afterN));
  await c.cdp.navigate(BASE + 'viewer.html?pdf=p01&page=32&date=2026-12-22', 1800);
  for (let i=0;i<60;i++){ if(await c.cdp.eval(`!!document.querySelector('.textLayer span')`)) break; await delay(250); }
  const pdfReload = await c.cdp.eval(`(() => { const h=CSS.highlights.get('study-notes'); return {stored:StudyTools.getHighlights().length, nb:StudyTools.getNotebook().length,css:h?Array.from(h).map(r=>r.toString()).join('|'):''}; })()`);
  check('PDF highlight restored after reload', pdfReload.stored === 2 && pdfReload.nb === 1 && pdfReload.css === pdfSel.selected, JSON.stringify(pdfReload));
  await c.cdp.eval(`document.getElementById('pdfNext').click()`); await delay(1000);
  await c.cdp.eval(`document.getElementById('pdfPrev').click()`); await delay(1000);
  const pdfBack = await c.cdp.eval(`CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).map(r=>r.toString()).join('|'):''`);
  check('PDF highlight restored after page change', pdfBack === pdfSel.selected, pdfBack);
  await c.cdp.eval(`document.getElementById('pdfZoomIn').click()`); await delay(900);
  const pdfZoom = await c.cdp.eval(`CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).map(r=>r.toString()).join('|'):''`);
  check('PDF highlight restored after zoom', pdfZoom === pdfSel.selected, pdfZoom);
  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally { await c.cdp.close(); await delay(200); try{c.proc.kill();}catch{} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
