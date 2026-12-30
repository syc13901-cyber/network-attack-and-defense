import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const c = await launchChrome({ width: 1600, height: 1100 });
try {
  await c.cdp.navigate('http://127.0.0.1:8777/?date=2026-12-22', 1200);
  await c.cdp.eval(`localStorage.removeItem('wlgfjs:notebook:v1'); localStorage.removeItem('wlgfjs:highlights:v1'); location.reload()`);
  await delay(1000);
  await c.cdp.eval(`(() => {
    const root=document.getElementById('teacherBody'); const total=root.textContent; const needle='CSRF 防御：Anti-CSRF Token'; const start=total.indexOf(needle); const end=start+needle.length;
    let walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT),pos=0,sn,so,en,eo;
    while(walker.nextNode()){const n=walker.currentNode,next=pos+n.nodeValue.length;if(!sn&&start>=pos&&start<=next){sn=n;so=start-pos;}if(end>=pos&&end<=next){en=n;eo=end-pos;break;}pos=next;}
    const r=document.createRange();r.setStart(sn,so);r.setEnd(en,eo);const sel=getSelection();sel.removeAllRanges();sel.addRange(r);document.dispatchEvent(new Event('selectionchange'));
  })()`);
  await delay(300);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_split_bubble.png');
  await c.cdp.eval(`document.getElementById('nb-highlight-button').click(); document.getElementById('nb-notebook-button').click();`);
  await delay(200);
  await c.cdp.eval(`document.getElementById('notebook-fab').click()`);
  await delay(200);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_split_tabs_notebook.png');
  await c.cdp.eval(`document.getElementById('nb-tab-highlights').click()`);
  await delay(200);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_split_tabs_highlight.png');
  console.log(await c.cdp.eval(`JSON.stringify({nb:StudyTools.getNotebook().length,hl:StudyTools.getHighlights().length})`));
} finally { await c.cdp.close(); await delay(200); try{c.proc.kill();}catch{} await fs.rm(c.profile,{recursive:true,force:true}).catch(()=>{}); }
