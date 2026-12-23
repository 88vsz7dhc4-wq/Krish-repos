"""stage C: grade, bloom, anamorphic streaks, grain and kinetic type at native 2160x3840 -> h264/hevc"""
import cv2,numpy as np,os,sys,subprocess,functools
from multiprocessing import Pool
from PIL import Image,ImageDraw,ImageFont
cv2.setNumThreads(1);S=float(os.environ.get('SC','2'));W,H=int(1080*S),int(1920*S);SRC=os.environ.get('SRC','uhd');EXT=os.environ.get('EXT','jpg')
FB='../work/fonts/fredoka-latin-%d-normal.ttf'
GR={'1':(1.16,1.12,(1,1,1)),'2':(1.08,1.10,(1,1,1)),'3':(1.06,1.10,(1.0,1.0,1.0)),'4':(1.05,1.16,(1,1,1)),'5':(1.08,1.14,(1,1,1)),'6':(1.22,1.16,(1,1,1)),'7':(1.03,1.06,(1,1,1)),'8':(1.10,1.10,(1,1,1)),'9':(1.05,1.06,(1,1,1)),'a':(1.16,1.10,(1,1,1)),'b':(1.14,1.10,(1,1,1))}
def shot(i):
    for c,k in((420,'b'),(381,'a'),(336,'9'),(288,'8'),(240,'7'),(192,'6'),(144,'5'),(120,'4'),(72,'3'),(48,'2'),(0,'1')):
        if i>=c:return k
@functools.lru_cache(400)
def glyph(ch,px,wt,fill,edge,ew):
    f=ImageFont.truetype(FB%wt,px);b=f.getbbox(ch,stroke_width=ew);p=8;I=Image.new('RGBA',(b[2]-b[0]+2*p,b[3]-b[1]+2*p),edge+(0,) if ew else fill+(0,));ImageDraw.Draw(I).text((p-b[0],p-b[1]),ch,font=f,fill=fill+(255,),stroke_width=ew,stroke_fill=edge+(255,) if ew else None);a=np.asarray(I).astype(np.float32)/255;a=a.copy();a[...,:3]=a[...,2::-1]*a[...,3:];return a,b[0]-p,b[1]-p,f.getlength(ch)
def spring(t,k=9.,w=17.):return 0. if t<=0 else 1-np.exp(-k*t)*np.cos(w*t)
def paste(L,g,cx,cy,sc,rot,al):
    if sc<=.02 or al<=.01:return
    h,w=g.shape[:2];M=cv2.getRotationMatrix2D((w/2,h/2),rot,sc);d=int(np.hypot(w,h)*sc)+4;x0,y0=int(cx-d/2),int(cy-d/2);M[0,2]+=cx-x0-w/2;M[1,2]+=cy-y0-h/2;q=cv2.warpAffine(g,M,(d,d),flags=cv2.INTER_AREA if sc<.8 else 1)*al
    a,b=max(x0,0),max(y0,0);c,e=min(x0+d,W),min(y0+d,H)
    if c<=a or e<=b:return
    q=q[b-y0:e-y0,a-x0:c-x0];R=L[b:e,a:c];R*=1-q[...,3:];R+=q
def line(L,t,s,t0,cx,cy,size,wt=700,fill=(255,250,240),edge=None,ew=0,stag=.030,out=None,mode='pop',track=0.):
    """t seconds since film start"""
    if t<t0-.05 or (out and t>out+.4):return
    px=int(size*S);G=[glyph(c,px,wt,fill,edge or (0,0,0),int(ew*S)) if c!=' ' else None for c in s];f=ImageFont.truetype(FB%wt,px);adv=[f.getlength(s[:k+1])-(f.getlength(s[k]))+k*track*px for k in range(len(s))];tw=f.getlength(s)+(len(s)-1)*track*px;asc=px*.36
    for k,(c,g) in enumerate(zip(s,G)):
        if g is None:continue
        im,bx,by,aw=g;q=t-t0-k*stag;sc=spring(q);al=min(max(q/.05,0),1);ry=dy=dx=0.;h,w=im.shape[:2]
        if mode=='pop':ry=(1-sc)*(18 if k%2 else -18);dy=(1-sc)*size*.55*S
        if mode=='slam':e=min(max(q/.16,0),1);sc=1+2.6*(1-e)**3;al=e;ry=0
        if mode=='float':e=min(max(q/.45,0),1);e=e*e*(3-2*e);sc=.86+.14*e;al=e;dy=(1-e)*70*S+np.sin(t*4.2-k*.62)*size*.045*S;ry=np.sin(t*3.4-k*.55)*2.6
        if mode=='fade':e=min(max(q/.3,0),1);sc=1;al=e;dy=(1-e)*16*S
        if out and t>out:e=min((t-out-k*.012)/.16,1);e=max(e,0);al*=1-e;dy-=e*e*90*S;sc*=1-.25*e
        paste(L,im,cx*S-tw/2+adv[k]+bx+w/2+dx,cy*S-asc+by-px*.14+h/2+dy,max(sc,0),ry,al)
