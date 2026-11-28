# Torre Eiffel para Bambu Lab A1 mini
# Unidades de construccion y exportacion 3MF/STL: milimetros.
# Referencias: dimensiones oficiales de la Torre Eiffel y elevacion estructural JHU.
# Modelo procedural original, adaptado a FDM con boquilla de 0,4 mm.
import math, json, os
import numpy as np
import manifold3d as mf
import trimesh

OUT = '/mnt/agents/output/model'
H = 176.0
S = H / 330.0
BASE = 125.0 * S
Z1, Z2, Z3 = 57.0*S, 116.0*S, 276.0*S
parts = []
part_names = []
group_ranges = {}

def add(solid, name='pieza'):
    if solid is not None and not solid.is_empty():
        parts.append(solid); part_names.append(name)

def beam(a, b, r=0.30, sides=8, name='celosia'):
    a=np.array(a,dtype=float); b=np.array(b,dtype=float)
    d=b-a; L=float(np.linalg.norm(d))
    if L < 1e-5: return
    z=d/L
    ref=np.array([0.0,0.0,1.0]) if abs(z[2]) < 0.90 else np.array([1.0,0.0,0.0])
    x=np.cross(ref,z); x=x/np.linalg.norm(x); y=np.cross(z,x)
    mat=np.zeros((3,4)); mat[:,0]=x; mat[:,1]=y; mat[:,2]=z; mat[:,3]=a
    add(mf.Manifold.cylinder(L,r,r,sides,False).transform(mat.tolist()),name)

def polyline(points,r=0.30,sides=8,name='barandilla'):
    for a,b in zip(points[:-1],points[1:]): beam(a,b,r,sides,name)

def box(center,size,name='plataforma'):
    add(mf.Manifold.cube(size,True).translate(center),name)

def lerp(a,b,t): return a+(b-a)*t

def interp(z, table):
    if z<=table[0][0]: return table[0][1]
    for (za,va),(zb,vb) in zip(table[:-1],table[1:]):
        if z<=zb: return lerp(va,vb,(z-za)/(zb-za))
    return table[-1][1]

HLOW=[(0.0,29.333333),(8.0,26.7),(18.0,21.5),(Z1,15.35)]
WMLOW=[(0.0,8.0),(Z1,4.4)]
HMID=[(Z1,15.35),(Z1+8,13.6),(Z2-8,10.1),(Z2,8.5)]
WMID=[(Z1,4.4),(Z2,3.0)]
HUP=[(Z2,8.5),(80,6.9),(105,4.8),(130,3.0),(143.5,2.15)]
WUP=[(Z2,3.0),(105,2.1),(143.5,1.35)]

def params(z):
    if z<=Z1+1e-6: return interp(z,HLOW),interp(z,WMLOW)
    if z<=Z2+1e-6: return interp(z,HMID),interp(z,WMID)
    return interp(z,HUP),interp(z,WUP)

def leg_point(sx,sy,z,ix,iy,upper=False):
    h,w=params(z)
    if upper:
        a=max(0.75,h-w/2)
        return (ix*a,iy*a,z)
    return (sx*h+ix*w/2, sy*h+iy*w/2, z)

def lattice_leg(sx,sy,levels,upper=False):
    corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
    radius=0.45 if not upper else 0.36
    br=0.29 if not upper else 0.27
    # Cuatro angulares longitudinales; la densidad de tramos conserva la curvatura.
    for ix,iy in corners:
        zs=np.linspace(levels[0],levels[-1],max(8,(len(levels)-1)*4))
        pts=[leg_point(sx,sy,float(z),ix,iy,upper) for z in zs]
        polyline(pts,radius,10,'angular_principal')
    faces=[(0,1),(1,2),(2,3),(3,0)]
    for z in levels:
        for ia,ib in faces:
            a=corners[ia]; b=corners[ib]
            beam(leg_point(sx,sy,z,*a,upper),leg_point(sx,sy,z,*b,upper),br,8,'travesano')
    for za,zb in zip(levels[:-1],levels[1:]):
        for ia,ib in faces:
            a=corners[ia]; b=corners[ib]
            p1=leg_point(sx,sy,za,*a,upper); p2=leg_point(sx,sy,zb,*b,upper)
            p3=leg_point(sx,sy,za,*b,upper); p4=leg_point(sx,sy,zb,*a,upper)
            beam(p1,p2,br,8,'diagonal_X'); beam(p3,p4,br,8,'diagonal_X')

