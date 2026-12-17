# Galeón San Bartolomé (1589) 1:72 — STEP completo v2: cubierta y popa

Detalle histórico añadido sobre el STEP completo v1
(`entregables/galeon-san-bartolome-stp-completo/`, commit ee98127: 96 piezas,
2.728 sólidos, 0 inválidos), incidiendo en la cubierta superior/puente y en
la popa de los galeones de Felipe II. Las 96 piezas originales se conservan
tal cual; v2 añade **19 piezas nombradas nuevas** de detalle.

## Fuentes

- Revista General de Marina, mayo 2023 (datos verificados del encargo):
  San Bartolomé, 900 t, construido en Deusto por Agustín de Ojeda, botado el
  21-nov-1589, serie Doce Apóstoles de Felipe II tras la Gran Armada; manga
  máxima 20 codos (11,5 m), eslora 63 1/4 codos (36,37 m), puntal
  11 1/12 codos (6,37 m) del granel a la cubierta principal de artillería;
  costados redondos sin salida ni entrada; **tres cubiertas, bita y dos
  cabrestantes en la cubierta superior o puente, amplia plaza de armas,
  escotillas y escotillones con rejas de hierro sobre los cañones para
  salida del humo**.
- Galeón clásico del s. XVI: popa llana alta, gran arrufo, castillo de proa
  corto con mamparo, alcázar/tolda y toldilla escalonados, galería/balconada
  de popa, espejo policromado, cintones, bauprés con cebadera, mesana latina
  y a veces contramesana, fogón bajo el castillo de proa.

Lo que las fuentes sostienen es la **existencia** de cada elemento; su
posición y tamaño concretos en este barco no constan y son **interpretativos**
(colocados donde el modelo v1 dejaba hueco, sin mover ninguna pieza
original). La contramesana es la pieza más interpretativa: consta solo como
«a veces» en galeones de la época, no en el San Bartolomé.

## Contraste v1 contra las fuentes (presente / ausente / flojo)

| Elemento | En v1 | Evidencia v1 |
|---|---|---|
| Tres cubiertas | **Ausente como niveles** | «Cubierta 1/2/3» son tramos longitudinales de una única cubierta (`deck_z`, C7 88,5 mm); dos filas de portas (bajas z≈56, altas) sin cubiertas interiores |
| Bita en el puente | Flojo | «Bitas y bombas» ×2 genéricas, sin bita mayor del cable |
| Dos cabrestantes | **Ausente el segundo** | Solo «Cabrestante principal» (x=105) |
| Plaza de armas | **Ausente** | Combés ocupado por bote y enjaretado, sin explanada ni armeros |
| Escotillas con rejas sobre cañones | Flojo | 3 enjaretados (proa/popa/castillo), ninguno sobre los cañones ni con reja de hierro diferenciada |
| Popa llana / espejo / escudo | Presente | «Espejo de popa y escudo real» con leones, roleos y corona |
| Galería/balconada de popa | Presente, flojo | Balcón corrido con balaustrada, sin ménsulas ni cornisa |
| Galerías de aleta | Presente, flojo | Paneles con ventanas en piezas de casco, sin ménsulas ni tejadillo |
| Alcázar/toldilla escalonados | **Ausente** | Cubierta continua por arrufo; solo «Escalera del alcázar» sin mamparo ni toldilla |
| Castillo de proa con mamparo | **Ausente el mamparo** | Solo «Escalera del castillo» y enjaretado |
| Cintones | Presente, flojo | Relieve de 0,72 mm en el loft (niveles 0,43/0,69/0,88), apenas legible |
| Faroles de popa | Presente | 3 faroles hexagonales |
| Timón / caña | Flojo | Pala y guardatimones, sin caña ni pinzote |
| Bitácora | **Ausente** | — |
| Fogón bajo el castillo | **Ausente** | — |
| Contramesana | **Ausente** | Solo mesana latina |
| Bauprés con cebadera, mesana latina | Presente | Piezas v1 |

## Detalle añadido en v2 (19 piezas nuevas, sólidos B-Rep nombrados)

Cubierta superior/puente:

- `Cubiertas inferiores · primera y segunda` — dos niveles interiores de
  artillería (z=50 y z=67 mm) con baos y marcos de escotilla bajo el puente;
  con el puente son las tres cubiertas. Visibles en sección/STEP, no en
  render exterior.
- `Cabrestante de popa del puente` — segundo cabrestante (x=28, con barras
  y guardainfantes); el principal de v1 queda a proa (x=105).
- `Bita mayor del puente` — doble poste con cruceta y tornapuntas (x=86).
- `Plaza de armas del combés` — explanada entre mayor y trinquete con
  borde, armeros de picas a ambas bandas y barriles.
- `Escotillas con rejas de hierro` — 10 escotillones (5 por banda) sobre la
  artillería, con brazola y reja de hierro en cuadrícula (salida del humo).
