# -*- coding: utf-8 -*-
"""Galeón San Bartolomé (1589), escala 1:72. mm en STL/3MF; m en GLB."""
from pathlib import Path
import json, math, zipfile, shutil
import numpy as np
import trimesh
from trimesh.boolean import union, difference, intersection
from scipy.interpolate import PchipInterpolator
ROOT=Path('/mnt/agents/output'); MODEL=ROOT/'modelo'; STL=MODEL/'stl'; REPORT=MODEL/'informes'; RENDER=MODEL/'renders'
for d in (MODEL,STL,REPORT,RENDER): d.mkdir(parents=True,exist_ok=True)
for old in STL.glob('*.stl'):old.unlink()
from parametros_galeon import *
COLORS={'casco':'#9B6338','nogal':'#8A542E','claro':'#B9824E','cubierta':'#C99A62','oscuro':'#35251B','negro':'#17191A','oro':'#B68A3C','bronce':'#807044','hierro':'#343A3D','cuerda':'#6B5B43','cuerda_clara':'#A4916B','vela':'#D9C9A3','rojo':'#A8322A','amarillo':'#D6AE3C','blanco':'#E7E0CE','base':'#4A291D'}
def rgb(h):
 h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))+(255,)
PARTS={}; META={}
def add(name,geom,color='nogal',step='Detalles',explode=(0,0,0),path=None):
 if geom is None or len(geom.vertices)==0:return
 geom=geom.copy(); geom.remove_unreferenced_vertices()
 # Ningún accesorio del casco puede invadir la falsa quilla o las cuadernas.
 if name.startswith('Casco '):
  cutters=[globals().get('keel_clearance')]+globals().get('STRUCT_CLEARANCES',[])
  for cutter in cutters:
   if cutter is None or len(geom.vertices)==0:continue
   delta=np.minimum(geom.bounds[1],cutter.bounds[1])-np.maximum(geom.bounds[0],cutter.bounds[0])
   if np.all(delta>0):geom=difference([geom,cutter],engine='manifold')
  if geom is not None and len(geom.vertices) and not geom.is_volume:
   components=list(geom.split(only_watertight=False))
   valid=[c for c in components if not (len(c.faces)<=3 and abs(float(c.volume))<1e-8)]
   if len(valid)!=len(components):
    print(f'Limpieza de {len(components)-len(valid)} componente(s) degenerado(s): {name}',flush=True)
    geom=trimesh.util.concatenate(valid) if valid else None
 if geom is None or len(geom.vertices)==0:return
 if name not in PARTS:
  PARTS[name]={'geoms':[],'colors':[]}; META[name]={'step':step,'explode':list(explode),'path':path}
 PARTS[name]['geoms'].append(geom)
 if callable(color):
  centers=geom.triangles_center
  PARTS[name]['colors'].extend([color(c) for c in centers])
 else:PARTS[name]['colors'].extend([color]*len(geom.faces))
def box(size,center=(0,0,0)):
 m=trimesh.creation.box(size); m.apply_translation(center); return m
def frustum(p1,p2,r1,r2=None,n=12):
 p1=np.array(p1,float); p2=np.array(p2,float)
 if r2 is None:r2=r1
 v=p2-p1; h=np.linalg.norm(v)
 if h<1e-8:return trimesh.creation.icosphere(subdivisions=1,radius=r1)
 z=v/h; a=np.array([0.,0.,1.])
 if abs(np.dot(z,a))>.95:a=np.array([0.,1.,0.])
 u=np.cross(z,a); u/=np.linalg.norm(u); w=np.cross(z,u); verts=[]
 for p,r in ((p1,r1),(p2,r2)):
  for i in range(n):
   ang=2*np.pi*i/n; verts.append(p+r*(np.cos(ang)*u+np.sin(ang)*w))
 verts.extend([p1,p2]); c1=2*n; c2=2*n+1; faces=[]
 for i in range(n):
  j=(i+1)%n; faces.extend([(i,j,n+j),(i,n+j,n+i),(c1,j,i),(c2,n+i,n+j)])
 m=trimesh.Trimesh(np.array(verts,float),np.array(faces,np.int64),process=True); m.fix_normals(); return m
def cyl(p1,p2,r,n=12):return frustum(p1,p2,r,r,n)
def ellipsoid(center,radii,subdiv=2):
 m=trimesh.creation.icosphere(subdivisions=subdiv,radius=1); m.apply_scale(radii); m.apply_translation(center); return m
def torus(center,major,minor,axis='Z',major_segments=24,minor_segments=8):
 m=trimesh.creation.torus(major_radius=major,minor_radius=minor,major_sections=major_segments,minor_sections=minor_segments)
 if axis=='X':m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0]))
 if axis=='Y':m.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[1,0,0]))
 m.apply_translation(center); return m
def tube(points,r,n=8,joints=True):
 gs=[]; eps=min(.035,r*.06)
 for a,b in zip(points[:-1],points[1:]):
  aa=np.array(a,float); bb=np.array(b,float); d=bb-aa; d/=np.linalg.norm(d)
  gs.append(cyl(aa-d*eps,bb+d*eps,r,n))
 if joints:
  for p in points[1:-1]:gs.append(ellipsoid(p,(r,r,r),1))
 return trimesh.util.concatenate(gs) if gs else None
def transform(m,translation=(0,0,0),rotation=None):
 m=m.copy()
 if rotation is not None:m.apply_transform(rotation)
 m.apply_translation(translation);return m
# Dimensiones, estaciones C1–C13, quilla y arrufo proceden del módulo compartido.
def prism_y(profile,y0,y1):
    from shapely.geometry import Polygon
    m=trimesh.creation.extrude_polygon(Polygon(profile),height=y1-y0)
    mat=np.array([[1,0,0,0],[0,0,1,y0],[0,1,0,0],[0,0,0,1]],float)
    m.apply_transform(mat); m.fix_normals(); return m

def hull_solid(x0=STERN,x1=BOW,boff=0,zbase=0,zextra=0,nx=224,nt=42):
 xvals=np.linspace(x0,x1,nx); xvals=np.unique(np.r_[xvals,xs[(xs>x0)&(xs<x1)],XB[(XB>x0)&(XB<x1)]])
 detailed=(boff==0 and zbase==0 and zextra==0)
 def half_levels(x):
  if not detailed:return np.linspace(0,1,nt+1)
  base=keel_z(x); span=max(1.,smooth_sheer(x)-base); actual=max(1.,sheer(x)-base); ratio=span/actual
  levels=list(np.linspace(0,1,61))
  # Muestras en ambos bordes y en el fondo de cada junta: el surco sobrevive al STL.
  for level in STRAKE_LEVELS:
   d=STRAKE_GROOVE_WIDTH/actual
   levels.extend((level*ratio-d,level*ratio,level*ratio+d))
  # Meseta y bisel de las tres cintas; sin tubos superpuestos.
  plateau=WALE_HALF_HEIGHT-.50
  for level in WALE_LEVELS:
   for d in (-WALE_HALF_HEIGHT,-plateau,0.,plateau,WALE_HALF_HEIGHT):levels.append(level*ratio+d/actual)
  levels=np.sort(np.array(levels,float))
  for k in range(1,len(levels)):
   if levels[k]<=levels[k-1]+1e-8:levels[k]=levels[k-1]+1e-8
  return levels
 half0=half_levels(float(xvals[0])); nr=2*len(half0)-1; mid=len(half0)-1
 verts=[]; faces=[]
 for x in xvals:
  H=sheer(x); b=max(.35,breadth(x)-boff); base=keel_z(x)+zbase; half=half_levels(float(x)); ts=np.r_[half[::-1],half[1:]]
  assert len(ts)==nr
  for k,t in enumerate(ts):
   z=base+t*(H+zextra-base); side=-1 if k<mid else (1 if k>mid else 0)
   if k==mid:y=0
   elif boff==0:y=side_y(x,z,side,True)
   else:y=inner_side_y(x,z,side)
   verts.append((x,y,z))
 for i in range(len(xvals)-1):
  for j in range(nr-1):
   a=i*nr+j; b=(i+1)*nr+j; faces.extend([(a,b,b+1),(a,b+1,a+1)])
  a=i*nr; b=(i+1)*nr; c=(i+1)*nr+nr-1; d=i*nr+nr-1; faces.extend([(a,d,c),(a,c,b)])
 for i,rev in ((0,True),(len(xvals)-1,False)):
  ring=[i*nr+j for j in range(nr)]; center=np.mean(np.array(verts)[ring],axis=0); ci=len(verts); verts.append(tuple(center))
  for j in range(nr-1):
   f=(ci,ring[j],ring[j+1]); faces.append(f[::-1] if rev else f)
  faces.append((ci,ring[-1],ring[0]) if not rev else (ring[0],ring[-1],ci))
 m=trimesh.Trimesh(np.array(verts),np.array(faces),process=True); m.fix_normals(); return m
