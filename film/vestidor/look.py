"""Escena del vestidor: plataforma sobre las nubes, perchero y maniquí."""
import bpy, bmesh, numpy as np, math, sys, os; from mathutils import Vector
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,HERE+'/..']
import body as BD, cloth as C, clouds
from view import weld
def srgb(h): c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)
def link(o): bpy.context.scene.collection.objects.link(o); return o
def mk(name,V,F,mat=None,smooth=True):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V],[],[tuple(f) for f in F]); me.validate(); 
    if smooth: me.shade_smooth()
    if mat: me.materials.append(mat)
    return link(bpy.data.objects.new(name,me))
def bsdf(name,base,rough,**k):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*base,1); b.inputs['Roughness'].default_value=rough
    for a,v in k.items(): b.inputs[a.replace('_',' ')].default_value=v
    return m
def fabric(name,color,kind):
    """Tela: punto o frisa, con acanalado en puños/cintura (atributo rib) y costuras (atributo stitch)"""
    m=bsdf('tela_'+name,color,.92); nt=m.node_tree; b=nt.nodes['Principled BSDF']; b.inputs['Sheen Weight'].default_value=.22 if kind!='jersey' else .1; b.inputs['Sheen Roughness'].default_value=.5; b.inputs['Specular IOR Level'].default_value=.18
    N=nt.nodes.new; L=nt.links.new; uv=N('ShaderNodeUVMap'); uv.uv_map='molde'
    sx=N('ShaderNodeSeparateXYZ'); L(uv.outputs[0],sx.inputs[0])
    n1=N('ShaderNodeTexNoise'); n1.inputs['Scale'].default_value=900 if kind=='jersey' else 520; n1.inputs['Detail'].default_value=2; L(uv.outputs[0],n1.inputs['Vector'])
    wv=N('ShaderNodeTexWave'); wv.wave_type='BANDS'; wv.bands_direction='DIAGONAL' if kind=='twill' else 'X'; wv.inputs['Scale'].default_value=150 if kind!='twill' else 420; wv.inputs['Distortion'].default_value=.6; wv.inputs['Detail Scale'].default_value=40; L(uv.outputs[0],wv.inputs['Vector'])
    at=N('ShaderNodeAttribute'); at.attribute_name='rib'; st=N('ShaderNodeAttribute'); st.attribute_name='puntada'
    rb=N('ShaderNodeTexWave'); rb.wave_type='BANDS'; rb.bands_direction='X'; rb.inputs['Scale'].default_value=62; ru=N('ShaderNodeUVMap'); ru.uv_map='rib'; L(ru.outputs[0],rb.inputs['Vector'])
    def M(op,a,c):
        q=N('ShaderNodeMath'); q.operation=op
        for i,v in enumerate((a,c)): (L(v,q.inputs[i]) if not isinstance(v,(int,float)) else setattr(q.inputs[i],'default_value',v))
        return q.outputs[0]
    h=M('ADD',M('MULTIPLY',n1.outputs[0],.00035 if kind=='jersey' else .0007),M('MULTIPLY',wv.outputs['Fac'],.0 if kind!='twill' else .00006)); h=M('ADD',h,M('MULTIPLY',M('MULTIPLY',rb.outputs['Fac'],at.outputs['Fac']),.0022)); h=M('SUBTRACT',h,M('MULTIPLY',st.outputs['Fac'],.0016))
    bp=N('ShaderNodeBump'); bp.inputs['Distance'].default_value=1.; bp.inputs['Strength'].default_value=.55; L(h,bp.inputs['Height']); L(bp.outputs[0],b.inputs['Normal']); return m
def bake(o):
    dg=bpy.context.evaluated_depsgraph_get(); me=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); old=o.data; o.modifiers.clear(); o.data=me; bpy.data.meshes.remove(old); bpy.context.view_layer.update()
