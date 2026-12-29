"""Baja las fichas públicas de www.bilair.com.ar y arma shop/prod.json + simg/ (solo lectura, no toca la tienda).
uso: bajar.py carpeta_de_trabajo [cuántas]"""
import html,json,os,re,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
S=sys.argv[1].rstrip('/')+'/'; N=int(sys.argv[2]) if len(sys.argv)>2 else None
for d in('shop/p','simg'): os.makedirs(S+d,exist_ok=True)
def baja(j): return subprocess.run(['curl','-sfL','--retry','2','-m','60','-o',j[1],j[0]]).returncode
def todas(J):
    with ThreadPoolExecutor(6) as e: mal=[j[0] for j,r in zip(J,e.map(baja,J)) if r]
    if mal: sys.exit(f'no bajaron: {mal[:5]}')
todas([('https://www.bilair.com.ar/sitemap.xml',S+'shop/sitemap.xml')])
U=sorted(set(re.findall(r'https://www\.bilair\.com\.ar/productos/[A-Za-z0-9-]+/',open(S+'shop/sitemap.xml').read())))[:N]
slug=lambda u:u.rstrip('/').split('/')[-1]
todas([(u,f'{S}shop/p/{slug(u)}.html') for u in U])
P=[]
for u in U:
    h=open(f'{S}shop/p/{slug(u)}.html',errors='ignore').read(); v=json.loads(html.unescape(re.search(r'data-variants="([^"]*)"',h)[1]))
    P.append(dict(slug=slug(u),url=u,name=html.unescape(re.search(r'property="og:title" content="([^"]*)"',h)[1]),
      v=[dict(s=x['option0'],p=x['price_number'],cmp=x['compare_at_price_number'],d=x['price_with_payment_discount_short'],a=x['available']) for x in v],
      crumbs=re.findall(r'class="[^"]*crumb[^"]*"[^>]*>\s*([^<]+?)\s*<',h),
      g=list(dict.fromkeys(re.findall(r'//dcdn-us\.mitiendanube\.com/stores/005/956/106/products/[^"\s,]+?-1024-1024\.webp',h)))))
# la galería propia termina donde aparece la portada de otro producto (los relacionados)
de={}
for p in P: de.setdefault(p['g'][0],p['slug'])
for p in P:
    p['own']=[0]
    for k in range(1,len(p['g'])):
        if de.get(p['g'][k],p['slug'])!=p['slug']: break
        p['own'].append(k)
todas([('https:'+p['g'][k],f"{S}simg/{p['slug']}__{k}.webp") for p in P for k in p['own']])
json.dump(P,open(S+'shop/prod.json','w'),ensure_ascii=False,indent=1); print(len(P),'productos')
