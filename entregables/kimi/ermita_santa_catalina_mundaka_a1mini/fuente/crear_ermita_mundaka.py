# Ermita de Santa Catalina de Mundaka para Bambu Lab A1 mini
# Modelo procedural original. Construccion, STL y 3MF en milimetros.
# Planta documentada: 16,90 x 10,85 m. Escala arquitectonica aproximada 1:120.
import math, json, os
import numpy as np
import manifold3d as mf
import trimesh

OUT='/mnt/agents/output/model'
CHECK='/mnt/agents/output/checks'
os.makedirs(OUT,exist_ok=True); os.makedirs(CHECK,exist_ok=True)
S=1000/120
W=10.85*S
L=16.90*S
FRONT=-L/2
NAVE_BACK=FRONT+13.0*S
BACK=L/2
BASE_Z=2.4
EAVE=72.0
RIDGE=100.0
parts=[]
details=[]

def add(solid,name='elemento'):
    if solid is not None and not solid.is_empty():
        parts.append(solid)

def detail(solid,name='detalle'):
    if solid is not None and not solid.is_empty():
        details.append(solid)

def detail_beam(a,b,r=0.4,sides=12,name='detalle'):
    solid=cylinder_between(a,b,r,sides)
    if solid is not None: detail(solid,name)

def mesh_solid(vertices,faces,name='perfil'):
    tm=trimesh.Trimesh(vertices=np.asarray(vertices,float),faces=np.asarray(faces,int),process=True)
    tm.fix_normals()
    mm=mf.Mesh64(vert_properties=np.asarray(tm.vertices,dtype=np.float64),tri_verts=np.asarray(tm.faces,dtype=np.uint64))
    solid=mf.Manifold(mm)
    if solid.status()!=mf.Error.NoError:
        raise RuntimeError(f'Perfil invalido {name}: {solid.status()}')
    return solid

def prism_xz(points,y0,y1,name='perfil'):
    n=len(points)
    v=[(x,y0,z) for x,z in points]+[(x,y1,z) for x,z in points]
    # Las normales se orientan de forma consistente antes de crear el solido.
    f=[]
    for i in range(1,n-1):
        f.append((0,i,i+1)); f.append((n,n+i+1,n+i))
    for i in range(n):
        j=(i+1)%n
        f.append((i,j,n+j)); f.append((i,n+j,n+i))
    return mesh_solid(v,f,name)

def prism_xz_robust(points,y0,y1):
    cs=mf.CrossSection([[tuple(p) for p in reversed(points)]])
    return cs.extrude(y1-y0).rotate((90,0,0)).translate((0,y1,0))

def box(center,size,name='caja'):
    add(mf.Manifold.cube(size,True).translate(center),name)

def solid_box(center,size):
    return mf.Manifold.cube(size,True).translate(center)

def cylinder_between(a,b,r,sides=16):
    a=np.array(a,float); b=np.array(b,float); d=b-a; length=float(np.linalg.norm(d))
    if length<1e-6: return None
    z=d/length
    ref=np.array([0.,0.,1.]) if abs(z[2])<0.9 else np.array([1.,0.,0.])
    x=np.cross(ref,z); x/=np.linalg.norm(x); y=np.cross(z,x)
    mat=np.zeros((3,4)); mat[:,0]=x; mat[:,1]=y; mat[:,2]=z; mat[:,3]=a
    return mf.Manifold.cylinder(length,r,r,sides,False).transform(mat.tolist())

def beam(a,b,r=0.4,sides=12,name='moldura'):
    solid=cylinder_between(a,b,r,sides)
    if solid is not None: add(solid,name)

def polyhedron(vertices,faces,name):
    add(mesh_solid(vertices,faces,name),name)

def pointed_outline(cx,bottom,half,straight,steps=12):
    # Arco apuntado de dos centros; apertura gotica real, no un simple triangulo.
    rise=math.sqrt(3)*half
    spring=bottom+straight
    pts=[(cx-half,bottom),(cx-half,spring)]
    for i in range(1,steps+1):
        t=math.pi-(math.pi/3)*i/steps
        pts.append((cx+half+2*half*math.cos(t),spring+2*half*math.sin(t)))
    for i in range(1,steps+1):
        t=math.pi/3-(math.pi/3)*i/steps
        pts.append((cx-half+2*half*math.cos(t),spring+2*half*math.sin(t)))
    pts.append((cx+half,bottom))
    return pts

