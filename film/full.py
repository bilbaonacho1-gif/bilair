import sys,os,cv2,numpy as np,choreo,comp
var=sys.argv[1]; part,parts=int(sys.argv[2]),int(sys.argv[3]); ch=choreo.C(var); d=f'pl_{var}'; o=f'fr_{var}'; os.makedirs(o,exist_ok=True)
N=int(choreo.DUR*30)+1; last=154
for f in range(part,N,parts):
    q=f'{o}/{f:04d}.png'
    if os.path.exists(q): continue
    p=f'{d}/p{min(f,last):04d}.exr'
    im=comp.comp(var,f,p,comp.bg(ch,f,ch.v['w'],ch.v['h'],.8)); cv2.imwrite(q,(im[...,::-1]*255+.5).astype(np.uint8)); print(f,flush=True)
