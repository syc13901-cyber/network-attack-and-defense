import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';
const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
const c = await launchChrome({ width: 1600, height: 1100 });
const exceptions = [];
c.cdp.listeners.set('Runtime.exceptionThrown', [(p) => {
  exceptions.push(p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || 'exception');
}]);
try {
  await c.cdp.navigate(BASE + '?date=2026-12-22', 1800);
  console.log('main:', JSON.stringify(await c.cdp.eval(`({
    hasStudyTools: !!window.StudyTools,
    highlightSupported: window.StudyTools && window.StudyTools.highlightSupported,
    hasMarked: !!window.marked, hasPurify: !!window.DOMPurify,
    notebookFab: !!document.getElementById('notebook-fab'),
    notebookPanelHidden: document.getElementById('notebook-panel')?.hidden,
    teacherRoot: document.querySelector('[data-note-source="summary"]')?.id,
    teacherRootKey: document.querySelector('[data-note-source="summary"]')?.getAttribute('data-note-key'),
    title: document.title
  })`)));
  await c.cdp.navigate(BASE + 'viewer.html?pdf=p01&page=32&date=2026-12-22', 2000);
  await delay(5000);
  console.log('pdf:', JSON.stringify(await c.cdp.eval(`({
    title: document.title,
    toolbarHidden: document.getElementById('pdfToolbar')?.hidden,
    pageCount: document.getElementById('pdfPageCount')?.textContent,
    pageInput: document.getElementById('pdfPageInput')?.value,
    zoom: document.getElementById('pdfZoomLabel')?.textContent,
    canvas: (() => { const c=document.querySelector('.pdf-canvas'); return c?{w:c.width,h:c.height,cssW:c.style.width, cssH:c.style.height}:null; })(),
    textLayer: (() => { const t=document.querySelector('.textLayer'); return t?{spans:t.querySelectorAll('span').length, text:t.textContent.slice(0,80), key:t.getAttribute('data-note-key')}:null; })(),
    errorText: document.querySelector('.viewer-error')?.textContent || '',
    viewerClass: document.getElementById('viewerMain')?.className,
    bodyClass: document.body.className
  })`)));
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_pdfjs_smoke.png');

  await c.cdp.navigate(BASE + 'viewer.html?report=lab02&date=2026-12-22', 1600);
  await delay(500);
  console.log('report:', JSON.stringify(await c.cdp.eval(`({
    title: document.title,
    reportRoot: !!document.querySelector('.viewer-report .report-doc'),
    reportRootKey: document.querySelector('.viewer-report .report-doc')?.getAttribute('data-note-key'),
    hasIframe: !!document.querySelector('iframe'),
    viewerClass: document.getElementById('viewerMain')?.className,
    bodyClass: document.body.className
  })`)));
  console.log('exceptions:', JSON.stringify(exceptions.slice(0, 8)));
  console.log('FAILURES', exceptions.length ? 1 : 0);
} finally {
  await c.cdp.close(); await delay(200); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
