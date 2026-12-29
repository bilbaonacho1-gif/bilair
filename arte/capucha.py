"""Baja las estampas que la imagen de la tienda muestra encima de la capucha (Metrópolis, Hostia y Valencia).
Los cinco buzos son la misma foto: comparándolos se reconstruye el buzo liso y se separa cada estampa, que se
apoya completa debajo de la capucha, sin cambiarle nada más que el tamaño. Escribe arte/buzos/, que catalogo.py
y recortes.py usan en lugar de la imagen original.  uso: capucha.py carpeta_de_trabajo   (la de bajar.py)"""
import os,sys
import cv2,numpy as np
S=sys.argv[1].rstrip('/')+'/'; O=os.path.dirname(os.path.abspath(__file__))+'/buzos/'; os.makedirs(O,exist_ok=True)
N=dict(mn='buzo-metropolis-negro-je3cv',mr='buzo-metropolis-rojo-0ib0i',va='buzo-valencia-negro-7536h',hn='buzo-hostia-negro-69h3k',hr='buzo-hostia-rojo-mm3s7')
I={k:cv2.imread(f'{S}simg/{v}__0.webp').astype(np.float32) for k,v in N.items()}

# --- 1. alinear los cinco
def masc(a):
    m=(a.min(-1)<235).astype(np.uint8); n,l,st,_=cv2.connectedComponentsWithStats(m); k=1+np.argmax(st[1:,4]); m=(l==k).astype(np.uint8)
    return cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
M={k:masc(a) for k,a in I.items()}
def caja(m): ys,xs=np.where(m); return xs.min(),ys.min(),xs.max(),ys.max()
W,H=1400,1300 # lienzo comun, buzo de ~1240 de ancho
A={}
for k in I:
    x0,y0,x1,y1=caja(M[k]); s=1240/(x1-x0); print(k,(x0,y0,x1,y1),'alto/ancho',round((y1-y0)/(x1-x0),4))
    A[k]=np.float32([[s,0,80-s*x0],[0,s,50-s*y0]])
ref='va'; mr=cv2.warpAffine(M[ref].astype(np.float32),A[ref],(W,H),flags=cv2.INTER_CUBIC)
for k in I:
    if k==ref: continue
    m=cv2.warpAffine(M[k].astype(np.float32),A[k],(W,H),flags=cv2.INTER_CUBIC)
    w=np.eye(2,3,dtype=np.float32); cc,w=cv2.findTransformECC(cv2.GaussianBlur(mr,(0,0),2),cv2.GaussianBlur(m,(0,0),2),w,cv2.MOTION_AFFINE,(3,120,1e-6),None,5)
    T=np.linalg.inv(np.vstack([w,[0,0,1]]))@np.vstack([A[k],[0,0,1]]); A[k]=T[:2].astype(np.float32); print(k,'ecc',round(cc,5))
P={k:cv2.warpAffine(I[k],A[k],(W,H),flags=cv2.INTER_CUBIC,borderValue=(255,255,255)) for k in I}

# --- 2. el buzo liso, negro y rojo
P={k:v.clip(0,255).astype(np.uint8).astype(np.float32) for k,v in P.items()}
H,W=P['va'].shape[:2]; rng=np.random.default_rng(3)
gauss=lambda a,s: cv2.GaussianBlur(a,(0,0),s)
def suave(a,m,s): # desenfoque solo con los pixeles validos
    m=m.astype(np.float32); return gauss(a*m[...,None],s)/(gauss(m,s)[...,None]+1e-4)
def silueta(a): # rellena los blancos de la estampa: solo cuenta el fondo conectado al borde
    m=(a.min(-1)>=235).astype(np.uint8); n,l=cv2.connectedComponents(m,connectivity=4); return l!=l[0,0]
dentro=cv2.erode(np.all([silueta(P[k]) for k in P],0).astype(np.uint8),np.ones((3,3),np.uint8),iterations=2)>0
# --- negro liso
neg=np.stack([P[k] for k in('mn','va','hn')]); gr=neg.mean(-1); cr=neg.max(-1)-neg.min(-1)
E=np.full((H,W,3),32.,np.float32)
for it in range(4):
    val=[]
    for k in range(3):
        d=neg[k]-E; ok=(d.max(-1)<(16 if it==0 else 11))&(d.min(-1)>-34)&(cr[k]<(16 if it==0 else 12))&dentro
        ok[130:1000,330:1080]&=(gr[k]<60)[130:1000,330:1080]&(cr[k]<9)[130:1000,330:1080]
        val.append(cv2.erode(ok.astype(np.uint8),np.ones((5,5) if it else (3,3),np.uint8))>0)
    V=np.stack(val); n=V.sum(0); med=(neg*V[...,None]).sum(0)/np.maximum(n,1)[...,None]; E=suave(med,n>0,9)
