# -*- coding: utf-8 -*-
"""CAD paramétrico: falsa quilla y 13 cuadernas del San Bartolomé, escala 1:72.
Ejecutar: /usr/local/bin/3dpy estructura_quilla_cuadernas.py
Unidades CAD/STL/STEP: mm. Ejes: X eslora, Y manga, Z vertical.
"""
from pathlib import Path
import json
import math
import struct
import numpy as np
import cadquery as cq
import trimesh
from trimesh.boolean import difference as mesh_difference
import vtk
from parametros_galeon import *

ROOT = Path('/mnt/agents/output')
OUT = ROOT / 'modelo' / 'estructura'
STL = OUT / 'stl_montaje'
CLEARANCE = OUT / 'alojamientos'
REPORT = OUT / 'informes'
for directory in (OUT, STL, CLEARANCE, REPORT):
    directory.mkdir(parents=True, exist_ok=True)
for old in STL.glob('*.stl'):
    old.unlink()
for old in CLEARANCE.glob('*.stl'):
    old.unlink()

STEP_PATH = OUT / 'Estructura paramétrica · quilla y 13 cuadernas.step'
GLB_PATH = OUT / 'Estructura paramétrica · quilla y 13 cuadernas.glb'


def box_at(size, center):
    return cq.Workplane('XY').box(*size).translate(center).val()


def false_keel():
    # Perfil completo roda-codaste; el tramo ±183,6 mm tiene base Z=0.
    xv = np.unique(np.round(np.r_[np.linspace(STERN, BOW, 101), STATIONS, [-KEEL_HALF, KEEL_HALF]], 9))
    bottom = [(float(x), float(keel_z(x))) for x in xv]
    top = [(float(x), float(keel_z(x) + JOINT_HEIGHT)) for x in xv[::-1]]
    shape = cq.Workplane('XZ').polyline(bottom + top).close().extrude(2, both=True).val()
    cutters = []
    for x in STATIONS:
        z = keel_z(x)
        # 6 mm desde la cara superior: 50 % del solape de 12 mm.
        cutters.append(box_at((SLOT_WIDTH, 6, HALF_JOINT + .2), (float(x), 0, z + HALF_JOINT + HALF_JOINT / 2)))
    # Taladros reales para los seis pasadores de crujía del forro.
    for x in DOWEL_X:
        z = keel_z(x) + DOWEL_Z_OFFSET
        cutters.append(cq.Workplane('XZ', origin=(float(x), 0, float(z))).circle(1.50).extrude(4, both=True).val())
    shape = shape.cut(*cutters)
    return shape


def outer_width(x, z):
    # La misma superficie interior que el forro, menos 0,15 mm por banda.
    width = max(0., abs(inner_side_y(x, z, 1)) - .15)
    if z <= keel_z(x) + 14:
        # Alma mínima para que la ranura conserve paredes laterales también en C1/C13.
        width = max(width, 6.)
    return width


def frame_profile(x):
    # La cuaderna soporta la cara inferior del tablazón; su cara superior queda en deck_z.
    kz, ztop = keel_z(x), deck_z(x) - 2.2
    zs = np.linspace(kz, ztop, 38)
    left = [(-outer_width(x, z), float(z)) for z in zs[::-1]]
    right = [(outer_width(x, z), float(z)) for z in zs[1:]]
    outer = left + right
    # La abertura comienza a 14 mm: deja alma central suficiente para el encaje de 12 mm.
    inner_bottom = kz + 14
    iz = np.linspace(inner_bottom, ztop + 5, 36)
    ileft = [(-max(0., outer_width(x, z) - FRAME_THICKNESS), float(z)) for z in iz[::-1]]
    iright = [(max(0., outer_width(x, z) - FRAME_THICKNESS), float(z)) for z in iz]
    return outer, ileft + iright


