import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }

const answer = [
  '### CSRF 防御速记',
  '**核心原则**：不要相信浏览器自动附带的凭证。',
  '',
  '1. Anti-CSRF Token：随机、与会话绑定。',
  '2. SameSite Cookie：Lax/Strict。',
  '- 要记：**可高光片段**是 CSRF 防御的实战要点。',
  '',
  '| 攻击 | 防御 |',
  '|---|---|',
  '| CSRF | Token + SameSite |',
  '| XSS | 输出编码 + CSP |',
  '',
  '> 提示：拿到请求不等于能伪造成功。',
  '',
  '```c',
  'if (token != session_token) reject();',
  '```',
  '',
  '<script>window.__markdownXss = 1;<\/script>',
  '<img src=x onerror="window.__markdownXss = 2">'
].join('\n');

const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => { exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception'); }]);

const selectionHelper = `(() => {
  window.__qaSelectNeedle = function (selector, needle) {
    var root = document.querySelector(selector);
    if (!root) return {ok:false, reason:'no root'};
    var total = root.textContent;
    var start = total.indexOf(needle);
    if (start < 0) return {ok:false, reason:'needle not found', sample:total.slice(0,200)};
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

try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1200);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:deepseek-api-key:v1'); location.reload()`);
  await delay(1200);
  await c.cdp.eval(`document.getElementById('ds-ball').click()`);
  await delay(300);
  await c.cdp.eval(`document.getElementById('ds-key-input').value='sk-markdown-test'; document.getElementById('ds-key-save').click()`);
  await delay(100);
  await c.cdp.eval(`(() => {
    window.fetch = async function(url, opts) {
      window.__lastDSCall = {url:url, body:JSON.parse(opts.body)};
      return new Response(JSON.stringify({choices:[{message:{content:${JSON.stringify(answer)}}}]}), {status:200, headers:{'Content-Type':'application/json'}});
    };
    document.getElementById('ds-input').value='请给我 CSRF 的 Markdown 速记';
    document.getElementById('ds-form').requestSubmit();
  })()`);
  await delay(500);

  const rendered = await c.cdp.eval(`(() => {
    const all=document.querySelectorAll('#ds-messages [data-note-source="chat"]');
    const last=all[all.length-1];
    const scoped=last ? last.querySelector('.ds-md') : null;
    return {
      chatRoots: all.length,
      hasMd: !!scoped,
      h3: scoped ? scoped.querySelector('h3')?.textContent : null,
      strong: scoped ? [...scoped.querySelectorAll('strong')].map(x=>x.textContent) : [],
      ordered: scoped ? scoped.querySelectorAll('ol li').length : 0,
      unordered: scoped ? scoped.querySelectorAll('ul li').length : 0,
      table: scoped ? scoped.querySelectorAll('table tr').length : 0,
      pre: scoped ? scoped.querySelectorAll('pre').length : 0,
      copyButtons: scoped ? scoped.querySelectorAll('.ds-copy').length : 0,
      quote: scoped ? scoped.querySelectorAll('blockquote').length : 0,
      scriptCount: scoped ? scoped.querySelectorAll('script').length : -1,
      imgCount: scoped ? scoped.querySelectorAll('img').length : -1,
      xss: window.__markdownXss || 0,
      textSample: scoped ? scoped.innerText.slice(0,150) : '',
      lastId: last?.getAttribute('data-note-key') || ''
    };
  })()`);
  console.log('rendered:', JSON.stringify(rendered));
  check('assistant markdown renders heading/bold/lists/table/code/quote', rendered.hasMd && rendered.h3 === 'CSRF 防御速记' && rendered.strong.includes('核心原则') && rendered.ordered === 2 && rendered.unordered === 1 && rendered.table === 3 && rendered.pre === 1 && rendered.quote === 1, JSON.stringify(rendered));
  check('assistant HTML is sanitized and code has copy button', rendered.scriptCount === 0 && rendered.imgCount === 0 && rendered.xss === 0 && rendered.copyButtons === 1, JSON.stringify({script:rendered.scriptCount,img:rendered.imgCount,xss:rendered.xss,copy:rendered.copyButtons}));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_chat_markdown.png');

  await c.cdp.eval(`document.getElementById('ds-messages').scrollTop = document.getElementById('ds-messages').scrollHeight`);
  await c.cdp.eval(`(() => { const all=document.querySelectorAll('#ds-messages [data-note-source="chat"]'); all[all.length-1].id='qa-last-answer'; })()`);
  await c.cdp.eval(selectionHelper);
  const sel = await c.cdp.eval(`window.__qaSelectNeedle('#qa-last-answer', '可高光片段')`);
  console.log('chat selection:', JSON.stringify(sel));
  check('assistant reply can be selected', sel.ok === true && sel.selected === '可高光片段');
  await delay(300);
  const bubble = await c.cdp.eval(`({hidden: document.getElementById('nb-selection-bubble')?.hidden, text: document.getElementById('nb-selection-bubble')?.innerText || ''})`);
  check('bubble appears inside assistant reply', bubble.hidden === false && bubble.text.includes('高光并记入笔记本'), JSON.stringify(bubble));
  await c.cdp.eval(`document.getElementById('nb-mark-button').click()`);
  await delay(300);
  const added = await c.cdp.eval(`(() => { const es=StudyTools.getEntries(); const hl=CSS.highlights.get('study-notes'); return {count:es.length, last:es[es.length-1], hlCount:hl?Array.from(hl).length:-1, hlText:hl?Array.from(hl).map(r=>r.toString()).join('|'):''}; })()`);
  console.log('chat entry:', JSON.stringify(added));
  check('assistant excerpt is saved to notebook and highlighted', added.count === 1 && added.last.source === 'chat' && added.last.text === '可高光片段' && added.last.key.startsWith('chat-') && added.hlCount === 1 && added.hlText === sel.selected, JSON.stringify({source:added.last?.source,text:added.last?.text,key:added.last?.key,hl:added.hlCount}));

  await c.cdp.eval(`document.getElementById('ds-clear-btn').click()`);
  await delay(250);
  const cleared = await c.cdp.eval(`({entries:StudyTools.getEntries().length, messages:document.querySelectorAll('#ds-messages .ds-msg').length, hlCount:(CSS.highlights.get('study-notes')?Array.from(CSS.highlights.get('study-notes')).length:0)})`);
  check('clearing chat drops live highlight but keeps notebook entry', cleared.entries === 1 && cleared.hlCount === 0 && cleared.messages >= 1, JSON.stringify(cleared));

  console.log('exceptions:', JSON.stringify(exceptions.slice(0, 4)));
  if (exceptions.length) failures++;
  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
