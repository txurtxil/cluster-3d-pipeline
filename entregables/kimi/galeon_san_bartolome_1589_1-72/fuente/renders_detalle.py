# -*- coding: utf-8 -*-
"""Primeros planos de verificación de la fuente Blender final."""
from pathlib import Path
import bpy
from mathutils import Vector

MODEL=Path('/mnt/agents/output/modelo')
RENDER=MODEL/'renders'
bpy.ops.wm.open_mainfile(filepath=str(MODEL/'Galeón San Bartolomé 1589 · fuente.blend'))
scene=bpy.context.scene
scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=32
scene.render.resolution_x=1100; scene.render.resolution_y=850; scene.render.resolution_percentage=100
scene.view_settings.view_transform='AgX'
try:scene.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
scene.view_settings.exposure=-.25
world=bpy.data.worlds.new('Estudio de detalles'); world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.28,.28,.28,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.4
scene.world=world

def area(name,loc,power,size,target):
    data=bpy.data.lights.new(name,'AREA'); data.energy=power; data.shape='DISK'; data.size=size
    obj=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(obj); obj.location=loc
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
area('Luz principal',(.28,-.38,.55),22,.4,(0,0,.15))
area('Luz de popa',(-.48,.30,.38),16,.35,(-.2,0,.12))
area('Luz de proa',(.45,.28,.34),14,.3,(.2,0,.08))
camd=bpy.data.cameras.new('Cámara de detalle'); cam=bpy.data.objects.new('Cámara de detalle',camd)
bpy.context.collection.objects.link(cam); scene.camera=cam; camd.type='ORTHO'; camd.clip_start=.002; camd.clip_end=10

def render(label,loc,target,scale):
    cam.location=loc; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); camd.ortho_scale=scale
    scene.render.filepath=str(RENDER/f'{label}.png'); bpy.ops.render.render(write_still=True)

render('04 · ancla y trincas de estribor',(.255,.245,.155),(.162,.060,.074),.165)
render('05 · espejo guardatimones y galería',(-.455,-.245,.225),(-.247,0,.122),.235)
render('06 · tajamar beque y bauprés',(.435,-.245,.205),(.238,0,.079),.245)
render('07 · bote y cunas sobre el arrufo',(.035,-.215,.290),(-.047,0,.103),.185)
# Comparación específica del forro, sin que la arboladura oculte el costado.
hidden=[]
for ob in scene.objects:
    step=str(ob.get('paso_montaje',''))
    if step.startswith(('4','6')) or step.startswith('7'):
        hidden.append((ob,ob.hide_render)); ob.hide_render=True
scene.render.resolution_x=1600; scene.render.resolution_y=760
render('08 · forro lateral de estribor',(0,.85,.108),(0,0,.080),.585)
scene.render.resolution_x=1400; scene.render.resolution_y=900
render('09 · tracas cintas y portas',(-.02,.52,.090),(-.02,0,.064),.265)
for ob,state in hidden:ob.hide_render=state
print('Primeros planos generados.')
