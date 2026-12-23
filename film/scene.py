import bpy, math, sys, os, numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import clouds, choreo
def srgb(h): c=[int(h[i:i+2],16)/255 for i in (1,3,5)]; return tuple(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in c)
def mat(name,base,rough,metal=0,coat=0,emit=None,es=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*base,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    b.inputs['Coat Weight'].default_value=coat; b.inputs['Coat Roughness'].default_value=.06
    if emit: b.inputs['Emission Color'].default_value=(*emit,1); b.inputs['Emission Strength'].default_value=es
    return m
def loose_delete(o,pred,weld=False):
    import bmesh
    bm=bmesh.new(); bm.from_mesh(o.data)
    if weld:
        bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.002)
        for e in bm.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(3)<math.radians(38)
    bm.verts.index_update(); bm.verts.ensure_lookup_table(); seen=set(); kill=[]
    for v in bm.verts:
        if v.index in seen: continue
        st=[v];seen.add(v.index);isl=[]
        while st:
            a=st.pop();isl.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b.index not in seen: seen.add(b.index);st.append(b)
        c=np.array([o.matrix_world@x.co for x in isl])
        if pred(c.min(0),c.max(0)): kill+=isl
    bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(o.data); bm.free()
def build(var,samples=48,scale=1.0):
    ch=choreo.C(var); v=ch.v
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath='plane.glb')
    O={o.name:o for o in bpy.data.objects if o.type=='MESH'}
    root=bpy.data.objects.new('root',None); sc.collection.objects.link(root)
    for o in O.values():
        mw=o.matrix_world.copy(); o.parent=None; o.data.transform(mw); o.matrix_world=Matrix.Identity(4)
    bpy.data.objects.remove(O.pop('Object_4')); loose_delete(O['Object_5'],lambda a,b:a[1]<-14 and a[2]<5.6)
    for n in('Object_12','Object_19'): loose_delete(O[n],lambda a,b:min(abs(a[0]),abs(b[0]))>14 and max(abs(a[0]),abs(b[0]))<31.8 and b[0]-a[0]<2,True)
    for o in list(bpy.data.objects):
        if o.type=='EMPTY' and o is not root: bpy.data.objects.remove(o)
    paint=mat('paint',(.0075,.0078,.0088),.30,0,1.0); nt=paint.node_tree; b=nt.nodes['Principled BSDF']; N=nt.nodes.new; L=nt.links.new
    tc=N('ShaderNodeTexCoord'); sx=N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'],sx.inputs[0])
    def M(op,a,c=None,d=None):
        n=N('ShaderNodeMath'); n.operation=op
        for i,q in enumerate((a,c,d)):
            if q is None: continue
            if isinstance(q,(int,float)): n.inputs[i].default_value=q
            else: L(q,n.inputs[i])
        return n.outputs[0]
    ax=M('ABSOLUTE',sx.outputs['X']); tip=M('GREATER_THAN',ax,31.55)
    mix=N('ShaderNodeMix'); mix.data_type='RGBA'; mix.inputs['A'].default_value=(.0075,.0078,.0088,1); mix.inputs['B'].default_value=(*srgb('#ff4f1a'),1); L(tip,mix.inputs['Factor']); L(mix.outputs['Result'],b.inputs['Base Color'])
    # ventanillas iluminadas
    fr=M('FRACT',M('DIVIDE',sx.outputs['Y'],1.02)); w1=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',fr,.5)),.2); w2=M('LESS_THAN',M('ABSOLUTE',M('SUBTRACT',sx.outputs['Z'],9.05)),.3)
    w3=M('LESS_THAN',M('ABSOLUTE',M('ADD',sx.outputs['Y'],3.5)),19.); w4=M('GREATER_THAN',ax,3.2); w5=M('LESS_THAN',ax,4.4)
    wm=M('MULTIPLY',M('MULTIPLY',M('MULTIPLY',w1,w2),M('MULTIPLY',w3,w4)),w5)
    b.inputs['Emission Color'].default_value=(1,.72,.42,1); L(M('MULTIPLY',wm,2.2),b.inputs['Emission Strength'])
    glass=mat('glass',(.01,.012,.016),.04,0,1); eng=mat('eng',(.0075,.0078,.0088),.28,0,1); nt2=eng.node_tree
    for n,o in O.items():
        o.data.materials.clear(); o.data.materials.append(glass if n in('Object_6',) else eng if n=='Object_14' else paint); o.parent=root
        for p in o.data.polygons: p.use_smooth=True
    # borde de motor cromado y fan metálico: por posición
    e=O['Object_14']; co=np.array([x.co for x in e.data.vertices]); lip=mat('lip',(.75,.76,.78),.16,1); fan=mat('fan',(.16,.165,.18),.32,1); e.data.materials.append(lip); e.data.materials.append(fan)
    front=co[:,1].min(); cxs=[co[co[:,0]<0][:,0],co[co[:,0]>0][:,0]]
    cz=(co[co[:,1]<front+1.2][:,2].min()+co[co[:,1]<front+1.2][:,2].max())/2
    en=eng.node_tree; eb=en.nodes['Principled BSDF']; et_=en.nodes.new('ShaderNodeTexCoord'); es_=en.nodes.new('ShaderNodeSeparateXYZ'); el=en.nodes.new('ShaderNodeMath'); el.operation='LESS_THAN'; el.inputs[1].default_value=front+.62; em=en.nodes.new('ShaderNodeMix'); em.data_type='RGBA'
    em.inputs['A'].default_value=(.0075,.0078,.0088,1); em.inputs['B'].default_value=(.62,.63,.66,1); en.links.new(et_.outputs['Object'],es_.inputs[0]); en.links.new(es_.outputs['Y'],el.inputs[0]); en.links.new(el.outputs[0],em.inputs['Factor']); en.links.new(em.outputs['Result'],eb.inputs['Base Color']); en.links.new(el.outputs[0],eb.inputs['Metallic'])
    fv=co[co[:,1]<front+1.0]; cx=abs(fv[:,0]).mean(); R=max(np.hypot(abs(fv[:,0])-cx,fv[:,2]-cz))
    print('ENG',front,cx,cz,R)
    for p in e.data.polygons:
        c=p.center; r=math.hypot(abs(c.x)-cx,c.z-cz)
        if r<R*.86 and c.y<front+4: p.material_index=2
    # ---------- letras ----------
    bv={}
    for sd,n in((-1,'Object_12'),(1,'Object_19')):
        o=O[n]; bv[sd]=BVHTree.FromPolygons([x.co for x in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
    def under(sd,x,y):
        h=bv[sd].ray_cast(Vector((x,y,-5)),Vector((0,0,1)),40); return h[0].z if h[0] else None
    def edges(ax_):
        ys=[y for y in np.arange(-14,10,.06) if under(1,ax_,y) is not None]; return ys[0],ys[-1]
    xs=np.array([13.,16.,18.5,24.,27.,30.]); E=np.array([edges(x) for x in xs]); le=np.polyfit(xs,E[:,0],1); te=np.polyfit(xs[1:],E[1:,1],1); print('LE/TE',E.round(2).tolist())
    # plano liso del intradós: las letras apoyan ahí y se aplastan los carenados que asoman
    gx,gy=np.meshgrid(np.arange(13.4,31,.35),np.linspace(.08,.92,14)); gx=gx.ravel(); yy=np.polyval(le,gx)+(np.polyval(te,gx)-np.polyval(le,gx))*gy.ravel(); zz=np.array([under(1,a_,b_) or np.nan for a_,b_ in zip(gx,yy)])
    B=lambda x,y:np.stack([np.ones_like(x),x,y,x*y,y*y,x*x],-1); ok=~np.isnan(zz)
    for _ in range(6): cf=np.linalg.lstsq(B(gx[ok],yy[ok]),zz[ok],rcond=None)[0]; rs=zz-B(gx,yy)@cf; ok=(~np.isnan(zz))&(rs>-.05)&(rs<.12)
    zp=lambda x,y:B(np.asarray(x,float),np.asarray(y,float))@cf; print('fit',ok.mean(),np.abs(rs[ok]).max())
    for n in('Object_12','Object_19'):
        me=O[n].data; c_=np.array([x.co for x in me.vertices]); X=abs(c_[:,0]); k=(X>13.2)&(X<31.4)&(c_[:,2]<zp(X,c_[:,1])-.05); c_[k,2]=zp(X[k],c_[k,1])+.05; k2=k&(c_[:,1]>np.polyval(te,X)); c_[k2,1]=np.polyval(te,X[k2])-.2
        me.vertices.foreach_set('co',c_.ravel()); me.update(); print('squash',n,k.sum())
    from fontTools.ttLib import TTFont
    font=bpy.data.fonts.load(os.path.abspath('archivo.ttf')); tf=TTFont('archivo.ttf'); upm=tf['head'].unitsPerEm; cap=tf['OS/2'].sCapHeight/upm; cmap=tf.getBestCmap(); hm=tf['hmtx']
    lm=mat('letter',(.86,.86,.85),.5); lb=lm.node_tree.nodes['Principled BSDF']; lb.inputs['Emission Color'].default_value=(1,1,1,1); lb.inputs['Coat Weight'].default_value=.0; lb.inputs['Specular IOR Level'].default_value=.2
    word='BILAIR'; pen=0; adv=[]
    for c in word: adv.append(pen); pen+=hm[cmap[ord(c)]][0]/upm+.012
    lsb0=hm[cmap[ord('B')]][1]/upm; glyphs=[]
    for i,c in enumerate(word):
        cu=bpy.data.curves.new(c,'FONT'); cu.font=font; cu.body=c; cu.size=1; cu.resolution_u=10; ob=bpy.data.objects.new('L%d'%i,cu); sc.collection.objects.link(ob); bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ob)
        import bmesh; bm=bmesh.new(); bm.from_mesh(me)
        for k in np.arange(-.05,1.1,.05):
            for ax2 in((1,0,0),(0,1,0)): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(k,k,0),plane_no=ax2)
        bmesh.ops.triangulate(bm,faces=bm.faces[:]); bm.to_mesh(me); bm.free(); glyphs.append(me)
    q=np.array([x.co for x in glyphs[0].vertices]); fs=None
    # escala real de la fuente en Blender: normaliza con la altura de la B
    capB=q[:,1].max()-q[:,1].min(); K=cap/capB; print('font K',K,capB,cap)
    total=0; word_min=1e9; word_max=-1e9; cos=[]
    for i,me in enumerate(glyphs):
        a=np.array([x.co for x in me.vertices])*K; a[:,0]+=adv[i]; cos.append(a); word_min=min(word_min,a[:,0].min()); word_max=max(word_max,a[:,0].max())
    WW=word_max-word_min
    # sobre el ala: cada mitad se deforma para llenar el ala, con la altura siguiendo la cuerda
    def yL(x): return np.polyval(le,x)
    def yT(x): return np.polyval(te,x)
    mg=.125
    def hgt(x): return (yT(x)-yL(x))*(1-2*mg)
    letters=[]
    for half,sd in((range(0,3),-1),(range(3,6),1)):
        a0=min(cos[i][:,0].min() for i in half); a1=max(cos[i][:,0].max() for i in half); w=(a1-a0)/cap
        g=np.linspace(13.4,30.4,400); u=np.concatenate([[0],np.cumsum(1/hgt((g[1:]+g[:-1])/2)*np.diff(g))]); u=u/u[-1]
        for i in half:
            r=(cos[i][:,0]-a0)/(a1-a0); r=r if sd>0 else 1-r; X=np.interp(r,u,g); vv=cos[i][:,1]/cap
            pts=[]
            for x,vy in zip(X,vv):
                yl,yt=yL(x),yT(x); y=yt-(yt-yl)*(mg+(1-2*mg)*vy); z=float(zp(x,y))
                pts.append((sd*x,y,z-.09))
            me=glyphs[i]; ob=bpy.data.objects.new('L%d'%i,me); sc.collection.objects.link(ob); me.materials.append(lm)
            fl=cos[i].copy(); fl[:,0]-=(word_min+word_max)/2; fl[:,1]-=cap/2; fl[:,2]=0
            letters.append((ob,np.array(pts),fl/WW))
    # ---------- luces del avión ----------
    lights=[]; bulbs=[]
    def bulb(p,c,s,r):
        m=mat('b',(0,0,0),1,emit=c,es=s); me=bpy.data.meshes.new('b'); import bmesh; bm=bmesh.new(); bmesh.ops.create_icosphere(bm,subdivisions=2,radius=r); bm.to_mesh(me); bm.free(); me.materials.append(m)
        o=bpy.data.objects.new('b',me); o.location=p; o.parent=root; sc.collection.objects.link(o); o.visible_diffuse=False; o.visible_glossy=False; bulbs.append(o); lights.append((m.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'],s)); return o
    for sx_ in(-1,1): bulb((sx_*4.9,-10.4,6.3),(1,.93,.8),900,.30)
    bulb((0,-26.5,4.6),(1,.93,.8),700,.24); bulb((-31.6,4.2,9.0),(1,.03,.02),22,.13); bulb((31.6,4.2,9.0),(.02,1,.25),22,.13); bc=bulb((0,-3,3.75),(1,.04,.02),1,.22)
    # ---------- mundo ----------
    f='world.npy'
    if not os.path.exists(f): np.save(f,clouds.render(clouds.equirect(1024,512))[...,:3])
    W=np.load(f); W=np.roll(np.minimum(W,6),-256,axis=1); im=bpy.data.images.new('w',1024,512,float_buffer=True); im.colorspace_settings.name='Linear Rec.709' if 'Linear Rec.709' in [e.identifier for e in im.colorspace_settings.bl_rna.properties['name'].enum_items] else im.colorspace_settings.name
    px=np.ones((512,1024,4),np.float32); px[...,:3]=W[::-1]; im.pixels.foreach_set(px.ravel()); im.update()
    wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; n=wd.node_tree; et=n.nodes.new('ShaderNodeTexEnvironment'); et.image=im; mp=n.nodes.new('ShaderNodeMapping'); t2=n.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value=(0,0,-math.pi/2 if False else 0)
    n.links.new(t2.outputs['Generated'],mp.inputs[0]); n.links.new(mp.outputs[0],et.inputs[0]); n.links.new(et.outputs[0],n.nodes['Background'].inputs[0]); n.nodes['Background'].inputs[1].default_value=1.15
    S=clouds.sundir(); l=bpy.data.lights.new('sun','SUN'); l.energy=9; l.color=(1,.66,.38); l.angle=.02; lo=bpy.data.objects.new('sun',l); lo.rotation_euler=Vector(S).to_track_quat('Z','Y').to_euler(); sc.collection.objects.link(lo)
    # ---------- cámara y render ----------
    cam=bpy.data.cameras.new('c'); co_=bpy.data.objects.new('cam',cam); sc.collection.objects.link(co_); sc.camera=co_; cam.clip_end=20000; cam.clip_start=.5; cam.sensor_fit='HORIZONTAL'
    r=sc.render; r.engine='CYCLES'; r.resolution_x=int(v['w']*scale); r.resolution_y=int(v['h']*scale); r.film_transparent=True; r.use_motion_blur=True; r.motion_blur_shutter=.45; r.use_persistent_data=True
    c=sc.cycles; c.samples=samples; c.use_adaptive_sampling=True; c.adaptive_threshold=.03; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.max_bounces=4; c.diffuse_bounces=2; c.glossy_bounces=3; c.sample_clamp_indirect=4
    r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; sc.view_settings.view_transform='Raw' if 'Raw' in [e.identifier for e in sc.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    return dict(sc=sc,ch=ch,root=root,cam=co_,letters=letters,lights=lights,bulbs=bulbs,beacon=lights[-1],lb=lb)
def pose(G,t):
    ch=G['ch']; p,bank,pit=ch.plane(t); PM=Matrix.Translation(Vector(p))@Euler((math.radians(-pit),0,0)).to_matrix().to_4x4()@Euler((0,math.radians(bank),0)).to_matrix().to_4x4()@Matrix.Translation((0,0,-6))
    cp,roll,fov=ch.cam(t); CM=(Matrix.Rotation(math.radians(cp+90),4,'X')@Matrix.Rotation(math.radians(roll),4,'Z'))
    return PM,CM,fov
def apply(G,fr):
    """Claves en fr-1, fr, fr+1 para que el desenfoque de movimiento sea real"""
    sc=G['sc']; ch=G['ch']; v=ch.v
    for o in(G['root'],G['cam'],*[l[0] for l in G['letters']]): o.animation_data_clear()
    for d in(-1,0,1):
        t=max(0,(fr+d)/choreo.FPS); PM,CM,fov=pose(G,t)
        for o,M in((G['root'],PM),(G['cam'],CM)):
            o.rotation_mode='QUATERNION'; o.matrix_world=M
            for ch_ in('location','rotation_quaternion'): o.keyframe_insert(ch_,frame=fr+d)
    t=fr/choreo.FPS; PM,CM,fov=pose(G,t); G['cam'].data.angle=math.radians(fov); e=ch.rel(t)
    tr=choreo.TR; th=t if t<=tr else tr+choreo.TAU*(1-math.exp(-(t-tr)/choreo.TAU)); PMh,CMh,fh=pose(G,th); PMh=np.array(PMh); CMh=np.array(CMh); kf=math.tan(math.radians(fov)/2)/math.tan(math.radians(fh)/2)
    PMn=np.array(PM); CMn=np.array(CM); D=30.; W=2*D*math.tan(math.radians(fov)/2); asp=v['h']/v['w']
    for ob,wp,fl in G['letters']:
        A=(PMn[:3,:3]@wp.T).T+PMn[:3,3]; Ab=(PMh[:3,:3]@wp.T).T+PMh[:3,3]
        if t<=tr: P=wp; ob.parent=G['root']; ob.matrix_parent_inverse=Matrix.Identity(4)
        else:
            Ac=(Ab-CMh[:3,3])@CMh[:3,:3]*np.array([kf,kf,1])  # espacio de cámara: quedan flotando donde estaban y el avión sigue
            B=np.stack([fl[:,0]*v['logo']*W, fl[:,1]*v['logo']*W+v['logo_y']*W*asp, np.full(len(fl),-D)],1)
            # se interpola en pantalla, y la profundidad en log: sin saltos de tamaño
            za,zb=-Ac[:,2],-B[:,2]; z=np.exp(np.log(np.maximum(za,1))*(1-e)+np.log(zb)*e); s=(Ac[:,:2]/za[:,None])*(1-e)+(B[:,:2]/zb[:,None])*e
            P=np.concatenate([s*z[:,None],-z[:,None]],1); ob.parent=G['cam']; ob.matrix_parent_inverse=Matrix.Identity(4)
        ob.matrix_basis=Matrix.Identity(4); ob.data.vertices.foreach_set('co',P.astype(np.float32).ravel()); ob.data.update()
    G['lb'].inputs['Emission Strength'].default_value=.10+1.35*e; g=.86*(1-e); G['lb'].inputs['Base Color'].default_value=(g,g,g,1)
    k=float(1-choreo.smooth(2.0,3.1,t))
    for (s,b),o in zip(G['lights'][:3],G['bulbs']): s.default_value=b*.55*k; o.hide_render=k<.012
    G['beacon'][0].default_value=160*math.exp(-(((t+.35)%1.0)/.07)**2)+2
    sc.frame_set(fr)
def main():
    var,out,frames,samples,scale=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),float(sys.argv[5])
    a=frames.split(':'); fr=range(int(a[0]),int(a[1]),int(a[2]) if len(a)>2 else 1) if len(a)>1 else [int(x) for x in frames.split(',')]
    os.makedirs(out,exist_ok=True); G=build(var,samples,scale)
    import time
    for f in fr:
        p=f'{out}/p{f:04d}.exr'
        if os.path.exists(p): continue
        t0=time.time(); apply(G,f); G['sc'].render.filepath=os.path.abspath(p); bpy.ops.render.render(write_still=True); print('FRAME',f,round(time.time()-t0,1),flush=True)
main()