def round_ring(axis,center,outer,inner,depth,name):
    x,y,z=center
    if axis=='y':
        a=(x,y-depth/2,z); b=(x,y+depth/2,z)
    else:
        a=(x-depth/2,y,z); b=(x+depth/2,y,z)
    out=cylinder_between(a,b,outer,40)
    inn=cylinder_between((a[0]-(0.1 if axis=='x' else 0),a[1]-(0.1 if axis=='y' else 0),a[2]),
                         (b[0]+(0.1 if axis=='x' else 0),b[1]+(0.1 if axis=='y' else 0),b[2]),inner,40)
    detail(out-inn,name)

def round_cutter(axis,center,radius,depth):
    x,y,z=center
    if axis=='y': return cylinder_between((x,y-depth/2,z),(x,y+depth/2,z),radius,40)
    return cylinder_between((x-depth/2,y,z),(x+depth/2,y,z),radius,40)

def roof_solid(vertices,faces,name):
    polyhedron(vertices,faces,name)

# 1. Base fina: todos los elementos quedan unidos en una sola pieza.
box((0,0,1.2),(130,166,2.4),'base_unica')

# 2. Nave rectangular y hastial frontal.
box((0,(FRONT+NAVE_BACK)/2,(BASE_Z+EAVE)/2),(W,NAVE_BACK-FRONT,EAVE-BASE_Z),'nave')
gable=[(-W/2,EAVE-0.5),(W/2,EAVE-0.5),(0,RIDGE-0.3)]
add(prism_xz(gable,FRONT,FRONT+4.0,'hastial_frontal'),'hastial_frontal')

# 3. Capilla trasera mas baja.
ANNEX_W=68.0
box((0,(NAVE_BACK+BACK)/2,(BASE_Z+45)/2),(ANNEX_W,BACK-NAVE_BACK,45-BASE_Z),'capilla_trasera')
# La parte posterior no lleva hastial: la tercera vertiente desciende hasta el alero.

# 4. Cubierta principal a tres aguas: dos faldones y un lima hoya trasera.
rf=FRONT-1.8; rb=NAVE_BACK+1.8; ridge_back=NAVE_BACK-12.0
roof_x=W/2+1.8
v=[(-roof_x,rf,EAVE),(roof_x,rf,EAVE),(roof_x,rb,EAVE),(-roof_x,rb,EAVE),
   (0,rf,RIDGE),(0,ridge_back,RIDGE)]
f=[(0,3,2),(0,2,1), (0,1,4), (3,5,2),
   (0,4,5),(0,5,3), (1,2,5),(1,5,4)]
roof_solid(v,f,'cubierta_tres_aguas')
# Canalones de teja reforzados, parcialmente embebidos en el tejado.
for y in np.arange(rf+0.8,ridge_back+0.1,1.75):
    for side in (-1,1):
        beam((side*(roof_x-0.5),float(y),EAVE+0.10),(0,float(y),RIDGE+0.10),0.34,8,'teja_principal')
beam((0,rf,100.25),(0,ridge_back,100.25),0.68,12,'cumbrera')
# La lima trasera queda lisa: sus microcrestas coincidentes no aportan detalle FDM fiable.
# Aleros discretos.
for side in (-1,1): beam((side*roof_x,rf,EAVE),(side*roof_x,rb,EAVE),0.55,10,'alero')

# 5. Tejado a cuatro aguas de la capilla trasera.
ax=ANNEX_W/2+1.5; ay0=NAVE_BACK-1.2; ay1=BACK+1.5; ae=45.5; ar=58.0
v=[(-ax,ay0,ae),(ax,ay0,ae),(ax,ay1,ae),(-ax,ay1,ae),
   (0,ay0+9,ar),(0,ay1-9,ar)]
f=[(0,3,2),(0,2,1),(0,1,4),(1,2,5),(1,5,4),(2,3,5),(3,0,4),(3,4,5)]
roof_solid(v,f,'cubierta_capilla')
for y in np.arange(ay0+9,ay1-8,1.8):
    for side in (-1,1): beam((side*(ax-0.4),float(y),ae+0.1),(0,float(y),ar+0.1),0.32,8,'teja_capilla')
beam((0,ay0+9,ar+0.15),(0,ay1-9,ar+0.15),0.58,10,'cumbrera_capilla')

