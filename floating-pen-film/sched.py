# pen timing: eased strokes, and real lift-travel-land moves between them
import numpy as np
P=np.load('path_hero.npy');T=P[:,0];g=np.where(np.diff(T)>.0022)[0][:6]
F0,F1,SUB=7,109,20;T0=.066
st=[];a=0
for e in g:st.append((a,e));a=e+1
gapf=[4.0+.95*np.hypot(*(P[st[i+1][0],1:]-P[st[i][1],1:]))*10.2 for i in range(len(st)-1)]
L=[T[e]-max(T[s],T0) for s,e in st];per=(F1-F0-sum(gapf));out=[]
w=np.array(L)**.85;w=w/w.sum()*per      # short strokes get slightly more time
s3=lambda q:q*q*(3-2*q)
for i,(s,e) in enumerate(st):
    n=int(round(w[i]*SUB));q=np.arange(n)/n;q=q if i==0 else .6*q+.4*s3(q);t=max(T[s],T0)+q*L[i]
    out.append(np.stack([t,np.interp(t,T[s:e+1],P[s:e+1,1]),np.interp(t,T[s:e+1],P[s:e+1,2]),0*t],1))
    if i<len(gapf):
        n=int(round(gapf[i]*SUB));q=np.arange(n)/n;m=q**3*(q*(q*6-15)+10);A,B=P[e],P[st[i+1][0]]
        out.append(np.stack([0*q+T[e]+1e-5,A[1]+(B[1]-A[1])*m,A[2]+(B[2]-A[2])*m,np.sin(np.pi*q)**1.0*(.55+.09*gapf[i])],1))
o=np.vstack(out);o=np.vstack([o]+[o[-1:]]*(SUB*12));np.savez('sched.npz',o=o,F0=F0,SUB=SUB)
d=np.hypot(*np.diff(o[::SUB,1:3],axis=0).T)*10.2;print('gap frames',np.round(gapf,1),'stroke frames',np.round(w,1),'max tip travel cm/frame',d.max().round(2))
