"""Mar de nubes volumétrico: raymarching con dispersión múltiple aproximada. Unidades: metros. x derecha, y adelante, z arriba."""
import numpy as np, math, os
from numba import njit, prange
HERE=os.path.dirname(os.path.abspath(__file__))
N=128
def _perlin(n,freq,seed):
    r=np.random.default_rng(seed); g=r.normal(size=(freq,freq,freq,3)); g/=np.linalg.norm(g,axis=-1,keepdims=True)
    c=np.arange(n)*freq/n; i=c.astype(int); f=c-i; X,Y,Z=np.meshgrid(i,i,i,indexing='ij'); fx,fy,fz=np.meshgrid(f,f,f,indexing='ij')
    s=lambda t:t*t*t*(t*(t*6-15)+10); out=0
    for a in (0,1):
        for b in (0,1):
            for d in (0,1):
                G=g[(X+a)%freq,(Y+b)%freq,(Z+d)%freq]
                dot=G[...,0]*(fx-a)+G[...,1]*(fy-b)+G[...,2]*(fz-d)
                w=(s(fx) if a else 1-s(fx))*(s(fy) if b else 1-s(fy))*(s(fz) if d else 1-s(fz)); out=out+dot*w
    return out
def _worley(n,freq,seed):
    from scipy.spatial import cKDTree
    r=np.random.default_rng(seed); G=np.stack(np.meshgrid(*[np.arange(freq)]*3,indexing='ij'),-1).reshape(-1,3); p=(G+r.random(G.shape))/freq
    P=np.concatenate([p+np.array(o) for o in np.ndindex(3,3,3)])-1; P=P[np.all((P>-.35)&(P<1.35),axis=1)]
    c=np.arange(n)/n; Q=np.stack(np.meshgrid(c,c,c,indexing='ij'),-1).reshape(-1,3)
    d,_=cKDTree(P).query(Q,workers=-1); return 1-np.clip(d*freq,0,1).reshape(n,n,n)
def noise():
    f=HERE+'/noise.npy'
    if os.path.exists(f): return np.load(f)
    pn=sum(_perlin(N,4*2**k,k)*.5**k for k in range(4)); pn=(pn-pn.min())/(pn.max()-pn.min())
    w=.625*_worley(N,4,11)+.25*_worley(N,8,12)+.125*_worley(N,16,13); w=(w-w.min())/(w.max()-w.min())
    wd=.6*_worley(N,8,21)+.28*_worley(N,16,22)+.12*_worley(N,32,23); wd=(wd-wd.min())/(wd.max()-wd.min())
    a=np.stack([pn,w,wd],-1).astype(np.float32); np.save(f,a); return a
@njit(fastmath=True,inline='always')
def samp(T,x,y,z,c):
    x*=N;y*=N;z*=N; i=math.floor(x);j=math.floor(y);k=math.floor(z); fx=x-i;fy=y-j;fz=z-k
    i0=int(i)&127;j0=int(j)&127;k0=int(k)&127;i1=(i0+1)&127;j1=(j0+1)&127;k1=(k0+1)&127
    a=T[i0,j0,k0,c]*(1-fz)+T[i0,j0,k1,c]*fz; b=T[i0,j1,k0,c]*(1-fz)+T[i0,j1,k1,c]*fz
    d=T[i1,j0,k0,c]*(1-fz)+T[i1,j0,k1,c]*fz; e=T[i1,j1,k0,c]*(1-fz)+T[i1,j1,k1,c]*fz
    return (a*(1-fy)+b*fy)*(1-fx)+(d*(1-fy)+e*fy)*fx
ZT=1150.; ZB=-1100.
@njit(fastmath=True,inline='always')
def height(T,x,y):
    # techo del mar de nubes: ondas grandes + bultos; torres lejos y a los costados
    a=samp(T,x/9000.,y/9000.,.13,0); b=samp(T,x/2600.+.3,y/2600.,.61,1); c=samp(T,x/1100.,y/1100.+.2,.37,1)
    h=-560.+ (a-.5)*520.+ (b-.45)*620.+(c-.45)*230.
    t=samp(T,x/15000.+.71,y/15000.+.17,.83,0)
    side=min(1.,max(0.,(abs(x)-900.)/2600.))*min(1.,max(0.,(y-1500.)/3000.))
    h+=min(1250.,max(0.,t-.47)*4000.*side*(.35+b))
    return h
