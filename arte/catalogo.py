"""Arma src/catalogo.json y public/prendas/ a partir de las fichas públicas de www.bilair.com.ar.
uso: catalogo.py carpeta_de_trabajo   (ahí tiene que estar shop/prod.json y simg/; ver README)"""
import json,re,sys,os,shutil
import numpy as np
from PIL import Image,ImageFilter
from corte import gorra,prenda
from concurrent.futures import ProcessPoolExecutor
S=sys.argv[1].rstrip('/')+'/'; R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
OUT=R+'public/prendas/'
# del más nuevo al más viejo, en el orden del showroom
ORDEN={'argentina':['fitito','jardin','tierra','soda','frambue','pasion|1810','escudo','oid','mate','fernet'],
 'mundial':['mano-de-dios','elijo','campeon'],
 'espana':['metropolis','sagrada','valencia','hostia','churro'],
 'despegue':['33','wanderlust','soulset','bilair','-11'],
 # en la tienda las gorras y los pantalones no pertenecen a ningún drop
 'accesorios':['pamplona','barcelona','madrid','gorra-b','gorro','gorra-','pantalon']}
FIX={'Pasion':'Pasión','Pantalon':'Pantalón','Metropolis':'Metrópolis','Remera Mundial 1978 - Argentina Campeón':'Remera Mundial 1978 Argentina Campeón'}
def nombre(p):
    s=p['slug'].lower(); n=' '.join(p['name'].split()).replace(' - ',' ')
    n=' '.join(w if '/' in w else w[:1].upper()+w[1:].lower() for w in n.split())
    for a in ('De','Del','Con','Y','In'): n=re.sub(rf'(?<=\s){a}(?=\s)',a.lower(),n)
    for a,b in FIX.items(): n=re.sub(rf'\b{a}\b',b,n)
    m=re.match(r'(remera|buzo)-(\w+)-11$',s)
    if m: n=f"{m[1].capitalize()} Find Your Path {m[2].capitalize()}"
    return n
def drop(p):
    c=(p['crumbs']+['']*4)[3].upper()
    return {'ARGENTINA':'argentina','MUNDIAL':'mundial','ESPAÑA':'espana','EL DESPEGUE':'despegue'}.get(c,'accesorios')
def tipo(p):
    s=p['slug'].lower()
    return 'pantalon' if 'pantalon' in s else 'gorra' if s.startswith('gorr') else 'buzo' if s.startswith('buzo') else 'remera'
def clase(im):
    # mockups: fondo blanco puro. guías de talles: fondo 250. el resto son fotos de campaña
    a=np.asarray(im).astype(int); e=[a[2:14,2:14],a[2:14,-14:-2],a[-14:-2,2:14],a[-14:-2,-14:-2]]; m=[x.mean() for x in e]
    if min(m)>251.5: return 'mockup'
    return 'guia' if all(247<x<253 for x in m[2:]) else 'foto'
def una(p):
    s=p['slug'].lower(); d=OUT+s; os.makedirs(d,exist_ok=True); m=[];f=[]
    for k in p['own']:
        fijo=f"{R}arte/buzos/{p['slug']}.webp" # con la estampa debajo de la capucha (capucha.py)
        im=Image.open(fijo if k==0 and os.path.exists(fijo) else f"{S}simg/{p['slug']}__{k}.webp").convert('RGB'); c=clase(im)
        if c=='guia': continue
        if c=='mockup' and len(m)<2:
            # recortada y con una sombra suave: el color de fondo lo pone la página, así las blancas se ven
            im=Image.fromarray((gorra if s.startswith('gorr') else prenda)(np.asarray(im)),'RGBA')
            q=min(640/im.width,740/im.height); q=min(q,560/im.width if tipo(p)=='gorra' else 9); im=im.resize((round(im.width*q),round(im.height*q)),3)
            x,y=(720-im.width)//2,(900-im.height)//2; t=Image.new('RGBA',(720,900),(70,22,4,0)); al=Image.new('L',(720,900)); al.paste(im.getchannel('A'),(x,y+16))
            t.putalpha(al.filter(ImageFilter.GaussianBlur(17)).point(lambda v:round(v*.34))); capa=Image.new('RGBA',(720,900)); capa.paste(im,(x,y)); im=Image.alpha_composite(t,capa)
            n=f'm{len(m)}.webp'; m.append(n); im.save(f'{d}/{n}',quality=80,alpha_quality=85,method=5)
        elif c=='foto' and len(f)<4:
            im.thumbnail((760,1000),3); n=f'f{len(f)}.webp'; f.append(n); im.save(f'{d}/{n}',quality=74,method=5)
    v=p['v']; D=drop(p); r=next((i for i,x in enumerate(ORDEN[D]) if re.search(x,s)),99)
    return dict(id=s,slug=p['slug'],nombre=nombre(p),drop=D,tipo=tipo(p),precio=v[0]['p'],transf=int(re.sub(r'\D','',v[0]['d'].split(',')[0])),
      antes=v[0]['cmp'],talles=[[x['s'],bool(x['a'])] for x in v if x['s']],stock=any(x['a'] for x in v),m=m,f=f,_r=r)
if __name__=='__main__':
    P=json.load(open(S+'shop/prod.json')); shutil.rmtree(OUT,ignore_errors=True)
    with ProcessPoolExecutor(4) as e: L=list(e.map(una,P))
    dr=list(ORDEN); L.sort(key=lambda p:(dr.index(p['drop']),not p['stock'],p['_r']))
    for p in L: p.pop('_r')
    json.dump(L,open(R+'src/catalogo.json','w'),ensure_ascii=False,separators=(',',':'))
    for p in L: print(p['drop'][:3],p['tipo'][:3],'·' if p['stock'] else 'X',p['nombre'],'|',p['precio'],p['transf'],p['m'],p['f'])
