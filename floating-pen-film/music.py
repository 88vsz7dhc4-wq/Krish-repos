# original score + foley, synthesised from scratch (no samples => no licensing)
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;fps=24
SH=dict(A=105,B=75,C=90,D=90,E=105,F=75,G=220);st={};c=0
for k,v in SH.items():st[k]=c/fps;c+=v
TOT=c/fps+1.0;N=int(TOT*SR);rng=np.random.default_rng(1);print(st,TOT)
def bp(x,lo,hi,o=2):return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2):return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2):return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def bus():return np.zeros((N,2))
def add(b,x,t,g=1.,pan=0.):
    i=int(t*SR)
    if i<0:x=x[-i:];i=0
    n=min(len(x),N-i)
    if n<=0:return
    b[i:i+n,0]+=x[:n]*g*np.cos((pan+1)*np.pi/4)*1.414;b[i:i+n,1]+=x[:n]*g*np.sin((pan+1)*np.pi/4)*1.414
f=lambda m:440*2**((m-69)/12)
def T(d):return np.arange(int(d*SR))/SR
def felt(m,d=2.8,v=1.):   # soft felt piano
    t=T(d);F=f(m);x=0
    for k in range(1,9):
        fk=F*k*np.sqrt(1+.0004*k*k)
        if fk>9000:break
        x=x+np.sin(2*np.pi*fk*t+rng.uniform(0,6))*np.exp(-t*(1.3+.55*k))*v**(.4*k)/k**1.7
    ham=lp(rng.normal(size=len(t)),900)*np.exp(-t*70)*.25
    return (x+ham)*np.minimum(t/.004,1)*np.minimum((d-t)/.1,1)
def bell(m,d=2.2):       # kalimba / glass
    t=T(d);F=f(m);return (np.sin(2*np.pi*F*t)*np.exp(-t*3.2)+.35*np.sin(2*np.pi*F*2.01*t)*np.exp(-t*5)+.18*np.sin(2*np.pi*F*5.4*t)*np.exp(-t*16))*np.minimum(t/.002,1)*np.minimum((d-t)/.1,1)
def pad(ms,d,cut=1400):
    t=T(d);L=np.zeros((len(t),2))
    for m in ms:
        for dt in(-.09,-.04,.03,.08):
            for c in(0,1):
                F=f(m+dt+(.012 if c else -.012));ph=rng.uniform(0,6);x=sum(np.sin(2*np.pi*F*k*t+ph*k)/k**1.5 for k in range(1,8));L[:,c]+=x
    L=np.stack([lp(L[:,0],cut),lp(L[:,1],cut)],1);e=np.minimum(t/1.0,1)*np.minimum((d-t)/1.1,1);return L*np.clip(e,0,1)[:,None]**1.3/len(ms)/4
