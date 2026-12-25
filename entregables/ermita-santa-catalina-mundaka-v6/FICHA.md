# Ermita Santa Catalina de Mundaka v6 — fusion v5+v3
2026-12-25, todo el hardware, coste 0 EUR. Solo diseno.
Nucleo parametrico FreeCAD v5 (174x110x95,2 mm, cotas LiDAR) +
70 objetos de detalle v3 conservados (mamposteria, teja curva
individual, sillares, dovelas, estrella del oculo, canalones,
cruz, campana, barandilla, escalinata), descartados 14 duplicados
estructurales. Union manifold3d en arbol de 1.580 solidos.
Resultado: 177,9x115,6x95,2 mm, 153.401 triangulos, 458,8 cm3,
watertight segun manifold/trimesh; el verificador propio marca 10
aristas no-manifold y 11 triangulos degenerados en contactos de
detalle fino (declarado, a limpiar antes de fabricar).
Cadena: Antigravity en bc250 dio el criterio de conservacion y
riesgos; Kaggle 2xT4 verifico alineacion v3/v5 (desplazamiento
optimo 0,0 mm, distancia media entre nubes 1,56 mm, 0,81 s GPU);
bc250 Blender Eevee renderizo 3 vistas 1920x1440 en 0,9+0,6+0,6 s;
la union manifold se ejecuto en la VM de Muse tras fallar en bc250
por falta de motor de grafos en su venv. Renders con muros oscuros:
es la iluminacion Eevee, no la geometria.