print('Construyendo casco de referencia…',flush=True)
outer=hull_solid(); inner=hull_solid(STERN+3.2,BOW-3.2,boff=3.2,zbase=3.2,zextra=5.,nx=104,nt=38)
shell=difference([outer,inner],engine='manifold'); hull=shell
print('Casco base:',len(hull.faces),'caras; estanco:',hull.is_watertight,hull.is_volume,flush=True)
# Alojamiento de montaje para la falsa quilla: 0,15 mm de holgura por cara.
keel_x=np.unique(np.round(np.r_[np.linspace(STERN,BOW,101),STATIONS,[-KEEL_HALF,KEEL_HALF]],9))
keel_profile=[(float(x),float(keel_z(x)-.15)) for x in keel_x]+[(float(x),float(keel_z(x)+JOINT_HEIGHT+.15)) for x in keel_x[::-1]]
keel_clearance=prism_y(keel_profile,-2.15,2.15)
STRUCT=MODEL/'estructura'
STRUCT_ITEMS=json.loads((STRUCT/'estructura_montaje.json').read_text(encoding='utf-8'))
STRUCT_CLEARANCES=[trimesh.load(STRUCT/'alojamientos'/item['clearance_file']) for item in STRUCT_ITEMS if item.get('clearance_file')]
PORTS=[]
for side in (-1,1):
 for x in np.r_[np.linspace(-178,102,8),140.]:PORTS.append((float(x),side,56.5+4*(abs(x)/L),'baja'))
 for x in (-202,-160,166,205):PORTS.append((float(x),side,sheer(x)-24,'alta'))
def segment_index(x):return 0 if x<XB[0] else (1 if x<XB[1] else 2)
def seg_bounds(i):return [(STERN,XB[0]),(XB[0],XB[1]),(XB[1],BOW)][i]
def side_name(side):return 'babor' if side<0 else 'estribor'
def hull_name(i,side):return f'Casco {i+1} · {side_name(side)}'
def deck_name(i,side):return f'Cubierta {i+1} · {side_name(side)}'
def hull_face_color(c):
 x,y,z=map(float,c); base=keel_z(x); span=max(1.,smooth_sheer(x)-base); s=(z-base)/span
 if any(abs(s-level)*span<WALE_HALF_HEIGHT-.03 for level in WALE_LEVELS):return 'oscuro'
 return 'casco'
for i in range(3):
 xa,xb=seg_bounds(i)
 for side in (-1,1):
  ya,yb=(-95,0) if side<0 else (0,95); clip=box((xb-xa-.02,yb-ya,200),((xa+xb)/2,(ya+yb)/2,90))
  piece=intersection([hull,clip],engine='manifold')
  if piece is not None and not piece.is_volume:
   components=list(piece.split(only_watertight=False))
   valid=[c for c in components if c.is_volume and c.volume>1e-7]
   print(f'Limpieza inicial de sección {i+1} {side}: {len(components)-len(valid)} componente(s) no válidos',flush=True)
   piece=trimesh.util.concatenate(valid) if valid else None
  print(f'Sección {i+1} {side}: {len(piece.faces)} caras, estanca {piece.is_watertight}',flush=True)
  # Las secciones longitudinales se alinean por sus juntas y se encolan;
  # no hay espigas ocultas sin acceso real de inserción.
  xc=(xa+xb)/2
  for dx in (-42,42):
   x=xc+dx
   if not (xa+10<x<xb-10):continue
   dowel_z=keel_z(x)+DOWEL_Z_OFFSET
   piece=difference([piece,cyl((x,7,dowel_z),(x,-22,dowel_z),1.50,16)],engine='manifold')
   if side>0:
    dowel=cyl((x,5.2,dowel_z),(x,-5.7,dowel_z),1.05,14)
    add(f'Pasador de crujía {i+1}.{dx:+.0f}',dowel,'claro','0c · Pasadores',(0,-55,0),[(0,-30,0)])
  # Las 13 cuadernas reales soportan el tablazón; no se añaden montantes que las atraviesen.
  y=side*15; x=xc; zd=deck_z(x)
  for px,ps,pz,kind in PORTS:
   if ps!=side or segment_index(px)!=i:continue
   py=side_y(px,pz,side,False); piece=difference([piece,box((10.4,18,8.4),(px,py,pz))],engine='manifold')
  if i==0:
   piece=difference([piece,box((18,11,9),(-254,0,95))],engine='manifold')
   # Los ventanales de popa atraviesan también el casco: no son placas negras.
   for gy in (-23,23):piece=difference([piece,box((16,15,18),(-251,gy,119))],engine='manifold')
   for xx in (-246,-238,-230):
    py=side_y(xx,114,side,False)+side*2.0
    piece=difference([piece,box((5.5,24,14),(xx,py,114))],engine='manifold')
  name=hull_name(i,side); assembly_path=(120,side*75,0) if i==2 else (0,side*75,0)
  add(name,piece,hull_face_color,'1 · Casco',(0,side*75,0),[assembly_path])
  for px,ps,pz,kind in PORTS:
   if ps!=side or segment_index(px)!=i:continue
   py=side_y(px,pz,side,False)+side*.8
   add(name,box((11.8,1.4,1.15),(px,py,pz+4.65)),'oscuro','1 · Casco'); add(name,box((11.8,1.4,1.15),(px,py,pz-4.65)),'oscuro','1 · Casco')
   for dx in (-5.35,5.35):add(name,box((1.15,1.4,8.2),(px+dx,py,pz)),'oscuro','1 · Casco')
   add(name,box((10.2,1.,3.),(px,py+side*.7,pz+6.5)),'nogal','1 · Casco')
  samples=np.linspace(max(xa,STERN+2)+.16,min(xb,BOW-2)-.16,max(3,int((xb-xa)/7)+1)); railpts=[]
  rail_name=f'Balaustrada {i+1} · {side_name(side)}'
  for x in samples:
   H=sheer(x); y=side_y(x,H,side,False); railpts.append((x,y,H+9.5))
   if min(abs(x-xa),abs(x-xb))>3.0:
    add(rail_name,cyl((x,y,H-1),(x,y,H+8.7),.72,10),'claro','2b · Barandillas',(0,side*65,45),[(0,0,40)])
    add(rail_name,ellipsoid((x,y,H+3.3),(1.,1.,1.35),1),'claro','2b · Barandillas')
  add(rail_name,tube(railpts,1.,10),'nogal','2b · Barandillas')
  goldpts=[(x,side_y(x,sheer(x)-8,side,False)+side*.6,sheer(x)-8) for x in samples]
  add(name,tube(goldpts,.42,8),'claro','1 · Casco')
  # Las tres cintas anchas y las juntas de traca ya forman parte de la malla del forro.
def deck_piece(xa,xb,side):
 nx=max(5,int((xb-xa)/7)); ny=18
 # Incluir C7 sólo en la sección central; no alterar las mallas ya validadas de proa y popa.
 xv=np.unique(np.round(np.r_[np.linspace(xa,xb,nx),0. if xa<0<xb else []],9)); nx=len(xv); tv=np.linspace(0,1,ny); verts=[]
 for layer in (0,1):
  for x in xv:
   zd=deck_z(x); w=max(.2,abs(inner_side_y(x,zd,side))-.15)
   for t in tv:
    y=side*w*t; phase=abs(y/3.4-round(y/3.4)); groove=.22 if phase<.055 else 0; z=zd+.65*(1-t*t)-groove-(2.2 if layer else 0); verts.append((x,y,z))
 n=nx*ny; faces=[]
 for i in range(nx-1):
  for j in range(ny-1):
   a=i*ny+j; b=(i+1)*ny+j; faces.extend([(a,b,b+1),(a,b+1,a+1),(a+n,a+1+n,b+1+n),(a+n,b+1+n,b+n)])
 perimeter=list(range(ny))+[i*ny+ny-1 for i in range(1,nx)]+[(nx-1)*ny+j for j in range(ny-2,-1,-1)]+[i*ny for i in range(nx-2,0,-1)]
 for a,b in zip(perimeter,perimeter[1:]+perimeter[:1]):faces.extend([(a,b,b+n),(a,b+n,a+n)])
 m=trimesh.Trimesh(np.array(verts),np.array(faces),process=True); m.fix_normals(); xc=(xa+xb)/2; y=side*15
 m=difference([m,cyl((xc,y,deck_z(xc)-4),(xc,y,deck_z(xc)+4),2.25,16)],engine='manifold')
 for mx,mr in ((-155,2.1),(0,2.35),(145,2.1),(213,4.45)):
  if xa<mx<xb:m=difference([m,cyl((mx,0,deck_z(mx)-5),(mx,0,deck_z(mx)+5),mr,18)],engine='manifold')
 return m
for i in range(3):
 xa,xb=seg_bounds(i)
 for side in (-1,1):
  dxa,dxb=max(xa,STERN+3.2),min(xb,BOW-3.2)
  name=deck_name(i,side); add(name,deck_piece(dxa,dxb,side),'cubierta','2 · Cubiertas',(0,side*45,70),[(0,0,100)])
  for y0 in np.arange(3.4,75,6.8):
   pts=[]
   for x in np.linspace(dxa+1,dxb-1,8):
    zd=deck_z(x); w=max(.2,abs(inner_side_y(x,zd,side))-.15)
    if abs(y0)<w-2:pts.append((x,side*y0,zd+.65*(1-(y0/w)**2)+.12))
   if len(pts)>1:add(name,tube(pts,.16,6),'oscuro','2 · Cubiertas')

