# Renders Eevee 1920x1080 desde STL por pieza (colores por grupo, como archivado)
import bpy, os, math
from mathutils import Vector
BASE = os.path.expanduser("~/muse-work/galeon-stp-completo/entrega")
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()
COLORS = {'casco': (0.61, 0.39, 0.22), 'nogal': (0.54, 0.33, 0.18), 'claro': (0.73, 0.51, 0.31),
          'cubierta': (0.79, 0.60, 0.38), 'oscuro': (0.21, 0.15, 0.11), 'oro': (0.71, 0.54, 0.24),
          'bronce': (0.50, 0.44, 0.27), 'hierro': (0.20, 0.23, 0.24), 'cuerda': (0.42, 0.36, 0.26),
          'vela': (0.85, 0.79, 0.64), 'rojo': (0.66, 0.20, 0.16), 'amarillo': (0.84, 0.68, 0.23),
          'blanco': (0.91, 0.88, 0.81), 'base': (0.29, 0.16, 0.11)}
def mat(key):
    if key in bpy.data.materials: return bpy.data.materials[key]
    m = bpy.data.materials.new(key); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    c = COLORS[key]
    bs.inputs['Base Color'].default_value = tuple(v**2.2 for v in c) + (1,)
    bs.inputs['Roughness'].default_value = 0.45 if key in ('oro', 'bronce', 'hierro') else 0.7
    if key in ('oro', 'bronce', 'hierro'): bs.inputs['Metallic'].default_value = 0.6
    return m
def color_for(name):
    n = name.lower()
    if n.startswith('peana'): return 'base'
    if n.startswith('casco'): return 'casco'
    if n.startswith('cubierta') or n.startswith('enjaretado') or n.startswith('bote'): return 'cubierta'
    if n.startswith('canon'): return 'bronce'
    if n.startswith('ancla') or n.startswith('timon'): return 'hierro'
    if n.startswith('estays'): return 'cuerda'
    if n.startswith('bandera') or n.startswith('pabellon'): return 'blanco'
    if n.startswith('farol'): return 'amarillo'
    if n.startswith('espejo'): return 'nogal'
    if n.startswith('cuaderna') or n.startswith('falsa') or n.startswith('pasador'): return 'claro'
    if n.startswith('balaustrada'): return 'claro'
    return 'nogal'
for fn in sorted(os.listdir(BASE + '/parts_stl')):
    if not fn.endswith('.stl'): continue
    bpy.ops.wm.stl_import(filepath=BASE + '/parts_stl/' + fn)
    ob = bpy.context.selected_objects[0]
    ob.name = fn[:-4]
    ob.scale = (0.001, 0.001, 0.001)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(scale=True)
    ob.data.materials.append(mat(color_for(fn)))
print('objetos', len(bpy.data.objects))
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1920; scene.render.resolution_y = 1080
scene.render.resolution_percentage = 100
world = bpy.data.worlds['World']; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.82, 0.90, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 0.9
bpy.ops.object.light_add(type='SUN', location=(2, -3, 4))
sun = bpy.context.object; sun.data.energy = 3.0
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
bpy.ops.object.camera_add()
cam = bpy.context.object; scene.camera = cam
cam.data.lens = 42
center = Vector((0.075, 0, 0.255))
views = {'tres-cuartos': Vector((0.82, -0.92, 0.55)),
         'proa': Vector((1.25, -0.45, 0.42)),
         'popa': Vector((-1.18, -0.52, 0.50)),
         'lateral': Vector((0.075, -1.38, 0.30))}
for name, pos in views.items():
    cam.location = pos
    direction = center - pos
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = BASE + '/render-' + name + '.png'
    bpy.ops.render.render(write_still=True)
    print('render', name, os.path.getsize(scene.render.filepath))
