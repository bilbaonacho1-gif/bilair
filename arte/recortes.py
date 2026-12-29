"""Recorta las prendas del carrusel (fondo blanco -> transparente) y escribe public/carrusel/ y src/carrusel.json.
uso: recortes.py carpeta_de_trabajo   (la de bajar.py). El orden de L es el orden en el carrusel."""
import json,os,sys
import numpy as np
from PIL import Image
from corte import prenda
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1].rstrip('/')+'/'; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
def go(n):
    a=np.array(Image.open(next(filter(os.path.exists,(f'{R}arte/buzos/{n}.webp',f'{S}simg/{n}__0.webp')))).convert('RGB'))
    im=Image.fromarray(prenda(a),'RGBA'); im.thumbnail((620,620),3)
    im.save(f'{R}public/carrusel/{n.lower()}.webp',quality=82,alpha_quality=92,method=6); return n.lower(),im.width,im.height
L='''buzo-frambueza-407xd remera-fernet-ynyos buzo-escudo-nzf9q remera-fitito-nrely remera-tierra-sagrada-beige-c7erc buzo-escudo-qby9h remera-frambuesa-negra-cheg4 buzo-mate-1fgqe la-mano-de-dios-a9ax0 remera-tomalo-con-soda-wukle buzo-fernet-im6zu buzo-hostia-rojo-mm3s7 remera-churro-beige-rqxu3 buzo-metropolis-negro-je3cv buzo-valencia-negro-7536h remera-stone-33 remera-negra-wanderlust buzo-verde-11 remera-negra-soulset remera-blanca-wanderlust'''.split()
os.makedirs(R+'public/carrusel',exist_ok=True)
N={f.split('__')[0].lower():f.split('__')[0] for f in os.listdir(S+'simg')}
with ThreadPoolExecutor(3) as e: json.dump(list(e.map(go,[N[x] for x in L])),open(R+'src/carrusel.json','w'))