# --- Estructura CAD paramétrica: falsa quilla y cuadernas C1–C13 ------------
STRUCT=MODEL/'estructura'
for item in json.loads((STRUCT/'estructura_montaje.json').read_text(encoding='utf-8')):
    structural_mesh=trimesh.load(STRUCT/'stl_montaje'/item['file'])
    add(item['name'],structural_mesh,'nogal' if item['name'].startswith('Falsa') else 'claro',item['step'],item['explode'],item['path'])

# --- Equipo de cubierta -----------------------------------------------------
def grate(name,x,size=(30,22)):
    z=deck_z(x)+2.0; sx,sy=size
    add(name,box((sx+3,sy+3,2.0),(x,0,z)),'oscuro','3 · Equipo de cubierta',(0,0,95),[(0,0,90)])
    for xx in np.arange(x-sx/2,x+sx/2+.1,3.0): add(name,box((.75,sy,1.6),(xx,0,z+1.3)),'claro','3 · Equipo de cubierta')
    for yy in np.arange(-sy/2,sy/2+.1,3.0): add(name,box((sx,.75,1.6),(x,yy,z+1.3)),'claro','3 · Equipo de cubierta')

grate('Enjaretado de proa',52,(32,24))
grate('Enjaretado de popa',-92,(26,20))
grate('Enjaretado del castillo',190,(22,16))

# Cabrestante con ocho barras y tambor torneado.
x=105; z=deck_z(x)+1
name='Cabrestante principal'
add(name,cyl((x,0,z),(x,0,z+18),4.5,20),'nogal','3 · Equipo de cubierta',(0,0,95),[(0,0,90)])
for zz,r in ((z+2,5.5),(z+8,5.0),(z+15,5.5)): add(name,cyl((x,0,zz-1),(x,0,zz+1),r,20),'oscuro','3 · Equipo de cubierta')
for a in np.linspace(0,2*np.pi,8,endpoint=False):
    p1=(x+3*math.cos(a),3*math.sin(a),z+14); p2=(x+15*math.cos(a),15*math.sin(a),z+14)
    add(name,cyl(p1,p2,.65,10),'claro','3 · Equipo de cubierta')

# Bote auxiliar verdaderamente hueco, con bancadas y regala.
x=-48; z=deck_z(x)+4.7; name='Bote auxiliar'
boat_start=len(PARTS[name]['geoms']) if name in PARTS else 0
bo=ellipsoid((x,0,z+3),(29,9.5,7),3)
bi=ellipsoid((x,0,z+7),(26.5,7.2,6.2),3)
boat=difference([bo,bi],engine='manifold')
add(name,boat,'nogal','3 · Equipo de cubierta',(0,-35,110),[(0,0,100)])
for xx in np.arange(x-20,x+21,8): add(name,box((2.0,13.5,1.0),(xx,0,z+5.5)),'cubierta','3 · Equipo de cubierta')
pts=[(x+28*math.cos(a),8.7*math.sin(a),z+5.2) for a in np.linspace(0,2*np.pi,49)]
add(name,tube(pts,.65,8),'claro','3 · Equipo de cubierta')
add(name,cyl((x-18,-12,z+7),(x+18,12,z+7),.45,8),'claro','3 · Equipo de cubierta')
# Alinear el bote con el arrufo y medir después la holgura sobre el tablazón real.
boat_angle=math.atan2(deck_z(x-29)-deck_z(x+29),58)
boat_rotation=trimesh.transformations.rotation_matrix(boat_angle,[0,1,0],point=(x,0,deck_z(x)+.7))
for boat_index in range(boat_start,len(PARTS[name]['geoms'])):
    PARTS[name]['geoms'][boat_index].apply_transform(boat_rotation)
boat_geoms=PARTS[name]['geoms'][boat_start:]
boat_clearance=min(float(np.min(g.vertices[:,2]-np.array([deck_z(xx)+1.0 for xx in g.vertices[:,0]]))) for g in boat_geoms)
boat_lift=max(0.,.30-boat_clearance)
for g in boat_geoms:g.apply_translation((0,0,boat_lift))
# Dos cunas apoyan el casco del bote sin atravesar la cubierta curva.
for xx in (x-18,x+18):
    base=max(deck_z(xx-1.6),deck_z(xx+1.6))+1.06
    local=boat_geoms[0].vertices
    near=local[(np.abs(local[:,0]-xx)<2.5)&(np.abs(local[:,1])<2.5)]
    top=float(np.min(near[:,2]))-.08
    if top>base+.05:add(name,box((3.2,5.0,top-base),(xx,0,(top+base)/2)),'oscuro','3 · Equipo de cubierta')

# Escaleras de comunicación entre combés y castillos.
def ladder(name,p1,p2,width=10):
    p1=np.array(p1,float); p2=np.array(p2,float)
    for s in (-1,1): add(name,cyl(p1+np.array([0,s*width/2,0]),p2+np.array([0,s*width/2,0]),.75,10),'nogal','3 · Equipo de cubierta',(0,0,90),[(0,0,85)])
    for t in np.linspace(.06,.96,10):
        p=p1*(1-t)+p2*t
        add(name,cyl(p+np.array([0,-width/2,0]),p+np.array([0,width/2,0]),.55,8),'claro','3 · Equipo de cubierta')
ladder('Escalera del alcázar',(-112,0,deck_z(-112)+2),(-137,0,sheer(-137)+2),11)
ladder('Escalera del castillo',(132,-18,deck_z(132)+2),(154,-18,sheer(154)+2),10)

# Bitas, bombas y mesas de guarnición con sus cabillas.
for x in (-102,115):
    name=f'Bitas y bombas {x:+.0f}'
    z=deck_z(x)
    for y in (-13,13):
        add(name,box((3,3,11),(x,y,z+5.5)),'nogal','3 · Equipo de cubierta',(0,0,90),[(0,0,85)])
        add(name,cyl((x,y,z+8),(x,y,z+18),1.25,12),'bronce','3 · Equipo de cubierta')
    add(name,box((4,33,3),(x,0,z+9)),'oscuro','3 · Equipo de cubierta')
for x in (-155,0,145):
    name=f'Mesa de guarnición {x:+.0f}'
    z=deck_z(x)
    for side in (-1,1):
        y=side*(abs(side_y(x,z,side,False))-8)
        add(name,box((20,3,3),(x,y,z+7)),'nogal','3 · Equipo de cubierta',(0,0,85),[(0,0,80)])
        for dx in np.arange(-8,9,4):
            add(name,cyl((x+dx,y,z+6),(x+dx,y,z+13),.45,8),'claro','3 · Equipo de cubierta')

# Cañones: 26 de costado y una pieza de caza en popa.
def cannon(name,x,side,pz,kind):
    py=side_y(x,pz,side,False)
    # La banqueta queda unida al casco y sostiene la cureña independiente.
    add(hull_name(segment_index(x),side),box((12,16,2.5),(x,py-side*7,pz-5.3)),'oscuro','1 · Casco')
    y0=py-side*13; y1=py+side*(6 if kind=='baja' else 4); insert=(6 if x>150 else 20) if kind=='alta' else 45
    add(name,box((8,13,3.2),(x,py-side*8,pz-1.2)),'nogal','5 · Artillería y anclas',(0,side*105,25),[(0,-side*insert,0)])
    for xx in (x-4.2,x+4.2):
        for yy in (py-side*12,py-side*5):
            add(name,cyl((xx-.8,yy,pz-2.0),(xx+.8,yy,pz-2.0),2.0,12),'oscuro','5 · Artillería y anclas')
    add(name,frustum((x,y0,pz+1),(x,y1,pz+1),2.05,1.45,18),'bronce','5 · Artillería y anclas')
    add(name,torus((x,y1,pz+1),1.45,.42,'Y',20,8),'hierro','5 · Artillería y anclas')
    add(name,cyl((x-3,py-side*6,pz),(x+3,py-side*6,pz),.75,10),'bronce','5 · Artillería y anclas')

for idx,(x,side,pz,kind) in enumerate(PORTS,1): cannon(f'Cañón {idx:02d}',x,side,pz,kind)

# Anclas de proa: brazos en XZ, cepo de madera perpendicular (eje Y),
# uñas planas, argolla y trincado doble a las mesas de guarnición del trinquete.
for side in (-1,1):
    x=172.; z=65.; channel_z=deck_z(145)+3
    channel_y=side*(abs(side_y(145,channel_z,side,False))+3.5)
    y=channel_y+side*5.5; name=f'Ancla de {side_name(side)}'
    add(name,cyl((x,y,z-13),(x,y,z+16),1.15,16),'hierro','5 · Artillería y anclas',(45,side*100,25),[(35,side*35,10)])
    add(name,torus((x,y,z+18),3.0,.7,'Y',24,8),'hierro','5 · Artillería y anclas')
    # Cepo transversal al plano de los brazos, con cuatro abrazaderas.
    add(name,box((3.2,27,3.2),(x,y,z+10)),'nogal','5 · Artillería y anclas')
    for dy in (-10,-4,4,10):add(name,box((3.7,1.0,3.7),(x,y+dy,z+10)),'hierro','5 · Artillería y anclas')
    pts=[(x-13,y,z-8),(x-9,y,z-16),(x,y,z-19),(x+9,y,z-16),(x+13,y,z-8)]
    add(name,tube(pts,1.35,12),'hierro','5 · Artillería y anclas')
    left=[(x-17,z-5),(x-10,z-6),(x-13,z-14)]
    right=[(x+17,z-5),(x+10,z-6),(x+13,z-14)]
    add(name,prism_y(left,y-.9,y+.9),'hierro','5 · Artillería y anclas')
    add(name,prism_y(right,y-.9,y+.9),'hierro','5 · Artillería y anclas')
    # Trincas de argolla y cepo a dos puntos reales de la mesa del trinquete.
    add(name,tube([(x,y,z+19),(x-9,(y+channel_y)/2,channel_z+7),(145,channel_y,channel_z+2)],.72,9),'cuerda_clara','5 · Artillería y anclas')
    add(name,tube([(x,y,z+10),(153,(y+channel_y)/2,channel_z+7),(137,channel_y,channel_z+2)],.65,9),'cuerda','5 · Artillería y anclas')

