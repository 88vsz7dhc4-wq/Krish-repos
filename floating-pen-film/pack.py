import cv2,numpy as np,json
a=cv2.imread('label4x.png').astype(np.float32)/255;H,W=a.shape[:2]
T=np.float32([140,226,251])/255
hs=cv2.cvtColor(cv2.GaussianBlur(a,(0,0),4),cv2.COLOR_BGR2HSV);yy=np.mgrid[0:H,0:W][0]/H
k=((hs[...,0]>34)&(hs[...,0]<66)&(hs[...,1]>.2)&(hs[...,2]>.80)).astype(np.float32)
xx=np.mgrid[0:H,0:W][1]/W;k[(xx>.885)&(yy>.92)&(yy<.995)]=0;k=cv2.GaussianBlur(k,(0,0),3)
reg=np.maximum(np.clip((.205-yy)/.05,0,1),np.clip((yy-.795)/.012,0,1)).astype(np.float32)
k=(k*reg)[...,None]
det=a-cv2.GaussianBlur(a,(0,0),25)
a=a*(1-k)+(T+det*.35)*k
e=(yy>.984)&(xx>.5)&(xx<.7);a[e]=T;u=(a.clip(0,1)*255).astype(np.uint8);cv2.imwrite('tex_front.png',u)
# window polygon (1062x1200 space)
P=[(128,947),(934,947),(934,735),(930,712),(917,686),(893,660),(862,640),(815,619),(760,601),(700,588),(640,580),(580,576),(520,576),(460,579),(400,585),(340,596),(285,610),(240,626),(200,645),(170,665),(148,688),(133,712),(128,735)]
json.dump([(x/1062,1-y/1200) for x,y in P],open('window.json','w'))
v=u.copy();cv2.polylines(v,[(np.float32(P)*[W/1062,H/1200]).astype(int)],True,(255,0,255),3);cv2.imwrite('v.jpg',cv2.resize(v,(1062,1200),interpolation=3))
# side + top strips
Y=(T*255)
def cut(x0,y0,x1,y1):return u[int(y0*H):int(y1*H),int(x0*W):int(x1*W)].astype(np.float32)
logo=cut(.345,.025,.655,.155);drop=cut(.025,.028,.198,.168);ac=cut(.75,.07,.96,.12);ti=cut(.12,.23,.88,.335)
def navy(c):
    d=np.linalg.norm(c-np.float32([95,25,30]),axis=2);m=((d<95)&(c[...,0]>c[...,2]*1.35)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((15,15)));return m
m=navy(ti);n,l,s,_=cv2.connectedComponentsWithStats(m);m=np.isin(l,[i for i in range(1,n) if s[i,4]>4000]).astype(np.uint8)
o=cv2.GaussianBlur(cv2.dilate(m,cv2.getStructuringElement(2,(29,29))).astype(np.float32),(0,0),1.5)[...,None];mi=cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2)[...,None]
def paste(cv,im,x,y,w,al=None):
    h=int(im.shape[0]*w/im.shape[1]);im=cv2.resize(im,(w,h),interpolation=3)
    if al is None:al=np.ones((h,w,1),np.float32)
    else:al=cv2.resize(al,(w,h),interpolation=3)[...,None]
    cv[y:y+h,x:x+w]=cv[y:y+h,x:x+w]*(1-al)+im*al
def strip(L,D,blobs):
    c=np.ones((D,L,3),np.float32)*Y
    if blobs:
        for (x,y,r,col) in [(.42,.0,.42,(228,214,150)),(.50,.05,.30,(20,120,245)),(.62,.95,.55,(214,206,150)),(.57,.1,.22,(60,150,70))]:
            q=np.zeros((D,L),np.float32);cv2.circle(q,(int(x*L),int(y*D)),int(r*D*1.5),1,-1,cv2.LINE_AA);c=c*(1-q[...,None])+np.float32(col)*q[...,None]
    w=int(.155*L);paste(c,logo,int(.06*L),(D-int(logo.shape[0]*w/logo.shape[1]))//2,w)
    w=int(.42*L);h=int(ti.shape[0]*w/ti.shape[1]);y=(D-h)//2
    paste(c,np.ones_like(ti)*250,int(.32*L),y,w,o[...,0]);paste(c,ti*mi+np.float32([95,25,30])*(1-mi),int(.32*L),y,w,mi[...,0])
    w=int(.075*L);paste(c,drop,int(.77*L),(D-int(drop.shape[0]*w/drop.shape[1]))//2,w)
    w=int(.105*L);paste(c,ac,int(.87*L),(D-int(ac.shape[0]*w/ac.shape[1]))//2,w);return c.clip(0,255).astype(np.uint8)
s=strip(2400,326,True);cv2.imwrite('tex_side.png',cv2.rotate(s,cv2.ROTATE_90_CLOCKWISE));t=strip(2400,370,False);cv2.imwrite('tex_top.png',t)
cv2.imwrite('v2.jpg',np.vstack([s,t])[:, ::1][::2,::2])
