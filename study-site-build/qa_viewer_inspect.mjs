import { launchChrome, delay } from './cdp_helpers.mjs';

const c = await launchChrome();
try {
  await c.cdp.navigate('http://127.0.0.1:8777/viewer.html?pdf=p01&page=32', 1500);
  await delay(6000);
  console.log('title', await c.cdp.eval('document.title'));
  console.log('iframe', await c.cdp.eval(`(() => { const f=document.querySelector('.viewer-frame'); return f ? {src:f.src, ready:f.contentDocument?.readyState, html:f.contentDocument?.body?.innerHTML?.slice(0,1000), text:f.contentDocument?.body?.innerText?.slice(0,500)} : null; })()`));
  console.log('frames', await c.cdp.send('Page.getFrameTree').then((x) => JSON.stringify(x).slice(0,2000)));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_viewer_cdp.png');
  console.log('screenshot saved');
} finally {
  await c.cdp.close();
  await delay(300);
  try { c.proc.kill(); } catch {}
}
