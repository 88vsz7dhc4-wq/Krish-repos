import sys,os;HERE=os.path.dirname(os.path.abspath(__file__))+'/';sys.path.insert(0,HERE+'../work')
from lib import *
import lib
def dark(bg='#02070a',st=1.,exp=.0):
    s=reset();s.render.resolution_x=1080;s.render.resolution_y=1920;s.view_settings.exposure=exp;world(lin(bg),lin('#000203'),st);c=s.cycles;c.max_bounces=6;c.transmission_bounces=5;c.glossy_bounces=3;c.sample_clamp_direct=12;c.sample_clamp_indirect=4;return s
def glowfloor(z,c0,c1,R,st=1.,pos=(0,0)):
    """light from beneath the water: emission disc, seen refracted"""
    m=bpy.data.materials.new('gf');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');l.new(e.outputs[0],o.inputs[0]);g=n.new('ShaderNodeNewGeometry');d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';l.new(g.outputs['Position'],d.inputs[0]);d.inputs[1].default_value=(*pos,z);q=n.new('ShaderNodeMath');q.operation='DIVIDE';l.new(d.outputs['Value'],q.inputs[0]);q.inputs[1].default_value=R;r=n.new('ShaderNodeValToRGB');r.color_ramp.interpolation='EASE';r.color_ramp.elements[0].color=lin(c0);r.color_ramp.elements[1].color=lin(c1);l.new(q.outputs[0],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);e.inputs[1].default_value=st
    mesh('gf',[(-300,-300,z),(300,-300,z),(300,300,z),(-300,300,z)],[(0,1,2,3)],None,m);return e.inputs[1]
def liquid(tint='#d8f3f5',bump=.0,scale=.8):
    m=watermat(tint);n=m.node_tree.nodes;l=m.node_tree.links
    if bump:
        g=n.new('ShaderNodeNewGeometry');t=n.new('ShaderNodeTexNoise');t.noise_dimensions='4D';t.inputs['Scale'].default_value=scale;t.inputs['Detail'].default_value=2;l.new(g.outputs['Position'],t.inputs['Vector']);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=bump;b.inputs['Distance'].default_value=.5;l.new(t.outputs[0],b.inputs['Height'])
        for q in n:
            if q.type in('BSDF_REFRACTION','BSDF_GLOSSY','FRESNEL'):l.new(b.outputs[0],q.inputs['Normal'])
        m['w']=1;return m,t.inputs['W']
    return m,None
def strip(loc,to,w,h,pw,col=(1,1,1)):return area(loc,to,w,pw,col,h)
class Fluid:
    """plays back a simulated liquid, one new mesh per frame; spray = merged icospheres"""
    def __init__(s,k,m,org,rot=0):
        s.k=k;s.m=m;s.dm=mat('spray',(.93,.98,1,1),.12,.4);q=s.dm.node_tree.nodes['Principled BSDF'];q.inputs['Transmission Weight'].default_value=1.;q.inputs['IOR'].default_value=1.33;q.inputs['Roughness'].default_value=.02;q.inputs['Emission Color'].default_value=(.8,.96,1,1);q.inputs['Emission Strength'].default_value=.035;s.o=mesh('fl_'+k,[(0,0,0)],[],None,m,True);s.o.location=org;s.o.rotation_euler=(0,0,rot);s.o.visible_shadow=False;s.o.visible_diffuse=False
        import bmesh;b=bmesh.new();bmesh.ops.create_icosphere(b,subdivisions=2,radius=.82);s.iv=np.array([v.co[:] for v in b.verts],np.float32);s.it=np.array([[v.index for v in f.verts] for f in b.faces]);b.free()
    def set(s,f):
        z=np.load(HERE+f'{s.k}/m{f:04d}.npz');v,t,d,r=z['v'],z['t'],z['d'],z['r'];zc=dict(burst=12.3,crown=19.0,pour=11.0).get(s.k)
        if zc:t=t[v[t][:,:,2].max(1)<zc];q=d[:,2]<zc+.4;d=d[q];r=r[q]
        n=len(s.iv);nt=len(t);v=v.copy()
        if s.k in('burst','crown'):
            w=dict(burst=(112*.088,112*.088),crown=(176*.17,120*.17))[s.k]
            for a in(0,1):q=v[:,a];q[q<.2]=0;q[q>w[a]-.2]=w[a]
        if len(d):V=(s.iv[None]*r[:,None,None]+d[:,None]).reshape(-1,3);T=(s.it[None]+(np.arange(len(d))*n)[:,None,None]).reshape(-1,3)+len(v);v=np.vstack([v,V]);t=np.vstack([t,T])
        me=bpy.data.meshes.new('f%d'%f);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(len(t)*3);me.loops.foreach_set('vertex_index',t.astype(np.int32).ravel());me.polygons.add(len(t));me.polygons.foreach_set('loop_start',np.arange(0,len(t)*3,3,dtype=np.int32));me.polygons.foreach_set('use_smooth',np.ones(len(t),bool));me.materials.append(s.m);me.materials.append(s.dm);mi=np.zeros(len(t),np.int32);mi[nt:]=1;me.polygons.foreach_set('material_index',mi);me.update(calc_edges=True);old=s.o.data;s.o.data=me;bpy.data.meshes.remove(old)
