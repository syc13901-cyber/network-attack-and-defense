from pathlib import Path

p = Path(r'D:\forcollege\wlgfjs\90+备考\04_全考点自测清单.md')
lines = p.read_text(encoding='utf-8').splitlines()
start = next(i for i, line in enumerate(lines) if line.startswith('| 轮次 | 日期 |'))
end = next(i for i in range(start, len(lines)) if not lines[i].startswith('|'))
new = [
    '| 检查点 | 第1章% | 第2章% | 第3章% | 第4章% | 第5章% | 第6章% | 第7章% | 最低两章 → 明天补 |',
    '|---|---:|---:|---:|---:|---:|---:|---:|---|',
    '| 12.21 |  |  |  |  |  |  |  |  |',
    '| 12.26 |  |  |  |  |  |  |  |  |',
    '| 12.29 |  |  |  |  |  |  |  |  |',
    '| 1.1 |  |  |  |  |  |  |  |  |',
    '| 1.4 |  |  |  |  |  |  |  |  |',
]
lines[start:end] = new
p.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('replaced lines', start + 1, 'to', end)