@njit(fastmath=True,inline='always')
def dens(T,x,y,z,lod,df):
    h=height(T,x,y); d=(h-z)
    if d<-140.: return 0.
    p=samp(T,x/1500.,y/1500.,z/1500.,1); 
    s=(d+ (p-.5)*420.)/170.
    if s<=0.: return 0.
    if lod<1:
        e=samp(T,x/420.,y/420.,z/420.,2); e2=samp(T,x/130.,y/130.,z/130.,2)
        er=(1.-e)*.95+(1.-e2)*.34*df+.17*(1.-df)
        s-=er*max(0.,1.-s*.32)
        if s<=0.: return 0.
    return min(1.,s*.75)
@njit(fastmath=True,inline='always')
def hg(c,g): return (1-g*g)/(4*math.pi*(1+g*g-2*g*c)**1.5)
@njit(fastmath=True,inline='always')
def smooth(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a))); return t*t*(3-2*t)
@njit(fastmath=True)
def sky(dx,dy,dz,S,out):
    e=max(0.,dz); mu=dx*S[0]+dy*S[1]+dz*S[2]
    # azul profundo arriba -> celeste -> durazno en el horizonte, mas calido hacia el sol
    t1=math.exp(-e*9.5); t2=math.exp(-e*2.7); t3=1-t2
    s=.5+.5*mu; wm=.30+.70*s*s
    r=.016*t3+.235*(t2-t1)+(.62+.75*wm)*t1; g=.075*t3+.42*(t2-t1)+(.50+.26*wm)*t1; b=.27*t3+.80*(t2-t1)+(.62-.20*wm)*t1
    gl=max(0.,mu)**7*.30+max(0.,mu)**60*.9+max(0.,mu)**900*14.
    out[0]=r+gl*1.0; out[1]=g+gl*.56; out[2]=b+gl*.27
@njit(fastmath=True,inline='always')
def s_(m): return .5+.5*m
@njit(parallel=True,fastmath=True)
def march(T,D,org,S,jit,steps,sigma,far):
    H,W,_=D.shape; out=np.zeros((H,W,4),np.float32)
    sunc=(11.8,6.5,3.2)
    for j in prange(H):
        sk=np.zeros(3); hz=np.zeros(3)
        for i in range(W):
            dx,dy,dz=D[j,i,0],D[j,i,1],D[j,i,2]; sky(dx,dy,dz,S,sk)
            t0=0.;t1=far
            if dz<-1e-5:
                t1=min(far,(ZB-org[2])/dz)
                if org[2]>ZT: t0=(ZT-org[2])/dz
            elif dz>1e-5:
                t1=min(far,(ZT-org[2])/dz)
            mu=dx*S[0]+dy*S[1]+dz*S[2]
            p1=.62*hg(mu,.72)+.38*hg(mu,-.18); p2=.62*hg(mu,.36)+.38*hg(mu,-.09); p3=hg(mu,.12)
            Tr=1.;r=0.;g=0.;b=0.; td=0.;tw=0.
            if dz>.015:
                # cirros altos y muy tenues, estirados por el viento
                u=dx/(dz+.42)*11.;v=dy/(dz+.42)*11.; ca=.88;sa=.47; p=(u*ca+v*sa); q_=(-u*sa+v*ca)
                wv=(samp(T,p*.03,q_*.03,.4,0)-.5)*1.1; n1=samp(T,p*.016,(q_+wv)*.075,.22,0); n2=samp(T,p*.05,(q_+wv)*.33,.7,0); n3=samp(T,p*.16,(q_+wv*1.3)*1.1,.9,0)
                ci=smooth(.50,.86,n1*.62+n2*.30+n3*.16)*smooth(.015,.16,dz)*.27
                sk[0]+=ci*(.92+.35*s_(mu)-sk[0]*.5);sk[1]+=ci*(.80+.12*s_(mu)-sk[1]*.5);sk[2]+=ci*(.86-sk[2]*.5)
            if t1>t0:
                t=t0+jit[j&63,i&63]*18.; miss=0
                while t<t1 and Tr>.012:
                    ds=max(12.,t*.0052)
                    x=org[0]+dx*t;y=org[1]+dy*t;z=org[2]+dz*t
                    h=height(T,x,y)
                    if z-h>260.:
                        t+=max(ds,min((z-h-200.)*.55, 40+t*.03)); continue
                    df=min(1.,1900./(t+1.)); q=dens(T,x,y,z,0,df)
                    if q>0.:
                        # profundidad óptica hacia el sol
                        od=0.;l=22.;st=30.
                        for k in range(6):
                            od+=dens(T,x+S[0]*l,y+S[1]*l,z+S[2]*l,0 if k<3 else 1,df)*st; l+=st*.5; st*=1.75; l+=st*.5
                        od*=sigma
                        ms=math.exp(-od)*p1+.52*math.exp(-od*.34)*p2+.36*math.exp(-od*.105)*p3+.10*math.exp(-od*.03)*p3
                        up=smooth(-520.,150.,z-h+260.)
                        amb=.30+.70*smooth(-420.,60.,z-h)
                        lr=sunc[0]*ms+.155*amb; lg=sunc[1]*ms+.235*amb; lb=sunc[2]*ms+.43*amb
                        ext=q*sigma*ds; a=1-math.exp(-ext); w=Tr*a
                        r+=w*lr;g+=w*lg;b+=w*lb; td+=w*t; tw+=w; Tr*=1-a
                    t+=ds
            if tw>0:
                d=td/tw
                # perspectiva aérea: se funde con la bruma del horizonte
                l=math.sqrt(dx*dx+dy*dy)+1e-9; sky(dx/l,dy/l,0.012,S,hz)
                f=1-math.exp(-(d/21000.)**1.25)
                r=r*(1-f)+hz[0]*f*tw; g=g*(1-f)+hz[1]*f*tw; b=b*(1-f)+hz[2]*f*tw
            if dz<0: Tr*=1.
            out[j,i,0]=r+sk[0]*Tr; out[j,i,1]=g+sk[1]*Tr; out[j,i,2]=b+sk[2]*Tr; out[j,i,3]=1-Tr
    return out
