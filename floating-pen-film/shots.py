import sys;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from lib import *
SUN=(14,20,17)   # direction towards sun (back right)
def dish_scene():
    s=reset();world(lin('#dff3f7'),lin('#f6efe4'),.55)
    prof=[(0,0)]+[(r,.22*(r/8.4)**2) for r in np.linspace(.6,8.4,16)]
    prof+=[(9.1,.36),(9.8,.62),(10.4,1.05),(10.9,1.6),(11.3,2.2),(11.55,2.62),(11.68,2.72),(11.82,2.72),(11.92,2.6),(11.9,2.4),(11.5,1.6),(10.9,.8),(10,.1),(8.5,-.35),(8.2,-.5),(7.8,-.5)]
    cer=mat('ceramic',lin('#efede9'),.24,.35,0);cs=Caustic(cer,0,0,24,24);d=lathe('dish',prof,cer,160)
    tb=mat('table',lin('#8fcfcf'),.55);t=mesh('table',[(-200,-200,-.5),(200,-200,-.5),(200,200,-.5),(-200,200,-.5)],[(0,1,2,3)],None,tb)
    su=sun(SUN,(0,0,0),4.1,(1,.90,.76),.035);g,gl=leaves((0,0,0),SUN,70,70,.50,.10)
    q=area((-26,16,24),(0,0,0),22,4200,(.86,.94,1));q.visible_glossy=False;q=area((0,-30,26),(0,0,0),30,1500,(1,.97,.94));q.visible_glossy=False
    return s,dict(cs=cs,gl=gl,dish=d,cer=cer)
def floorz(x,y):return .22*(np.sqrt(x*x+y*y)/8.4)**2
FS=10.2;FR=math.radians(8)
def drawpath():
    p=np.load(D+'path_hero.npy');return p
def art2w(u,v):
    x=(u-.5)*FS;y=(.5-v)*FS;c,s=math.cos(FR),math.sin(FR);return c*x-s*y,s*x+c*y
def shotA():
    N=112;s,k=dish_scene();a=Art('hero',FS,40);a.place(0,0,FR,lambda x,y:floorz(x,y)+.012)
    p=pen(4,False);P=drawpath();T=P[:,0]
    # gap detection & retime: line work only
    c=cam(62,9);tend=0.4593
    def tip(t):
        i=min(np.searchsorted(T,t),len(T)-1);j=max(i-1,0);q=0 if T[i]==T[j] else (t-T[j])/(T[i]-T[j]);q=min(max(q,0),1);g=T[i]-T[j]
        x,y=art2w(P[j,1]+(P[i,1]-P[j,1])*q,P[j,2]+(P[i,2]-P[j,2])*q);return x,y,(math.sin(math.pi*q)*.55 if g>.0022 else 0)
    def T_at(f):
        x=f/(N-1);return tend*(.10+.90*(x*.72+.28*ss(0,1,x)))
    def up(f):
        t=T_at(f);a.T.default_value=t;x,y,z=tip(t);x0,y0,_=tip(max(t-.012,0));p.location=(x,y,floorz(x,y)+.012+z)
        tilt=math.radians(38);az=math.radians(52)+.05*math.sin(f*.09)+(x-x0)*.05
        ax=Vector((math.cos(az)*math.sin(tilt),math.sin(az)*math.sin(tilt),math.cos(tilt)));p.rotation_mode='QUATERNION';p.rotation_quaternion=ax.to_track_quat('Z','Y')
        e=ss(-.25,1.1,f/(N-1));k['gl'].default_value=(f*.004,0,0)
        fx=mixv((x*.75-.6,y*.6-.1,.2),(0,.1,.2),e);look(c,mixv((-6.8,-13.5,6.2),(-2.6,-18.5,14.5),e),fx,(x,y,.1))
        c.data.dof.aperture_fstop=mixv((.07,),(.14,),e)[0]
    return s,N,up
def water_disc(R=11.6,n=170):
    u,v,f=grid(n,n);x=(u-.5)*2;y=(v-.5)*2  # square->disc map
    X=x*np.sqrt(1-y*y/2)*R;Y=y*np.sqrt(1-x*x/2)*R;w=mesh('water',np.stack([X,Y,0*X],-1),f,None,watermat('#dcf5f4'),True);w.visible_shadow=False;w.visible_diffuse=False;return w,X,Y
