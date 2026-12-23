import numpy as np, math
from scipy.interpolate import PchipInterpolator as P
FPS=30
V={'h':dict(w=1600,h=900,scale=1.0,fov=((0,30),(1.3,38),(2.6,64),(4.2,66),(5.6,62)),logo=.66,logo_y=.075,horizon=9.5),
   'v':dict(w=820,h=1776,scale=1.7,fov=((0,17),(1.3,22),(2.6,37.5),(4.2,38),(5.6,37)),logo=.86,logo_y=.07,horizon=9.0)}
DUR=6.4
TR=3.72   # las letras se despegan del ala
TAU=.30
def smooth(a,b,x): t=np.clip((x-a)/(b-a),0,1); return t*t*t*(t*(t*6-15)+10)
class C:
    def __init__(s,var):
        v=V[var]; s.v=v; k=v['scale']; s.H=52*k
        Y=[(0,1000),(1.35,290),(2.45,92),(2.95,60),(3.85,31),(4.30,-14),(4.85,-300),(DUR,-3000)]
        s._y=P([a for a,_ in Y],[math.asinh(b/40) for _,b in Y]); s.k=k
        s._f=P(*zip(*v['fov'],(DUR+1,v['fov'][-1][1])))
        hz=v['horizon']
        s._p=P([0,.8,1.7,2.5,3.0,3.75,4.15,4.9,5.6,DUR+1],[4.0,5.2,12.5,33,45.5,56.5,55,24,hz,hz])
        s._b=P([0,1.2,2.4,3.1,3.8,4.6,DUR+1],[-15,-10,-2.5,.8,0,2,4])
    def plane(s,t):
        y=40*math.sinh(float(s._y(t)))*s.k; h=s.H+ (3.2*math.sin(t*1.1)*math.exp(-t*.5))*s.k+max(0,-y)*.10
        x=-34*s.k*(1-smooth(0,2.9,t))
        return np.array([x,y,h]), float(s._b(t)), 2.2+1.2*float(smooth(3.8,4.6,t))
    def cam(s,t):
        shake=.05*math.exp(-((t-4.15)/.22)**2)
        return float(s._p(t))+shake*9*math.sin(t*70), shake*7*math.sin(t*53+1), float(s._f(t))
    def rel(s,t): return float(smooth(TR+.10,TR+1.35,t))
    def drift(s,t):
        # la cámara avanza sobre las nubes y se detiene al final, sin corte
        T=np.linspace(0,t,60); v=1-smooth(4.6,DUR-.1,T); d=float(np.trapezoid(v,T)); return (24.*d,62.*d,0.)