# --- Espejo de popa, galería y coronamiento --------------------------------
from shapely.geometry import Polygon

def prism_x(profile,x0,x1):
    m=trimesh.creation.extrude_polygon(Polygon(profile),height=x1-x0)
    # Coordenadas originales (y,z,extrusión) -> (x,y,z).
    mat=np.array([[0,0,1,x0],[1,0,0,0],[0,1,0,0],[0,0,0,1]],float)
    m.apply_transform(mat); m.fix_normals(); return m

profile=[(-42,82),(42,82),(48,139),(36,165),(-36,165),(-48,139)]
transom=prism_x(profile,-258,STERN)
# Porta de caza del cañón 27 y dos portas guardatimones reales.
transom=difference([transom,box((15,11,9),(-254,0,95))],engine='manifold')
for gy in (-29,29):transom=difference([transom,box((15,10,8),(-254,gy,96))],engine='manifold')
for gy in (-23,23):transom=difference([transom,box((16,15,18),(-254,gy,119))],engine='manifold')
name='Espejo de popa y escudo real'
add(name,transom,'nogal','2 · Cubiertas',(-95,0,55),[(-70,0,20)])
for gy in (-29,29):
    for yy in (gy-5.5,gy+5.5):add(name,box((1.4,1.0,9.5),(-259.5,yy,96)),'oscuro','2 · Cubiertas')
    for zz in (91.5,100.5):add(name,box((1.4,12,1.0),(-259.5,gy,zz)),'oscuro','2 · Cubiertas')
for dz in (0,5):
    pts=[(-259,-42,84+dz),(-259,42,84+dz),(-259,47,139+dz),(-259,35,164),(-259,-35,164),(-259,-47,139+dz),(-259,-42,84+dz)]
    add(name,tube(pts,.75 if dz else 1.15,10),'oro','2 · Cubiertas')
# Ventanales realmente abiertos, con marcos y crucetas; balcón corrido.
for y in (-23,23):
    for yy in (y-8,y+8): add(name,box((1.8,1.2,20),(-260,yy,119)),'oro','2 · Cubiertas')
    for zz in (109,129): add(name,box((1.8,17,1.2),(-260,y,zz)),'oro','2 · Cubiertas')
    add(name,box((1.4,.65,18),(-260.2,y,119)),'claro','2 · Cubiertas')
    add(name,box((1.4,15,.65),(-260.2,y,119)),'claro','2 · Cubiertas')
add(name,box((12,104,4),(-262,0,108)),'nogal','2 · Cubiertas')
for y in np.arange(-49,50,6):
    add(name,cyl((-267,y,110),(-267,y,122),.7,10),'claro','2 · Cubiertas')
    add(name,ellipsoid((-267,y,115),(1,1,1.5),1),'oro','2 · Cubiertas')
add(name,cyl((-267,-51,123),(-267,51,123),1.1,12),'oro','2 · Cubiertas')
# Escudo cuartelado de Felipe II, corona cerrada, leones rampantes y roleos.
shield=[(-10,155),(10,155),(10,146),(7,137),(0,132),(-7,137),(-10,146)]
add(name,prism_x(shield,-261.5,-259),'oro','2 · Cubiertas')
inner=[(y*.84,145+(z-145)*.88) for y,z in shield]
add(name,prism_x(inner,-262.5,-261.5),'rojo','2 · Cubiertas')
for yy in (-3.5,3.5):
    for zz in (149,141):add(name,box((.55,5.2,5.4),(-262.8,yy,zz)),'blanco' if (yy>0)==(zz>145) else 'rojo','2 · Cubiertas')
add(name,box((.8,1.1,19),(-263.3,0,145)),'oro','2 · Cubiertas')
add(name,box((.8,17,1.1),(-263.3,0,145.5)),'oro','2 · Cubiertas')
# Castillos y leones diminutos de los cuarteles, también en relieve.
for yy,zz in ((-3.5,149),(3.5,141)):
    add(name,box((.75,2.5,3.0),(-263.45,yy,zz)),'oro','2 · Cubiertas')
    for dy in (-.9,0,.9):add(name,box((.8,.55,.8),(-263.5,yy+dy,zz+1.8)),'oro','2 · Cubiertas')
for yy,zz in ((3.5,149),(-3.5,141)):
    add(name,ellipsoid((-263.5,yy,zz),(.7,1.1,1.8),1),'oro','2 · Cubiertas')
    add(name,ellipsoid((-263.6,yy+.5,zz+1.7),(.75,.8,.8),1),'oro','2 · Cubiertas')
    add(name,tube([(-263.5,yy,zz-1),(-263.5,yy-1.4,zz-1.8),(-263.5,yy-1.8,zz)],.3,6),'oro','2 · Cubiertas')
add(name,box((2.0,14,2.0),(-261,0,158)),'oro','2 · Cubiertas')
add(name,torus((-261,0,158),7.0,.8,'X',32,8),'oro','2 · Cubiertas')
for yy in (-6,-3,0,3,6):add(name,ellipsoid((-261,yy,159.5),(1.0,.8,1.5),1),'oro','2 · Cubiertas')
for yy in (-6,6):add(name,tube([(-261,yy,158),(-261,yy*.7,163),(-261,0,166)],.65,9),'oro','2 · Cubiertas')
add(name,ellipsoid((-261,0,166),(1.3,1.3,1.3),2),'oro','2 · Cubiertas')
add(name,cyl((-261,0,167),(-261,0,171),.55,8),'oro','2 · Cubiertas')
add(name,cyl((-261,-1.5,169.5),(-261,1.5,169.5),.5,8),'oro','2 · Cubiertas')
for side in (-1,1):
    y=side*19
    # Anatomía legible a escala: cuerpo, melena, cabeza, hocico, extremidades y zarpas.
    add(name,ellipsoid((-261,y,139),(2.2,3.8,7.4),3),'oro','2 · Cubiertas')
    add(name,torus((-262,y-side*1.5,147),3.7,.9,'X',28,8),'oro','2 · Cubiertas')
    add(name,ellipsoid((-263,y-side*2,149),(2.2,3.0,3.0),2),'oro','2 · Cubiertas')
    add(name,ellipsoid((-264,y-side*4.1,148),(1.3,2.0,1.4),2),'oro','2 · Cubiertas')
    for dy in (-1.8,1.8):add(name,ellipsoid((-262.5,y-side*2+dy,151.5),(.8,.8,1.0),1),'oro','2 · Cubiertas')
    add(name,ellipsoid((-265,y-side*4.8,149),(.45,.55,.55),1),'negro','2 · Cubiertas')
    for sgn in (-1,1):
        pts=[(-262,y+sgn*1.5,142),(-262,y+sgn*4.0,137),(-262,y+sgn*6.2,139)]
        add(name,tube(pts,.8,9),'oro','2 · Cubiertas')
        add(name,ellipsoid((-262,y+sgn*6.5,139),(1.2,1.7,1.0),1),'oro','2 · Cubiertas')
    add(name,tube([(-261,y,134),(-261,y+side*6,130),(-261,y+side*8,136),(-261,y+side*5,141)],.85,9),'oro','2 · Cubiertas')
    for z in (128,154):
        pts=[]
        for a in np.linspace(0,2.6*np.pi,35):
            r=6*(1-a/(3.2*np.pi)); pts.append((-260,y+side*(8+r*math.cos(a)),z+r*math.sin(a)))
        add(name,tube(pts,.65,8),'oro','2 · Cubiertas')
    for zz in (135,143,151):add(name,ellipsoid((-260.5,side*31,zz),(1.0,2.5,1.4),1),'oro','2 · Cubiertas')

# Cañón 27 orientado a popa.
name='Cañón 27 · caza de popa'
add(name,box((13,8,3),(-249,0,91.5)),'nogal','5 · Artillería y anclas',(-110,0,25),[(45,0,0)])
add(name,frustum((-246,0,96),(-267,0,96),2.0,1.4,18),'bronce','5 · Artillería y anclas')
add(name,torus((-267,0,96),1.4,.4,'X',20,8),'hierro','5 · Artillería y anclas')

