import bpy,numpy as np,json,math,sys,os
from mathutils import Vector,Matrix,Euler
from mathutils.geometry import tessellate_polygon
D=os.path.dirname(os.path.abspath(__file__))+'/'
def lin(h):
    h=h.lstrip('#');c=[int(h[i:i+2],16)/255 for i in(0,2,4)];return tuple(((x+.055)/1.055)**2.4 if x>.04045 else x/12.92 for x in c)+(1,)
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;s.render.engine='CYCLES';c=s.cycles;c.device='CPU'
    c.use_adaptive_sampling=False;c.adaptive_threshold=.03;c.samples=64;c.adaptive_min_samples=16;c.use_denoising=True;c.denoiser='OPENIMAGEDENOISE';c.denoising_prefilter='FAST'
    c.max_bounces=4;c.diffuse_bounces=1;c.glossy_bounces=2;c.transmission_bounces=3;c.use_light_tree=False;c.transparent_max_bounces=12;c.caustics_reflective=False;c.caustics_refractive=False;c.sample_clamp_indirect=3
    s.render.use_persistent_data=True;s.render.threads_mode='FIXED';s.render.threads=4
    s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.fps=24;s.view_settings.view_transform='Khronos PBR Neutral';s.view_settings.exposure=0.0
    s.render.image_settings.file_format='PNG';w=bpy.data.worlds.new('w');s.world=w;return s
def world(top,bot,st=1.):
    w=bpy.context.scene.world;w.use_nodes=True;n=w.node_tree.nodes;l=w.node_tree.links;bg=n.get('Background') or n.new('ShaderNodeBackground')
    out=n.get('World Output') or n.new('ShaderNodeOutputWorld');l.new(bg.outputs[0],out.inputs[0])
    tc=n.new('ShaderNodeTexCoord');sp=n.new('ShaderNodeSeparateXYZ');r=n.new('ShaderNodeValToRGB');l.new(tc.outputs['Generated'],sp.inputs[0]);l.new(sp.outputs[2],r.inputs[0])
    r.color_ramp.elements[0].color=bot;r.color_ramp.elements[1].color=top;r.color_ramp.elements[0].position=0;r.color_ramp.elements[1].position=.6;l.new(r.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=st
def mat(name,col,rough=.5,coat=0,sss=0,spec=.5):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=col;b.inputs['Roughness'].default_value=rough;b.inputs['Coat Weight'].default_value=coat;b.inputs['Coat Roughness'].default_value=.06;b.inputs['Specular IOR Level'].default_value=spec
    if sss:b.inputs['Subsurface Weight'].default_value=sss;b.inputs['Subsurface Radius'].default_value=(.3,.25,.2)
    return m
def img(p,cs='sRGB'):
    i=bpy.data.images.load(D+p,check_existing=True);i.colorspace_settings.name=cs;return i
def texmat(name,f,rough=.42,coat=.25):
    m=mat(name,(1,1,1,1),rough,coat);n=m.node_tree.nodes;t=n.new('ShaderNodeTexImage');t.image=img(f);t.interpolation='Cubic';t.extension='EXTEND';m.node_tree.links.new(t.outputs[0],n['Principled BSDF'].inputs['Base Color']);n['Principled BSDF'].inputs['Coat Roughness'].default_value=.22;return m
def mesh(name,v,f,uv=None,m=None,smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,x)) for x in v],[],f);me.update()
    if uv is not None:
        u=me.uv_layers.new();idx=np.empty(len(me.loops),int);me.loops.foreach_get('vertex_index',idx);u.data.foreach_set('uv',np.float32(uv)[idx].ravel())
    if smooth:me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    o=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(o)
    if m:me.materials.append(m)
    return o
def lathe(name,prof,m,seg=96,mats=None):
    prof=np.array(prof,float);n=len(prof);v=[];f=[]
    for i in range(seg):
        a=2*math.pi*i/seg;v+=[(r*math.cos(a),r*math.sin(a),z) for r,z in prof]
    for i in range(seg):
        j=(i+1)%seg
        for k in range(n-1):f.append((i*n+k,j*n+k,j*n+k+1,i*n+k+1))
    o=mesh(name,v,f,None,m,True)
    if mats:
        for q in mats[0]:o.data.materials.append(q)
        for i,p in enumerate(o.data.polygons):p.material_index=mats[1][i%(n-1)]
    return o
