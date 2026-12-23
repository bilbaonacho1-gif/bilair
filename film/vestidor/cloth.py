"""Moldes planos -> malla -> costura y simulación sobre el maniquí. Metros."""
import numpy as np, bpy, sys, os, math, time
from scipy.spatial import Delaunay, cKDTree
from shapely.geometry import Polygon, Point
from shapely import contains_xy, prepare
import body as BD
H=.0125
def curve(P,n=24):
    """bezier cuadrática/cúbica"""
    P=np.array(P,float); t=np.linspace(0,1,n)[:,None]
    return (1-t)**2*P[0]+2*t*(1-t)*P[1]+t*t*P[2] if len(P)==3 else (1-t)**3*P[0]+3*t*(1-t)**2*P[1]+3*t*t*(1-t)*P[2]+t**3*P[3]
def resample(P,h=H,n=None):
    P=np.array(P,float); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; n=n or max(2,int(round(d[-1]/h))+1); s=np.linspace(0,d[-1],n); return np.stack([np.interp(s,d,P[:,0]),np.interp(s,d,P[:,1])],1)
def panel(segs,h=H):
    """segs: lista (nombre, puntos) que cierran el contorno. Devuelve puntos 2D, triángulos y los índices de cada borde"""
    pts=[];idx={}
    for sg in segs:
        n,P=sg[:2]; R=resample(P,h,sg[2] if len(sg)>2 else None); a=len(pts); pts+=R[:-1].tolist(); idx[n]=(a,len(R))
    N=len(pts); B=np.array(pts); edge={n:[(a+i)%N for i in range(k)] for n,(a,k) in idx.items()}
    poly=Polygon(B); x0,y0,x1,y1=poly.bounds; ys=np.arange(y0,y1,h*.866); G=np.concatenate([np.stack([np.arange(x0+(j%2)*h/2,x1,h),np.full(len(np.arange(x0+(j%2)*h/2,x1,h)),y)],1) for j,y in enumerate(ys)])
    inn=poly.buffer(-h*.55); prepare(inn); G=G[contains_xy(inn,G[:,0],G[:,1])]; P=np.concatenate([B,G]); T=Delaunay(P).simplices; c=P[T].mean(1); pp=poly.buffer(1e-6); prepare(pp); T=T[contains_xy(pp,c[:,0],c[:,1])]
    a=P[T]; cr=(a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]); T=T[np.abs(cr)>1e-9]; cr=cr[np.abs(cr)>1e-9]; T[cr<0]=T[cr<0][:,::-1]; return P,T,edge
def mirror(half):
    """half: contorno de la mitad derecha desde el centro arriba hasta el centro abajo"""
    out=[(n+'R',np.array(P,float)) for n,P in half]; return out+[(n+'L',np.array(P,float)[::-1]*[-1,1]) for n,P in half[::-1]]
def tee(zh=1.585,chest=.30,length=.74,neck=.098,df=.105,db=.025,sl=.235,ang=36,op=.205,drop=.31,fall=.058,arm=.30):
    a=math.radians(ang); sh=np.array([drop,zh-fall]); e1=sh+sl*np.array([math.cos(a),-math.sin(a)]); e2=e1+op*np.array([-math.sin(a),-math.cos(a)])*1.0
    ua=np.array([chest,zh-arm]); out={}
    for side,d in(('f',df),('b',db)):
        half=[('neck',curve([(0,zh-d),(neck*.98,zh-d),(neck,zh)])),('top',np.concatenate([curve([(neck,zh),(neck+.10,zh-.016),tuple(sh)]),curve([tuple(sh),tuple(sh+.05*np.array([math.cos(a*.8),-math.sin(a*.8)])),tuple(e1)])[1:]])),('cuff',[e1,e2]),('side',np.concatenate([curve([tuple(e2),tuple(ua+[.045,.012]),tuple(ua+[.0,-.06])]),[(chest+.004,zh-length)]])),('hem',[(chest+.004,zh-length),(0,zh-length-.004)])]
        out[side]=mirror(half)
    return out