# tempo chosen so bars land on cuts: 96 bpm -> beat .625s
tf=st['G']+5.0;bt=.625;b=bus();rev=bus();dr=bus()
CH=[([50,57,62,66,69],38),([47,54,62,66,69],35),([43,50,59,62,69],43),([45,52,61,64,69],45)]   # Dadd, Bm7, Gadd9, A
nb=int((c/fps)/(bt*4))+1;ARP=[0,2,4,3,5,4,2,3]
for br in range(nb):
    t0=br*bt*4;ch,ba=CH[br%4];last=t0>tf-.1
    pd=pad(ch,bt*4+1.1,900+130*br);i=int(t0*SR);n=min(len(pd),N-i)
    if n>0:rev[i:i+n]+=pd[:n]*(.16+.014*br);b[i:i+n]+=pd[:n]*(.16+.014*br)
    notes=[m+12 for m in ch]+[ch[2]+24]
    inten=0 if t0<st['B'] else 1 if t0<st['C'] else 2
    if t0<tf-.1:
        for k in range(8):
            if inten==0 and k%2:continue
            m=notes[ARP[k]%len(notes)];t=t0+k*bt/2+rng.uniform(-.006,.006);v=.6+.35*(k%4==0)+.1*rng.random();x=felt(m,2.6,v);add(b,x,t,.13*v,rng.uniform(-.35,.35));add(rev,x,t,.10*v)
        if inten==2:
            for k,mm in ((0,ch[3]+24),(3,ch[4]+24),(5,ch[2]+24),(6,ch[4]+24)):
                x=bell(mm);add(b,x,t0+k*bt/2,.055,.4*(-1)**k);add(rev,x,t0+k*bt/2,.07)
            t=T(bt*2);
            for q in(0,2.5) :
                x=(np.sin(2*np.pi*f(ba)*t)+.3*np.sin(4*np.pi*f(ba)*t))*np.exp(-t*1.6)*np.minimum(t/.012,1)*np.minimum((t[-1]-t)/.05,1);add(b,x,t0+q*bt,.20)
            for q in range(4):
                t=T(.35);k_=np.sin(2*np.pi*(46*t+34*(1-np.exp(-t*30))/30*3))*np.exp(-t*11)
                if q in(0,2):add(dr,k_,t0+q*bt,.36)
                if q in(1,3):
                    s=bp(rng.normal(size=int(.22*SR)),900,5200)*np.exp(-T(.22)*26);add(dr,s,t0+q*bt,.16);add(rev,s,t0+q*bt,.05)
                for h in(0,.5):
                    s=hp(rng.normal(size=int(.07*SR)),7500)*np.exp(-T(.07)*(70 if h else 100));add(dr,s,t0+(q+h)*bt,.035+.02*(h>0),.3)
# final chord
tf=st['G']+5.0
for i,m in enumerate([38,50,57,62,66,69,74,78,81]):
    x=felt(m,4,.9);add(b,x,tf+i*.045,.15,(i-4)*.1);add(rev,x,tf+i*.045,.18)
# ---- foley
fx=bus()
# marker: follows real nib speed
P=np.load('path_hero.npy');end=.459
sp=np.diff(P[:,0],prepend=P[0,0]);d=st['B'];t=T(d);u=np.interp(t+7/24,np.linspace(0,112/24,112),[end*(.10+.90*(z*.72+.28*(lambda q:q*q*q*(q*(q*6-15)+10))(z))) for z in np.linspace(0,1,112)])
idx=np.clip(np.searchsorted(P[:,0],u),1,len(P)-1);gap=np.convolve(((P[idx,0]-P[idx-1,0])<.0022).astype(float),np.ones(700)/700,'same')
dx=np.gradient(P[:,1]);dy=np.gradient(P[:,2]);an=np.unwrap(np.arctan2(dy,dx));cur=np.abs(np.gradient(an));cu=np.interp(idx,np.arange(len(P)),np.convolve(cur,np.ones(9)/9,'same'));cu=np.convolve(cu,np.ones(1200)/1200,'same')
nz=rng.normal(size=len(t));mk=(bp(nz,1700,4300)*.8+bp(nz,350,800)*.9)*gap*(.55+.45*np.clip(1-cu*3,0,1))*(1+.35*np.sin(2*np.pi*7.3*t+3*np.sin(2*np.pi*1.1*t)));mk*=np.minimum(t/.1,1)*np.minimum((d-t)/.06,1);add(fx,mk,0,.085,.1)
for i in np.where((np.diff(gap>.5)))[0]:
    s=lp(rng.normal(size=1800),2500)*np.exp(-np.arange(1800)/220);add(fx,s,i/SR,.10,.1)
# pour: noise + many resonant bubbles
d=3.6;t=T(d);e=np.minimum(t/.12,1)*np.clip((d-t)/.9,0,1);pour=(bp(rng.normal(size=len(t)),500,2600)*.35+lp(rng.normal(size=len(t)),420)*.35)*e*(1+.3*np.sin(2*np.pi*5*t+np.sin(9*t)));add(fx,pour,st['B']-.05,.12,.3)
def bub(F,d=.09):
    t=T(d);return np.sin(2*np.pi*(F*t+F*1.6*t*t))*np.exp(-t*42)*np.minimum(t/.002,1)
