"""Times hook runners in turn, in random order, in throwaway repos.

usage: python3 tests/bench.py ROUNDS NAME=PATH...    NAME: bloodhook, lefthook, hk or prek
"""
import atexit, json, os, random, shutil, statistics as st, subprocess, sys, tempfile, time

if len(sys.argv) < 3: sys.exit(__doc__)
MAC = sys.platform == 'darwin'
ROUNDS = int(sys.argv[1])
TOOLS = dict(a.split('=', 1) for a in sys.argv[2:])
WORK = os.path.realpath(tempfile.mkdtemp(prefix='hookbench-'))
atexit.register(shutil.rmtree, WORK, True)
CMD = {'lefthook': 'lefthook', 'bloodhook': 'lefthook', 'hk': 'hk', 'prek': 'prek'}
RUN = {'lefthook': ['run', 'pre-commit'], 'bloodhook': ['run', 'pre-commit'], 'hk': ['run', 'pre-commit'], 'prek': ['run']}


def env(tool):
    e = {k: v for k, v in os.environ.items() if k in ('TMPDIR', 'USER', 'LANG')}
    home = f'{WORK}/home-{tool}'
    os.makedirs(home, exist_ok=True)
    e.update(HOME=home, PATH=f'{WORK}/bin-{tool}:{os.environ["PATH"]}', GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1',
             GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@a', GIT_COMMITTER_NAME='a', GIT_COMMITTER_EMAIL='a@a')
    return e


def config(tool, jobs):
    """jobs: name, file pattern or None, command."""
    if tool in ('lefthook', 'bloodhook'):
        rows = ''.join(f'    - {{name: {n}, {f"glob: {json.dumps(g)}, " if g else ""}run: {json.dumps(c + (" {staged_files}" if g else ""))}}}\n' for n, g, c in jobs)
        return 'lefthook.yml', 'pre-commit:\n  parallel: true\n  jobs:\n' + rows
    if tool == 'hk':
        rows = ''.join(f'      ["{n}"] {{ {f"glob = {json.dumps(g)}; " if g else ""}check = {json.dumps(c + (" {{files}}" if g else ""))} }}\n' for n, g, c in jobs)
        return 'hk.pkl', 'amends "hk:/Config.pkl"\nhooks {\n  ["pre-commit"] {\n    steps {\n' + rows + '    }\n  }\n}\n'
    rows = ''.join(f'      - {{id: {n}, name: {n}, language: system, entry: {json.dumps(c)}, priority: 0, require_serial: true, ' + (f'files: {json.dumps(g.replace("*", ".*").replace(".*.", ".*[.]") + "$")}' if g else 'pass_filenames: false') + '}\n' for n, g, c in jobs)
    return '.pre-commit-config.yaml', 'repos:\n  - repo: local\n    hooks:\n' + rows


def make(tool, name, jobs, files):
    d, e = f'{WORK}/{tool}-{name}', env(tool)
    os.makedirs(d)
    sh = lambda c: subprocess.run(c, shell=True, cwd=d, env=e, capture_output=True, text=True)
    sh('git init -q -b main')
    for i in range(files):
        os.makedirs(f'{d}/src/{i % 20}', exist_ok=True)
        open(f'{d}/src/{i % 20}/f{i}.ts', 'w').write('x\n')
    f, text = config(tool, jobs)
    open(f'{d}/{f}', 'w').write(text)
    # Git rereads every file as young as its index. Real repos have old files, so make these old too.
    sh('find . -path ./.git -prune -o -type f -exec touch -t 202001010000 {} +; git add -A; git commit -qm i')
    r = sh(CMD[tool] + ' install')
    assert r.returncode == 0, (tool, r.stderr)
    sh('for i in 1 2 3 4 5; do echo y >> src/$i/f$i.ts; done; git add -A')
    return d, e


for t, p in TOOLS.items():
    os.makedirs(f'{WORK}/bin-{t}')
    shutil.copy(os.path.realpath(p), f'{WORK}/bin-{t}/{CMD[t]}')
two = [('a', None, 'true'), ('b', None, 'true')]
six = [(f'j{i}', '*.ts', 'ls') for i in range(6)] + [('css', '*.css', 'ls')]
CASES = {'2 tiny jobs': (two, 50, 'run'), '6 file jobs': (six, 2000, 'run'), 'git commit': (six, 2000, 'commit'), 'commit, no hooks': (six, 2000, 'bare')}
DIRS = {(t, n): make(t, n.replace(' ', '_').replace(',', ''), j, f) for n, (j, f, _) in CASES.items() for t in TOOLS}

# Prove that each tool runs each job with the right files.
for t in TOOLS:
    d, e = make(t, 'proof', [(f'p{i}', '*.ts', f'sh -c \'printf "%s\\n" "$@" > {WORK}/mark-{t}-{i}\' x') for i in range(3)], 20)
    r = subprocess.run([CMD[t], *RUN[t]], cwd=d, env=e, capture_output=True, text=True, executable=f'{WORK}/bin-{t}/{CMD[t]}')
    for i in range(3):
        got = sorted(open(f'{WORK}/mark-{t}-{i}').read().split()) if os.path.exists(f'{WORK}/mark-{t}-{i}') else None
        assert got == [f'src/{k}/f{k}.ts' for k in range(1, 6)], (t, i, got, r.stdout[-500:], r.stderr[-500:])

T = {k: [] for k in DIRS}
for _ in range(ROUNDS + 1):
    order = list(DIRS)
    random.shuffle(order)
    for k in order:
        (d, e), mode = DIRS[k], CASES[k[1]][2]
        if mode != 'run': subprocess.run('echo z >> src/1/f1.ts; git add -A', shell=True, cwd=d, env=e)
        exe = f'{WORK}/bin-{k[0]}/{CMD[k[0]]}' if mode == 'run' else shutil.which('git')
        argv = [exe, *RUN[k[0]]] if mode == 'run' else ['git', 'commit', '-qm', 'x'] + (['--no-verify'] if mode == 'bare' else [])
        if mode == 'bare': e = {**e, 'LEFTHOOK': '0', 'HK': '0'}
        t = time.perf_counter()
        p = subprocess.Popen(argv, executable=exe, cwd=d, env=e, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        _, status, u = os.wait4(p.pid, 0)
        ms = (time.perf_counter() - t) * 1e3
        p.returncode = status
        assert status == 0, (k, status)
        T[k].append((ms, (u.ru_utime + u.ru_stime) * 1e3, u.ru_maxrss / 1e6))
print(f'{"":18}{"":11}{"median ms":>10}{"min ms":>9}{"CPU ms":>9}' + (f'{"MB":>7}' if MAC else ''))
for n in CASES:
    for t in TOOLS:
        x = T[t, n][1:]  # the first round fills caches
        print(f'{n:18}{t:11}{st.median(a[0] for a in x):10.1f}{min(a[0] for a in x):9.1f}{st.median(a[1] for a in x):9.1f}' + (f'{st.median(a[2] for a in x):7.1f}' if MAC else ''))
# Linux counts Python's own memory as the child's, so there is no memory figure there.
print('load', *(round(x) for x in os.getloadavg()))
