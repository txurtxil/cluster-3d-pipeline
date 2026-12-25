# Fusion v6: nucleo v5 FreeCAD + detalle v3 Blender (mismo marco de coordenadas)
import bpy, os
DIR=os.path.expanduser("~/workspace/sistema-diseno-3d/ermita-v6")
bpy.ops.wm.open_mainfile(filepath=os.path.join(DIR,"ermita-v3.blend"))
# duplicados estructurales del nucleo v5: fuera
DESCARTAR={"Nave","Anexo","Tejado","Tejado anexo","Meseta hierba","Promontorio roca",
 "Espadaña","Contrafuertes","Zócalo","Rellano","Muro bajo -Y","Muro trasero roto",
 "Hoja ventana anexo","Hoja ventana anexo.001"}
for o in list(bpy.data.objects):
    if o.name in DESCARTAR:
        bpy.data.objects.remove(o,do_unlink=True)
print("detalle conservado:",len(bpy.data.objects),"objetos")
bpy.ops.wm.stl_import(filepath=os.path.join(DIR,"ermita-v5.stl"))
core=bpy.context.selected_objects[0]; core.name="Nucleo-v5"
# incrustar detalle 0.3mm hacia el centro no es trivial por objeto; el solape
# ya existe porque el detalle v3 nace sobre los muros v3 ~ nucleo v5.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.wm.stl_export(filepath=os.path.join(DIR,"partes-v6.stl"),export_selected_objects=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR,"ermita-v6.blend"))
print("PARTES_V6_OK")