for i in range(190):
    tt=rng.uniform(0,3.0);add(fx,bub(rng.uniform(380,1500)*(1+.18*tt),.1),st['B']+tt,.05*rng.uniform(.3,1)*(1-.5*(tt>2.4)),rng.uniform(-.1,.6))
def wh(d,lo,hi,pk=.6):
    t=T(d);x=rng.normal(size=len(t));o=np.zeros(len(t));q=6
    for i in range(q):
        a=t/d;w=np.exp(-((a-(i+.5)/q)*q/1.1)**2);F=lo*(hi/lo)**((i+.5)/q);o+=bp(x,F*.7,F*1.4)*w
    return o*np.sin(np.pi*np.clip(a,0,1)**(np.log(.5)/np.log(pk)))**2
def spark(t0,ms,g=.05,s=.055):
    for i,m in enumerate(ms):x=bell(m,1.6);add(fx,x,t0+i*s,g,(-1)**i*.5);add(rev,x,t0+i*s,g*1.6)
spark(st['C']+.42,[74,78,81,86,90],.05,.07)                    # lift-off
for i in range(22):add(fx,bub(rng.uniform(500,1300)),st['C']+.4+rng.uniform(0,3.6),.035,rng.uniform(-.6,.6))
add(fx,wh(1.1,300,2400),st['D']-.55,.20);
for i in range(16):add(fx,bub(rng.uniform(420,1100)),st['D']+rng.uniform(0,3.4),.03,rng.uniform(-.7,.7))
for i in range(8):                                               # pens surface: tuned drops
    t0=st['E']+.23+.17*i;m=[62,66,69,74,78,81,86,90][i];add(fx,bub(f(m),.16),t0,.17,(i-3.5)/5);x=bell(m,1.4);add(fx,x,t0,.055,(i-3.5)/5);add(rev,x,t0,.09);s=bp(rng.normal(size=int(.25*SR)),900,4500)*np.exp(-T(.25)*18);add(fx,s,t0,.05,(i-3.5)/5)
add(fx,wh(1.6,250,3200),st['F']-.5,.16,-.2);add(fx,wh(2.6,900,6000,.5),st['F']+.4,.06,.2)
add(fx,wh(1.0,2600,220,.75),st['G']-.45,.32)                      # drop in
t=T(1.6);boom=np.sin(2*np.pi*(41*t+9*(1-np.exp(-t*12))))*np.exp(-t*3.2)*np.minimum(t/.01,1);add(fx,boom,st['G']+.42,.42)
s=bp(rng.normal(size=int(1.1*SR)),350,5200)*np.exp(-T(1.1)*5.5);add(fx,s,st['G']+.42,.14);add(rev,s,st['G']+.42,.12)
for i in range(18):add(fx,bub(rng.uniform(400,1500)),st['G']+.5+rng.exponential(.5),.05,rng.uniform(-.5,.5))
spark(st['G']+4.55,[74,81,86,90,93],.05,.06)
# reverb
L=int(2.6*SR);ir=np.stack([lp(rng.normal(size=L),5200)*np.exp(-np.arange(L)/SR*2.5) for _ in(0,1)],1);ir[:int(.018*SR)]=0;ir/=np.sqrt((ir**2).sum(0))
wet=np.stack([fftconvolve(rev[:,i],ir[:,i])[:N] for i in(0,1)],1)
music=b+dr+wet*.75;music=np.stack([hp(music[:,i],28) for i in(0,1)],1)
# ---- voice
np.savez('stems.npz',b=b.astype('f4'),dr=dr.astype('f4'),wet=wet.astype('f4'),fx=fx.astype('f4'),ir=ir.astype('f4'))