def garment(kind,file,mat,sub=2):
    d=np.load(HERE+'/'+file); P,F=weld(d); uv=d['cuv'].copy(); cs=d['cside']; keep=np.ones(len(F),bool)
    ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,2]!=F[:,0]); F=F[ok];uv=uv[ok];cs=cs[ok]
    me=bpy.data.meshes.new(kind); u,inv=np.unique(F,return_inverse=True); me.from_pydata(P[u].tolist(),[],inv.reshape(F.shape).tolist()); me.shade_smooth(); me.materials.append(mat)
    l=me.uv_layers.new(name='molde'); l.data.foreach_set('uv',(uv+np.stack([cs*3.,0*cs],1)[:,None]).astype(np.float32).ravel())
    # acanalado y puntadas a partir de las coordenadas del molde (por esquina -> por vértice)
    X=uv.reshape(-1,2); S=np.repeat(cs,3); vi=inv.ravel(); rib=np.zeros(len(X)); st=np.zeros(len(X)); ru=X.copy()
    line=lambda q,at,w=.0035: np.exp(-((q-at)/w)**2)
    if kind=='tee':
        a=math.radians(36); e1=np.array([.31,1.585-.058])+.235*np.array([math.cos(a),-math.sin(a)]); q=(np.abs(X[:,0])-e1[0])*math.cos(a)-(X[:,1]-e1[1])*math.sin(a); hz=X[:,1]-(1.585-.74); st=np.maximum(line(hz,.022),line(-q,.022)*(np.abs(X[:,0])>.36))
    if kind=='hoodie':
        a=math.radians(C.HA); e1=C.HS+C.HL*np.array([math.cos(a),-math.sin(a)]); q=(np.abs(X[:,0])-e1[0])*math.cos(a)-(X[:,1]-e1[1])*math.sin(a); body=S<2; hz=X[:,1]-(C.ZH-C.LN); cuff=body&(np.abs(X[:,0])>.44)&(q>-.062); hem=body&(hz<.062)
        rib=(cuff|hem)*1.; t=(np.abs(X[:,0])-e1[0])*math.sin(a)+(X[:,1]-e1[1])*math.cos(a); ru[cuff,0]=t[cuff]; st=body*np.maximum(line(hz,.066,.004),line(-q,.066,.004)*(np.abs(X[:,0])>.40))
    if kind=='pants': st=np.maximum(line(X[:,1],.012+.03),line(X[:,1],1.035,.004))
    l=me.uv_layers.new(name='rib'); l.data.foreach_set('uv',ru.astype(np.float32).ravel())
    for n,v in(('rib',rib),('puntada',st)): A=me.attributes.new(n,'FLOAT','POINT'); w=np.zeros(len(u)); np.maximum.at(w,vi,v); A.data.foreach_set('value',w.astype(np.float32))
    o=link(bpy.data.objects.new(kind,me)); 
    sm=o.modifiers.new('sm','SMOOTH'); sm.factor=.4; sm.iterations=2; s=o.modifiers.new('s','SUBSURF'); s.levels=s.render_levels=sub; t=o.modifiers.new('t','SOLIDIFY'); t.thickness=.0022 if kind=='tee' else .0038 if kind=='hoodie' else .003; t.offset=0
    if kind=='tee': collar(d,P,mat,o)
    if kind=='hoodie': extras(d,P,mat,o)
    bake(o); return o