def sea(m,x0,x1,y0,y1,z,R=160):
    """flat water around a simulated rectangle"""
    v=[(-R,-R,z),(R,-R,z),(R,R,z),(-R,R,z),(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)];o=mesh('sea',v,[(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],None,m);o.visible_shadow=False;o.visible_diffuse=False;return o
def inkglow(a,k=.12):
    n=a.o.data.materials[0].node_tree;b=n.nodes['Principled BSDF'];t=[q for q in n.nodes if q.type=='TEX_IMAGE' and 'art_' in q.image.name][0];n.links.new(t.outputs[0],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=k;b.inputs['Roughness'].default_value=.42;b.inputs['Coat Weight'].default_value=.10;b.inputs['Coat Roughness'].default_value=.12
_f={}
def txt(body,size,loc,rot,m,ext=0.,font='fredoka-latin-700-normal',bev=0.,sp=1.):
    c=bpy.data.curves.new('t','FONT');c.body=body;c.font=bpy.data.fonts.load(os.path.abspath(HERE+'../work/fonts/'+font+'.ttf'),check_existing=True);c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.extrude=ext;c.bevel_depth=bev;c.bevel_resolution=3;c.space_character=sp;c.resolution_u=16;o=bpy.data.objects.new('t',c);bpy.context.collection.objects.link(o);o.location=loc;o.rotation_euler=rot;c.materials.append(m);return o
def emis(name,col,st):
    m=bpy.data.materials.new(name);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'];b.inputs['Base Color'].default_value=col;b.inputs['Emission Color'].default_value=col;b.inputs['Emission Strength'].default_value=st;b.inputs['Roughness'].default_value=.4;return m
def halo(y,z,R,c0,st,W=200):
    "soft glow on a far wall, gives the black depth"
    m=bpy.data.materials.new('halo');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');l.new(e.outputs[0],o.inputs[0]);g=n.new('ShaderNodeNewGeometry');d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';l.new(g.outputs['Position'],d.inputs[0]);d.inputs[1].default_value=(0,y,z);q=n.new('ShaderNodeMath');q.operation='DIVIDE';l.new(d.outputs['Value'],q.inputs[0]);q.inputs[1].default_value=R;r=n.new('ShaderNodeValToRGB');r.color_ramp.interpolation='EASE';r.color_ramp.elements[0].color=lin(c0);r.color_ramp.elements[1].color=(0,0,0,1);l.new(q.outputs[0],r.inputs[0]);l.new(r.outputs[0],e.inputs[0]);e.inputs[1].default_value=st;mesh('halo',[(-W,y,-W),(W,y,-W),(W,y,W),(-W,y,W)],[(0,1,2,3)],None,m);return e.inputs[1],d.inputs[1]
def smooth(a,b,x):x=min(max((x-a)/(b-a),0),1);return x*x*(3-2*x)
def out(x,p=3):x=min(max(x,0),1);return 1-(1-x)**p
def pool2(nx,ny,x0,x1,y0,y1,m):
    u,v,f=grid(nx,ny);X=x0+(x1-x0)*u;Y=y0+(y1-y0)*v;w=mesh('w',np.stack([X,Y,0*X],-1),f,None,m,True);w.visible_shadow=False;w.visible_diffuse=False;return w,X,Y
mx1=lambda a,b:.45*a+.55*b
def S1():
    N=48;s=dark(exp=.15);m,W=liquid('#c9eef2',.05,.9);w,X,Y=pool2(190,330,-17,17,-22,40,m);glowfloor(-9,'#0a4f5d','#010507',22,1.0,(0,2));wv=Waves(.055,3,1.1);a=Art('hero',15,72);inkglow(a,.16);t1=Art('tx1',12.6,60);t2=Art('tx2',13.6,60);[inkglow(q,.55) for q in(t1,t2)]
    strip((0,36,24),(0,4,0),34,4,6500,(.80,.95,1));strip((-20,4,16),(0,2,0),3,30,3800,(1,.80,.58));strip((20,0,16),(0,2,0),3,30,3000,(.55,.88,1));area((0,-14,24),(0,2,0),9,2600,(1,.96,.9));c=cam(42,5)
    for i in range(22):
        t=-1.0+i*.14;y=7.5-6.4*t;wv.ring(.9*math.sin(t*6.5),y+5.5,t,.085,1.7,6.5,1.0);wv.ring(0,y-5.5,t,.05,1.3,6.5,1.3)
    def up(f):
        t=f/24;y=7.5-6.4*t;setv(w,X,Y,wv.h(X,Y,t));a.place(.5*math.sin(t*4.2),y,math.pi/2+.10*math.cos(t*4.2),lambda p,q:.05+wv.h(p,q,t),2.0,t*13);W.default_value=t*.8;zt=lambda p,q:.09+.75*wv.h(p,q,t);t1.place(0,13.4,0,zt);t2.place(0,9.7,0,zt);t1.T.default_value=max(0,min(2,(f-1)/9.));t2.T.default_value=max(0,min(2,(f-9)/9.))
        e=f/47;look(c,(1.2-1.0*e,-15.5+2.5*e,25.0-3.0*e),(0,4.9-.6*e,0),(0,mx1(y-2,6.*(f>14)),0),roll=.05-.06*e);c.data.dof.aperture_fstop=.05
    return s,N,up
def S2():
    N=24;s=dark(exp=.1);p=pen(4,False);g=bpy.data.objects.new('g',None);bpy.context.collection.objects.link(g);p.parent=g;p.rotation_euler=(math.pi,0,0);p.location=(0,0,12.12)
    m=lib.penmat(4);cap=lathe('cap',[(.66,0),(.74,.03),(.74,4.0),(.70,4.14),(.58,4.2),(0,4.2),(0,4.1),(.6,4.1),(.66,3.9),(.66,0)],m,72);cap.parent=g
    k=strip((-7,3,10),(0,0,11),2.4,18,2600,(1,.93,.85));r=strip((6,5,11),(0,0,11),1.6,20,2600,(.55,.86,1));fr=strip((3.5,-9,16),(0,0,11),5,5,900,(1,.95,.9));c=cam(70,4)
    tm=emis('tm',lin('#fff6ea'),.55);T1=txt('ONE',3.9,(0,3.2,15.6),(math.pi/2,0,0),tm);T2=txt('PEN.',2.75,(0,-2.6,7.9),(math.pi/2,0,0),tm);im=mat('inkdrop',lin('#f06408'),.08,1);rng=np.random.default_rng(4);dr=[]
    for i in range(46):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,radius=1);o=bpy.context.object;o.data.materials.append(im);bpy.ops.object.shade_smooth();a=rng.uniform(0,6.28);dr.append((o,a,rng.uniform(1.5,7),rng.uniform(3,17),rng.uniform(.018,.085)))
    def up(f):
        t=f/24;q=max(t-.17,0);g.rotation_euler=(.30-.12*t,.34,.4+t*1.1);z=9.3 + (0 if q==0 else 30*q-26*q*q);cap.location=(.0+1.4*q*q,0,z);cap.rotation_euler=(3.4*q,1.6*q,9*q)
        for o,a,v,vz,rr in dr:
            o.hide_render=q<=0;R=.35+v*q*1.4;o.location=(1.0*math.sin(.34)*11+R*math.cos(a),R*math.sin(a)-1.5*math.sin(.2),11.2+vz*q-22*q*q);o.scale=(rr,rr,rr*(1+min(q*0+.35,1)))
        k.location=(-7+3*t,3-7*t,10);T1.location.x=3.55-9*(1-out((f+2)/8));T2.location.x=3.05+8*(1-out((f-4)/8));T2.hide_render=f<4;e=out(t,2);look(c,mixv((2.6,-25,8.4),(3.0,-20.5,11.0),e),mixv((3.0,0,10.4),(3.3,0,11.2),e),(3.6,-.6,11.8),roll=.10-.22*e);c.data.dof.aperture_fstop=.045
    return s,N,up
def ceramicset():
    s=dark(exp=.05);cer=mat('ceramic',lin('#efede9'),.2,.5);prof=[(0,0)]+[(r,.22*(r/8.4)**2) for r in np.linspace(.6,8.4,16)]+[(9.1,.36),(9.8,.62),(10.4,1.05),(10.9,1.6),(11.3,2.2),(11.68,2.72),(11.92,2.6),(11.5,1.6),(10,.1),(8,-.5)];lathe('dish',prof,cer,160)
    mesh('t',[(-200,-200,-.5),(200,-200,-.5),(200,200,-.5),(-200,200,-.5)],[(0,1,2,3)],None,mat('tb',lin('#04090b'),.25));l=bpy.data.lights.new('sp','SPOT');l.energy=88000;l.spot_size=math.radians(26);l.spot_blend=.35;l.shadow_soft_size=.8;l.color=(1,.93,.84);o=bpy.data.objects.new('sp',l);bpy.context.collection.objects.link(o);o.location=(-20,24,26);o.rotation_euler=(Vector((0,0,0))-o.location).to_track_quat('-Z','Y').to_euler();strip((18,8,12),(0,0,0),3,24,3200,(.5,.85,1));strip((4,-18,20),(0,0,2),10,10,3000,(1,.95,.88)).visible_glossy=False;return s
fz=lambda x,y:.22*(np.sqrt(x*x+y*y)/8.4)**2
FS3=12.5
def S3():
    N=48;s=ceramicset();a=Art('hero',FS3,40);a.place(0,0,math.pi/2,lambda x,y:fz(x,y)+.012);p=pen(4,False);P=np.load(D+'path_hero.npy');T=P[:,0];c=cam(60,6);G=np.interp
    def w(u,v):x=(u-.5)*FS3;y=(.5-v)*FS3;return -y,x      # +90deg
    def tip(t):
        i=min(max(np.searchsorted(T,t),1),len(T)-1);q=min(max((t-T[i-1])/(T[i]-T[i-1]+1e-9),0),1);b=P[i-1,1:]+(P[i,1:]-P[i-1,1:])*q;return (*w(*b),.5*math.sin(math.pi*q) if T[i]-T[i-1]>.0022 else 0)
    def up(f):
        if f<24:t=.035+.155*(f/23)**1.15
        else:e=(f-24)/21;t=.19+.82*min(e,1)**1.35
        a.T.default_value=t if t<1 else 2;x,y,z=tip(min(t,.999));z+=0 if t<.999 else (f-44)*1.6;p.location=(x,y,fz(x,y)+.012+z);tl=math.radians(40);az=.75+.12*math.sin(f*.6);ax=Vector((math.cos(az)*math.sin(tl),math.sin(az)*math.sin(tl),math.cos(tl)));p.rotation_mode='QUATERNION';p.rotation_quaternion=ax.to_track_quat('Z','Y')
        if f<24:
            x1,y1,_=tip(t+.012);e=f/23;look(c,(x-3.4+1.4*e,y-6.2,2.5+1.1*e),(x*.8+x1*.2,y*.8+y1*.2,.55),(x,y,.05),roll=.12-.1*e);c.data.lens=48;c.data.dof.aperture_fstop=.05
        else:e=out((f-24)/23,2);look(c,(1.5*(1-e),-7*(1-e)-2.2*e,17+15*e),(0,-.2,0),None,roll=.45*(1-e)-.04);c.data.lens=46;c.data.dof.aperture_fstop=.2
    return s,N,up
def S4():
    N=24;s=dark(exp=.08);cer=mat('cer',lin('#efede9'),.24,.4);prof=[(0,0)]+[(r,0) for r in np.linspace(.6,10.2,12)]+[(10.9,.18),(11.5,.6),(12.0,1.2),(12.5,2.0),(12.9,2.72),(13.15,2.6),(12.7,1.5),(11.2,.0),(9,-.6)];lathe('dish',prof,cer,180);mesh('t',[(-200,-200,-.6),(200,-200,-.6),(200,200,-.6),(-200,200,-.6)],[(0,1,2,3)],None,mat('tb',lin('#04090b'),.25))
    a=Art('hero',8.6,40);a.place(0,-3.0,math.pi/2,lambda x,y:0*x+.014);m,_=liquid('#cfeff3');fl=Fluid('pour',m,(-10,-10,0));ext=lathe('ext',[(1.47,10.95),(1.45,11.6),(1.45,60)],m,64);ext.location=(0,2,0);ext.visible_shadow=False;ext.visible_diffuse=False
    l=bpy.data.lights.new('sp','SPOT');l.energy=40000;l.spot_size=math.radians(30);l.spot_blend=.5;l.shadow_soft_size=1.;l.color=(1,.94,.86);o=bpy.data.objects.new('sp',l);bpy.context.collection.objects.link(o);o.location=(-20,20,28);o.rotation_euler=(Vector((0,-1,0))-o.location).to_track_quat('-Z','Y').to_euler()
    strip((0,34,26),(0,2,4),34,5,5200,(.68,.93,1));strip((-19,2,12),(0,2,5),2.2,24,2600,(1,.80,.58));strip((19,2,12),(0,2,5),2.2,24,2600,(.5,.86,1));halo(60,12,34,'#0a4350',.6)
    tm=emis('tm',lin('#fff6ea'),.62);T1=txt('ADD',4.7,(0,9.,14.3),(math.pi/2-.22,0,0),tm);T2=txt('WATER.',3.9,(0,9.,10.6),(math.pi/2-.22,0,0),tm);c=cam(43,7)
    def up(f):
        fl.set(min(f,24));e=f/23;sh=.22*math.exp(-max(f-2,0)/4)*(f>=2);q=1+1.5*(1-out((f+2)/5))**2;T1.scale=(q,)*3;T2.hide_render=f<5;q=1+1.5*(1-out((f-4)/5))**2;T2.scale=(q,)*3
        look(c,(1.6-2.2*e+sh*math.sin(f*9),-26+3.0*e,14.0-3.2*e+sh*math.cos(f*7)),(0,1.0,5.2+.4*e),(0,-.6,3.),roll=.05-.07*e);c.data.dof.aperture_fstop=.13
    return s,N,up
def S5():
    N=48;s=dark('#063845',.9,exp=.05);L=17.;a=Art('hero',12,64);inkglow(a,.25);n=a.o.data.materials[0].node_tree.nodes['Principled BSDF'];n.inputs['Roughness'].default_value=.35
    u,v,f=grid(150,150);X=(u-.5)*90;Y=(v-.5)*90;m=bpy.data.materials.new('surf');m.use_nodes=True;nt=m.node_tree;nd=nt.nodes;lk=nt.links;nd.clear();o=nd.new('ShaderNodeOutputMaterial');e=nd.new('ShaderNodeEmission');lk.new(e.outputs[0],o.inputs[0]);g=nd.new('ShaderNodeNewGeometry');dt=nd.new('ShaderNodeVectorMath');dt.operation='DOT_PRODUCT';lk.new(g.outputs['Incoming'],dt.inputs[0]);lk.new(g.outputs['Normal'],dt.inputs[1]);ab=nd.new('ShaderNodeMath');ab.operation='ABSOLUTE';lk.new(dt.outputs['Value'],ab.inputs[0]);r=nd.new('ShaderNodeValToRGB');cr=r.color_ramp;cr.elements[0].position=.60;cr.elements[0].color=lin('#04323d');cr.elements[1].position=.985;cr.elements[1].color=lin('#eafcff');q=cr.elements.new(.80);q.color=lin('#1a93a5');lk.new(ab.outputs[0],r.inputs[0]);lk.new(r.outputs[0],e.inputs[0]);e.inputs[1].default_value=1.5;w=mesh('surf',np.stack([X,Y,0*X+L],-1),f,None,m,True);wv=Waves(.17,9,.9)
    strip((0,2,30),(0,0,0),14,14,26000,(.85,.98,1));strip((-9,-16,-4),(0,0,8),8,8,1700,(1,.90,.78));w.visible_shadow=False;w.visible_diffuse=False
    rm=bpy.data.materials.new('ray');rm.use_nodes=True;nd=rm.node_tree.nodes;lk=rm.node_tree.links;nd.clear();o=nd.new('ShaderNodeOutputMaterial');ad=nd.new('ShaderNodeAddShader');tr=nd.new('ShaderNodeBsdfTransparent');em=nd.new('ShaderNodeEmission');lk.new(tr.outputs[0],ad.inputs[0]);lk.new(em.outputs[0],ad.inputs[1]);lk.new(ad.outputs[0],o.inputs[0]);em.inputs[0].default_value=lin('#8fe6f0');tc=nd.new('ShaderNodeUVMap');sp=nd.new('ShaderNodeSeparateXYZ');lk.new(tc.outputs[0],sp.inputs[0])
    mr=nd.new('ShaderNodeMath');mr.operation='MULTIPLY_ADD';lk.new(sp.outputs[0],mr.inputs[0]);mr.inputs[1].default_value=2;mr.inputs[2].default_value=-1;sq=nd.new('ShaderNodeMath');sq.operation='MULTIPLY';lk.new(mr.outputs[0],sq.inputs[0]);lk.new(mr.outputs[0],sq.inputs[1]);i1=nd.new('ShaderNodeMath');i1.operation='SUBTRACT';i1.inputs[0].default_value=1;lk.new(sq.outputs[0],i1.inputs[1]);pw=nd.new('ShaderNodeMath');pw.operation='POWER';lk.new(i1.outputs[0],pw.inputs[0]);pw.inputs[1].default_value=2.2;hh=nd.new('ShaderNodeMath');hh.operation='POWER';lk.new(sp.outputs[1],hh.inputs[0]);hh.inputs[1].default_value=1.4;m2=nd.new('ShaderNodeMath');m2.operation='MULTIPLY';lk.new(pw.outputs[0],m2.inputs[0]);lk.new(hh.outputs[0],m2.inputs[1]);m3=nd.new('ShaderNodeMath');m3.operation='MULTIPLY';lk.new(m2.outputs[0],m3.inputs[0]);m3.inputs[1].default_value=.16;lk.new(m3.outputs[0],em.inputs[1])
    rng=np.random.default_rng(3);rays=[]
    for i in range(16):
        x=rng.uniform(-9,9);y=rng.uniform(3,16);wd=rng.uniform(.5,2.0);lean=x*.55;o=mesh('ray',[(x*1.5+lean-wd*1.8,y,-8),(x*1.5+lean+wd*1.8,y,-8),(x+wd*.5,y,L),(x-wd*.5,y,L)],[(0,1,2,3)],[(0,0),(1,0),(1,1),(0,1)],rm);o.visible_shadow=False;o.visible_diffuse=False;o.visible_glossy=False;rays.append((o,rng.uniform(0,6.28)))
    bm=mat('bub',(1,1,1,1),.02);bm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.22;bb=[]
    for i in range(80):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18,ring_count=12,radius=1);o=bpy.context.object;o.data.materials.append(bm);bpy.ops.object.shade_smooth();rr=.05+.22*rng.random()**3;o.scale=(rr,)*3;bb.append((o,rng.uniform(-6,6),rng.uniform(-5,9),rng.uniform(-6,14),rng.uniform(3,7),rng.uniform(0,6.28)))
    c=cam(30,6)
    def up(f):
        t=f/24;setv(w,X,Y,L+wv.h(X,Y,t*.9));e=smooth(-.25,2.15,t);ph=.12+.95*smooth(.1,1.9,t);cx,cy,cz=3.6-4.4*e,1.0,.6+10.6*e**1.2;x,y=a.lx,a.ly;ta=a.u;sw=.55*ta**1.6*np.sin(t*9-ta*3.6);y2=y+sw;xx=cx+x*math.cos(ph)+y2*math.sin(ph);zz=cz-x*math.sin(ph)+y2*math.cos(ph);yy=cy+1.15*ta**1.2*np.sin(t*9-ta*3.9+.8)+.25*x;setv(a.o,xx,yy,zz)
        for o,x0,y0,z0,vz,ph in bb:o.location=(x0+.25*math.sin(t*5+ph),y0,(z0+vz*t+8)%23-8)
        for o,ph in rays:o.location=(.5*math.sin(t*.9+ph),0,0)
        look(c,(-1.0+.8*e,-15.5+1.4*e,-2.6+1.6*e),(.1,1.5,6.0+4.0*e),(cx,cy,cz),roll=-.06+.12*e);c.data.dof.aperture_fstop=.07
    return s,N,up
