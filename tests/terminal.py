"""Checks jobs that start without a shell on a real terminal, and hooks whose program is gone.

usage: python3 tests/terminal.py path/to/bloodhook
"""
import os, pty, re, subprocess, sys, tempfile, time

BIN = os.path.abspath(sys.argv[1])
ENV = {**{k: v for k, v in os.environ.items() if k != '_'}, 'TERM': 'xterm-256color', 'GIT_CONFIG_GLOBAL': '/dev/null'}
TMP = tempfile.TemporaryDirectory()

def repo(run, extra='', top=''):
    d = tempfile.mkdtemp(dir=TMP.name)
    subprocess.run(['git', 'init', '-q', d], check=True)
    with open(f'{d}/lefthook.yml', 'w') as f: f.write(f'{top}pre-commit:\n  jobs:\n    - name: j\n{extra}      run: {run}\n')
    subprocess.run(['git', 'add', '-A'], cwd=d, check=True)
    return d

def term(d, keys=b''):
    pid, fd = pty.fork()
    if pid == 0:
        os.chdir(d); os.execve(BIN, [BIN, 'run', 'pre-commit', '--no-auto-install'], ENV)
    start, out = time.time(), b''
    if keys: time.sleep(0.6); os.write(fd, keys)
    try:
        while b := os.read(fd, 65536): out += b
    except OSError: pass
    code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    return code, re.sub(r'\x1b\[[0-9;]*[mK]|\r', '', out.decode()), time.time() - start

code, out, _ = term(repo('tty'))
assert code == 0 and '/dev/' in out, out
code, out, _ = term(repo('env'))
assert code == 0 and 'PWD=' in out, out
if sys.platform == 'darwin': assert '\n  _=' not in out, 'the job went through /bin/sh'  # bash sets `_`, dash does not
code, out, took = term(repo('sleep 5'), b'\x03')
assert code == 1 and took < 3 and 'Interrupted' in out, (code, took, out)
code, out, took = term(repo('sleep 5', '      timeout: 500ms\n'))
assert code == 1 and took < 3 and 'timeout' in out, (code, took, out)
code, out, _ = term(repo('ls /nonexistent-file'))
assert code == 1 and 'exit status' in out, out
code, out, _ = term(repo('nosuchprogram x'))
assert code == 1 and 'exit status 127' in out, out
d = repo('./plain arg')  # no `#!`, so only a shell can run it
with open(f'{d}/plain', 'w') as f: f.write('echo "got $1"\n')
os.chmod(f'{d}/plain', 0o755)
code, out, _ = term(d)
assert code == 0 and 'got arg' in out, out

for top, want in (('', 1), ('assert_lefthook_installed: true\n', 1), ('assert_lefthook_installed: false\n', 0)):
    d = repo('ls', top=top)
    subprocess.run([BIN, 'install'], cwd=d, env=ENV, check=True, capture_output=True)
    hook = f'{d}/.git/hooks/pre-commit'
    with open(hook) as f: text = f.read()
    assert BIN in text
    with open(hook, 'w') as f: f.write(text.replace(BIN, '/nonexistent/bloodhook'))
    r = subprocess.run(['/bin/sh', hook], cwd=d, env={'PATH': '/usr/bin:/bin', 'HOME': TMP.name}, capture_output=True, text=True)
    assert r.returncode == want, (top, r)
print('ok')
