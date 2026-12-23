"""Maniquí liso a partir del cuerpo base CC0 de MakeHuman. Devuelve vértices en metros (x, y, z arriba; mira hacia -y)."""
import numpy as np, json, os
H=os.path.dirname(os.path.abspath(__file__))
def load():
    V=np.load(H+'/body0.npz')['V']; F=[];g=None
    for l in open(H+'/base.obj'):
        if l[:2]=='g ': g=l.split()[1]
        elif l[:2]=='f ' and g=='body': F.append([int(x.split('/')[0])-1 for x in l.split()[1:]])
    F=np.array(F); sk=json.load(open(H+'/default.mhskel')); W=json.load(open(H+'/weights.mhw'))['weights']; J=sk['joints']; B=sk['bones']
    joint=lambda n:V[J[n]].mean(0)
    kids={}; 
    for b,q in B.items(): kids.setdefault(q['parent'],[]).append(b)
    def sub(b): r=[b]; [r.extend(sub(k)) for k in kids.get(b,[])]; return r
    def wt(bs):
        w=np.zeros(len(V))
        for b in bs:
            for i,x in W.get(b,[]): w[int(i)]+=x
        return np.clip(w,0,1)
    data=dict(V=V)
    for s in 'LR':
        data['wa'+s]=np.clip(wt(sub('upperarm01.'+s))+.45*wt(['shoulder01.'+s])+.12*wt(['clavicle.'+s]),0,1); data['ja'+s]=joint(B['upperarm01.'+s]['head'])
        data['we'+s]=wt(sub('lowerarm01.'+s)); data['je'+s]=joint(B['lowerarm01.'+s]['head'])
        data['wl'+s]=wt(sub('upperleg01.'+s)); data['jl'+s]=joint(B['upperleg01.'+s]['head'])
    head=wt(sub('head')); u=np.unique(F); m=-np.ones(len(V),int); m[u]=np.arange(len(u))
    D={k:(v[u] if len(v)==len(V) else v) for k,v in data.items()}; F=m[F]; hw=head[u]
    # cabeza sin cara y piel lisa
    E=np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,3]],F[:,[3,0]]]); E=np.unique(np.sort(E,1),axis=0); n=len(u); deg=np.bincount(E.ravel(),minlength=n)[:,None]
    def lap(X): S=np.zeros_like(X); np.add.at(S,E[:,0],X[E[:,1]]); np.add.at(S,E[:,1],X[E[:,0]]); return S/deg
    return D,F,hw,lap,E
def rot(P,c,ax,a):
    a=np.asarray(a)[...,None]; ax=np.array(ax,float); q=P-c; return c+q*np.cos(a)+np.cross(ax,q)*np.sin(a)+ax*(q@ax)[:,None]*(1-np.cos(a))
_c=None
def body(arm=0.,elbow=0.,leg=0.,fwd=0.,thin=0.):
    global _c
    if _c is None: _c=load()
    D,F,hw,lap,E=_c; P=D['V'].copy()
    for s,sg in(('L',1),('R',-1)):
        a=np.radians(arm)*D['wa'+s]; e=np.radians(elbow)*D['we'+s]
        P=rot(P,D['je'+s],(.7071,sg*.7071,0),e)
        P=rot(P,D['ja'+s],(0,0,1),-sg*a); P=rot(P,D['ja'+s],(1,0,0),-np.radians(fwd)*D['wa'+s])
        P=rot(P,D['jl'+s],(0,0,1),sg*np.radians(leg)*D['wl'+s])
    y=P[:,1].copy(); k=1.86/ (D['V'][:,1].max()-D['V'][:,1].min()); y0=D['V'][:,1].min()
    X=np.stack([P[:,0],-P[:,2],y-y0],1)*k
    if thin:
        a=X[F]; n=np.cross(a[:,2]-a[:,0],a[:,3]-a[:,1]); N=np.zeros_like(X); [np.add.at(N,F[:,i],n) for i in range(4)]; N/=np.linalg.norm(N,axis=1)[:,None]+1e-12
        for _ in range(3): N=N*.5+lap(N)*.5
        X=X-N*thin
        for _ in range(4): X=X*.5+lap(X)*.5
    return X,F
def headfix(P):
    """La cabeza se reemplaza por un óvalo liso unido al cuello"""
    D,F,hw,lap,E=_c; w=np.clip((hw-.15)/.6,0,1)[:,None]; c=P[hw>.9]; X=P.copy()
    for _ in range(260): X=X*(1-w)+(X*.35+lap(X)*.65)*w
    a,b=c.min(0),c.max(0); q=X[hw>.9]; a2,b2=q.min(0),q.max(0); s=(b-a)/(b2-a2); s=np.array([s[0]*.98,s[1]*.90,s[2]*1.0]); base=np.array([(a+b)[0]/2,(a+b)[1]/2,a[2]]); c2=np.array([(a2+b2)[0]/2,(a2+b2)[1]/2,a2[2]])
    Y=(X-c2)*s+base; X=X*(1-w)+Y*w
    for _ in range(6): X=X*(1-w*.8)+lap(X)*w*.8
    for _ in range(2): X=X*.6+lap(X)*.4
    return X
if __name__=='__main__':
    import bpy,math; from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
    for i,(ar,x) in enumerate(((0,-.75),(34,.55))):
        P,F=body(arm=ar,elbow=-12 if i else 0,leg=0); P=headfix(P); print(P.min(0),P.max(0)); me=bpy.data.meshes.new('b'); me.from_pydata((P+[x,0,0]).tolist(),[],F.tolist()); me.shade_smooth(); o=bpy.data.objects.new('b',me); sc.collection.objects.link(o); o.modifiers.new('s','SUBSURF').render_levels=1
    w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.36,.38,1)
    l=bpy.data.lights.new('a','AREA'); l.energy=90; l.size=1.5; lo=bpy.data.objects.new('a',l); lo.location=(-2,-2.5,2.8); lo.rotation_euler=(Vector((0,0,1))-lo.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(lo)
    cam=bpy.data.cameras.new('c'); c=bpy.data.objects.new('c',cam); sc.collection.objects.link(c); sc.camera=c; c.location=(-1.2,-5,1.25); c.rotation_euler=(Vector((0,0,.95))-c.location).to_track_quat('-Z','Y').to_euler(); cam.lens=62
    sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=1000; sc.render.resolution_y=800; sc.render.filepath=H+'/b.png'; bpy.ops.render.render(write_still=True)