# Timón y guardatimones.
rud=prism_x([(-11,2),(11,2),(14,67),(9,84),(-9,84),(-14,67)],-264,-259)
add('Timón y guardatimones',rud,'oscuro','2 · Cubiertas',(-85,0,-20),[(-60,0,0)])
for z in (18,42,66): add('Timón y guardatimones',box((2,29,3),(-261,0,z)),'hierro','2 · Cubiertas')
META['Espejo de popa y escudo real']['step']='2c · Espejo y timón'
META['Timón y guardatimones']['step']='2c · Espejo y timón'

# Tres faroles de popa con jaulas hexagonales.
for k,y in enumerate((-38,0,38),1):
    name=f'Farol de popa {k}'; z=174 if k==2 else 169
    add(name,cyl((-254,y,158),(-254,y,z),1.0,12),'oro','6 · Coronamiento y banderas',(-95,y*1.5,85),[(-60,0,60)])
    add(name,cyl((-254,y,z),(-254,y,z+13),4.2,6),'amarillo','6 · Coronamiento y banderas')
    for a in np.linspace(0,2*np.pi,6,endpoint=False):
        yy=y+4.5*math.cos(a); xx=-254+4.5*math.sin(a)
        add(name,cyl((xx,yy,z),(xx,yy,z+13),.55,8),'hierro','6 · Coronamiento y banderas')
    add(name,frustum((-254,y,z+13),(-254,y,z+18),5.6,.8,6),'oro','6 · Coronamiento y banderas')
    add(name,ellipsoid((-254,y,z+19),(1.3,1.3,1.8),1),'oro','6 · Coronamiento y banderas')

# --- Arboladura, velas aferradas y jarcia ----------------------------------
def channel(x,side,z,span=32):
    y=side*(abs(side_y(x,z,side,False))+3.5); hn=hull_name(segment_index(x),side)
    add(hn,box((span,11,3),(x,y,z)),'oscuro','1 · Casco')
    for dx in (-span*.35,0,span*.35):
        add(hn,cyl((x+dx,y-side*4,z-9),(x+dx,y,z-1),.9,10),'hierro','1 · Casco')
    return y

def yard(name,x,z,length,r=1.55,sail=True):
    add(name,frustum((x,-length/2,z),(x,-length*.22+.5,z),.45,r,14),'nogal','4 · Arboladura')
    add(name,cyl((x,-length*.22-.5,z),(x,length*.22+.5,z),r,14),'nogal','4 · Arboladura')
    add(name,frustum((x,length*.22-.5,z),(x,length/2,z),r,.45,14),'nogal','4 · Arboladura')
    if sail:
        add(name,ellipsoid((x,0,z-2.2),(2.5,length*.39,2.2),2),'vela','4 · Arboladura')
        for y in np.arange(-length*.38,length*.39,max(5,length/13)):
            rr=2.7+.6*math.cos(y*.31)
            add(name,ellipsoid((x,y,z-2.2),(rr,length/17,rr*.85),2),'vela','4 · Arboladura')
        for y in np.arange(-length*.34,length*.35,max(11,length/7)):
            add(name,torus((x,y,z-2.1),3.0,.32,'Y',16,6),'cuerda_clara','4 · Arboladura')

def shrouds(name,x,side,z0,z1,y0,nlines=5,span=24):
    bottoms=[]; tops=[]
    for k,dx in enumerate(np.linspace(-span/2,span/2,nlines)):
        p0=np.array((x+dx,y0,z0)); p1=np.array((x+dx*.22,side*3.2,z1))
        bottoms.append(p0); tops.append(p1)
        add(name,cyl(p0,p1,.38,8),'cuerda','4 · Arboladura')
        add(name,torus(p0,2.1,.65,'Y',18,6),'oscuro','4 · Arboladura')
        add(name,cyl(p0+np.array((0,0,-8)),p0,.55,8),'hierro','4 · Arboladura')
    for t in np.linspace(.10,.91,16):
        a=bottoms[0]*(1-t)+tops[0]*t; b=bottoms[-1]*(1-t)+tops[-1]*t
        add(name,cyl(a,b,.24,6),'cuerda_clara','4 · Arboladura')

def lower_mast(label,x,z0,z1,platform,yard_z,yard_len,nsh=5):
    name=f'{label} · tramo inferior'; step='4 · Arboladura'
    mast=frustum((x,0,z0),(x,0,z1),4.4 if label=='Palo mayor' else 3.7,1.9,20)
    heel=cyl((x,0,z0-4),(x,0,z0+2),1.9 if label=='Palo mayor' else 1.8,18)
    mast=union([mast,heel],engine='manifold')
    mast=difference([mast,cyl((x,0,z1-16),(x,0,z1+2),1.65 if label=='Palo mayor' else 1.45,16)],engine='manifold')
    add(name,mast,'nogal',step,(0,0,150),[(0,0,125)])
    for zz in np.arange(z0+12,z1-8,28):add(name,torus((x,0,zz),3.4 if zz<platform else 2.2,.38,'Z',20,6),'hierro',step)
    add(name,cyl((x,0,platform-2),(x,0,platform+1),13 if label!='Mesana' else 10,28),'oscuro',step)
    add(name,torus((x,0,platform+1),12 if label!='Mesana' else 9,.8,'Z',28,8),'claro',step)
    for a in np.linspace(0,2*np.pi,12,endpoint=False):
        rr=11 if label!='Mesana' else 8
        add(name,cyl((x+rr*math.cos(a),rr*math.sin(a),platform+1),(x+rr*math.cos(a),rr*math.sin(a),platform+6),.48,8),'claro',step)
    add(name,torus((x,0,platform+6),11 if label!='Mesana' else 8,.55,'Z',28,6),'nogal',step)
    if label!='Mesana':yard(name,x,yard_z,yard_len,1.8,True)
    for side in (-1,1):
        y0=channel(x,side,z0+3,30 if label!='Mesana' else 24)
        shrouds(name,x,side,z0+4,platform+3,y0,nsh,26 if label!='Mesana' else 20)
    return name

def top_mast(label,x,z0,z1,platform,yards):
    name=f'{label} · tramo superior'; step='4 · Arboladura'
    add(name,frustum((x,0,z0-14),(x,0,z1),1.5,.72,16),'claro',step,(0,0,225),[(0,0,190)])
    add(name,cyl((x,0,platform-1.5),(x,0,platform+1),7.5,24),'oscuro',step)
    add(name,torus((x,0,platform+1),7.0,.55,'Z',24,6),'claro',step)
    for z,l in yards:yard(name,x,z,l,1.15,True)
    for side in (-1,1):
        for dx in (-7,0,7):add(name,cyl((x+dx,side*7,platform),(x+dx*.3,side*1.5,z1-8),.28,7),'cuerda','4 · Arboladura')
    return name

lower_mast('Palo mayor',0,deck_z(0)+1,310,274,251,154,6)
top_mast('Palo mayor',0,310,505,374,[(383,112),(459,72)])
lower_mast('Trinquete',145,deck_z(145)+1,282,248,226,128,5)
top_mast('Trinquete',145,282,438,337,[(347,96),(407,62)])
lower_mast('Mesana',-155,deck_z(-155)+1,351,294,0,0,4)
# Antena de mesana y vela latina aferrada sobre ella.
mn='Mesana · tramo inferior'
a=np.array((-225,0,224)); b=np.array((-77,0,375))
add(mn,frustum(a,b,1.8,.65,16),'nogal','4 · Arboladura')
add(mn,frustum(a+np.array((0,0,-2)),b+np.array((0,0,-2)),3.0,2.0,14),'vela','4 · Arboladura')
for t in np.linspace(.07,.93,15):
    p=a*(1-t)+b*t; add(mn,ellipsoid(p,(4.2,3.4,4.2),2),'vela','4 · Arboladura')
for t in np.linspace(.1,.9,7):
    p=a*(1-t)+b*t; add(mn,torus(p,4.0,.34,'Y',16,6),'cuerda_clara','4 · Arboladura')

# Bauprés, tormentín y cebadera.
name='Bauprés y cebadera'; a=np.array((213,0,100)); b=np.array((418.58,0,179))
add(name,frustum(a,b,4.2,1.3,20),'nogal','4 · Arboladura',(145,0,65),[(150,0,45)])
add(name,cyl((213,0,deck_z(213)-4),(213,0,102),2.0,16),'nogal','4 · Arboladura')
for t in np.linspace(.08,.85,9):
    p=a*(1-t)+b*t; add(name,torus(p,3.7*(1-t)+1.2,.45,'Z',18,6),'cuerda','4 · Arboladura')
yard(name,326,148,72,1.0,True)
# Estays principales, reforzados a 0,65–0,8 mm de diámetro.
for p,q,r in [(tuple(b),(145,0,424),.4),((385,0,169),(0,0,488),.38),((145,0,430),(0,0,492),.34),((0,0,492),(-155,0,344),.34),(tuple(b),(226,0,105),.4)]:
    pp=np.array(p,float); qq=np.array(q,float); d=(qq-pp)/np.linalg.norm(qq-pp)
    add('Estays principales',cyl(pp+d*.07,qq-d*.07,r,8),'cuerda','4c · Estays',(0,-90,40),[(0,-80,0)])
META[name]['step']='4b · Bauprés'; META[name]['path']=[(0,0,80)]
# Los estays son elementos flexibles: colocación y tensado manual, no trayectoria rígida.
META['Estays principales']['path']=None

