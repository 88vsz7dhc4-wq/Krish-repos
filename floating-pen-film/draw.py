# hand-drawn ink art: RGBA colour + per-pixel draw-time map
import cv2,numpy as np,sys
N=1024
C=dict(red=(226,48,44),orange=(255,122,20),ink=(236,84,6),wash=(255,150,48),yellow=(255,200,20),green=(30,158,82),blue=(24,112,214),purple=(134,66,190),pink=(244,96,150),black=(28,28,36),teal=(20,165,170))
def cat(P,n=60,closed=False):
    P=np.float32(P)
    if closed:P=np.vstack([P[-1],P,P[0],P[1]])
    else:P=np.vstack([2*P[0]-P[1],P,2*P[-1]-P[-2]])
    o=[]
    for i in range(1,len(P)-2):
        t=np.linspace(0,1,n,endpoint=False)[:,None];a,b,c,d=P[i-1:i+3]
        o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.vstack(o+[P[-2][None]])
def ell(cx,cy,rx,ry,a0=0,a1=360,n=200):
    t=np.radians(np.linspace(a0,a1,n));return np.stack([cx+rx*np.cos(t),cy+ry*np.sin(t)],1)
class Art:
    def __init__(s,seed=0):
        s.rgb=np.zeros((N,N,3),np.float32);s.a=np.zeros((N,N),np.float32);s.t=np.ones((N,N),np.float32)*2;s.items=[];s.r=np.random.default_rng(seed)
    def stroke(s,P,col,w=26): s.items.append(('s',np.float32(P),col,w))
    def fill(s,P,col,w=30,ang=35):  # zig-zag marker fill clipped to polygon
        s.items.append(('f',np.float32(P),col,(w,ang)))
    def under(s,P,col,w=30,ang=35): s.items.append(('u',np.float32(P),col,(w,ang)))
    def build(s,name):
        # path lengths
        seq=[]
        for k,P,col,w in s.items:
            if k in 'fu':
                w,ang=w;mask=np.zeros((N,N),np.uint8);cv2.fillPoly(mask,[P.astype(int)],255)
                th=np.radians(ang);d=np.array([np.cos(th),np.sin(th)]);n=np.array([-d[1],d[0]]);c=P.mean(0)
                q=(P-c)@n;L=[];fl=False
                for v in np.arange(q.min()+w*.3,q.max(),w*.72):
                    u=np.linspace(-900,900,1801);pts=c+u[:,None]*d+v*n
                    ij=pts.astype(int);ok=(ij>=0).all(1)&(ij<N).all(1);ins=np.zeros(len(u),bool);ins[ok]=mask[ij[ok,1],ij[ok,0]]>0
                    if ins.sum()<4:continue
                    e=pts[ins][[0,-1]];e=e[::-1] if fl else e;fl=not fl;L+=[e[0],e[1]]
                P=np.float32(L);seq.append((P,col,w,mask,k))
            else:seq.append((P,col,w,None,k))
        lens=[np.linalg.norm(np.diff(P,axis=0),axis=1).sum()*(.45 if m is not None else 1) for P,_,_,m,_ in seq];tot=sum(lens)+60*len(seq);t0=0;path=[]
        for (P,col,w,mask,k),l in zip(seq,lens):
            seg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];D=seg[-1];n=max(int(D/3),2)
            u=np.linspace(0,D,n);X=np.interp(u,seg,P[:,0]);Y=np.interp(u,seg,P[:,1])
            tt=(t0+np.linspace(0,l,n))/tot
            ly=np.zeros((N,N),np.float32);tm=np.ones((N,N),np.float32)*2
            wob=1+.07*np.interp(np.arange(n),np.arange(0,n+40,40),s.r.normal(size=len(np.arange(0,n+40,40))))
            for i in range(n-1,-1,-1):
                p=(int(X[i]*8),int(Y[i]*8));rr=int(w/2*wob[i]*8)
                cv2.circle(ly,p,rr,1,-1,cv2.LINE_AA,3);cv2.circle(tm,p,rr+8,float(tt[i]),-1,cv2.LINE_8,3)
            if mask is not None:
                mm=cv2.GaussianBlur(cv2.dilate(mask,np.ones((9,9))),(0,0),1.5)/255.;ly*=mm
            # density: slightly streaky, darker edge like marker ink
            ed=cv2.GaussianBlur(ly,(0,0),5);nz=cv2.GaussianBlur(s.r.normal(size=(N,N)).astype(np.float32),(0,0),9);nz/=nz.std()
            sh=(1.0-.16*(1-np.clip((ed-.5)*2,0,1))+.035*nz)[...,None]
            colr=np.float32(C[col])/255*sh;A=ly[...,None]
            s.rgb=(s.rgb*(1-A)+colr*A) if k!='u' else np.where(s.a[...,None]>.02,s.rgb*s.a[...,None]+colr*(1-s.a[...,None])*(A>0)+s.rgb*(1-s.a[...,None])*(A<=0),colr*A);new=ly>.02
            s.t=np.where(new&(s.a<.3),np.minimum(s.t,tm),s.t);  # first coverage reveals
            s.a=np.maximum(s.a,ly)
            path+= [(a,b/N,c/N) for a,b,c in zip(tt,X,Y)];t0+=l+60
        # premult fix bleed
        base=s.rgb.clip(0,1);inv=(s.a<.02).astype(np.uint8);b8=(base*255).astype(np.uint8)
        k=np.ones((5,5));bl=b8.copy()
        for _ in range(3):
            d=cv2.dilate(bl,k);bl=np.where(inv[...,None]>0,d,bl)
        cv2.imwrite(f'art_{name}.png',np.dstack([bl[:,:,::-1],(s.a*255).astype(np.uint8)]))
        cv2.imwrite(f'time_{name}.png',(s.t.clip(0,1)*65535).astype(np.uint16));np.save(f'path_{name}.npy',np.float32(path))
