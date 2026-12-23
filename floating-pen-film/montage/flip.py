"""compact 3D FLIP/APIC-style liquid solver (numba) -> meshes. Written for this film."""
import numpy as np,numba as nb,sys,os,time
from numba import njit,prange
nb.set_num_threads(4)
@njit(parallel=True,fastmath=True,cache=True)
def p2g(p,v,n,off,axis,T):
    nx,ny,nz=n;G=np.zeros((T,nx,ny,nz),np.float32);W=np.zeros((T,nx,ny,nz),np.float32);N=len(p)
    for t in prange(T):
        for i in range(N*t//T,N*(t+1)//T):
            x=p[i,0]-off[0];y=p[i,1]-off[1];z=p[i,2]-off[2];a=int(np.floor(x));b=int(np.floor(y));c=int(np.floor(z));fx=x-a;fy=y-b;fz=z-c
            for di in range(2):
                for dj in range(2):
                    for dk in range(2):
                        I=a+di;J=b+dj;K=c+dk
                        if 0<=I<nx and 0<=J<ny and 0<=K<nz:
                            w=(fx if di else 1-fx)*(fy if dj else 1-fy)*(fz if dk else 1-fz);G[t,I,J,K]+=w*v[i,axis];W[t,I,J,K]+=w
    O=np.zeros((nx,ny,nz),np.float32);S=np.zeros((nx,ny,nz),np.float32)
    for I in prange(nx):
        for J in range(ny):
            for K in range(nz):
                g=0.;w=0.
                for t in range(T):g+=G[t,I,J,K];w+=W[t,I,J,K]
                S[I,J,K]=w
                if w>1e-6:O[I,J,K]=g/w
    return O,S
@njit(fastmath=True,inline='always')
def smp(g,x,y,z):
    nx,ny,nz=g.shape;x=min(max(x,0.),nx-1.001);y=min(max(y,0.),ny-1.001);z=min(max(z,0.),nz-1.001);a=int(x);b=int(y);c=int(z);fx=x-a;fy=y-b;fz=z-c
    return ((g[a,b,c]*(1-fx)+g[a+1,b,c]*fx)*(1-fy)+(g[a,b+1,c]*(1-fx)+g[a+1,b+1,c]*fx)*fy)*(1-fz)+((g[a,b,c+1]*(1-fx)+g[a+1,b,c+1]*fx)*(1-fy)+(g[a,b+1,c+1]*(1-fx)+g[a+1,b+1,c+1]*fx)*fy)*fz
@njit(parallel=True,fastmath=True,cache=True)
def g2p(p,v,u0,v0,w0,u1,v1,w1,fl,dt,n):
    nx,ny,nz=n
    for i in prange(len(p)):
        x,y,z=p[i,0],p[i,1],p[i,2]
        a=smp(u1,x,y-.5,z-.5);b=smp(v1,x-.5,y,z-.5);c=smp(w1,x-.5,y-.5,z);da=a-smp(u0,x,y-.5,z-.5);db=b-smp(v0,x-.5,y,z-.5);dc=c-smp(w0,x-.5,y-.5,z)
        v[i,0]=fl*(v[i,0]+da)+(1-fl)*a;v[i,1]=fl*(v[i,1]+db)+(1-fl)*b;v[i,2]=fl*(v[i,2]+dc)+(1-fl)*c
        mx=x+.5*dt*a;my=y+.5*dt*b;mz=z+.5*dt*c
        p[i,0]=min(max(x+dt*smp(u1,mx,my-.5,mz-.5),1.01),nx-1.01);p[i,1]=min(max(y+dt*smp(v1,mx-.5,my,mz-.5),1.01),ny-1.01);p[i,2]=min(max(z+dt*smp(w1,mx-.5,my-.5,mz),1.01),nz-1.01)
@njit(parallel=True,fastmath=True,cache=True)
def lap(x,fl,dg,o):
    nx,ny,nz=x.shape;s=0.
    for i in prange(1,nx-1):
        for j in range(1,ny-1):
            for k in range(1,nz-1):
                if fl[i,j,k]:
                    q=dg[i,j,k]*x[i,j,k]-(x[i-1,j,k]+x[i+1,j,k]+x[i,j-1,k]+x[i,j+1,k]+x[i,j,k-1]+x[i,j,k+1]);o[i,j,k]=q;s+=q*x[i,j,k]
    return s
def solve(b,fl,dg,x,it=140,tol=2e-3):
    x*=fl;Ap=np.zeros_like(b);lap(x,fl,dg,Ap);r=(b-Ap)*fl;iD=np.where(fl&(dg>0),1/np.maximum(dg,1),0).astype(np.float32);z=r*iD;p=z.copy();rz=float((r*z).sum(dtype=np.float64));m0=np.abs(b).max()+1e-9
    for i in range(it):
        a=rz/(lap(p,fl,dg,Ap)+1e-20);x+=np.float32(a)*p;r-=np.float32(a)*Ap
        if i%8==7 and np.abs(r).max()<tol*m0:break
        z=r*iD;q=float((r*z).sum(dtype=np.float64));p*=np.float32(q/(rz+1e-20));p+=z;rz=q
    return x,i
def run(name,n,dx,p,v,solid,frames,dtf,g=981.,flip=.97,floor=True,emit=None,sink=0):
    """solid(t,X,Y,Z)->(mask,(vx,vy,vz)) cm, cm/s ; positions stored in cm"""
    os.makedirs(name,exist_ok=True);n=np.array(n);X,Y,Z=[a.astype(np.float32) for a in np.meshgrid(*[(np.arange(m)+.5)*dx for m in n],indexing='ij')]
    p=(p/dx).astype(np.float32);v=(v/dx).astype(np.float32);G=g/dx;P=np.zeros(tuple(n),np.float32);t=0.;T0=time.time();ns=tuple(int(a) for a in n)
    wall=np.zeros(ns,bool);wall[0]=wall[-1]=1;wall[:,0]=wall[:,-1]=1;wall[:,:,0]=1
    for f in range(frames):
        if sink:
            k=(p[:,0]>sink)&(p[:,0]<n[0]-sink)&(p[:,1]>sink)&(p[:,1]<n[1]-sink);p=p[k];v=v[k]
        if emit and f:
            a,b_=emit(f);p=np.vstack([p,(a/dx).astype(np.float32)]);v=np.vstack([v,(b_/dx).astype(np.float32)])
        np.savez(f'{name}/{f:04d}.npz',p=(p*dx).astype(np.float16));done=0.
        while done<dtf-1e-9:
            vm=max(float(np.abs(v).max()),1.);dt=min(dtf-done,max(3.5/vm,dtf/5))
            u,wu=p2g(p,v,(ns[0]+1,ns[1],ns[2]),(0.,.5,.5),0,4);w_,wv=p2g(p,v,(ns[0],ns[1]+1,ns[2]),(.5,0.,.5),1,4);w,ww=p2g(p,v,(ns[0],ns[1],ns[2]+1),(.5,.5,0.),2,4)
            u0,v0,w0=u.copy(),w_.copy(),w.copy();w-=(G*dt)*(ww>0)
            c=p.astype(np.int32);fl=np.zeros(ns,bool);fl[c[:,0],c[:,1],c[:,2]]=1
            sm,sv=solid(t+dt,X,Y,Z);so=wall|sm;fl&=~so
            VS=[np.where(sm,sv[a]/dx,0).astype(np.float32) for a in range(3)]
            for a,(q) in enumerate((u,w_,w)):
                s1=[slice(None)]*3;s2=[slice(None)]*3;s1[a]=slice(1,None);s2[a]=slice(None,-1);i=[slice(None)]*3;i[a]=slice(1,-1);A=so[tuple(s1)];B=so[tuple(s2)]
                r=q[tuple(i)];r[:]=np.where(A,VS[a][tuple(s1)],np.where(B,VS[a][tuple(s2)],r))
            b=-((u[1:]-u[:-1])+(w_[:,1:]-w_[:,:-1])+(w[:,:,1:]-w[:,:,:-1]))*fl
            ns_=(~so).astype(np.float32);dg=np.zeros(ns,np.float32);dg[1:-1,1:-1,1:-1]=ns_[:-2,1:-1,1:-1]+ns_[2:,1:-1,1:-1]+ns_[1:-1,:-2,1:-1]+ns_[1:-1,2:,1:-1]+ns_[1:-1,1:-1,:-2]+ns_[1:-1,1:-1,2:]
            P,it=solve(b.astype(np.float32),fl,dg,P)
            for a,q in enumerate((u,w_,w)):
                s1=[slice(None)]*3;s2=[slice(None)]*3;s1[a]=slice(1,None);s2[a]=slice(None,-1);i=[slice(None)]*3;i[a]=slice(1,-1);S1=tuple(s1);S2=tuple(s2)
                ok=~(so[S1]|so[S2])&(fl[S1]|fl[S2]);q[tuple(i)]-=((P*fl)[S1]-(P*fl)[S2])*ok
            g2p(p,v,u0,v0,w0,u,w_,w,flip,dt,ns)
            c=np.minimum(p.astype(np.int32),n-1);ins=sm[c[:,0],c[:,1],c[:,2]]      # push out of moving solid
            if ins.any():v[ins]=np.array([VS[a].max() if VS[a].max()>-VS[a].min() else VS[a].min() for a in range(3)],np.float32);p[ins]+=v[ins]*dt*.5;np.clip(p,1.01,n-1.01,out=p)
            done+=dt;t+=dt
        if f%8==0:print(name,f,'%.0fs'%(time.time()-T0),'pcg',it,'np',len(p),'zmax %.1f'%(p[:,2].max()*dx),flush=True)
def fillbox(lo,hi,dx,ppc=2,seed=0):
    h=dx/ppc;a=[np.arange(l+h/2,u,h) for l,u in zip(lo,hi)];q=np.stack(np.meshgrid(*a,indexing='ij'),-1).reshape(-1,3);return q+np.random.default_rng(seed).uniform(-.35,.35,q.shape)*h
if __name__=='__main__':
    k=sys.argv[1]
    if k=='burst':       # a pen shoots up through the surface. slow motion: 1 film frame = 1/170 s
        n=(112,112,150);dx=.088;c=n[0]*dx/2;h0=2.6;p=fillbox((dx,)*3,((n[0]-1)*dx,(n[1]-1)*dx,h0),dx);r=np.hypot(p[:,0]-c,p[:,1]-c);p=p[r>.8]
        def sol(t,X,Y,Z):
            top=h0-1.0+230*t-420*t*t;return (np.hypot(X-c,Y-c)<.80)&(Z<top)&(Z>top-13.3),(0,0,max(230-840*t,0))
        run('burst',n,dx,p,np.zeros_like(p),sol,52,1/170)
    if k=='slam':        # sheet of water racing across the plate
        n=(190,112,72);dx=.125;p=fillbox((dx,dx,dx),(5.2,(n[1]-1)*dx,3.6),dx,seed=1);rng=np.random.default_rng(2);v=np.zeros_like(p);y=p[:,1];v[:,0]=165+22*np.sin(y*1.1+.5)+14*np.sin(y*2.7+1.);v[:,2]=18*np.sin(y*1.9)+10
        def sol(t,X,Y,Z):return np.zeros(X.shape,bool),(0,0,0)
        run('slam',n,dx,p,v,sol,30,1/150)
    if k=='crown':       # air-cushion of the box punches the surface, water crowns around it
        n=(176,120,118);dx=.17;cx,cy=n[0]*dx/2,n[1]*dx/2;h0=3.0;p=fillbox((dx,)*3,((n[0]-1)*dx,(n[1]-1)*dx,h0),dx)
        def sol(t,X,Y,Z):
            b=h0+.6-150*t if t<.016 else h0-1.8+75*(t-.016);return (abs(X-cx)<6.3)&(abs(Y-cy)<1.25)&(Z>b)&(Z<b+3)&(b<h0+1.5),(0,0,-150 if t<.016 else 75)
        v=np.zeros_like(p);x,y=p[:,0]-cx,p[:,1]-cy;qx=np.maximum(abs(x)-6.3,0);qy=np.maximum(abs(y)-1.25,0);d=np.hypot(qx,qy);th=np.arctan2(y*3,x);nz_=1+.22*np.sin(th*9+1)+.20*np.sin(th*17+2.2)+.14*np.sin(th*31);k=(d>.05)&(d<1.7)&(p[:,2]>h0-1.9);v[k,2]=(235*nz_*(1-.35*d/1.7))[k];v[k,0]=(np.sign(x)*(18+75*(qx>0)))[k];v[k,1]=(np.sign(y)*(55*(qy>0)))[k]
        run('crown',n,dx,p,v,sol,56,1/130)

    if k=='pour':        # thick stream hits the plate
        n=(160,160,100);dx=.125;cx,cy=10.,12.;V=185.;dtf=1/190;top=(n[2]-1)*dx-.02;Rj=1.45
        def col(a,b,sd):
            q=fillbox((cx-Rj,cy-Rj,a),(cx+Rj,cy+Rj,b),dx,seed=sd);r=np.hypot(q[:,0]-cx,q[:,1]-cy);th=np.arctan2(q[:,1]-cy,q[:,0]-cx);return q[r<Rj*(1+.05*np.sin(3*th+q[:,2]*.9))]
        p=col(1.0,top,1);p=p[p[:,2]>1.0+.55*(np.hypot(p[:,0]-cx,p[:,1]-cy)/Rj)**2];v=np.zeros_like(p);v[:,2]=-V
        def em(f):
            q=col(top-V*dtf,top,100+f);w=np.zeros_like(q);w[:,2]=-V;return q,w
        run('pour',n,dx,p,v,lambda t,X,Y,Z:(np.zeros(X.shape,bool),(0,0,0)),25,dtf,emit=em,sink=3)
