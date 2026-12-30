import re
from pathlib import Path

p = Path(r'D:\forcollege\wlgfjs\90+备考\01_12月17日-1月5日_20天冲刺日程.md')
t = p.read_text(encoding='utf-8')


def expand(m):
    start, end, anchor = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if start != anchor:
        raise ValueError(m.group(0))
    return ' '.join(f'[Q{i}](#q{i})' for i in range(start, end + 1))


t2 = re.sub(r'\[Q(\d+)–Q(\d+)\]\(#q(\d+)\)', expand, t)
t2 = t2.replace('[Q18、Q22、Q23](#q18)', '[Q18](#q18)、[Q22](#q22)、[Q23](#q23)')
t2 = t2.replace('[Q18/Q22/Q23](#q18)', '[Q18](#q18)/[Q22](#q22)/[Q23](#q23)')
p.write_text(t2, encoding='utf-8')
print('expanded', len(t2) - len(t))
