import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = 'https://syc13901-cyber.github.io/wlgfjs-review-2026-m7igcb/';
const c = await launchChrome({ width: 1200, height: 800 });
try {
  await c.cdp.navigate(BASE, 1200);
  const result = await c.cdp.eval(`(async () => {
    try {
      const res = await fetch('https://api.deepseek.com/chat/completions', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer sk-invalid-wlgfjs-probe'},
        body: JSON.stringify({model: 'deepseek-chat', messages: [{role: 'user', content: 'ping'}], max_tokens: 1})
      });
      const txt = await res.text();
      return {status: res.status, ok: res.ok, text: txt.slice(0, 160)};
    } catch (e) { return {error: String(e)}; }
  })()`);
  console.log(JSON.stringify(result));
  if (result.status !== 401) process.exitCode = 1;
  if (!/Authentication Fails/.test(result.text || '')) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