def rnd(r,z0,z1,b=.12,n=5):  # rounded cylinder profile
    p=[(0,z0)];
    for i in range(n+1):a=math.pi/2*i/n;p.append((r-b+b*math.sin(a),z0+b-b*math.cos(a)))
    for i in range(n+1):a=math.pi/2*i/n;p.append((r-b+b*math.cos(a),z1-b+b*math.sin(a)))
    return p+[(0,z1)]
# order as in the box, left to right
PENS=[('forest','#24382c'),('sage','#93a884'),('lilac','#b79ad8'),('aqua','#a3c3c1'),('orange','#ffa143'),('blush','#f3d3de'),('yellow','#f0df74'),('blue','#4f8fd6')]
INK=['#1c1c22','#1e9e52','#8642be','#14a5aa','#f06408','#f46096','#ffc814','#1870d6']
_pm={}
def penmat(i):
    if i not in _pm or _pm[i][0]!=id(bpy.context.scene):_pm[i]=(id(bpy.context.scene),mat('pen%d'%i,lin(PENS[i][1]),.38,.15,0))
    return _pm[i][1]
def pen(i,cap=True):
    """origin at nib tip (z=0) if uncapped; at bottom end if capped"""
    e=bpy.data.objects.new('pen%d'%i,None);bpy.context.collection.objects.link(e);R=.74;m=penmat(i);parts=[]
    if cap:
        parts.append(lathe('b',rnd(R,0,8.96,.16),m,64));parts.append(lathe('g',[(R-.05,8.8),(R-.05,9.2)],m,64));parts.append(lathe('c',rnd(R,9.02,13.3,.16),m,64))
    else:
        w=mat('grip',lin('#f7f5f0'),.3,.4);k=mat('nib%d'%i,lin(INK[i]),.75)
        parts.append(lathe('n',[(0,0),(.07,.012),(.12,.05),(.14,.12),(.15,.55)],k,32))
        parts.append(lathe('h',[(.15,.42),(.24,.44),(.27,.5),(.34,1.15),(.38,1.22),(.5,1.3),(.56,1.42),(.62,2.35),(.62,2.5)],w,64))
        parts.append(lathe('b',[(.60,2.42),(.70,2.42),(.74,2.48),(.74,11.9),(.71,12.03),(.6,12.1),(0,12.12)],m,64))
    for p in parts:p.parent=e
    return e
BW,BH,BD=13.0,14.7,2.0
def box(pens=True):
    e=bpy.data.objects.new('box',None);bpy.context.collection.objects.link(e);P=[]
    w,h,d,b=BW/2,BH,BD/2,.05
    fm=texmat('front','tex_front.png');sm=texmat('side','tex_side.png');tm=texmat('top','tex_top.png');card=mat('card',lin('#f3e8c4'),.6);ed=mat('edge',lin('#fae18c'),.42,.25);yl=ed
    win=json.load(open(D+'window.json'));hole=[(-w+x*BW,y*BH) for x,y in win];outer=[(-w+b,b),(w-b,b),(w-b,h-b),(-w+b,h-b)]
    pts=outer+hole;tri=tessellate_polygon([[Vector((x,y,0)) for x,y in outer],[Vector((x,y,0)) for x,y in hole]])
    f=[]
    for t in tri:
        a,q,c=[pts[i] for i in t];s=(q[0]-a[0])*(c[1]-a[1])-(q[1]-a[1])*(c[0]-a[0]);f.append(tuple(t) if s>0 else tuple(t)[::-1])
    P.append(mesh('front',[(x,-d,y) for x,y in pts],f,[((x+w)/BW,y/BH) for x,y in pts],fm))
    n=len(hole);v=[(x,-d,y) for x,y in hole]+[(x,-d+.07,y) for x,y in hole];P.append(mesh('cut',v,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],None,card))
    P.append(mesh('inner',[(x,-d+.07,y) for x,y in pts],[tuple(t)[::-1] for t in f],None,card))
    def quad(nm,v,m,uv=[(0,0),(1,0),(1,1),(0,1)]):P.append(mesh(nm,v,[(0,1,2,3)],uv,m))
    quad('L',[(-w,d-b,b),(-w,-d+b,b),(-w,-d+b,h-b),(-w,d-b,h-b)],sm);quad('R',[(w,-d+b,b),(w,d-b,b),(w,d-b,h-b),(w,-d+b,h-b)],sm)
    quad('T',[(-w+b,-d+b,h),(w-b,-d+b,h),(w-b,d-b,h),(-w+b,d-b,h)],tm);quad('B',[(-w+b,d-b,0),(w-b,d-b,0),(w-b,-d+b,0),(-w+b,-d+b,0)],yl);quad('K',[(w-b,d,b),(-w+b,d,b),(-w+b,d,h-b),(w-b,d,h-b)],yl)
    def cyl(a,c):
        a,c=Vector(a),Vector(c);o=lathe('e',[(b,0),(b,(c-a).length)],ed,16);o.matrix_world=Matrix.Translation(a)@(c-a).to_track_quat('Z','Y').to_matrix().to_4x4();P.append(o)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,radius=b,location=a);s=bpy.context.object;s.data.materials.append(ed);P.append(s)
    X,Yy,z0,z1=w-b,d-b,b,h-b
    for s in(-1,1):
        for t in(-1,1):cyl((s*X,t*Yy,z0 if t>0 else z1),(s*X,t*Yy,z1 if t>0 else z0))
    for t in(-1,1):
        for z in(z0,z1):cyl((-X if z==z0 else X,t*Yy,z),(X if z==z0 else -X,t*Yy,z))
    for s in(-1,1):
        for z in(z0,z1):cyl((s*X,-Yy,z),(s*X,Yy,z))
    pp=[]
    if pens:
        for i in range(8):
            q=pen(i);q.location=(-w+.13+.795+i*1.593,.05,.25);P.append(q);pp.append(q)
    for o in P:
        mw=o.matrix_world.copy() if o.name.startswith('e') else None
        o.parent=e
    e['n']=1;return e,pp