def shotB():
    N=74;s,k=dish_scene();a=Art('hero',FS,40);a.place(0,0,FR,lambda x,y:floorz(x,y)+.012)
    w,X,Y=water_disc();wv=Waves(.012,2);sx,sy=6.3,3.4
    for i in range(26):wv.ring(sx+.15*math.sin(i*2.1),sy+.15*math.cos(i*3.3),.10+i*.115,.085,1.25,5.2,1.1)
    # pouring stream
    m=80;n=28;st_u=np.linspace(0,1,m);f=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j) for i in range(m-1) for j in range(n)]
    st=mesh('stream',np.zeros((m*n,3)),f,None,watermat('#f2ffff'),True);c=cam(58,9)
    drops=[]
    r=np.random.default_rng(3);wm=mat('drop',(1,1,1,1),.03);wm.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value=.35
    for i in range(34):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=10,radius=1);o=bpy.context.object;o.data.materials.append(wm);bpy.ops.object.shade_smooth();an=r.uniform(0,6.28);sp=r.uniform(.8,2.6);drops.append((o,r.uniform(.1,2.8),sp*math.cos(an),sp*math.sin(an),r.uniform(5,10),r.uniform(.035,.10)))
    def level(t):return -.02+1.45*ss(-.35,3.5,t)-1.45*ss(-.35,3.5,0)
    def up(fr):
        t=fr/24;L=level(t);z=L+wv.h(X,Y,t)*min(1,.35+t);setv(w,X,Y,z)
        head=max(0,1-t/.10)
        tt=np.repeat(st_u,n);th=np.tile(np.linspace(0,2*np.pi,n,endpoint=False),m);H=15.;zz=H*(1-tt*(1-head))+L*tt*(1-head)
        rad=.46*(1+ (H-zz)*.16)**-.45*(1+.10*np.sin(zz*2.1+t*42)+.07*np.sin(zz*4.7+t*66+th*2)+.05*np.sin(3*th+zz*1.3+t*20));flare=.35*np.exp(-np.maximum(zz-L,0)*3.2)
        off=.10*np.sin(zz*.8+t*9);setv(st,sx+off+(rad+flare)*np.cos(th),sy+off*.5+(rad+flare)*np.sin(th),zz)
        for o,t0,vx,vy,vz,rr in drops:
            q=t-t0;zq=L+vz*q-24*q*q;o.hide_render=not(0<q and zq>L);o.location=(sx+vx*q*1.6,sy+vy*q*1.6,zq);o.scale=(rr,rr,rr*1.15)
        k['cs'].update(wv,t,3.0+3*ss(0,3,t),.34*ss(.3,2.2,t))
        k['gl'].default_value=(.42+fr*.004,0,0)
        e=ss(-.3,1.2,fr/(N-1));look(c,mixv((-9.5,-9.0,3.9),(-7.0,-12.5,6.6),e),mixv((.8,.4,.5),(.2,.1,.4),e),mixv((3.5,1.6,.3),(-1.5,-.2,.5),ss(.15,.85,fr/(N-1))));c.data.dof.aperture_fstop=.09
    return s,N,up
def shotC():
    N=100;s,k=dish_scene();a=Art('hero',FS*.94,56);w,X,Y=water_disc();wv=Waves(.02,2);L=1.4;c=cam(50,9)
    for i in range(5):wv.ring(6.3,3.4,-1.2+i*.2,.06,1.4,5,1.0)
    for i in range(9):wv.ring(3.2-.2*i,.6+.1*i,.55+i*.33,.045,1.1,4.2,1.3)
    def path(t):
        # glide forward along gentle arc inside dish
        q=ss(.7,5.2,t);th=.0+q*1.9;x=2.2*math.sin(-th)*1.0;y=-2.4*(1-math.cos(th));return x,y,FR+th*.92
    def up(fr):
        t=fr/24;setv(w,X,Y,L+wv.h(X,Y,t));x,y,r=path(t);am=ss(.5,1.5,t);x0=a.lx*.94
        def zf(xx,yy):
            pl=np.clip((t-.05-.75*(1-a.u))/.75,0,1);pl=pl*pl*(3-2*pl);z=floorz(xx,yy)+.012+(L+.035+wv.h(xx,yy,t)-floorz(xx,yy))*pl;z+=.28*np.sin(np.pi*pl)*0;return z
        a.place(x,y,r,zf,.95*am,t*7.2);k['gl'].default_value=(.75+fr*.004,0,0)
        k['cs'].update(wv,t,6.0,.36)
        e=ss(-.2,1.15,fr/(N-1));look(c,mixv((-4.5,-13.0,7.8),(2.5,-9.5,17.0),e),(x*.6,y*.6,1.0),(x,y,1.4));c.data.dof.aperture_fstop=.10
    return s,N,up
