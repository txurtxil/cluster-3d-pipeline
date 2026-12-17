# Galeón San Bartolomé (1589) 1:72 — reproducción fiel completa en STEP

Ensamblaje CAD paramétrico B-Rep de **todo el galeón**, reconstruido en
FreeCAD desde las fuentes archivadas del modelo Kimi
(`entregables/kimi/galeon_san_bartolome_1589_1-72/fuente/parametros_galeon.py`,
`build_galeon.py`, `estructura_quilla_cuadernas.py`), no convertido desde mallas.
Sustituye en alcance a `entregables/galeon-san-bartolome-freecad/` (conjunto
limpio sin jarcia/cañones/portas/tablazón).

## Herramientas y equipo

- **bc250-1** (casa-servidor, encendida y dejada encendida).
- **FreeCAD 26.3.0** AppImage (`~/muse-work/tools/freecad/`): CAD paramétrico,
  exportación STEP AP214 y STL derivado.
- **Blender 5.0.1** Eevee: renders 1920×1080 desde el STL por piezas.
- Scripts: `build_stp.py` (construcción), `verify.py` (verificación contra los
  96 STL archivados y reimportación del STEP), `render.py` (renders).

## Contenido

- `galeon-san-bartolome-stp-completo.stp` — STEP AP214
  (`AUTOMOTIVE_DESIGN {1 0 10303 214}`), ensamblaje de sólidos B-Rep nombrados
  por pieza: las **96 piezas** del archivado con su nombre (casco 3×2 con
  portas y marcos, balaustradas, pasadores, cubiertas 3×2, falsa quilla,
  cuadernas C01–C13, enjaretados, cabrestante, bote, escaleras, bitas/bombas,
  mesas de guarnición, cañones 01–27, anclas, espejo de popa con escudo,
  timón, faroles, palos mayor/trinquete/mesana con cofas y vergas, antena de
  mesana, bauprés y cebadera, estays, banderas, peana en dos mitades).
- `galeon-san-bartolome-stp-completo.FCStd` — documento FreeCAD con hoja
  `Parametros` y un objeto por pieza.
- `galeon-san-bartolome-stp-completo.stl` — STL derivado del ensamblaje
  (teselado 2,0 mm; aristas no-manifold 2.781 de 2.110.466, 0,13 %, costuras entre sólidos solapados).
- `verificacion.json` — por pieza: sólidos, validez, volumen, dimensiones y
  desviación frente al STL archivado de la misma pieza.
- `render-tres-cuartos.png`, `render-proa.png`, `render-popa.png`,
  `render-lateral.png`.

Unidades mm, escala 1:72. Ejes: X eslora (popa −252,45 / proa +252,45),
Y manga, Z vertical desde la quilla (peana hasta Z −24).

## Cotas y verificación (números medidos)

| Magnitud | Objetivo | Medido |
|---|---|---|
| Eslora casco popa–roda | 504,9 | 504,9 (parámetro; secciones del loft) |
| Eslora datum popa–punta bauprés | 671,5 | **671,496** |
| Manga máxima C7 | 159,6 | 159,6 (parámetro `2·breadth(0)`; cintas contenidas) |
| Cubierta C7 | 88,5 | 88,5 (`deck_z(0)`) |
| Altura quilla–perilla mayor | 546,5 | **546,5** |
| BBox sin peana | — | 687,15 × 171,50 × 546,5 (balcón de popa a bauprés; verga mayor) |
| BBox con peana | — | 687,15 × 171,50 × 570,5 |

- **96 piezas nombradas, 2.728 sólidos B-Rep, 0 inválidos/abiertos**
  (FreeCAD `isValid` + `isClosed` por sólido, también tras reimportar el STEP:
  0 inválidos).
- Volumen suma de sólidos: **1.252.355 mm³** (solapes de ensamblaje incluidos:
  jarcia, herrajes y piezas encajadas se solapan como en el archivado).
- Dimensiones por pieza contra los 96 STL archivados: **todas las piezas
  coinciden en nombre**; desviación máxima por dimensión ≤0,2 mm en 95/96 (máxima 0,56 mm, peana por la rotulación omitida)
  piezas (ver `verificacion.json`).
- STL derivado: 1.408.022 triángulos, 70,4 MB. Es teselado de un ensamblaje de sólidos
  cerrados que se solapan; no es una única superficie fusionada, así que un
  chequeo de aristas de la sopa completa marca costuras entre sólidos
  (declarado abajo).

## Alcance y aproximaciones declaradas

- **Velas**: solo aferradas, como en el archivado (sin velas desplegadas):
  bultos elipsoidales bajo cada verga y latina aferrada sobre la antena.
- **Jarcia firme**: sólidos finos (obenques r 0,38 con flechastes r 0,24,
  estays r 0,34–0,40, brazas r 0,30), como en el archivado.
- **Forro/tablazón**: el loft del casco muestrea la superficie
  `side_y()` completa, incluidas las tres cintas (relieve 0,72 mm) y las
  juntas de traca; las juntas de 0,24 mm quedan por debajo de la resolución
  práctica del loft y no se leen como surco continuo. Las juntas de tablón
  de cubierta sí van como sólidos finos sobre la cubierta.
- **Castillos/alcázar**: sin sólidos separados, igual que el archivado: los
  definen el arrufo escalonado, las cubiertas y las balaustradas.
- **Rotulación** «SAN BARTOLOMÉ» del espejo y de la peana: omitida en el STEP
  (en el archivado es texto convertido a malla). Efecto medido: peana mitad 1
  −0,56 mm en Y frente a su STL.
- **Bote auxiliar**: giro de arrufo aplicado; cunas analíticas aproximadas.
- **Faroles**: jaula hexagonal como el archivado.
- Huecos de fogonadura de palos en cubierta: sí. Alojamiento interior del
  tramo superior en el inferior: no (invisible, el tramo superior entra
  solapado).
- Colores/materiales: el STEP va sin color por cara; los renders colorean por
  grupo de pieza con la paleta del archivado.
