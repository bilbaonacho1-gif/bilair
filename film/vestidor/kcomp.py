import sys,os; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/..']; os.chdir(H)
import comp,clouds,numpy as np,cv2,re
k=open('key.py').read(); HF=float(re.search(r'HF=([\d.]+)',k)[1]); PIT=float(re.search(r'PIT=([-\d.]+)',k)[1]); out=sys.argv[1]
P=comp.rd(out+'.exr'); h,w=P.shape[:2]; c=f'bg_{w}_{HF}_{PIT}.npy'
if not os.path.exists(c): np.save(c,clouds.render(clouds.persp(w,h,HF,PIT),org=(0,0,0),seed=1,S=clouds.sundir(58.,9.))[...,:3])
im=comp.finish(P[...,:3]+np.maximum(np.load(c),0)*(1-np.clip(P[...,3:],0,1)),None,200,w,h); cv2.imwrite(out,(im[...,::-1]*255).astype(np.uint8))