# Jarcia corrida esencial entre vergas y cubierta.
for x,z,length in ((0,251,154),(0,383,112),(145,226,128),(145,347,96)):
    target='Palo mayor · tramo inferior' if x==0 and z==251 else ('Palo mayor · tramo superior' if x==0 else ('Trinquete · tramo inferior' if z==226 else 'Trinquete · tramo superior'))
    for side in (-1,1):
        y=side*(abs(side_y(x,deck_z(x),side,False))-7)
        add(target,cyl((x,side*length*.42,z),(x-14,y,deck_z(x)+8),.30,7),'cuerda_clara','4 · Arboladura')
        add(target,torus((x-14,y,deck_z(x)+8),1.5,.45,'Y',14,6),'oscuro','4 · Arboladura')

# --- Banderas onduladas, con espesor real ----------------------------------
def flag(name,x,z,length=30,height=17,kind='borgona'):
    nu,nv=14,6; verts=[]
    def pos(u,v,off):
        return (x-length*u,2.4*u*math.sin(u*2.4*np.pi+v*.7)+off,z-height*v-2*u)
    for off in (-.24,.24):
        for i in range(nu+1):
            for j in range(nv+1):verts.append(pos(i/nu,j/nv,off))
    n=(nu+1)*(nv+1); faces=[]
    for i in range(nu):
        for j in range(nv):
            a=i*(nv+1)+j; b=(i+1)*(nv+1)+j
            faces.extend([(a,b,b+1),(a,b+1,a+1),(a+n,a+1+n,b+1+n),(a+n,b+1+n,b+n)])
    per=list(range(nv+1))+[i*(nv+1)+nv for i in range(1,nu+1)]+[nu*(nv+1)+j for j in range(nv-1,-1,-1)]+[i*(nv+1) for i in range(nu-1,0,-1)]
    for a,b in zip(per,per[1:]+per[:1]):faces.extend([(a,b,b+n),(a,b+n,a+n)])
    m=trimesh.Trimesh(np.array(verts),np.array(faces),process=True); m.fix_normals()
    step='6 · Coronamiento y banderas'; add(name,m,'blanco' if kind=='borgona' else 'amarillo',step,(-55,0,235),[(-35,0,170)])
    if kind=='borgona':
        # Aspas de Borgoña en relieve sobre ambas caras.
        for off in (-.55,.55):
            add(name,cyl(pos(.06,.08,off),pos(.94,.92,off),.85,8),'rojo',step)
            add(name,cyl(pos(.06,.92,off),pos(.94,.08,off),.85,8),'rojo',step)
    else:
        for off in (-.55,.55):
            for v in (.18,.82):add(name,cyl(pos(.03,v,off),pos(.97,v,off),1.25,8),'rojo',step)
    add(name,cyl((x,0,z-height-2),(x,0,z+2),.55,10),'oro',step)
flag('Bandera de Borgoña · mayor',0,544.5,31,17,'borgona')
flag('Bandera de Borgoña · trinquete',145,474,28,15,'borgona')
flag('Pabellón español · mesana',-155,385,28,15,'espana')

# --- Peana de exposición despiezada ----------------------------------------
for i,(xa,xb) in enumerate(((-150,0),(0,150))):
    name=f'Peana · mitad {i+1}'; step='0 · Peana'; xc=(xa+xb)/2
    add(name,box((150,96,9),(xc,0,-15)),'base',step,(0,0,-45),[(0,0,-35)])
    add(name,box((148,100,2.2),(xc,0,-10.5)),'nogal',step)
    add(name,box((148,100,2.0),(xc,0,-19)),'oscuro',step)
    for xx in (xa+12,xb-12):
        for yy in (-39,39):add(name,ellipsoid((xx,yy,-21),(7,6,3),2),'oscuro',step)
    if i==0:
        for yy in (-30,30):add(name,cyl((-3,yy,-15),(5,yy,-15),2.0,14),'claro',step)
    else:
        # Las cavidades se recortan del cuerpo de la peana derecha.
        base=PARTS[name]['geoms'][0]
        for yy in (-30,30):base=difference([base,cyl((-4,yy,-15),(6,yy,-15),2.25,14)],engine='manifold')
        PARTS[name]['geoms'][0]=base
        PARTS[name]['colors']=['base']*len(base.faces)+PARTS[name]['colors'][12:]
for x in (-105,105):
    name='Peana · mitad 1' if x<0 else 'Peana · mitad 2'; step='0 · Peana'
    for side in (-1,1):
        add(name,cyl((x,side*31,-9),(x,side*26,2.5),3.2,14),'base',step)
        add(name,ellipsoid((x,side*25,3.5),(6,5,2.0),2),'nogal',step)
    add(name,cyl((x,-31,-6),(x,31,-6),2.0,12),'oscuro',step)
for n in list(META):
    if n.startswith('Peana ·'):
        META[n]['step']='7 · Peana'; META[n]['path']=[(0,0,-55)]

# Texto convertido a malla mediante Blender; no son etiquetas sólo visuales.
import bpy

def text_mesh(body,target_width,location,plane='stern'):
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    bpy.ops.object.text_add(); obj=bpy.context.object; obj.data.body=body
    font='/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
    try:obj.data.font=bpy.data.fonts.load(font)
    except Exception:pass
    obj.data.size=1; obj.data.extrude=.025; obj.data.bevel_depth=.004; obj.data.bevel_resolution=1
    bpy.ops.object.convert(target='MESH'); obj=bpy.context.object
    import bmesh
    m=obj.data; bm=bmesh.new(); bm.from_mesh(m); bmesh.ops.triangulate(bm,faces=list(bm.faces)); bm.to_mesh(m); bm.free()
    vs=np.array([tuple(v.co) for v in m.vertices]); fs=[tuple(p.vertices) for p in m.polygons]
    lo=vs.min(axis=0); hi=vs.max(axis=0); vs=(vs-(lo+hi)/2)*(target_width/(hi[0]-lo[0]))
    out=[]
    for u,v,w in vs:
        if plane=='stern':out.append((location[0]-w,location[1]-u,location[2]+v))
        else:out.append((location[0]+u,location[1]-w,location[2]+v))
    mesh=trimesh.Trimesh(np.array(out),np.array(fs),process=True); mesh.fix_normals()
    bpy.data.objects.remove(obj,do_unlink=True)
    return mesh
add('Espejo de popa y escudo real',text_mesh('SAN BARTOLOMÉ',54,(-260,0,87),'stern'),'oro','2 · Cubiertas')
add('Peana · mitad 1',text_mesh('SAN BARTOLOMÉ · 1589',112,(-75,-50.2,-15),'base'),'oro','0 · Peana')

# Beque, tajamar y galerías de aleta: rasgos dominantes en las vistas fotográficas.
for side in (-1,1):
    hn=hull_name(2,side)
    raw=[(205,93),(230,89),(253,79),(276,71),(286,69)]
    pts=[(x,side*(abs(side_y(x,z,side,False))+1.7),z) for x,z in raw[:-1]]+[(286,side*2.25,69)]
    beque_clip=box((120,3.0,120),(240,side*1.5,60))
    add(hn,tube(pts,1.5,12),'oscuro','1 · Casco')
    upper=[(x,y+side*3.2,z+7) for x,y,z in pts]
    add(hn,tube(upper,.8,10),'nogal','1 · Casco')
    for (x,y,z),(ux,uy,uz) in zip(pts[1:-1],upper[1:-1]):add(hn,cyl((x,y,z),(ux,uy,uz),.55,8),'claro','1 · Casco')
    # Tajamar curvo y esbelto: una plegadiza de 6,8 mm, no un triángulo macizo.
    from shapely.geometry import LineString
    cut_line=LineString([(218,6),(249,24),(261,42),(274,61),(286,69)])
    cut_profile=cut_line.buffer(3.4,resolution=5,cap_style=2,join_style=2)
    cutwater=prism_y(list(cut_profile.exterior.coords)[:-1],-3,3)
    seat13=trimesh.load(STRUCT/'alojamientos'/'alojamiento_C13.stl')
    cutwater=difference([cutwater,keel_clearance,seat13],engine='manifold')
    clip=box((120,3.0,110),(240,side*1.5,55))
    cutpiece=intersection([cutwater,clip],engine='manifold')
    # OCCT puede dejar una cara doble de volumen cero junto al alojamiento C13.
    cutpiece_parts=[c for c in cutpiece.split(only_watertight=False) if len(c.faces)>=4 and c.is_volume and c.volume>1e-7]
    cutpiece=trimesh.util.concatenate(cutpiece_parts) if cutpiece_parts else None
    add(hn,cutpiece,'nogal','1 · Casco')
    # Galería corta de popa: libera por completo las dos portas altas de x=-202.
    hn=hull_name(0,side); x=-238; z=112; y=side*(abs(side_y(x,z,side,False))+2.0)
    panel=box((24,4,28),(x,y,z))
    for xx in (x-8,x,x+8):panel=difference([panel,box((5.5,12,14),(xx,y,z+2))],engine='manifold')
    add(hn,panel,'nogal','1 · Casco')
    for xx in (x-8,x,x+8):
        for dx in (-3.2,3.2):add(hn,box((1.1,2,17),(xx+dx,y+side*3,z+2)),'oro','1 · Casco')
        for dz in (-6,10):add(hn,box((5.5,2,1.1),(xx,y+side*3,z+dz)),'oro','1 · Casco')
        add(hn,box((.65,1.6,14),(xx,y+side*3.1,z+2)),'claro','1 · Casco')
        add(hn,box((5.5,1.6,.65),(xx,y+side*3.1,z+2)),'claro','1 · Casco')
    for dz in (-16,16):add(hn,box((24,7,2.2),(x,y+side*2,z+dz)),'nogal','1 · Casco')
    for xx in np.arange(x-10,x+11,5):
        add(hn,ellipsoid((xx,y+side*4,z-12),(1.5,1.5,1.5),1),'oro','1 · Casco')
        add(hn,cyl((xx,y+side*2,z+16),(xx,y+side*2,z+23),.55,8),'claro','1 · Casco')
    add(hn,cyl((x-12,y+side*2,z+24),(x+12,y+side*2,z+24),.9,10),'oro','1 · Casco')