# 1. Cuatro apoyos y celosia de pilares.
for sx in (-1,1):
    for sy in (-1,1):
        h,w=params(0)
        box((sx*h,sy*h,0.55),(8.0,8.0,1.10),'zapata')
        box((sx*h,sy*h,1.18),(6.9,6.9,0.35),'zocalo')
        lower=[1.0,6.4,11.8,17.2,22.6,27.8,Z1]
        mid=[Z1,35.5,40.6,45.7,50.8,55.9,Z2]
        lattice_leg(sx,sy,lower,False)
        lattice_leg(sx,sy,mid,False)

# 2. Arcos decorativos en las cuatro fachadas, con alma calada.
def arch_point(side,t,inner=False):
    A=25.2
    x=A*t
    z=(7.0 if inner else 10.0)+(17.2 if inner else 17.0)*(1-t*t)
    h,_=params(min(z,Z1))
    if side==0: return (x,-h,z)
    if side==1: return (h,x,z)
    if side==2: return (-x,h,z)
    return (-h,-x,z)

for side in range(4):
    ts=np.linspace(-1,1,37)
    for inner in (True,False):
        polyline([arch_point(side,float(t),inner) for t in ts],0.38,10,'arco_curvo')
    for i,t in enumerate(np.linspace(-0.98,0.98,25)):
        a=arch_point(side,float(t),True); b=arch_point(side,float(t),False)
        beam(a,b,0.25,8,'arco_travesano')
        if i<24:
            tn=float(np.linspace(-0.98,0.98,25)[i+1])
            beam(a,arch_point(side,tn,False),0.22,8,'arco_diagonal')
    # Arcadas pequeñas del friso, representadas con anillos octogonales reales.
    for t in np.linspace(-0.86,0.86,17):
        c=np.array(arch_point(side,float(t),False)); c[2]+=0.65
        rr=0.48
        pts=[]
        for k in range(9):
            ang=2*math.pi*k/8
            if side in (0,2): pts.append((c[0]+rr*math.cos(ang),c[1],c[2]+rr*math.sin(ang)))
            else: pts.append((c[0],c[1]+rr*math.cos(ang),c[2]+rr*math.sin(ang)))
        polyline(pts,0.14,6,'friso_arcada')

# 3. Plataformas, barandillas y frisos.
def square_ring(width,z,r,name):
    a=width/2
    pts=[(-a,-a,z),(a,-a,z),(a,a,z),(-a,a,z),(-a,-a,z)]
    for p,q in zip(pts[:-1],pts[1:]): beam(p,q,r,8,name)

def deck(width,z,thick,name,hole=0.0):
    slab=mf.Manifold.cube((width,width,thick),True).translate((0,0,z))
    if hole>0:
        cutter=mf.Manifold.cube((hole,hole,thick+0.6),True).translate((0,0,z))
        slab=slab-cutter
    add(slab,name)
    square_ring(width+0.35,z-thick*0.35,0.24,name+'_cantonera')
    square_ring(width+0.35,z+thick*0.35,0.24,name+'_cantonera')

def railing(width,z,height=1.45,n=14):
    a=width/2
    square_ring(width,z+height,0.17,'barandilla_superior')
    square_ring(width,z+0.48,0.13,'barandilla_intermedia')
    for side in range(4):
        for t in np.linspace(-1,1,n):
            if side==0: p=(a*t,-a,z)
            elif side==1: p=(a,a*t,z)
            elif side==2: p=(-a*t,a,z)
            else: p=(-a,-a*t,z)
            beam((p[0],p[1],z-0.28),(p[0],p[1],z+height),0.17,6,'poste_barandilla')

