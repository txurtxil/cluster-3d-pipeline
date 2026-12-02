# -*- coding: utf-8 -*-
from pathlib import Path
import json, zipfile, struct, itertools, math, io
from PIL import Image
import numpy as np
import trimesh
from trimesh.boolean import intersection
import bpy
from mathutils.bvhtree import BVHTree
import xml.etree.ElementTree as ET

ROOT=Path('/mnt/agents/output'); MODEL=ROOT/'modelo'; REPORT=MODEL/'informes'
P3=MODEL/'Galeón San Bartolomé 1589 · escala 1-72.3mf'; GLB=ROOT/'Galeón San Bartolomé 1589.glb'
records=json.loads((REPORT/'piezas_y_montaje.json').read_text(encoding='utf-8'))
index=json.loads((REPORT/'indice_stl.json').read_text(encoding='utf-8'))
results={'stl':[], '3mf':{}, 'glb':{}, 'assembly_paths':[], 'final_surface_overlaps':[]}

# STL: reapertura individual, unidades mm, dimensiones y cierre.
for item in index:
    p=MODEL/'stl'/item['file']; m=trimesh.load(p)
    dims=(m.bounds[1]-m.bounds[0]).tolist(); expected=item['dimensions_mm']
    err=float(np.max(np.abs(np.array(dims)-np.array(expected))))
    ok=bool(len(m.faces)>0 and np.isfinite(m.vertices).all() and m.is_watertight and m.is_volume and m.volume>0 and err<.02)
    results['stl'].append({'part':item['part'],'file':item['file'],'triangles':len(m.faces),'watertight':bool(m.is_watertight),'positive_volume':bool(m.is_volume and m.volume>0),'finite':bool(np.isfinite(m.vertices).all()),'dimension_error_mm':err,'status':'pass' if ok else 'fail'})

