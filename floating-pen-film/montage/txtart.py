from PIL import Image,ImageDraw,ImageFont
import numpy as np
F='../work/fonts/fredoka-latin-700-normal.ttf'
def mk(n,t,col=(255,252,244),S=2048,pad=70):
    f=ImageFont.truetype(F,400);b=f.getbbox(t);f=ImageFont.truetype(F,int(400*(S-2*pad)/(b[2]-b[0])));b=f.getbbox(t);A=Image.new('L',(S,S),0);ImageDraw.Draw(A).text(((S-b[2]-b[0])/2,(S-b[3]-b[1])/2),t,font=f,fill=255)
    a=np.array(A);y,x=np.mgrid[0:S,0:S];rng=np.random.default_rng(1);n1=np.array(Image.fromarray((rng.random((24,24))*255).astype('uint8')).resize((S,S),3))/255.;c=np.zeros((S,S,4),'uint8');sh=(.93+.07*n1)[...,None];c[...,:3]=np.array(col)*sh;c[...,3]=a;Image.fromarray(c,'RGBA').save(f'../work/art_{n}.png');tm=np.clip(.04+.88*x/S+.10*(n1-.5),0.01,.99);Image.fromarray((tm*255).astype('uint8')).save(f'../work/time_{n}.png');print(n,(b[3]-b[1])/(S))
mk('tx1','THIS IS A');mk('tx2','DRAWING.')