# --- Consolidación, exportación de imprenta y escena Blender ----------------
print('Consolidando piezas…',flush=True)
FINAL={}; records=[]
for name,data in PARTS.items():
    vv=[]; ff=[]; offset=0
    for g in data['geoms']:
        vv.append(np.asarray(g.vertices)); ff.append(np.asarray(g.faces)+offset); offset+=len(g.vertices)
    mesh=trimesh.Trimesh(np.vstack(vv),np.vstack(ff),process=False)
    assert len(mesh.faces)==len(data['colors']),(name,len(mesh.faces),len(data['colors']))
    mesh.visual=trimesh.visual.ColorVisuals(mesh=mesh,face_colors=np.array([rgb(COLORS[c]) for c in data['colors']],dtype=np.uint8))
    FINAL[name]=mesh
    records.append({'name':name,'vertices':len(mesh.vertices),'triangles':len(mesh.faces),'watertight':bool(mesh.is_watertight),'volume_mm3':float(mesh.volume) if mesh.is_watertight else None,'bounds_mm':mesh.bounds.tolist(),'step':META[name]['step'],'explode':META[name]['explode'],'path':META[name]['path'],'manual_flexible':name=='Estays principales'})
    if not mesh.is_watertight:print('AVISO no estanco:',name,flush=True)
    assert mesh.is_watertight and mesh.is_volume and mesh.volume>0,f'Sólido final no válido: {name}'
allmesh=trimesh.util.concatenate(list(FINAL.values()))
print('Piezas:',len(FINAL),'triángulos:',len(allmesh.faces),'estanco global:',allmesh.is_watertight,flush=True)
print('Dimensiones con peana (mm):',(allmesh.bounds[1]-allmesh.bounds[0]).tolist(),flush=True)

# Cotas críticas medidas sobre la geometría que se va a exportar.
shipmesh=trimesh.util.concatenate([m for n,m in FINAL.items() if not n.startswith('Peana ·')])
keelmesh=FINAL['Falsa quilla · 4 mm']
flat=keelmesh.vertices[np.abs(keelmesh.vertices[:,2])<1e-5]
clean_keel_measured=float(flat[:,0].max()-flat[:,0].min())
c7verts=outer.vertices[np.abs(outer.vertices[:,0])<1e-5]
beam_measured=float(2*np.max(np.abs(c7verts[:,1])))
bowsprit_tip=float(FINAL['Bauprés y cebadera'].bounds[1,0])
overall_bowsprit_measured=bowsprit_tip-STERN
height_measured=float(shipmesh.bounds[1,2]-shipmesh.bounds[0,2])
main_deck_vertices=np.vstack([FINAL[deck_name(1,s)].vertices for s in (-1,1)])
c7deck=main_deck_vertices[np.abs(main_deck_vertices[:,0])<1e-5]
main_deck_measured=float(np.min(np.abs(c7deck[:,2]-MAIN_DECK_C7)))
dimension_checks={
 'hull_length_stern_to_stem_mm':{'expected':504.9,'measured':float(outer.bounds[1,0]-outer.bounds[0,0]),'tolerance':.02},
 'overall_length_stern_datum_to_bowsprit_mm':{'expected':671.5,'measured':overall_bowsprit_measured,'tolerance':.04},
 'clean_keel_straight_mm':{'expected':367.2,'measured':clean_keel_measured,'tolerance':.02},
 'maximum_beam_at_C7_mm':{'expected':159.6,'measured':beam_measured,'tolerance':.02},
 'main_deck_datum_C7_mm':{'expected':88.5,'measured':MAIN_DECK_C7,'nearest_exported_surface_error_mm':main_deck_measured,'tolerance':.02},
 'keel_to_mainmast_truck_mm':{'expected':546.5,'measured':height_measured,'tolerance':.03},
 'false_keel_thickness_mm':{'expected':4.0,'measured':float(keelmesh.bounds[1,1]-keelmesh.bounds[0,1]),'tolerance':.02},
 'frame_C7_thickness_mm':{'expected':4.0,'measured':float(FINAL['Cuaderna C07'].bounds[1,0]-FINAL['Cuaderna C07'].bounds[0,0]),'tolerance':.02},
 'station_spacing_mm':{'expected':37.2,'measured':np.diff(STATIONS).tolist(),'tolerance':1e-8},
 'joint_depth_each_mm':{'expected':6.0,'measured':HALF_JOINT,'tolerance':1e-8},
}
for key,check in dimension_checks.items():
 measured=check['measured']
 if isinstance(measured,list):error=float(np.max(np.abs(np.array(measured)-check['expected'])))
 else:error=abs(float(measured)-check['expected'])
 check['error_mm']=error; check['status']='pass' if error<=check['tolerance'] else 'fail'
 assert check['status']=='pass',(key,check)
assert main_deck_measured<.02,('Superficie de cubierta C7',main_deck_measured)
print('Cotas críticas:',json.dumps(dimension_checks,ensure_ascii=False),flush=True)

# STL individuales en mm, centrados y apoyados en Z=0 para su orientación en laminador.
import unicodedata, re
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode(); return re.sub(r'[^A-Za-z0-9]+','_',s).strip('_')
index=[]
for n,(name,mesh) in enumerate(FINAL.items(),1):
    out=mesh.copy(); out.apply_translation(-(out.bounds[0]+out.bounds[1])/2); out.apply_translation((0,0,-out.bounds[0][2]))
    fn=f'{n:03d}_{slug(name)}.stl'; out.export(STL/fn)
    index.append({'part':name,'file':fn,'units':'mm','dimensions_mm':(mesh.bounds[1]-mesh.bounds[0]).tolist(),'centered_for_print':True})
(REPORT/'indice_stl.json').write_text(json.dumps(index,ensure_ascii=False,indent=2),encoding='utf-8')

# 3MF monocromo: todas las piezas nombradas en posición de montaje.
scene3=trimesh.Scene()
for name,mesh in FINAL.items():scene3.add_geometry(mesh.copy(),geom_name=name,node_name=name)
path3=MODEL/'Galeón San Bartolomé 1589 · escala 1-72.3mf'
scene3.export(path3)

# Materiales glTF compatibles; colores hex sRGB convertidos una sola vez a lineal.
def linear(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)

# Vetas de nogal y peral horneadas como mapas PBR sRGB + normal Non-Color.
# Son acabado visual: no sustituyen tablazón, cintas ni ningún relieve imprimible.
from PIL import Image
from scipy.ndimage import gaussian_filter
TEXTURES=MODEL/'texturas'; TEXTURES.mkdir(parents=True,exist_ok=True)
def wood_maps(key,seed):
    size=1024; rng=np.random.default_rng(seed)
    u,v=np.meshgrid(np.linspace(0,1,size),np.linspace(0,1,size))
    broad=gaussian_filter(rng.normal(size=(size,size)),sigma=(18,55)); broad/=max(1e-8,broad.std())
    fibres=gaussian_filter(rng.normal(size=(size,size)),sigma=(1.0,28)); fibres/=max(1e-8,fibres.std())
    phase=72*v+1.7*np.sin(2*np.pi*(u*.65+v*.16))+.55*np.sin(2*np.pi*(u*2.1-v*.35))
    for ku,kv in ((.23,.31),(.72,.68),(.48,.87)):
        r=((u-ku)/.13)**2+((v-kv)/.032)**2
        phase+=2.8*np.exp(-r)*np.sin(np.sqrt(r+.02)*3.2)
    lines=np.maximum(0,np.cos(2*np.pi*phase))**20
    height=.12*fibres+.045*broad-.22*lines
    tone=1+.048*fibres+.038*broad-.13*lines
    base=np.array(rgb(COLORS[key])[:3],float)
    pixels=np.clip(base[None,None,:]*tone[:,:,None]+np.array([3.5,1.8,.3])*broad[:,:,None],0,255).astype(np.uint8)
    dy,dx=np.gradient(height); strength=2.2
    normal=np.dstack((-dx*strength,-dy*strength,np.ones_like(dx))); normal/=np.linalg.norm(normal,axis=2,keepdims=True)
    normal=((normal*.5+.5)*255).astype(np.uint8)
    bp=TEXTURES/f'{key}_color.png'; npth=TEXTURES/f'{key}_normal.png'
    Image.fromarray(pixels,'RGB').save(bp); Image.fromarray(normal,'RGB').save(npth)
    return bp,npth
