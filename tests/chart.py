"""Draws docs/speed.svg from the output of bench.py: python3 tests/chart.py bench.txt > docs/speed.svg"""
import sys
D = {}
for l in open(sys.argv[1]):
    p = l.split()
    for t in ('bloodhook', 'lefthook', 'hk', 'prek'):
        if t in p and len(p) >= 6: D[l[:18].strip(), t] = [float(x) for x in p[-4:]]
INK, SOFT, BG, RED, GRAY, LINE = '#f6eeee', '#b3a6a8', '#140b0d', '#dc1f3a', '#7d7678', '#33262a'
PANELS = [('Six jobs on changed files', 'milliseconds, 2,000 files', '6 file jobs', 0), ('A whole git commit', 'milliseconds, 2,000 files', 'git commit', 0),
          ('CPU time for that commit', 'milliseconds, all cores', 'git commit', 2), ('Peak memory in that commit', 'megabytes, largest process', 'git commit', 3)]
W, H, PW = 960, 610, 408
o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t d" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif">',
     '<title id="t">bloodhook compared with lefthook, hk and prek</title>', '<desc id="d">' + '; '.join(f'{a}: ' + ', '.join(f'{t} {D[c, t][i]:.0f}' for t in ('bloodhook', 'prek', 'hk', 'lefthook')) for a, _, c, i in PANELS) + '. Lower is better.</desc>',
     f'<rect width="{W}" height="{H}" rx="14" fill="{BG}"/>', f'<path d="M48 36c7 11 13 18 13 26a13 13 0 0 1-26 0c0-8 6-15 13-26Z" fill="{RED}"/>',
     f'<text x="76" y="58" font-size="26" font-weight="700" fill="{INK}">bloodhook</text>', f'<text x="76" y="80" font-size="14" fill="{SOFT}">Shorter is better. Same jobs, same files, every tool running them in parallel.</text>']
for n, (title, sub, case, i) in enumerate(PANELS):
    x, y = 36 + (n % 2) * (PW + 72), 124 + (n // 2) * 226
    rows = sorted(('bloodhook', 'lefthook', 'hk', 'prek'), key=lambda t: D[case, t][i])
    top = max(D[case, t][i] for t in rows)
    o += [f'<text x="{x}" y="{y}" font-size="17" font-weight="600" fill="{INK}">{title}</text>', f'<text x="{x}" y="{y + 20}" font-size="13" fill="{SOFT}">{sub}</text>']
    for k, t in enumerate(rows):
        v = D[case, t][i]; w = (PW - 84 - 48) * v / top; by = y + 38 + k * 36; bx = x + 84; me = t == 'bloodhook'
        o += [f'<text x="{x}" y="{by + 16}" font-size="14" font-weight="{700 if me else 400}" fill="{INK if me else SOFT}">{t}</text>',
              f'<path d="M{bx} {by}h{w - 4:.1f}a4 4 0 0 1 4 4v14a4 4 0 0 1-4 4h-{w - 4:.1f}Z" fill="{RED if me else GRAY}"/>',
              f'<text x="{bx + w + 8:.1f}" y="{by + 16}" font-size="14" font-weight="{700 if me else 400}" fill="{INK if me else SOFT}">{v:.0f}</text>']
    o.append(f'<path d="M{x + 84.5} {y + 32}v146" stroke="{LINE}"/>')
o += [f'<text x="36" y="{H - 34}" font-size="12.5" fill="{SOFT}">Medians of 30 rounds in random order on a busy Apple M4 Pro, macOS. Tool overhead only: the jobs are tiny.</text>',
      f'<text x="36" y="{H - 16}" font-size="12.5" fill="{SOFT}">bloodhook 0.0.1 alpha, lefthook 2.3.3, hk 2.18.0, prek 0.6.2</text>', '</svg>']
print('\n'.join(o))
