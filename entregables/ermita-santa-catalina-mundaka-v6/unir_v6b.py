import os, glob, numpy as np, trimesh
from manifold3d import Manifold, Mesh
DIR=os.path.expanduser("~/workspace/sistema-diseno-3d/ermita-v6")
solids=[]; descartados=[]
for ruta in sorted(glob.glob(os.path.join(DIR,"partes","*.stl"))):
    m=trimesh.load(ruta,process=True)
    if isinstance(m,trimesh.Scene): m=m.dump(concatenate=True)
    comps=m.split(only_watertight=False)
    ok=0
    for comp in comps:
        if len(comp.faces)<4 or abs(comp.volume)<1e-4: continue
        if comp.volume<0:
            comp=comp.copy(); comp.invert()
        try:
            man=Manifold(Mesh(vert_properties=np.asarray(comp.vertices,dtype=np.float32),
                              tri_verts=np.asarray(comp.faces,dtype=np.uint32)))
        except Exception: continue
        if man.is_empty() or man.volume()<=0: continue
        solids.append(man); ok+=1
    print(os.path.basename(ruta),"caras",len(m.faces),"solidos",ok,"vol",round(abs(m.volume)/1000,2))
print("TOTAL solidos",len(solids))
solids.sort(key=lambda x:-x.volume())
print("mayor vol cm3",round(solids[0].volume()/1000,1))
level=solids
while len(level)>1:
    nxt=[level[i]+level[i+1] for i in range(0,len(level)-1,2)]
    if len(level)%2: nxt.append(level[-1])
    level=nxt; print("union ->",len(level),"vol",round(level[0].volume()/1000,1) if level else 0)
mm=level[0].to_mesh()
tm=trimesh.Trimesh(vertices=np.asarray(mm.vert_properties)[:,:3],
                   faces=np.asarray(mm.tri_verts),process=True)
print("v6 caras",len(tm.faces),"vol_cm3",round(abs(tm.volume)/1000,1),
      "watertight",tm.is_watertight,"bounds",np.round(tm.bounds,1).tolist())
tm.export(os.path.join(DIR,"ermita-v6.stl"))
print("V6_OK")