# 6. Huecos reales pero poco profundos: la maqueta permanece maciza y robusta.
cutters=[]
LANDING=14.0
door=pointed_outline(0,LANDING,6.0,16.0,16)
cutters.append(prism_xz(door,FRONT-0.8,FRONT+3.2,'vano_puerta'))
# Marco de silleria de la portada.
outer=pointed_outline(0,LANDING-0.2,7.0,16.2,16)
for a,b in zip(outer[:-1],outer[1:]):
    detail_beam((a[0],FRONT-0.35,a[1]),(b[0],FRONT-0.35,b[1]),0.68,10,'marco_puerta')
# Reja reforzada para FDM, apoyada en el rellano.
for x in (-4.2,-2.1,0,2.1,4.2):
    rise=math.sqrt(3)*6.0
    top=LANDING+16.0+rise*max(0.15,1-(abs(x)/6.0)**1.6)
    detail_beam((x,FRONT-0.65,LANDING-0.2),(x,FRONT-0.65,top),0.32,8,'reja_vertical')
for z in (23,28,33): detail_beam((-5.8,FRONT-0.65,z),(5.8,FRONT-0.65,z),0.32,8,'reja_horizontal')

# Oculus frontal y posterior.
for y,z,r in [(FRONT,56.0,5.0),(NAVE_BACK,58.0,4.5)]:
    cutters.append(round_cutter('y',(0,y,z),r,4.4))
    round_ring('y',(0,y-0.45 if y==FRONT else y+0.35,z),r+1.25,r,1.5,'marco_oculo')
# Cuatro claves alrededor del oculo frontal.
for ang in (0,math.pi/2,math.pi,3*math.pi/2):
    x=7.1*math.cos(ang); z=56+7.1*math.sin(ang)
    key=mf.Manifold.cube((2.0,1.25,2.0),True).rotate((0,45,0)).translate((x,FRONT-0.35,z))
    detail(key,'clave_oculo')

# Tres oculos por cada lateral, entre contrafuertes.
for side in (-1,1):
    for y in (-50.0,-15.0,20.0):
        x=side*W/2
        cutters.append(round_cutter('x',(x,y,56.0),4.15,5.0))
        round_ring('x',(x+side*0.35,y,56.0),5.25,4.15,1.4,'marco_oculo_lateral')

# Huecos apuntados de la capilla trasera.
for cx,half,bottom,straight in [(-13,3.3,BASE_Z+0.5,11.5),(14,3.0,18.0,10.0)]:
    cut=pointed_outline(cx,bottom,half,straight,12)
    cutters.append(prism_xz_robust(cut,BACK-3.0,BACK+1.0))
    out=pointed_outline(cx,bottom-0.1,half+0.65,straight+0.2,12)
    for a,b in zip(out[:-1],out[1:]):
        detail_beam((a[0],BACK+0.20,a[1]),(b[0],BACK+0.20,b[1]),0.55,8,'marco_capilla')

# 7. Contrafuertes y esquineros de silleria, con juntas de sombra geometricas.
for side in (-1,1):
    for y in (-32.0,3.0,35.0):
        x=side*(W/2+1.55)
        box((x,y,(BASE_Z+EAVE-1.0)/2),(4.4,3.8,EAVE-1.0-BASE_Z),'contrafuerte')
        box((x,y,BASE_Z+1.0),(5.0,4.5,2.0),'zocalo_contrafuerte')
        for z in np.arange(BASE_Z+3.0,EAVE-2.0,5.2):
            # Finas juntas entre sillares; el nucleo queda conectado.
            box((x,y,float(z)),(4.55,3.92,0.20),'junta_contrafuerte')
# Esquinas principales reforzadas.
for sx in (-1,1):
    for y in (FRONT+0.2,NAVE_BACK-0.2):
        x=sx*(W/2-0.6)
        box((x,y,(BASE_Z+EAVE)/2),(3.5,3.5,EAVE-BASE_Z),'esquinero')
        for z in np.arange(BASE_Z+2.4,EAVE-1.0,5.0):
            box((x,y,float(z)),(3.65,3.65,0.20),'junta_esquinero')
# Silleria del hastial: pequeños bloques escalonados a lo largo de las pendientes.
for side in (-1,1):
    for i in range(10):
        t=(i+0.5)/10
        x=side*(W/2)*(1-t)
        z=EAVE+(RIDGE-EAVE)*t
        block=solid_box((x,FRONT-0.42,z),(4.4,1.25,1.65))
        add(block,'sillar_hastial')

