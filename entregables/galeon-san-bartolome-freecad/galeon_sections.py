import json, numpy as np
from scipy.interpolate import PchipInterpolator
L=504.9; STERN,BOW=-L/2,L/2
ST=np.arange(13)*37.2-223.2
xs=np.array([STERN,*ST,BOW])
bs=np.array([30.,38.3,57.1,57.1,71.7,71.7,79.8,79.8,76.,76.,65.3,65.3,40.,40.,.8])
hs=np.array([142.,140.,128.3,128.3,112.1,112.1,95.,95.,93.8,93.8,101.7,101.7,105.4,105.4,108.])
B=PchipInterpolator(xs,bs); H=PchipInterpolator(xs,hs)
T=np.array([0,.04,.10,.25,.45,.65,.82,1.]); F=np.array([0,.30,.50,.76,.94,1.,.98,.86])
FI=PchipInterpolator(T,F)
def keel_z(x):
    d=max(0.,(abs(x)-183.6)/(L/2-183.6)); return 26*d*d
secs=[]
for x in np.linspace(STERN,BOW,57):
    b=float(B(x)); h=float(H(x)); kz=keel_z(x)
    pts=[]
    for t in np.linspace(0,1,17):
        z=kz+t*(h-kz); y=b*float(FI(t))
        pts.append([round(float(y),3),round(float(z),3)])
    secs.append({"x":round(float(x),3),"b":round(b,3),"h":round(h,3),"kz":round(kz,3),"pts":pts})
json.dump(secs,open("/tmp/galeon_sections.json","w"))
print("secciones",len(secs),"mangaC7",2*float(B(0)))
