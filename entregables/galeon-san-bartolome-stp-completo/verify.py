# Verificacion: cotas teseladas, comparacion con 96 STL archivados, STL derivado ligero
import FreeCAD as App, Part, Mesh, Import
import os, json, struct, unicodedata, re
import numpy as np
BASE = os.path.expanduser("~/muse-work/galeon-stp-completo/entrega")
ARCH = os.path.expanduser("~/muse-work/cluster-3d-pipeline/entregables/kimi/galeon_san_bartolome_1589_1-72/stl")
doc = App.openDocument(BASE + "/galeon-san-bartolome-stp-completo.FCStd")
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
# dimensiones archivadas (STL centrados para imprimir: solo dimensiones)
arch = {}
for fn in sorted(os.listdir(ARCH)):
    if not fn.endswith('.stl'): continue
    data = open(os.path.join(ARCH, fn), 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    arr = np.frombuffer(data[84:84+n*50], dtype=np.uint8).reshape(n, 50)
    verts = arr[:, 12:48].copy().view('<f4').reshape(n*3, 3)
    dims = verts.max(0) - verts.min(0)
    key = fn[4:-4]
    arch.setdefault(key, []).append([float(v) for v in dims])
objs = [o for o in doc.Objects if o.TypeId == 'Part::Feature']
rows = []; allv = []; shipv = []
os.makedirs(BASE + "/parts_stl", exist_ok=True)
for f in os.listdir(BASE + "/parts_stl"): os.remove(BASE + "/parts_stl/" + f)
for o in objs:
    comp = o.Shape
    verts, tris = comp.tessellate(0.6)
    V = np.array([[v.x, v.y, v.z] for v in verts])
    dims = V.max(0) - V.min(0)
    allv.append(V)
    if not o.Label.startswith('Peana'): shipv.append(V)
    key = slug(o.Label)
    adims = arch.get(key, [None])[0]
    dev = [float(dims[i] - adims[i]) for i in range(3)] if adims else None
    rows.append({'pieza': o.Label, 'solidos': len(comp.Solids),
                 'invalidos': sum(1 for s in comp.Solids if not (s.isValid() and s.isClosed())),
                 'volumen_mm3': comp.Volume, 'dims_mm': [float(v) for v in dims],
                 'min_mm': [float(v) for v in V.min(0)], 'max_mm': [float(v) for v in V.max(0)],
                 'dims_archivado_mm': adims, 'desviacion_mm': dev})
    m = Mesh.Mesh(comp.tessellate(0.9))
    fname = key.replace('_42', '_m42') if '.-42' in o.Label else key
    m.write(BASE + "/parts_stl/" + fname + ".stl")
A = np.vstack(allv); S = np.vstack(shipv)
# STL derivado ligero del ensamblaje completo
total = Part.makeCompound([o.Shape for o in objs])
mesh = Mesh.Mesh(total.tessellate(2.0))
mesh.write(BASE + "/galeon-san-bartolome-stp-completo.stl")
# watertight por aristas del STL derivado
pts = np.array([[p.x, p.y, p.z] for p in mesh.Points])
fac = np.array(mesh.Topology[1])
edges = np.vstack([fac[:, [0, 1]], fac[:, [1, 2]], fac[:, [2, 0]]])
edges = np.sort(edges, axis=1)
# vertices duplicados entre solidos: soldar por coordenada redondeada
key = np.round(pts / 0.01).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
e2 = np.sort(inv[edges], axis=1)
_, counts = np.unique(e2, axis=0, return_counts=True)
summary = {
 'piezas': len(rows), 'solidos': sum(r['solidos'] for r in rows),
 'solidos_invalidos': sum(r['invalidos'] for r in rows),
 'volumen_suma_solidos_mm3': sum(r['volumen_mm3'] for r in rows),
 'bbox_total_mm': [float(v) for v in A.max(0)-A.min(0)],
 'bbox_min_mm': [float(v) for v in A.min(0)], 'bbox_max_mm': [float(v) for v in A.max(0)],
 'bbox_sin_peana_mm': [float(v) for v in S.max(0)-S.min(0)],
 'sin_peana_min_mm': [float(v) for v in S.min(0)], 'sin_peana_max_mm': [float(v) for v in S.max(0)],
 'eslora_datum_popa_baupres_mm': float(S.max(0)[0] - (-252.45)),
 'stl_triangulos': mesh.CountFacets,
 'stl_aristas_no_manifold': int((counts != 2).sum()), 'stl_aristas_total': int(len(counts)),
 'piezas_sin_match_archivado': [r['pieza'] for r in rows if r['dims_archivado_mm'] is None],
 'max_desviacion_dim_mm': max(abs(v) for r in rows if r['desviacion_mm'] for v in r['desviacion_mm']),
}
json.dump({'resumen': summary, 'piezas': rows}, open(BASE + '/verificacion.json', 'w'),
          ensure_ascii=False, indent=1)
print(json.dumps(summary, indent=1, ensure_ascii=False))
worst = sorted([r for r in rows if r['desviacion_mm']],
               key=lambda r: -max(abs(v) for v in r['desviacion_mm']))[:10]
for r in worst:
    print('DEV', r['pieza'], [round(v, 2) for v in r['dims_mm']],
          'arch', [round(v, 2) for v in r['dims_archivado_mm']],
          'dev', [round(v, 2) for v in r['desviacion_mm']])
# Reimportar STEP: ensamblaje nombrado y solidos
doc2 = App.newDocument('reimport')
Import.insert(BASE + '/galeon-san-bartolome-stp-completo.stp', doc2.Name)
names = [o.Label for o in doc2.Objects if hasattr(o, 'Shape') and o.Shape and o.Shape.Solids]
nsol = sum(len(o.Shape.Solids) for o in doc2.Objects if hasattr(o, 'Shape') and o.Shape)
nbad = sum(1 for o in doc2.Objects if hasattr(o, 'Shape') and o.Shape
           for s in o.Shape.Solids if not (s.isValid() and s.isClosed()))
print('STEP reimportado: objetos con solidos', len(names), 'solidos', nsol, 'invalidos', nbad)
print('nombres muestra', names[:8])
