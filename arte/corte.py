"""Recorte de una prenda sobre fondo blanco (lo usan recortes.py y catalogo.py)."""
import cv2,numpy as np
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
def prenda(a):
    """Recorta con margen. Las telas casi blancas necesitan un umbral mucho más fino para no comerles el borde."""
    a=np.pad(a,((12,12),(12,12),(0,0)),constant_values=255); c=cut(a); al=c[...,3]>200; g=np.median(a[al].mean(-1))
    if g>232: # quedarse con el corte fino solo si no agarró fondo de más
        d=cut(a,252)
        if (d[...,3]>200).sum()<al.sum()*1.12: c=d
    ys,xs=np.where(c[...,3]>8); return c[ys.min()-2:ys.max()+3,xs.min()-2:xs.max()+3]
def gorra(a):
    """Como prenda(), pero la sombra que la foto trae del piso queda como sombra transparente y no como un borde gris."""
    b=np.pad(a,((12,12),(12,12),(0,0)),constant_values=255); H,W=b.shape[:2]; f=b.astype(np.float32); lum=f.mean(-1); cr=f.max(-1)-f.min(-1)
    c=cut(b); dentro=c[...,3]>128; ys,_=np.where(dentro); tela=np.median(lum[dentro]); color=np.median(cr[dentro]); alto=ys.max()-ys.min(); baja=np.mgrid[0:H,0:W][0]>ys.min()+alto*.5
    clara=tela>170 and color<12 # gris claro o blanca: no hay forma de distinguir la sombra
    libre=cv2.GaussianBlur(f.min(-1),(0,0),1.5)>=min(tela+17,247) if clara else f.min(-1)>=247
    if not clara: libre|=baja&(cr<(10 if tela>170 else 20))&(lum>(150 if tela>95 else 88))
    n,l=cv2.connectedComponents(libre.astype(np.uint8),connectivity=4); fg=(l!=l[0,0]).astype(np.uint8)
    e=lambda k:cv2.getStructuringElement(2,(k,k)); fg=cv2.morphologyEx(fg,cv2.MORPH_CLOSE,e(41 if clara else 1)); fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,e(41 if clara else 11)); fg=cv2.morphologyEx(fg,cv2.MORPH_CLOSE,e(9))
    n,l,st,_=cv2.connectedComponentsWithStats(fg); fg=(l==1+np.argmax(st[1:,4])).astype(np.uint8)
    # lo que no es gorra se pinta de blanco y se recorta de nuevo; la sombra vuelve abajo
    g=np.where(fg[...,None]>0,np.minimum(b,246),255).astype(np.uint8); g=cut(g); al=g[...,3:]/255.
    som=np.clip((250-lum)/255,0,.6)*(dentro&(fg==0)); som=cv2.GaussianBlur(som.astype(np.float32),(0,0),2.5)[...,None]*(0 if clara else 1)
    A=al+som*(1-al); rgb=np.where(A>0,(g[...,:3]*al+np.array([52,18,6])*som*(1-al))/np.maximum(A,1e-4),0); c=np.dstack([rgb,A*255]).round().astype(np.uint8)
    ys,xs=np.where(c[...,3]>8); return c[ys.min()-2:ys.max()+3,xs.min()-2:xs.max()+3]