def S6():
    N=51;s=dark(exp=.1);m,W=liquid('#cdeff3',.03,1.2);h0=2.6;w=112*.088;halo(80,14,40,'#0a4350',.7);glowfloor(-7,'#0f7f92','#010709',34,1.0,(0,14));cells=[];rows=4
    for j in range(rows):
        for i in(0,1):cells.append((i,j))
    order=[0,3,4,7,2,1,6,5];S=[];tim=[0,3,5,8,10,12,14,16];hue=[4,1,6,2,7,5,3,0]
    for q,(i,j) in enumerate(cells):
        ox=(i-1)*w;oy=-4+j*w;fl=Fluid('burst',m,(ox,oy,-h0),0);p=pen(hue[q]);S.append((fl,p,ox+w/2,oy+w/2,tim[q],q))
    sea(m,-w,w,-4,-4+rows*w,0)
    strip((0,62,34),(0,14,4),46,7,34000,(.7,.93,1));strip((-26,6,20),(0,10,6),4,36,9000,(1,.74,.48));strip((26,10,20),(0,10,6),4,36,8000,(.45,.82,1));area((0,-20,26),(0,8,5),10,5200,(1,.95,.9)).visible_glossy=False;c=cam(34,8)
    def up(f):
        for fl,p,x,y,t0,q in S:
            k=f-t0;fl.set(min(max(k,0),51));t=max(k,-1)/170;top=-1.0+230*t-420*t*t if k>=0 else -1.2;p.location=(x,y,top-13.3);p.rotation_euler=(0,0,q)
            if k>18:p.rotation_euler=(.05*math.sin(q)*(k-18)/10,.06*math.cos(q*2)*(k-18)/10,q)
        W.default_value=f*.03;e=smooth(0,47,f);look(c,mixv((1.5,-22,3.2),(-1.0,-25,6.5),e),mixv((0,6,5.5),(0,8,11.5),e),(-w/2,0,6),roll=-.05+.09*e);c.data.dof.aperture_fstop=.13
    return s,N,up
