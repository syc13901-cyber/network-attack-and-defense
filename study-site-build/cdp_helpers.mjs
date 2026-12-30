import { spawn } from 'node:child_process';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';

export const CHROME = 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe';
export const delay = (ms) => new Promise((r) => setTimeout(r, ms));

export async function launchChrome({ port = 9336, width = 1600, height = 1100 } = {}) {
  const profile = await fs.mkdtemp(path.join(os.tmpdir(), 'wlgfjs-qa-'));
  const proc = spawn(CHROME, [
    '--headless=new',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--remote-debugging-port=' + port,
    '--remote-allow-origins=*',
    '--user-data-dir=' + profile,
    '--window-size=' + width + ',' + height,
    'about:blank'
  ], { stdio: 'ignore' });
  let version = null;
  for (let i = 0; i < 100; i++) {
    try {
      version = await fetch(`http://127.0.0.1:${port}/json/version`).then((r) => r.json());
      if (version) break;
    } catch {}
    await delay(150);
  }
  if (!version) throw new Error('Chrome DevTools endpoint did not start');
  const targets = await fetch(`http://127.0.0.1:${port}/json/list`).then((r) => r.json());
  const target = targets.find((t) => t.type === 'page') || targets[0];
  if (!target) throw new Error('no page target');
  const cdp = new CDP(target.webSocketDebuggerUrl);
  await cdp.ready();
  await cdp.send('Page.enable');
  await cdp.send('Runtime.enable');
  await cdp.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
  return { proc, profile, port, cdp };
}

export class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    this.opened = new Promise((resolve, reject) => {
      this.ws.onopen = resolve;
      this.ws.onerror = () => reject(new Error('websocket error'));
    });
    this.ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      if (msg.id && this.pending.has(msg.id)) {
        const p = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) p.reject(new Error(JSON.stringify(msg.error)));
        else p.resolve(msg.result);
      } else if (msg.method) {
        const arr = this.listeners.get(msg.method) || [];
        for (const fn of arr.slice()) fn(msg.params);
      }
    };
  }
  async ready() { await this.opened; }
  send(method, params = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  once(method, timeout = 30000) {
    return new Promise((resolve, reject) => {
      const arr = this.listeners.get(method) || [];
      let timer;
      const fn = (params) => {
        clearTimeout(timer);
        const idx = arr.indexOf(fn);
        if (idx >= 0) arr.splice(idx, 1);
        resolve(params);
      };
      arr.push(fn);
      this.listeners.set(method, arr);
      timer = setTimeout(() => {
        const idx = arr.indexOf(fn);
        if (idx >= 0) arr.splice(idx, 1);
        reject(new Error('timed out waiting for ' + method));
      }, timeout);
    });
  }
  async eval(expression, awaitPromise = true) {
    const res = await this.send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise });
    if (res.exceptionDetails) throw new Error('JS exception: ' + JSON.stringify(res.exceptionDetails));
    return res.result?.value;
  }
  async navigate(url, waitMs = 1200) {
    const loaded = this.once('Page.loadEventFired', 30000).catch(() => null);
    await this.send('Page.navigate', { url });
    await loaded;
    await delay(waitMs);
  }
  async screenshot(file) {
    const res = await this.send('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    await fs.writeFile(file, Buffer.from(res.data, 'base64'));
  }
  async close() {
    try { await this.send('Browser.close'); } catch {}
    try { this.ws.close(); } catch {}
  }
}
