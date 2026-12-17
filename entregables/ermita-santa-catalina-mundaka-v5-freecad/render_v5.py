import bpy, math, os, time
from mathutils import Vector
t0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
stl=os.path.expanduser("~/muse-work/ermita-v5/ermita-santa-catalina-mundaka-v5.stl")
bpy.ops.wm.stl_import(filepath=stl)
obj=bpy.context.selected_objects[0]
mat=bpy.data.materials.new("Piedra"); mat.use_nodes=True
bsdf=mat.node_tree.nodes["Principled BSDF"]
bsdf.inputs["Base Color"].default_value=(0.55,0.52,0.47,1)
bsdf.inputs["Roughness"].default_value=0.9
obj.data.materials.append(mat)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE"
scene.render.resolution_x=1920; scene.render.resolution_y=1080
world=bpy.data.worlds.new("W"); scene.world=world; world.use_nodes=True
world.node_tree.nodes["Background"].inputs[0].default_value=(0.62,0.74,0.88,1)
world.node_tree.nodes["Background"].inputs[1].default_value=0.7
bpy.ops.object.light_add(type="SUN", location=(140,-90,220),
    rotation=(math.radians(55),math.radians(-15),math.radians(35)))
bpy.context.object.data.energy=3.0
cam_data=bpy.data.cameras.new("Cam"); cam_data.lens=46; cam_data.clip_end=2000
cam=bpy.data.objects.new("Cam",cam_data); scene.collection.objects.link(cam)
scene.camera=cam
def look(cam, loc, target=(0,0,38)):
    cam.location=loc
    d=Vector(target)-Vector(loc)
    cam.rotation_euler=d.to_track_quat("-Z","Y").to_euler()
out=os.path.expanduser("~/muse-work/ermita-v5/renders"); os.makedirs(out,exist_ok=True)
for name,loc in (("01-frontal-tres-cuartos",(230,-230,150)),("02-frontal",(330,0,70))):
    look(cam,loc)
    scene.render.filepath=os.path.join(out,name+".png")
    bpy.ops.render.render(write_still=True)
    print("render",name,f"{time.time()-t0:.1f}s")