def collar(d,P,mat,par,h=.021):
    e=lambda k:d['e_'+k].tolist(); loop=e('f_neckL')[:-1]+e('f_neckR')[:-1]+e('b_neckR')[::-1][:-1]+e('b_neckL')[::-1][:-1]; Q=P[loop]; g=np.linalg.norm(np.roll(Q,-1,0)-Q,axis=1); Q=Q[g>1e-5]
    for _ in range(3): Q=.5*Q+.25*(np.roll(Q,1,0)+np.roll(Q,-1,0))
    c=Q.mean(0); r=c-Q; r[:,2]=0; r/=np.linalg.norm(r,axis=1)[:,None]; D=r*.72+np.array([0,0,.66]); D/=np.linalg.norm(D,axis=1)[:,None]; n=len(Q); out=np.cross(np.roll(Q,-1,0)-np.roll(Q,1,0),D); out/=np.linalg.norm(out,axis=1)[:,None]; out*=np.sign((out*-r).sum(1))[:,None]
    R=[Q-D*.004+out*.001]+[Q+D*h*t+out*(.0022*math.sin(math.pi*t)+.0008) for t in np.linspace(.12,1,6)]; V=np.concatenate(R); F=[(k*n+i,k*n+(i+1)%n,(k+1)*n+(i+1)%n,(k+1)*n+i) for k in range(len(R)-1) for i in range(n)]
    o=mk('cuello',V,F,mat); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.r_[Q,Q[:1]],axis=0),axis=1))]; me=o.data
    for nm in('molde','rib'):
        l=me.uv_layers.new(name=nm); uv=[]
        for k in range(len(R)-1):
            for i in range(n): uv+=[s[i],.1*k*h,s[i+1],.1*k*h,s[i+1],.1*(k+1)*h,s[i],.1*(k+1)*h]
        l.data.foreach_set('uv',np.array(uv,np.float32))
    A=me.attributes.new('rib','FLOAT','POINT'); A.data.foreach_set('value',np.ones(len(V),np.float32)); m=o.modifiers.new('s','SUBSURF'); m.render_levels=1; t=o.modifiers.new('t','SOLIDIFY'); t.thickness=.0034; o.parent=par; bake(o)
FLIP=False
def front_map(d,P):
    """Del molde del frente a la prenda simulada: (x,z) del molde -> punto y normal hacia afuera"""
    from scipy.interpolate import LinearNDInterpolator as LI
    F=d['F'][d['cside']==0]; U=d['cuv'][d['cside']==0].reshape(-1,2); Q=P[F].reshape(-1,3); U,i=np.unique(U.round(6),axis=0,return_index=True); f=LI(U,Q[i])
    def g(x,z,off=0.):
        uv=np.stack([x,z],-1); p=f(uv); e=.006; dx=f(uv+[e,0])-f(uv-[e,0]); dz=f(uv+[0,e])-f(uv-[0,e]); n=np.cross(dx,dz); n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9; return p+n*np.asarray(off,float).reshape(-1,1)*(-1 if FLIP else 1),n
    return g