wood_keys={'casco','nogal','claro','cubierta','base'}
wood_images={key:wood_maps(key,1729+i*97) for i,key in enumerate(sorted(wood_keys))}
matobjs={}
for key,h in COLORS.items():
    c=rgb(h); mat=bpy.data.materials.new(key); mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links; bs=nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=tuple(linear(v/255) for v in c[:3])+(1,)
    bs.inputs['Roughness'].default_value=.42 if key in ('oro','bronce','hierro') else .67
    if key in ('oro','bronce','hierro'):bs.inputs['Metallic'].default_value=.55
    if key in wood_keys:
        bp,npth=wood_images[key]
        color_img=bpy.data.images.load(str(bp),check_existing=True); color_img.colorspace_settings.name='sRGB'; color_img.pack()
        normal_img=bpy.data.images.load(str(npth),check_existing=True); normal_img.colorspace_settings.name='Non-Color'; normal_img.pack()
        tex=nodes.new('ShaderNodeTexImage'); tex.image=color_img; tex.label='Veta sRGB'; links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        bs.inputs['Base Color'].default_value=(1,1,1,1)
        nt=nodes.new('ShaderNodeTexImage'); nt.image=normal_img; nt.label='Veta Non-Color'
        nm=nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=.32
        links.new(nt.outputs['Color'],nm.inputs['Color']); links.new(nm.outputs['Normal'],bs.inputs['Normal'])
        bs.inputs['Roughness'].default_value=.58 if key!='base' else .5
    matobjs[key]=mat

def add_box_uv(me,name):
    """Proyección UV determinista en mm; veta longitudinal o vertical según la pieza."""
    nv=len(me.vertices); co=np.empty(nv*3,dtype=np.float64); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)*1000
    nl=len(me.loops); lv=np.empty(nl,dtype=np.int32); me.loops.foreach_get('vertex_index',lv)
    npoly=len(me.polygons); totals=np.empty(npoly,dtype=np.int32); me.polygons.foreach_get('loop_total',totals)
    normals=np.empty(npoly*3,dtype=np.float64); me.polygons.foreach_get('normal',normals); normals=normals.reshape(-1,3)
    faces=np.repeat(np.arange(npoly),totals); dominant=np.argmax(np.abs(normals[faces]),axis=1)
    vertical=any(word in name.lower() for word in ('tramo inferior','tramo superior','cabrestante','farol'))
    grain=np.full(nl,2 if vertical else 0,dtype=np.int32); mask=dominant==grain
    grain[mask]=2 if not vertical else 0; cross=3-grain-dominant
    offset=(sum(ord(ch) for ch in name)%97)/97
    uv=np.column_stack((co[lv,grain]/180+offset,co[lv,cross]/44+offset*.37)).astype(np.float32)
    layer=me.uv_layers.new(name='UVMap'); layer.data.foreach_set('uv',uv.ravel())
for name,data in PARTS.items():
    mesh=FINAL[name]; me=bpy.data.meshes.new(name); me.from_pydata((mesh.vertices*.001).tolist(),[],mesh.faces.tolist()); me.update(); add_box_uv(me,name)
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    used=[]
    for c in data['colors']:
        if c not in used:used.append(c)
    for c in used:me.materials.append(matobjs[c])
    lookup={c:i for i,c in enumerate(used)}
    for p,c in zip(me.polygons,data['colors']):p.material_index=lookup[c]; p.use_smooth=True
    try:me.set_sharp_from_angle(angle=.65)
    except Exception:pass
    ob['paso_montaje']=META[name]['step']; ob['vector_explosion_mm']=META[name]['explode']; ob['trayectoria_mm']=META[name]['path'] or []
    ob['unidades_fuente']='milímetros'; ob['escala']='1:72'
bpy.context.scene['source_up_axis']='z'; bpy.context.scene['export_up_axis']='y'; bpy.context.scene['modelo']='Galeón San Bartolomé (1589), escala 1:72'
bpy.context.scene.unit_settings.system='METRIC'; bpy.context.scene.unit_settings.length_unit='MILLIMETERS'
# Guardar fuente editable y auto contenida antes de añadir estudio de render.
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(MODEL/'Galeón San Bartolomé 1589 · fuente.blend'))
bpy.ops.object.select_all(action='SELECT')
pathglb=ROOT/'Galeón San Bartolomé 1589.glb'
bpy.ops.export_scene.gltf(filepath=str(pathglb),export_format='GLB',use_selection=True,export_apply=True,export_materials='EXPORT',export_texcoords=True,export_normals=True,export_tangents=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=True)

# Añadir metadatos de eje al propio asset GLB sin alterar la geometría.
import struct
raw=pathglb.read_bytes(); magic,ver,total=struct.unpack_from('<III',raw,0); jlen,jtype=struct.unpack_from('<II',raw,12)
gjson=json.loads(raw[20:20+jlen]); gjson.setdefault('asset',{})['extras']={'up_axis':'y','front':'starboard_broadside_+Z','units':'metres','scale':'1:72'}
jb=json.dumps(gjson,separators=(',',':'),ensure_ascii=False).encode(); jb+=b' '*((-len(jb))%4)
rest=raw[20+jlen:]; out=struct.pack('<III',magic,ver,12+8+len(jb)+len(rest))+struct.pack('<II',len(jb),0x4E4F534A)+jb+rest; pathglb.write_bytes(out)

# Informe de fabricación y catálogo de montaje para el visor.
(REPORT/'piezas_y_montaje.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
(REPORT/'resumen_modelo.json').write_text(json.dumps({'scale':'1:72','parts':len(FINAL),'triangles':len(allmesh.faces),'bounds_including_stand_mm':allmesh.bounds.tolist(),'dimension_checks':dimension_checks,'minimum_design_features_mm':{'rigging_diameter':.48,'rail_baluster_diameter':1.44,'flag_thickness':.48,'fit_diametral_clearance':.25},'physical_print_test':'unverified','slicer_and_gcode':'not_executed'},ensure_ascii=False,indent=2),encoding='utf-8')
(REPORT/'cotas_criticas.json').write_text(json.dumps(dimension_checks,ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(MODEL/'STL por piezas · Galeón San Bartolomé.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(STL.glob('*.stl')):z.write(p,'STL/'+p.name)
    z.write(REPORT/'indice_stl.json','indice_stl.json')

# Estudio Cycles CPU para revisar silueta y detalles.
scene=bpy.context.scene; scene.render.engine='CYCLES'; scene.cycles.device='CPU'; scene.cycles.samples=24
scene.render.resolution_x=1100; scene.render.resolution_y=850; scene.render.resolution_percentage=100
world=bpy.data.worlds.new('Estudio neutro'); world.use_nodes=True; world.node_tree.nodes['Background'].inputs[0].default_value=(.25,.25,.25,1); world.node_tree.nodes['Background'].inputs[1].default_value=.32; scene.world=world
scene.view_settings.view_transform='AgX'
try:scene.view_settings.look='AgX - Medium High Contrast'
except Exception:pass
scene.view_settings.exposure=-.4
floor=box((1600,1600,20),(0,0,-34)); me=bpy.data.meshes.new('suelo'); me.from_pydata((floor.vertices*.001).tolist(),[],floor.faces.tolist()); ob=bpy.data.objects.new('Suelo · excluido de exportación',me); bpy.context.collection.objects.link(ob)
mat=bpy.data.materials.new('suelo_gris'); mat.use_nodes=True; mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.12,.13,.14,1); mat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.8; me.materials.append(mat)
def area(name,loc,power,size):
    d=bpy.data.lights.new(name,'AREA'); d.energy=power; d.shape='DISK'; d.size=size; o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o); o.location=loc
    q=(np.array((0,0,.22))-np.array(loc)); o.rotation_euler=np.array(q.to_track_quat('-Z','Y').to_euler()) if False else (0,0,0)
    from mathutils import Vector
    o.rotation_euler=(Vector((0,0,.22))-o.location).to_track_quat('-Z','Y').to_euler()
area('Luz principal',(.25,-.45,.85),32,.65); area('Luz de popa',(-.55,.35,.55),22,.55); area('Luz cenital',(.1,.1,1.0),28,.5)
camd=bpy.data.cameras.new('Cámara'); cam=bpy.data.objects.new('Cámara',camd); bpy.context.collection.objects.link(cam); scene.camera=cam; camd.clip_start=.005; camd.clip_end=20
from mathutils import Vector
def render_view(label,loc,target):
    cam.location=loc; cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler(); camd.type='ORTHO'; camd.ortho_scale=.86
    scene.render.filepath=str(RENDER/f'{label}.png'); bpy.ops.render.render(write_still=True)
render_view('01 · vista de estribor',(.68,-.93,.57),(.04,0,.245))
render_view('02 · espejo de popa',(-.72,-.80,.49),(-.03,0,.24))
render_view('03 · cubierta y arboladura',(.46,-.48,1.05),(.03,0,.20))
print('Modelo y exportaciones generados.',flush=True)
