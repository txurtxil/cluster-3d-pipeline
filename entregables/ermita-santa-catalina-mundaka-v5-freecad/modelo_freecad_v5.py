#!/usr/bin/env python3
# Ermita de Santa Catalina de Mundaka v5 - FreeCAD parametrico
# Cotas LiDAR GeoEuskadi 2017 (README v3): nave cubierta 18,2 m; tejado
# 13,5 m ancho; alero 9,9 m; cumbrera 12,85 m; espadana 16,4 m;
# anexo 3,5 m fondo. Escala impresion 4,6 mm/m. Geometria de detalle
# (posiciones de huecos, escalinata, contrafuertes, promontorio) tomada
# de las coordenadas del script v3 modelo_blender_v3.py (mm de modelo),
# estimadas desde fotos en la v3 y declaradas como tales en el README.
import math, os, sys, time
import FreeCAD as App
import Part
import Mesh, MeshPart

t0 = time.time()
OUT = os.path.expanduser("~/muse-work/ermita-v5")
os.makedirs(OUT, exist_ok=True)

doc = App.newDocument("ErmitaSantaCatalinaMundakaV5")
sheet = doc.addObject("Spreadsheet::Sheet", "Parametros")
params = [
    ("escala_mm_por_m", 4.6, "escala de impresion"),
    ("nave_cubierta_m", 18.2, "LiDAR GeoEuskadi 2017"),
    ("tejado_ancho_m", 13.5, "LiDAR"),
    ("alero_m", 9.9, "LiDAR"),
    ("cumbrera_m", 12.85, "LiDAR"),
    ("espadana_m", 16.4, "LiDAR"),
    ("anexo_fondo_m", 3.5, "LiDAR"),
    ("ground_mm", 9.0, "cota meseta en modelo v3"),
]
for i, (name, val, note) in enumerate(params, start=1):
    sheet.set(f"A{i}", name); sheet.set(f"B{i}", str(val)); sheet.set(f"C{i}", note)
    sheet.setAlias(f"B{i}", name)
doc.recompute()

G = 9.0            # meseta
NX0, NX1 = -40.0, 40.0
HW = 28.5
EAVE = G + 45.5
RIDGE = EAVE + 13.6
SILL = G + 5.5
parts = []

def box(x0, x1, y0, y1, z0, z1):
    s = Part.makeBox(x1-x0, y1-y0, z1-z0, App.Vector(x0, y0, z0))
    parts.append(s); return s

def prism(profile, axis, a0, a1, add=True):
    # profile: [(u,z)] en plano perpendicular a axis ('x': u=y, 'y': u=x)
    pts = []
    for u, z in profile:
        pts.append(App.Vector(a0, u, z) if axis == "x" else App.Vector(u, a0, z))
    wire = Part.makePolygon(pts + [pts[0]])
    face = Part.Face(wire)
    d = App.Vector(a1-a0, 0, 0) if axis == "x" else App.Vector(0, a1-a0, 0)
    s = face.extrude(d)
    if add: parts.append(s)
    return s

def arch_profile(half_w, z_base, z_spring, z_top, center=0.0, pointed=True, n=10):
    # perfil ojival: jambas rectas + dos arcos hasta la clave
    pts = [(center-half_w, z_base), (center-half_w, z_spring)]
    for i in range(1, n+1):
        t = i/n
        # arco izquierdo: de (-hw,z_spring) a (0,z_top), curva ojival
        u = -half_w * (1-t)**0.8
        z = z_spring + (z_top-z_spring) * (math.sin(t*math.pi/2)**0.9)
        pts.append((center+u, z))
    for i in range(1, n+1):
        t = i/n
        u = half_w * (t**0.8)
        z = z_top - (z_top-z_spring) * (math.sin(t*math.pi/2)**0.9)
        pts.append((center+u, z))
    pts.append((center+half_w, z_base))
    return pts

def cyl(p0, p1, r, add=True):
    a, b = App.Vector(*p0), App.Vector(*p1)
    d = b - a
    s = Part.makeCylinder(r, d.Length, a, d)
    if add: parts.append(s)
    return s

