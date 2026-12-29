"""Atardecer de Bilair: capas separadas (cielo, nubes, frente) teñidas con la rampa naranja de la marca.
uso: atardecer.py capa salida ancho alto hfov pitch z x0 lejos expo [desde: fracción de alto donde empieza la franja]"""
import sys,numpy as np; from PIL import Image; import nubes as n
RAMPA=[(0,'0d0302'),(.10,'2a0903'),(.26,'7a1c04'),(.45,'d63f03'),(.60,'ff5a08'),(.75,'ff8226'),(.88,'ffb35c'),(1,'ffe2b4')]
P=np.array([p for p,_ in RAMPA]); C=np.array([[int(c[i:i+2],16)/255 for i in (0,2,4)] for _,c in RAMPA])
def rampa(l): return np.stack([np.interp(l,P,C[:,i]) for i in range(3)],-1)
def luz(x,e): v=np.maximum(x@np.array([.3,.5,.2]),0)*e; return np.clip(1-np.exp(-v),0,1)**.62
if __name__=='__main__':
    capa,sal=sys.argv[1:3]; W,H=map(int,sys.argv[3:5]); F,p,z,x0,far,ex=map(float,sys.argv[5:11])
    y=int(H*float(sys.argv[11])) if len(sys.argv)>11 else 0; D=n.persp(W,H,F,p)[y:]; H-=y; S=n.sundir(0,6.)
    if capa=='cielo': o=np.dstack([rampa(luz(n.cielo(D,S),ex)),np.ones((H,W))])
    else:
        a=n.render(D,(x0,0,z),S=S,far=far); al=np.clip(a[...,3:],0,1); rgb=a[...,:3]/np.maximum(al,1e-3)
        o=np.concatenate([rampa(luz(rgb,ex)),al],-1)
    o+= (np.random.default_rng(1).random((H,W,1))-.5)/255*np.array([1,1,1,0])
    Image.fromarray((np.clip(o,0,1)*255+.5).astype(np.uint8),'RGBA').save(sal)
