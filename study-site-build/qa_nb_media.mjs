import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
const selectHelper = `(() => {
  window.__qaSelectPart = function (selector, start, length) {
    var root = document.querySelector(selector);
    if (!root) return {ok:false, reason:'no root'};
    var total = root.textContent;
    var end = Math.min(total.length, start + length);
    if (start < 0 || end <= start) return {ok:false, reason:'bad offsets', total: total.length};
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var pos=0, startNode=null, startOffset=0, endNode=null, endOffset=0, n;
    while ((n = walker.nextNode())) {
      var next = pos + n.nodeValue.length;
      if (!startNode && start >= pos && start <= next) { startNode = n; startOffset = start - pos; }
      if (end >= pos && end <= next) { endNode = n; endOffset = end - pos; break; }
      pos = next;
    }
    if (!startNode || !endNode) return {ok:false, reason:'nodes not found'};
    var r=document.createRange(); r.setStart(startNode,startOffset); r.setEnd(endNode,endOffset);
    var sel=getSelection(); sel.removeAllRanges(); sel.addRange(r);
    document.dispatchEvent(new Event('selectionchange'));
    return {ok:true, selected:r.toString(), start:start, end:end, total:total.length, sample: total.slice(start, end)};
  };
  return true;
})()`;

try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1000);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); location.reload()`);
  await delay(900);
  await c.cdp.eval(selectHelper);

  // --- lab report ---
  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1500);
  await delay(800);
  await c.cdp.eval(selectHelper);
  const reportInfo = await c.cdp.eval(`(() => { const r=document.querySelector('.viewer-report .report-doc'); return {exists:!!r, text:r?r.textContent.slice(0,220):''}; })()`);
  console.log('report root:', JSON.stringify(reportInfo));
  await c.cdp.eval(`(() => { const r=document.querySelector('.viewer-report .report-doc'); const s=r.textContent.search(/\\S/); window.__reportStart = s; })()`);
  const rs = Number(await c.cdp.eval('window.__reportStart'));
  const reportSel = await c.cdp.eval(`window.__qaSelectPart('.viewer-report .report-doc', ${rs}, 42)`);
  console.log('report selection:', JSON.stringify(reportSel));
  check('report selection works', reportSel.ok === true && reportSel.selected.length > 5);
  await delay(300);
  const rb = await c.cdp.eval(`({hidden: document.getElementById('nb-selection-bubble')?.hidden, text: document.getElementById('nb-selection-bubble')?.innerText || ''})`);
  check('report selection bubble appears', rb.hidden === false && rb.text.includes('高光并记入笔记本'), JSON.stringify(rb));
  await c.cdp.eval(`document.getElementById('nb-mark-button').click()`);
  await delay(300);
  const reportAfter = await c.cdp.eval(`(() => { const es=StudyTools.getEntries(); const hl=CSS.highlights.get('study-notes'); return {count:es.length, entry:es[es.length-1], hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  console.log('report after add:', JSON.stringify(reportAfter));
  check('report entry is saved with report metadata', reportAfter.count === 1 && reportAfter.entry.source === 'report' && reportAfter.entry.key === 'lab02' && reportAfter.entry.url.includes('viewer.html?report=lab02') && reportAfter.hlCount === 1 && reportAfter.hlText === reportSel.selected, JSON.stringify({source:reportAfter.entry?.source,key:reportAfter.entry?.key,url:reportAfter.entry?.url,hl:reportAfter.hlCount}));

  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1400);
  await delay(400);
  const reportReload = await c.cdp.eval(`(() => { const hl=CSS.highlights.get('study-notes'); return {count:StudyTools.getEntries().length, hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  check('report highlight survives reload', reportReload.count === 1 && reportReload.hlCount === 1 && reportReload.hlText === reportSel.selected, JSON.stringify(reportReload));

  // --- PDF (PDF.js + text layer) ---
  await c.cdp.navigate(BASE + 'viewer.html?pdf=p01&page=32&date=2026-12-22', 1800);
  await c.cdp.eval(selectHelper);
  // Wait until the text layer has rendered all spans.
  for (let i = 0; i < 60; i++) {
    const ready = await c.cdp.eval(`!!document.querySelector('.textLayer span')`);
    if (ready) break;
    await delay(250);
  }
  const pdfInfo = await c.cdp.eval(`(() => { const t=document.querySelector('.textLayer'); const c=document.querySelector('.pdf-canvas'); return {title:document.title, spans:t?t.querySelectorAll('span').length:0, text:t?t.textContent.length:0, canvas:c?{w:c.width,h:c.height}:null, toolbar:!document.getElementById('pdfToolbar').hidden}; })()`);
  console.log('pdf info:', JSON.stringify(pdfInfo));
  check('PDF.js text layer is rendered', pdfInfo.spans > 0 && pdfInfo.text > 100 && !!pdfInfo.canvas && pdfInfo.toolbar);
  const pdfSel = await c.cdp.eval(`window.__qaSelectPart('.textLayer', 20, 34)`);
  console.log('pdf selection:', JSON.stringify(pdfSel));
  check('PDF text selection works', pdfSel.ok === true && pdfSel.selected.length > 5);
  await delay(350);
  const pb = await c.cdp.eval(`({hidden: document.getElementById('nb-selection-bubble')?.hidden, text: document.getElementById('nb-selection-bubble')?.innerText || ''})`);
  check('PDF selection bubble appears', pb.hidden === false && pb.text.includes('高光并记入笔记本'), JSON.stringify(pb));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_nb_pdf_bubble.png');
  await c.cdp.eval(`document.getElementById('nb-mark-button').click()`);
  await delay(400);
  const pdfAfter = await c.cdp.eval(`(() => { const es=StudyTools.getEntries(); const last=es[es.length-1]; const hl=CSS.highlights.get('study-notes'); return {count:es.length, last, hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  console.log('pdf after add:', JSON.stringify(pdfAfter));
  check('PDF entry saved with page and pdf source', pdfAfter.count === 2 && pdfAfter.last.source === 'pdf' && pdfAfter.last.key === 'p01-32' && pdfAfter.last.page === 32 && pdfAfter.last.url.includes('viewer.html?pdf=p01') && pdfAfter.hlCount === 1 && pdfAfter.hlText === pdfSel.selected, JSON.stringify({source:pdfAfter.last?.source,key:pdfAfter.last?.key,page:pdfAfter.last?.page,url:pdfAfter.last?.url,hl:pdfAfter.hlCount}));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_nb_pdf_highlight.png');

  // page 33 → no highlight from page 32; back to 32 → highlight should return
  await c.cdp.eval(`document.getElementById('pdfNext').click()`);
  await delay(1200);
  const page33 = await c.cdp.eval(`(() => { const hl=CSS.highlights.get('study-notes'); return {input:document.getElementById('pdfPageInput').value, key:document.querySelector('.textLayer')?.getAttribute('data-note-key'), hlCount:hl?Array.from(hl).length:-1}; })()`);
  check('PDF page navigation re-renders the text layer', page33.input === '33' && page33.key === 'p01-33', JSON.stringify(page33));
  await c.cdp.eval(`document.getElementById('pdfPrev').click()`);
  await delay(1200);
  const page32again = await c.cdp.eval(`(() => { const hl=CSS.highlights.get('study-notes'); return {input:document.getElementById('pdfPageInput').value, key:document.querySelector('.textLayer')?.getAttribute('data-note-key'), hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  console.log('back page32:', JSON.stringify(page32again));
  check('PDF highlight is restored on returning to page 32', page32again.input === '32' && page32again.key === 'p01-32' && page32again.hlCount === 1 && page32again.hlText === pdfSel.selected, JSON.stringify({input:page32again.input,hl:page32again.hlCount,text:page32again.hlText}));

  // zoom in should re-render text layer and reapply the highlight
  const beforeZoom = await c.cdp.eval(`({label: document.getElementById('pdfZoomLabel').textContent, width: document.querySelector('.pdf-canvas').style.width})`);
  await c.cdp.eval(`document.getElementById('pdfZoomIn').click()`);
  await delay(1200);
  const afterZoom = await c.cdp.eval(`(() => { const hl=CSS.highlights.get('study-notes'); return {label:document.getElementById('pdfZoomLabel').textContent, width:document.querySelector('.pdf-canvas').style.width, hlCount:hl?Array.from(hl).length:-1, text:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  console.log('zoom:', JSON.stringify({before:beforeZoom, after:afterZoom}));
  check('PDF zoom re-renders text layer and keeps highlight', beforeZoom.label !== afterZoom.label && afterZoom.width !== beforeZoom.width && afterZoom.hlCount === 1 && afterZoom.text === pdfSel.selected, JSON.stringify(afterZoom));

  // Navigation via page number input.
  await c.cdp.eval(`(() => { const i=document.getElementById('pdfPageInput'); i.value='35'; i.dispatchEvent(new Event('change',{bubbles:true})); })()`);
  await delay(1000);
  const p35 = await c.cdp.eval(`document.getElementById('pdfPageInput').value + '|' + document.querySelector('.textLayer')?.getAttribute('data-note-key')`);
  check('PDF page input navigates', p35 === '35|p01-35', p35);

  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