def build(name,pat,yf=-.24,yb=.17):
    M={}; 
    for s in 'fb': M[s]=panel(pat[s])
    Pf,Tf,Ef=M['f'];Pb,Tb,Eb=M['b']; n=len(Pf)
    V=np.concatenate([np.stack([Pf[:,0],np.full(n,yf),Pf[:,1]],1),np.stack([Pb[:,0],np.full(len(Pb),yb),Pb[:,1]],1)]); F=np.concatenate([Tf,Tb[:,::-1]+n]); sew=[]
    for e in('topR','topL','sideR','sideL'):
        a,b=Ef[e],Eb[e]; assert len(a)==len(b),(e,len(a),len(b)); sew+=[(i,j+n) for i,j in zip(a,b)]
    uv=np.concatenate([Pf,Pb*[1,1]]); side=np.r_[np.zeros(n),np.ones(len(Pb))]
    sew=sorted(set(sew)); return dict(V=V,F=F,sew=np.array(sew),uv=uv,side=side,edges={**{'f_'+k:np.array(v) for k,v in Ef.items()},**{'b_'+k:np.array(v)+n for k,v in Eb.items()}})
def simulate(G,mat,poses,out,collider=None,pin=None,shrink=None):
    """poses: lista (cuadro, dict de pose del cuerpo). mat: parámetros de tela"""
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; last=int(os.environ.get('LAST',poses[-1][0]+mat.get('settle',40))); sc.frame_start=1; sc.frame_end=last; sc.render.fps=24
    if collider is None:
        P0,Fb=BD.body(**poses[0][1]); me=bpy.data.meshes.new('body'); me.from_pydata(P0.tolist(),[],Fb.tolist()); bo=bpy.data.objects.new('body',me); sc.collection.objects.link(bo); bo.shape_key_add(name='Basis')
        ks=[]
        for i,(f,p) in enumerate(poses[1:]):
            k=bo.shape_key_add(name=f'k{i}'); k.data.foreach_set('co',BD.body(**p)[0].astype(np.float32).ravel()); ks.append(k)
        for i,k in enumerate(ks):
            fr=[f for f,_ in poses]
            for j,f in enumerate(fr): k.value=1. if j==i+1 else 0.; k.keyframe_insert('value',frame=f)
            k.value=0
        for fc in bo.data.shape_keys.animation_data.action.layers[0].strips[0].channelbags[0].fcurves if ks else []:
            for q in fc.keyframe_points: q.interpolation='LINEAR'
    else: bo=collider(sc)
    bo.modifiers.new('col','COLLISION'); bo.collision.thickness_outer=.004; 
    fr0=mat.get('sett',20)
    for f_,v_ in((1,.5),(fr0,.5),(fr0+16,mat.get('fric',12))): bo.collision.cloth_friction=v_; bo.collision.keyframe_insert('cloth_friction',frame=f_)
    bo.collision.damping=.6
    if G.get('under'):
        d=np.load(G['under']); m2=bpy.data.meshes.new('u'); m2.from_pydata(d['P'].tolist(),[],d['F'].tolist()); u=bpy.data.objects.new('u',m2); sc.collection.objects.link(u); u.modifiers.new('col','COLLISION'); u.collision.thickness_outer=.004; u.collision.cloth_friction=2; u.collision.use_culling=False
    me=bpy.data.meshes.new('g'); me.from_pydata(G['V'].tolist(),G['sew'].tolist(),G['F'].tolist()); ob=bpy.data.objects.new('g',me); sc.collection.objects.link(ob)
    ob.shape_key_add(name='Basis'); rk=ob.shape_key_add(name='molde'); rk.data.foreach_set('co',G['R'].astype(np.float32).ravel()); 
    for f_,v_ in((1,0.),(16,1.)): rk.value=v_; rk.keyframe_insert('value',frame=f_)
    c=ob.modifiers.new('c','CLOTH'); s=c.settings; s.use_dynamic_mesh=True; s.quality=mat.get('q',8); s.mass=mat['mass']; s.tension_stiffness=s.compression_stiffness=mat['st']; s.shear_stiffness=mat['sh']; s.bending_stiffness=mat['bend']; s.tension_damping=s.compression_damping=5; s.shear_damping=5; s.bending_damping=.5; s.air_damping=mat.get('air',1.5)
    s.use_sewing_springs=len(G['sew'])>0; s.sewing_force_max=mat.get('sew',7); cs=c.collision_settings; cs.distance_min=.003; cs.use_self_collision=True; cs.self_distance_min=.0025; cs.collision_quality=3; cs.self_friction=4
    if shrink is not None:
        g=ob.vertex_groups.new(name='s'); [g.add([int(i)],float(w),'REPLACE') for i,w in shrink]; s.vertex_group_shrink='s'; s.shrink_min=0
        for f_,v_ in((1,0.),(3,0.),(18,mat.get('smax',.15))): s.shrink_max=v_; s.keyframe_insert('shrink_max',frame=f_)
    if pin is not None:
        g=ob.vertex_groups.new(name='p'); g.add([int(i) for i in pin],1,'REPLACE'); s.vertex_group_mass='p'; s.pin_stiffness=1
    h0=mat.get('hold',20)
    for f_,v_ in((1,0.),(h0,0.),(h0+8,1.)): s.effector_weights.gravity=v_; s.effector_weights.keyframe_insert('gravity',frame=f_)
    c.point_cache.frame_start=1; c.point_cache.frame_end=last; t=time.time()
    for f in range(1,last+1):
        sc.frame_set(f)
        if f%15==0:
            e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; q=np.zeros(len(e.vertices)*3,np.float32); e.vertices.foreach_get('co',q); q=q.reshape(-1,3); gap=np.linalg.norm(q[G['sew'][:,0]]-q[G['sew'][:,1]],axis=1); np.save(out[:-4]+f'_{f}.npy',q); gap=gap if len(gap) else np.zeros(1); print('f',f,'gap mm',(gap.mean()*1e3).round(1),(gap.max()*1e3).round(1),'z',q[:,2].min().round(2),q[:,2].max().round(2),'t',round(time.time()-t),flush=True)
    e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; q=np.zeros(len(e.vertices)*3,np.float32); e.vertices.foreach_get('co',q); q=q.reshape(-1,3).astype(float)
    np.savez(out,P=q,F=G['F'],sew=G['sew'],uv=G['uv'],side=G['side'],cuv=G['cuv'],cside=G['cside'],**{'e_'+k:v for k,v in G['edges'].items()}); return q
