"""original 20s score + sound design. everything synthesised here, no samples. 120 BPM, drop at 8.0s"""
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve,resample_poly
SR=48000;TOT=20.0;N=int(TOT*SR);R=np.random.default_rng(7);fr=lambda f:f/24
def F(x,f,k='low',o=2):return sosfilt(butter(o,f,k,fs=SR,output='sos'),x)
def T(d):return np.arange(int(d*SR))/SR
def hz(m):return 440*2**((m-69)/12)
def bus():return np.zeros((N,2))
def add(b,x,t,g=1.,p=0.):
    i=int(round(t*SR));x=np.asarray(x)
    if x.ndim==1:x=np.stack([x*np.cos((p+1)*np.pi/4),x*np.sin((p+1)*np.pi/4)],1)*1.414
    if i<0:x=x[-i:];i=0
    n=min(len(x),N-i)
    if n>0:b[i:i+n]+=x[:n]*g
def fade(x,a=.003,r=.01):
    n=len(x);A=max(int(a*SR),1);Q=max(int(r*SR),1);e=np.ones(n);e[:A]=np.linspace(0,1,A);e[-Q:]*=np.linspace(1,0,Q);return x*(e if x.ndim==1 else e[:,None])
def sat(x,d):return np.tanh(x*d)/np.tanh(d)
def nz(d):return R.standard_normal(int(d*SR))
def sweep(d,f0,f1,c=1.):
    t=T(d);f=f0*(f1/f0)**((t/d)**c);return np.sin(2*np.pi*np.cumsum(f)/SR)
def kick(v=1):
    t=T(.42);f=46+150*np.exp(-t*38)+420*np.exp(-t*240);x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7.5);x[:300]+=.35*R.standard_normal(300)*np.linspace(1,0,300);return fade(sat(x,2.4),.0005,.05)*v
def clap():
    x=np.zeros(int(.5*SR))
    for k,o in enumerate((0,.011,.021,.031)):
        t=T(.45);y=nz(.45)*np.exp(-t*(90 if k<3 else 15));i=int(o*SR);x[i:i+len(y)]+=y[:len(x)-i]*(.7 if k<3 else 1)
    x=F(x,[800,7500],'band');t=T(.5);return x*.75+.55*np.sin(2*np.pi*(185*t+18*np.exp(-t*50)))*np.exp(-t*22)
def hat(d=.05,o=0):t=T(.3 if o else .09);return F(nz(len(t)/SR)[:len(t)],7800,'high',4)*np.exp(-t*(13 if o else 55))
def bass(m,d,gl=0):
    t=T(d);f=hz(m)*(1+gl*np.exp(-t*18));ph=2*np.pi*np.cumsum(f)/SR;x=np.sin(ph)+.32*np.sin(2*ph+.3)+.16*np.sin(3*ph);x=sat(x*np.exp(-t*1.1),2.6);g=F(sat(x,6),[180,1500],'band')*.35;return fade(x*.8+g,.004,.04)
def saw(f,d,ph):
    t=(np.arange(int(d*SR))*f/SR+ph)%1;dt=f/SR;x=2*t-1;a=t<dt;q=t[a]/dt;x[a]-=q+q-q*q-1;b=t>1-dt;q=(t[b]-1)/dt;x[b]-=q*q+q+q+1;return x
def sup(ms,d,c0=6500,c1=900,dec=5,w=1.):
    L=np.zeros(int(d*SR));Q=L.copy()
    for m in ms:
        for k in range(7):
            x=saw(hz(m)*2**((k-3)*.075/12),d,R.random());p=(k-3)/3*w;L+=x*np.cos((p+1)*np.pi/4);Q+=x*np.sin((p+1)*np.pi/4)
    t=T(d);e=np.exp(-t*dec);o=[]
    for x in(L,Q):lo=F(x,c1,'low');hi=F(x,c0,'low');o.append(lo*(1-e)+hi*e)
    return fade(np.stack(o,1)/len(ms)/4,.004,.05)
def pluck(m,d=.5,br=1.):t=T(d);f=hz(m);x=np.sin(2*np.pi*f*t+2.4*br*np.exp(-t*16)*np.sin(2*np.pi*f*2*t))*np.exp(-t*8);return fade(x,.002,.05)
def bell(m,d=2.4):
    t=T(d);f=hz(m);return fade(sum(a*np.sin(2*np.pi*f*r*t+i)*np.exp(-t*k) for i,(r,a,k) in enumerate(((1,1,2.),(2.0,.5,3),(3.01,.25,5),(5.4,.13,9),(8.9,.06,16)))),.002,.2)
