"""Pasa las capas a imágenes para la web: python vcomp.py <carpeta de capas> <destino> <fondo|perchero|giro|prueba>"""
import sys,os,json; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/..']
import OpenEXR,clouds,numpy as np,cv2,math; from PIL import Image
src,dst,what=sys.argv[1:4]; os.makedirs(dst,exist_ok=True); COL=json.load(open(H+'/colores.json')); FB=[1230,470,1844,1530]; CW,CH=2240,2000; HF=2*math.degrees(math.atan(math.tan(math.radians(18))*CW/1600)); NA=48
rd=lambda n:OpenEXR.File(f'{src}/{n}.exr').channels()['RGBA'].pixels.astype(np.float32)
def srgb(h): c=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]); return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def grade(x):
    y=np.clip(clouds.tone(np.maximum(x,0),1.12),0,1); y=y*.62+y*y*(3-2*y)*.38; l=y@np.array([.2126,.7152,.0722]); return np.clip(l[...,None]+(y-l[...,None])*1.12,0,1)
def cut(P,lift=1.22):
    a=np.clip(P[...,3:],0,1); return np.concatenate([grade(P[...,:3]/np.maximum(a,1e-4)*lift),a],-1)
img=lambda f:Image.fromarray((f*255+.5).astype(np.uint8),'RGBA' if f.shape[-1]==4 else 'RGB')
def frame(top,k,c):
    N,B=rd(f'{top}_{k:02d}_n'),rd(f'{top}_{k:02d}_b'); al=srgb(COL[c]['hex'])/.75; L=np.maximum(B[...,:3]-N[...,:3],0); return cut(np.concatenate([N[...,:3]+L*al*(.86+.14*np.clip(al,0,1)),N[...,3:]],-1))
def fondo():
    P=rd('fondo'); f=f'{H}/bgv.npy'
    if not os.path.exists(f): np.save(f,clouds.render(clouds.persp(CW*4//5,CH*4//5,HF,-2.2),seed=1,S=clouds.sundir(58.,9.))[...,:3])
    B=np.maximum(cv2.resize(np.load(f),(CW,CH),interpolation=cv2.INTER_CUBIC),0); x=P[...,:3]+B*(1-np.clip(P[...,3:],0,1)); y=grade(x)+np.random.default_rng(1).normal(size=(CH,CW,1))*.006; return np.clip(y,0,1)
if __name__=='__main__':
    if what=='fondo': img(fondo()).save(dst+'/fondo.webp',quality=86,method=6)
    if what=='perchero':
        J=json.load(open(src+'/perchero.json'))
        for i,j in enumerate(J): img(cut(rd(f'h{i}'))).save(f'{dst}/percha-{i}.webp',quality=86,method=6)
        json.dump(J,open(dst+'/perchero.json','w'))
    if what=='giro':
        FW,FH=FB[2]-FB[0],FB[3]-FB[1]
        for c in COL:
            fr=[(frame(sys.argv[4],k,c)*255+.5).astype(np.uint8) for k in range(NA)]
            for tag,sc_,q in(('',1.,80),('-m',.62,76)):
                w,h=round(FW*sc_),round(FH*sc_)
                for j in range(4):
                    S=np.zeros((h*2,w*6,4),np.uint8)
                    for i in range(12):
                        f=fr[j+4*i]; 
                        if sc_<1: a=f[...,3:].astype(np.float32)/255; p=cv2.resize(np.concatenate([f[...,:3]*a,a*255],-1),(w,h),interpolation=cv2.INTER_AREA); f=np.concatenate([p[...,:3]/np.maximum(p[...,3:]/255,1e-3),p[...,3:]],-1).clip(0,255).astype(np.uint8)
                        S[i//6*h:(i//6+1)*h,i%6*w:(i%6+1)*w]=f
                    Image.fromarray(S,'RGBA').save(f'{dst}/{sys.argv[4]}-{c}-{j}{tag}.webp',quality=q,method=4)
            print(sys.argv[4],c,flush=True)
    if what=='prueba':
        S=img(fondo()).convert('RGBA')
        if os.path.exists(src+'/perchero.json'):
            for i,j in enumerate(json.load(open(src+'/perchero.json'))): S.alpha_composite(img(cut(rd(f'h{i}'))),tuple(j['box'][:2]))
        k,top,c=int(sys.argv[4]),sys.argv[5],sys.argv[6]; S.alpha_composite(img(frame(top,k,c)),tuple(FB[:2])); S.convert('RGB').save(dst+'/prueba.jpg',quality=90)
