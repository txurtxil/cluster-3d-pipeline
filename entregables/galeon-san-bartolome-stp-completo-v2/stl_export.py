# STL derivado ligero en proceso limpio (sin triangulacion fina cacheada)
import FreeCAD as App, Part, Mesh, os, json
import numpy as np
BASE = os.path.expanduser("~/muse-work/galeon-stp-v2/entrega")
doc = App.openDocument(BASE + "/galeon-san-bartolome-stp-completo-v2.FCStd")
objs = [o for o in doc.Objects if o.TypeId == "Part::Feature"]
total = Part.makeCompound([o.Shape for o in objs])
mesh = Mesh.Mesh(total.tessellate(2.0))
mesh.write(BASE + "/galeon-san-bartolome-stp-completo-v2.stl")
pts = np.array([[p.x, p.y, p.z] for p in mesh.Points])
fac = np.array(mesh.Topology[1])
edges = np.vstack([fac[:, [0, 1]], fac[:, [1, 2]], fac[:, [2, 0]]])
edges = np.sort(edges, axis=1)
key = np.round(pts / 0.01).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
e2 = np.sort(inv[edges], axis=1)
_, counts = np.unique(e2, axis=0, return_counts=True)
d = json.load(open(BASE + "/verificacion.json"))
d["resumen"]["stl_triangulos"] = mesh.CountFacets
d["resumen"]["stl_aristas_no_manifold"] = int((counts != 2).sum())
d["resumen"]["stl_aristas_total"] = int(len(counts))
d["resumen"]["stl_teselado_mm"] = 2.0
json.dump(d, open(BASE + "/verificacion.json", "w"), ensure_ascii=False, indent=1)
print("STL tris", mesh.CountFacets, "bytes", os.path.getsize(BASE + "/galeon-san-bartolome-stp-completo-v2.stl"),
      "no-manifold", int((counts != 2).sum()), "/", int(len(counts)))