def frame(x):
    outer, inner = frame_profile(x)
    base = cq.Workplane('YZ', origin=(float(x), 0, 0))
    shape = base.polyline(outer).close().extrude(2, both=True).val()
    opening = cq.Workplane('YZ', origin=(float(x), 0, 0)).polyline(inner).close().extrude(3, both=True).val()
    shape = shape.cut(opening)
    z = keel_z(x)
    # 6 mm desde el borde inferior: ranura complementaria a la de la falsa quilla.
    slot = box_at((6, SLOT_WIDTH, HALF_JOINT + .2), (float(x), 0, z + HALF_JOINT / 2 - .05))
    return shape.cut(slot)


def expanded_seat(shape, clearance=.25):
    """Offset sólido real: contiene la cuaderna, su abertura y sus ranuras."""
    from OCP.BRepOffsetAPI import BRepOffsetAPI_MakeOffsetShape
    from OCP.BRepOffset import BRepOffset_Skin
    from OCP.GeomAbs import GeomAbs_Intersection
    operation = BRepOffsetAPI_MakeOffsetShape()
    operation.PerformByJoin(shape.wrapped, clearance, 1e-6, BRepOffset_Skin,
                            False, False, GeomAbs_Intersection, False)
    result = cq.Shape.cast(operation.Shape())
    assert result.isValid() and result.Volume() > shape.Volume()
    return result


def inside(shape, point):
    return bool(shape.isInside(cq.Vector(*point), 1e-6))


print('Construyendo falsa quilla y 13 cuadernas…', flush=True)
keel = false_keel()
frames = [frame(float(x)) for x in STATIONS]
parts = [('Falsa quilla · 4 mm', keel)] + [(f'Cuaderna C{i+1:02d}', frames[i]) for i in range(13)]

checks = {'parameters': {}, 'parts': [], 'joint_probes': []}
checks['parameters'] = {
    'hull_length_mm': L,
    'clean_keel_mm': KEEL_CLEAN,
    'station_count': len(STATIONS),
    'station_spacing_mm': np.diff(STATIONS).tolist(),
    'C7_x_mm': float(STATIONS[6]),
    'C7_beam_mm': 2 * breadth(STATIONS[6]),
    'C7_main_deck_mm': deck_z(STATIONS[6]),
    'false_keel_thickness_mm': FALSE_KEEL_THICKNESS,
    'frame_thickness_mm': FRAME_THICKNESS,
    'slot_width_mm': SLOT_WIDTH,
    'joint_height_mm': JOINT_HEIGHT,
    'cut_depth_each_mm': HALF_JOINT,
    'cut_fraction_each': HALF_JOINT / JOINT_HEIGHT,
}
assert math.isclose(L, 504.9)
assert math.isclose(KEEL_CLEAN, 367.2)
assert len(STATIONS) == 13 and np.allclose(np.diff(STATIONS), 37.2)
assert math.isclose(STATIONS[6], 0, abs_tol=1e-9) and math.isclose(2 * breadth(0), 159.6)
assert math.isclose(deck_z(0), 88.5)
assert math.isclose(HALF_JOINT / JOINT_HEIGHT, .5)

for name, shape in parts:
    bb = shape.BoundingBox()
    assert shape.isValid(), name
    assert shape.Volume() > 0, name
    if name.startswith('Falsa'):
        assert math.isclose(bb.ylen, 4.0, abs_tol=1e-6), bb.ylen
        assert math.isclose(bb.xlen, 504.9, abs_tol=1e-5), bb.xlen
    else:
        assert math.isclose(bb.xlen, 4.0, abs_tol=1e-6), (name, bb.xlen)
    checks['parts'].append({'name': name, 'valid': shape.isValid(), 'volume_mm3': shape.Volume(),
                            'bounds_mm': [[bb.xmin, bb.ymin, bb.zmin], [bb.xmax, bb.ymax, bb.zmax]]})