class Waves:
    """ambient swell + ring ripples: h(x,y,t)"""
    def __init__(s,amb=.02,seed=0,scale=1.):
        r=np.random.default_rng(seed);s.dirs=[];s.src=[]
        for i in range(9):
            a=r.uniform(0,2*np.pi);L=scale*r.uniform(2.2,8);k=2*np.pi/L;s.dirs.append((k*np.cos(a),k*np.sin(a),1.15*np.sqrt(k)*1.6,r.uniform(0,6.28),amb*L/8*r.uniform(.6,1.2)))
    def ring(s,x,y,t0,amp,L=1.5,v=5.,dec=.9):s.src.append((x,y,t0,amp,L,v,dec))
    def h(s,x,y,t):
        z=np.zeros_like(x,dtype=float)
        for kx,ky,w,p,a in s.dirs:z+=a*np.sin(kx*x+ky*y-w*t+p)
        for X,Y,t0,A,L,v,dec in s.src:
            q=t-t0
            if q<=0 or q>7/dec:continue
            r=np.sqrt((x-X)**2+(y-Y)**2);f=r-v*q;env=np.exp(-(np.minimum(f,0)/(L*2.6))**2)*np.exp(-(np.maximum(f,0)/(L*.5))**2)
            z+=A*np.exp(-dec*q)*env*np.cos(2*np.pi*f/L)/np.sqrt(1+r*.35)*min(1,q*8)
        return z
def grid(nx,ny):
    u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny));i=np.arange(nx*ny).reshape(ny,nx)
    f=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4);return u.ravel(),v.ravel(),[tuple(map(int,q)) for q in f]
def setv(o,x,y,z):
    o.data.vertices.foreach_set('co',np.stack([x,y,z],-1).astype(np.float32).ravel());o.data.update()
def watermat(tint='#dff6f6',rough=.0,ior=1.33):
    m=bpy.data.materials.new('water');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial')
    r=n.new('ShaderNodeBsdfRefraction');r.inputs['Color'].default_value=lin(tint);r.inputs['IOR'].default_value=ior;r.inputs['Roughness'].default_value=0
    g=n.new('ShaderNodeBsdfGlossy');g.inputs['Roughness'].default_value=.02;fr=n.new('ShaderNodeFresnel');fr.inputs[0].default_value=1.38;mx=n.new('ShaderNodeMixShader');l.new(fr.outputs[0],mx.inputs[0]);l.new(r.outputs[0],mx.inputs[1]);l.new(g.outputs[0],mx.inputs[2])
    t=n.new('ShaderNodeBsdfTransparent');t.inputs[0].default_value=lin(tint);lp=n.new('ShaderNodeLightPath');ma=n.new('ShaderNodeMath');ma.operation='MAXIMUM';l.new(lp.outputs['Is Shadow Ray'],ma.inputs[0]);l.new(lp.outputs['Is Diffuse Ray'],ma.inputs[1])
    m2=n.new('ShaderNodeMixShader');l.new(ma.outputs[0],m2.inputs[0]);l.new(mx.outputs[0],m2.inputs[1]);l.new(t.outputs[0],m2.inputs[2]);l.new(m2.outputs[0],o.inputs[0]);return m
