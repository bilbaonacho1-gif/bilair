"""Pasa las capas del atardecer a webp para la web. uso: capas.py carpeta_con_los_png"""
import os,sys
import numpy as np
from PIL import Image
S=sys.argv[1].rstrip('/')+'/'; O=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/public/cielo/'
os.makedirs(O,exist_ok=True)
# un grano mínimo evita que el degradado se vea en bloques
c=np.asarray(Image.open(S+'cielo.png').convert('RGB')).astype(np.float32); c+=np.random.default_rng(1).normal(size=c.shape[:2])[...,None]*1.6
Image.fromarray(c.round().clip(0,255).astype(np.uint8)).save(O+'cielo.webp',quality=88,method=6)
for n in('nubes','frente'):
    a=np.asarray(Image.open(S+n+'.png')).astype(np.float32); al=a[...,3:]/255; c=a[...,:3]
    if n=='frente':
        # donde la nube es fina el color va a naranja puro: si no, sobre las letras negras se ve gris verdoso
        c=np.array([255,78,6.])*(1-al**2)+c*np.array([1,.94,.8])*al**2; al=np.clip((al-.06)/.94,0,1)**1.15
    Image.fromarray(np.concatenate([c,al*255],-1).clip(0,255).astype(np.uint8),'RGBA').save(O+n+'.webp',quality=80,alpha_quality=90,method=6)
