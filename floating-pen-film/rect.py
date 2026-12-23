import cv2,numpy as np
W,H=1062,1200
dst=np.float32([[0,0],[W,0],[W,H],[0,H]])
def r(f,c,o):
    im=cv2.imread(f); M=cv2.getPerspectiveTransform(np.float32(c),dst)
    cv2.imwrite(o,cv2.warpPerspective(im,M,(W,H),flags=cv2.INTER_LANCZOS4))
s=1512/1500
S=lambda c:[(x*s,y*s) for x,y in c]
r('p0.png',S([(655,540),(1421,752),(996,1770),(247,1325)]),'f0.png')
r('p2.png',S([(263,983),(1137,872),(1224,1750),(461,1806)]),'f2.png')
a=cv2.imread('f0.png');b=cv2.imread('f2.png');cv2.imwrite('f02.png',np.hstack([a,b]))
