"""Bancos de nubes que unen las secciones: noche.webp (se apagan hacia abajo) y dia.webp (se encienden).
Abajo quedan transparentes para fundirse con el color de la sección. uso: bancos.py carpeta_con_los_png"""
import os,sys
import numpy as np
from PIL import Image
S=sys.argv[1].rstrip('/')+'/'; O=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/public/cielo/'
def capa(n,ancho=2000):
    a=Image.open(S+n+'.png').convert('RGBA'); a=a.resize((ancho,a.height*ancho//a.width),Image.LANCZOS)
    a=np.asarray(a).astype(np.float32); return a[...,:3],a[...,3]/255
def paso(a,b,y): y=np.clip((y-a)/(b-a),0,1); return y*y*(3-2*y)
def rampa(l,puntos):
    x=[p for p,_ in puntos]; return np.stack([np.interp(l,x,[c[k] for _,c in puntos]) for k in range(3)],-1)
def guardar(n,c,al): Image.fromarray(np.concatenate([c,al[...,None]*255],-1).clip(0,255).astype(np.uint8),'RGBA').save(O+n+'.webp',quality=78,alpha_quality=88,method=6)
negro=np.array([11,6,5.])
c,al=capa('frente'); al=np.clip((al-.08)/.92,0,1)**1.15 # sin la niebla de fondo, que dejaba un borde recto
h=al.shape[0]; y=np.linspace(0,1,h)[:,None]; l=(c@[.5,.42,.08])/150
r=rampa(l,[(0,(22,7,5)),(.35,(70,14,6)),(.7,(150,34,6)),(1.1,(232,84,16))]); k=paso(.3,.95,y)[...,None]
guardar('noche',r*(1-k)+negro*k,al*(1-paso(.8,1,y)))
# el amanecer va de brasa (arriba, lejos) a naranja pleno (abajo, cerca)
brasa=[(0,(26,7,5)),(.4,(84,18,5)),(.8,(168,44,6)),(1.2,(255,120,40))]
pleno=[(0,(120,26,4)),(.35,(190,46,4)),(.75,(255,85,0)),(1.2,(255,168,84))]
for n,ancho,a,b,f in(('dia',2000,.12,.62,.9),('dia-lejos',1400,.4,1.1,.7)):
    c,al=capa('nubes',ancho); al=np.clip((al-.04)/.96,0,1); h=al.shape[0]; y=np.linspace(0,1,h)[:,None]; l=(c@[.5,.42,.08])/150
    m=paso(a,b,y)[...,None]; r=rampa(l,brasa)*(1-m)+rampa(l,pleno)*m; k=paso(.5,.95,y)[...,None]*f
    guardar(n,r*(1-k)+np.array([255,85,0.])*k,al*(1-paso(.7,1,y)))
