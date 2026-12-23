"""particles -> smooth surface (marching cubes) + spray droplets, edges blended to a flat sea so it can sit in an infinite pool"""
import numpy as np,sys,os
from scipy.ndimage import gaussian_filter,zoom
from skimage.measure import marching_cubes
from multiprocessing import Pool
CFG=dict(pour=(160,160,100,.125,None,0),burst=(112,112,150,.088,2.6,1.6),slam=(190,112,72,.125,None,0),crown=(176,120,118,.17,3.0,2.2))
def one(a):
    k,f=a;nx,ny,nz,dx,h0,edge=CFG[k];p=np.load(f'{k}/{f:04d}.npz')['p'].astype(np.float32)
    s=1.35;h=dx/s;N=(int(nx*s),int(ny*s),int(nz*s));q=p/h-.5;i=np.floor(q).astype(int);fr=q-i;D=np.zeros(np.prod(N),np.float32)
    for c in range(8):
        o=np.array([c&1,c>>1&1,c>>2&1]);w=np.prod(np.where(o,fr,1-fr),1);j=np.clip(i+o,0,np.array(N)-1);D+=np.bincount(j[:,0]*N[1]*N[2]+j[:,1]*N[2]+j[:,2],w,minlength=len(D)).astype(np.float32)
    D=D.reshape(N)/(8/s**3);G=gaussian_filter(np.minimum(D,1.15),1.0)
    G[:2]=G[2];G[-2:]=G[-3];G[:,:2]=G[:,2:3];G[:,-2:]=G[:,-3:-2];G[:,:,:3]=1 if h0 else np.maximum(G[:,:,:3],np.minimum(G[:,:,3:4]*1.25,1))
    z=(np.arange(N[2])+.5)*h
    if h0:
        X=(np.arange(N[0])+.5)*h;Y=(np.arange(N[1])+.5)*h;e=np.minimum(np.minimum(X,nx*dx-X)[:,None],np.minimum(Y,ny*dx-Y)[None]);w=np.clip((e-.25)/edge,0,1);w=(w*w*(3-2*w))[...,None]
        flat=np.clip(.5-(z-h0)/(2.4*h),0,1)[None,None];G=G*w+flat*(1-w)
    v,t,_,_=marching_cubes(np.pad(G,((0,0),(0,0),(0,1))),.42);v=(v+.5)*h;t=t[:,::-1]
    # spray: isolated particles not represented by the surface
    ij=np.clip((p/h).astype(int),0,np.array(N)-1);iso=G[ij[:,0],ij[:,1],ij[:,2]]<.30
    if h0:iso&=p[:,2]>h0+.15
    d=p[iso];rng=np.random.default_rng(1);idx=np.flatnonzero(iso);keep=(idx*2654435761%97)<(97 if len(d)<2500 else 97*2500/len(d));d=d[keep];r=(.18+.42*((idx[keep]*7919%101)/101)**2.2)*dx*1.25
    np.savez(f'{k}/m{f:04d}.npz',v=v.astype(np.float32),t=t.astype(np.int32),d=d,r=r.astype(np.float32));os.remove(f'{k}/{f:04d}.npz') if '--rm' in sys.argv else None
    return len(v),len(d)
if __name__=='__main__':
    k=sys.argv[1];F=sorted(int(x[:4]) for x in os.listdir(k) if x[0]!='m')
    with Pool(3) as P:r=P.map(one,[(k,f) for f in F],chunksize=1)
    print(k,len(F),'meshes; verts',r[len(r)//2],r[-1])