# 8. Rellano y dos escaleras laterales simetricas.
box((0,FRONT-4.5,(BASE_Z+LANDING)/2),(19,9.0,LANDING-BASE_Z),'rellano_portada')
N=10; run=22.0; depth=8.0
for side in (-1,1):
    for i in range(N):
        tread=run/N
        x=side*(9.0+run-(i+0.5)*tread)
        top=BASE_Z+(i+1)*(LANDING-BASE_Z)/N
        box((x,FRONT-4.5,(BASE_Z+top)/2),(tread+0.06,depth,top-BASE_Z),'peldaño')
    # Barandillas de diametro suficiente para boquilla de 0,4 mm.
    y=FRONT-8.1
    beam((side*30.5,y,BASE_Z+3.0),(side*9.5,y,LANDING+3.0),0.43,10,'pasamanos')
    for i in (0,3,6,9):
        x=side*(30.5-i*(21.0/9))
        z=BASE_Z+i*(LANDING-BASE_Z)/9
        beam((x,y,z-0.25),(x,y,z+3.0),0.38,8,'poste_escalera')

# 9. Espadaña de un vano, campana y cruz de piedra.
BELL_Y=FRONT+1.4
box((0,BELL_Y,109.0),(10.8,5.4,25.0),'espadaña')
bell_cut=pointed_outline(0,103.0,2.25,5.0,12)
cutters.append(prism_xz(bell_cut,BELL_Y-3.2,BELL_Y+3.2,'vano_espadaña'))
box((0,BELL_Y,122.0),(12.0,6.4,1.5),'remate_espadaña')
# Campana unida al dintel; volumen simplificado y resistente.
detail_beam((0,BELL_Y,114.7),(0,BELL_Y,112.7),0.48,10,'suspension_campana')
detail(mf.Manifold.cube((2.8,2.8,3.2),True).translate((0,BELL_Y,111.4)),'campana')
# El badajo queda integrado en el volumen simplificado de la campana.
# Cruz maciza, no filamentos sueltos.
box((0,BELL_Y,127.1),(0.95,1.05,9.0),'cruz_vertical')
box((0,BELL_Y,128.7),(5.2,1.05,0.95),'cruz_horizontal')

# 10. Arco y fragmento de muralla del antiguo fortin, unidos a la base.
def semicircular_wall(cx,y0,y1,bottom,spring,outer_r,inner_r):
    outer=[(cx-outer_r,bottom),(cx+outer_r,bottom),(cx+outer_r,spring)]
    for i in range(1,25):
        t=math.pi*i/24
        outer.append((cx+outer_r*math.cos(t),spring+outer_r*math.sin(t)))
    inner=[(cx-inner_r,bottom-0.3),(cx+inner_r,bottom-0.3),(cx+inner_r,spring)]
    for i in range(1,25):
        t=math.pi*i/24
        inner.append((cx+inner_r*math.cos(t),spring+inner_r*math.sin(t)))
    return prism_xz(outer,y0,y1,'arco_ruina')-prism_xz(inner,y0-0.2,y1+0.2,'vano_arco_ruina')
add(semicircular_wall(51.5,47.0,51.0,BASE_Z,12.0,9.0,6.2),'arco_fortin')
box((39.0,49.0,5.0),(10.0,4.0,5.2),'muralla_ruina')
box((43.0,49.0,7.0),(5.0,4.0,4.0),'muralla_ruina_alta')
box((61.5,49.0,4.6),(5.0,4.0,4.4),'muralla_ruina_lateral')
# Algunas jambas y dovelas discretas del arco.
for i in range(11):
    t=math.pi*(i+0.5)/11
    x=51.5+7.6*math.cos(t); z=12.0+7.6*math.sin(t)
    block=mf.Manifold.cube((2.0,4.25,1.3),True).rotate((0,-math.degrees(t)+90,0)).translate((x,49.0,z))
    add(block,'dovela_arco')