# 3MF: paquete, XML, unidades, referencias y reapertura con geometría.
with zipfile.ZipFile(P3) as z:
    bad=z.testzip(); names=set(z.namelist()); xml=z.read('3D/3dmodel.model'); root=ET.fromstring(xml)
    ns={'c':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    objs=root.findall('.//c:resources/c:object',ns); items=root.findall('.//c:build/c:item',ns)
    ids={o.attrib['id'] for o in objs}; refs=[i.attrib['objectid'] for i in items]
    results['3mf']={'zip_integrity':bad is None,'required_parts':{'[Content_Types].xml' in names,'_rels/.rels' in names,'3D/3dmodel.model' in names},'unit':root.attrib.get('unit'),'objects':len(objs),'build_items':len(items),'all_build_refs_valid':all(r in ids for r in refs)}
scene=trimesh.load(P3)
source_min=np.min([r['bounds_mm'][0] for r in records],axis=0); source_max=np.max([r['bounds_mm'][1] for r in records],axis=0)
bounds_error=float(np.max(np.abs(scene.bounds-np.array([source_min,source_max]))))
results['3mf'].update({'reopened_parts':len(scene.geometry),'all_reopened_watertight':all(m.is_watertight for m in scene.geometry.values()),'all_positive_volumes':all(m.is_volume and m.volume>0 for m in scene.geometry.values()),'bounds_mm':scene.bounds.tolist(),'bounds_error_mm':bounds_error})
results['3mf']['status']='pass' if (results['3mf']['zip_integrity'] and results['3mf']['unit']=='millimeter' and results['3mf']['objects']==len(records) and results['3mf']['all_build_refs_valid'] and results['3mf']['all_reopened_watertight'] and results['3mf']['all_positive_volumes'] and bounds_error<.02) else 'fail'

# GLB: contenedor, asset, correspondencia estricta de nodos y dimensiones en metros.
raw=GLB.read_bytes(); magic,ver,total=struct.unpack_from('<III',raw,0); jl,jt=struct.unpack_from('<II',raw,12); gj=json.loads(raw[20:20+jl])
node_names=[n.get('name') for n in gj.get('nodes',[]) if 'mesh' in n]; expected=[r['name'] for r in records]
results['glb']={'valid_header':magic==0x46546C67 and ver==2 and total==len(raw),'asset':gj.get('asset'),'scene_count':len(gj.get('scenes',[])),'mesh_nodes':len(node_names),'meshes':len(gj.get('meshes',[])),'materials':len(gj.get('materials',[])),'missing_parts':sorted(set(expected)-set(node_names)),'unexpected_parts':sorted(set(node_names)-set(expected)),'primitives_per_part':{n['name']:len(gj['meshes'][n['mesh']]['primitives']) for n in gj['nodes'] if 'mesh' in n},'file_bytes':len(raw),'external_buffers':[b for b in gj.get('buffers',[]) if 'uri' in b],'external_textures':[i for i in gj.get('images',[]) if 'uri' in i]}
bin_start=20+jl+8; texture_sizes=[]
for image in gj.get('images',[]):
    if 'bufferView' in image:
        view=gj['bufferViews'][image['bufferView']]; start=bin_start+view.get('byteOffset',0)
        with Image.open(io.BytesIO(raw[start:start+view['byteLength']])) as im:texture_sizes.append(list(im.size))
results['glb']['embedded_texture_images']=len(texture_sizes); results['glb']['texture_resolutions']=texture_sizes
results['glb']['all_primitives_have_uv']=all('TEXCOORD_0' in p['attributes'] for m in gj.get('meshes',[]) for p in m['primitives'])
gs=trimesh.load(GLB)
source_dims=np.sort(source_max-source_min); glb_dims=np.sort(gs.bounds[1]-gs.bounds[0]); glb_dimension_error=float(np.max(np.abs(glb_dims-source_dims*.001)))
results['glb']['bounds_m']=gs.bounds.tolist(); results['glb']['scene_triangles']=int(sum(len(m.faces) for m in gs.geometry.values())); results['glb']['dimension_error_m']=glb_dimension_error
results['glb']['status']='pass' if (results['glb']['valid_header'] and not results['glb']['missing_parts'] and not results['glb']['unexpected_parts'] and not results['glb']['external_buffers'] and not results['glb']['external_textures'] and results['glb']['all_primitives_have_uv'] and glb_dimension_error<.00002 and gj.get('asset',{}).get('extras',{}).get('up_axis')=='y') else 'fail'

# Utilidades BVH sobre las mallas reabiertas del 3MF final.
def tree(mesh):
    return BVHTree.FromPolygons(np.asarray(mesh.vertices,dtype=float).tolist(),np.asarray(mesh.faces,dtype=np.int32).tolist(),all_triangles=True)
def moved(mesh,v):
    m=mesh.copy(); m.apply_translation(v); return m
def aabb_overlap(a,b,tol=.02):
    d=np.minimum(a.bounds[1],b.bounds[1])-np.maximum(a.bounds[0],b.bounds[0])
    return bool(np.all(d>tol))
meshes={name:scene.geometry[name] for name in scene.geometry}
base_trees={name:tree(m) for name,m in meshes.items()}
byname={r['name']:r for r in records}

# Interferencias superficiales en el estado final. El volumen de contacto se revisa aparte en las interfaces previstas.
for a,b in itertools.combinations(sorted(meshes),2):
    ma,mb=meshes[a],meshes[b]
    if not aabb_overlap(ma,mb):continue
    overlaps=base_trees[a].overlap(base_trees[b])
    if overlaps:
        results['final_surface_overlaps'].append({'a':a,'b':b,'triangle_pairs':len(overlaps),'step_a':byname[a]['step'],'step_b':byname[b]['step']})

# Volumen de cada contacto superficial: distingue contacto de penetración; su intención se revisa por interfaz.
for item in results['final_surface_overlaps']:
    try:
        common=intersection([meshes[item['a']],meshes[item['b']]],engine='manifold')
        item['intersection_volume_mm3']=abs(float(common.volume)) if len(common.faces) else 0.
        item['intersection_bounds_mm']=common.bounds.tolist() if len(common.faces) else None
        item['volume_status']='measured'
    except Exception as exc:
        item['volume_status']='unverified'; item['volume_error']=str(exc)

# Recorridos: cinco posiciones desde fuera de la pieza hasta su asiento, con las piezas previas presentes.
installed=[]
order=sorted(records,key=lambda r:(r['step'],r['name']))
for rec in order:
    name=rec['name']; path=rec.get('path')
    if not path:
        installed.append(name); continue
    path=np.array(path,float).reshape(-1,3)[0]
    poses=[0,.25,.5,.75,1.0]
    collisions=[]
    for t in poses:
        # path es el vector de separación: t=0 fuera; t=1 montada.
        mm=moved(meshes[name],path*(1-t)); tt=tree(mm) if installed else None
        for prev in installed:
            if not aabb_overlap(mm,meshes[prev]):continue
            ov=tt.overlap(base_trees[prev])
            if ov:collisions.append({'t':t,'previous_part':prev,'triangle_pairs':len(ov)})
    intermediate=[c for c in collisions if c['t']<1]
    results['assembly_paths'].append({'part':name,'path_mm':path.tolist(),'poses':poses,'intermediate_collisions':intermediate,'final_contacts':[c for c in collisions if c['t']==1],'status':'pass' if not intermediate else 'review'})
    installed.append(name)

results['summary']={'stl_pass':sum(r['status']=='pass' for r in results['stl']),'stl_total':len(results['stl']),'3mf_status':results['3mf']['status'],'glb_status':results['glb']['status'],'assembly_paths_pass':sum(r['status']=='pass' for r in results['assembly_paths']),'assembly_paths_total':len(results['assembly_paths']),'final_overlap_pairs':len(results['final_surface_overlaps']),'physical_print_test':'unverified','slicer_and_gcode':'not_executed'}
(REPORT/'validacion_final.json').write_text(json.dumps(results,ensure_ascii=False,indent=2,default=lambda o:sorted(o) if isinstance(o,set) else o.item() if hasattr(o,'item') else str(o)),encoding='utf-8')
(REPORT/'interferencias_volumen.json').write_text(json.dumps(results['final_surface_overlaps'],ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results['summary'],ensure_ascii=False,indent=2))
print('Recorridos a revisar:',[r['part'] for r in results['assembly_paths'] if r['status']!='pass'])
print('Pares con contacto/solape superficial final:',len(results['final_surface_overlaps']))
