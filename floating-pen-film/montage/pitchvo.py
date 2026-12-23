import re,html,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
s=open('pitch/index.html').read();P=[html.unescape(x) for x in re.findall(r'<p>(.*?)</p>',s[s.index('id="pitch"'):s.index('</blockquote>')])];print(len(P),'lines')
src=open('music2.py').read();src=src[:src.index("drums,low,syn,wet,fx,vo=")].replace("TOT=20.0","TOT=60.0");exec(src)
k=Kokoro('../models/kokoro.onnx','../models/voices.bin');A=[];t=.9
for p in P:
    a,sr=k.create(p,voice='af_heart',speed=.96,lang='en-us');q=np.flatnonzero(abs(a)>.01);a=a[max(q[0]-300,0):q[-1]+1500];A.append((t,resample_poly(a,2,1)));t+=len(a)/sr+.62
end=t+1.2;print('length %.1fs'%end);N=int(end*SR);V=bus();m=bus();gate=np.zeros(N)
for t0,a in A:
    a=F(a,90,'high');a=a+.22*F(a,[2800,7500],'band');a/=np.sqrt((a[abs(a)>.02]**2).mean());add(V,sat(a*.15,1.4),t0);i=int(t0*SR);gate[i:i+len(a)]=1
CH=[([43,55,58,62],[74,77,82,77]),([39,55,58,63],[75,79,82,79]),([46,53,58,65],[74,77,82,86]),([41,57,60,65],[72,77,81,84])]
b=0;L=int(end/4)+1
for i in range(L):
    ch,ar=CH[i%4];ch,ar=(CH[2] if i==L-1 else (ch,ar));add(m,pad(ch,4.5,900),i*4-.2,.5)
    for j in range(8):
        T0=i*4+j*.5
        if T0<end-1.5:add(m,pluck(ar[j%4],.7,.6),T0,.07+.02*(j%2==0),.6*np.sin(j+i));
    if i>0:
        for j in(0,2):add(m,boom(.5,44)*.5,i*4+j,.35)
    add(m,bell(ar[2],2.4),i*4,.07,.3)
add(m,bub(520,.16),A[1][0]+.3,.25);add(m,splash(1.3,.5),A[1][0]-.25,.35)
q=np.arange(int(2.2*SR))/SR;ir=np.stack([F(R.standard_normal(len(q))*np.exp(-q*3),6000) for _ in(0,1)],1);ir/=np.sqrt((ir**2).sum(0));rv=lambda b:np.stack([fftconvolve(b[:,i],ir[:,i])[:N] for i in(0,1)],1)
g=np.convolve(gate,np.ones(9600)/9600,'same')[:,None];mix=(m*.5+rv(m)*.35)*(1-.5*g)+V*1.5+rv(V)*.10;e=np.ones(N);n=int(1.1*SR);e[-n:]=np.linspace(1,0,n)**1.5;mix*=e[:,None];mix*=.89/np.abs(mix).max();sf.write('pitch.wav',np.tanh(mix*1.3)/np.tanh(1.3)*.89,SR)
