import bpy, math, os, struct, json
from mathutils import Vector
OUT='/mnt/agents/output/model'; CHECK='/mnt/agents/output/checks'
NAME='Ermita Santa Catalina Mundaka - A1 mini'
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
bpy.ops.wm.stl_import(filepath=os.path.join(OUT,NAME+'.stl'))
obj=bpy.context.object; obj.name='Ermita_Santa_Catalina_Mundaka'; obj.data.name='Ermita_Mundaka_malla_completa'
obj.scale=(0.001,0.001,0.001); bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
for p in obj.data.polygons: p.use_smooth=False

def linear(c): return c/12.92 if c<=0.04045 else ((c+0.055)/1.055)**2.4
def material(name,hexcolor,rough=0.7):
    rgb=[linear(int(hexcolor[i:i+2],16)/255) for i in (1,3,5)]
    m=bpy.data.materials.new(name); m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF'); bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    return m
mats=[material('Mamposteria arena','#C7B28A'),material('Silleria gris','#8E8B7D'),material('Teja terracota','#A65336'),material('Base piedra','#74776E'),material('Fondo de vanos','#514A40')]
for m in mats: obj.data.materials.append(m)
# Colores por posicion y orientacion; el 3MF permanece monocromo.
obj.data.update()
for p in obj.data.polygons:
    c=p.center*1000; n=p.normal; x,y,z=c.x,c.y,c.z
    idx=0
    if z<=2.45: idx=3
    elif (z>=70 or (y>=39 and 45<z<58.5)) and n.z>0.24: idx=2
    elif z>100 or (abs(x)>45.55 and z<72) or (y<-68 and abs(x)>41.5) or (x>34 and y>43 and z<26): idx=1
    if 39<y<43 and abs(x)<7 and 48<z<65: idx=1
    if y<-69.8 and abs(x)<6.5 and 13.5<z<41.0: idx=4
    if -71<y<-67.5 and abs(x)<2.0 and 109<z<114: idx=4
    p.material_index=idx
obj['unidades']='m'; obj['escala']='1:120 aproximadamente'; obj['proceso']='FDM, boquilla 0.4 mm'
obj['referencia']='Ermita de Santa Catalina de Mundaka; planta 16.90 x 10.85 m'
scene=bpy.context.scene; scene.unit_settings.system='METRIC'; scene.unit_settings.length_unit='MILLIMETERS'
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=48
scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(0.72,0.79,0.88,1)
scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=0.45
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,-0.00025))
plane=bpy.context.object; plane.name='Suelo_solo_render'; plane.data.materials.append(material('Fondo marfil','#D8D4C8',0.85))
def light(name,loc,power,size):
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.name=name
    l.data.energy=power; l.data.shape='DISK'; l.data.size=size
    l.rotation_euler=(Vector((0,0,0.05))-l.location).to_track_quat('-Z','Y').to_euler()
light('Luz_principal',(0.16,-0.20,0.28),0.85,0.18)
light('Luz_lateral',(-0.15,-0.02,0.17),0.45,0.14)
light('Luz_trasera',(0.03,0.16,0.25),0.65,0.13)
bpy.ops.object.light_add(type='SUN',location=(0,-0.2,0.3))
sun=bpy.context.object; sun.data.energy=1.25; sun.rotation_euler=(math.radians(25),math.radians(-20),math.radians(-35))
bpy.ops.object.camera_add(location=(0.19,-0.25,0.18))
cam=bpy.context.object; scene.camera=cam; cam.data.type='ORTHO'; cam.data.ortho_scale=0.222; cam.data.clip_start=0.001; cam.data.clip_end=10

def shot(filename,loc,target,scale,res=(1100,1000)):
    cam.location=loc; target=Vector(target)
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler(); cam.data.ortho_scale=scale
    scene.render.resolution_x=res[0]; scene.render.resolution_y=res[1]; scene.render.resolution_percentage=100
    scene.render.filepath=os.path.join(CHECK,filename); bpy.ops.render.render(write_still=True)
shot('ermita_general.png',(0.19,-0.25,0.18),(0,0,0.058),0.222)
shot('ermita_frontal.png',(0,-0.32,0.072),(0,-0.03,0.064),0.170,(950,1050))
shot('ermita_trasera.png',(0.18,0.24,0.16),(0,0.02,0.055),0.215)
shot('ermita_detalle.png',(0.10,-0.19,0.095),(0,-0.071,0.047),0.100,(1100,900))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT,'Ermita Santa Catalina Mundaka - fuente.blend'))
bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
path=os.path.join(OUT,NAME+'.glb')
bpy.ops.export_scene.gltf(filepath=path,export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=True)
data=open(path,'rb').read(); magic,ver,total=struct.unpack_from('<4sII',data,0); json_len,json_type=struct.unpack_from('<I4s',data,12)
gltf=json.loads(data[20:20+json_len]); gltf.setdefault('asset',{}).setdefault('extras',{})['up_axis']='y'
js=json.dumps(gltf,separators=(',',':'),ensure_ascii=False).encode('utf-8'); js+=b' '*((4-len(js)%4)%4)
rest=data[20+json_len:]; out=struct.pack('<4sII',b'glTF',2,12+8+len(js)+len(rest))+struct.pack('<I4s',len(js),b'JSON')+js+rest
open(path,'wb').write(out)
print('GLB',os.path.getsize(path),'bytes; dimensiones m',tuple(obj.dimensions))