def shotD():
    N=88;s=reset();world(lin('#dff3f7'),lin('#f6efe4'),.6);cer=mat('fl',lin('#e4f3f2'),.3,.3);cs=Caustic(cer,0,0,84,54,900)
    mesh('floor',[(-80,-80,0),(80,-80,0),(80,80,0),(-80,80,0)],[(0,1,2,3)],None,cer);sun(SUN,(0,0,0),4.0,(1,.91,.78),.03);g,gl=leaves((0,0,0),SUN,90,80,.52,.07);area((-30,20,34),(0,0,0),26,6500,(.9,.96,1)).visible_glossy=False
    u,v,f=grid(240,150);X=(u-.5)*76;Y=(v-.5)*48;w=mesh('water',np.stack([X,Y,0*X],-1),f,None,watermat('#d2f2f1'),True);w.visible_shadow=False;w.visible_diffuse=False;wv=Waves(.035,5,1.6);L=2.4
    for i in range(12):wv.ring(-4+i*1.1,2-.5*i,i*.3-.6,.05,1.6,6,.8)
    r=np.random.default_rng(8);spec=[('hero',9.6,0,0,1),('fish2',7.4,9.5,5.6,1),('butterfly',7.2,-9.6,5.4,0),('heart',5.0,-6.6,-6.2,0),('star',6.0,7.8,-5.8,0),('flower',7.2,-16.5,-2.2,0),('whale',9.0,17.2,-.8,1),('rainbow',7.4,1.0,9.0,0),('moon',5.6,15.4,9.6,0),('boat',6.6,1.6,-8.9,0),('heart2',4.4,-14.6,10.6,0),('fish',7.0,-15.0,-10.8,1),('heart2',4.0,14.8,-10.6,0)]
    A=[(Art(n,z,40),x,y,sw,r.uniform(0,6.28),r.uniform(-.35,.35)) for n,z,x,y,sw in spec];c=cam(40,11)
    def up(fr):
        t=fr/24;setv(w,X,Y,L+wv.h(X,Y,t));e=t/3.6
        for a,x,y,sw,ph,rt in A:
            rad=math.hypot(x,y);an=math.atan2(y,x)+.10*t*(1 if rad>0 else 0);spread=.72+.16*ss(-.1,1.0,e);xx=rad*spread*math.cos(an)+.25*math.sin(t*.9+ph);yy=rad*spread*math.sin(an)+.25*math.cos(t*.8+ph)
            rr=rt*.6+.12*t+.07*math.sin(t*1.3+ph)
            if rad==0:xx=1.6-t*.9;yy=-.4+.25*t;rr=-.25+.05*t
            a.place(xx,yy,rr,lambda q,z:L+.045+wv.h(q,z,t),(a.size*.075 if sw else 0),t*7+ph)
        cs.update(wv,t,7.5,.36)
        gl.default_value=(1.2+fr*.003,0,0);q=ss(-.35,1.25,fr/(N-1));look(c,mixv((1.5,-6.5,18),(0,-4.5,43),q),(0,0,2),None,roll=mixv((.16,),(-.06,),q)[0])
    return s,N,up
def pool(col,bgtop,bgbot,st=1.,n=(300,220),sz=(110,90),yo=18,rough=.03):
    s=reset();world(lin(bgtop),lin(bgbot),st);m=mat('pool',lin(col),rough,0);b=m.node_tree.nodes['Principled BSDF'];b.inputs['Specular IOR Level'].default_value=1.0;b.inputs['Metallic'].default_value=.45
    u,v,f=grid(*n);v=v**1.6;X=(u-.5)*sz[0]*(.5+.5*v);Y=v*sz[1]-yo;w=mesh('pool',np.stack([X,Y,0*X],-1),f,None,m,True);return s,w,X,Y,m
