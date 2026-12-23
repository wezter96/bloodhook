"""Random dirty trees: a hook run may lose nothing, and both tools must leave the same state."""
import concurrent.futures as cf, hashlib, os, random, signal, subprocess, time
from common import BIN, REST, WORK, env

SEEDS=int(REST[0]) if REST else 80
NAMES=['a.txt','b c.txt',"q'u.txt",'dir/d.txt','dir/ü.txt','-dash.txt','bin.dat','x"y.txt','dir/deep/e.txt','nl.txt','t\tab.txt','$h.txt','exe.sh','crlf.txt','big.txt']
CFG=['','color.ui=always','diff.noprefix=true','diff.mnemonicPrefix=true','core.autocrlf=input','diff.external=/usr/bin/false','core.quotePath=false','apply.whitespace=fix','diff.context=0','status.renames=copies','diff.algorithm=histogram','core.fileMode=false','status.short=true','diff.wsErrorHighlight=all','commit.gpgsign=false','apply.ignoreWhitespace=change','diff.renames=copies','diff.interHunkContext=5','diff.submodule=log','status.relativePaths=true']
def content(r,name):
    if name=='bin.dat': return r.randbytes(300)
    n=400 if name=='big.txt' else r.randint(0,12); e=b'\r\n' if name=='crlf.txt' else b'\n'
    b=b''.join(b'line %d%s'%(r.randint(0,30),b' '*r.randint(0,2))+e for _ in range(n))
    return b.rstrip(b'\n') if name=='nl.txt' else b
def snap(d,e):
    g=lambda *a:subprocess.run(['git','-c','core.fsmonitor=false',*a],cwd=d,env=e,capture_output=True).stdout
    files={}
    for p,ds,fs in os.walk(d):
        if '.git' in ds: ds.remove('.git')
        for f in fs:
            q=os.path.join(p,f); files[os.path.relpath(q,d)]=(os.readlink(q).encode() if os.path.islink(q) else hashlib.sha1(open(q,'rb').read()).hexdigest(),os.lstat(q).st_mode&0o100)
    return files,g('ls-files','-s','-z'),g('stash','list')
def one(seed,w):
    r=random.Random(seed); d=f'{WORK}/{w}{seed}'; os.makedirs(d); e=env(w)
    g=lambda *a:subprocess.run(['git',*a],cwd=d,env=e,capture_output=True)
    def put(n,b):
        os.makedirs(os.path.dirname(d+'/'+n) or d,exist_ok=True)
        if os.path.islink(d+'/'+n): os.remove(d+'/'+n)
        open(d+'/'+n,'wb').write(b)
    g('init','-q','-b','main')
    mode=r.choice(['ok','ok','fail','int','fix','commit'])
    job={'ok':'true','fail':'echo {staged_files}; exit 1','int':'echo 1 > .git/started; sleep 5','fix':'printf "fixed\\n" >> a.txt','commit':'true'}[mode]
    open(d+'/lefthook.yml','w').write('pre-commit:\n  jobs:\n    - name: j\n      stage_fixed: %s\n      run: |\n        %s\n'%('true' if mode=='fix' else 'false',job))
    for n in NAMES:
        if r.random()<.7 or n=='a.txt': put(n,content(r,n))
    g('add','-A'); 
    if r.random()<.9: g('commit','-qm','i')
    c=r.choice(CFG)
    if c: g('config',*c.split('=',1))
    for phase in('index','tree'):
        for n in NAMES:
            if r.random()<.5: continue
            p=d+'/'+n; k=r.random()
            if k<.6: put(n,content(r,n))
            elif k<.72:
                if os.path.lexists(p): os.remove(p)
            elif k<.8:
                if os.path.exists(p) and not os.path.islink(p): os.chmod(p,os.stat(p).st_mode^0o111)
            elif k<.86:
                if os.path.lexists(p): os.remove(p); os.makedirs(os.path.dirname(p),exist_ok=True); os.symlink('a.txt',p)
            elif k<.92 and os.path.lexists(p): os.rename(p,p+'.moved')
            else: put('new-'+os.path.basename(n),content(r,n))
        if phase=='index':
            g('add','-A')
            if r.random()<.2: put('ita.txt',b'intent\n'); g('add','-N','ita.txt')
    if not os.path.exists(d+'/a.txt') and mode=='fix': mode='ok'
    before=snap(d,e); a=[BIN[w]+'/lefthook','run','pre-commit','--no-auto-install']
    if mode=='int':
        p=subprocess.Popen(a,cwd=d,env=e,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); t=time.time()
        while not os.path.exists(d+'/.git/started') and p.poll() is None and time.time()-t<20: time.sleep(.02)
        p.send_signal(signal.SIGINT); code=p.wait()
    elif mode=='commit':
        subprocess.run(['lefthook','install'],cwd=d,env=e,capture_output=True); code=subprocess.run(['git','commit','-qm','x'],cwd=d,env=e,capture_output=True).returncode
    else: code=subprocess.run(a,cwd=d,env=e,stdin=subprocess.DEVNULL,capture_output=True).returncode
    after=snap(d,e); left=[f for f in os.listdir(d+'/.git/info') if 'patch' in f]
    lost=before!=after if mode!='fix' else {k for k in before[0] if k!='a.txt' and before[0][k]!=after[0].get(k)}
    return mode,c,code,bool(lost),after,left
with cf.ThreadPoolExecutor(6) as p:
    F={(s,w):p.submit(one,s,w) for s in range(SEEDS) for w in('lh','bh')}
R={k:f.result() for k,f in F.items()}; tot={}
for s in range(SEEDS):
    l,b=R[s,'lh'],R[s,'bh']; t=tot.setdefault(l[0],[0,0,0,0]); t[0]+=1; t[1]+=l[3]; t[2]+=b[3]; t[3]+=(l[2],l[4])!=(b[2],b[4])
    if b[3] or (l[2],l[4])!=(b[2],b[4]): print(f'seed {s} {l[0]} [{l[1]}] exit {l[2]}/{b[2]} changed lh={l[3]} bh={b[3]} patch left {l[5]}/{b[5]}',[k for k in set(l[4][0])|set(b[4][0]) if l[4][0].get(k)!=b[4][0].get(k)],'index differs' if l[4][1]!=b[4][1] else '')
print('mode: [runs, lefthook changed files, bloodhook changed files, tools differ]',tot)
raise SystemExit(any(t[3] for t in tot.values()))