NAVY=(27,24,92);CR=(255,250,240)
def titles(i):
    t=i/24;L=np.zeros((H,W,4),np.float32);n=dict(fill=NAVY,edge=(255,255,255),ew=9)
    if 72<=i<121:line(L,t,'ONE',3.0,540,1300,205,**n,out=4.22);line(L,t,'PLATE.',3.42,540,1490,205,**n,out=4.22)
    pass
    if 150<=i<192:line(L,t,'wait for it...',6.55,400,1500,104,500,out=7.72,mode='float',stag=.035)
    if 286<=i<338:line(L,t,'DRAW',12.0,540,1130,250,edge=NAVY,ew=10,mode='slam',stag=0,out=13.78);line(L,t,'ANYTHING.',12.5,540,1345,186,edge=NAVY,ew=9,out=13.78)
    if i>=396:line(L,t,'Draw it.',16.62,540,232,158,out=None,mode='pop');line(L,t,'Float it.',17.30,540,400,158,mode='float',stag=.04)
    if i>=434:line(L,t,'Water Painting Pen Set',18.25,540,1500,70,500,mode='fade',stag=.012);line(L,t,'8 colors  AC-422',18.6,540,1578,54,400,mode='fade',stag=.012)
    return L
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rr=((xx/W-.5)**2*1.0+(yy/H-.5)**2*.9);VG=(1-.62*rr**1.15*1.7)[...,None].clip(.45,1);SH=np.exp(-((yy/H-.0)/.17)**2)[...,None]
RG=[cv2.GaussianBlur(np.random.default_rng(k).standard_normal((H//2+64,W//2+64)).astype(np.float32),(0,0),.62) for k in range(4)]
def curve(x,c):  # soft filmic S around mid grey, protects highlights
    p=.36;return np.where(x<p,p*(x/p)**c,1-(1-p)*((1-x)/(1-p))**(1+(c-1)*.55))
def one(i):
    k=shot(i);g,sat,tn=GR[k];I=cv2.imread(f'{SRC}/{i:04d}.{EXT}');I=I if I.shape[1]==W else cv2.resize(I,(W,H),interpolation=cv2.INTER_CUBIC);x=(I.astype(np.float32)/255)**2.2*g
    if k=='1':   # neutralise the mauve cast in the reflections, give them sparkle
        mv=np.minimum(x[...,0],x[...,2]);q=np.clip((mv-x[...,1])/np.maximum(mv,.02)*5,0,1)[...,None];y=np.stack([mv*1.06,mv*1.03,mv*.90],-1)*1.30;x=x*(1-q)+y*q;mx=x.max(2);sa=(mx-x.min(2))/np.maximum(mx,.02);q=(np.clip((.72-sa)*7,0,1)*np.clip((x[...,2]-x[...,1])/np.maximum(mx,.02)*9,0,1))[...,None];y=np.stack([mx*1.04,mx,mx*.93],-1);x=x*(1-q)+y*q
    w,h=W//4,H//4;s=cv2.resize(x,(w,h),interpolation=cv2.INTER_AREA);lum=s.max(2);th=np.clip((lum-.62)/.5,0,1)[...,None]*s;bl=sum(a*cv2.GaussianBlur(th,(0,0),q*S/2) for q,a in((4,.20),(13,.15),(38,.13)))
    if k in'126ab8':st=cv2.blur(cv2.blur(np.clip(lum-.85,0,1),(int(120*S/2)|1,1)),(int(120*S/2)|1,1));bl+=cv2.GaussianBlur(st,(0,0),1.1)[...,None]*np.array([1.,.72,.38],np.float32)*.7
    x+=cv2.resize(bl.astype(np.float32),(W,H),interpolation=1)
    fl={48:.0,120:.55,121:.2,192:.95,193:.36,194:.12,384:.92,385:.26,386:.07,336:.45,337:.15,288:.5,289:.2,360:.4}.get(i,0)
    if 240<=i<288 and (i-240)%6==0:fl=0
    x=x/(1+np.maximum(x-.8,0)*.55);x=x.clip(0,1)**(1/2.2);L=x@np.array([.0722,.7152,.2126],np.float32);x=L[...,None]+(x-L[...,None])*sat;x=curve(x.clip(0,1),1.13)
    v=.38 if k in '3479' else 1.;x*=1-v*(1-VG);x=x+min(fl,1)*(np.array([.955,.985,1.],np.float32)-x)
    t=titles(i)
    if t[...,3].any():
        a=cv2.GaussianBlur(t[::4,::4,3],(0,0),9*S/2);x*=1-.38*cv2.resize(a,(W,H),interpolation=1)[...,None];x=x*(1-t[...,3:])+t[...,:3]
    R=np.random.default_rng(i);u,v=R.integers(0,60,2);n=RG[i%4][v:v+H//2,u:u+W//2];n=n[::(-1)**(i//4),::(-1)**(i//2)];n=cv2.resize(n,(W,H),interpolation=1);x+=n[...,None]*.017*(1-.55*x.mean(2,keepdims=True))
    if i>=474:x*=1-((i-473)/8)**2*.0
    return (x.clip(0,1)*255+R.random((1,1,1))*.5).astype(np.uint8)
if __name__=='__main__':
    if sys.argv[1]=='still':
        for i in map(int,sys.argv[2].split(',')):cv2.imwrite(f'st_{i:04d}.png',one(i))
    else:
        out=sys.argv[1];a,b=map(int,(sys.argv[2] if len(sys.argv)>2 else '0:480').split(':'));crf=os.environ.get('CRF','15');pre=os.environ.get('PRE','medium')
        ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-ss',str(a/24),'-i','mix2.wav','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset',pre,'-crf',crf,'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-t',str((b-a)/24),'-movflags','+faststart',out],stdin=subprocess.PIPE)
        with Pool(int(os.environ.get('P','4'))) as p:
            for f in p.imap(one,range(a,b),chunksize=1):ff.stdin.write(f.tobytes())
        ff.stdin.close();print(out,ff.wait())
