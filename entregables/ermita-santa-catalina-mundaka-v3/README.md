# Ermita de Santa Catalina de Mundaka — v3

Modelo 3D imprimible generado por Muse (Txiwi) el 2026-12-16, en Blender 4.5.3
con script paramétrico (`modelo_blender_v3.py`) y unión a sólido único con
manifold3d (`unir_stl_v3.py`).

![Frontal tres cuartos](renders/01-frontal-tres-cuartos.png)

| Frontal | Lateral | Trasera |
|---|---|---|
| <img src="renders/02-frontal.png" width="280"> | <img src="renders/03-lateral.png" width="280"> | <img src="renders/04-trasera.png" width="280"> |

| Detalle de fachada |
|---|
| <img src="renders/05-detalle-fachada.png" width="420"> |

## Proporciones reales (LiDAR GeoEuskadi 2017)

- Nave: 18,2 m de cubierta; tejado 13,5 m de ancho
- Alero a 9,9 m; cumbrera a 12,85 m; espadaña hasta 16,4 m
- Anexo trasero: 3,5 m de fondo, casi a todo el ancho
- Escala del modelo: 4,6 mm/m

Detalle: 591 piedras de mampostería en relieve, teja curva individual por
hiladas, canalones y bajantes, espadaña de sillería con cruz de forja,
óculo con marco en estrella, escalinata doble pegada a fachada, arco en
ruina, promontorio rocoso, camino de losas, mesa de picnic y banco.

## Ficheros

- `ermita-santa-catalina-mundaka-v3.stl` — listo para imprimir
- `ermita-santa-catalina-mundaka-v3.blend` — editable, 84 piezas con materiales
- `renders/` — 5 vistas Cycles
- `modelo_blender_v3.py`, `unir_stl_v3.py` — pipeline reproducible

## Validación STL

- 177,9 × 115,6 × 95,2 mm; sólido único watertight, winding consistente
- 107.294 triángulos; apoyo plano en Z=0; sin piezas flotantes
- Laminado sugerido: capa 0,20 mm, 3 paredes, giroide 12 %, soportes en árbol
- Consumo estimado: 195–260 g de PLA (sin laminar)

Nota: se probó TRELLIS.2 (IA imagen→3D) sin resultado por cuota gratuita
agotada; el modelo es modelado medido, no generado por IA.
