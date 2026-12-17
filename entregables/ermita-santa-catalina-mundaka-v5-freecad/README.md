# Ermita de Santa Catalina de Mundaka — v5 FreeCAD paramétrica

Modelo CAD paramétrico generado por Muse (Txiwi) el 2026-12-17 en
FreeCAD 26.3.0 (AppImage oficial, bc250-1), script `modelo_freecad_v5.py`
headless. Sólidos por elemento fusionados en un único sólido válido:
nave, cubierta a dos aguas con cumbrera, espadaña con hueco y campana
por revolución, anexo trasero, escalinata doble simétrica pegada a la
fachada, contrafuertes, óculo con estrella, puerta ojival con reja,
ventanas redondas, arco y muros en ruina, promontorio, canalones y
cruz de forja. Parámetros nombrados en la hoja `Parametros` del .FCStd.

![Frontal tres cuartos](renders/01-frontal-tres-cuartos.png)

| Frontal |
|---|
| <img src="renders/02-frontal.png" width="420"> |

## Cotas y fuentes

Escala de impresión: **4,6 mm/m** (la de la v3).

| Cota | LiDAR GeoEuskadi 2017 | v5 (mm modelo → m) | Desviación |
|---|---|---|---|
| Cubierta nave (largo tejado) | 18,2 m | 83,8 mm → 18,22 m | +0,02 m |
| Ancho tejado | 13,5 m | 63,8 mm → 13,87 m | +0,37 m |
| Alero | 9,9 m | 45,5 mm → 9,89 m | −0,01 m |
| Cumbrera | 12,85 m | 59,1 mm → 12,85 m | 0,00 m |
| Espadaña (losa) | 16,4 m | 75,5 mm → 16,41 m | +0,01 m |
| Anexo (fondo) | 3,5 m | 18,0 mm → 3,91 m | +0,41 m |

Las cotas de detalle (posiciones de huecos, escalinata, contrafuertes,
promontorio, arco en ruina) se toman de las coordenadas del script v3
`modelo_blender_v3.py`, estimadas desde fotos en la v3: **estimadas, no
medidas**. La v5 no reproduce la mampostería en relieve ni la teja
individual de la v3: es geometría CAD limpia, no textura.

## Validación

- Bounding box v5: **174,0 × 110,0 × 95,22 mm** frente a v3
  177,9 × 115,6 × 95,2 mm (−3,9 / −5,6 / +0,02 mm; la diferencia es el
  promontorio sin rocas ni montículos de la v3).
- Sólido único, cerrado y válido (OCCT `isValid=True`), volumen
  441.144 mm³.
- STL: **22.360 triángulos, watertight, winding consistente,
  0 aristas no-manifold** (verificado con trimesh).
- Generación completa en ~7,2 s; renders Eevee 1920×1080 en ~1,1 s.

## Ficheros

- `ermita-santa-catalina-mundaka-v5.FCStd` — editable paramétrico
- `ermita-santa-catalina-mundaka-v5.step` — intercambio CAD
- `ermita-santa-catalina-mundaka-v5.stl` — listo para imprimir
- `modelo_freecad_v5.py`, `render_v5.py` — pipeline reproducible
- `renders/` — 2 vistas Eevee
