import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);
try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1300);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); location.reload()`);
  await delay(1200);
  await c.cdp.eval(`(() => {
    window.__qaSelect = function (selector, needle) {
      var root = document.querySelector(selector);
      if (!root) return {ok:false, reason:'no root'};
      var total = root.textContent;
      var start = total.indexOf(needle);
      if (start < 0) return {ok:false, reason:'needle not found', sample: total.slice(0,300)};
      var end = start + needle.length;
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
      return {ok:true, selected:r.toString(), start:start, end:end, offsetOk:true};
    };
    return true;
  })()`);
  const sel = await c.cdp.eval(`window.__qaSelect('#teacherBody', 'CSRF 防御：Anti-CSRF Token')`);
  console.log('selection:', JSON.stringify(sel));
  check('programmatic selection works', sel.ok === true && sel.selected === 'CSRF 防御：Anti-CSRF Token');
  await delay(300);
  const bubble = await c.cdp.eval(`(() => { const b=document.getElementById('nb-selection-bubble'); return b ? {hidden:b.hidden, left:b.style.left, top:b.style.top, text:b.innerText} : null; })()`);
  console.log('bubble:', JSON.stringify(bubble));
  check('selection bubble appears for teacher summary', bubble && !bubble.hidden && bubble.text.includes('高光并记入笔记本'), JSON.stringify(bubble));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_nb_bubble.png');
  await c.cdp.eval(`document.getElementById('nb-mark-button').click()`);
  await delay(300);
  const after = await c.cdp.eval(`(() => {
    const es=StudyTools.getEntries();
    const hl=CSS.highlights.get('study-notes');
    return {count:es.length, entry: es[0], highlightCount: hl ? Array.from(hl).length : -1, hlText: hl ? Array.from(hl).map(r=>r.toString()).join('|') : '', fabCount: document.querySelector('[data-nb-count]')?.textContent, toast: document.getElementById('nb-toast')?.textContent || '', bubbleHidden: document.getElementById('nb-selection-bubble')?.hidden};
  })()`);
  console.log('after add:', JSON.stringify(after));
  check('clicking checkbox adds entry and registers highlight', after.count === 1 && after.entry?.source === 'summary' && after.entry?.start === sel.start && after.entry?.key === '2026-12-22' && after.highlightCount === 1 && after.hlText === sel.selected, JSON.stringify({count:after.count,start:after.entry?.start,hl:after.highlightCount,text:after.hlText}));
  check('notebook count updated', after.fabCount === '1');
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1300);
  const persisted = await c.cdp.eval(`(() => { const hl=CSS.highlights.get('study-notes'); return {count:StudyTools.getEntries().length, hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):'', s:StudyTools.getEntries()[0]?.text}; })()`);
  console.log('after reload:', JSON.stringify(persisted));
  check('highlight and entry survive reload', persisted.count === 1 && persisted.hlCount === 1 && persisted.hlText === sel.selected, JSON.stringify(persisted));
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  const panel = await c.cdp.eval(`({hidden: document.getElementById('notebook-panel').hidden, items: document.querySelectorAll('.nb-item').length, quote: document.querySelector('.nb-quote')?.textContent, badge: document.querySelector('.nb-badge')?.textContent, link: document.querySelector('.nb-source-link')?.getAttribute('href') || ''})`);
  console.log('panel:', JSON.stringify(panel));
  check('notebook panel lists the excerpt', !panel.hidden && panel.items === 1 && panel.quote === sel.selected && panel.badge === '出题老师总结' && panel.link.includes('?date=2026-12-22#teacherTitle'), JSON.stringify(panel));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_notebook_panel.png');
  console.log('exceptions:', JSON.stringify(exceptions.slice(0,5)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
