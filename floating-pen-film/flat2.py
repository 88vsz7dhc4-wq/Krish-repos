import cv2,numpy as np
im=cv2.imread('f0.png').astype(np.float32)/255
im=cv2.resize(im[7:-5,5:-7],(1062,1200),interpolation=cv2.INTER_CUBIC).clip(0,1)
H,W=im.shape[:2]; lin=im**2.2; m=cv2.imread('ym.png',0)>0
yy,xx=np.mgrid[0:H,0:W]; x=xx/W-.5;y=yy/H-.5
B=np.stack([np.ones_like(x),x,y,x*x,y*y,x*y,x*x*y,y*y*x],-1)
c,*_=np.linalg.lstsq(B[m],np.log(lin.mean(2)[m]),rcond=None); g=np.exp(B@c)
f=lin/g[...,None]
# white ref: brightest low-sat pixels in cloud area
r=f[1000:1050,465:590].reshape(-1,3); w=np.median(r[np.argsort(r.min(1))[-600:]],0); print('white',w)
o=(f/w*.93); o=o/(1+np.clip(o-.9,0,None)); o=o.clip(0,1)**(1/2.2)
o=((o-.10)/.90).clip(0,1)
hsv=cv2.cvtColor(o.astype(np.float32),cv2.COLOR_BGR2HSV); s=hsv[...,1]; hsv[...,1]=(s*1.18).clip(0,1)
o=cv2.cvtColor(hsv,cv2.COLOR_HSV2BGR)
med=np.median(o[m],0); print('yellow',med*255)
T=np.array([138,226,251])/255
# yellow flatten
lo=cv2.GaussianBlur(o,(0,0),2); hs=cv2.cvtColor(lo,cv2.COLOR_BGR2HSV)
k=np.exp(-((hs[...,0]-cv2.cvtColor(np.float32([[med]]),cv2.COLOR_BGR2HSV)[0,0,0])/9)**4)*(hs[...,1]>.22)*np.clip((hs[...,2]-.7)/.12,0,1)
reg=np.clip((255-yy)/50,0,1); reg=np.maximum(reg,np.clip((yy-945)/20,0,1))
k=cv2.GaussianBlur((k*reg).astype(np.float32),(0,0),1.2)[...,None]
o=o*(1-k*.92)+T*k*.92
u=(o.clip(0,1)*255).astype(np.uint8)
u=cv2.fastNlMeansDenoisingColored(u,None,4,6,5,15)
cv2.imwrite('flat_s.png',cv2.resize(u,(708,800),interpolation=cv2.INTER_AREA))
