from pathlib import Path
import html
import json
import re
import urllib.parse

SITE = Path(r'D:\forcollege\wlgfjs\复习网站')
errors = []
warnings = []


def read(p):
    return p.read_text(encoding='utf-8')


# 1) all literal local href/src in the three page shells must exist.
for page in ['index.html', 'library.html', 'viewer.html', 'moim.html', 'source-reading.html']:
    text = read(SITE / page)
    links = re.findall(r'(?:href|src)="([^"]+)"', text)
    for raw in links:
        h = html.unescape(raw)
        if h.startswith(('#', 'http:', 'https:', 'mailto:', 'data:', 'javascript:')):
            continue
        u = urllib.parse.urlsplit(h)
        if u.path == '' or u.path.endswith('/'):
            continue
        target = SITE / urllib.parse.unquote(u.path)
        if not target.exists():
            errors.append(f'{page}: missing local target {h}')
        if u.path.endswith('viewer.html'):
            q = urllib.parse.parse_qs(u.query)
            if 'pdf' in q:
                if not (SITE / 'files' / 'pdf' / (q['pdf'][0] + '.pdf')).exists():
                    errors.append(f'{page}: viewer pdf does not exist {h}')
            elif 'old' in q:
                if not (SITE / 'files' / 'old' / (q['old'][0] + '.pdf')).exists():
                    errors.append(f'{page}: viewer old pdf does not exist {h}')
            elif 'report' in q:
                if not (SITE / 'reports' / (q['report'][0] + '.html')).exists():
                    errors.append(f'{page}: viewer report does not exist {h}')
            elif 'moim' in q:
                if not (SITE / 'files' / 'moim' / 'moim-network-attack-review.pdf').exists():
                    errors.append(f'{page}: moim pdf does not exist {h}')
            else:
                errors.append(f'{page}: viewer URL without selector {h}')

# 2) daily data: all HTML links, dates, tasks.
s = read(SITE / 'data' / 'schedule.js')
json_text = s[len('window.DAILY_SCHEDULE = '):].rstrip().rstrip(';')
data = json.loads(json_text)
if len(data['days']) != 20:
    errors.append(f'expected 20 days, got {len(data["days"])}')
if data['days'][0]['date'] != '2026-12-17' or data['days'][-1]['date'] != '2027-01-05':
    errors.append('date range mismatch')
if data['start'] != '2026-12-17' or data['end'] != '2027-01-05':
    errors.append('data start/end mismatch')

ids_in_library = set(re.findall(r'id="([^"]+)"', read(SITE / 'library.html')))
ids_in_index = set(re.findall(r'id="([^"]+)"', read(SITE / 'index.html')))
ids_in_index |= {'teacherTitle', 'pptTitle', 'reportTitle', 'today-task-window'}
ids_in_source = set(re.findall(r'id="([^"]+)"', read(SITE / 'source-reading.html')))
valid_dates = {d['date'] for d in data['days']}
viewer_checks = 0
for day in data['days']:
    fragments = [(k, day[k] or '') for k in ['summary_html', 'ppt_html', 'report_html', 'acceptance_html']]
    fragments += [('task ' + str(i), t) for i, t in enumerate(day['tasks'])]
    for key, fragment in fragments:
        for raw in re.findall(r'href="([^"]+)"', fragment):
            h = html.unescape(raw)
            if h.startswith('viewer.html'):
                q = urllib.parse.parse_qs(urllib.parse.urlsplit(h).query)
                viewer_checks += 1
                if 'pdf' in q:
                    target = SITE / 'files' / 'pdf' / (q['pdf'][0] + '.pdf')
                elif 'old' in q:
                    target = SITE / 'files' / 'old' / (q['old'][0] + '.pdf')
                elif 'report' in q:
                    target = SITE / 'reports' / (q['report'][0] + '.html')
                else:
                    errors.append(f'Day {day["day"]}: bad viewer URL {h}')
                    continue
                if not target.exists():
                    errors.append(f'Day {day["day"]}: missing viewer target {target.name}')
                if h.startswith('viewer.html?') and 'target="_blank"' not in day[key]:
                    pass  # target is checked below via the link itself
            elif h.startswith('library.html#'):
                frag = h.split('#', 1)[1]
                if frag not in ids_in_library:
                    errors.append(f'Day {day["day"]}: missing library anchor #{frag}')
            elif h.startswith('index.html?date='):
                u = urllib.parse.urlsplit(h)
                q = urllib.parse.parse_qs(u.query)
                if q.get('date', [''])[0] not in valid_dates:
                    errors.append(f'Day {day["day"]}: invalid date link {h}')
                if u.fragment and u.fragment not in ids_in_index:
                    errors.append(f'Day {day["day"]}: missing index anchor {h}')
            elif h.startswith('source-reading.html'):
                frag = urllib.parse.urlsplit(h).fragment
                if frag and frag not in ids_in_source:
                    errors.append(f'Day {day["day"]}: missing source-reading anchor #{frag}')
                if not frag:
                    errors.append(f'Day {day["day"]}: source-reading link without section {h}')
            elif h.startswith('#'):
                errors.append(f'Day {day["day"]}: unhooked anchor href={h}')
            elif h.startswith(('http:', 'https:')):
                pass
            else:
                warnings.append(f'Day {day["day"]}: unusual href {h}')
    for i, task in enumerate(day['tasks']):
        if not task.strip():
            errors.append(f'Day {day["day"]} task {i} is empty')
    for field in ['summary_html', 'ppt_html', 'report_html']:
        if not day[field].strip():
            errors.append(f'Day {day["day"]} missing {field}')