def torus(center, r_major, r_minor, axis):
    s = Part.makeTorus(r_major, r_minor, App.Vector(*center), App.Vector(*axis))
    parts.append(s); return s

def sphere(center, r):
    s = Part.makeSphere(r, App.Vector(*center))
    parts.append(s); return s

# ---------------- promontorio ----------------
poly = list(reversed([(84,0),(80,28),(64,46),(26,55),(-34,54),(-70,44),(-86,23),(-90,0),
        (-86,-23),(-70,-44),(-34,-54),(26,-55),(64,-46),(80,-28)]))
def frustum(z0, z1, scale0):
    bot = [App.Vector(x*scale0, y*scale0, z0) for x, y in poly]
    top = [App.Vector(x, y, z1) for x, y in poly]
    w0 = Part.makePolygon(bot + [bot[0]])
    w1 = Part.makePolygon(top + [top[0]])
    s = Part.makeLoft([w0, w1], True, True)
    parts.append(s); return s
frustum(0, 7.0, 0.94)
frustum(7.0, G, 0.99)
box(52, 83, -7.5, 7.5, G, G+0.8)  # camino

# ---------------- nave ----------------
nave = prism([(-HW, G-1), (HW, G-1), (HW, EAVE), (0, RIDGE), (-HW, EAVE)],
             "x", NX0, NX1, add=False)
cuts = []
cuts.append(prism(arch_profile(4.05, SILL-0.2, SILL+14.2, SILL+19.2),
                  "x", NX1-3.1, NX1+0.7, add=False))                    # puerta
OC_Z = SILL + 29.0
cuts.append(cyl((NX1-3.9, 0, OC_Z), (NX1+1.5, 0, OC_Z), 3.65, add=False))  # oculo
for side in (1, -1):
    for xc in (24.0, 0.0, -24.0):
        zc = EAVE - 11.0
        cuts.append(cyl((xc, side*(HW-4.0), zc), (xc, side*(HW+2.5), zc), 3.35, add=False))
cuts.append(cyl((NX0-2.5, 0, EAVE-10), (NX0+4.0, 0, EAVE-10), 3.1, add=False))  # trasera
for c in cuts:
    nave = nave.cut(c)
parts.append(nave)
box(NX0-0.8, NX1+0.8, -HW-0.9, HW+0.9, G, G+8)  # zocalo
for side in (1, -1):  # cornisa
    y0, y1 = (HW-0.4, HW+1.5) if side > 0 else (-HW-1.5, -HW+0.4)
    box(NX0-0.4, NX1, y0, y1, EAVE-2.2, EAVE-0.5)
# contrafuertes
for side in (1, -1):
    for xc in (36.0, 12.0, -12.0, -36.0):
        yw, yo = side*(HW-2), side*(HW+4.2)
        prof = [(yw, G), (yo, G), (yo, EAVE-6.5), (side*(HW+0.5), EAVE-0.6),
                (yw, EAVE-0.6)]
        if side < 0: prof = prof[::-1]
        prism(prof, "x", xc-3.0, xc+3.0)
# sillares esquina (simplificados a bloques alternos)
for fx, sgn in ((NX1, 1), (NX0, -1)):
    for side in (1, -1):
        z, i = G+7, 0
        while z < EAVE-2.5:
            ln = 4.6 if i % 2 == 0 else 2.8
            xa, xb = fx-sgn*0.4, fx+sgn*0.65
            ya, yb = side*(HW-ln), side*(HW+0.65)
            box(min(xa,xb), max(xa,xb), min(ya,yb), max(ya,yb), z, z+4.2)
            z += 4.7; i += 1

# ---------------- tejado ----------------
def roof(x0, x1, hw, eave_top, ridge_top):
    yo = hw + 3.4
    prof = [(-yo, eave_top-1.9), (-hw+1.2, eave_top-4.6), (0, ridge_top-3.0),
            (hw-1.2, eave_top-4.6), (yo, eave_top-1.9), (yo, eave_top),
            (0, ridge_top), (-yo, eave_top)]
    prism(prof, "x", x0, x1)
    cyl((x0, 0, ridge_top-0.35), (x1, 0, ridge_top-0.35), 1.72)  # cumbrera