print('negro sin dato %',round(100*((n==0)&dentro).sum()/dentro.sum(),2))
hue=n==0; bn=np.where(hue[...,None],E,med)
def grano(base,ref_ok,hueco): # al relleno se le devuelve la textura de la tela, tomada de una zona lisa
    det=base-gauss(base,3); par=det[620:960,230:330]; par=np.vstack([par,par[::-1]]); t=np.tile(np.hstack([par,par[:,::-1]]),(3,8,1))[:H,:W]
    a=gauss(hueco.astype(np.float32),1)[...,None]; return base+t*a
zona=dentro&hue
# la tela es gris pareja: fuera el color que haya quedado de una estampa
cg=bn.mean(-1,keepdims=True); ref_=suave(bn-cg,dentro&~cv2.dilate(hue.astype(np.uint8),np.ones((25,25),np.uint8)).astype(bool),60)
centro=np.zeros((H,W),np.float32); centro[140:1000,350:1070]=1; centro=gauss(centro,8)[...,None]
lum=cg.copy(); L0=suave(cg.repeat(3,2),dentro&~cv2.dilate(hue.astype(np.uint8),np.ones((13,13),np.uint8)).astype(bool),28)[...,:1]
alto=np.clip((gauss(cg[...,0],5)-gauss(L0[...,0],5)-2)/2,0,1)[...,None]; torso=(np.mgrid[0:H,0:W][0]>420)[...,None]; lum=np.where(torso,lum*(1-alto)+(L0+cg-gauss(cg[...,0],5)[...,None])*alto,lum)
bn=bn*(1-centro)+(lum+ref_)*centro
bn[235:305,694:716]=bn[235:305,664:686]; bn=np.where(dentro[...,None],bn,P['va']); bn=grano(bn,None,zona)
bn=np.where(dentro[...,None],bn,P['va'])
# --- borde de la capucha: se sigue la linea donde se ve y se completa donde la tapaba una estampa
gg=bn.mean(-1); hp=gg-gauss(gg,8); pts=[]
def curva0(x): # guia a ojo: de los hombros a la punta
    u=(x-705)/305; return 384-165*np.abs(u)**1.55
for x in range(415,1000):
    y0=int(curva0(x)); fr=hp[y0-26:y0+27,x-1:x+2].mean(1)
    if hue[y0-26:y0+27,x].mean()<.35: k=fr.argmin(); pts.append((x,y0-26+k,-fr[k]))
pts=np.array(pts); q=pts[pts[:,2]>np.percentile(pts[:,2],35)]
for _ in range(6):
    c=np.polyfit((q[:,0]-705)/300,q[:,1],6); e=np.abs(np.polyval(c,(q[:,0]-705)/300)-q[:,1]); q=q[e<max(2.5,2*np.median(e))]
curva=lambda x: np.polyval(c,(x-705)/300)
print('puntos de la linea',len(q),'desvio',round(float(e.mean()),2),'punta',round(float(curva(705)),1))
off=np.arange(-22,23); perf=[]
for x,_,_ in q:
    col=cv2.remap(gg.astype(np.float32),np.full((45,1),x,np.float32),(curva(x)+off)[:,None].astype(np.float32),1)[:,0]; perf.append(col)