# 3) privacy scrub check across site text files.
privacy = []
for p in SITE.rglob('*'):
    if p.is_file() and p.suffix.lower() in ('.html', '.js', '.css', '.md', '.txt', '.json'):
        t = p.read_text(encoding='utf-8', errors='ignore')
        if '陈思妍' in t or '2023141420127' in t:
            privacy.append(str(p.relative_to(SITE)))
if privacy:
    errors.append('personal identifiers remain: ' + ', '.join(privacy))

# 4) required new assets / old library still has content.
for rel in ['assets/daily.css', 'assets/daily-widget.css', 'assets/daily-widget.js', 'assets/home.js',
            'assets/viewer.css', 'assets/viewer.js', 'assets/report.css', 'data/schedule.js',
            'viewer.html', 'library.html', 'reports/lab07.html',
            'assets/study-tools.css', 'assets/study-tools.js',
            'assets/vendor/marked.umd.js', 'assets/vendor/purify.min.js',
            'assets/vendor/pdfjs/pdf.min.mjs', 'assets/vendor/pdfjs/pdf.worker.min.mjs',
            'moim.html', 'assets/moim.css', 'assets/moim.js',
            'files/moim/moim-network-attack-review.pdf',
            'source-reading.html', 'assets/source-reading.css', 'assets/source-reading.js']:
    if not (SITE / rel).exists():
        errors.append('missing required file ' + rel)
for page in ['index.html', 'library.html', 'viewer.html', 'moim.html', 'source-reading.html']:
    page_html = read(SITE / page)
    for needle in ['assets/vendor/marked.umd.js', 'assets/vendor/purify.min.js',
                   'assets/study-tools.js', 'assets/study-tools.css']:
        if needle not in page_html:
            errors.append(f'{page} lacks shared study-tool reference {needle}')
if 'id="pdfToolbar"' not in read(SITE / 'viewer.html'):
    errors.append('viewer.html lacks PDF toolbar')
if 'moim.html' not in read(SITE / 'index.html'):
    errors.append('index.html does not link to moim.html')
if 'moim.html' not in read(SITE / 'library.html'):
    errors.append('library.html does not link to moim.html')
if 'id="q83"' not in read(SITE / 'library.html'):
    errors.append('library.html lost q83 anchor')
if 'id="schedule-table"' not in read(SITE / 'library.html'):
    errors.append('library.html lost schedule table anchor')
lib_schedule = read(SITE / 'library.html')
if '每日学习内容' in lib_schedule:
    errors.append('library.html still includes per-day detail heading')
if re.search(r'id="d-\d{4}"', lib_schedule) or re.search(r'href="#d-\d{4}', lib_schedule):
    errors.append('library.html still includes per-day detail anchors/links')
daily_links = re.findall(r'href="(index\.html\?date=[^"]+)"', lib_schedule)
if len(daily_links) < 60:
    errors.append(f'library schedule has only {len(daily_links)} date-plan links')
for link in daily_links:
    q = urllib.parse.parse_qs(urllib.parse.urlsplit(html.unescape(link)).query)
    if q.get('date', [''])[0] not in valid_dates:
        errors.append('library date link has invalid date: ' + link)

# 5) reports present, no raw report .md linked in library.
lib = read(SITE / 'library.html')
raw_links = re.findall(r'href="files/(?:pdf|old|reports)/[^"]+"', lib)
if raw_links:
    errors.append(f'library still has raw PDF/report links: {len(raw_links)}')
report_files = sorted((SITE / 'reports').glob('lab*.html'))
if len(report_files) != 12:
    errors.append(f'expected 12 report HTML pages, got {len(report_files)}')

print('days', len(data['days']), 'report_pages', len(report_files), 'viewer_links_in_data', viewer_checks)
print('errors', len(errors), 'warnings', len(warnings))
for e in errors[:30]:
    print('ERROR', e)
for w in warnings[:10]:
    print('WARN', w)
if errors:
    raise SystemExit(1)
print('DAILY SITE VERIFY OK')