def dome(P,T,fix):
    """Altura de un tubo inflado sobre el molde: raíz de la solución de Poisson, cero en las costuras y libre en las aberturas"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    n=len(P); A=P[T]; I=[];Jc=[];W=[];area=np.zeros(n)
    for k in range(3):
        a,b,c=T[:,k],T[:,(k+1)%3],T[:,(k+2)%3]; u=P[a]-P[c]; v=P[b]-P[c]; cr=np.abs(u[:,0]*v[:,1]-u[:,1]*v[:,0]); w=.5*(u*v).sum(1)/cr; I+=[a,b]; Jc+=[b,a]; W+=[w,w]; np.add.at(area,a,cr/6)
    L=sp.csr_matrix((np.concatenate(W),(np.concatenate(I),np.concatenate(Jc))),(n,n)); L=sp.diags(np.asarray(L.sum(1)).ravel())-L
    f=np.ones(n,bool); f[list(fix)]=False; u=np.zeros(n); u[f]=sl.spsolve(L[f][:,f].tocsc(),2*area[f]); return np.sqrt(np.maximum(u,0))
def join(parts,welds,sews=()):
    """parts: nombre -> (panel, f(P,alto)->3d, voltear, bordes cosidos). welds: bordes que son un mismo hilo; sews: bordes que se cosen durante la simulación"""
    V=[];F=[];uv=[];sd=[];E={};n=0;Rr=[]
    for k,(name,((P,T,Ed),place,flip,fix)) in enumerate(parts.items()):
        d=dome(P,T,{i for e in fix for i in Ed[e]}); V.append(place(P,d)); F.append((T[:,::-1] if flip else T)+n); uv.append(P); sd.append(np.full(len(P),k)); E.update({f'{name}_{e}':np.array(i)+n for e,i in Ed.items()}); Rr.append(np.stack([P[:,0],np.full(len(P),k*1.),P[:,1]],1)); n+=len(P)
    def chain(c):
        o=[]
        for e in c: i=E[e.lstrip('-')]; i=i[::-1] if e[0]=='-' else i; o+=list(i[1:] if o else i)
        return o
    def pairs(L):
        S=set()
        for a,b in L: a,b=chain(a),chain(b); assert len(a)==len(b),(len(a),len(b)); S|={(min(i,j),max(i,j)) for i,j in zip(a,b) if i!=j}
        return sorted(S)
    m=np.arange(n)
    for a,b in pairs(welds): m[b]=m[a]
    V=np.concatenate(V);F=np.concatenate(F);uv=np.concatenate(uv);sd=np.concatenate(sd);R=np.concatenate(Rr); Y0=V[:,1].copy(); X0=V[:,0].copy()
    # el molde plano guarda uv por esquina; la malla simulada usa vértices únicos
    keep=np.unique(m); new=-np.ones(n,int); new[keep]=np.arange(len(keep)); q=new[m]
    base={0:0,1:0,2:2,3:2}; R[:,1]=[base[int(k)]*1. for k in sd]; R[:,1]+=np.where(sd<2,(Y0+.028)*.02,X0*.02)
    return dict(V=V[keep],F=q[F],R=R[keep],sew=np.array(sorted({(min(q[a],q[b]),max(q[a],q[b])) for a,b in pairs(sews) if q[a]!=q[b]}),int).reshape(-1,2),uv=uv[keep],side=sd[keep],cuv=uv[F],cside=sd[F[:,0]],edges={k:q[v] for k,v in E.items()})
def shell(sg,cy=lambda P:0.,k=1.):
    return lambda P,d:np.stack([P[:,0],cy(P)+sg*np.minimum(d*k,.215),P[:,1]],1)
SEAM=['topR','topL','sideR','sideL']
def teeG(h=.0115):
    pat=tee(); B={s:panel(pat[s],h) for s in 'fb'}; cy=lambda P:-.028
    return join({'f':(B['f'],shell(-1,cy),0,SEAM),'b':(B['b'],shell(1,cy),1,SEAM)},[([f'f_{e}'],[f'b_{e}']) for e in SEAM])
def pants(zw=1.07,h=.0135):
    out={}
    for side,dz in(('f',0),('b',.02)):
        half=[('waist',[(0,zw+dz),(.235,zw)]),('out',np.concatenate([curve([(.235,zw),(.275,.98),(.285,.86)]),curve([(.285,.86),(.318,.5),(.368,.012)])[1:]])),('hem',[(.368,.012),(.070,.012)]),('in',np.concatenate([curve([(.070,.012),(.052,.45),(.030,.70)]),curve([(.032,.70),(.022,.755),(0,.76)])[1:]]))]
        out[side]=panel(mirror(half),h)
    cy=lambda P:-.018; S=['outR','outL','inR','inL']
    return join({'f':(out['f'],shell(-1,cy),0,S),'b':(out['b'],shell(1,cy),1,S)},[([f'f_{e}'],[f'b_{e}']) for e in S])
ZH=1.612; LN=.765; HA=48; HS=np.array([.29,ZH-.068]); HL=.525
def hoodie(h=.0125):
    zh=ZH; pat=tee(zh=zh,chest=.315,length=LN,neck=.10,df=.10,db=.02,sl=HL,ang=HA,op=.138,drop=.29,fall=.068,arm=.335)
    B={s:panel(pat[s],h) for s in 'fb'}; nn=len(B['f'][2]['neckR'])+len(B['b'][2]['neckR'])-1
    hood=[('bot',curve([(-.145,zh-.088),(-.02,zh-.050),(.110,zh-.022)]),nn),('crown',np.concatenate([curve([(.110,zh-.022),(.165,zh+.06),(.170,zh+.15)]),curve([(.170,zh+.15),(.165,zh+.30),(.01,zh+.315)])[1:],curve([(.01,zh+.315),(-.07,zh+.318),(-.125,zh+.300)])[1:]])),('face',curve([(-.125,zh+.300),(-.165,zh+.13),(-.145,zh-.088)]))]
    Hd=panel(hood,h); pl=lambda s:(lambda P,d:np.stack([s*np.minimum(d,.125),P[:,0],P[:,1]],1)); cy=lambda P:-.028-.035*np.clip((np.abs(P[:,0])-.3)/.3,0,1)
    return join({'f':(B['f'],shell(-1,cy),0,SEAM),'b':(B['b'],shell(1,cy),1,SEAM),'hr':(Hd,pl(1),0,['crown']),'hl':(Hd,pl(-1),1,['crown'])},[([f'f_{e}'],[f'b_{e}']) for e in SEAM]+[(['hr_crown'],['hl_crown'])],[(['hr_bot'],['f_neckR','-b_neckR']),(['hl_bot'],['-f_neckL','b_neckL'])])
JERSEY=dict(mass=.16,st=22,sh=8,bend=.25,settle=26); FLEECE=dict(mass=.34,st=30,sh=12,bend=1.6,settle=26,smax=.30); TWILL=dict(mass=.36,st=34,sh=14,bend=1.2,settle=26,smax=.20,fric=30)
LEG=-2.2; E0=46; E1=14   # codo recto para coser, relajado al final
TH=.008
A0=[(1,dict(leg=LEG,elbow=E0,thin=TH)),(22,dict(leg=LEG,elbow=E0)),(44,dict(arm=13,leg=LEG,elbow=(E0+E1)/2)),(62,dict(arm=33,leg=LEG,elbow=E1))]
def hoodW():
    G=hoodie(); P=G['uv']; bd=G['side']<2; a=math.radians(HA); e1=HS+HL*np.array([math.cos(a),-math.sin(a)]); w=[(i,.36) for i in np.where(bd&(P[:,1]<ZH-LN+.062))[0]]
    q=(np.abs(P[:,0])-e1[0])*math.cos(a)-(P[:,1]-e1[1])*math.sin(a); return G,w+[(i,1.) for i in np.where(bd&(q>-.062)&(np.abs(P[:,0])>.48))[0]]
def hanger_mesh(zt,r=.013,n=40,m=12,half=.215):
    x=np.linspace(-half,half,n); z=zt-.082*(np.abs(x)/half)**1.25-r; V=[];F=[]
    for i in range(n):
        k=r*(1.0 if 0<i<n-1 else .5)
        for j in range(m): a=2*math.pi*j/m; V.append((x[i],-.028+k*1.25*math.cos(a),z[i]+k*math.sin(a)))
    for i in range(n-1):
        for j in range(m): F.append((i*m+j,(i+1)*m+j,(i+1)*m+(j+1)%m,i*m+(j+1)%m))
    F+=[tuple(range(m)),tuple(range((n-1)*m,n*m))[::-1]]; return V,F
def hanger(sc,zt):
    V,F=hanger_mesh(zt); me=bpy.data.meshes.new('h'); me.from_pydata(V,[],F); o=bpy.data.objects.new('h',me); sc.collection.objects.link(o); return o
def go(k):
    if k=='tee': G=teeG(); G['under']='pants.npz'; return simulate(G,JERSEY,A0,'tee.npz')
    if k=='teeH': return simulate(teeG(),dict(JERSEY,settle=0,air=2.5),[(1,{}),(75,{})],'teeH.npz',collider=lambda sc:hanger(sc,1.585-.004))
    if k=='hoodieH':
        G,w=hoodW(); return simulate(G,dict(FLEECE,settle=0,air=2.5,smax=.22),[(1,{}),(85,{})],'hoodieH.npz',collider=lambda sc:hanger(sc,ZH-.012),shrink=w)
    if k=='pants': G=pants(); z=G['uv'][:,1]; return simulate(G,TWILL,[(1,dict(leg=1.5,elbow=E0,thin=TH)),(22,dict(leg=1.5,elbow=E0)),(50,dict(leg=LEG,arm=33,elbow=E1))],'pants.npz',shrink=[(i,1.) for i in np.where(z>1.035)[0]])
    if k=='hoodie': G,w=hoodW(); G['under']='pants.npz'; return simulate(G,FLEECE,A0,'hoodie.npz',shrink=w)
if __name__=='__main__': go(sys.argv[1])
