# Galeón San Bartolomé (1589) — FreeCAD paramétrico 1:72

Modelo CAD paramétrico generado por script headless en FreeCAD 26.3.0 (bc250), a partir de la documentación del modelo archivado en `entregables/kimi/galeon_san_bartolome_1589_1-72/` (README, PROMPT_MAESTRO, `fuente/parametros_galeon.py`, `fuente/build_galeon.py`, informes de cotas).

## Cotas usadas y fuente

| Cota | Valor | Fuente |
|---|---|---|
| Eslora casco roda-codaste | 504,9 mm | README / PROMPT_MAESTRO |
| Eslora con bauprés | 671,5 mm | README / cotas_criticas.json |
| Quilla limpia | 367,2 mm | parametros_galeon.py |
| Manga máxima C7 | 159,6 mm | parametros_galeon.py (semimanga 79,8) |
| Cubierta principal C7 | 88,5 mm | parametros_galeon.py |
| Altura quilla-perilla mayor | 546,5 mm | README |
| Estaciones C1-C13 | 13, separación 37,2 mm | parametros_galeon.py |
| Semimangas y arrufo por estación | arrays bs/hs | parametros_galeon.py |
| Forma de sección | curva F(T) | parametros_galeon.py |
| Palos mayor/trinquete/mesana | x=0/145/-155, topes 505/438/351 | build_galeon.py |
| Vergas | longitudes y alturas | build_galeon.py |
| Bauprés | (213,100)→(418.58,179) | build_galeon.py |

Casco: loft ruled de 57 secciones interpoladas PCHIP con las mismas semimangas, arrufo y forma de sección del modelo archivado. Falsa quilla de 4 mm, castillos de proa y alcázar escalonado, cofas, antena de mesana y bandera.

## Verificación

- Sólido FreeCAD válido y cerrado, fusionado en una pieza.
- STL: 166.968 triángulos, watertight, winding consistente (trimesh).
- Bbox: 671,50 × 159,41 × 548,50 mm (Z incluye falsa quilla −2 mm; quilla a perilla = 546,5 exactos).
- Desviaciones: eslora total 0,00; manga −0,19 mm (teselado/secciones); altura 0,00.
- Generación FreeCAD: ~37 s. Renders Eevee 1920×1080: ~1,7 s los dos.

## Alcance y estimaciones declaradas

Geometría CAD limpia de conjunto: sin jarcia, cañones, portas, tablazón ni decoración de popa (eso vive en el modelo archivado de 96 piezas). Castillos y alcázar son volúmenes escalonados estimados desde el arrufo, no cotas de plano. No es el despiece imprimible de 96 piezas: es el modelo paramétrico editable (.FCStd con hoja Parametros) y su STL/STEP a escala.
