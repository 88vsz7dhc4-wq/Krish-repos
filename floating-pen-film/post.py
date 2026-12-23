# edit + grade + titles -> pipes to ffmpeg
import cv2,numpy as np,subprocess,sys,os
from PIL import Image,ImageDraw,ImageFont
W,H=1920,1080;EDL=[('A',7,105),('B',0,75),('C',5,90),('D',0,90),('E',0,105),('F',0,75),('G',0,220)]
SRC=sys.argv[1] if len(sys.argv)>1 else 'frames';OUT=sys.argv[2] if len(sys.argv)>2 else 'out.mp4'
cut={};c=0
for k,a,n in EDL:cut[k]=c;c+=n
TOT=c
def font(n,s):return ImageFont.truetype(f'fonts/{n}-normal.ttf',s)
def ss(a,b,x):x=np.clip((x-a)/(b-a),0,1);return x*x*x*(x*(x*6-15)+10)
def text(words,fnt,col,x,y,anchor='l',track=0,shadow=.0,sc=(10,60,70)):
    """pre-render each word on its own layer so it can float in"""
    L=[];sp=fnt.getlength(' ')+track*2.2;ws=[sum(fnt.getlength(ch)+track for ch in w)-track for w in words];tw=sum(ws)+sp*(len(words)-1);cx=x-(tw/2 if anchor=='c' else tw if anchor=='r' else 0)
    for w,l in zip(words,ws):
        im=Image.new('L',(W,H),0);d=ImageDraw.Draw(im);xx=cx
        if track:
            for ch in w:d.text((xx,y),ch,font=fnt,fill=255,anchor='ls');xx+=fnt.getlength(ch)+track
        else:d.text((xx,y),w,font=fnt,fill=255,anchor='ls')
        a=np.asarray(im,np.float32)/255;L.append((a,np.float32(col[::-1])/255,shadow,np.float32(sc[::-1])/255));cx+=l+sp
    return L