roof(NX0-3.2, NX1+0.6, HW, EAVE+1.9, RIDGE+2.2)
# remate escalonado hastial
for side in (1, -1):
    steps = 8
    y_start, z_start = HW+0.4, EAVE-0.4
    y_end, z_end = 3.4, RIDGE+0.7
    dy = (y_start-y_end)/steps; dz = (z_end-z_start)/steps
    prof = [(side*y_start, z_start-2.6), (side*y_start, z_start)]
    y, z = y_start, z_start
    for _ in range(steps):
        y -= dy; prof.append((side*y, z))
        z += dz; prof.append((side*y, z))
    prof.append((side*y_end, z_end-2.6))
    if side < 0: prof = prof[::-1]
    prism(prof, "x", NX1-0.55, NX1+0.85)
prism([(-8.5, RIDGE-4.0), (8.5, RIDGE-4.0), (0, RIDGE+4.2)], "x", NX1-2.5, NX1+0.9)

# ---------------- espadana ----------------
ESP_X0, ESP_X1 = 33.8, 40.6
esp = prism([(-6.4, RIDGE-5.5), (6.4, RIDGE-5.5), (5.2, RIDGE+1.5),
             (5.2, RIDGE+12.5), (3.9, RIDGE+15.2), (-3.9, RIDGE+15.2),
             (-5.2, RIDGE+12.5), (-5.2, RIDGE+1.5)], "x", ESP_X0, ESP_X1, add=False)
esp = esp.cut(prism(arch_profile(2.35, RIDGE+2.2, RIDGE+10.2, RIDGE+13.2),
                    "x", ESP_X0-2, ESP_X1+2, add=False))
parts.append(esp)
box(ESP_X0-0.8, ESP_X1+0.8, -6.1, 6.1, RIDGE+15.0, RIDGE+16.4)  # losa
# piramide: loft de secciones cuadradas (sin transformGeometry)
def square_wire(cx, hx, hy, z):
    pts=[App.Vector(cx-hx,-hy,z),App.Vector(cx+hx,-hy,z),App.Vector(cx+hx,hy,z),App.Vector(cx-hx,hy,z)]
    return Part.makePolygon(pts+[pts[0]])
pyr = Part.makeLoft([square_wire(37.2,2.81,4.53,RIDGE+16.3),
                     square_wire(37.2,0.03,0.05,RIDGE+19.7)], True, True)
parts.append(pyr)
box(36.2, 38.2, -3.0, 3.0, RIDGE+10.9, RIDGE+11.9)  # viga
# campana por revolucion
prof_pts = [(2.45, RIDGE+4.6), (2.65, RIDGE+5.2), (2.1, RIDGE+7.6),
            (1.25, RIDGE+9.6), (0.65, RIDGE+10.6), (0.65, RIDGE+11.2),
            (0.0, RIDGE+11.2), (0.0, RIDGE+4.6)]
wire = Part.makePolygon([App.Vector(37.2+r, 0, z) for r, z in prof_pts] +
                        [App.Vector(37.2+prof_pts[0][0], 0, prof_pts[0][1])])
bell = Part.Face(wire).revolve(App.Vector(37.2, 0, 0), App.Vector(0, 0, 1), 360)
parts.append(bell)
# cruz de forja
cyl((37.2, 0, RIDGE+15.5), (37.2, 0, RIDGE+26.2), 0.34)
cyl((37.2, -2.5, RIDGE+23.9), (37.2, 2.5, RIDGE+23.9), 0.30)
for yy, zz in ((0, RIDGE+26.5), (-2.75, RIDGE+23.9), (2.75, RIDGE+23.9), (0, RIDGE+22.2)):
    sphere((37.2, yy, zz), 0.62)

# ---------------- puerta y oculo ----------------
frame = prism(arch_profile(5.45, SILL-0.4, SILL+15.2, SILL+20.6),
              "x", NX1-0.5, NX1+0.95, add=False)
frame = frame.cut(prism(arch_profile(4.05, SILL-1, SILL+14.2, SILL+19.2),
                        "x", NX1-1.5, NX1+2, add=False))