ARTOF=['boat','flower','butterfly','fish2','hero','heart2','star','whale']
SEQ=[4,2,6,7,5,1,3,0]
def S7(k):
    i=SEQ[k];s=dark('#ffffff',.0,exp=.0);col=lin(INK[i]);w=bpy.context.scene.world.node_tree.nodes;[setattr(e,'color',tuple(.55*c for c in col[:3])+(1,)) for q in w if q.type=='VALTORGB' for e in q.color_ramp.elements]
    for q in w:
        if q.type=='BACKGROUND':q.inputs[1].default_value=.8
    bg=mat('bg',col,.6);prof=[(-40,0),(-12,0)]+[(-12+8*math.sin(a),8-8*math.cos(a)) for a in np.linspace(.1,1.5,12)]+[(-4,40)];v=[];F=[]
    for y,z in prof:v+=[(-60,y+16,z),(60,y+16,z)]
    F=[(2*j,2*j+1,2*j+3,2*j+2) for j in range(len(prof)-1)];mesh('cyc',v,F,None,bg,True)
    tc=mat('num',tuple(min(1,.5*c+.5) for c in col[:3])+(1,),.45);num=txt(str(k+1),17,(0,6.5,9.2),(math.pi/2,0,0),tc,.5,bev=0. if k==7 else .12);p=pen(i,k%2==0);a=Art(ARTOF[i],7.0,40);inkglow(a,.05);L_=[strip((-12,-12,20),(0,2,6),9,9,5200,(1,.97,.93)),strip((13,2,14),(0,2,6),3,20,2600,(1,1,1))];[setattr(q,'visible_camera',False) for q in L_];c=cam(50,8);tl=[.42,-.38,.30,-.46][k%4]
    def up(f):
        e=out((f+1)/6,3);sx=[-1,1][k%2];p.rotation_euler=(.15,tl*(1.5-.5*e) if k%2==0 else math.pi+tl*(1.5-.5*e),k+f*.12);L=13.3 if k%2==0 else 12.1;cx=sx*1.7;cz=9.2+(1-e)*3;R=Euler(p.rotation_euler).to_matrix()@Vector((0,0,L/2));p.location=Vector((cx,1.0,cz))-R
        num.scale=(1+.35*(1-e),)*3;num.location=(-sx*.9,6.5,9.0);ax=-sx*1.15;az=3.6-(1-e)*4;x,y=a.lx,a.ly;ro=-sx*.22+(1-e)*sx*.8;C,Sn=math.cos(ro),math.sin(ro);bend=.5*np.sin(a.u*4+f*.35);setv(a.o,ax+C*x-Sn*y,-3.2+bend,az+Sn*x+C*y);look(c,(0,-26+1.2*e,8.0),(0,0,7.3),(0,0,8),roll=sx*(.10-.07*e));c.data.dof.aperture_fstop=.2
    return s,6,up