def shift(a,dy):return a if abs(dy)<.05 else cv2.warpAffine(a,np.float32([[1,0,0],[0,1,dy]]),(W,H),flags=cv2.INTER_LINEAR)
class Title:
    def __init__(s,t0,t1,layers,stag=3,dur=16,rise=26):s.__dict__.update(locals())
    def draw(s,im,f):
        if f<s.t0 or f>s.t1:return im
        o=1-ss(s.t1-10,s.t1,f)
        for i,(a,col,sh,sc) in enumerate(s.layers):
            q=ss(0,s.dur,f-s.t0-i*s.stag)
            if q<=0:continue
            dy=(1-q)*s.rise;m=shift(a,dy)
            if q<1:m=cv2.GaussianBlur(m,(0,0),.1+6*(1-q))
            if sh:
                g=cv2.resize(cv2.GaussianBlur(cv2.resize(m,(W//4,H//4),interpolation=3),(0,0),6),(W,H))[...,None]*sh*q*o;im=im*(1-g)+sc*g
            m=(m*q*o)[...,None];im=im*(1-m)+col*m
        return im
B6=lambda s:font('fredoka-latin-600',s);O4=lambda s:font('outfit-latin-400',s);O5=lambda s:font('outfit-latin-500',s)
NAVY=(24,30,92);WH=(255,255,255);INKO=(240,84,10);G=cut['G']
TT=[Title(18,cut['B']-3,text(['Draw','something','small.'],B6(74),NAVY,120,960)),
    Title(cut['B']+13,cut['C']-3,text(['Add','water.'],B6(74),NAVY,120,960)),
    Title(cut['C']+22,cut['D']-3,text(['Watch','it','come','alive.'],B6(74),NAVY,1800,960,'r',shadow=.45,sc=(232,246,248))),
    Title(cut['E']+54,cut['F']-1,text(['8','colors.'],B6(96),NAVY,W/2,152,'c')),
    Title(G+130,TOT+99,text(['Draw','it.'],B6(150),NAVY,1010,395),4,20,34),
    Title(G+144,TOT+99,text(['Float','it.'],B6(150),INKO,1010,548),4,20,34),
    Title(G+164,TOT+99,text(['ACCURA','FLOATING','PEN'],O5(38),NAVY,1016,640,track=5),2,18,14),
    Title(G+171,TOT+99,text(['Water','painting','pen','set','·','8','colors','·','AC-422'],O4(32),NAVY,1016,692),1,18,12)]
yy,xx=np.mgrid[0:H,0:W].astype(np.float32);rr=((xx-W/2)/(W/2))**2*.75+((yy-H/2)/(H/2))**2*.6;VIG=(1-.17*np.clip(rr,0,1.4)**1.5)[...,None]
rng=np.random.default_rng(0);GR=[cv2.GaussianBlur(rng.normal(size=(H,W)).astype(np.float32),(0,0),.7) for _ in range(6)]
TINT=dict(A=(1.0,.995,1.0),B=(1.0,.986,1.006),C=(1.0,.974,1.012),D=(1.0,.974,1.012),E=(1.0,.985,1.01),F=(1.0,.992,1.0),G=(1.0,.985,1.01));GAIN=dict(F=1.09)
def grade(im,k,f,n):
    # gentle S-curve, warm highlights / teal shadows, halation bloom, vignette, fine grain
    l=im.mean(2,keepdims=True);im=im+.085*(im-.5)*(1-(2*im-1)**2)*2
    im=im*np.float32(TINT[k])*GAIN.get(k,1)+(1-l)**2*np.float32([.012,.004,-.006])
    sm=cv2.resize(im.astype(np.float32),(W//4,H//4),interpolation=cv2.INTER_AREA);b=np.clip(sm-.80,0,1);b=cv2.GaussianBlur(b,(0,0),14)+.6*cv2.GaussianBlur(b,(0,0),4);im=im+cv2.resize(b,(W,H))*np.float32([.16,.22,.28])
    im=im*1.045;g=im.mean(2,keepdims=True);im=g+(im-g)*1.10
    return im*VIG
def load(k,i):
    p=f'{SRC}/{k}/{k}_{i:04d}.png' if SRC=='frames' else f'{SRC}/{k}/{min(i//2,len(os.listdir(SRC+"/"+k))-1):04d}.png'
    im=cv2.imread(p);assert im is not None,p
    if im.shape[1]!=W:
        im=cv2.resize(im,(W,H),interpolation=cv2.INTER_LANCZOS4).astype(np.float32);im=im+.45*(im-cv2.GaussianBlur(im,(0,0),1.3))
    return im.astype(np.float32)/255
def frame(f):
    for k,a,n in EDL:
        if cut[k]<=f<cut[k]+n:break
    i=f-cut[k];im=load(k,a+i)
    im=grade(im,k,i,n)
    # short light-leak dissolve into the group shot and the hero
    if k in 'DF' and i<9: im=im+(1-i/9)**2*.17
    for t in TT:im=t.draw(im,f)
    if f<10:im=1-(1-im)*ss(-3,10,f)       # opens from white
    if f>TOT-12:im=im+(1-im)*ss(TOT-12,TOT+2,f)*.0
    im=im+GR[f%6][...,None]*.0085
    return (im.clip(0,1)*255+.5).astype(np.uint8)
if __name__=='__main__':
    R=(0,TOT)
    if len(sys.argv)>3 and sys.argv[3]=='range':R=tuple(int(x) for x in sys.argv[4].split(':'))
    if len(sys.argv)>3 and sys.argv[3].startswith('still'):
        for f in sys.argv[4].split(','):cv2.imwrite(f'still_{int(f):04d}.png',frame(int(f)))
        sys.exit()
    from multiprocessing import Pool
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','24','-i','-','-ss',str(R[0]/24),'-i','mix_m.wav','-c:v','libx264','-preset','slow','-crf','15','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-c:a','aac','-b:a','320k','-movflags','+faststart','-shortest',OUT],stdin=subprocess.PIPE)
    with Pool(4) as q:
        for x in q.imap(frame,range(*R),chunksize=4):p.stdin.write(x.tobytes())
    p.stdin.close();p.wait();print(OUT,R)