def P(l):return l
A={}
def fish(c1,c2,seed):
    a=Art(seed);body0=body=cat([(170,520),(270,370),(450,310),(620,370),(730,490),(870,350),(905,370),(850,520),(905,670),(870,690),(730,550),(620,670),(450,730),(270,660)],closed=True)
    a.fill([p for p in body0 if p[0]<=735],c1,34);a.fill([p for p in body0 if p[0]>725],c2,30,80)
    a.stroke(cat([(400,340),(445,430),(445,610),(400,700)]),c2,34);a.stroke(cat([(545,365),(590,450),(590,590),(545,675)]),c2,34)
    a.stroke(body,'black',22);a.stroke(cat([(400,318),(480,215),(590,250),(600,352)]),'black',22)
    a.stroke(cat([(330,560),(300,600),(255,590)]),'black',14);a.stroke(ell(310,470,16,16),'black',34);return a
def hero():
    a=Art(21);body=cat([(170,520),(270,370),(450,310),(620,370),(730,490),(870,350),(905,370),(850,520),(905,670),(870,690),(730,550),(620,670),(450,730),(270,660)],closed=True)
    a.stroke(np.vstack([body,body[:30]]),'ink',26);a.stroke(cat([(400,318),(480,215),(590,250),(612,365)]),'ink',26)
    a.stroke(cat([(400,340),(445,430),(445,610),(400,700)]),'ink',28);a.stroke(cat([(545,365),(590,450),(590,590),(545,675)]),'ink',28)
    a.stroke(ell(310,470,15,15,0,720),'ink',30);a.stroke(cat([(330,560),(300,600),(255,590)]),'ink',18)
    a.under(body,'wash',34);a.under(cat([(410,322),(480,222),(585,252),(604,360)],closed=False),'wash',30);return a
def butterfly():
    a=Art(3);R=[(520,470),(640,250),(840,200),(890,350),(790,500),(560,530)];R2=[(560,540),(760,560),(800,700),(690,800),(570,720),(520,580)]
    for q,c in((R,'pink'),(R2,'purple')):
        for f in(0,1):
            p=[(1024-x if f else x,y) for x,y in q];p=cat(p,closed=True);a.fill(p,c,32,40 if f else -40);a.stroke(p,'black',20)
    for f in(0,1):
        X=lambda x:1024-x if f else x
        a.stroke(ell(X(740),340,40,40),'yellow',46);a.stroke(ell(X(680),670,22,22),'yellow',40);a.stroke(cat([(X(516),390),(X(560),260),(X(640),190)]),'black',16)
    a.stroke([(512,400),(512,760)],'black',50);return a
