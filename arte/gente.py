"""Fotos de «Así se lleva»: public/gente/. uso: gente.py carpeta_de_trabajo
Cada foto es la n-ésima foto de campaña (f0, f1...) de un producto; qué prendas se ven en cada una está en src/gente.ts."""
import json,os,sys
from PIL import Image
from catalogo import S,R,clase
FOTOS=[l.split() for l in open(R+'arte/gente.txt').read().splitlines() if l]
os.makedirs(R+'public/gente',exist_ok=True); P={p['slug'].lower():p for p in json.load(open(S+'shop/prod.json'))}
for id,n in FOTOS:
    p=P[id]; f=[]
    for k in p['own']:
        im=Image.open(f"{S}simg/{p['slug']}__{k}.webp").convert('RGB')
        if clase(im)=='foto': f.append(im)
    im=f[int(n)]; w,h=im.size; t=min(h,round(w*4/3)); y=round((h-t)*.35); im=im.crop((0,y,w,y+t)); im.save(f'{R}public/gente/{id}-{n}.webp',quality=80,method=6); print(id,n,im.size)