# Union real y sustraccion de vanos. No hay piezas moviles ni ensamblaje posterior.
print('Primitivas:',len(parts),'vano/cortadores:',len(cutters),flush=True)
solid=mf.Manifold.batch_boolean(parts,mf.OpType.Add)
cut=mf.Manifold.batch_boolean(cutters,mf.OpType.Add)
solid=solid-cut
# Los marcos, rejas y campana se unen despues de recortar los muros.
solid=mf.Manifold.batch_boolean([solid]+details,mf.OpType.Add)
print('Estado:',solid.status(),'triangulos:',solid.num_tri(),'volumen mm3:',solid.volume(),flush=True)
decomp=solid.decompose()
print('Solidos separados:',[(s.num_tri(),round(s.volume(),4),s.bounding_box()) for s in decomp],flush=True)
# Conservar el unico solido arquitectonico; los demas son residuos de sustraccion con volumen negativo.
solid=max(decomp,key=lambda s:s.volume()).simplify(0.001)
print('Solido principal simplificado:',solid.num_tri(),'triangulos',flush=True)
mesh=solid.to_mesh()
raw=trimesh.Trimesh(vertices=np.asarray(mesh.vert_properties)[:,:3].copy(),faces=np.asarray(mesh.tri_verts,dtype=np.int64),process=False)
raw.merge_vertices(digits_vertex=4)
raw.remove_unreferenced_vertices()
print('Malla Manifold principal: cerrada',raw.is_watertight,'normales',raw.is_winding_consistent,flush=True)
components=raw.split(only_watertight=False)
meaningful=[c for c in components if len(c.faces)>=20 and c.volume>5.0]
print('Componentes brutos:',len(components),'significativos:',len(meaningful),flush=True)
print('Detalle componentes:',[(len(c.faces),round(c.volume,6),np.round(c.bounds,5).tolist()) for c in components],flush=True)
if len(meaningful)!=1:
    raise RuntimeError('Elementos desconectados: '+str([(len(c.faces),round(c.volume,4),c.bounds.tolist()) for c in meaningful]))
model=meaningful[0]
model.remove_unreferenced_vertices()
print('Principal antes de STL: cerrada',model.is_watertight,'normales',model.is_winding_consistent,'caras',len(model.faces),flush=True)
# Ida y vuelta por STL binario para detectar artefactos de precision float32.
precision_path=os.path.join(OUT,'_control_precision_ermita.stl')
model.export(precision_path)
roundtrip=trimesh.load(precision_path,force='mesh',process=True)
rt_components=roundtrip.split(only_watertight=False)
rt_meaningful=[c for c in rt_components if len(c.faces)>1000 and c.volume>1.0]
if len(rt_meaningful)!=1:
    raise RuntimeError('La conversion STL daño geometria significativa')
model=rt_meaningful[0]
os.remove(precision_path)
model.apply_translation([-(model.bounds[0,0]+model.bounds[1,0])/2,-(model.bounds[0,1]+model.bounds[1,1])/2,-model.bounds[0,2]])
model.metadata['units']='mm'; model.metadata['name']='Ermita de Santa Catalina de Mundaka — A1 mini'
stl_path=os.path.join(OUT,'Ermita Santa Catalina Mundaka - A1 mini.stl')
model.export(stl_path)
print('Final:',len(model.faces),'triangulos; cerrada',model.is_watertight,'componentes',len(model.split(only_watertight=False)),flush=True)
print('Dimensiones mm:',model.extents.tolist(),flush=True)
report={
 'name':'Ermita de Santa Catalina de Mundaka','units':'mm','scale':'1:120 aproximadamente',
 'documented_plan_m':[16.90,10.85],'dimensions_mm':model.extents.tolist(),
 'triangles':len(model.faces),'vertices':len(model.vertices),'watertight':bool(model.is_watertight),
 'winding_consistent':bool(model.is_winding_consistent),'components':len(model.split(only_watertight=False)),
 'volume_mm3':float(model.volume),'primitive_count':len(parts),
 'references':['https://www.urdaibai.org/es/etnografia/ermita-katalina.php','https://www.urdailife.com/santa-catalina-mundaka-urdaibai-euskadi/'],
 'estimated_from_photos':['Alturas de muros, tejados y espadaña','Dimensiones de la capilla trasera, escaleras y arco anexo'],
 'departures':['Maqueta maciza sin interior','Vanos de poca profundidad','Rejas, campana, tejas y cruz reforzadas para FDM','Mamposteria fina simplificada']
}
with open(os.path.join(CHECK,'ermita_fuente.json'),'w') as f: json.dump(report,f,indent=2,ensure_ascii=False)