def S8():
    N=48;s=dark(exp=.15);m=mat('vw',lin('#04343f'),.04,0);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Specular IOR Level'].default_value=1.;nr,na=210,640;r=.5+72*np.linspace(0,1,nr)**1.7;th=np.linspace(0,2*np.pi,na,endpoint=False);R,A=np.meshgrid(r,th,indexing='ij');A=A-10.4/3*np.log(R+1);X=(R*np.cos(A)).ravel();Y=(R*np.sin(A)).ravel();ix=np.arange(nr*na).reshape(nr,na);J=np.roll(ix,-1,1);f=[tuple(map(int,q)) for q in np.stack([ix[:-1],ix[1:],J[1:],J[:-1]],-1).reshape(-1,4)];nt=m.node_tree;at=nt.nodes.new('ShaderNodeAttribute');at.attribute_name='foam';mx=nt.nodes.new('ShaderNodeMix');mx.data_type='RGBA';mx.inputs['A'].default_value=lin('#033441');mx.inputs['B'].default_value=lin('#d9fbff');nt.links.new(at.outputs['Fac'],mx.inputs['Factor']);nt.links.new(mx.outputs['Result'],b.inputs['Base Color']);nt.links.new(mx.outputs['Result'],b.inputs['Emission Color']);b.inputs['Emission Strength'].default_value=.16;b.inputs['Roughness'].default_value=.10;w=mesh('vor',np.stack([X,Y,0*X],-1),f,None,m,True)
    def H(x,y,t):
        r=np.sqrt(x*x+y*y)+1e-3;a=np.arctan2(y,x);return -26/(1+(r/6.2)**2)+(.34*np.sin(3*a+5.2*np.log(r+1)*2-t*7)+.18*np.sin(5*a+17.3*np.log(r+1)-t*11))*np.clip(r/9,0,1)*np.exp(-r/40)
    LR=np.log(R.ravel()+1);AA=A.ravel();RR=R.ravel();fa=w.data.attributes.new('foam','FLOAT','POINT')
    def foam(t):
        p=3*AA+10.4*LR-t*7;a=.5+.5*np.sin(p+1.1*np.sin(4*AA+13*LR-t*9)+.7*np.sin(9*AA+30*LR-t*12));b=.5+.5*np.sin(7*AA+24*LR-t*15+2*np.sin(5*AA+17*LR));q=np.clip((a-.86)/.14,0,1)**1.6*(.35+.65*b)+.55*np.clip((b-.93)/.07,0,1);return (q*np.clip(RR/3,0,1)*np.clip(1.15-RR/50,0,1)).astype(np.float32)
    names=['hero','fish2','butterfly','heart','star','flower','whale','rainbow','moon','boat','heart2','fish'];rng=np.random.default_rng(12);IT=[]
    for i in range(32):n=names[i%12];sz=rng.uniform(4.2,6.6);a=Art(n,sz,22);inkglow(a,.10);IT.append((a,5.2+21*((i+.5)/32)**.9,i*2.399+rng.uniform(-.2,.2),rng.uniform(-.5,.5)))
    strip((0,0,46),(0,0,0),26,26,30000,(.86,.97,1)).visible_glossy=False;strip((0,30,30),(0,0,-6),50,2,5000,(.8,.97,1));strip((-34,10,20),(0,0,-4),4,40,16000,(1,.70,.42));strip((34,-6,20),(0,0,-4),4,40,13000,(.4,.8,1));c=cam(30,9)
    def up(f):
        t=f/24;fa.data.foreach_set('value',foam(t));setv(w,X,Y,H(X,Y,t))
        for lv,(a,r0,p0,ro) in enumerate(IT):
            r=r0*(1-.16*t);an=p0+t*(15/(r**.95+1.5));a.place(r*math.cos(an),r*math.sin(an),an+math.pi/2+ro+math.pi,lambda x,y:H(x,y,t)+.12+.16*(lv*5%7),0)
        e=smooth(-4,50,f)**1.2;look(c,mixv((0,-30,40),(0,-6.5,13.5),e),mixv((0,-1,-2),(0,.8,-12),e),(0,-6,-2),roll=.25+1.15*e);c.data.dof.aperture_fstop=.22
    return s,N,up