parts.append(frame)
prism(arch_profile(3.8, SILL, SILL+13.8, SILL+18.7), "x", NX1-3.1, NX1-2.15)  # hoja
for gy in (-3.0, -1.5, 0.0, 1.5, 3.0):
    box(NX1-2.1, NX1-1.35, gy-0.30, gy+0.30, SILL+0.6, SILL+16.8)
for z in (SILL+4.2, SILL+8.6, SILL+13.0):
    box(NX1-2.1, NX1-1.35, -3.7, 3.7, z, z+0.6)
star = []
for k in range(16):
    a = math.radians(90 + 22.5*k)
    rr = 6.9 if k % 2 == 0 else 5.1
    star.append((rr*math.cos(a), OC_Z + rr*math.sin(a)))
star_s = prism(star, "x", NX1-0.8, NX1+0.9, add=False)
star_s = star_s.cut(cyl((NX1-3, 0, OC_Z), (NX1+3, 0, OC_Z), 3.7, add=False))
parts.append(star_s)
cyl((NX1-4.5, 0, OC_Z), (NX1-2.9, 0, OC_Z), 3.6)       # cristal oculo
torus((NX1+0.55, 0, OC_Z), 3.9, 0.6, (1, 0, 0))
box(NX1-3.1, NX1-2.3, -0.38, 0.38, OC_Z-3.55, OC_Z+3.55)
box(NX1-3.1, NX1-2.3, -3.55, 3.55, OC_Z-0.38, OC_Z+0.38)
# ventanas laterales y trasera: cristal + anillo + cruceta
for side in (1, -1):
    for xc in (24.0, 0.0, -24.0):
        zc = EAVE - 11.0
        cyl((xc, side*(HW-4.7), zc), (xc, side*(HW-3.1), zc), 3.3)
        torus((xc, side*(HW+0.35), zc), 3.65, 0.62, (0, 1, 0))
        box(xc-0.36, xc+0.36, side*(HW-3.3)-0.45, side*(HW-3.3)+0.45, zc-3.25, zc+3.25)
        box(xc-3.25, xc+3.25, side*(HW-3.3)-0.45, side*(HW-3.3)+0.45, zc-0.36, zc+0.36)
cyl((NX0+3.1, 0, EAVE-10), (NX0+4.7, 0, EAVE-10), 3.05)
cyl((NX0-0.7, 0, EAVE-10), (NX0+0.3, 0, EAVE-10), 4.0)  # marco trasero

# ---------------- escalinata doble pegada a fachada ----------------
box(NX1-0.5, 53.0, -8.5, 8.5, G, SILL)               # rellano
box(NX1-0.5, 53.8, -9.3, 9.3, G, G+2.4)
for side in (1, -1):
    prof = [(side*7.8, G), (side*27.8, G), (side*7.8, SILL)]
    if side < 0: prof = prof[::-1]
    prism(prof, "x", 51.9, 53.0)                     # muelle
    for i in range(7):
        y_a = 8.5 + i*2.7; y_b = y_a + 2.9
        top = SILL - (i+1)*(SILL-G)/7.6
        y0, y1 = (y_a, y_b) if side > 0 else (-y_b, -y_a)
        box(NX1-0.3, 52.05, y0, y1, G, top)          # peldanos
    for yy in (8.7, 13.6, 18.5, 23.4, 27.2):
        base_z = SILL - max(0.0, (yy-8.5)/19.3)*(SILL-G)
        box(52.05, 52.85, side*yy-0.4, side*yy+0.4, base_z-0.5, base_z+7.3)
    cyl((52.45, side*8.2, SILL+7.5), (52.45, side*27.6, G+7.8), 0.55)
    cyl((52.45, side*8.2, SILL+3.9), (52.45, side*27.6, G+4.2), 0.40)
for yy in (-8.2, 0.0, 8.2):
    box(52.05, 52.85, yy-0.4, yy+0.4, SILL-0.5, SILL+7.3)
cyl((52.45, -8.5, SILL+7.5), (52.45, 8.5, SILL+7.5), 0.55)

# ---------------- anexo trasero ----------------
AX0, AX1, AHW = -56.5, -38.5, 26.0
A_EAVE, A_RIDGE = G+28.0, G+34.0
annex = prism([(-AHW, G-1), (AHW, G-1), (AHW, A_EAVE), (0, A_RIDGE), (-AHW, A_EAVE)],
              "x", AX0, AX1, add=False)
