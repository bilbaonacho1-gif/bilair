"""Arma los archivos de la web a partir de los cuadros: python salida.py h|v <carpeta destino>"""
import sys,subprocess,numpy as np,cv2,choreo,comp
var,out=sys.argv[1],sys.argv[2]; name={'h':'horizontal','v':'vertical'}[var]; ch=choreo.C(var); N=int(choreo.DUR*30); w,h=ch.v['w'],ch.v['h']
W=lambda p,im,q: cv2.imwrite(p,im,[cv2.IMWRITE_WEBP_QUALITY if p.endswith('webp') else cv2.IMWRITE_JPEG_QUALITY,q])
W(f'{out}/inicio-{name}.jpg',cv2.imread(f'fr_{var}/0000.png'),82)
sky=comp.finish(np.maximum(comp.bg(ch,N,w,h,1.0),0).astype(np.float32),None,N,w,h); W(f'{out}/cielo-{name}.webp',(sky[...,::-1]*255+.5).astype(np.uint8),88)
if var=='h': W(f'{out}/og.jpg',cv2.resize(cv2.imread(f'fr_h/{N:04d}.png')[30:870],(1200,630),interpolation=cv2.INTER_AREA),86)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate','30','-i',f'fr_{var}/%04d.png','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-profile:v','high','-preset','slow','-crf','20','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',f'{out}/bilair-{name}.mp4'],check=True)