# Comprobación física de cada ranura sobre el sólido, no sólo de sus parámetros.
for i, x in enumerate(STATIONS):
    z = keel_z(x)
    f = frames[i]
    probes = {
        'keel_lower_tongue_present': inside(keel, (x, 0, z + 3)),
        'keel_upper_slot_empty': not inside(keel, (x, 0, z + 9)),
        'frame_lower_slot_empty': not inside(f, (x, 0, z + 3)),
        'frame_upper_tongue_present': inside(f, (x, 0, z + 9)),
        'slot_x_width_minus_side': not inside(keel, (x + SLOT_WIDTH / 2 - .05, 0, z + 9)),
        'slot_x_width_plus_side': not inside(keel, (x - SLOT_WIDTH / 2 + .05, 0, z + 9)),
        'keel_material_beyond_slot': inside(keel, (x + SLOT_WIDTH / 2 + .15, 0, keel_z(x + SLOT_WIDTH / 2 + .15) + 9)),
        'frame_material_beyond_slot': inside(f, (x, SLOT_WIDTH / 2 + .15, z + 3)),
    }
    assert all(probes.values()), (i + 1, probes)
    checks['joint_probes'].append({'station': f'C{i+1:02d}', 'x_mm': float(x), 'keel_z_mm': float(z), **probes})

checks['dowel_holes'] = []
for x in DOWEL_X:
    z = keel_z(x) + DOWEL_Z_OFFSET
    probe = {'x_mm': float(x), 'z_mm': float(z),
             'bore_empty': not inside(keel, (x, 0, z)),
             'rim_material_above': inside(keel, (x, 0, z + 1.8))}
    assert all(v for k, v in probe.items() if k.endswith(('empty', 'above'))), probe
    checks['dowel_holes'].append(probe)

assembly = cq.Assembly(name='San Bartolome - estructura C1-C13')
assembly.add(keel, name='Falsa quilla - 4 mm', color=cq.Color(.30, .15, .07))
for i, f in enumerate(frames):
    assembly.add(f, name=f'Cuaderna C{i+1:02d}', color=cq.Color(.62, .39, .19))
assembly.save(str(STEP_PATH))
assembly.export(str(GLB_PATH))

manifest = []
for part_index, (name, shape) in enumerate(parts):
    filename = name.replace(' · ', '_').replace(' ', '_') + '.stl'
    cq.exporters.export(shape, str(STL / filename), tolerance=.06, angularTolerance=.12)
    mesh = trimesh.load(STL / filename)
    assert mesh.is_watertight and mesh.is_volume and np.isfinite(mesh.vertices).all(), name
    clearance_file = None
    if name.startswith('Falsa'):
        step, explode, path = '0a · Falsa quilla', (0, 0, -45), None
    else:
        step, explode, path = '0b · Cuadernas', (0, 0, 90), [(0, 0, 70)]
        clearance_file = f'alojamiento_C{part_index:02d}.stl'
        clearance_shape = expanded_seat(shape, .25)
        assert clearance_shape.isValid() and clearance_shape.Volume() > 0
        cq.exporters.export(clearance_shape, str(CLEARANCE / clearance_file), tolerance=.06, angularTolerance=.12)
        clearance_mesh = trimesh.load(CLEARANCE / clearance_file)
        assert clearance_mesh.is_watertight and clearance_mesh.is_volume
        remainder = mesh_difference([mesh, clearance_mesh], engine='manifold')
        outside_volume = abs(float(remainder.volume)) if len(remainder.faces) else 0.
        try:
            cad_outside_volume = abs(float(shape.cut(clearance_shape).Volume()))
        except ValueError as exc:
            if 'Null TopoDS_Shape' not in str(exc):
                raise
            cad_outside_volume = 0.
        print('Contención', name, 'CAD', cad_outside_volume, 'malla', outside_volume, flush=True)
        assert cad_outside_volume < .01 and outside_volume < .05, (name, cad_outside_volume, outside_volume)
    manifest.append({'name': name, 'file': filename, 'clearance_file': clearance_file, 'step': step, 'explode': explode, 'path': path,
                     'stl_watertight': bool(mesh.is_watertight), 'triangles': len(mesh.faces),
                     'outside_clearance_mm3': outside_volume if clearance_file else None})