for side in (1, -1):
    a0 = side*AHW-3.4 if side > 0 else -AHW-0.8
    a1 = side*AHW+0.8 if side > 0 else -AHW+3.4
    annex = annex.cut(prism(arch_profile(2.8, G+8.5, G+18.0, G+22.0, center=-47.5),
                            "y", a0, a1, add=False))
annex = annex.cut(prism(arch_profile(3.6, G+0.4, G+13.5, G+18.2),
                        "x", AX0-0.8, AX0+3.2, add=False))
parts.append(annex)
roof(AX0-3.0, AX1+1.6, AHW, A_EAVE+1.7, A_RIDGE+2.0)
for side in (1, -1):
    prism(arch_profile(2.55, G+8.7, G+17.7, G+21.5, center=-47.5),
          "y", side*(AHW-3.2)-0.45, side*(AHW-3.2)+0.45)
prism(arch_profile(3.35, G+0.5, G+13.1, G+17.7), "x", AX0+2.3, AX0+4.0)

# ---------------- arco y muros en ruina ----------------
arch_prof = [(-84.0, G), (-56.5, G), (-56.5, G+23.0), (-62.0, G+23.0),
             (-63.5, G+20.0), (-71.0, G+21.0), (-74.0, G+17.5), (-84.0, G+18.5)]
wall = prism(arch_prof, "y", 23.5, 27.3, add=False)
wall = wall.cut(prism(arch_profile(5.2, G-1, G+12.0, G+17.2, center=-70.0),
                      "y", 22.5, 28.3, add=False))
parts.append(wall)
band = prism(arch_profile(6.8, G, G+12.0, G+18.8, center=-70.0),
             "y", 23.1, 27.7, add=False)
band = band.cut(prism(arch_profile(5.2, G-1.0, G+12.0, G+17.2, center=-70.0),
                      "y", 22.5, 28.3, add=False))
parts.append(band)
prism([(-82, G), (-56.5, G), (-56.5, G+7.5), (-64, G+8.6), (-72, G+6.2),
       (-82, G+7.2)], "y", -27.3, -23.5)
prism([(-26, G), (26, G), (26, G+5.8), (10, G+7.2), (-6, G+5.2), (-26, G+6.6)],
      "x", -84.5, -81.0)

# canalones y bajantes
for side in (1, -1):
    cyl((NX0-2.8, side*(HW+3.9), EAVE+1.2), (NX1+0.6, side*(HW+3.9), EAVE+1.2), 0.95)
    cyl((AX0-2.8, side*(AHW+3.9), A_EAVE+1.0), (AX1+1.4, side*(AHW+3.9), A_EAVE+1.0), 0.85)
    for gx in (NX1-1.5, NX0+1.5):
        cyl((gx, side*(HW+3.55), EAVE-1.3), (gx, side*(HW+3.55), G+1.2), 0.62)

print(f"solidos elementales: {len(parts)}")
# objetos nombrados en el documento (editable) + fusion final
obj = doc.addObject("Part::Feature", "ErmitaV5")
shape = parts[0].fuse(parts[1:])
shape = shape.removeSplitter()
obj.Shape = shape
doc.recompute()

bb = shape.BoundBox
print(f"bbox mm: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}")
print(f"solidos: {len(shape.Solids)}  cerrado: {shape.isClosed()}  "
      f"valido: {shape.isValid()}  volumen mm3: {shape.Volume:.0f}")

doc.saveAs(os.path.join(OUT, "ermita-santa-catalina-mundaka-v5.FCStd"))
shape.exportStep(os.path.join(OUT, "ermita-santa-catalina-mundaka-v5.step"))
mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.5, Relative=False)
mesh.write(os.path.join(OUT, "ermita-santa-catalina-mundaka-v5.stl"))
print(f"stl triangulos: {mesh.CountFacets}  cerrado: {mesh.isClosed()}  "
      f"solidos malla: {mesh.countSolids() if hasattr(mesh,'countSolids') else 'n/d'}")
print(f"tiempo total: {time.time()-t0:.1f} s")
