# Registro del chat «Modelo 3d de la ermita de Mundaka»

Chat lateral de Muse con Juan Carlos, 2026-12-16. Se commitea este registro
para poder eliminar el chat sin perder nada. Para rescatar el contexto en un
chat nuevo basta decir: **«carga ermita»** — Muse debe leer este fichero, el
README de esta carpeta y la memoria del 2026-12-16.

## Peticiones y evolución

1. «Hazme en 3d la hermita de Mundaka, dame el stl listo para imprimir»
   → v1 paramétrica (manifold3d/trimesh), 156 × 100 × 83,5 mm, 6.304
   triángulos. Rechazada por poco fiel: la escalinata frontal era inventada.
2. «Haz una pieza más fiel a la ermita, usa Blender, recoge más imágenes de
   la iglesia, las escaleras de la entrada por ejemplo, son distintas»
   → v2 en Blender 4.5.3 con 8 fotos de referencia: escalinata doble
   simétrica pegada a fachada, óculo en rombo, remate escalonado, anexo,
   arco en ruina. 149 × 94 × 87,6 mm, 22.554 triángulos.
3. «Me gusta pero la quiero mucho más realista, elige más herramientas
   potentes que puedan hacerla perfecta»
   → v3 (esta carpeta): LiDAR GeoEuskadi 2017 + OSM + fotos de detalle y
   aéreas + Blender alta densidad + materiales procedurales Cycles.
   TRELLIS.2 (IA imagen→3D) probado sin resultado: cuota ZeroGPU anónima
   agotada; vía opcional con cuenta gratuita de Hugging Face.
4. «Genial, sube este resultado y sus ficheros a mi repo 3d»
   → commit 720d7bd en master (push desde bc250-1, gh autenticado allí;
   el conector GitHub de Muse solo sube texto). Clon superficial en
   bc250 ~/muse-work/cluster-3d-pipeline (repo ~380 MB).
5. «Modifica el readme.md para que se vean las imágenes en miniatura»
   → commit 5e557b4: galería de renders en el README.

## Datos que no hay que perder

- Medidas reales LiDAR: nave 18,2 m, tejado 13,5 m, alero 9,9 m,
  cumbrera 12,85 m, espadaña 16,4 m, anexo 3,5 m de fondo casi a todo el
  ancho. La v2 era demasiado alta y estrecha; no volver a esas proporciones.
- Escalinata real: doble, pegada a fachada, rellano ante la puerta y dos
  tramos hacia las esquinas, carrillos de mampostería y barandilla metálica.
- v3: escala 4,6 mm/m, 177,9 × 115,6 × 95,2 mm, sólido único watertight,
  107.294 triángulos, 591 piedras en relieve, teja curva individual.
- Pipeline: `modelo_blender_v3.py` genera 84 piezas y el .blend;
  `unir_stl_v3.py` une a sólido único con manifold3d (la unión booleana de
  Blender se rompe con contactos coplanares). Blender local de Muse en
  ~/workspace/tools/blender-4.5.3-linux-x64; renders Cycles CPU (sin libEGL).
- Laminado: capa 0,20, 3 paredes, giroide 12 %, soportes en árbol;
  195–260 g PLA estimados sin laminar.

## Siguientes pasos ofrecidos (sin elegir)

- Versión multicolor por piezas para AMS.
- Versión mayor, 230 mm, para leer mejor el relieve de piedra.
- Repetir TRELLIS.2 con token gratuito de Hugging Face y comparar.
