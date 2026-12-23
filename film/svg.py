import json
from fontTools.ttLib import TTFont; from fontTools.pens.svgPathPen import SVGPathPen; from fontTools.pens.transformPen import TransformPen; from fontTools.pens.boundsPen import BoundsPen
t=TTFont('archivo.ttf'); g=t.getGlyphSet(); c=t.getBestCmap(); u=t['head'].unitsPerEm; cap=t['OS/2'].sCapHeight; x=0; pos=[]
for ch in 'BILAIR': pos.append(x); x+=t['hmtx'][c[ord(ch)]][0]+.012*u
b=[]; 
for ch,p in zip('BILAIR',pos): q=BoundsPen(g); g[c[ord(ch)]].draw(q); b.append((q.bounds[0]+p,q.bounds[2]+p))
x0=min(a for a,_ in b); x1=max(d for _,d in b); P=[]
for ch,p in zip('BILAIR',pos): s=SVGPathPen(g,lambda v:f'{v:.1f}'.rstrip('0').rstrip('.')); g[c[ord(ch)]].draw(TransformPen(s,(1,0,0,-1,p-x0,cap))); P.append(s.getCommands())
print(f'<svg viewBox="0 0 {x1-x0:.1f} {cap}">'+''.join(f'<path d="{d}"/>' for d in P)+'</svg>'); print((x1-x0)/cap,b)