def pad(ms,d,cut):x=sup(ms,d,cut,cut,0);return fade(x,.35,.5)
def whoosh(d,lo,hi,pk=.7,p0=-.7,p1=.7):
    x=nz(d);n=len(x);t=np.arange(n)/n;e=np.where(t<pk,(t/pk)**2.6,((1-t)/(1-pk))**1.6);o=np.zeros(n);B=24
    for i in range(B):
        a,b=i*n//B,min((i+2)*n//B,n);c=lo*(hi/lo)**(1-abs((i+1)/B-pk)/max(pk,1-pk));w=np.hanning(b-a);o[a:b]+=F(x[a:b],[c*.6,min(c*1.7,20000)],'band')*w
    p=np.linspace(p0,p1,n);o*=e;return np.stack([o*np.cos((p+1)*np.pi/4),o*np.sin((p+1)*np.pi/4)],1)*1.4
def bub(f,d=.08):t=T(d);return fade(np.sin(2*np.pi*(f*t+f*4.*t*t))*np.exp(-t*38),.002,.01)
def bubs(b,t0,t1,n,lo=350,hi=1600,g=.1):
    for _ in range(n):add(b,bub(np.exp(R.uniform(np.log(lo),np.log(hi))),R.uniform(.04,.14)),R.uniform(t0,t1),g*R.uniform(.25,1),R.uniform(-.8,.8))
def splash(d=1.5,big=1.):
    o=[]
    for c in(0,1):
        t=T(d);x=nz(d);y=F(x,[250,2200],'band')*np.exp(-t*5.5)*1.2+F(x,[1800,9000],'band')*np.exp(-t*3.6)*(1-np.exp(-t*60))*.8;g=np.abs(F(R.standard_normal(len(t)),28,'low'));y*=.6+1.3*g/g.max();o.append(y)
    return fade(np.stack(o,1)*big,.002,.2)
def boom(d=2.2,f=38):t=T(d);x=np.sin(2*np.pi*np.cumsum(f+90*np.exp(-t*16))/SR)*np.exp(-t*2.1);return fade(sat(x,2.2)+.25*F(nz(d),160)*np.exp(-t*5)*6,.001,.3)
def pop(f=520):t=T(.16);return fade(np.sin(2*np.pi*np.cumsum(f*(.55+1.6*np.minimum(t/.03,1)))/SR)*np.exp(-t*34)+.5*F(nz(.16),[1200,5000],'band')*np.exp(-t*140),.0004,.02)
drums,low,syn,wet,fx,vo=[bus() for _ in range(6)]
# ---------------- BUILD 0-8
G,Eb,Bb,Fm=[55,58,62,65],[51,55,58,65],[53,58,62,65],[53,57,60,65]
add(syn,pad([43,50,55,58],2.2,520),-.15,.75);add(syn,pad([39,46,55,58],3.3,800),1.95,.6);add(syn,pad([41,48,57,60],1.3,1500),4.9,.6)
for t in(0,.5,1.,1.5):add(low,boom(.5,44)*.5,t,.55 if t%1==0 else .3)
for t,m in((.0,74),(.25,77),(.5,82),(.75,81),(1.,77),(1.25,74)):add(wet,bell(m,1.6),t,.10,R.uniform(-.5,.5))
for t in(.05,.42,.8,1.15):add(fx,whoosh(.5,300,1400,.4,-.5,.5),t,.16)
bubs(fx,0,1.7,16,g=.08)
add(fx,whoosh(.40,900,9000,.85,.8,-.8),1.63,.5)
add(drums,kick(),2.,.95);add(syn,sup([43,55,62],.45,5000,500,9),2.,.55);add(fx,pop(430),fr(52),1.1);add(fx,whoosh(.7,500,6000,.12,-.2,.8),fr(52),.4);add(drums,kick(),fr(55),.8);add(syn,sup([46,58,65],.5,5500,500,9),fr(55),.5)
bubs(fx,2.2,2.9,14,700,2600,.08)
t=T(2.);sq=(F(nz(2.),[2100,3300],'band')*.6+F(nz(2.),[500,1300],'band')*.6)
sp=np.interp(t,[0,.12,.5,.95,1.,1.15,1.8,1.9,2],[0,.7,.8,.6,.2,.7,1.,.3,0])*(.62+.38*np.sin(2*np.pi*np.interp(t,[0,1,1.001,2],[2.2,3,9,13])*t));add(fx,sq*sp,3.,.32,.15)
for i in range(4):add(drums,hat(),3+i*.25,.12)
for i in range(16):add(drums,hat(),4+i*.0625,.05+.014*i,(-1)**i*.4)
add(low,bass(43,.45),3.,.45);add(low,bass(43,.45),3.5,.35);add(low,bass(41,.9),4.,.45)
for i,m in enumerate((67,70,74,77,79,82,86,89)):add(syn,pluck(m,.35),4+i*.125,.12+.012*i,(-1)**i*.5);add(wet,pluck(m,.35),4+i*.125,.06)
add(fx,whoosh(1.05,250,7000,.93,-.6,.4),3.98,.55);add(fx,pop(900),fr(116),.35)
add(fx,splash(1.7,1.),5.0,.95);add(low,boom(1.6,36),5.0,.95);add(fx,whoosh(.9,200,3000,.25,-.9,.9),5.02,.7);bubs(fx,5.2,6.6,46,250,1500,.14);add(drums,kick(),5.0,.9)
# underwater hush
add(wet,pad([31,43,50,58,65],2.3,420),5.8,.55)
for t in(6.0,6.5,7.0,7.5):add(low,boom(.45,42)*.6,t,.6);add(low,boom(.35,42)*.4,t+.16,.4)
for t,m in((6.12,74),(6.5,77),(6.75,82),(7.,86)):add(wet,bell(m,2.),t,.15,R.uniform(-.4,.4))
bubs(fx,6.0,7.8,44,220,900,.11)
t=T(1.5);ri=F(nz(1.5),2500,'high')*(t/1.5)**3.2*.35+np.sin(2*np.pi*np.cumsum(hz(55)*2**(2*(t/1.5)**2))/SR)*(t/1.5)**3*.14;add(fx,ri[:int(1.40*SR)],6.5,.9);rv=splash(1.0)[::-1];add(fx,fade(rv[:int(.96*SR)],.1,.005),6.92,.4)
# ---------------- DROP 8-16
def stabs(t0,ch,pat,g=.62,c0=7500):
    for s,d in pat:add(syn,sup(ch,d,c0,900,7),t0+s,g);add(wet,sup(ch,d,3000,600,7),t0+s,g*.25)