- `Enjaretado del combés` — cuarto enjaretado, entre bote y palo mayor.
- `Bombas de achique del combés` — par de bombas junto al mayor.
- `Mamparo del alcázar` (x=−118) y `Mamparo del castillo de proa` (x=160) —
  con puerta y ventanas con reja; hacen legibles las superestructuras.
- `Toldilla escalonada y balaustrada` — plataforma a popa de la mesana
  (x −247…−176) con puntales, balaustrada y `Escalera de la toldilla`.
- `Bitácora y gobierno del timón` — bitácora con cúpula, caña del timón,
  pinzote con manigueta y aparejos de la caña.
- `Fogón del castillo de proa` — cuerpo con boca, chimenea y caperuza.

Popa y costados:

- `Cintones y frisos de costado` — tres cintones reforzados por banda sobre
  los niveles v1 (0,43/0,69/0,88) y dos frisos bajo la regala.
- `Espejo de popa · marcos y frisos` — pilastras, frisos, dentellones,
  ventanas de la toldilla con reja y remate curvo sobre el espejo v1.
- `Galería de popa · ménsulas y cornisa` — ménsulas bajo el balcón y
  cornisa sobre las ventanas del alcázar.
- `Galerías de aleta · ménsulas y tejadillo` — jardines de popa completados.
- `Faroles de popa · brazos` — brazos curvos de apoyo de los 3 faroles v1.
- `Contramesana latina (interpretativa)` — palo pequeño sobre la toldilla
  con antena y latina aferrada; no consta en este barco (ver Fuentes).

## Contenido

- `galeon-san-bartolome-stp-completo-v2.stp` — STEP AP214, ensamblaje de
  sólidos B-Rep nombrados por pieza (115 piezas).
- `galeon-san-bartolome-stp-completo-v2.FCStd` — documento FreeCAD con hoja
  `Parametros` y un objeto por pieza.
- `galeon-san-bartolome-stp-completo-v2.stl` — STL derivado (teselado 2,0 mm
  en proceso limpio; sopa de sólidos solapados, ver verificación).
- `verificacion.json` — por pieza: sólidos, validez, volumen, dimensiones,
  desviación frente al STL archivado (96 originales) y marca `nueva_v2`.
- Renders Eevee 1920×1080: `render-tres-cuartos.png` (general),
  `render-popa-tres-cuartos.png`, `render-popa-lateral.png`,
  `render-cubierta-cenital.png`, `render-plaza-de-armas.png`,
  `render-castillo-proa.png`.
- Scripts: `build_stp.py` (v1 + bloque de detalle v2), `verify.py`,
  `stl_export.py`, `render.py`.

Unidades mm, escala 1:72. Ejes como en v1: X eslora (popa −252,45 / proa
+252,45), Y manga, Z vertical desde la quilla (peana hasta Z −24).

## Cotas y verificación (números medidos)

| Magnitud | Objetivo | Medido v2 |
|---|---|---|
| Eslora datum popa–punta bauprés | 671,5 | **671,496** |
| Altura quilla–perilla mayor | 546,5 | **546,5** |
| Manga máxima C7 | 159,6 | 159,6 (parámetro `2·breadth(0)`; las piezas de casco con mesas de guarnición dan bbox Y 162,7) |
| BBox sin peana | — | 687,15 × 171,50 × 546,5 (igual que v1: el detalle no sobresale) |
| BBox con peana | — | 687,15 × 171,50 × 570,5 |

- **115 piezas nombradas (96 originales + 19 nuevas), 4.064 sólidos B-Rep,
  0 inválidos/abiertos** (`isValid` + `isClosed` por sólido).
- STEP reimportado en FreeCAD: 4.160 objetos con sólidos, 12.172 sólidos
  (la reimportación descompone los compounds), **0 inválidos**.
- Volumen suma de sólidos: **1.573.272 mm³** (solapes de ensamblaje
  incluidos, como en v1).
- Desviación de las 96 piezas originales contra los STL archivados: igual
  que v1, ≤0,2 mm en 95/96, máxima 0,56 mm (peana, rotulación omitida).
  Las 19 piezas nuevas no tienen archivado con qué comparar (declarado en
  `verificacion.json` con `nueva_v2`).
- STL derivado: 1.770.650 triángulos, aristas no-manifold 2.978 de
  2.654.499 (0,11 %, costuras entre sólidos solapados); es teselado de
  sólidos cerrados que se solapan, no una superficie fusionada única.

## Alcance y aproximaciones declaradas

- Hereda las de v1 (velas aferradas, jarcia firme como sólidos finos,
  forro/tablazón por loft, sin rotulación en la peana).
- Las dos cubiertas interiores son losas con baos a cotas interpretativas
  (z=50/67 mm), no una estructura completa de puntales y sollados.
- Posiciones del segundo cabrestante, bita mayor, plaza de armas,
  escotillones, bitácora, fogón y contramesana: interpretativas (ver
  Fuentes). Ninguna pieza original se ha movido ni recortado.
- Policromía del espejo: el STEP no lleva color por cara; los renders usan
  color por grupo de pieza, como en v1.
