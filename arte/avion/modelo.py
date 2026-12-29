"""Limpia el A319 y separa los materiales por posición. uso: modelo.py plano.glb salida.glb"""
import sys,numpy as np,trimesh
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals
s=trimesh.load(sys.argv[1]); O={}
for n in s.graph.nodes_geometry:
    T,g=s.graph[n]; m=s.geometry[g].copy(); m.apply_transform(T); m=trimesh.Trimesh(m.vertices,m.faces,process=False); m.merge_vertices(merge_tex=True,merge_norm=True,digits_vertex=3); O[n]=m
del O['Object_4']  # tren de aterrizaje
def sacar(m,f):
    c=m.split(only_watertight=False); return trimesh.util.concatenate([x for x in c if not f(*x.bounds)])
O['Object_5']=sacar(O['Object_5'],lambda a,b:b[2]>14 and b[1]<5.6)  # rueda de nariz
for n in('Object_12','Object_19'): O[n]=sacar(O[n],lambda a,b:min(abs(a[0]),abs(b[0]))>14 and max(abs(a[0]),abs(b[0]))<31.8 and b[0]-a[0]<2)
P={k:[] for k in('pintura','punta','labio','aspas','vidrio')}
def poner(m,mask,k):
    if mask.any(): P[k].append(m.submesh([np.where(mask)[0]],append=True))
for n,m in O.items():
    c=m.triangles_center
    if n=='Object_6': poner(m,c[:,0]<99,'vidrio'); continue
    if n=='Object_14':
        f=c[:,2].max(); v=c[c[:,2]>f-1]; cx=abs(v[:,0]).mean(); cy=(v[:,1].min()+v[:,1].max())/2; r=np.hypot(abs(c[:,0])-cx,c[:,1]-cy); R=np.hypot(abs(v[:,0])-cx,v[:,1]-cy).max()
        a=(r<R*.86)&(c[:,2]>f-4); l=(c[:,2]>f-.62)&~a; poner(m,a,'aspas'); poner(m,l,'labio'); poner(m,~a&~l,'pintura'); continue
    t=abs(c[:,0])>31.55; poner(m,t,'punta'); poner(m,~t,'pintura')
M=dict(pintura=((.012,.010,.010),.3,.0),punta=((1,.09,.0),.4,0),labio=((.62,.6,.58),.2,1),aspas=((.05,.045,.045),.35,1),vidrio=((.01,.01,.012),.05,0))
E=trimesh.Scene()
for k,L in P.items():
    m=trimesh.util.concatenate(L); m.merge_vertices(digits_vertex=3); m=trimesh.graph.smooth_shade(m,angle=np.radians(38)); vn=m.vertex_normals
    c,ro,me=M[k]; m=trimesh.Trimesh(m.vertices,m.faces,vertex_normals=vn,process=False,visual=TextureVisuals(material=PBRMaterial(name=k,baseColorFactor=[*c,1.],roughnessFactor=ro,metallicFactor=me,doubleSided=True))); E.add_geometry(m,node_name=k,geom_name=k); print(k,len(m.faces),m.bounds.round(1).tolist())
E.export(sys.argv[2],include_normals=True)
