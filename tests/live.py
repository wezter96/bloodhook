"""Prints what text comparison cannot show: parallel jobs, signals, nohup and a real terminal."""
import fcntl, os, pty, re, select, signal, struct, subprocess, tempfile, termios, time
from common import BIN, WORK

def repo(conf):
    d=tempfile.mkdtemp(dir=WORK); subprocess.run(['git','init','-q',d]); open(d+'/lefthook.yml','w').write(conf); return d
par=repo('hk:\n  parallel: true\n  jobs:\n'+''.join(f'    - {{name: j{i}, run: "sleep 0.5; echo {i}"}}\n' for i in range(20)))
slow=repo('hk:\n  jobs:\n    - {name: s, run: "trap \'echo got TERM; exit 1\' TERM INT; echo $$ > pid; sleep 4 & wait; echo end"}\n    - {name: n, run: "echo next > next"}\n')
tty=repo('hk:\n  parallel: true\n  jobs:\n    - {name: aa, run: "sleep 0.4; test -t 1 && echo istty; tput cols"}\n    - {name: bb, run: "sleep 0.2; echo b"}\n')
inter=repo('hk:\n  jobs:\n    - {name: i, interactive: true, run: "read x; echo got $x"}\n')
sig=repo("hk:\n  jobs:\n    - run: python3 -c \"import signal as s;print([n.name for n in s.Signals if n not in (s.SIGKILL,s.SIGSTOP) and s.getsignal(n)==s.SIG_IGN])\"\n")
for w in BIN:
    L=BIN[w]+'/lefthook'; print('=====',w)
    t=time.time(); r=subprocess.run([L,'run','hk','--no-auto-install'],cwd=par,capture_output=True,text=True); print('20 x 0.5 s parallel: %.2f s'%(time.time()-t),r.returncode)
    print('ignored signals in job:',[l for l in subprocess.run([L,'run','hk','--no-auto-install'],cwd=sig,capture_output=True,text=True).stdout.split('\n') if '[' in l])
    for s,how in ((signal.SIGINT,''),(signal.SIGTERM,''),(signal.SIGHUP,''),(signal.SIGHUP,'nohup')):
        for f in('pid','next'):
            if os.path.exists(slow+'/'+f): os.remove(slow+'/'+f)
        p=subprocess.Popen(([how] if how else [])+[L,'run','hk','--no-auto-install'],cwd=slow,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        time.sleep(.9); t=time.time(); p.send_signal(s); o,e=p.communicate(); 
        alive=False
        try: os.kill(int(open(slow+'/pid').read()),0); alive=True
        except Exception: pass
        print(s.name,how,'exit',p.returncode,'after %.1f s'%(time.time()-t),'next ran' if os.path.exists(slow+'/next') else 'next not run','job alive' if alive else 'job gone',repr(e.strip()),repr(' | '.join(o.strip().split('\n')[2:])))
    def term(d,send=None):
        pid,fd=pty.fork()
        if pid: fcntl.ioctl(fd,termios.TIOCSWINSZ,struct.pack("HHHH",24,80,0,0))
        else: time.sleep(.1)
        if pid==0:
            os.chdir(d); os.environ.update(TERM='xterm-256color'); os.execv(L,[L,'run','hk','--no-auto-install'])
        out=b''; t=time.time(); sent=False
        while time.time()-t<6:
            r,_,_=select.select([fd],[],[],.1)
            if send and not sent and time.time()-t>.8: os.write(fd,send); sent=True
            if r:
                try: b=os.read(fd,9999)
                except OSError: break
                if not b: break
                out+=b
        return os.waitpid(pid,0)[1],out
    s,o=term(tty); print('tty exit',s,'frames',len(re.findall('[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏]',o.decode())),repr(re.sub(r'(\r?\x1b\[K?[^\n]*?[⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏][^\r\n]*)','~',o.decode()))[-420:])
    s,o=term(inter,b'hey\n'); print('interactive',s,repr(o.decode()[-260:]))
    s,o=term(slow,b'\x03'); print('ctrl-c in tty',s,repr(o.decode()[-300:]))
