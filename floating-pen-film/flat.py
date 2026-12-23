import cv2,numpy as np
im=cv2.imread('f0.png').astype(np.float32)/255
im=im[7:-5,5:-7]; im=cv2.resize(im,(1062,1200),interpolation=cv2.INTER_CUBIC).clip(0,1)
H,W=im.shape[:2]
hsv=cv2.cvtColor(cv2.GaussianBlur(im,(0,0),3),cv2.COLOR_BGR2HSV)
m=(abs(hsv[...,0]-48)<7)&(hsv[...,1]>.2)&(hsv[...,1]<.55)&(hsv[...,2]>.5)
yy,xx=np.mgrid[0:H,0:W]; m&=((yy<290)|(yy>950))
m=cv2.erode(m.astype(np.uint8),np.ones((7,7)))>0
cv2.imwrite('ym.png',m*255)
x=xx/W-.5;y=yy/H-.5
B=np.stack([np.ones_like(x),x,y,x*x,y*y,x*y,x*x*y,y*y*x],-1)
lin=im**2.2; L=lin.mean(2)
c,*_=np.linalg.lstsq(B[m],np.log(L[m]),rcond=None)
g=np.exp(B@c); print(g.min(),g.max())
col=np.array([np.median((lin[...,i]/g)[m]) for i in range(3)])
T=(np.array([140,226,250])/255)**2.2
out=lin/g[...,None]*(T/col)
out=np.clip(out,0,None); out=out/(1+np.clip(out-.85,0,None)) # soft knee
o=np.clip(out,0,1)**(1/2.2)
# contrast: deepen darks
o=np.clip((o-.07)/.93,0,1)
cv2.imwrite('flat.png',(o*255).astype(np.uint8))
s=cv2.fastNlMeansDenoisingColored((o*255).astype(np.uint8),None,4,6,5,15)
cv2.imwrite('flat_s.png',cv2.resize(s,(708,800),interpolation=cv2.INTER_AREA))
