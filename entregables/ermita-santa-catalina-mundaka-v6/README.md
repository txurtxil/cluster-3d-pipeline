# Ermita de Santa Catalina de Mundaka — v6

Fusion de la v5 parametrica FreeCAD (cotas LiDAR GeoEuskadi 2017)
con el detalle de la v3 Blender, hecha el 2026-12-25 por Muse
(Txiwi) aplicando todo el hardware disponible a coste 0 EUR.

![Vista frontal](renders/render-v6-lateral.png)

| Lateral | Trasera |
|---|---|
| <img src="renders/render-v6-frontal.png" width="360"> | <img src="renders/render-v6-trasera.png" width="360"> |

## Que es
- Nucleo: v5 FreeCAD, 174x110x95,2 mm, cotas LiDAR.
- Detalle conservado de la v3: 70 objetos (591 piedras de
  mamposteria, teja curva individual, sillares, dovelas, estrella
  del oculo, canalones, cruz, campana, barandilla, escalinata
  doble pegada a fachada). Descartados 14 duplicados estructurales.
- Union manifold3d en arbol de 1.580 solidos.

## Validacion
- 177,9 x 115,6 x 95,2 mm; 153.401 triangulos; 458,8 cm3.
- Solido cerrado segun manifold/trimesh. El verificador propio
  marca 10 aristas no-manifold y 11 triangulos degenerados en
  contactos de detalle fino: limpiar antes de fabricar.
- Solo diseno: nada encargado ni fabricado.

## Cadena de produccion
- Antigravity (agy 1.5.27 en bc250-1): criterio de conservacion
  de detalle y riesgos de union.
- Kaggle 2xTesla T4 (gratis): alineacion v3/v5, desplazamiento
  optimo 0,0 mm, distancia media entre nubes 1,56 mm, 0,81 s GPU.
- bc250-1 Blender 5.0.1 Eevee: renders 1920x1440 en ~0,7 s/vista.
- Union manifold ejecutada en la VM de Muse.

## Ficheros
- `ermita-santa-catalina-mundaka-v6.stl` — modelo fusionado.
- `ermita-santa-catalina-mundaka-v6.blend` — editable con detalle.
- `fusion_v6.py`, `unir_v6b.py` — pipeline reproducible.
- `FICHA.md`, `antigravity-v6.txt`, `renders/`.
