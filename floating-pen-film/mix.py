# original score + foley, synthesised from scratch (no samples => no licensing)
import numpy as np,soundfile as sf
from scipy.signal import butter,sosfilt,fftconvolve
SR=48000;fps=24
SH=dict(A=105,B=75,C=90,D=90,E=105,F=75,G=220);st={};c=0
for k,v in SH.items():st[k]=c/fps;c+=v
TOT=c/fps+1.0;N=int(TOT*SR);rng=np.random.default_rng(1);print(st,TOT)
def bp(x,lo,hi,o=2):return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2):return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2):return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def bus():return np.zeros((N,2))
def add(b,x,t,g=1.,pan=0.):
    i=int(t*SR)
    if i<0:x=x[-i:];i=0
    n=min(len(x),N-i)
    if n<=0:return
    b[i:i+n,0]+=x[:n]*g*np.cos((pan+1)*np.pi/4)*1.414;b[i:i+n,1]+=x[:n]*g*np.sin((pan+1)*np.pi/4)*1.414
z=np.load('stems.npz');b,dr,wet,fx,ir=[z[k].astype(float) for k in('b','dr','wet','fx','ir')];fx=np.stack([hp(fx[:,i],30) for i in(0,1)],1)
music=b+dr+wet*.75;music=np.stack([hp(music[:,i],28) for i in(0,1)],1)
from scipy.signal import resample_poly
vo=bus();gate=np.zeros(N);V='af_heart'
cues=[(0,.75),(1,st['B']+.55),(2,st['C']+.95),(3,st['E']+1.75),(4,st['G']+1.55),(5,st['G']+5.35)]
for i,t0 in cues:
    a,sr=sf.read(f'vo_{V}_{i}.wav');a=resample_poly(a,2,1) if sr==24000 else a;a=hp(a,85);a=a+.18*bp(a,2500,6000);r=np.sqrt((a[abs(a)>.02]**2).mean());a=a/r*.115;a=np.tanh(a*1.6)/1.6
    add(vo,a,t0);j=int((t0-.12)*SR);gate[max(j,0):j+len(a)+int(.25*SR)]=1
vw=np.stack([fftconvolve(vo[:,i],ir[:,i])[:N] for i in(0,1)],1)
g=np.convolve(gate,np.ones(int(.22*SR))/int(.22*SR),'same');duck=(1-.42*g)[:,None]
def nrm(x,r):return x/np.sqrt((x**2).mean())*r
rms=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9)
music=nrm(music,.045);fx=fx/np.abs(fx).max()*.42
ap=np.interp(np.arange(N)/SR,[0,st['B'],st['C'],st['C']+.1,st['G']+5,40],[.62,.8,.9,1.05,1.05,1.0])[:,None]
mix=music*ap*duck+fx*(1-.25*g)[:,None]+vo*1.05+vw*.05;print('music',rms(music),'fx',rms(fx),'vo',rms(vo[gate>0]))
t=np.arange(N)/SR;mix*=(np.clip(t/.25,0,1)*np.clip((c/fps+.35-t)/1.3,0,1))[:,None]
mix=np.tanh(mix*1.15)/1.15;print('peak',np.abs(mix).max());sf.write('mix.wav',mix[:int((c/fps)*SR)],SR)
