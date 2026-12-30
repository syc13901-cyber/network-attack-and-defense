import { launchChrome, delay } from './cdp_helpers.mjs';
import fs from 'node:fs/promises';

const BASE = process.env.QA_BASE || 'http://127.0.0.1:8777/';
let failures = 0;
function check(label, cond, detail = '') { if (!cond) failures++; console.log((cond ? 'PASS ' : 'FAIL ') + label + (detail ? ' :: ' + detail : '')); }
const c = await launchChrome({ width: 1600, height: 1100 });
try {
  await c.cdp.navigate(BASE, 1300);
  console.log('today:', await c.cdp.eval(`JSON.stringify({iso: DailyWidget.dateISO(), today: DailyWidget.getToday().day.day, active: DailyWidget.getActiveInfo().day.date})`));
  const baseState = await c.cdp.eval(`(() => ({
    title: document.title, day: document.querySelector('.today-day')?.textContent,
    heroTitle: document.querySelector('.today-title')?.textContent,
    select: document.getElementById('daySelect')?.value,
    options: document.querySelectorAll('#daySelect option').length,
    selectedLabel: document.querySelector('#daySelect option:checked')?.textContent,
    taskTitle: document.querySelector('.tn-head-title')?.textContent,
    note: document.querySelector('.today-note')?.textContent || '',
    todayLinkHidden: document.getElementById('dayTodayLink')?.hidden,
    prevHidden: !document.querySelector('.day-step[href]'),
    teacher: document.querySelector('#teacherTitle')?.textContent,
    viewerLink: document.querySelector('a[href^="viewer.html"]')?.getAttribute('href')
  }))()`);
  console.log('default state:', JSON.stringify(baseState));
  const actualISO = await c.cdp.eval(`DailyWidget.dateISO()`);
  check('defaults to actual Shanghai date', baseState.select === actualISO && baseState.day === 'Day ' + String(await c.cdp.eval(`DailyWidget.getToday().day.day`)).padStart(2, '0'), actualISO + ' / ' + baseState.day);
  check('date switcher has all 20 dates and starts on today', baseState.options === 20 && baseState.todayLinkHidden && baseState.selectedLabel.includes('今天'), baseState.selectedLabel);
  check('task window follows actual today title', baseState.taskTitle.startsWith('今日任务') && baseState.teacher === '出题老师总结');

  // Change the dropdown to Day 06 (light day) and wait for navigation.
  await c.cdp.eval(`(() => { const s=document.getElementById('daySelect'); s.value='2026-12-22'; s.dispatchEvent(new Event('change', {bubbles:true})); })()`);
  await delay(1600);
  const day6 = await c.cdp.eval(`(() => ({
    search: location.search,
    day: document.querySelector('.today-day')?.textContent,
    heroTitle: document.querySelector('.today-title')?.textContent,
    kicker: document.querySelector('.today-kicker')?.textContent,
    chips: [...document.querySelectorAll('.today-chip')].map(x=>x.textContent),
    note: document.querySelector('.today-note')?.textContent || '',
    select: document.getElementById('daySelect')?.value,
    taskTitle: document.querySelector('.tn-head-title')?.textContent,
    taskCount: document.querySelectorAll('.tn-task').length,
    todayLinkHidden: document.getElementById('dayTodayLink')?.hidden,
    prevHref: document.querySelector('.day-step[href]')?.getAttribute('href') || '',
    stepHrefs: [...document.querySelectorAll('.day-step[href]')].map(a=>a.getAttribute('href')),
    viewerLink: document.querySelector('.day-article a[href*="viewer.html"]')?.href || '',
    summaryStart: document.querySelector('.teacher-section .rich')?.innerText.slice(0, 140) || ''
  }))()`);
  console.log('day6 state:', JSON.stringify(day6));
  check('dropdown changes date to Day 06', day6.search === '?date=2026-12-22' && day6.day === 'Day 06' && day6.select === '2026-12-22', day6.heroTitle);
  check('light day chips and title show study day', day6.chips.includes('轻量日') && day6.kicker.startsWith('STUDY DAY'), day6.kicker);
  check('non-today view shows not-today note and back-to-today link', day6.note.includes('不是今天') && !day6.todayLinkHidden, day6.note);
  check('task window switches to selected day tasks', day6.taskTitle.startsWith('当日任务') && day6.taskTitle.includes('Day 06') && day6.taskCount === 6, day6.taskTitle);
  check('prev/next links point to adjacent dates', day6.stepHrefs.includes('?date=2026-12-21') && day6.stepHrefs.includes('?date=2026-12-23'), JSON.stringify(day6.stepHrefs));
  check('viewer links carry selected date', day6.viewerLink.includes('viewer.html?') && day6.viewerLink.includes('date=2026-12-22'), day6.viewerLink);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_day06.png');

  // Check that a viewer opened from a selected day shows that day's tasks and returns to the same date.
  await c.cdp.navigate(new URL(day6.viewerLink, BASE).href, 1800);
  const viewer = await c.cdp.eval(`(() => ({
    title: document.title,
    taskTitle: document.querySelector('.tn-head-title')?.textContent,
    taskCount: document.querySelectorAll('.tn-task').length,
    backHref: document.querySelector('.viewer-back')?.getAttribute('href'),
    dateParam: new URLSearchParams(location.search).get('date'),
    frameSrc: document.querySelector('.viewer-frame')?.src
  }))()`);
  console.log('viewer from day6:', JSON.stringify(viewer));
  check('viewer keeps selected-day task window', viewer.taskTitle.startsWith('当日任务') && viewer.taskTitle.includes('Day 06') && viewer.taskCount === 6);
  check('viewer back link keeps date', viewer.backHref === './?date=2026-12-22', viewer.backHref);

  // Hash link from the schedule's "总结" column should scroll to the summary after dynamic rendering.
  await c.cdp.navigate(BASE + '?date=2026-12-23#teacherTitle', 1400);
  const hashState = await c.cdp.eval(`({day: document.querySelector('.today-day')?.textContent, top: document.getElementById('teacherTitle')?.getBoundingClientRect().top, scrollY: window.scrollY})`);
  console.log('hash target:', JSON.stringify(hashState));
  check('date + section anchor opens and scrolls to that day summary', hashState.day === 'Day 07' && Number.isFinite(hashState.top) && hashState.top < 300 && hashState.scrollY > 0, JSON.stringify(hashState));

  // Library: overall schedule only, and table points to daily pages.
  await c.cdp.navigate(BASE + 'library.html', 1600);
  const library = await c.cdp.eval(`(() => {
    const s=document.getElementById('schedule');
    return {
      hasDailyDetails: s?.innerText.includes('每日学习内容') || false,
      dayAnchors: document.querySelectorAll('[id^="d-"]').length,
      dayAnchorLinks: [...document.querySelectorAll('a[href]')].filter(a=>a.getAttribute('href').startsWith('#d-')).length,
      indexDateLinks: s ? s.querySelectorAll('a[href*="index.html?date="]').length : 0,
      rowLinks: [...(s?.querySelectorAll('a[href*="index.html?date="]') || [])].slice(0, 4).map(a=>a.getAttribute('href')),
      heading: s?.querySelector('h2')?.textContent || '',
      textLength: s?.innerText.length || 0,
      hasScheduleTable: !!s?.querySelector('#schedule-table'),
      lastReminder: s?.innerText.includes('最后提醒') || false,
      taskTitle: document.querySelector('.tn-head-title')?.textContent || ''
    };
  })()`);
  console.log('library:', JSON.stringify(library));
  check('library schedule has no per-day details or day anchors', !library.hasDailyDetails && library.dayAnchors === 0 && library.dayAnchorLinks === 0, JSON.stringify({hasDailyDetails:library.hasDailyDetails,dayAnchors:library.dayAnchors,dayAnchorLinks:library.dayAnchorLinks}));
  check('library overall table links to daily date pages', library.indexDateLinks >= 60 && library.rowLinks.every(h => h.startsWith('index.html?date=')), JSON.stringify(library.rowLinks));
  check('library keeps overall table and final reminder only', library.heading.includes('二十天冲刺总日程') && library.hasScheduleTable && library.lastReminder, library.heading);
  await c.cdp.screenshot('D:/forcollege/wlgfjs/_build/qa_library_overall.png');

  // Default remains today when there is no query date.
  await c.cdp.navigate(BASE, 1200);
  const defaultAgain = await c.cdp.eval(`({select: document.getElementById('daySelect')?.value, taskTitle: document.querySelector('.tn-head-title')?.textContent})`);
  check('visiting bare URL returns to today', defaultAgain.select === actualISO && defaultAgain.taskTitle.startsWith('今日任务'), JSON.stringify(defaultAgain));

  console.log('FAILURES', failures);
  if (failures) process.exitCode = 1;
} finally {
  await c.cdp.close(); await delay(250); try { c.proc.kill(); } catch {}
  await fs.rm(c.profile, { recursive: true, force: true }).catch(() => {});
}
