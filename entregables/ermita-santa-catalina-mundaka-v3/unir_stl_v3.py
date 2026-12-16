#!/usr/bin/env python3
"""Une las piezas exportadas de Blender en un único sólido imprimible.

Cada componente conexo del STL de piezas (cada caja de detalle, cada
cuerpo principal) se convierte a Manifold y se une en árbol. Así se
evita la fragilidad de la unión booleana secuencial de Blender con
contactos coplanares y detalles solapados.
"""
import sys
from pathlib import Path

import numpy as np
import trimesh
from manifold3d import Manifold, Mesh

HOME = Path.home()
SRC = HOME / "workspace/ermita-mundaka-3d/partes-v3.stl"
OUT = HOME / "workspace/your_files/ermita-santa-catalina-mundaka-v3.stl"

mesh = trimesh.load(SRC, process=True)
print(f"Piezas STL: {len(mesh.faces)} caras, bounds {np.round(mesh.bounds,1).tolist()}")
components = mesh.split(only_watertight=False)
print(f"Componentes conexos: {len(components)}")

solids, skipped = [], []
for i, comp in enumerate(components):
    if len(comp.faces) < 4 or abs(comp.volume) < 1e-4:
        skipped.append((i, "degenerado", len(comp.faces)))
        continue
    if comp.volume < 0:      # sólido con normales invertidas
        comp = comp.copy()
        comp.invert()
    try:
        m = Manifold(Mesh(
            vert_properties=np.asarray(comp.vertices, dtype=np.float32),
            tri_verts=np.asarray(comp.faces, dtype=np.uint32)))
    except Exception as exc:
        skipped.append((i, f"no manifold: {exc}", len(comp.faces)))
        continue
    if m.is_empty() or m.volume() <= 0:
        skipped.append((i, f"vacío/inválido vol={m.volume():.3f} "
                           f"watertight={comp.is_watertight}", len(comp.faces)))
        continue
    solids.append(m)

print(f"Sólidos válidos: {len(solids)} | descartados: {len(skipped)}")
for s in skipped[:20]:
    print("  descartado:", s)
if len(skipped) > max(4, len(components) // 50):
    print("DEMASIADOS DESCARTES: revisar piezas")
    sys.exit(1)

# unión en árbol por parejas, de mayor a menor volumen
solids.sort(key=lambda m: -m.volume())
level = solids
while len(level) > 1:
    nxt = []
    for i in range(0, len(level) - 1, 2):
        nxt.append(level[i] + level[i + 1])
    if len(level) % 2:
        nxt.append(level[-1])
    level = nxt
    print(f"  unión: quedan {len(level)}")
solid = level[0]

print("status:", solid.status())
print("bbox mm:", [round(v, 1) for v in solid.bounding_box()])
print("volumen cm3:", round(solid.volume() / 1000, 1))
print("triángulos:", solid.num_tri(), "| género:", solid.genus())

data = solid.to_mesh()
final = trimesh.Trimesh(
    vertices=np.asarray(data.vert_properties)[:, :3],
    faces=np.asarray(data.tri_verts), process=True)
# descartar fragmentos ínfimos de booleanas (<0,1 cm3) si el resto es uno
comps = final.split(only_watertight=False)
if len(comps) > 1:
    comps = sorted(comps, key=lambda c: -abs(c.volume))
    tiny = [c for c in comps[1:] if abs(c.volume) < 100]
    if len(tiny) == len(comps) - 1:
        print(f"fragmentos ínfimos descartados: {len(tiny)}")
        final = comps[0]
print("watertight:", final.is_watertight,
      "| winding consistente:", final.is_winding_consistent,
      "| componentes:", len(final.split(only_watertight=False)))
print("extents mm:", np.round(final.extents, 1).tolist(),
      "| z min/max:", round(final.bounds[0][2], 2), round(final.bounds[1][2], 2))

# voladizos: superficie mirando hacia abajo por encima de la base
nz = final.face_normals[:, 2]
zc = final.triangles_center[:, 2]
areas = final.area_faces
for thr in (-0.5, -0.85):
    mask = (nz < thr) & (zc > 1.0)
    print(f"voladizo nz<{thr}: {areas[mask].sum()/100:.1f} cm2")

final.export(OUT)
print("STL final:", OUT, OUT.stat().st_size, "bytes")
assert final.is_watertight and final.is_winding_consistent
assert len(final.split(only_watertight=False)) == 1
print("UNION_OK")