P1=[(0,.36),(.375,.34),(.75,.22),(1.,.36),(1.375,.34),(1.75,.22)]
kt=[];
def kk(t,g=1.):add(drums,kick(),t,g);kt.append(t)
add(low,boom(2.4,37),8.,1.);add(fx,splash(1.8,1.1),8.0,.9)
for t in(8,8.75,9.25,9.5):kk(t)
for t in(8.5,9.5):add(drums,clap(),t,.62)
for i in range(16):add(drums,hat(),8+i*.125,.13 if i%2 else .19,(-1)**i*.25)
add(low,bass(31,.7),8.,.9);add(low,bass(31,.24),8.75,.8);add(low,bass(34,.45),9.25,.8);add(low,bass(29,.24),9.75,.8)
stabs(8,[55,62,67,70,74],P1)
for i,f in enumerate([0,3,5,8,10,12,14,16]):add(fx,pop(330+55*i),8.0+max(f-1,0)/24,.42,(-1)**i*.55);add(fx,whoosh(.45,500,5000,.2,(-1)**i*.6,(-1)**i*.6),8+f/24,.13)
bubs(fx,8.3,9.9,40,500,3000,.09)
# 8 colours : eighth-note cuts, rising line, each cut has its own hit
for i,m in enumerate((63,65,67,70,72,74,77,82)):
    t=10+i*.25;kk(t,1. if i%2==0 else .72);add(syn,sup([m,m-12,51+12*(i>3)],.24,8000,1200,8),t,.72,0);add(wet,bell(m+12,1.),t,.16,(-1)**i*.5);add(fx,pop(380+60*i),t,.5,(-1)**i*.4);add(fx,whoosh(.16,1500,9000,.5,-.8*(-1)**i,.8*(-1)**i),t-.08,.3)
    if i%2:add(drums,clap(),t,.55)
    add(drums,hat(),t+.125,.18)