def fascia(width,zlow,zhigh,n=14):
    a=width/2
    square_ring(width,zlow,0.22,'friso'); square_ring(width,zhigh,0.22,'friso')
    for side in range(4):
        ts=np.linspace(-1,1,n)
        for i in range(len(ts)-1):
            def p(t,z):
                if side==0:return (a*t,-a,z)
                if side==1:return (a,a*t,z)
                if side==2:return (-a*t,a,z)
                return (-a,-a*t,z)
            beam(p(ts[i],zlow),p(ts[i+1],zhigh),0.20,8,'friso_diagonal')
            beam(p(ts[i],zhigh),p(ts[i+1],zlow),0.20,8,'friso_diagonal')

deck(39.0,Z1,0.85,'primera_plataforma',24.0)
fascia(38.2,Z1-2.0,Z1-0.35,18)
railing(38.5,Z1+0.45,1.40,18)
# Cuatro pabellones esquineros discretos bajo la barandilla.
for sx in (-1,1):
    for sy in (-1,1):
        box((sx*13.0,sy*13.0,Z1+1.15),(4.4,4.4,1.5),'pabellon_primera')

deck(23.5,Z2,0.95,'segunda_plataforma',10.4)
fascia(22.7,Z2-2.25,Z2-0.38,12)
railing(23.0,Z2+0.50,1.35,12)
box((0,0,Z2+1.40),(10.6,10.6,2.0),'galeria_segunda')
for z in (Z2+0.55,Z2+2.35): square_ring(10.8,z,0.20,'marco_galeria')
for side in range(4):
    a=5.4
    for t in np.linspace(-1,1,7):
        if side==0:p=(a*t,-a,Z2+0.5)
        elif side==1:p=(a,a*t,Z2+0.5)
        elif side==2:p=(-a*t,a,Z2+0.5)
        else:p=(-a,-a*t,Z2+0.5)
        beam(p,(p[0],p[1],Z2+2.4),0.16,6,'montante_galeria')

# 4. Tronco superior unificado con celosia en cuatro caras.
upper_levels=list(np.linspace(Z2,143.5,15))
lattice_leg(1,1,upper_levels,True)
# Las cuatro caras se generan con una sola celosia central, no con cuatro patas separadas.
# Nota: lattice_leg(1,1) ya representa los cuatro angulares y las cuatro caras.

# Plataforma intermedia y refuerzos internos cada tres modulos.
deck(9.4,105.0,0.55,'plataforma_intermedia',3.0)
railing(9.1,105.3,0.85,8)
for z in upper_levels[::3]:
    h,w=params(float(z)); a=h-w/2
    beam((-a,-a,z),(a,a,z),0.24,8,'refuerzo_interior')
    beam((-a,a,z),(a,-a,z),0.24,8,'refuerzo_interior')

# 5. Mirador superior, cupula y antenna actual.
box((0,0,144.1),(5.4,5.4,5.8),'cabina_superior')
for z in (141.6,143.0,145.8): square_ring(5.6,z,0.20,'marco_cabina')
for side in range(4):
    a=2.8
    for t in np.linspace(-1,1,5):
        if side==0:p=(a*t,-a,141.6)
        elif side==1:p=(a,a*t,141.6)
        elif side==2:p=(-a*t,a,141.6)
        else:p=(-a,-a*t,141.6)
        beam(p,(p[0],p[1],146.0),0.17,6,'montante_cabina')
deck(10.2,Z3,0.80,'tercera_plataforma')
railing(9.8,Z3+0.4,1.15,10)
box((0,0,148.9),(4.6,4.6,2.8),'linterna')
for z in (148.0,150.2): square_ring(4.8,z,0.19,'marco_linterna')
# Cupula escalonada y mastil robusto.
for z,r,h in [(150.0,2.4,0.9),(150.8,2.0,0.9),(151.6,1.55,0.9),(152.4,1.1,0.9),(153.2,0.72,1.1)]:
    add(mf.Manifold.cylinder(h,r,max(0.35,r*0.75),16,False).translate((0,0,z)),'cupula')
beam((0,0,153.4),(0,0,166.5),0.48,12,'mastil')
for z,r in [(155.0,1.05),(158.5,0.9),(162.0,0.72),(166.0,0.62)]:
    add(mf.Manifold.cylinder(0.40,r,r,12,True).translate((0,0,z)),'anillo_antena')