def bset(exp=.1):
    s=dark(exp=exp);b,pp=box();return s,b
def S9():
    N=48;s,b=bset(.25);k=strip((-14,-9,12),(0,-1,10),1.6,20,1500,(1,.95,.88));r=strip((12,4,10),(0,0,8),2,22,1500,(.5,.85,1));fl=area((0,-24,14),(0,0,8),12,900,(1,1,1));c=cam(60,7)
    def up(f):
        if f<24:
            e=f/23;x=-13+24*smooth(0,1,e);k.location=(x,-7,14);k.rotation_euler=(Vector((x*.35,-1,10))-k.location).to_track_quat('-Z','Y').to_euler();look(c,mixv((-6.5,-11,13.5),(-1.2,-12.5,11.8),e),mixv((-2.8,-1,10.9),(.4,-1,10.3),e),mixv((-3.0,-1,10.8),(.4,-1,10.3),e),roll=.16-.12*e);c.data.lens=46;c.data.dof.aperture_fstop=.05
        else:
            e=(f-24)/23;k.location=(9-16*e,-9,13);k.rotation_euler=(Vector((2-5*e,0,5))-k.location).to_track_quat('-Z','Y').to_euler();look(c,mixv((6.0,-9.5,3.6),(-1.5,-15,6.0),e),mixv((1.8,-1,5.4),(-.2,-1,6.2),e),mixv((2.4,-.6,5.4),(0,-1,6.2),e),roll=-.18+.14*e);c.data.lens=40;c.data.dof.aperture_fstop=.05
    return s,N,up
