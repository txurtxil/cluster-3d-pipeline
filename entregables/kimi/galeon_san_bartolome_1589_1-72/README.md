# Galeón San Bartolomé (1589) — escala 1:72

Maqueta naval de alta fidelidad basada en los planos y vistas fotográficas incluidos en `referencias/`. El proyecto contiene el modelo coloreado, el conjunto de impresión, las 96 piezas individuales, la fuente editable, los scripts de construcción y validación, la estructura paramétrica, las texturas, las vistas y el visor de montaje.

## Archivos principales

- `Galeón San Bartolomé 1589.glb`: conjunto montado y coloreado para inspección 3D.
- `Galeón San Bartolomé 1589 · escala 1-72.3mf`: conjunto montado, monocromo blanco, en milímetros y sin distribución en placas.
- `STL por piezas · Galeón San Bartolomé.zip`: 96 STL individuales en milímetros, centrados y apoyados en Z=0.
- `Galeón San Bartolomé 1589 · fuente.blend`: fuente editable.

El 3MF debe separarse en objetos dentro del laminador antes de orientar y distribuir las piezas. No se ha ejecutado laminador, G-code ni impresión física; el ajuste real de los encajes requiere una prueba con la impresora y el material elegidos.

## Cotas verificadas

- Casco, roda a codaste: 504,9 mm.
- Eslora con bauprés: 671,4963168 mm.
- Quilla limpia: 367,2000122 mm.
- Manga máxima en C7: 159,6 mm.
- Cubierta principal en C7: 88,5 mm.
- Altura total: 546,5 mm.
- Falsa quilla y cuadernas: 4 mm.
- Separación entre estaciones: 37,2 mm.
- Ranuras a media madera: 6 mm por pieza.

## Validación digital

- 96/96 STL finitos, estancos y con volumen positivo.
- 10/10 comprobaciones dimensionales aprobadas.
- 94/94 recorridos rígidos de montaje aprobados; los estays son colocación manual flexible.
- 81 pares de contacto final con volumen medido.
- GLB autocontenido con 96 piezas lógicas, 16 materiales, 10 texturas internas y 466.548 triángulos.
- Visor comprobado con 14 etapas, once imágenes y anchos de 375, 768, 1024 y 1440 px.

Las evidencias se encuentran en `informes/`, especialmente en `registro_entrega_final.json`, `validacion_final.json`, `resumen_modelo.json` e `interferencias_volumen.json`.

## Visor

El directorio `visor/` contiene el proyecto web y todos sus recursos públicos. Para reconstruirlo:

```bash
cd visor
npm install
npm run build
```

Versión web archivada: `a2da456` — “Galeón San Bartolomé · forro de alta fidelidad y montaje 1:72”.

## Alcance histórico

Los detalles no acotados por las referencias son una reconstrucción interpretativa coherente, no una certificación arqueológica.