class Caustic:
    """physically derived: sun photons refracted by the wave height-field onto the floor"""
    def __init__(s,m,cx,cy,W,H,res=640):
        s.r=(res,int(res*H/W));s.b=(cx,cy,W,H);n=m.node_tree.nodes;l=m.node_tree.links;b=n['Principled BSDF'];s.im=bpy.data.images.new('caus',s.r[0],s.r[1],float_buffer=True);s.im.colorspace_settings.name='Non-Color'
        g=n.new('ShaderNodeNewGeometry');mp=n.new('ShaderNodeMapping');mp.inputs['Location'].default_value=(.5-cx/W,.5-cy/H,0);mp.inputs['Scale'].default_value=(1/W,1/H,1);l.new(g.outputs['Position'],mp.inputs[0]);t=n.new('ShaderNodeTexImage');t.image=s.im;s.tex=t;t.extension='EXTEND';t.interpolation='Cubic';l.new(mp.outputs[0],t.inputs[0])
        k=n.new('ShaderNodeMath');k.operation='MULTIPLY';l.new(t.outputs[0],k.inputs[0]);k.inputs[1].default_value=0;l.new(k.outputs[0],b.inputs['Emission Strength']);b.inputs['Emission Color'].default_value=(1,.95,.82,1);s.k=k.inputs[1]
        M=1100;s.gx,s.gy=np.meshgrid(cx+W*(np.linspace(-.54,.54,M)),cy+H*(np.linspace(-.54,.54,int(M*H/W))));r=np.random.default_rng(0);s.gx=s.gx+r.uniform(-.5,.5,s.gx.shape)*W/M;s.gy=s.gy+r.uniform(-.5,.5,s.gy.shape)*W/M
        s.extra=Waves(.06,77,.55)
    def update(s,wv,t,focus,strength):
        import cv2
        s.k.default_value=strength
        if strength<=0:return
        cx,cy,W,H=s.b;st=4;x=s.gx[::st,::st];y=s.gy[::st,::st]
        h=wv.h(x,y,t)+s.extra.h(x,y,t*1.1);dx=W*1.08/(s.gx.shape[1]-1)*st
        gy,gx=np.gradient(h,dx);z=(s.gx.shape[1],s.gx.shape[0]);gx=cv2.resize(gx,z,interpolation=cv2.INTER_CUBIC);gy=cv2.resize(gy,z,interpolation=cv2.INTER_CUBIC)
        X=s.gx-focus*gx;Y=s.gy-focus*gy;q,_,_=np.histogram2d(Y.ravel(),X.ravel(),bins=(s.r[1],s.r[0]),range=((cy-H/2,cy+H/2),(cx-W/2,cx+W/2)))
        q/=q.mean();q=cv2.GaussianBlur(q.astype(np.float32),(0,0),1.3);q=np.clip(q-1.0,0,3.2)
        old=s.im;s.im=bpy.data.images.new('caus_%.4f'%t,s.r[0],s.r[1],float_buffer=True);s.im.colorspace_settings.name='Non-Color'
        s.im.pixels.foreach_set(np.dstack([q,q,q,np.ones_like(q)]).astype(np.float32).ravel());s.im.update();s.tex.image=s.im;bpy.data.images.remove(old)
class Art:
    def __init__(s,name,size,n=40,emis=0):
        s.size=size;s.n=n;u,v,f=grid(n,n);s.u,s.v=u,v;s.lx=(u-.5)*size;s.ly=(v-.5)*size
        m=mat('art_'+name,(1,1,1,1),.32,.3);N=m.node_tree.nodes;l=m.node_tree.links;b=N['Principled BSDF']
        t=N.new('ShaderNodeTexImage');t.image=img(f'art_{name}.png');t.image.alpha_mode='CHANNEL_PACKED';tt=N.new('ShaderNodeTexImage');tt.image=img(f'time_{name}.png','Non-Color');tt.interpolation='Closest'
        l.new(t.outputs[0],b.inputs['Base Color']);c=N.new('ShaderNodeMath');c.operation='LESS_THAN';l.new(tt.outputs[0],c.inputs[0]);c.inputs[1].default_value=2;s.T=c.inputs[1]
        q=N.new('ShaderNodeMath');q.operation='MULTIPLY';l.new(c.outputs[0],q.inputs[0]);l.new(t.outputs[1],q.inputs[1]);l.new(q.outputs[0],b.inputs['Alpha'])
        s.o=mesh('art_'+name,np.stack([s.lx,s.ly,0*s.lx],-1),f,np.stack([u,v],-1),m,True)
    def place(s,cx,cy,rot,zf,sway=0,ph=0,scale=1,k=.55):
        """head is at -x in the art; sway bends the tail side"""
        x,y=s.lx*scale,s.ly*scale
        if sway:
            w=np.clip(s.u+.0,0,1);y=y+sway*(w**1.8)*np.sin(ph-w*3.2)+sway*.12*np.sin(ph+.6)
        c,q=math.cos(rot),math.sin(rot);X=cx+c*x-q*y;Y=cy+q*x+c*y;setv(s.o,X,Y,zf(X,Y));return X,Y