def backdrop(c0,c1,y=60,zmid=14):
    m=bpy.data.materials.new('bd');m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();o=n.new('ShaderNodeOutputMaterial');e=n.new('ShaderNodeEmission');l.new(e.outputs[0],o.inputs[0]);g=n.new('ShaderNodeNewGeometry')
    d=n.new('ShaderNodeVectorMath');d.operation='DISTANCE';l.new(g.outputs['Position'],d.inputs[0]);d.inputs[1].default_value=(0,y,zmid);q=n.new('ShaderNodeMath');q.operation='DIVIDE';l.new(d.outputs['Value'],q.inputs[0]);q.inputs[1].default_value=62;r=n.new('ShaderNodeValToRGB');r.color_ramp.interpolation='EASE';r.color_ramp.elements[0].color=lin(c0);r.color_ramp.elements[1].color=lin(c1);l.new(q.outputs[0],r.inputs[0]);l.new(r.outputs[0],e.inputs[0])
    mesh('bd',[(-160,y,-20),(160,y,-20),(160,y,120),(-160,y,120)],[(0,1,2,3)],None,m);return e
def shotE():
    N=105;s,w,X,Y,m=pool('#7fcfd0','#f4fbfa','#bfe6e6',.55,yo=30);backdrop('#e4f7f3','#5fbcc4',60,12);wv=Waves(.02,4);ps=[]
    area((-22,-10,30),(0,0,6),16,9000,(1,.95,.9));area((26,10,22),(0,0,6),12,9000,(1,.86,.72));area((0,-30,14),(0,0,6),20,1800,(1,1,1))
    for i in range(8):
        p=pen(i);x=(i-3.5)*2.55;y=.9*math.cos((i-3.5)*.55)*1.4;t0=.05+.17*i;ps.append((p,x,y,t0));wv.ring(x,y,t0+.18,.17,1.5,5.5,1.0);wv.ring(x,y,t0+.5,.08,1.2,5,1.0)
    c=cam(55,14)
    def up(f):
        t=f/24;setv(w,X,Y,wv.h(X,Y,t))
        for i,(p,x,y,t0) in enumerate(ps):
            q=max(t-t0,0);e=1-math.exp(-3.6*q)*(math.cos(5.2*q)+.5*math.sin(5.2*q));p.location=(x,y,-14.2+(12.1)*e+.18*math.sin(t*1.6+i*.8));p.rotation_euler=(.03*math.sin(t*1.3+i),.05*math.sin(t*1.1+i*.7),0)
        q=ss(-.15,1.1,f/(N-1));look(c,mixv((-13.5,-19,4.6),(1.0,-50,9.6),q),mixv((-5.6,0,5.2),(0,0,7.3),q),mixv((-7.5,0,6),(0,0,6),q));c.data.dof.aperture_fstop=.10
    return s,N,up
def shotF():
    N=75;s,w,X,Y,m=pool('#7fcfd0','#f4fbfa','#bfe6e6',.5);backdrop('#e4f7f3','#5fbcc4',60,10);b,pp=box();b.rotation_euler=(0,0,0)
    area((-14,-24,20),(0,0,8),12,3000,(1,.96,.92));sw=area((-30,-16,14),(0,0,9),3,1500,(1,1,1),26);area((20,8,20),(0,0,8),12,5000,(1,.86,.72));c=cam(70,14)
    def up(f):
        q=f/(N-1);e=ss(-.35,1.35,q);x=-26+52*ss(0,1,q);sw.location=(x,-15,13);sw.rotation_euler=(Vector((x*.25,0,9))-sw.location).to_track_quat('-Z','Y').to_euler()
        look(c,mixv((-9.5,-11.5,11.3),(5.5,-14.5,8.2),e),mixv((-3.0,-1,10.6),(1.2,-1,7.9),e),mixv((-3.6,-1,10.6),(1.2,-1,8.0),e));c.data.dof.aperture_fstop=.085
    return s,N,up
