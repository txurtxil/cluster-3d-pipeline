# Ermita de Santa Catalina de Mundaka — v4 multicolor AMS

3MF multicolor para AMS generado el 2026-12-17 en bc250-1 con Blender 5.0.1 + OrcaSlicer 2.5.4 CLI, desde la v3 (177,9×115,6×95,2 mm, proporciones LiDAR GeoEuskadi 2017).

![Frontal tres cuartos](render-frontal-tres-cuartos.png)

## Agrupación: 10 materiales → 4 filamentos

| Filamento | Color | Materiales v3 agrupados | Objetos | Triángulos |
|---|---|---|---|---|
| 1 Piedra gris `#8A857C` | gris | Piedra, Piedra oscura, Camino | 42 | 66.690 |
| 2 Teja roja `#B04A2E` | rojo teja | Teja, Estuco ocre | 7 | 20.550 |
| 3 Hierba verde `#4E7A3A` | verde | Hierba | 2 | 1.636 |
| 4 Oscuro `#2A2A2A` | casi negro | Hueco oscuro, Barandilla, Puerta, Campana | 33 | 3.636 |

Total: 84 objetos, 92.512 triángulos. Los 4 STL por color son watertight (0 aristas de borde, 0 no-manifold); el marco rombo del óculo, una cara plana en la v3, se cerró con solidify de 1,2 mm.

## Ficheros

- `ermita-santa-catalina-mundaka-v4.3mf` — proyecto OrcaSlicer/Bambu: un objeto ensamblado con 4 partes, extrusores 1-4, PLA genérico por filamento.
- `ermita-v4-1-piedra.stl` … `ermita-v4-4-oscuro.stl` — un STL por color, misma escala y posición.
- `render-frontal-tres-cuartos.png`, `render-frontal.png` — Eevee 1920×1080 con colores por filamento.

## Notas honestas

- El 3MF lleva perfil de impresora genérico 200×200 (boquilla 0,4): el modelo cabe (177,9 mm), pero al abrirlo hay que elegir la Bambu real y mapear los 4 filamentos al AMS. El laminado completo no se verificó por CLI: el perfil genérico incompleto da error de slice.
- Generación: exportación STL por color 0,2 s, 3MF ensamblado 0,6 s, renders Eevee 1,4 s los dos (Vulkan RADV en la BC-250).