_T=None
def sundir(az=58.,el=9.):
    a,e=math.radians(az),math.radians(el); return np.array([math.sin(a)*math.cos(e),math.cos(a)*math.cos(e),math.sin(e)])
def render(D,org=(0,0,0),S=None,seed=0,sigma=.032,far=60000.):
    global _T
    if _T is None: _T=noise()
    j=np.random.default_rng(seed).random((64,64)); return march(_T,D.astype(np.float64),np.array(org,float),sundir() if S is None else S,j,0,sigma,far)
def persp(w,h,hfov,pitch,yaw=0.,roll=0.):
    f=.5*w/math.tan(math.radians(hfov)/2); X,Y=np.meshgrid(np.arange(w)+.5-w/2,h/2-np.arange(h)-.5)
    d=np.stack([X/f,np.ones_like(X),Y/f],-1); d/=np.linalg.norm(d,axis=-1,keepdims=True)
    p=math.radians(pitch); y=math.radians(yaw)
    Rx=np.array([[1,0,0],[0,math.cos(p),-math.sin(p)],[0,math.sin(p),math.cos(p)]]); Rz=np.array([[math.cos(y),math.sin(y),0],[-math.sin(y),math.cos(y),0],[0,0,1]])
    return d@(Rz@Rx).T
def equirect(w,h):
    a=(np.arange(w)+.5)/w*2*math.pi-math.pi; e=math.pi/2-(np.arange(h)+.5)/h*math.pi; A,E=np.meshgrid(a,e)
    return np.stack([np.sin(A)*np.cos(E),np.cos(A)*np.cos(E),np.sin(E)],-1)
def tone(x,exp=1.):
    x=np.maximum(x*exp,0)
    m=np.array([[.59719,.35458,.04823],[.076,.90834,.01566],[.0284,.13383,.83777]]); n=np.array([[1.60475,-.53108,-.07367],[-.10208,1.10813,-.00605],[-.00327,-.07276,1.07602]])
    v=x@m.T; v=(v*(v+.0245786)-.000090537)/(v*(.983729*v+.4329510)+.238081); v=np.clip(v@n.T,0,1)
    return np.where(v<=.0031308,v*12.92,1.055*v**(1/2.4)-.055)
if __name__=='__main__':
    from PIL import Image
    ims=[tone(render(persp(800,450,h,p))[...,:3],1.1) for h,p in ((40,2),(66,8),(66,48))]
    Image.fromarray((np.concatenate(ims)*255).astype(np.uint8)).save('cl.png')