add(low,bass(39,.95),10,.85);add(low,bass(39,.45),11,.85);add(low,bass(41,.24),11.5,.8);add(low,bass(43,.24),11.75,.8)
# vortex : spinning arp + roll
for t in(12,12.5,13,13.5):kk(t)
for t in(12.5,13.5):add(drums,clap(),t,.6)
for i in range(32):
    t=12+i/16;m=[58,65,70,74,77,74,70,65][i%8]+12*(i>=16);add(syn,pluck(m,.4,1.3),t,.17+.004*i,np.sin(i*.8)*.9);add(wet,pluck(m,.4),t,.06);
    if i%2==0:add(drums,hat(),t,.16)
for i in range(8):add(drums,clap()[:int(.09*SR)],13.5+i/16,.12+.05*i)
add(low,bass(34,.95),12,.85);add(low,bass(34,.45),13,.85);add(low,bass(33,.45),13.5,.85);stabs(12,[58,62,65,70],[(0,.7),(.75,.22),(1.,.7),(1.75,.22)],.42,4200)
w=whoosh(2.0,220,5200,.95,0,0);tt=np.arange(len(w))/SR;p=np.sin(2*np.pi*np.cumsum(.7+1.6*tt/2)/SR);m=w.mean(1);add(fx,np.stack([m*np.cos((p+1)*np.pi/4),m*np.sin((p+1)*np.pi/4)],1)*1.4,12.,.75);bubs(fx,12,13.9,34,300,1400,.10)
# label macros : two heavy hits then breath
for t in(14,14.375,14.75,15,15.375):kk(t,.95)
for t in(14.5,15.5):add(drums,clap(),t,.62)
for i in range(12):add(drums,hat(),14+i*.125,.17 if i%2==0 else .11,(-1)**i*.25)
add(low,bass(29,.7),14,.9);add(low,bass(29,.22),14.75,.8);add(low,bass(29,.7),15,.9)
stabs(14,[53,60,65,69,72],[(0,.36),(.375,.34),(.75,.22),(1.,.36),(1.375,.18)]);add(fx,whoosh(.5,800,9000,.4,-.9,.9),14.,.4);add(fx,whoosh(.5,800,9000,.4,.9,-.9),15.,.4)
t=T(.62);ri=F(nz(.62),3000,'high')*(t/.62)**2.4;add(fx,fade(ri,.05,.004),15.32,.24);add(fx,sweep(.45,1500,260)*np.linspace(0,1,int(.45*SR))**2,15.5,.10)
# ---------------- HERO 16-20
kk(16,1.1);add(low,boom(3.4,33),16,1.25);add(fx,splash(2.6,1.35),16,1.);add(low,bass(39,1.4),16,.7);add(syn,sup([51,58,63,67,70,74],1.7,9000,900,2.2),16,.95);add(wet,sup([51,58,63,67,70],1.6,5000,900,2),16,.40)
for i,m in enumerate((87,82,79,86,91,94)):add(wet,bell(m,2.5),16.02+i*.07,.10,(-1)**i*.6)
bubs(fx,16.2,17.6,50,500,2800,.10)
for t in(17,17.5):kk(t,.7)
add(syn,sup([50,53,58,62,65,70],2.4,5200,900,1.2),17.5,.62);add(wet,sup([53,58,62,65],2.2,3000,700,1.),17.5,.35);add(low,bass(34,2.1),17.5,.62)
for i in range(12):m=[70,74,77,82,86,82,77,74][i%8];add(wet,pluck(m+0,.5),17.5+i*.125,.09*(1-i/16),np.sin(i)*.8)
add(drums,clap(),18.,.35);kk(18.5,.6);add(wet,bell(82,1.5),19.0,.16);add(wet,bell(89,1.3),19.25,.13);add(fx,bub(520,.16),19.5,.5);add(fx,bub(860,.12),19.56,.3)
# vocal chops made from the narrator's own "oh"
a,sr=sf.read('vo5.wav');a=resample_poly(a,2,1);e=np.convolve(a**2,np.ones(2400)/2400,'same');c=int(e.argmax());g=a[max(c-3600,0):c+6000]
ac=np.correlate(g[:4800],g[:4800],'full')[4799:];lo,hi=SR//420,SR//120;f0=SR/(lo+ac[lo:hi].argmax());print('chop f0 %.0f'%f0)
def chop(m,d):
    r=hz(m)/f0;n=int(d*SR);i=np.arange(n)*r;L=len(g)-2;i=np.where(i<L,i,L-1-np.abs((i-L)%(2*L//3)-L//3)*1.);x=np.interp(i,np.arange(len(g)),g);return fade(x/np.abs(g).max(),.012,.05)
for t,m,d in((8.,67,.32),(8.375,70,.3),(8.75,74,.2),(9.,72,.32),(9.375,70,.3),(9.75,65,.2),(14.,69,.32),(14.375,72,.3),(14.75,77,.2),(15.,76,.32)):add(syn,chop(m,d),t,.17);add(wet,chop(m+12 if m<70 else m,d),t,.14)
# ---------------- MIX
q=np.arange(int(2.6*SR))/SR;ir=np.stack([F(F(R.standard_normal(len(q))*np.exp(-q*2.6),7000),220,'high') for _ in(0,1)],1);ir[:int(.012*SR)]*=.1;ir/=np.sqrt((ir**2).sum(0))
rev=lambda b:np.stack([fftconvolve(b[:,i],ir[:,i])[:N] for i in(0,1)],1)
sc=np.ones(N)
for t in kt:
    i=int(t*SR);n=int(.26*SR);k=np.linspace(0,1,n)**1.4;j=min(i+n,N);sc[i:j]=np.minimum(sc[i:j],(.18+.82*k)[:j-i])
sc=sc[:,None];lowk=.45+.55*sc
V=bus();gate=np.zeros(N)
for i,t in((0,.22),(1,6.62),(2,16.62),(3,17.30),(4,18.22)):
    a,sr=sf.read(f'vo{i}.wav');a=resample_poly(a,2,1);a=F(a,95,'high');a=a+.25*F(a,[2800,7500],'band');a/=np.sqrt((a[abs(a)>.02]**2).mean());a=sat(a*.16,1.5);add(V,a,t);j=int((t-.06)*SR);gate[max(j,0):j+len(a)+4000]=1;print('vo',i,round(t,2),'->',round(t+len(a)/SR,2))
gt=np.convolve(gate,np.ones(7200)/7200,'same')[:,None]
def eq(b):return np.stack([F(b[:,i],110,'high') for i in(0,1)],1)
mus=drums*.80+low*lowk*.60+eq(syn)*sc*.62+eq(wet)*.45*(.4+.6*sc)+rev(eq(wet)*.8+eq(syn)*.16+eq(fx)*.18)*.55*(.5+.5*sc)
fxm=np.stack([F(fx[:,i],60,'high') for i in(0,1)],1)*.62
mix=mus*(1-.45*gt)+fxm*(1-.35*gt)+V*1.55+rev(V)*.22
for i,(t0,t1) in enumerate(((.22,1.55),(6.62,7.52),(16.62,17.22),(17.3,17.97),(18.22,19.44))):   # VOCHK speech-band clarity
    a,b=int(t0*SR),int(t1*SR);B=lambda x:20*np.log10(np.sqrt((F(x[a:b].mean(1),[500,5000],'band')**2).mean())+1e-9);print('voice over music, line',i,'%.1f dB'%(B(V*1.55)-B(mix-V*1.55)))
# tape rewind 1.667-2.0 : S1 played backwards, 5x
a=int(1.667*SR);b=int(2.*SR);s=mix[:a][::-1];rw=np.stack([np.interp(np.arange(b-a)*5.,np.arange(len(s)),s[:,i]) for i in(0,1)],1);mix[a:b]=mix[a:b]*.35+fade(rw,.004,.006)*.9
# hush before the impacts
for a,b in((7.93,8.0),(15.90,16.0)):i,j=int(a*SR),int(b*SR);mix[i:j]*=np.minimum(1,np.linspace(1,-6,j-i).clip(.02,1))[:,None]
mix/=np.sqrt((mix[int(8*SR):int(16*SR)]**2).mean());mix*=.20
def lim(x,c=.86,look=240,rel=3200):
    p=np.abs(x).max(1);from_=np.maximum(p,1e-9);g=np.minimum(1,c/from_)
    from scipy.ndimage import minimum_filter1d,uniform_filter1d
    g=minimum_filter1d(g,2*look+1);g=uniform_filter1d(g,look);return x*g[:,None]
mix=lim(np.tanh(mix*1.25)/1.02);e=np.ones(N);n=int(.35*SR);e[-n:]=np.linspace(1,0,n)**1.5;mix*=e[:,None];sf.write('mix2.wav',mix,SR,subtype='PCM_24')
for a in range(0,20,2):s=mix[a*SR:(a+2)*SR];print(a,'%.1f dB'%(20*np.log10(np.sqrt((s**2).mean()))),end=' | ')