def heroset(side=True):
    s,b=bset(.12);halo(75,12,46,'#0b4b58',.9);strip((0,40,24),(0,0,6),40,8,15000,(.62,.92,1)).visible_glossy=side;side or strip((0,42,15),(0,0,2),60,.7,420,(.66,.95,1));strip((-20,8,16),(0,0,7),3,26,7500,(1,.74,.48)).visible_glossy=False;strip((20,8,16),(0,0,7),3,26,6500,(.45,.82,1)).visible_glossy=False;area((-9,-26,24),(0,0,8),9,9800,(1,.96,.91)).visible_glossy=False;[setattr(q,'visible_glossy',side) for q in(strip((-26,10,10),(0,0,4),.5,26,1300,(1,.8,.55)),strip((26,10,10),(0,0,4),.5,26,1300,(.5,.86,1)))];return s,b
def S10a():
    N=39;s,b=heroset();m,W=liquid('#cdeff3',.03,1.);h0=3.;wx,wy=176*.17,120*.17;fl=Fluid('crown',m,(-wx/2,-wy/2,-h0));sea(m,-wx/2,wx/2,-wy/2,wy/2,0);glowfloor(-8,'#11899c','#010709',26,1.1);c=cam(38,9)
    def up(f):
        fl.set(min(max(f-3,0),55));z=60*(1-f/4)**1 if f<4 else .9+1.6*math.exp(-(f-4)/7)*math.sin((f-4)*.42);b.location=(0,0,max(z,.35));b.rotation_euler=(0,0,-.42+.10*out((f-3)/33,2)+(.5*(1-f/4) if f<4 else 0));sh=.55*math.exp(-max(f-4,0)/4)*(f>=4);e=out((f-3)/33,2);W.default_value=f*.03
        look(c,(-2.5+sh*math.sin(f*9),-30.5-3.0*e+sh*math.cos(f*7),4.6+1.6*e),(0,0,8.0+sh*math.sin(f*11)*.5),(0,-1.5,7),roll=.05-.05*e+sh*.02*math.sin(f*5));c.data.dof.aperture_fstop=.12
    return s,N,up