# Reimportación STEP: 14 sólidos válidos y dimensiones conservadas.
reopened = cq.importers.importStep(str(STEP_PATH))
solids = reopened.solids().vals()
assert len(solids) == 14, len(solids)
assert all(s.isValid() and s.Volume() > 0 for s in solids)
raw = GLB_PATH.read_bytes()
magic, version, total = struct.unpack_from('<4sII', raw, 0)
jlen, jtype = struct.unpack_from('<II', raw, 12)
gltf = json.loads(raw[20:20+jlen])
node_names = {n.get('name') for n in gltf.get('nodes', []) if 'mesh' in n}
expected_names = {name.replace(' · ', ' - ') for name, _ in parts}
assert expected_names.issubset(node_names), (expected_names - node_names)

checks['exports'] = {
    'step': {'path': STEP_PATH.name, 'reopened_solids': len(solids), 'all_valid': True},
    'glb': {'path': GLB_PATH.name, 'named_mesh_nodes': len(node_names), 'required_names_present': True},
    'stl': {'count': len(manifest), 'all_watertight': True, 'units': 'mm'},
}
(OUT / 'estructura_montaje.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

# Revisión CAD con VTK OffScreenRendering de la geometría generada.
def add_shape_actor(renderer, shape, color):
    vertices, triangles = shape.tessellate(.18, .18)
    points = vtk.vtkPoints()
    for v in vertices:
        points.InsertNextPoint(v.x, v.y, v.z)
    cells = vtk.vtkCellArray()
    for tri in triangles:
        cell = vtk.vtkTriangle()
        for k, index in enumerate(tri):
            cell.GetPointIds().SetId(k, index)
        cells.InsertNextCell(cell)
    poly = vtk.vtkPolyData()
    poly.SetPoints(points)
    poly.SetPolys(cells)
    normals = vtk.vtkPolyDataNormals()
    normals.SetInputData(poly)
    normals.SetFeatureAngle(45)
    mapper = vtk.vtkPolyDataMapper()
    mapper.SetInputConnection(normals.GetOutputPort())
    actor = vtk.vtkActor()
    actor.SetMapper(mapper)
    actor.GetProperty().SetColor(*color)
    actor.GetProperty().SetRoughness(.72)
    renderer.AddActor(actor)


def render(path, camera_position, focal, parallel_scale):
    renderer = vtk.vtkRenderer()
    renderer.SetBackground(.88, .88, .85)
    add_shape_actor(renderer, keel, (.30, .15, .07))
    for f in frames:
        add_shape_actor(renderer, f, (.62, .39, .19))
    window = vtk.vtkRenderWindow()
    window.SetOffScreenRendering(1)
    window.SetSize(1200, 900)
    window.AddRenderer(renderer)
    camera = renderer.GetActiveCamera()
    camera.SetPosition(*camera_position)
    camera.SetFocalPoint(*focal)
    camera.SetViewUp(0, 0, 1)
    camera.ParallelProjectionOn()
    camera.SetParallelScale(parallel_scale)
    renderer.ResetCameraClippingRange()
    window.Render()
    image = vtk.vtkWindowToImageFilter()
    image.SetInput(window)
    image.Update()
    writer = vtk.vtkPNGWriter()
    writer.SetFileName(str(path))
    writer.SetInputConnection(image.GetOutputPort())
    writer.Write()
    window.Finalize()

render(OUT / '01 · estructura completa.png', (610, -720, 500), (0, 0, 55), 310)
render(OUT / '02 · encajes y cuaderna maestra.png', (170, -300, 185), (0, 0, 46), 130)
checks['visual_review'] = {'renderer': 'CadQuery tessellation + VTK OffScreenRendering',
                           'views': ['01 · estructura completa.png', '02 · encajes y cuaderna maestra.png']}
(REPORT / 'validacion_estructura.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'parts': len(parts), 'step_solids': len(solids), 'glb_nodes': len(node_names),
                  'stl_watertight': len(manifest), 'joint_checks': len(checks['joint_probes'])}, ensure_ascii=False, indent=2))
