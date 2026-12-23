import bpy,numpy as np,sys,math; from mathutils import Vector; import body as BD
def weld(d):
    P=d['P'].copy(); m=np.arange(len(P))
    for a,b in d['sew']: m[b]=m[a]
    c=np.zeros_like(P); k=np.zeros(len(P)); np.add.at(c,m,P); np.add.at(k,m,1); P=np.where(k[:,None]>0,c/np.maximum(k,1)[:,None],P); return P,m[d['F']]
if __name__=='__main__':
    import os; snap=os.environ.get('SNAP'); pose=eval(os.environ.get('POSE','None')); f=sys.argv[1]; arm=float(sys.argv[2]); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    def add(P,F,c,x,sub=1,rz=0):
        me=bpy.data.meshes.new('b'); me.from_pydata(P.tolist(),[],F.tolist()); me.shade_smooth(); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o); o.location.x=x; o.rotation_euler.z=rz; o.modifiers.new('s','SUBSURF').render_levels=sub
        m=bpy.data.materials.new('m'); m.use_nodes=True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*c,1); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8; me.materials.append(m); return o
    B,Fb=BD.body(**(pose or dict(arm=arm,leg=-2.2,elbow=14)))
    for i,rz in enumerate((0,-.9,math.pi)):
        add(B,Fb,(.05,.05,.055),-1.+i,1,rz)
        for g,c in zip(f.split(','),((.75,.74,.71),(.12,.13,.16),(.3,.3,.3))): d=dict(np.load(g)); d['P']=np.load(g[:-4]+f'_{snap}.npy').astype(float) if snap else d['P']; P,F=weld(d) if not snap else (d['P'],d['F']); add(P,F,c,-1.+i,1,rz)
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.25,.26,.28,1)
    l=bpy.data.lights.new('a','AREA'); l.energy=160; l.size=1.2; lo=bpy.data.objects.new('a',l); lo.location=(-3.2,-2.2,3); lo.rotation_euler=(Vector((0,0,1.1))-lo.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(lo)
    z=float(sys.argv[4]) if len(sys.argv)>4 else 1.2; cam=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cam); sc.collection.objects.link(c); sc.camera=c; c.location=(0,-7,z+.1); c.rotation_euler=(Vector((0,0,z))-c.location).to_track_quat('-Z','Y').to_euler(); cam.lens=80 if z>1 else 72
    sc.render.engine='CYCLES'; sc.cycles.samples=20; sc.cycles.use_denoising=True; sc.render.resolution_x=1400; sc.render.resolution_y=620 if z>1 else 1000; sc.render.filepath=sys.argv[3]; bpy.ops.render.render(write_still=True)
