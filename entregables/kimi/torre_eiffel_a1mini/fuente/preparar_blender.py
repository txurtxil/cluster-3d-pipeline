import bpy, math, os, struct, json
from mathutils import Vector
OUT='/mnt/agents/output/model'
CHECK='/mnt/agents/output/checks'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=os.path.join(OUT,'Torre Eiffel - A1 mini.stl'))
obj=bpy.context.object
obj.name='Torre_Eiffel_A1_mini'
obj.data.name='Torre_Eiffel_malla_completa'
# STL esta en mm; Blender y GLB trabajan aqui en metros.
obj.scale=(0.001,0.001,0.001)
bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for p in obj.data.polygons: p.use_smooth=True

def linear(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
hexcolor='#A96F3B'
rgb=[linear(int(hexcolor[i:i+2],16)/255) for i in (1,3,5)]
mat=bpy.data.materials.new('Bronce Eiffel')
mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['Base Color'].default_value=(*rgb,1)
bs.inputs['Metallic'].default_value=0.55
bs.inputs['Roughness'].default_value=0.36
obj.data.materials.append(mat)
obj['unidades']='m'
obj['altura_mm']=176.0
obj['proceso']='FDM, boquilla 0.4 mm'
# Modificador de normales para lectura limpia de la celosia.
try:
    wn=obj.modifiers.new('Normales ponderadas','WEIGHTED_NORMAL'); wn.keep_sharp=True; wn.weight=30
except Exception: pass

scene=bpy.context.scene
scene.unit_settings.system='METRIC'; scene.unit_settings.length_unit='MILLIMETERS'
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=48
scene.render.image_settings.file_format='PNG'
scene.render.film_transparent=False
scene.world.color=(0.12,0.12,0.12)
world=scene.world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.72,0.79,0.88,1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.45
# Suelo solo para render; no forma parte de los archivos de impresion.
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-0.00025))
plane=bpy.context.object; plane.name='Suelo_solo_render'
pm=bpy.data.materials.new('Fondo marfil'); pm.diffuse_color=(0.76,0.73,0.67,1); plane.data.materials.append(pm)

def light(name,loc,power,size):
    bpy.ops.object.light_add(type='AREA',location=loc)
    l=bpy.context.object; l.name=name; l.data.energy=power; l.data.shape='DISK'; l.data.size=size
    l.rotation_euler=(Vector((0,0,0.08))-l.location).to_track_quat('-Z','Y').to_euler()
light('Luz_principal',(0.16,-0.20,0.28),0.75,0.18)
light('Luz_lateral',(-0.15,-0.02,0.17),0.40,0.14)
light('Luz_trasera',(0.03,0.16,0.25),0.60,0.13)
bpy.ops.object.light_add(type='SUN',location=(0,-0.2,0.3))
sun=bpy.context.object; sun.name='Sol'; sun.data.energy=1.3; sun.rotation_euler=(math.radians(25),math.radians(-20),math.radians(-35))

bpy.ops.object.camera_add(location=(0.235,-0.30,0.205))
cam=bpy.context.object; cam.name='Camara_general'
target=Vector((0,0,0.087))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO'; cam.data.ortho_scale=0.205; cam.data.clip_start=0.001; cam.data.clip_end=10
scene.camera=cam
scene.render.resolution_x=1000; scene.render.resolution_y=1200; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
scene.render.filepath=os.path.join(CHECK,'torre_general.png')
bpy.ops.render.render(write_still=True)
# Vista frontal para comparar con la elevacion.
cam.location=(0,-0.34,0.091); target=Vector((0,0,0.088))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=0.193
scene.render.resolution_x=850; scene.render.resolution_y=1200
scene.render.filepath=os.path.join(CHECK,'torre_frontal.png'); bpy.ops.render.render(write_still=True)
# Detalle de arcos y primera plataforma.
cam.location=(0.095,-0.13,0.055); target=Vector((0,0,0.024))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=0.079
scene.render.resolution_x=1100; scene.render.resolution_y=900
scene.render.filepath=os.path.join(CHECK,'torre_detalle_arcos.png'); bpy.ops.render.render(write_still=True)
# Guardar maestro editable con materiales y luces.
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'Torre Eiffel - fuente.blend'))
# Exportar unicamente el modelo, sin suelo, camaras ni luces.
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT,'Torre Eiffel - A1 mini.glb'),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=True)
# Insertar metadato de eje en el recurso glTF (el exportador Blender produce Y-up).
p=os.path.join(OUT,'Torre Eiffel - A1 mini.glb')
data=open(p,'rb').read()
magic,ver,total=struct.unpack_from('<4sII',data,0)
json_len,json_type=struct.unpack_from('<I4s',data,12)
gltf=json.loads(data[20:20+json_len])
gltf.setdefault('asset',{}).setdefault('extras',{})['up_axis']='y'
js=json.dumps(gltf,separators=(',',':'),ensure_ascii=False).encode('utf-8')
js+=b' '*((4-len(js)%4)%4)
rest=data[20+json_len:]
out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+len(rest))+struct.pack('<I4s',len(js),b'JSON')+js+rest
open(p,'wb').write(out)
print('GLB exportado',os.path.getsize(p),'bytes')
print('Dimensiones Blender m',tuple(obj.dimensions))
