import os; os.environ['OPENCV_IO_ENABLE_OPENEXR']='1'
import OpenEXR, cv2, numpy as np, math, sys, clouds, choreo
from choreo import FPS
def rd(p): return OpenEXR.File(p).channels()['RGBA'].pixels.astype(np.float32)
def bg(ch,f,w,h,q):
    t=f/FPS; p,r,fov=ch.cam(t); W,H=int(w*q),int(h*q); org=ch.drift(t)
    a=clouds.render(clouds.persp(W,H,fov,p),org=org,seed=1)
    return cv2.GaussianBlur(a[...,:3],(0,0),.55*q/.8)
def finish(rgb,a_,f,w,h,seed=True):
    x=rgb
    # resplandor de lente en luces fuertes
    L=x.max(-1,keepdims=True); hi=np.minimum(x*np.clip((L-2.2)/2.2,0,1),160)
    k=max(w,h)/1600; stk=float(1-choreo.smooth(1.6,2.8,f/FPS))
    s=cv2.resize(hi,(w//2,h//2),interpolation=cv2.INTER_AREA)
    g=sum(cv2.GaussianBlur(s,(0,0),r*k)*q for r,q in((2.,.30),(7.,.22),(26.,.20),(80.,.13)))
    st=cv2.GaussianBlur(s,(0,0),sigmaX=75*k,sigmaY=.9*k)*np.array([.75,.86,1.1])*.16*stk
    x=x+cv2.resize((g+st).astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR)
    y=clouds.tone(x,1.12)
    y=np.clip(y,0,1); c=y*y*(3-2*y); y=y*.62+c*.38   # contraste
    l=y@np.array([.2126,.7152,.0722]); y=l[...,None]+(y-l[...,None])*1.12
    X,Y=np.meshgrid(np.linspace(-1,1,w),np.linspace(-1,1,h)); y=y*(1-.13*np.clip(X*X*.8+Y*Y*.6-.25,0,1))[...,None]
    n=np.random.default_rng(f).normal(size=(h,w,1))*.009; return np.clip(y+n,0,1)
def comp(var,f,plate,bgimg):
    P=rd(plate); h,w=P.shape[:2]
    B=cv2.resize(bgimg.astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC); a=np.clip(P[...,3:],0,1)
    return finish(P[...,:3]+np.maximum(B,0)*(1-a),a,f,w,h)
if __name__=='__main__':
    var,d,frames,q,out=sys.argv[1],sys.argv[2],[int(x) for x in sys.argv[3].split(',')],float(sys.argv[4]),sys.argv[5]
    ch=choreo.C(var); ims=[]
    for f in frames:
        p=f'{d}/p{f:04d}.exr'; h,w=rd(p).shape[:2]; ims.append(comp(var,f,p,bg(ch,f,w,h,q)))
    n=int(sys.argv[6]) if len(sys.argv)>6 else 2; H,W=ims[0].shape[:2]; R=(len(ims)+n-1)//n; S=np.zeros((R*H,n*W,3))
    for i,m in enumerate(ims): S[i//n*H:(i//n+1)*H,i%n*W:(i%n+1)*W]=m
    cv2.imwrite(out,(S[...,::-1]*255).astype(np.uint8))
