import sys,os; from look import *
import comp
res=float(sys.argv[1]); spp=int(sys.argv[2]); out=sys.argv[3]; top=sys.argv[4] if len(sys.argv)>4 else 'hoodie'
W,H=1600,1000; HF=36.; PIT=-2.2; CAM=(-.12,-5.6,1.22)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; world()
negro=srgb('#1a1a1c'); blanco=srgb('#e9e5dc'); piedra=srgb('#a39c8f'); verde=srgb('#35433a'); naranja=srgb('#e8501f'); azul=srgb('#27324a')
# plataforma
st=bsdf('piedra',(.028,.029,.033),.20); nt=st.node_tree; n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=3.2; n.inputs['Detail'].default_value=9; r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.10; r.inputs['To Max'].default_value=.34; nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Roughness'])
bpy.ops.mesh.primitive_cylinder_add(vertices=256,radius=3.3,depth=.14,location=(-.1,.35,-.07)); p=bpy.context.object; p.data.materials.append(st); b=p.modifiers.new('b','BEVEL'); b.width=.012; b.segments=3
bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=.52,depth=.06,location=(.80,-.05,.03)); q=bpy.context.object; q.data.materials.append(bsdf('base',(.018,.018,.02),.35)); b=q.modifiers.new('b','BEVEL'); b.width=.008; b.segments=3
MX=Vector((.80,-.05,.062)); RZ=math.radians(-14)
man=mannequin(bsdf('cuerpo',(.012,.012,.013),.38,Coat_Weight=.35,Coat_Roughness=.18)); objs=[man]
kind='fleece' if top=='hoodie' else 'jersey'
objs.append(garment('pants','pants.npz',fabric('p',srgb('#33363c'),'twill'))); objs.append(garment(top,top+'.npz',fabric('t',{'hoodie':blanco,'tee':naranja}[top],kind)))
for o in objs: o.location=MX; o.rotation_euler.z=RZ
# perchero
steel=bsdf('acero',(.012,.012,.013),.32,Metallic=0.,Coat_Weight=.5); chrome=bsdf('cromo',(.7,.7,.72),.18,Metallic=1.); wood=bsdf('percha',(.010,.010,.011),.4)
def tube(pts,r,mat):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=6; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for a,v in zip(s.points,pts): a.co=(*v,1)
    c.materials.append(mat); c.use_fill_caps=True; return link(bpy.data.objects.new('t',c))
RX0,RX1,RY,RZT=-1.72,.02,.45,1.74
def arc(c,r,a0,a1,n=10): return [(c[0]+r*math.cos(math.radians(a)),RY,c[1]+r*math.sin(math.radians(a))) for a in np.linspace(a0,a1,n)]
tube([(RX0,RY,0)]+arc((RX0+.09,RZT-.09),.09,180,90)+arc((RX1-.09,RZT-.09),.09,90,0)+[(RX1,RY,0)],.0155,steel)
for x in(RX0,RX1): tube([(x,RY-.24,.0155),(x,RY+.24,.0155)],.0155,steel)
hang=[('hoodieH',negro),('teeH',blanco),('teeH',piedra),('hoodieH',verde),('teeH',negro),('teeH',naranja),('hoodieH',piedra),('teeH',azul),('hoodieH',blanco)]
hang=[h for h in hang if os.path.exists(HERE+f'/{h[0]}.npz')]; rng=np.random.default_rng(4)
for i,(k,c) in enumerate(hang):
    knd=k[:-1]; o=garment(knd,k+'.npz',fabric(f'h{i}',c,'jersey' if knd=='tee' else 'fleece'),1); zt=(1.585-.004) if knd=='tee' else C.ZH-.012
    V,F=C.hanger_mesh(zt); h=mk('percha',V,F,wood); hk=tube([(0,-.028,zt-.02),(0,-.028,zt+.055)]+[(0,-.028+.021*math.sin(a)*1.,zt+.078-.021*math.cos(a)) for a in np.linspace(.3,4.4,16)],.0021,chrome)
    x=RX0+.24+(RX1-RX0-.46)*i/(len(hang)-1); a=math.radians(68+rng.uniform(-7,7))
    for ob in (o,h,hk): ob.rotation_euler.z=a; ob.location=Vector((x,RY,RZT+.0155-(zt+.099)))-Vector((math.sin(a)*.028,-math.cos(a)*.028,0))
l=bpy.data.lights.new('fill','AREA'); l.energy=150; l.size=2.6; l.color=(1,.95,.9); o=link(bpy.data.objects.new('fill',l)); o.location=(-3.2,-4.2,3.4); o.rotation_euler=(Vector((.2,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=False
cam=bpy.data.cameras.new('c'); c=link(bpy.data.objects.new('c',cam)); sc.camera=c; c.location=CAM; c.rotation_euler=(math.radians(90+PIT),0,0); cam.angle=math.radians(HF); cam.sensor_fit='HORIZONTAL'
r=sc.render; r.engine='CYCLES'; r.resolution_x=int(W*res); r.resolution_y=int(H*res); r.film_transparent=True; cy=sc.cycles; cy.debug_use_spatial_splits=False; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.02; cy.use_denoising=True; cy.max_bounces=6; cy.sample_clamp_indirect=5
r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; sc.view_settings.view_transform='Raw'; r.filepath=out+'.exr'; import time; t=time.time(); bpy.ops.render.render(write_still=True); print('render',round(time.time()-t))
