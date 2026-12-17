# Galeon San Bartolome 1589 - FreeCAD parametrico 1:72 (mm)
import FreeCAD as App, Part, Mesh, json, math, os
doc=App.newDocument("GaleonSanBartolome")
sheet=doc.addObject("Spreadsheet::Sheet","Parametros")
params=[("eslora_casco_mm",504.9),("eslora_baupres_mm",671.5),("quilla_limpia_mm",367.2),
("manga_C7_mm",159.6),("cubierta_C7_mm",88.5),("altura_total_mm",546.5),
("cuadernas",13),("separacion_estaciones_mm",37.2),("espesor_cuaderna_mm",4.0)]
for i,(k,v) in enumerate(params,1):
    sheet.set("A%d"%i,k); sheet.set("B%d"%i,str(v))
secs=json.load(open("/tmp/galeon_sections.json"))
wires=[]
for s in secs:
    x=s["x"]; pts=s["pts"]
    # perfil cerrado: centro quilla -> estribor arriba -> cubierta -> babor abajo
    ring=[App.Vector(x,0,pts[0][1])]
    ring+=[App.Vector(x,y,z) for y,z in pts[1:]]
    ring+=[App.Vector(x,-y,z) for y,z in reversed(pts[1:])]
    ring.append(ring[0])
    wires.append(Part.makePolygon(ring))
hull=Part.makeLoft(wires,True,True)
parts=[hull]
def cone(p1,p2,r1,r2):
    v=App.Vector(*p2)-App.Vector(*p1); h=v.Length
    return Part.makeCone(r1,r2,h,App.Vector(*p1),v)
def cyl(p1,p2,r):
    v=App.Vector(*p2)-App.Vector(*p1)
    return Part.makeCylinder(r,v.Length,App.Vector(*p1),v)
def box(x0,x1,yw,z0,z1):
    return Part.makeBox(x1-x0,2*yw,z1-z0,App.Vector(x0,-yw,z0))
# falsa quilla: placa 4mm siguiendo keel_z (aprox por tramos)
for a,b in zip(secs[::4],secs[4::4]):
    parts.append(box(a["x"],b["x"],2.0,min(a["kz"],b["kz"])-2,max(a["kz"],b["kz"])+6))
# castillos: alcazar escalonado popa y castillo proa (cotas estimadas desde arrufo)
parts.append(box(-252,-170,34,120,150)); parts.append(box(-240,-150,40,105,128))
parts.append(box(150,232,36,100,122))
# arboladura (fuente build_galeon.py)
parts.append(cone((0,0,89.5),(0,0,310),4.4,1.9)); parts.append(cone((0,0,296),(0,0,505),1.5,0.72))
parts.append(cone((145,0,95),(145,0,282),3.7,1.9)); parts.append(cone((145,0,268),(145,0,438),1.5,0.72))
parts.append(cone((-155,0,110),(-155,0,351),3.7,1.9))
parts.append(cone((-225,0,224),(-77,0,375),1.8,0.65))  # antena mesana
parts.append(cone((213,0,100),(418.58,0,179),4.2,1.3)) # baupres
for x,z,l,r in [(0,251,154,1.8),(0,383,112,1.15),(0,459,72,1.15),(145,226,128,1.8),(145,347,96,1.15),(145,407,62,1.15),(326,148,72,1.0)]:
    parts.append(cyl((x,-l/2,z),(x,l/2,z),r))
for x,z,r in [(0,274,13),(0,374,7.5),(145,248,13),(145,337,7.5),(-155,294,10)]:
    parts.append(cyl((x,0,z-2),(x,0,z+1),r))  # cofas
parts.append(cyl((0,0,500),(0,0,546.5),0.55))  # asta bandera mayor -> altura total
parts.append(box(-30,1,0.24,526,543))          # bandera (solido fino)
shape=parts[0]
for p in parts[1:]: shape=shape.fuse(p)
shape=shape.removeSplitter()
obj=doc.addObject("Part::Feature","Galeon"); obj.Shape=shape
doc.recompute()
os.makedirs(os.path.expanduser("~/muse-work/galeon-freecad"),exist_ok=True)
out=os.path.expanduser("~/muse-work/galeon-freecad")
doc.saveAs(out+"/galeon-san-bartolome-freecad.FCStd")
shape.exportStep(out+"/galeon-san-bartolome-freecad.step")
mesh=Mesh.Mesh(shape.tessellate(0.15))
mesh.write(out+"/galeon-san-bartolome-freecad.stl")
bb=shape.BoundBox
print("solidos",len(shape.Solids),"valido",shape.isValid(),"cerrado",shape.isClosed())
print("bbox X %.2f Y %.2f Z %.2f"%(bb.XLength,bb.YLength,bb.ZLength))
print("xmin %.2f xmax %.2f zmax %.2f"%(bb.XMin,bb.XMax,bb.ZMax))
print("triangulos",mesh.CountFacets,"volumen %.0f"%shape.Volume)