beam((0,0,166.0),(0,0,H),0.24,10,'antena_principal')
for sx in (-1,1):
    for sy in (-1,1):
        beam((sx*0.7,sy*0.7,154.0),(sx*0.26,sy*0.26,163.5),0.18,8,'arriostre_antena')

# Union booleana real: todos los elementos forman un solido continuo.
print('Piezas geometricas:',len(parts),flush=True)
group_ranges['ensamblaje']=[0,len(parts)]
solid=mf.Manifold.batch_boolean(parts,mf.OpType.Add)
print('Estado:',solid.status(),'triangulos:',solid.num_tri(),'volumen mm3:',solid.volume(),flush=True)
mesh=solid.to_mesh64()
verts=np.asarray(mesh.vert_properties)[:,:3].copy()
faces=np.asarray(mesh.tri_verts).copy()
raw=trimesh.Trimesh(vertices=verts,faces=faces,process=True)
raw.remove_unreferenced_vertices()
components=raw.split(only_watertight=False)
meaningful=[c for c in components if len(c.faces)>=20 and c.volume>0.01]
print('Componentes en bruto:',len(components),'significativos:',len(meaningful),flush=True)
if len(meaningful)!=1:
    raise RuntimeError('Quedan componentes estructurales desconectados: '+str([(len(c.faces),round(c.volume,4),c.bounds.tolist()) for c in meaningful]))
model=meaningful[0]
model.remove_unreferenced_vertices()
# Comprobar la precision binaria real del STL y descartar solo cascaras degeneradas de area nula.
precision_path=os.path.join(OUT,'_control_precision.stl')
model.export(precision_path)
roundtrip=trimesh.load(precision_path,force='mesh',process=True)
rt_components=roundtrip.split(only_watertight=False)
rt_meaningful=[c for c in rt_components if len(c.faces)>1000 and c.volume>1.0]
if len(rt_meaningful)!=1:
    raise RuntimeError('La conversion STL daño geometria significativa')
model=rt_meaningful[0]
os.remove(precision_path)
print('Descartes numericos menores:',len(components)-len(meaningful),flush=True)
print('Cascaras degeneradas descartadas:',len(rt_components)-len(rt_meaningful),flush=True)
print('Componentes:',len(model.split(only_watertight=False)),'watertight:',model.is_watertight,'winding:',model.is_winding_consistent,flush=True)
print('Bounds mm:',model.bounds.tolist(),'Extents mm:',model.extents.tolist(),flush=True)
# Centrar XY y apoyar exactamente sobre Z=0 sin cambiar escala.
model.apply_translation([-(model.bounds[0,0]+model.bounds[1,0])/2,-(model.bounds[0,1]+model.bounds[1,1])/2,-model.bounds[0,2]])
model.metadata['units']='mm'
model.metadata['name']='Torre Eiffel — A1 mini'
model.export(os.path.join(OUT,'Torre Eiffel - A1 mini.stl'))
# El GLB se genera desde este mismo STL en Blender para conservar escala y color.
report={
 'height_mm':float(model.extents[2]),'base_mm':[float(model.extents[0]),float(model.extents[1])],
 'scale':'1:1875 aproximadamente','vertices':len(model.vertices),'triangles':len(model.faces),
 'watertight':bool(model.is_watertight),'winding_consistent':bool(model.is_winding_consistent),
 'components':len(model.split(only_watertight=False)),'volume_mm3':float(model.volume),
 'bounds_mm':model.bounds.tolist(),'units':'mm','primitive_count':len(parts),
 'levels_mm':{'primera':Z1,'segunda':Z2,'tercera':Z3},
 'references':['https://www.toureiffel.paris/en/the-monument/key-figures','https://www.ce.jhu.edu/perspectives/studies/Eiffel%20Tower%20Files/ET_Geometry.htm'],
 'departures':['Detalle fino reforzado para FDM','Microinscripciones y remates submilimetricos omitidos','Pasarelas y pabellones simplificados a esta escala']
}
with open('/mnt/agents/output/checks/modelo_fuente.json','w') as f: json.dump(report,f,indent=2,ensure_ascii=False)