def shotG():
    N=220;s,w,X,Y,m=pool('#7fcfd0','#f4fbfa','#bfe6e6',.5,n=(360,260),yo=50,sz=(130,115));backdrop('#e8f9f5','#55b6bf',60,14);b,pp=box();wv=Waves(.022,6)
    area((-20,-22,26),(0,0,7),16,7600,(1,.95,.90));area((24,12,24),(0,0,7),14,9500,(1,.84,.70));sw=area((-30,-18,14),(0,0,9),3,1500,(1,1,1),26);sun((-14,-12,26),(0,0,0),1.1,(1,.93,.82),.05)
    for i in range(6):wv.ring(0,0,.45+i*.5,.26*(.74**i),2.4,7,.7)
    r=np.random.default_rng(5);spec=[('hero',7.4,-9.6,-7.2,1),('butterfly',5.6,8.6,-6.0,0),('star',4.8,-12.2,1.2,0),('heart',4.0,3.2,-9.6,0),('fish2',5.6,12.8,1.6,1),('flower',5.4,16.0,-5.6,0),('whale',7.0,-18.0,5.6,1),('moon',4.6,20.5,3.8,0),('heart2',3.6,-4.4,-11.2,0),('boat',5.6,10.6,9.0,0),('rainbow',6.0,-10.5,10.5,0)]
    A=[(Art(n,z,30),x,y,q,r.uniform(0,6.28)) for n,z,x,y,q in spec];c=cam(50,16)
    def up(f):
        t=f/24;setv(w,X,Y,wv.h(X,Y,t));q=max(t-.0,0)
        hv=1.25+17*math.exp(-4.2*q)*(math.cos(2.6*q)+1.2*math.sin(2.6*q))
        b.location=(0,0,max(hv,.55)+.16*math.sin(t*1.5)*min(t,1));yaw=-.62+.42*ss(-.6,6.2,t);b.rotation_euler=(.02*math.sin(t*1.1)*1,.018*math.sin(t*.9+1),yaw)
        for a,x,y,sw_,ph in A:
            push=1+.10*(1-math.exp(-1.2*max(t-.6,0)));xx=x*push+.3*math.sin(t*.7+ph);yy=y*push+.3*math.cos(t*.6+ph);rr=.18*math.sin(ph)+.10*math.sin(t*.8+ph)+(0 if not sw_ else .1)
            if sw_:xx-=t*.32
            a.place(xx,yy,rr,lambda p,z:.03+wv.h(p,z,t),(a.size*.07 if sw_ else 0),t*6+ph)
        x=-26+52*ss(2.6,4.6,t);sw.location=(x,-17,13);sw.rotation_euler=(Vector((x*.25,0,8))-sw.location).to_track_quat('-Z','Y').to_euler()
        e=ss(-1.2,6.6,t);sh=ss(4.0,6.6,t);look(c,mixv(mixv((-11,-43,7.5),(1.5,-50,17),e),(9.5,-52,17),sh),mixv((0,0,8.1),(9.0,0,6.9),sh),(0,-1.5,7));c.data.dof.aperture_fstop=.11
    return s,N,up
S=dict(A=shotA,B=shotB,C=shotC,D=shotD,E=shotE,F=shotF,G=shotG)
if __name__=='__main__':
    a=sys.argv;k=a[1];mode=a[2];s,N,up=S[k]();import time
    if mode=='test':
        s.render.resolution_percentage=int(a[4]);s.cycles.samples=int(a[5]);fr=[int(x) for x in a[3].split(',')];out=D+'test/'
    else:
        s.render.resolution_percentage=int(a[4]);s.cycles.samples=int(a[5]);st,sp=[int(x) for x in a[3].split(':')];fr=range(st,sp if sp>0 else N);out=D+f'frames/{k}/'
    os.makedirs(out,exist_ok=True)
    for f in fr:
        p=out+(f'{k}_{f:04d}.png');
        if mode!='test' and os.path.exists(p):continue
        t=time.time();up(f);s.render.filepath=out+'tmp_%s_%d.png'%(k,fr[0]);bpy.ops.render.render(write_still=True);os.replace(out+'tmp_%s_%d.png'%(k,fr[0]),p);print('FRAME',k,f,round(time.time()-t,1),flush=True)
