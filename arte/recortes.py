"""Recorta las prendas del carrusel (fondo blanco -> transparente) y escribe public/carrusel/ y src/carrusel.json.
uso: recortes.py carpeta_de_trabajo   (la de bajar.py). El orden de L es el orden en el carrusel."""
import json,os,sys
import cv2,numpy as np
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1].rstrip('/')+'/'; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
def cut(a,thr=247):
    a=a.astype(np.uint8); H,W=a.shape[:2]; m=(a.min(-1)>=thr).astype(np.uint8)
    pad=cv2.copyMakeBorder(m,1,1,1,1,cv2.BORDER_CONSTANT,value=1); n,l=cv2.connectedComponents(pad,connectivity=4); bg=(l==l[0,0])[1:-1,1:-1]
    fg=(~bg).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(fg); k=1+np.argmax(st[1:,4]); fg=(l==k).astype(np.uint8)
    fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,np.ones((5,5),np.uint8)); fg=cv2.morphologyEx(fg,cv2.MORPH_CLOSE,np.ones((7,7),np.uint8))
    core=cv2.erode(fg,cv2.getStructuringElement(2,(7,7))); al=cv2.GaussianBlur(cv2.erode(fg,cv2.getStructuringElement(2,(3,3))).astype(np.float32),(0,0),1.0)
    # color del borde tomado del interior, para que no quede halo blanco
    _,lab=cv2.distanceTransformWithLabels(1-core,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL); ys,xs=np.where(core); idx=np.zeros(lab.max()+1,int); idx[lab[ys,xs]]=ys*W+xs
    near=a.reshape(-1,3)[idx[lab]]; rgb=np.where(core[...,None]>0,a,near); rgb=np.where((core[...,None]==0),cv2.GaussianBlur(rgb.astype(np.uint8),(0,0),1.2),rgb)
    return np.dstack([rgb,(al*255)]).astype(np.uint8)
def go(n):
    a=np.array(Image.open(next(filter(os.path.exists,(f'{R}arte/buzos/{n}.webp',f'{S}simg/{n}__0.webp')))).convert('RGB')); c=cut(np.pad(a,((12,12),(12,12),(0,0)),constant_values=255))
    ys,xs=np.where(c[...,3]>8); im=Image.fromarray(c[ys.min()-2:ys.max()+3,xs.min()-2:xs.max()+3],'RGBA'); im.thumbnail((620,620),3)
    im.save(f'{R}public/carrusel/{n.lower()}.webp',quality=82,alpha_quality=92,method=6); return n.lower(),im.width,im.height
L='''buzo-frambueza-407xd remera-fernet-ynyos buzo-escudo-nzf9q remera-fitito-nrely remera-tierra-sagrada-beige-c7erc buzo-escudo-qby9h remera-frambuesa-negra-cheg4 buzo-mate-1fgqe la-mano-de-dios-a9ax0 remera-tomalo-con-soda-wukle buzo-fernet-im6zu buzo-hostia-rojo-mm3s7 remera-churro-beige-rqxu3 buzo-metropolis-negro-je3cv buzo-valencia-negro-7536h remera-stone-33 remera-negra-wanderlust buzo-verde-11 remera-negra-soulset remera-blanca-wanderlust'''.split()
os.makedirs(R+'public/carrusel',exist_ok=True)
N={f.split('__')[0].lower():f.split('__')[0] for f in os.listdir(S+'simg')}
with ThreadPoolExecutor(3) as e: json.dump(list(e.map(go,[N[x] for x in L])),open(R+'src/carrusel.json','w'))
