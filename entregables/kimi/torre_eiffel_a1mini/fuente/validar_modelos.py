import os, json, struct, zipfile
import xml.etree.ElementTree as ET
import numpy as np
import trimesh
OUT='/mnt/agents/output/model'
CHECK='/mnt/agents/output/checks'
stl_path=os.path.join(OUT,'Torre Eiffel - A1 mini.stl')
tmf_path=os.path.join(OUT,'Torre Eiffel - A1 mini.3mf')
glb_path=os.path.join(OUT,'Torre Eiffel - A1 mini.glb')
model=trimesh.load(stl_path,force='mesh',process=True)
model.units='mm'
model.metadata['name']='Torre Eiffel - A1 mini'
scene=trimesh.Scene()
scene.add_geometry(model,geom_name='Torre Eiffel - A1 mini',node_name='Torre Eiffel - A1 mini')
scene.export(tmf_path)
report={'stl':{},'3mf':{},'glb':{}}
report['stl']={'bytes':os.path.getsize(stl_path),'triangles':len(model.faces),'vertices':len(model.vertices),'dimensions_mm':model.extents.tolist(),'watertight':bool(model.is_watertight),'winding_consistent':bool(model.is_winding_consistent),'components':len(model.split(only_watertight=False)),'volume_mm3':float(model.volume),'finite':bool(np.isfinite(model.vertices).all()),'z_min':float(model.bounds[0,2])}
assert model.is_watertight and model.is_winding_consistent
assert len(model.split(only_watertight=False))==1
assert np.isfinite(model.vertices).all()
assert np.all(model.extents<=np.array([180,180,180]))
with zipfile.ZipFile(tmf_path) as z:
    bad=z.testzip(); names=z.namelist()
    xml=z.read('3D/3dmodel.model')
    root=ET.fromstring(xml)
    ns={'m':'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'}
    unit=root.attrib.get('unit')
    objects=root.findall('.//m:object',ns)
    builds=root.findall('.//m:build/m:item',ns)
    vertices=root.findall('.//m:mesh/m:vertices/m:vertex',ns)
    triangles=root.findall('.//m:mesh/m:triangles/m:triangle',ns)
    rels=z.read('_rels/.rels').decode('utf-8')
    ct=z.read('[Content_Types].xml').decode('utf-8')
report['3mf']={'bytes':os.path.getsize(tmf_path),'zip_ok':bad is None,'entries':names,'unit':unit,'objects':len(objects),'build_items':len(builds),'vertices':len(vertices),'triangles':len(triangles),'content_types_ok':'Extension="model"' in ct and '3dmanufacturing-3dmodel+xml' in ct,'relationships_ok':'3dmodel.model' in rels}
assert bad is None and unit=='millimeter' and len(builds)==1 and len(objects)==1 and len(triangles)>0
assert report['3mf']['content_types_ok'] and report['3mf']['relationships_ok']
re=trimesh.load(tmf_path,force='scene')
rm=re.dump(concatenate=True)
report['3mf'].update({'reopen_dimensions_mm':rm.extents.tolist(),'reopen_watertight':bool(rm.is_watertight),'reopen_components':len(rm.split(only_watertight=False)),'reopen_volume_mm3':float(rm.volume)})
assert np.allclose(rm.extents,model.extents,atol=0.002)
assert rm.is_watertight and len(rm.split(only_watertight=False))==1
# GLB: contenedor, JSON, recursos y geometria reimportada.
data=open(glb_path,'rb').read(); magic,ver,total=struct.unpack_from('<4sII',data,0)
assert magic==b'glTF' and ver==2 and total==len(data)
json_len,json_type=struct.unpack_from('<I4s',data,12)
g=json.loads(data[20:20+json_len])
external=[]
for b in g.get('buffers',[]):
    if 'uri' in b: external.append(b['uri'])
for im in g.get('images',[]):
    if 'uri' in im: external.append(im['uri'])
gs=trimesh.load(glb_path,force='scene')
gm=gs.dump(concatenate=True)
report['glb']={'bytes':len(data),'scenes':len(g.get('scenes',[])),'nodes':len(g.get('nodes',[])),'meshes':len(g.get('meshes',[])),'mesh_names':[m.get('name') for m in g.get('meshes',[])],'primitives_per_mesh':[len(m.get('primitives',[])) for m in g.get('meshes',[])],'materials':len(g.get('materials',[])),'external_resources':external,'up_axis':g.get('asset',{}).get('extras',{}).get('up_axis'),'dimensions_m_y_up':gm.extents.tolist(),'triangles':len(gm.faces),'finite':bool(np.isfinite(gm.vertices).all())}
assert not external and report['glb']['up_axis']=='y'
assert len(g.get('meshes',[]))==1 and len(g.get('materials',[]))>=1
assert np.allclose(sorted(gm.extents),sorted(model.extents*0.001),atol=0.000002)
assert np.isfinite(gm.vertices).all()
with open(os.path.join(CHECK,'validacion_formatos.json'),'w') as f: json.dump(report,f,indent=2,ensure_ascii=False)
print(json.dumps(report,indent=2,ensure_ascii=False))
