"""Both tools, each in its own folder under the name `lefthook`, so hook files and jobs find the right one."""
import atexit, os, shutil, sys, tempfile

if len(sys.argv) < 3:
    sys.exit(f'usage: python3 {sys.argv[0]} path/to/lefthook-2.3.3 path/to/bloodhook [more]')
WORK = tempfile.mkdtemp(prefix='bloodhook-')
atexit.register(shutil.rmtree, WORK, True)
BIN = {}
for who, path in zip(('lh', 'bh'), sys.argv[1:3]):
    BIN[who] = f'{WORK}/bin-{who}'
    os.makedirs(BIN[who])
    shutil.copy(os.path.realpath(path), BIN[who] + '/lefthook')
REST = sys.argv[3:]
ENV = {k: v for k, v in os.environ.items() if k in ('HOME', 'TMPDIR', 'USER', 'LANG')}
ENV.update(GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_NOSYSTEM='1', GIT_AUTHOR_NAME='a', GIT_AUTHOR_EMAIL='a@a', GIT_COMMITTER_NAME='a',
           GIT_COMMITTER_EMAIL='a@a', GIT_AUTHOR_DATE='1700000000 +0000', GIT_COMMITTER_DATE='1700000000 +0000')


def env(who):
    return {**ENV, 'PATH': f'{BIN[who]}:{os.environ["PATH"]}'}
