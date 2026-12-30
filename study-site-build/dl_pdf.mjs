import fs from 'node:fs';
import path from 'node:path';

const root = 'D:/forcollege/wlgfjs';
const pptDir = path.join(root, '课程PPT/2026新版PPT');
const pdfDir = path.join(root, '课程PPT/2026新版PPT-PDF');
const statusDir = path.join(root, '课程PPT/.status');
const manifest = JSON.parse(fs.readFileSync(path.join(root, '课程PPT/download_manifest.json'), 'utf8'));
fs.mkdirSync(pdfDir, { recursive: true });

const seen = new Set();
const entries = [];
for (const m of manifest) {
  if (!m.savedName || !m.savedName.toLowerCase().endsWith('.pptx')) continue;
  if (!fs.existsSync(path.join(pptDir, m.savedName))) continue;
  if (seen.has(m.savedName)) continue;
  seen.add(m.savedName);
  entries.push(m);
}
console.log('pptx entries', entries.length);

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36 Edg/159.0.0.0';
let ok = 0, skip = 0, fail = 0;
for (const [i, m] of entries.entries()) {
  const sf = path.join(statusDir, m.objectid + '.json');
  const out = path.join(pdfDir, m.savedName.replace(/\.pptx$/i, '.pdf'));
  if (fs.existsSync(out) && fs.statSync(out).size > 100000) { console.log(`[${i+1}/${entries.length}] exists ${path.basename(out)}`); skip++; continue; }
  let status;
  try { status = JSON.parse(fs.readFileSync(sf, 'utf8')); } catch (e) { console.log('no status', m.savedName, e.message); fail++; continue; }
  if (!status.pdf) { console.log('no pdf link', m.savedName); fail++; continue; }
  try {
    const r = await fetch(status.pdf, { headers: { 'User-Agent': UA, 'Referer': 'https://mooc1.chaoxing.com/' } });
    const ct = r.headers.get('content-type') || '';
    const b = Buffer.from(await r.arrayBuffer());
    if (!r.ok || !ct.includes('pdf') || b.slice(0,4).toString() !== '%PDF') throw new Error(`HTTP ${r.status} ${ct} ${b.length}`);
    fs.writeFileSync(out, b);
    console.log(`[${i+1}/${entries.length}] saved ${path.basename(out)} ${b.length}`);
    ok++;
  } catch (e) {
    console.log(`[${i+1}/${entries.length}] FAIL ${m.savedName}: ${e.message}`);
    fail++;
  }
}
console.log(`DONE ok=${ok} skip=${skip} fail=${fail}`);