def S10b():
    N=60;s,b=heroset(False);m,W=liquid('#cdeff3',.04,1.);w,X,Y=pool2(230,300,-34,34,-30,60,m);glowfloor(-8,'#0f7f92','#010709',27,1.1);wv=Waves(.05,6,1.3);c=cam(46,10)
    for i in range(7):wv.ring(0,0,-.5+i*.42,.30*.86**i,2.6,8,.6)
    spec=[('hero',8.6,-7.6,-9.0,1),('butterfly',6.4,7.4,-9.6,0),('star',5.6,-10.8,1.5,0),('heart',4.6,.4,-13.2,0),('fish2',7.0,10.6,.5,1),('flower',6.2,10.0,9.5,0),('whale',8.4,-11.0,11,1),('moon',5.4,3.5,14.5,0)];A=[(Art(n,z,34),x,y,q,i*1.3) for i,(n,z,x,y,q) in enumerate(spec)];[inkglow(q[0],.12) for q in A]
    def up(f):
        t=f/24;setv(w,X,Y,wv.h(X,Y,t));b.location=(0,0,.95+.16*math.sin(t*2));b.rotation_euler=(0,.01*math.sin(t*1.7),-.34+.20*smooth(-.3,2.7,t));W.default_value=t*.7
        for a,x,y,q,ph in A:
            an=.10*t;xx=x*math.cos(an)-y*math.sin(an);yy=x*math.sin(an)+y*math.cos(an);a.place(xx,yy,.2*math.sin(ph)+.12*t,lambda p,z:.05+wv.h(p,z,t),a.size*.08 if q else 0,t*7+ph)
        e=out(t/2.5,2);look(c,mixv((-3.5,-40,10.0),(0,-43.5,12.0),e),mixv((0,0,8.0),(0,0,9.2),e),(0,-1.2,8),roll=0);c.data.dof.aperture_fstop=.13
    return s,N,up
S={'1':S1,'2':S2,'3':S3,'4':S4,'5':S5,'6':S6,'8':S8,'9':S9,'a':S10a,'b':S10b};S.update({'7%d'%k:(lambda k=k:S7(k)) for k in range(8)})
if __name__=='__main__':
    import time
    k,mode,fr,pc,sp=sys.argv[1:6];s,N,up=S[k]();s.render.resolution_percentage=int(pc);s.cycles.samples=int(sp);fr=[int(x) for x in fr.split(',')] if mode=='test' else range(int(fr.split(':')[0] or 0),int(fr.split(':')[1] or N));o=HERE+('test/' if mode=='test' else os.environ.get('OUT','frames')+f'/{k}/');os.makedirs(o,exist_ok=True)
    for f in fr:
        p=o+f'{k}_{f:03d}.png'
        if mode!='test' and os.path.exists(p):continue
        t=time.time();up(f);s.render.filepath=o+'tmp.png';bpy.ops.render.render(write_still=True);os.replace(o+'tmp.png',p);print('FRAME',k,f,round(time.time()-t,1),flush=True)