def area(loc,to,size,pw,col=(1,1,1),sy=None,vis=True):
    l=bpy.data.lights.new('a','AREA');l.energy=pw;l.color=col;l.size=size
    if sy:l.shape='RECTANGLE';l.size_y=sy
    o=bpy.data.objects.new('a',l);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(to)-Vector(loc)).to_track_quat('-Z','Y').to_euler();return o
def sun(rot_from,to,st,col,ang=.03):
    l=bpy.data.lights.new('s','SUN');l.energy=st;l.color=col;l.angle=ang;o=bpy.data.objects.new('s',l);bpy.context.collection.objects.link(o);o.rotation_euler=(Vector(to)-Vector(rot_from)).to_track_quat('-Z','Y').to_euler();return o
def cam(lens=50,f=2.8):
    c=bpy.data.cameras.new('c');c.lens=lens;c.sensor_width=36;c.dof.use_dof=True;c.dof.aperture_fstop=f/100;c.dof.aperture_blades=0;c.clip_start=.1;o=bpy.data.objects.new('c',c);bpy.context.collection.objects.link(o);bpy.context.scene.camera=o;return o
def look(o,loc,to,focus=None,roll=0):
    loc,to=Vector(loc),Vector(to);q=(to-loc).to_track_quat('-Z','Y');o.location=loc;o.rotation_euler=(q.to_matrix()@Matrix.Rotation(roll,3,'Z')).to_euler();o.data.dof.focus_distance=((Vector(focus) if focus else to)-loc).length
def ss(a,b,x):
    x=min(max((x-a)/(b-a),0),1);return x*x*x*(x*(x*6-15)+10)
def mixv(a,b,t):return tuple(p+(q-p)*t for p,q in zip(a,b))
def leaves(center,rot_from,size=60,dist=60,dens=.5,scale=.09):
    """gobo: leafy shadow card placed towards the sun"""
    m=bpy.data.materials.new('gobo');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');t=n.new('ShaderNodeBsdfTransparent');d=n.new('ShaderNodeBsdfDiffuse');d.inputs[0].default_value=(0,0,0,1);mx=n.new('ShaderNodeMixShader');l.new(mx.outputs[0],o.inputs[0])
    tc=n.new('ShaderNodeTexCoord');mp=n.new('ShaderNodeMapping');mp.inputs['Scale'].default_value=(1,.45,1);mp.inputs['Rotation'].default_value=(0,0,.6);l.new(tc.outputs['Object'],mp.inputs[0]);ns=n.new('ShaderNodeTexNoise');ns.inputs['Scale'].default_value=scale;ns.inputs['Detail'].default_value=1.5;l.new(mp.outputs[0],ns.inputs['Vector'])
    r=n.new('ShaderNodeValToRGB');r.color_ramp.elements[0].position=dens;r.color_ramp.elements[1].position=dens+.05;l.new(ns.outputs[0],r.inputs[0]);l.new(r.outputs[0],mx.inputs[0]);l.new(t.outputs[0],mx.inputs[1]);l.new(d.outputs[0],mx.inputs[2])
    q=mesh('gobo',[(-size,-size,0),(size,-size,0),(size,size,0),(-size,size,0)],[(0,1,2,3)],None,m);dr=(Vector(rot_from)).normalized();q.location=Vector(center)+dr*dist;q.rotation_euler=dr.to_track_quat('Z','Y').to_euler();q.visible_camera=False;q.visible_glossy=False;q.visible_transmission=False;q.visible_diffuse=False;return q,mp.inputs['Location']
