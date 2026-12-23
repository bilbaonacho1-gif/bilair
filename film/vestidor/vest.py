"""Capas del vestidor: python vest.py <fondo|perchero|giro_tee|giro_hoodie> <carpeta> <muestras> [desde paso]
Lienzo 2240x2000 px con el punto principal en el centro; la imagen de referencia 1600x1000 es su parte central."""
import sys,os,json; from look import *
modo,out,spp=sys.argv[1],sys.argv[2],int(sys.argv[3]); a0,st=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,1); os.makedirs(out,exist_ok=True)
CW,CH=2240,2000; HF=2*math.degrees(math.atan(math.tan(math.radians(18))*CW/1600)); PIT=-2.2; CAM=(-.12,-5.6,1.22); NA=48
COL=json.load(open(HERE+'/colores.json'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene; world()
st_=bsdf('piedra',(.028,.029,.033),.20); nt=st_.node_tree; n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=3.2; n.inputs['Detail'].default_value=9; r=nt.nodes.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.10; r.inputs['To Max'].default_value=.34; nt.links.new(n.outputs[0],r.inputs[0]); nt.links.new(r.outputs[0],nt.nodes['Principled BSDF'].inputs['Roughness'])
bpy.ops.mesh.primitive_cylinder_add(vertices=384,radius=5.2,depth=.14,location=(-.1,-1.55,-.07)); piso=bpy.context.object; piso.data.materials.append(st_); b=piso.modifiers.new('b','BEVEL'); b.width=.012; b.segments=3
bpy.ops.mesh.primitive_cylinder_add(vertices=160,radius=.52,depth=.06,location=(.80,-.05,.03)); base=bpy.context.object; base.data.materials.append(bsdf('base',(.018,.018,.02),.35)); b=base.modifiers.new('b','BEVEL'); b.width=.008; b.segments=3
MX=Vector((.80,-.05,.062)); top=modo[5:] if modo.startswith('giro') else 'hoodie'
eje=link(bpy.data.objects.new('eje',None)); eje.location=MX
man=mannequin(bsdf('cuerpo',(.012,.012,.013),.38,Coat_Weight=.35,Coat_Roughness=.18)); pan=garment('pants','pants.npz',fabric('p',srgb('#33363c'),'twill')); tm=fabric('t',srgb('#8a8680'),'fleece' if top=='hoodie' else 'jersey'); pr=garment(top,top+'.npz',tm)
for o in(man,pan,pr): o.parent=eje
fig=[man,pan,pr]+list(pr.children)
steel=bsdf('acero',(.012,.012,.013),.32,Coat_Weight=.5); chrome=bsdf('cromo',(.7,.7,.72),.18,Metallic=1.); wood=bsdf('percha',(.010,.010,.011),.4)
def tube(pts,r,mat):
    c=bpy.data.curves.new('t','CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=6; s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for a,v in zip(s.points,pts): a.co=(*v,1)
    c.materials.append(mat); c.use_fill_caps=True; return link(bpy.data.objects.new('t',c))
RX0,RX1,RY,RZT=-1.72,.02,.45,1.74
def arc(c,r,a0,a1,n=10): return [(c[0]+r*math.cos(math.radians(a)),RY,c[1]+r*math.sin(math.radians(a))) for a in np.linspace(a0,a1,n)]
rail=[tube([(RX0,RY,0)]+arc((RX0+.09,RZT-.09),.09,180,90)+arc((RX1-.09,RZT-.09),.09,90,0)+[(RX1,RY,0)],.0155,steel)]+[tube([(x,RY-.24,.0155),(x,RY+.24,.0155)],.0155,steel) for x in(RX0,RX1)]
HANG=json.load(open(HERE+'/perchero.json')); rng=np.random.default_rng(4); perchas=[]
if modo!='x':
    for i,(knd,c) in enumerate(HANG):
        o=garment(knd,knd+'H.npz',fabric(f'h{i}',srgb(COL[c]['hex']),'jersey' if knd=='tee' else 'fleece'),1); zt=(1.585-.004) if knd=='tee' else C.ZH-.012
        V,F=C.hanger_mesh(zt); h=mk('percha',V,F,wood); hk=tube([(0,-.028,zt-.02),(0,-.028,zt+.055)]+[(0,-.028+.021*math.sin(a),zt+.078-.021*math.cos(a)) for a in np.linspace(.3,4.4,16)],.0021,chrome)
        x=RX0+.24+(RX1-RX0-.46)*i/(len(HANG)-1); a=math.radians(68+rng.uniform(-7,7))
        for ob in(o,h,hk): ob.rotation_euler.z=a; ob.location=Vector((x,RY,RZT+.0155-(zt+.099)))-Vector((math.sin(a)*.028,-math.cos(a)*.028,0))
        perchas.append([o,h,hk]+list(o.children))
l=bpy.data.lights.new('fill','AREA'); l.energy=150; l.size=2.6; l.color=(1,.95,.9); o=link(bpy.data.objects.new('fill',l)); o.location=(-3.2,-4.2,3.4); o.rotation_euler=(Vector((.2,0,1.1))-o.location).to_track_quat('-Z','Y').to_euler(); o.visible_glossy=False; o.visible_camera=False
cam=bpy.data.cameras.new('c'); c=link(bpy.data.objects.new('c',cam)); sc.camera=c; c.location=CAM; c.rotation_euler=(math.radians(90+PIT),0,0); cam.sensor_fit='HORIZONTAL'; cam.angle=math.radians(HF)
r=sc.render; r.engine='CYCLES'; r.resolution_x=CW; r.resolution_y=CH; r.film_transparent=True; r.use_persistent_data=True; cy=sc.cycles; cy.samples=spp; cy.use_adaptive_sampling=True; cy.adaptive_threshold=.025; cy.use_denoising=True; cy.max_bounces=5; cy.sample_clamp_indirect=5
r.image_settings.file_format='OPEN_EXR'; r.image_settings.color_mode='RGBA'; r.image_settings.color_depth='16'; sc.view_settings.view_transform='Raw'
def box(b): # x0,y0,x1,y1 en píxeles del lienzo, y hacia abajo
    r.use_border=True; r.use_crop_to_border=True; r.border_min_x=b[0]/CW; r.border_max_x=b[2]/CW; r.border_min_y=1-b[3]/CH; r.border_max_y=1-b[1]/CH
def cams(L,v):
    for o in L: o.visible_camera=v
def go(name):
    p=f'{out}/{name}.exr'
    if os.path.exists(p): return
    r.filepath=p; import time; t=time.time(); bpy.ops.render.render(write_still=True); print('OK',name,round(time.time()-t,1),flush=True)
todo=fig+[piso,base]+rail+sum(perchas,[]); cams(todo,False); eje.rotation_euler.z=math.radians(-14)
from bpy_extras.object_utils import world_to_camera_view as w2c
def bbox(L,m=10):
    bpy.context.view_layer.update(); Q=[]
    for o in L:
        me=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); 
        for v in me.bound_box: q=w2c(sc,c,me.matrix_world@Vector(v)); Q.append((q.x*CW,(1-q.y)*CH))
    Q=np.array(Q); a,b=Q.min(0)-m,Q.max(0)+m; return [int(max(0,a[0]))//2*2,int(max(0,a[1]))//2*2,int(min(CW,b[0]))//2*2,int(min(CH,b[1]))//2*2]
FB=[1230,470,1844,1530]
if modo=='fondo': cams([piso,base]+rail,True); go('fondo')
if modo=='perchero':
    J=[]
    for i,L in enumerate(perchas): b=bbox(L); J.append(dict(kind=HANG[i][0],color=HANG[i][1],box=b)); cams(L,True); box(b); go(f'h{i}'); cams(L,False)
    json.dump(J,open(out+'/perchero.json','w'))
if modo.startswith('giro'):
    cams(fig+[base],True); box(FB); bs=tm.node_tree.nodes['Principled BSDF'].inputs['Base Color']; print('caja figura',bbox(fig+[base]),flush=True)
    for k in range(a0,NA,st):
        eje.rotation_euler.z=math.radians(-14-k*360/NA)
        for nm,v in(('n',0.),('b',.75)): bs.default_value=(v,v,v,1); go(f'{top}_{k:02d}_{nm}')