def extras(d,P,mat,par,kind='hoodie'):
    """Bolsillo canguro y cordones del buzo"""
    g=front_map(d,P); z0=C.ZH-C.LN+.066; h=.205; nu,nv=52,34; V=[];uv=[]
    for off in(.0125,-.001):
        for j in range(nv):
            t=j/(nv-1); w=.172 if t<.38 else .172-(.172-.108)*((t-.38)/.62); x=np.linspace(-w,w,nu); z=np.full(nu,z0+h*t); ed=np.minimum(1,np.minimum(np.minimum(np.arange(nu),nu-1-np.arange(nu))/2.,min(nv-1-j,j)/2.+.0)); p,_=g(x,z,off*(.45+.55*ed) if off>0 else off); V.append(p); uv+=list(zip(x,z))
    V=np.concatenate(V); n=nu*nv; F=[(j*nu+i,j*nu+i+1,(j+1)*nu+i+1,(j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)]; F+=[tuple(n+k for k in f[::-1]) for f in F]
    rim=[i for i in range(nu)]+[j*nu+nu-1 for j in range(1,nv)]+[(nv-1)*nu+i for i in range(nu-2,-1,-1)]+[j*nu for j in range(nv-2,0,-1)]; F+=[(a,a+n,b+n,b) for a,b in zip(rim,rim[1:]+rim[:1])]
    o=mk('bolsillo',V,F,mat); me=o.data; uv=np.array(uv)
    for nm in('molde','rib'): l=me.uv_layers.new(name=nm); l.data.foreach_set('uv',np.array([uv[v.vertex_index] for v in me.loops],np.float32).ravel())
    t=(uv[:,1]-z0)/h; w=np.where(t<.38,.172,.172-(.172-.108)*((t-.38)/.62)); q=w-np.abs(uv[:,0]); st=np.maximum(np.exp(-((q-.009)/.0028)**2),np.exp(-(((1-t)*h-.009)/.0028)**2)); A=me.attributes.new('puntada','FLOAT','POINT'); A.data.foreach_set('value',st.astype(np.float32)); m=o.modifiers.new('s','SUBSURF'); m.render_levels=1; o.parent=par; bake(o); out=[o]
    cm=bsdf('cordon',(.62,.60,.56),.8)
    for s,L in((-1,.235),(1,.215)):
        z=np.linspace(C.ZH-.112,C.ZH-.112-L,26); x=s*(.020+.022*np.linspace(0,1,26)**.7)+.003*np.sin(np.linspace(0,5,26)+s); p,_=g(x,z,.0075); c=bpy.data.curves.new('c','CURVE'); c.dimensions='3D'; c.bevel_depth=.0029; c.bevel_resolution=4; sp=c.splines.new('NURBS'); sp.points.add(25); sp.use_endpoint_u=True
        for a_,v in zip(sp.points,p): a_.co=(*v,1)
        c.materials.append(cm); q=link(bpy.data.objects.new('cordon',c)); q.parent=par; out.append(q)
        bpy.ops.mesh.primitive_cylinder_add(vertices=16,radius=.0042,depth=.020,location=p[-1]); k=bpy.context.object; k.data.materials.append(bsdf('puntera',(.02,.02,.02),.3)); k.parent=par; out.append(k)
    return out
def mannequin(mat):
    P,F=BD.body(leg=C.LEG,elbow=C.E1,arm=33); o=mk('maniqui',P,F,mat); r=o.modifiers.new('r','REMESH'); r.mode='VOXEL'; r.voxel_size=.0055; me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    n=len(me.vertices); X=np.zeros(n*3); me.vertices.foreach_get('co',X); X=X.reshape(-1,3); E=np.zeros(len(me.edges)*2,int); me.edges.foreach_get('vertices',E); E=E.reshape(-1,2); import scipy.sparse as sp
    A=sp.csr_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    H=X[X[:,2]>1.70]; c=np.array([0,(H[:,1].min()+H[:,1].max())/2+.004,1.742]); rad=np.array([.079,.101,.122]); q=(X-c)/rad; L=np.linalg.norm(q,axis=1)[:,None]; egg=c+q/np.maximum(L,1e-6)*rad*(1-.05*np.clip(-(q/np.maximum(L,1e-6))[:,2:3],0,1)*np.array([1,1,0])); w=ss(1.625,1.655,X[:,2])[:,None]; X=X*(1-w)+egg*w
    b=(ss(1.57,1.61,X[:,2])*(1-ss(1.70,1.74,X[:,2])))[:,None]; ft=np.clip((.09-X[:,2])/.04,0,1)[:,None]
    for i in range(160): u=np.maximum(b*.8*(i<22),ft*.8); X=X*(1-u)+(A@X)*u
    for _ in range(5): X=X*.5+(A@X)*.5
    me.vertices.foreach_set('co',X.astype(np.float32).ravel()); me.update(); me.shade_smooth(); me.materials.clear(); me.materials.append(mat); o.modifiers.clear(); o.data=me; return o
def world():
    f=HERE+'/world.npy'
    if not os.path.exists(f): np.save(f,clouds.render(clouds.equirect(2048,1024))[...,:3])
    W=np.load(f); h,w=W.shape[:2]; W=np.roll(np.minimum(W,8),-w//4,axis=1); im=bpy.data.images.new('w',w,h,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; px=np.ones((h,w,4),np.float32); px[...,:3]=W[::-1]; im.pixels.foreach_set(px.ravel()); im.update()
    wd=bpy.data.worlds.new('w'); bpy.context.scene.world=wd; wd.use_nodes=True; n=wd.node_tree; e=n.nodes.new('ShaderNodeTexEnvironment'); e.image=im; n.links.new(e.outputs[0],n.nodes['Background'].inputs[0]); n.nodes['Background'].inputs[1].default_value=1.0
    l=bpy.data.lights.new('sun','SUN'); l.energy=6.5; l.color=(1,.68,.42); l.angle=.035; o=link(bpy.data.objects.new('sun',l)); o.rotation_euler=Vector(clouds.sundir(SUN[0],SUN[1])).to_track_quat('Z','Y').to_euler()
SUN=(58.,9.)