def heart(c,s):
    a=Art(s);p=cat([(512,350),(610,230),(760,230),(840,370),(770,560),(512,830),(254,560),(184,370),(264,230),(414,230)],closed=True);a.fill(p,c,40);a.stroke(p,c,30);return a
def star():
    a=Art(6);p=[]
    for i in range(10):
        r=390 if i%2==0 else 175;t=np.radians(-90+36*i);p.append((512+r*np.cos(t),530+r*np.sin(t)))
    p+=[p[0]];a.fill(p,'yellow',38);a.stroke(p,'orange',26);a.stroke(ell(455,500,8,8),'black',28);a.stroke(ell(570,500,8,8),'black',28);a.stroke(cat([(450,575),(512,615),(575,575)]),'black',18);return a
def flower():
    a=Art(7)
    a.stroke(cat([(512,560),(530,720),(500,900)]),'green',34);a.fill(cat([(520,800),(620,690),(740,700),(660,800)],closed=True),'green',28)
    for i in range(6):
        t=np.radians(60*i+30);a.fill(ell(512+165*np.cos(t),380+165*np.sin(t),92,92),'pink',34,30*i);a.stroke(ell(512+165*np.cos(t),380+165*np.sin(t),92,92),'red',18)
    a.fill(ell(512,380,85,85),'yellow',34);a.stroke(ell(512,380,85,85),'orange',18);return a
def whale():
    a=Art(8);p=cat([(130,560),(190,420),(380,350),(580,390),(720,520),(800,470),(790,340),(880,390),(960,320),(940,470),(860,560),(800,690),(600,770),(330,760),(180,690)],closed=True)
    a.fill(p,'blue',36);a.stroke(p,'black',22);a.stroke(cat([(170,650),(330,690),(520,680),(620,740)]),'teal',22);a.stroke(ell(290,520,12,12),'black',30)
    a.stroke(cat([(370,352),(365,230),(290,190)]),'teal',22);a.stroke(cat([(375,352),(390,230),(460,190)]),'teal',22);return a
def rainbow():
    a=Art(9)
    for i,c in enumerate(['red','orange','yellow','green','blue','purple']):a.stroke(ell(512,660,390-46*i,390-46*i,180,360),c,48)
    return a
def moon():
    a=Art(10);p=np.vstack([ell(500,512,350,350,-60,-300),ell(640,470,265,275,-255,-100)]);a.fill(p,'yellow',38);a.stroke(np.vstack([p,p[:1]]),'orange',24);a.stroke(cat([(250,520),(280,545),(310,520)]),'black',16);return a
def boat():
    a=Art(11);h=[(200,640),(830,640),(720,810),(310,810),(200,640)];a.fill(h,'red',36,10);a.stroke(h,'black',20);a.stroke([(510,640),(510,190)],'black',22)
    s1=cat([(535,220),(720,420),(770,590),(535,590)],closed=True);s2=[(485,280),(485,590),(280,590),(485,280)];a.fill(s2,'teal',34);a.stroke(s2,'black',18);a.fill([(535,215),(760,590),(535,590)],'yellow',34);a.stroke([(535,215),(760,590),(535,590),(535,215)],'black',18);return a
A=dict(hero=hero,fish=lambda:fish('orange','yellow',1),fish2=lambda:fish('teal','blue',2),butterfly=butterfly,heart=lambda:heart('red',4),heart2=lambda:heart('pink',5),star=star,flower=flower,whale=whale,rainbow=rainbow,moon=moon,boat=boat)
from multiprocessing import Pool
def go(k):A[k]().build(k)
if __name__=='__main__':
    with Pool(3) as p:p.map(go,A)
    th=[]
    for k in A:
        i=cv2.imread(f'art_{k}.png',-1).astype(np.float32);al=i[...,3:]/255;th.append(cv2.resize(i[...,:3]*al+245*(1-al),(400,400),interpolation=3))
cv2.imwrite('arts.jpg',np.vstack([np.hstack(th[j:j+4]) for j in(0,4,8)]))
