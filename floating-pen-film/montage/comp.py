"""stage A: edit + motion blur + camera transitions at 1080x1920 -> comp/####.png"""
import cv2,numpy as np,os,sys
from multiprocessing import Pool
cv2.setNumThreads(1);S0=float(os.environ.get('CS','1'));W,H=int(1080*S0),int(1920*S0);IN=os.environ.get('IN','frames');OD=os.environ.get('OD','comp')
RW=[36,31,25,19,13,8,3,0]
def src(i):
    if i<40:return '1',i
    if i<48:return '1',RW[i-40]
    if i<72:return '2',i-48
    if i<120:return '3',i-72
    if i<144:return '4',i-120
    if i<192:return '5',i-144
    if i<240:return '6',i-192+3
    if i<288:return '7%d'%((i-240)//6),(i-240)%6
    if i<336:return '8',i-288
    if i<381:return '9',i-336
    if i<420:return 'a',i-380
    return 'b',i-420
CUT=[0,40,48,72,96,120,144,192]+list(range(240,289,6))+[336,360,381,420,480]
def seg(i):
    a=max(c for c in CUT if c<=i);b=min(c for c in CUT if c>i);return a,b
def path(i):k,f=src(i);return f'{IN}/{k}/{k}_{f:03d}.png'
def load(i):
    I=cv2.imread(path(i));return I if I.shape[1]==W else cv2.resize(I,(W,H),interpolation=2)
KT=[8,8.75,9.25,9.5]+[10+i*.25 for i in range(8)]+[12,12.5,13,13.5,14,14.375,14.75,15,15.375,16,17,17.5]
def ex(i,t,k):d=i-t;return float(np.exp(-d/k)) if d>=0 else 0.
def geo(i):
    """zoom, rot, dx, dy, radial blur, directional blur"""
    z,r,dx,dy,rb,db=1.,0.,0.,0.,0.,0.
    for t in KT:z+=.022*ex(i,t*24,2.2)
    for t,a in((52,14),(120,26),(192,34),(384,46)):
        e=ex(i,t,4.);dx+=a*e*np.sin(i*2.9+t);dy+=a*e*np.cos(i*3.7+t);r+=a*.018*e*np.sin(i*2.3);z+=a*.0011*e
    for c,s in((48,1),(72,1),(96,-1),(288,1),(336,-1),(360,1)):   # whip-zoom through the cut
        d=i-c
        if -4<=d<0:q=(d+5)/4;z*=1+.55*q**2.4;rb+=.26*q**2;r+=s*7*q**2
        if 0<=d<5:q=1-d/5;z*=1+.35*q**2.6;rb+=.16*q**2;r-=s*6*q**2.4
    if 240<=i<288:
        d=(i-240)%6;s=1 if ((i-240)//6)%2 else -1
        if d<2:db=s*(.16-.08*d)
    if 186<=i<192:q=(i-185)/6;z*=1+.10*q**2;rb+=.05*q
    z=max(z,1+.0012*(abs(dx)+abs(dy))+abs(r)*.031);return z,r,dx*S0,dy*S0,rb,db
def flow(a,b):
    s=lambda x:cv2.cvtColor(cv2.resize(x,(W//2,H//2),interpolation=cv2.INTER_AREA),6);d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);f=d.calc(s(a),s(b),None);return cv2.resize(cv2.GaussianBlur(f,(0,0),2.5),(W,H))*2
def one(i):
    o=f'{OD}/{i:04d}.png'
    if os.path.exists(o) and '-f' not in sys.argv:return
    a,b=seg(i);I=load(i);f=None
    if not 40<=i<48:
        n,p=i+1<b,i>a
        if n:f=flow(I,load(i+1))
        elif p:f=-flow(I,load(i-1))
        if f is not None:
            m=np.hypot(f[...,0],f[...,1])
            if m.max()>2.5:
                f*=np.minimum(1,110/np.maximum(m,1e-3))[...,None];y,x=np.mgrid[0:H,0:W].astype(np.float32);A=np.zeros((H,W,3),np.float32);N=11
                L=(I.astype(np.float32)/255)**2.2
                for q in np.linspace(-.27,.27,N).astype(np.float32):A+=cv2.remap(L,x+f[...,0]*q,y+f[...,1]*q,1,borderMode=2)
                I=((A/N).clip(0,1)**(1/2.2)*255).astype(np.uint8)
    z,r,dx,dy,rb,db=geo(i);n=14 if rb>.01 or db else 1;A=np.zeros((H,W,3),np.float32)
    for q in range(n):
        u=q/(n-1)-.5 if n>1 else 0;M=cv2.getRotationMatrix2D((W/2,H*.47),r*(1+u*.5*(rb>.01)),z*(1+rb*u));M[0,2]+=dx+db*u*W;M[1,2]+=dy;A+=cv2.warpAffine(I,M,(W,H),flags=cv2.INTER_CUBIC if n==1 else 1,borderMode=cv2.BORDER_REFLECT_101)
    I=A/n
    if 40<=i<48:   # tape rewind
        R=np.random.default_rng(i);s=int((16+4*(i-40))*S0);I=np.dstack([np.roll(I[...,0],-s,1),I[...,1],np.roll(I[...,2],s,1)])
        for _ in range(9):y0=R.integers(0,H-150);h=int(R.integers(12,150)*S0)+1;I[y0:y0+h]=np.roll(I[y0:y0+h],int(R.normal(0,95)*S0),1)
        yb=int((i-40)/8*H*1.2)-120;yy=np.arange(H);I*=(1+.45*np.exp(-((yy-yb)/70.)**2))[:,None,None];I[::4]*=.82
    if 420<=i<426:J=load(419-0);M=cv2.getRotationMatrix2D((W/2,H/2),0,1+.012*(i-419));w=1-(i-419)/7;I=I*(1-w)+cv2.warpAffine(J,M,(W,H),flags=2)*w
    cv2.imwrite(o,I.clip(0,255).astype(np.uint8),[16,1])
if __name__=='__main__':
    os.makedirs(OD,exist_ok=True);F=[int(x) for x in sys.argv[1].split(',')] if ',' in sys.argv[1] else range(*map(int,sys.argv[1].split(':')))
    with Pool(int(os.environ.get('P','4'))) as p:
        for k,_ in enumerate(p.imap_unordered(one,F,chunksize=4)):pass
    print('comp',len(F))