perf=np.median(np.array(perf),0); print('perfil',perf[::4].round(1))
X0,X1=int(q[:,0].min()),int(q[:,0].max()); xs=np.arange(X0,X1+1); yy,xx=np.mgrid[0:H,X0:X1+1]; d=yy-curva(xs)[None]
capu=np.zeros((H,W),bool); capu[:,X0:X1+1]=(d<0)&(yy>110)
val=np.interp(d,off,perf); w=np.clip((22-np.abs(d))/8,0,1); falta_=gauss(cv2.dilate(hue.astype(np.uint8),np.ones((9,9),np.uint8)).astype(np.float32),2)[:,X0:X1+1]
w=w*np.clip(falta_*1.6,0,1); det=(bn-gauss(bn,3))[:,X0:X1+1]; tinte=np.array([1,1,1.]); bn[:,X0:X1+1]=bn[:,X0:X1+1]*(1-w[...,None])+(val[...,None]*tinte+det*.8)*w[...,None]
# --- rojo liso: donde hay estampa se deduce del negro (misma foto, otro color)
g=bn.mean(-1); roj=np.stack([P['mr'],P['hr']]); lisa=dentro&(cv2.dilate(((np.abs(roj[0]-roj[1]).max(-1)>14)).astype(np.uint8),np.ones((9,9),np.uint8))==0)
lisa[210:1000,330:1080]=False
X=np.stack([np.ones_like(g),g,g*g],-1); cc_=np.linalg.lstsq(X[lisa],roj.mean(0)[lisa],rcond=None)[0]; est=(X@cc_).astype(np.float32)
dif=suave(roj.mean(0)-est,lisa,40); est=est+dif*0.8
vr=[]
for k in range(2):
    ok=(np.abs(roj[k]-est).max(-1)<22)&dentro; vr.append(cv2.erode(ok.astype(np.uint8),np.ones((7,7),np.uint8))>0)
V=np.stack(vr); n=V.sum(0); pes=gauss((n>0).astype(np.float32),1.5)[...,None]; med=(roj*V[...,None]).sum(0)/np.maximum(n,1)[...,None]
br=np.where((n>0)[...,None],med*pes+est*(1-pes),est); br=np.where(dentro[...,None],br,P['mr'])
print('rojo error en tela',round(float(np.abs(est-roj.mean(0))[lisa].mean()),2))

# --- 3. la estampa, debajo de la capucha
cv=c
PUNTA,PIE,CX=398,968,705 # punta de la capucha, donde termina la estampa, centro de la espalda
for k,nom in N.items():
    Q=P[k]; B=br if k[1]=='r' else bn
    D=Q-B; f=np.abs(D).max(-1); m=(f>(20 if k[1]=='r' else 15)); m[:, :385]=False; m[:,1025:]=False; m[:110]=False; m[1000:]=False
    yy,xx=np.mgrid[0:H,0:W]; linea=np.abs(yy-np.polyval(cv,(xx-705)/300))<7; m&=~(linea&(f<45))
    borde=(np.abs(yy-np.polyval(cv,(xx-705)/300))<np.where(np.abs(xx-705)>190,60,14))|(xx<440)|(xx>970)
    fuerte=cv2.dilate((f>(105 if k[1]=='r' else 80)).astype(np.uint8),np.ones((5,5),np.uint8))>0; m&=~borde|fuerte
    m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((2,2),np.uint8)); n,l,st,_=cv2.connectedComponentsWithStats(m,connectivity=8)
    m=np.isin(l,1+np.where(st[1:,4]>=(9 if k[1]=='r' else 12))[0]); pic=np.zeros(n); np.maximum.at(pic,l.ravel(),f.ravel()); m&=(pic>(48 if k[1]=='r' else 20))[l]; ys,xs=np.where(m); y0,y1=np.percentile(ys,[.02,99.98]); x0,x1=np.percentile(xs,[.02,99.98])
    a=np.clip(cv2.GaussianBlur(cv2.dilate(m.astype(np.uint8),np.ones((3,3),np.uint8)).astype(np.float32),(0,0),.8)*1.15,0,1)
    s=min((PIE-PUNTA)/(y1-y0),.84); cx=(x0+x1)/2; print(nom,'estampa',round(x1-x0),round(y1-y0),'escala',round(s,3))
    T=np.float32([[s,0,CX-s*cx],[0,s,PUNTA-s*y0]])
    # se achica con promedio de area: primero escala, despues ubica
    q=D*a[...,None]; q=cv2.GaussianBlur(q,(0,0),max(.01,.35/s)); q=cv2.warpAffine(q,T,(W,H),flags=cv2.INTER_CUBIC)
    R=(B+q).clip(0,255); R=np.where(dentro[...,None],R,Q)
    F=cv2.warpAffine(R.astype(np.float32),A[k],(1000,1500),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,255,255)).clip(0,255).astype(np.uint8)
    cv2.imwrite(f'{O}{nom}.webp',F,[cv2.IMWRITE_WEBP_QUALITY,93])
