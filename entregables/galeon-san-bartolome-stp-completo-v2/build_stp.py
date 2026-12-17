# -*- coding: utf-8 -*-
"""Galeon San Bartolome (1589) 1:72 - reproduccion fiel completa en STEP.
Reconstruccion parametrica B-Rep en FreeCAD desde parametros_galeon.py /
build_galeon.py / estructura_quilla_cuadernas.py del archivado Kimi.
Unidades mm. Ejes: X eslora (popa -252.45, proa +252.45), Y manga, Z vertical.
Cada una de las 96 piezas archivadas = objeto nombrado con solidos cerrados.
"""
import FreeCAD as App, Part, Mesh, Import
import math, os, json, unicodedata, re
import numpy as np
from scipy.interpolate import PchipInterpolator

OUT = os.path.expanduser("~/muse-work/galeon-stp-v2/entrega")
os.makedirs(OUT, exist_ok=True)
os.makedirs(OUT + "/parts_stl", exist_ok=True)

# --- Parametros (copia fiel de parametros_galeon.py) ---
L = 504.9; STERN, BOW = -L/2, L/2
XB = np.array([-85., 85.]); KEEL_CLEAN = 367.2; KEEL_HALF = KEEL_CLEAN/2
FRAME_THICKNESS = 4.0; SLOT_WIDTH = 4.25; JOINT_HEIGHT = 12.0; HALF_JOINT = 6.0
MAIN_DECK_C7 = 88.5
DOWEL_X = np.array([(xa+xb)/2+dx for xa, xb in ((STERN, XB[0]), (XB[0], XB[1]), (XB[1], BOW)) for dx in (-42., 42.)])
DOWEL_Z_OFFSET = 3.2
STATIONS = np.arange(13, dtype=float)*37.2 - 223.2
xs = np.array([STERN, *STATIONS, BOW])
bs = np.array([30., 38.3, 57.1, 57.1, 71.7, 71.7, 79.8, 79.8, 76., 76., 65.3, 65.3, 40., 40., .8])
hs = np.array([142., 140., 128.3, 128.3, 112.1, 112.1, 95., 95., 93.8, 93.8, 101.7, 101.7, 105.4, 105.4, 108.])
BINT = PchipInterpolator(xs, bs); HINT = PchipInterpolator(xs, hs)
ARRUFO = PchipInterpolator(np.array([STERN, -223.2, -148.8, -74.4, 0., 74.4, 148.8, 223.2, BOW]),
                           np.array([142., 132., 113., 98., 95., 96., 101., 105.4, 108.]))
T = np.array([0, .04, .10, .25, .45, .65, .82, 1.]); F = np.array([0, .30, .50, .76, .94, 1., .98, .86])
FINT = PchipInterpolator(T, F)
WALE_LEVELS = (0.43, 0.69, 0.88); STRAKE_LEVELS = tuple(np.arange(.04, .96, .032))
WALE_HALF_HEIGHT = 1.75; WALE_PROJECTION = .72
STRAKE_GROOVE_WIDTH = .22; STRAKE_GROOVE_DEPTH = .24

def breadth(x): return float(BINT(np.clip(x, STERN, BOW)))
def sheer(x): return float(HINT(np.clip(x, STERN, BOW)))
def smooth_sheer(x): return float(ARRUFO(np.clip(x, STERN, BOW)))
def deck_z(x): return sheer(x) - 6.5
def keel_z(x):
    d = max(0., (abs(float(x)) - KEEL_HALF) / (L/2 - KEEL_HALF)); return 26.0*d*d
def side_y(x, z, side=1, relief=True):
    H = sheer(x); base = keel_z(x)
    t = float(np.clip((z-base)/max(1e-9, H-base), 0, 1))
    relief_span = max(1., smooth_sheer(x)-base); s = (z-base)/relief_span
    b = breadth(x); y = b*float(FINT(t))
    if relief and b > 1:
        fac = min(1, b/30); in_wale = False
        for level in WALE_LEVELS:
            d = abs(s-level)*relief_span
            if d < WALE_HALF_HEIGHT:
                in_wale = True; plateau = WALE_HALF_HEIGHT-.50
                rise = WALE_PROJECTION if d <= plateau else WALE_PROJECTION*(WALE_HALF_HEIGHT-d)/.50
                y += fac*rise
        y = min(y, b)
        if not in_wale:
            for level in STRAKE_LEVELS:
                d = abs(s-level)*relief_span
                if d < STRAKE_GROOVE_WIDTH:
                    y -= fac*STRAKE_GROOVE_DEPTH*(1-d/STRAKE_GROOVE_WIDTH); break
    return side*y
def inner_side_y(x, z, side=1):
    base = keel_z(x)+3.2; top = sheer(x)+5.0
    t = float(np.clip((z-base)/(top-base), 0, 1))
    b = max(.35, breadth(x)-3.2); return side*b*float(FINT(t))

# --- Piezas y primitivas B-Rep ---
PARTS = {}
def add(name, shape):
    if shape is None: return
    if isinstance(shape, (list, tuple)):
        for s in shape: add(name, s)
        return
    PARTS.setdefault(name, []).append(shape)
def V(p): return App.Vector(float(p[0]), float(p[1]), float(p[2]))
def box(size, center=(0, 0, 0)):
    return Part.makeBox(size[0], size[1], size[2],
                        App.Vector(center[0]-size[0]/2, center[1]-size[1]/2, center[2]-size[2]/2))
def frustum(p1, p2, r1, r2=None):
    if r2 is None: r2 = r1
    v = V(p2)-V(p1); h = v.Length
    if abs(r1-r2) < 1e-9: return Part.makeCylinder(r1, h, V(p1), v)
    return Part.makeCone(r1, r2, h, V(p1), v)
def cyl(p1, p2, r): return frustum(p1, p2, r, r)
def ellipsoid(center, radii):
    m = App.Matrix(); m.scale(radii[0], radii[1], radii[2])
    s = Part.makeSphere(1.0).transformGeometry(m); s.translate(V(center)); return s
def torus(center, major, minor, axis='Z'):
    d = {'X': (1, 0, 0), 'Y': (0, 1, 0), 'Z': (0, 0, 1)}[axis]
    return Part.makeTorus(major, minor, V(center), V(d))
def tube(points, r, joints=True):
    out = []
    for a, b in zip(points[:-1], points[1:]):
        a = np.array(a, float); b = np.array(b, float); d = b-a; d = d/np.linalg.norm(d)
        eps = min(.035, r*.06)
        out.append(cyl(tuple(a-d*eps), tuple(b+d*eps), r))
    if joints:
        for p in points[1:-1]: out.append(ellipsoid(p, (r, r, r)))
    return out
def prism(profile_pts, extrude_vec):
    wire = Part.makePolygon([V(p) for p in profile_pts] + [V(profile_pts[0])])
    face = Part.Face(wire); return face.extrude(V(extrude_vec))
def prism_y(profile_xz, y0, y1):
    return prism([(x, y0, z) for x, z in profile_xz], (0, y1-y0, 0))
def prism_x(profile_yz, x0, x1):
    return prism([(x0, y, z) for y, z in profile_yz], (x1-x0, 0, 0))
def side_name(side): return 'babor' if side < 0 else 'estribor'
def segment_index(x): return 0 if x < XB[0] else (1 if x < XB[1] else 2)
def seg_bounds(i): return [(STERN, XB[0]), (XB[0], XB[1]), (XB[1], BOW)][i]
def hull_name(i, side): return f'Casco {i+1} · {side_name(side)}'
def deck_name(i, side): return f'Cubierta {i+1} · {side_name(side)}'

PORTS = []
for side in (-1, 1):
    for x in np.r_[np.linspace(-178, 102, 8), 140.]: PORTS.append((float(x), side, 56.5+4*(abs(x)/L), 'baja'))
    for x in (-202, -160, 166, 205): PORTS.append((float(x), side, sheer(x)-24, 'alta'))

# --- Casco: loft exterior (con cintas/tracas muestreadas) menos interior ---
def hull_loft(x0, x1, inner=False, nx=73):
    cand = np.unique(np.r_[np.linspace(x0, x1, nx), xs[(xs > x0) & (xs < x1)], XB[(XB > x0) & (XB < x1)]])
    keep = [cand[0]]
    for v in cand[1:-1]:
        if v-keep[-1] >= 1.2: keep.append(v)
    if cand[-1]-keep[-1] < 1.2: keep.pop()
    keep.append(cand[-1]); xvals = np.array(keep)
    # niveles t densos cerca de cintas para capturar el relieve de 0,72 mm
    lv = list(np.linspace(0, 1, 41))
    for wl in WALE_LEVELS:
        for d in (-0.02, -0.008, 0.0, 0.008, 0.02): lv.append(wl+d)
    ts = np.unique(np.round(np.clip(lv, 0, 1), 6))
    wires = []
    for x in xvals:
        if inner:
            base = keel_z(x)+3.2; top = sheer(x)+5.0
            pts = [(x, inner_side_y(x, base+t*(top-base), 1), base+t*(top-base)) for t in ts]
            ring = [(x, 0, base)] + pts[1:] + [(x, 0, top)] + [(x, -y, z) for _, y, z in reversed(pts[1:])]
        else:
            base = keel_z(x); H = sheer(x)
            pts = [(x, side_y(x, base+t*(H-base), 1, True), base+t*(H-base)) for t in ts]
            ring = [(x, 0, base)] + pts[1:] + [(x, 0, H)] + [(x, -y, z) for _, y, z in reversed(pts[1:])]
        wires.append(Part.makePolygon([V(p) for p in ring] + [V(ring[0])]))
    return Part.makeLoft(wires, True, True)

print('Casco exterior/interior...', flush=True)
outer = hull_loft(STERN, BOW, inner=False, nx=81)
inner = hull_loft(STERN+3.2, BOW-3.2, inner=True, nx=57)
shell = outer.cut(inner)
print(' shell caras', len(shell.Faces), 'valido', shell.isValid(), flush=True)

# Recortes: portas, ventanales popa, alojamiento quilla y asientos cuadernas
cutters = []
for px, ps, pz, kind in PORTS:
    py = side_y(px, pz, ps, False); cutters.append(box((10.4, 18, 8.4), (px, py, pz)))
cutters.append(box((18, 11, 9), (-254, 0, 95)))
for gy in (-23, 23): cutters.append(box((16, 15, 18), (-251, gy, 119)))
for side in (-1, 1):
    for xx in (-246, -238, -230):
        py = side_y(xx, 114, side, False)+side*2.0
        cutters.append(box((5.5, 24, 14), (xx, py, 114)))
keel_x = np.unique(np.round(np.r_[np.linspace(STERN, BOW, 101), STATIONS, [-KEEL_HALF, KEEL_HALF]], 9))
keel_profile = [(float(x), float(keel_z(x)-.15)) for x in keel_x] + [(float(x), float(keel_z(x)+JOINT_HEIGHT+.15)) for x in keel_x[::-1]]
cutters.append(prism_y(keel_profile, -2.15, 2.15))

def outer_width(x, z):
    width = max(0., abs(inner_side_y(x, z, 1))-.15)
    if z <= keel_z(x)+14: width = max(width, 6.)
    return width
def frame_outer_profile(x, grow=0.0):
    kz, ztop = keel_z(x), deck_z(x)-2.2
    zs = np.linspace(kz, ztop, 38)
    left = [(-(outer_width(x, z)+grow), float(z)) for z in zs[::-1]]
    right = [(outer_width(x, z)+grow, float(z)) for z in zs[1:]]
    return left+right
for x in STATIONS:
    prof = frame_outer_profile(float(x), grow=0.25)
    cutters.append(prism([(float(x)-2.25, y, z) for y, z in prof], (4.5, 0, 0)))
print('Recortando casco (%d herramientas)...' % len(cutters), flush=True)
shell = shell.cut(cutters)
shell = shell.removeSplitter()
print(' shell tras recortes: solidos', len(shell.Solids), 'valido', shell.isValid(), 'vol %.0f' % shell.Volume, flush=True)

# Division en 3 secciones x 2 bandas + marcos de porta + balaustradas
for i in range(3):
    xa, xb = seg_bounds(i)
    for side in (-1, 1):
        ya, yb = (-95, 0) if side < 0 else (0, 95)
        clip = box((xb-xa-.02, yb-ya, 220), ((xa+xb)/2, (ya+yb)/2, 90))
        piece = shell.common(clip)
        solids = [s for s in piece.Solids if s.Volume > 1e-6]
        print(f' Casco {i+1} {side_name(side)}: {len(solids)} solido(s) vol {sum(s.Volume for s in solids):.0f}', flush=True)
        add(hull_name(i, side), solids)
        xc = (xa+xb)/2
        for dx in (-42, 42):
            x = xc+dx
            if not (xa+10 < x < xb-10): continue
            if side > 0:
                add(f'Pasador de crujía {i+1}.{dx:+.0f}',
                    cyl((x, 5.2, keel_z(x)+DOWEL_Z_OFFSET), (x, -5.7, keel_z(x)+DOWEL_Z_OFFSET), 1.05))
        name = hull_name(i, side)
        for px, ps, pz, kind in PORTS:
            if ps != side or segment_index(px) != i: continue
            py = side_y(px, pz, side, False)+side*.8
            add(name, box((11.8, 1.4, 1.15), (px, py, pz+4.65)))
            add(name, box((11.8, 1.4, 1.15), (px, py, pz-4.65)))
            for dx in (-5.35, 5.35): add(name, box((1.15, 1.4, 8.2), (px+dx, py, pz)))
            add(name, box((10.2, 1., 3.), (px, py+side*.7, pz+6.5)))  # tapa de porta
        samples = np.linspace(max(xa, STERN+2)+.16, min(xb, BOW-2)-.16, max(3, int((xb-xa)/7)+1))
        railpts = []; rail_name = f'Balaustrada {i+1} · {side_name(side)}'
        for x in samples:
            H = sheer(x); y = side_y(x, H, side, False); railpts.append((x, y, H+9.5))
            if min(abs(x-xa), abs(x-xb)) > 3.0:
                add(rail_name, cyl((x, y, H-1), (x, y, H+8.7), .72))
                add(rail_name, ellipsoid((x, y, H+3.3), (1., 1., 1.35)))
        add(rail_name, tube(railpts, 1.0))
        goldpts = [(x, side_y(x, sheer(x)-8, side, False)+side*.6, sheer(x)-8) for x in samples]
        add(name, tube(goldpts, .42))

# --- Cubiertas (3x2, con combadura y juntas de tablon) ---
def deck_piece(xa, xb, side):
    nx = max(5, int((xb-xa)/7))
    xv = np.unique(np.round(np.r_[np.linspace(xa, xb, nx), 0. if xa < 0 < xb else []], 9))
    tv = np.linspace(0, 1, 13); wires = []
    for x in xv:
        zd = deck_z(x); w = max(.2, abs(inner_side_y(x, zd, side))-.15)
        top = [(x, side*w*t, zd+.65*(1-t*t)) for t in tv]
        bot = [(x, side*w*t, zd+.65*(1-t*t)-2.2) for t in tv[::-1]]
        ring = top+bot
        wires.append(Part.makePolygon([V(p) for p in ring]+[V(ring[0])]))
    m = Part.makeLoft(wires, True, True)
    xc = (xa+xb)/2; y = side*15
    holes = [cyl((xc, y, deck_z(xc)-4), (xc, y, deck_z(xc)+4), 2.25)]
    for mx, mr in ((-155, 2.1), (0, 2.35), (145, 2.1), (213, 4.45)):
        if xa < mx < xb: holes.append(cyl((mx, 0, deck_z(mx)-5), (mx, 0, deck_z(mx)+5), mr))
    return m.cut(holes)
for i in range(3):
    xa, xb = seg_bounds(i)
    for side in (-1, 1):
        dxa, dxb = max(xa, STERN+3.2), min(xb, BOW-3.2)
        name = deck_name(i, side)
        add(name, deck_piece(dxa, dxb, side))
        for y0 in np.arange(3.4, 75, 6.8):
            pts = []
            for x in np.linspace(dxa+1, dxb-1, 8):
                zd = deck_z(x); w = max(.2, abs(inner_side_y(x, zd, side))-.15)
                if abs(y0) < w-2: pts.append((x, side*y0, zd+.65*(1-(y0/w)**2)+.12))
            if len(pts) > 1: add(name, tube(pts, .16, joints=False))
print('Casco+cubiertas OK, piezas', len(PARTS), flush=True)

# --- Estructura: falsa quilla y cuadernas C1-C13 (estructura_quilla_cuadernas.py) ---
def false_keel():
    xv = np.unique(np.round(np.r_[np.linspace(STERN, BOW, 101), STATIONS, [-KEEL_HALF, KEEL_HALF]], 9))
    bottom = [(float(x), float(keel_z(x))) for x in xv]
    top = [(float(x), float(keel_z(x)+JOINT_HEIGHT)) for x in xv[::-1]]
    shape = prism_y(bottom+top, -2, 2)
    cutters = []
    for x in STATIONS:
        z = keel_z(x)
        cutters.append(box((SLOT_WIDTH, 6, HALF_JOINT+.2), (float(x), 0, z+HALF_JOINT+HALF_JOINT/2)))
    for x in DOWEL_X:
        z = keel_z(x)+DOWEL_Z_OFFSET
        cutters.append(cyl((float(x), -4, z), (float(x), 4, z), 1.50))
    return shape.cut(cutters)
add('Falsa quilla · 4 mm', false_keel())
def frame(x):
    outer = frame_outer_profile(x)
    shape = prism([(x-2, y, z) for y, z in outer], (4, 0, 0))
    kz, ztop = keel_z(x), deck_z(x)-2.2
    iz = np.linspace(kz+14, ztop+5, 36)
    ileft = [(-max(0., outer_width(x, z)-FRAME_THICKNESS), float(z)) for z in iz[::-1]]
    iright = [(max(0., outer_width(x, z)-FRAME_THICKNESS), float(z)) for z in iz]
    opening = prism([(x-3, y, z) for y, z in ileft+iright], (6, 0, 0))
    shape = shape.cut(opening)
    slot = box((6, SLOT_WIDTH, HALF_JOINT+.2), (x, 0, kz+HALF_JOINT/2-.05))
    return shape.cut(slot)
for i, x in enumerate(STATIONS, 1):
    add(f'Cuaderna C{i:02d}', frame(float(x)))
print('Estructura OK, piezas', len(PARTS), flush=True)

# --- Equipo de cubierta ---
def grate(name, x, size=(30, 22)):
    z = deck_z(x)+2.0; sx, sy = size
    add(name, box((sx+3, sy+3, 2.0), (x, 0, z)))
    for xx in np.arange(x-sx/2, x+sx/2+.1, 3.0): add(name, box((.75, sy, 1.6), (xx, 0, z+1.3)))
    for yy in np.arange(-sy/2, sy/2+.1, 3.0): add(name, box((sx, .75, 1.6), (x, yy, z+1.3)))
grate('Enjaretado de proa', 52, (32, 24))
grate('Enjaretado de popa', -92, (26, 20))
grate('Enjaretado del castillo', 190, (22, 16))

x = 105; z = deck_z(x)+1; name = 'Cabrestante principal'
add(name, cyl((x, 0, z), (x, 0, z+18), 4.5))
for zz, r in ((z+2, 5.5), (z+8, 5.0), (z+15, 5.5)): add(name, cyl((x, 0, zz-1), (x, 0, zz+1), r))
for a in np.linspace(0, 2*np.pi, 8, endpoint=False):
    add(name, cyl((x+3*math.cos(a), 3*math.sin(a), z+14), (x+15*math.cos(a), 15*math.sin(a), z+14), .65))

# Bote auxiliar hueco con bancadas y regala (sin giro de arrufo: declarado)
x = -48; z = deck_z(x)+4.7; name = 'Bote auxiliar'
boat_shapes = [ellipsoid((x, 0, z+3), (29, 9.5, 7)).cut(ellipsoid((x, 0, z+7), (26.5, 7.2, 6.2)))]
for xx in np.arange(x-20, x+21, 8): boat_shapes.append(box((2.0, 13.5, 1.0), (xx, 0, z+5.5)))
pts = [(x+28*math.cos(a), 8.7*math.sin(a), z+5.2) for a in np.linspace(0, 2*np.pi, 25)]
boat_shapes += tube(pts, .65)
boat_shapes.append(cyl((x-18, -12, z+7), (x+18, 12, z+7), .45))
# Giro de arrufo y elevacion como en build_galeon.py
ang = math.degrees(math.atan2(deck_z(x-29)-deck_z(x+29), 58))
for sh in boat_shapes: sh.rotate(App.Vector(x, 0, deck_z(x)+.7), App.Vector(0, 1, 0), ang)
# Elevacion hasta holgura 0,30 sobre cubierta (build_galeon.py: boat_lift)
bv, _ = Part.makeCompound(boat_shapes).tessellate(0.5)
clearance = min(v.z-(deck_z(v.x)+1.0) for v in bv)
lift = max(0., .30-clearance)
for sh in boat_shapes: sh.translate(App.Vector(0, 0, lift))
add(name, boat_shapes)
for xx in (x-18, x+18):  # cunas hasta el fondo analitico del casco del bote
    base = max(deck_z(xx-1.6), deck_z(xx+1.6))+1.06
    zb = z+3-7*math.sqrt(max(0., 1-((xx-x)/29)**2)) - (xx-x)*math.tan(math.radians(ang)) + lift
    if zb > base+.05: add(name, box((3.2, 5.0, zb-base), (xx, 0, (zb+base)/2)))

def ladder(name, p1, p2, width=10):
    p1 = np.array(p1, float); p2 = np.array(p2, float)
    for s in (-1, 1): add(name, cyl(tuple(p1+np.array([0, s*width/2, 0])), tuple(p2+np.array([0, s*width/2, 0])), .75))
    for t in np.linspace(.06, .96, 10):
        p = p1*(1-t)+p2*t
        add(name, cyl(tuple(p+np.array([0, -width/2, 0])), tuple(p+np.array([0, width/2, 0])), .55))
ladder('Escalera del alcázar', (-112, 0, deck_z(-112)+2), (-137, 0, sheer(-137)+2), 11)
ladder('Escalera del castillo', (132, -18, deck_z(132)+2), (154, -18, sheer(154)+2), 10)

for x in (-102, 115):
    name = f'Bitas y bombas {x:+.0f}'; z = deck_z(x)
    for y in (-13, 13):
        add(name, box((3, 3, 11), (x, y, z+5.5)))
        add(name, cyl((x, y, z+8), (x, y, z+18), 1.25))
    add(name, box((4, 33, 3), (x, 0, z+9)))
for x in (-155, 0, 145):
    name = f'Mesa de guarnición {x:+.0f}'; z = deck_z(x)
    for side in (-1, 1):
        y = side*(abs(side_y(x, z, side, False))-8)
        add(name, box((20, 3, 3), (x, y, z+7)))
        for dx in np.arange(-8, 9, 4): add(name, cyl((x+dx, y, z+6), (x+dx, y, z+13), .45))

# --- Artilleria: 26 de costado + caza de popa; anclas ---
def cannon(name, x, side, pz, kind):
    py = side_y(x, pz, side, False)
    add(hull_name(segment_index(x), side), box((12, 16, 2.5), (x, py-side*7, pz-5.3)))
    y0 = py-side*13; y1 = py+side*(6 if kind == 'baja' else 4)
    add(name, box((8, 13, 3.2), (x, py-side*8, pz-1.2)))
    for xx in (x-4.2, x+4.2):
        for yy in (py-side*12, py-side*5):
            add(name, cyl((xx-.8, yy, pz-2.0), (xx+.8, yy, pz-2.0), 2.0))
    add(name, frustum((x, y0, pz+1), (x, y1, pz+1), 2.05, 1.45))
    add(name, torus((x, y1, pz+1), 1.45, .42, 'Y'))
    add(name, cyl((x-3, py-side*6, pz), (x+3, py-side*6, pz), .75))
for idx, (x, side, pz, kind) in enumerate(PORTS, 1): cannon(f'Cañón {idx:02d}', x, side, pz, kind)

for side in (-1, 1):
    x = 172.; z = 65.; channel_z = deck_z(145)+3
    channel_y = side*(abs(side_y(145, channel_z, side, False))+3.5)
    y = channel_y+side*5.5; name = f'Ancla de {side_name(side)}'
    add(name, cyl((x, y, z-13), (x, y, z+16), 1.15))
    add(name, torus((x, y, z+18), 3.0, .7, 'Y'))
    add(name, box((3.2, 27, 3.2), (x, y, z+10)))
    for dy in (-10, -4, 4, 10): add(name, box((3.7, 1.0, 3.7), (x, y+dy, z+10)))
    add(name, tube([(x-13, y, z-8), (x-9, y, z-16), (x, y, z-19), (x+9, y, z-16), (x+13, y, z-8)], 1.35))
    add(name, prism_y([(x-17, z-5), (x-10, z-6), (x-13, z-14)], y-.9, y+.9))
    add(name, prism_y([(x+17, z-5), (x+10, z-6), (x+13, z-14)], y-.9, y+.9))
    add(name, tube([(x, y, z+19), (x-9, (y+channel_y)/2, channel_z+7), (145, channel_y, channel_z+2)], .72))
    add(name, tube([(x, y, z+10), (153, (y+channel_y)/2, channel_z+7), (137, channel_y, channel_z+2)], .65))
print('Equipo+artilleria OK, piezas', len(PARTS), flush=True)

# --- Espejo de popa, escudo, galeria, timon, faroles ---
profile = [(-42, 82), (42, 82), (48, 139), (36, 165), (-36, 165), (-48, 139)]
transom = prism_x(profile, -258, STERN)
tcuts = [box((15, 11, 9), (-254, 0, 95))]
for gy in (-29, 29): tcuts.append(box((15, 10, 8), (-254, gy, 96)))
for gy in (-23, 23): tcuts.append(box((16, 15, 18), (-254, gy, 119)))
transom = transom.cut(tcuts)
name = 'Espejo de popa y escudo real'
add(name, transom)
for gy in (-29, 29):
    for yy in (gy-5.5, gy+5.5): add(name, box((1.4, 1.0, 9.5), (-259.5, yy, 96)))
    for zz in (91.5, 100.5): add(name, box((1.4, 12, 1.0), (-259.5, gy, zz)))
for dz in (0, 5):
    pts = [(-259, -42, 84+dz), (-259, 42, 84+dz), (-259, 47, 139+dz), (-259, 35, 164),
           (-259, -35, 164), (-259, -47, 139+dz), (-259, -42, 84+dz)]
    add(name, tube(pts, .75 if dz else 1.15))
for y in (-23, 23):
    for yy in (y-8, y+8): add(name, box((1.8, 1.2, 20), (-260, yy, 119)))
    for zz in (109, 129): add(name, box((1.8, 17, 1.2), (-260, y, zz)))
    add(name, box((1.4, .65, 18), (-260.2, y, 119)))
    add(name, box((1.4, 15, .65), (-260.2, y, 119)))
add(name, box((12, 104, 4), (-262, 0, 108)))  # balcon corrido
for y in np.arange(-49, 50, 6):
    add(name, cyl((-267, y, 110), (-267, y, 122), .7))
    add(name, ellipsoid((-267, y, 115), (1, 1, 1.5)))
add(name, cyl((-267, -51, 123), (-267, 51, 123), 1.1))
shield = [(-10, 155), (10, 155), (10, 146), (7, 137), (0, 132), (-7, 137), (-10, 146)]
add(name, prism_x(shield, -261.5, -259))
inner_sh = [(y*.84, 145+(z-145)*.88) for y, z in shield]
add(name, prism_x(inner_sh, -262.5, -261.5))
for yy in (-3.5, 3.5):
    for zz in (149, 141): add(name, box((.55, 5.2, 5.4), (-262.8, yy, zz)))
add(name, box((.8, 1.1, 19), (-263.3, 0, 145)))
add(name, box((.8, 17, 1.1), (-263.3, 0, 145.5)))
for yy, zz in ((-3.5, 149), (3.5, 141)):
    add(name, box((.75, 2.5, 3.0), (-263.45, yy, zz)))
    for dy in (-.9, 0, .9): add(name, box((.8, .55, .8), (-263.5, yy+dy, zz+1.8)))
for yy, zz in ((3.5, 149), (-3.5, 141)):
    add(name, ellipsoid((-263.5, yy, zz), (.7, 1.1, 1.8)))
    add(name, ellipsoid((-263.6, yy+.5, zz+1.7), (.75, .8, .8)))
    add(name, tube([(-263.5, yy, zz-1), (-263.5, yy-1.4, zz-1.8), (-263.5, yy-1.8, zz)], .3))
add(name, box((2.0, 14, 2.0), (-261, 0, 158)))
add(name, torus((-261, 0, 158), 7.0, .8, 'X'))
for yy in (-6, -3, 0, 3, 6): add(name, ellipsoid((-261, yy, 159.5), (1.0, .8, 1.5)))
for yy in (-6, 6): add(name, tube([(-261, yy, 158), (-261, yy*.7, 163), (-261, 0, 166)], .65))
add(name, ellipsoid((-261, 0, 166), (1.3, 1.3, 1.3)))
add(name, cyl((-261, 0, 167), (-261, 0, 171), .55))
add(name, cyl((-261, -1.5, 169.5), (-261, 1.5, 169.5), .5))
for side in (-1, 1):  # leones rampantes y roleos
    y = side*19
    add(name, ellipsoid((-261, y, 139), (2.2, 3.8, 7.4)))
    add(name, torus((-262, y-side*1.5, 147), 3.7, .9, 'X'))
    add(name, ellipsoid((-263, y-side*2, 149), (2.2, 3.0, 3.0)))
    add(name, ellipsoid((-264, y-side*4.1, 148), (1.3, 2.0, 1.4)))
    for dy in (-1.8, 1.8): add(name, ellipsoid((-262.5, y-side*2+dy, 151.5), (.8, .8, 1.0)))
    add(name, ellipsoid((-265, y-side*4.8, 149), (.45, .55, .55)))
    for sgn in (-1, 1):
        add(name, tube([(-262, y+sgn*1.5, 142), (-262, y+sgn*4.0, 137), (-262, y+sgn*6.2, 139)], .8))
        add(name, ellipsoid((-262, y+sgn*6.5, 139), (1.2, 1.7, 1.0)))
    add(name, tube([(-261, y, 134), (-261, y+side*6, 130), (-261, y+side*8, 136), (-261, y+side*5, 141)], .85))
    for z in (128, 154):
        pts = []
        for a in np.linspace(0, 2.6*np.pi, 18):
            r = 6*(1-a/(3.2*np.pi)); pts.append((-260, y+side*(8+r*math.cos(a)), z+r*math.sin(a)))
        add(name, tube(pts, .65))
    for zz in (135, 143, 151): add(name, ellipsoid((-260.5, side*31, zz), (1.0, 2.5, 1.4)))

name = 'Cañón 27 · caza de popa'
add(name, box((13, 8, 3), (-249, 0, 91.5)))
add(name, frustum((-246, 0, 96), (-267, 0, 96), 2.0, 1.4))
add(name, torus((-267, 0, 96), 1.4, .4, 'X'))

rud = prism_x([(-11, 2), (11, 2), (14, 67), (9, 84), (-9, 84), (-14, 67)], -264, -259)
add('Timón y guardatimones', rud)
for z in (18, 42, 66): add('Timón y guardatimones', box((2, 29, 3), (-261, 0, z)))

for k, y in enumerate((-38, 0, 38), 1):
    name = f'Farol de popa {k}'; z = 174 if k == 2 else 169
    add(name, cyl((-254, y, 158), (-254, y, z), 1.0))
    hexpts = [(-254+4.2*math.cos(a), y+4.2*math.sin(a), z) for a in np.linspace(0, 2*np.pi, 6, endpoint=False)]
    add(name, prism(hexpts, (0, 0, 13)))  # jaula hexagonal
    for a in np.linspace(0, 2*np.pi, 6, endpoint=False):
        yy = y+4.5*math.cos(a); xx = -254+4.5*math.sin(a)
        add(name, cyl((xx, yy, z), (xx, yy, z+13), .55))
    hw = []
    for rr, zz in ((5.6, z+13), (.8, z+18)):
        hp = [(-254+rr*math.cos(a), y+rr*math.sin(a), zz) for a in np.linspace(0, 2*np.pi, 6, endpoint=False)]
        hw.append(Part.makePolygon([V(p) for p in hp]+[V(hp[0])]))
    add(name, Part.makeLoft(hw, True, True))
    add(name, ellipsoid((-254, y, z+19), (1.3, 1.3, 1.8)))
print('Espejo/timon/faroles OK, piezas', len(PARTS), flush=True)

# --- Arboladura, velas aferradas, jarcia ---
def channel(x, side, z, span=32):
    y = side*(abs(side_y(x, z, side, False))+3.5); hn = hull_name(segment_index(x), side)
    add(hn, box((span, 11, 3), (x, y, z)))
    for dx in (-span*.35, 0, span*.35):
        add(hn, cyl((x+dx, y-side*4, z-9), (x+dx, y, z-1), .9))
    return y
def yard(name, x, z, length, r=1.55, sail=True):
    add(name, frustum((x, -length/2, z), (x, -length*.22+.5, z), .45, r))
    add(name, cyl((x, -length*.22-.5, z), (x, length*.22+.5, z), r))
    add(name, frustum((x, length*.22-.5, z), (x, length/2, z), r, .45))
    if sail:
        add(name, ellipsoid((x, 0, z-2.2), (2.5, length*.39, 2.2)))
        for y in np.arange(-length*.38, length*.39, max(5, length/13)):
            rr = 2.7+.6*math.cos(y*.31)
            add(name, ellipsoid((x, y, z-2.2), (rr, length/17, rr*.85)))
        for y in np.arange(-length*.34, length*.35, max(11, length/7)):
            add(name, torus((x, y, z-2.1), 3.0, .32, 'Y'))
def shrouds(name, x, side, z0, z1, y0, nlines=5, span=24):
    bottoms = []; tops = []
    for dx in np.linspace(-span/2, span/2, nlines):
        p0 = np.array((x+dx, y0, z0)); p1 = np.array((x+dx*.22, side*3.2, z1))
        bottoms.append(p0); tops.append(p1)
        add(name, cyl(tuple(p0), tuple(p1), .38))
        add(name, torus(tuple(p0), 2.1, .65, 'Y'))
        add(name, cyl(tuple(p0+np.array((0, 0, -8))), tuple(p0), .55))
    for t in np.linspace(.10, .91, 16):
        a = bottoms[0]*(1-t)+tops[0]*t; b = bottoms[-1]*(1-t)+tops[-1]*t
        add(name, cyl(tuple(a), tuple(b), .24))
def lower_mast(label, x, z0, z1, platform, yard_z, yard_len, nsh=5):
    name = f'{label} · tramo inferior'
    add(name, frustum((x, 0, z0), (x, 0, z1), 4.4 if label == 'Palo mayor' else 3.7, 1.9))
    add(name, cyl((x, 0, z0-4), (x, 0, z0+2), 1.9 if label == 'Palo mayor' else 1.8))
    for zz in np.arange(z0+12, z1-8, 28):
        add(name, torus((x, 0, zz), 3.4 if zz < platform else 2.2, .38, 'Z'))
    pr = 13 if label != 'Mesana' else 10
    add(name, cyl((x, 0, platform-2), (x, 0, platform+1), pr))
    add(name, torus((x, 0, platform+1), pr-1, .8, 'Z'))
    rr = 11 if label != 'Mesana' else 8
    for a in np.linspace(0, 2*np.pi, 12, endpoint=False):
        add(name, cyl((x+rr*math.cos(a), rr*math.sin(a), platform+1),
                      (x+rr*math.cos(a), rr*math.sin(a), platform+6), .48))
    add(name, torus((x, 0, platform+6), rr, .55, 'Z'))
    if label != 'Mesana': yard(name, x, yard_z, yard_len, 1.8, True)
    for side in (-1, 1):
        y0 = channel(x, side, z0+3, 30 if label != 'Mesana' else 24)
        shrouds(name, x, side, z0+4, platform+3, y0, nsh, 26 if label != 'Mesana' else 20)
    return name
def top_mast(label, x, z0, z1, platform, yards):
    name = f'{label} · tramo superior'
    add(name, frustum((x, 0, z0-14), (x, 0, z1), 1.5, .72))
    add(name, cyl((x, 0, platform-1.5), (x, 0, platform+1), 7.5))
    add(name, torus((x, 0, platform+1), 7.0, .55, 'Z'))
    for z, l in yards: yard(name, x, z, l, 1.15, True)
    for side in (-1, 1):
        for dx in (-7, 0, 7):
            add(name, cyl((x+dx, side*7, platform), (x+dx*.3, side*1.5, z1-8), .28))
    return name
lower_mast('Palo mayor', 0, deck_z(0)+1, 310, 274, 251, 154, 6)
top_mast('Palo mayor', 0, 310, 505, 374, [(383, 112), (459, 72)])
lower_mast('Trinquete', 145, deck_z(145)+1, 282, 248, 226, 128, 5)
top_mast('Trinquete', 145, 282, 438, 337, [(347, 96), (407, 62)])
lower_mast('Mesana', -155, deck_z(-155)+1, 351, 294, 0, 0, 4)
mn = 'Mesana · tramo inferior'
a = np.array((-225, 0, 224)); b = np.array((-77, 0, 375))
add(mn, frustum(tuple(a), tuple(b), 1.8, .65))                    # antena
add(mn, frustum(tuple(a+np.array((0, 0, -2))), tuple(b+np.array((0, 0, -2))), 3.0, 2.0))  # latina aferrada
for t in np.linspace(.07, .93, 15):
    p = a*(1-t)+b*t; add(mn, ellipsoid(tuple(p), (4.2, 3.4, 4.2)))
for t in np.linspace(.1, .9, 7):
    p = a*(1-t)+b*t; add(mn, torus(tuple(p), 4.0, .34, 'Y'))

name = 'Bauprés y cebadera'; a = np.array((213, 0, 100)); b = np.array((418.58, 0, 179))
add(name, frustum(tuple(a), tuple(b), 4.2, 1.3))
add(name, cyl((213, 0, deck_z(213)-4), (213, 0, 102), 2.0))
for t in np.linspace(.08, .85, 9):
    p = a*(1-t)+b*t; add(name, torus(tuple(p), 3.7*(1-t)+1.2, .45, 'Z'))
yard(name, 326, 148, 72, 1.0, True)
for p, q, r in [(tuple(b), (145, 0, 424), .4), ((385, 0, 169), (0, 0, 488), .38),
                ((145, 0, 430), (0, 0, 492), .34), ((0, 0, 492), (-155, 0, 344), .34),
                (tuple(b), (226, 0, 105), .4)]:
    pp = np.array(p, float); qq = np.array(q, float); d = (qq-pp)/np.linalg.norm(qq-pp)
    add('Estays principales', cyl(tuple(pp+d*.07), tuple(qq-d*.07), r))
for x, z, length in ((0, 251, 154), (0, 383, 112), (145, 226, 128), (145, 347, 96)):
    target = 'Palo mayor · tramo inferior' if x == 0 and z == 251 else (
        'Palo mayor · tramo superior' if x == 0 else (
            'Trinquete · tramo inferior' if z == 226 else 'Trinquete · tramo superior'))
    for side in (-1, 1):
        y = side*(abs(side_y(x, deck_z(x), side, False))-7)
        add(target, cyl((x, side*length*.42, z), (x-14, y, deck_z(x)+8), .30))
        add(target, torus((x-14, y, deck_z(x)+8), 1.5, .45, 'Y'))
print('Arboladura/jarcia OK, piezas', len(PARTS), flush=True)

# --- Banderas onduladas con espesor (loft de secciones) ---
def flag(name, x, z, length=30, height=17, kind='borgona'):
    nu, nv = 14, 6
    def pos(u, v, off):
        return (x-length*u, 2.4*u*math.sin(u*2.4*np.pi+v*.7)+off, z-height*v-2*u)
    wires = []
    for i in range(nu+1):
        u = i/nu
        ring = [pos(u, 0, -.24), pos(u, 1, -.24), pos(u, 1, .24), pos(u, 0, .24)]
        wires.append(Part.makePolygon([V(p) for p in ring]+[V(ring[0])]))
    add(name, Part.makeLoft(wires, True, True))
    if kind == 'borgona':
        for off in (-.55, .55):
            add(name, cyl(pos(.06, .08, off), pos(.94, .92, off), .85))
            add(name, cyl(pos(.06, .92, off), pos(.94, .08, off), .85))
    else:
        for off in (-.55, .55):
            for v in (.18, .82): add(name, cyl(pos(.03, v, off), pos(.97, v, off), 1.25))
    add(name, cyl((x, 0, z-height-2), (x, 0, z+2), .55))
flag('Bandera de Borgoña · mayor', 0, 544.5, 31, 17, 'borgona')
flag('Bandera de Borgoña · trinquete', 145, 474, 28, 15, 'borgona')
flag('Pabellón español · mesana', -155, 385, 28, 15, 'espana')

# --- Peana despiezada ---
for i, (xa, xb) in enumerate(((-150, 0), (0, 150))):
    name = f'Peana · mitad {i+1}'; xc = (xa+xb)/2
    base = box((150, 96, 9), (xc, 0, -15))
    if i == 1:
        holes = [cyl((-4, yy, -15), (6, yy, -15), 2.25) for yy in (-30, 30)]
        base = base.cut(holes)
    add(name, base)
    add(name, box((148, 100, 2.2), (xc, 0, -10.5)))
    add(name, box((148, 100, 2.0), (xc, 0, -19)))
    for xx in (xa+12, xb-12):
        for yy in (-39, 39): add(name, ellipsoid((xx, yy, -21), (7, 6, 3)))
    if i == 0:
        for yy in (-30, 30): add(name, cyl((-3, yy, -15), (5, yy, -15), 2.0))
for x in (-105, 105):
    name = 'Peana · mitad 1' if x < 0 else 'Peana · mitad 2'
    for side in (-1, 1):
        add(name, cyl((x, side*31, -9), (x, side*26, 2.5), 3.2))
        add(name, ellipsoid((x, side*25, 3.5), (6, 5, 2.0)))
    add(name, cyl((x, -31, -6), (x, 31, -6), 2.0))

# --- Beque, tajamar y galerias de aleta (sobre piezas de casco) ---
for side in (-1, 1):
    hn = hull_name(2, side)
    raw = [(205, 93), (230, 89), (253, 79), (276, 71), (286, 69)]
    pts = [(x, side*(abs(side_y(x, z, side, False))+1.7), z) for x, z in raw[:-1]] + [(286, side*2.25, 69)]
    add(hn, tube(pts, 1.5))
    upper = [(x, y+side*3.2, z+7) for x, y, z in pts]
    add(hn, tube(upper, .8))
    for (x, y, z), (ux, uy, uz) in zip(pts[1:-1], upper[1:-1]):
        add(hn, cyl((x, y, z), (ux, uy, uz), .55))
    # Tajamar: banda curva de 6 mm de espesor (perfil por offset manual de la linea)
    line = [(218, 6), (249, 24), (261, 42), (274, 61), (286, 69)]
    prof = []
    for (x0, z0), (x1, z1) in zip(line, line[1:]+[line[-1]]):
        dx, dz = x1-x0, z1-z0; n = math.hypot(dx, dz) or 1
        prof.append((x0-dz/n*3.4, z0+dx/n*3.4))
    prof2 = []
    for (x0, z0), (x1, z1) in zip(line[::-1], line[::-1][1:]+[line[0]]):
        dx, dz = x1-x0, z1-z0; n = math.hypot(dx, dz) or 1
        prof2.append((x0-dz/n*3.4, z0+dx/n*3.4))
    cutwater = prism_y(prof+prof2, -3, 3)
    ya, yb = (0, 3.0) if side > 0 else (-3.0, 0)
    clip = box((120, 3.0, 110), (240, (ya+yb)/2, 55))
    piece = cutwater.common(clip)
    add(hn, [s for s in piece.Solids if s.Volume > 1e-6])
    # Galeria de popa
    hn = hull_name(0, side); x = -238; z = 112
    y = side*(abs(side_y(x, z, side, False))+2.0)
    panel = box((24, 4, 28), (x, y, z))
    panel = panel.cut([box((5.5, 12, 14), (xx, y, z+2)) for xx in (x-8, x, x+8)])
    add(hn, panel)
    for xx in (x-8, x, x+8):
        for dx in (-3.2, 3.2): add(hn, box((1.1, 2, 17), (xx+dx, y+side*3, z+2)))
        for dz in (-6, 10): add(hn, box((5.5, 2, 1.1), (xx, y+side*3, z+dz)))
        add(hn, box((.65, 1.6, 14), (xx, y+side*3.1, z+2)))
        add(hn, box((5.5, 1.6, .65), (xx, y+side*3.1, z+2)))
    for dz in (-16, 16): add(hn, box((24, 7, 2.2), (x, y+side*2, z+dz)))
    for xx in np.arange(x-10, x+11, 5):
        add(hn, ellipsoid((xx, y+side*4, z-12), (1.5, 1.5, 1.5)))
        add(hn, cyl((xx, y+side*2, z+16), (xx, y+side*2, z+23), .55))
    add(hn, cyl((x-12, y+side*2, z+24), (x+12, y+side*2, z+24), .9))
print('Banderas/peana/beque OK, piezas', len(PARTS), flush=True)

# --- DETALLE V2: cubierta superior/puente y popa (Felipe II, 1589) ---
# Fuentes: Revista General de Marina mayo 2023 (datos del encargo): tres
# cubiertas, bita y dos cabrestantes en cubierta superior/puente, amplia
# plaza de armas, escotillas/escotillones con rejas de hierro sobre los
# canones para salida del humo; galeon clasico s.XVI: popa llana alta,
# castillo de proa corto con mamparo, alcazar/tolda y toldilla escalonados,
# galeria de popa, espejo policromado, cintones, fogon bajo el castillo,
# mesana latina y a veces contramesana. Posiciones concretas no documentadas
# para este barco = interpretativas (declarado en README v2).

def deck_halfw(x):
    return max(2.0, abs(inner_side_y(x, deck_z(x), 1)) - .15)

# 1) Tres cubiertas distinguibles: dos niveles interiores de artilleria
#    bajo el puente (el puente es la cubierta modelada en v1, C7 88,5).
#    Losas con baos y escotillas; visibles en seccion/STEP, no en render.
name = 'Cubiertas inferiores · primera y segunda'
for zlev, xa, xb in ((50.0, -205, 205), (67.0, -220, 220)):
    xv = np.linspace(xa, xb, 15); wires = []
    for x in xv:
        w = max(2.0, abs(inner_side_y(x, zlev, 1)) - 1.0)
        ring = [(x, -w, zlev), (x, w, zlev), (x, w, zlev - 2.0), (x, -w, zlev - 2.0)]
        wires.append(Part.makePolygon([V(p) for p in ring] + [V(ring[0])]))
    add(name, Part.makeLoft(wires, True, True))
    for x in np.arange(xa + 18, xb - 10, 24.0):  # baos bajo cada cubierta
        w = max(2.0, abs(inner_side_y(x, zlev - 3, 1)) - 1.5)
        add(name, box((3.0, 2 * w, 3.0), (x, 0, zlev - 3.5)))
    for x in (-120, -30, 60, 140):  # escotillas entre cubiertas (marco)
        for dy in (-11, 11): add(name, box((24, 2.0, 2.6), (x, dy, zlev + 1.3)))
        for dx in (-11, 11): add(name, box((2.0, 24, 2.6), (x + dx, 0, zlev + 1.3)))

# 2) Cintones reforzados y frisos de costado (marcas de los tres niveles)
name = 'Cintones y frisos de costado'
for side in (-1, 1):
    for level, r in ((0.43, 1.05), (0.69, 1.05), (0.88, 1.15)):
        pts = []
        for x in np.linspace(STERN + 4, 228, 33):
            base = keel_z(x); span = max(1., smooth_sheer(x) - base)
            z = base + level * span
            y = side_y(x, z, side, False) + side * .45
            pts.append((float(x), float(y), float(z)))
        add(name, tube(pts, r))
    for dz, r in ((16.0, .55), (22.0, .45)):  # frisos bajo la regala
        pts = [(float(x), float(side_y(x, sheer(x) - dz, side, False) + side * .55),
                float(sheer(x) - dz)) for x in np.linspace(STERN + 6, 215, 29)]
        add(name, tube(pts, r))

# 3) Segundo cabrestante en el puente (v1 solo tenia el principal, x=105)
def capstan(name, x, scale=1.0):
    z = deck_z(x) + .6
    add(name, cyl((x, 0, z), (x, 0, z + 17 * scale), 4.3 * scale))
    for zz, r in ((2, 5.4), (8, 4.9), (14.5, 5.4)):
        add(name, cyl((x, 0, z + (zz - 1) * scale), (x, 0, z + (zz + 1) * scale), r * scale))
    for a in np.linspace(0, 2 * np.pi, 8, endpoint=False):  # barras
        add(name, cyl((x + 3 * math.cos(a), 3 * math.sin(a), z + 13.5 * scale),
                      (x + 15 * scale * math.cos(a), 15 * scale * math.sin(a), z + 13.5 * scale), .62))
    for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):  # guardainfantes
        add(name, cyl((x + 4.6 * scale * math.cos(a), 4.6 * scale * math.sin(a), z + 3 * scale),
                      (x + 4.6 * scale * math.cos(a), 4.6 * scale * math.sin(a), z + 12 * scale), .5))
capstan('Cabrestante de popa del puente', 28, .92)

# 4) Bita mayor del puente (para el cable del ancla, a proa del combes)
name = 'Bita mayor del puente'; x = 86; z = deck_z(x)
for y in (-7, 7):
    add(name, box((4.2, 4.2, 15), (x, y, z + 7.5)))
    add(name, ellipsoid((x, y, z + 15.6), (2.4, 2.4, 1.6)))
add(name, box((4.6, 22, 3.4), (x, 0, z + 11)))          # cruceta
add(name, cyl((x - 9, 0, z + 4), (x + 9, 0, z + 4), 1.5))  # pasador bajo
for y in (-7, 7):  # tornapuntas
    add(name, cyl((x - 10, y, z + .5), (x - 1, y, z + 10), 1.0))

# 5) Plaza de armas del combes: explanada entre mayor y trinquete,
#    con borde, armeros de picas/mosquetes a las bandas y barriles.
name = 'Plaza de armas del combés'
for xc in np.arange(16, 92, 12.5):
    add(name, box((12.6, 76, 1.1), (xc, 0, deck_z(xc) + .55)))
for side in (-1, 1):
    pts = [(float(x), side * 38, float(deck_z(x) + 1.5)) for x in np.linspace(10, 96, 9)]
    add(name, tube(pts, .8))
    for x in (18, 44, 70, 92):  # armeros
        z = deck_z(x)
        add(name, box((16, 2.2, 7), (x, side * 43, z + 4.5)))
        for dx in np.arange(-6.5, 7, 2.6):  # picas apoyadas
            add(name, cyl((x + dx, side * 41.5, z + 1), (x + dx, side * 45.5, z + 21), .42))
            add(name, frustum((x + dx, side * 45.5, z + 21), (x + dx, side * 46.2, z + 25), .55, .08))
for (x, y) in ((64, -30), (64, -21), (72, -26), (20, 30)):  # barriles
    z = deck_z(x) + 1.1
    add(name, frustum((x, y, z), (x, y, z + 8.5), 3.4, 3.4))
    add(name, ellipsoid((x, y, z + 4.2), (4.1, 4.1, 4.4)))
    for zz in (1.2, 7.3): add(name, torus((x, y, z + zz), 3.55, .32, 'Z'))

# 6) Escotillas y escotillones con rejas de hierro sobre los canones
#    (salida del humo), a las bandas del puente + enjaretado del combes.
name = 'Escotillas con rejas de hierro'
for side in (-1, 1):
    for x in (-168, -64, 36, 128, 172):
        w = deck_halfw(x); y = side * min(w - 13, 52); z = deck_z(x)
        add(name, box((18, 13, 2.2), (x, y, z + 1.6)))            # marco/brazola
        for dx in np.arange(-7.5, 8, 2.5):                        # reja hierro
            add(name, box((.7, 11.5, .8), (x + dx, y, z + 3.1)))
        for dy in np.arange(-5, 5.5, 2.5):
            add(name, box((16.5, .7, .8), (x, y + dy, z + 3.6)))
        for dx in (-8.6, 8.6): add(name, box((1.2, 13.6, 3.4), (x + dx, y, z + 2.2)))
grate('Enjaretado del combés', -14, (20, 17))

# 7) Bombas de achique junto al palo mayor
name = 'Bombas de achique del combés'
for y in (-19, 19):
    x = 12; z = deck_z(x)
    add(name, cyl((x, y, z), (x, y, z + 13), 2.6))
    add(name, torus((x, y, z + 13), 2.6, .5, 'Z'))
    add(name, cyl((x, y, z + 12), (x + 11, y, z + 17), .6))   # palanca
    add(name, cyl((x - 5, y, z + 9), (x - 5, y, z + 1), 1.1))  # tubo de salida

# 8) Mamparos del alcazar y del castillo de proa (superestructuras
#    escalonadas), con puerta y ventanas con reja.
def bulkhead(name, x, height, door_y):
    w = deck_halfw(x) - 2; z0 = deck_z(x) - 2; z1 = deck_z(x) + height
    prof = [(-w, z0), (w, z0), (w - 7, z1), (-w + 7, z1)]
    panel = prism_x(prof, x - 1.6, x + 1.6)
    cuts = [box((8, 11, height - 1), (x, door_y, z0 + (height - 1) / 2 + 1.5))]
    win_ys = [yy for yy in (-38, -19, 0, 19, 38) if abs(yy - door_y) > 13 and abs(yy) < w - 10]
    for yy in win_ys: cuts.append(box((8, 8.5, 8.5), (x, yy, z1 - 7)))
    add(name, panel.cut(cuts))
    add(name, box((4.6, 2 * (w - 5), 2.0), (x, 0, z1 + .6)))       # cornisa
    for yy in win_ys:
        for dy in (-4.9, 4.9): add(name, box((1.2, 1.1, 10.4), (x + 2.0, yy + dy, z1 - 7)))
        for dz in (-4.9, 4.9): add(name, box((1.2, 10.8, 1.1), (x + 2.0, yy, z1 - 7 + dz)))
        add(name, box((.8, .6, 8.5), (x + 2.1, yy, z1 - 7)))
        add(name, box((.8, 8.5, .6), (x + 2.1, yy, z1 - 7)))
    for dy in (-6.2, 6.2): add(name, box((1.4, 1.4, height), (x + 2.0, door_y + dy, deck_z(x) + height / 2)))
    add(name, box((1.4, 13.8, 1.6), (x + 2.0, door_y, z1 - 1.2)))
bulkhead('Mamparo del alcázar', -118, 16, 0)
bulkhead('Mamparo del castillo de proa', 160, 15, -18)

# 9) Toldilla escalonada a popa de la mesana, con balaustrada y apoyos
name = 'Toldilla escalonada y balaustrada'
xv = np.linspace(-247, -176, 9); wires = []
for x in xv:
    w = deck_halfw(x) - 3; z = deck_z(x) + 8.5
    ring = [(x, -w, z), (x, w, z), (x, w, z - 2.4), (x, -w, z - 2.4)]
    wires.append(Part.makePolygon([V(p) for p in ring] + [V(ring[0])]))
add(name, Part.makeLoft(wires, True, True))
for x in (-240, -218, -196, -178):  # puntales de la toldilla
    w = deck_halfw(x) - 6
    for side in (-1, 1):
        add(name, cyl((x, side * w, deck_z(x)), (x, side * w, deck_z(x) + 7.5), 1.15))
for side in (-1, 1):  # balaustrada lateral de la toldilla
    pts = []
    for x in np.linspace(-246, -177, 10):
        w = deck_halfw(x) - 4; z = deck_z(x) + 8.5; pts.append((float(x), side * w, float(z + 8.5)))
        add(name, cyl((x, side * w, z), (x, side * w, z + 8), .62))
        add(name, ellipsoid((x, side * w, z + 3.6), (.9, .9, 1.3)))
    add(name, tube(pts, .95))
w = deck_halfw(-177) - 4; z = deck_z(-177) + 8.5  # balaustrada frontal
for y in np.arange(-w, w + 1, 6.5):
    if abs(y) < 7: continue  # paso de escalera
    add(name, cyl((-177, y, z), (-177, y, z + 8), .62))
add(name, cyl((-177, -w, z + 8.5), (-177, -7, z + 8.5), .95))
add(name, cyl((-177, 7, z + 8.5), (-177, w, z + 8.5), .95))
ladder('Escalera de la toldilla', (-164, 0, deck_z(-164) + 1), (-176, 0, deck_z(-176) + 9), 10)

# 10) Bitacora, cana del timon y pinzote (gobierno desde el alcazar)
name = 'Bitácora y gobierno del timón'
x, y = -170, 15; z = deck_z(x)
add(name, box((7, 7, 11), (x, y, z + 5.5)))
add(name, ellipsoid((x, y, z + 12.2), (3.6, 3.6, 2.4)))       # cupula
add(name, cyl((x, y, z + 11), (x, y, z + 11.8), 3.4))
add(name, box((5.4, .8, 5.4), (x, y - 3.8, z + 6.5)))          # ventana
add(name, cyl((-250, 0, 118), (-196, 0, 126), 1.7))            # cana
add(name, cyl((-196, 0, 126), (-188, 0, 146), 1.25))           # pinzote
add(name, cyl((-188, -7, 146), (-188, 7, 146), .8))            # manigueta
for side in (-1, 1):  # aparejos de la cana
    add(name, cyl((-214, 0, 123.5), (-214, side * 26, deck_z(-214) + 4), .45))
    add(name, torus((-214, side * 26, deck_z(-214) + 4), 1.7, .55, 'Y'))

# 11) Fogon bajo el castillo de proa (chimenea sobre cubierta)
name = 'Fogón del castillo de proa'; x, y = 174, 17; z = deck_z(x)
add(name, box((11, 9, 10), (x, y, z + 5)))
add(name, box((12.4, 10.4, 1.6), (x, y, z + 10.6)))
add(name, cyl((x, y, z + 11), (x, y, z + 19), 2.3))
add(name, frustum((x, y, z + 19), (x, y, z + 22.5), 3.4, 1.4))
add(name, box((.9, 5.5, 5.5), (x - 5.8, y, z + 4.5)))          # boca del fogon

# 12) Espejo de popa v2: pilastras, frisos, dentellones, ventanas de
#     la toldilla y cornisa (sobre el espejo/escudo de v1)
name = 'Espejo de popa · marcos y frisos'
for y in (-40, -14, 14, 40):  # pilastras
    add(name, box((1.8, 3.0, 74), (-259.6, y, 121)))
    add(name, box((2.2, 4.6, 3.0), (-259.8, y, 157)))
    add(name, box((2.2, 4.6, 3.0), (-259.8, y, 86)))
for z, wdt in ((88, 88), (104, 94), (132, 92), (160, 74)):  # frisos
    add(name, box((2.0, wdt, 2.6), (-259.7, 0, z)))
for y in np.arange(-42, 43, 4.2):  # dentellones bajo la cornisa
    add(name, box((1.8, 2.0, 2.6), (-260.0, y, 156.5)))
for y in (-33, -20, 20, 33):  # ventanas de la toldilla con reja
    add(name, box((1.6, 9.6, 11.6), (-259.4, y, 146)))
    add(name, box((1.0, 7.6, 9.6), (-260.3, y, 146)))
    add(name, box((.8, .65, 9.6), (-260.9, y, 146)))
    add(name, box((.8, 7.6, .65), (-260.9, y, 146)))
add(name, tube([(-260.5, -36, 163), (-260.5, 0, 167.5), (-260.5, 36, 163)], 1.15))  # remate curvo

# 13) Galeria de popa: mensulas bajo el balcon y cornisa sobre ventanas
name = 'Galería de popa · ménsulas y cornisa'
for y in np.arange(-48, 49, 8):
    add(name, cyl((-258, y, 96), (-267, y, 107), 1.05))
    add(name, ellipsoid((-266.5, y, 107.5), (1.5, 1.5, 1.5)))
add(name, box((3.0, 58, 2.6), (-260.5, 0, 131.5)))   # cornisa del alcazar
add(name, box((2.4, 104, 2.2), (-264, 0, 105.2)))    # moldura del balcon

# 14) Galerias de aleta (jardines): mensulas, columnas y tejadillo
name = 'Galerías de aleta · ménsulas y tejadillo'
for side in (-1, 1):
    x, z = -238, 112
    y = side * (abs(side_y(x, z, side, False)) + 2.0)
    add(name, box((27, 9, 2.0), (x, y + side * 1.5, z + 17.5)))  # tejadillo
    for xx in (x - 10, x, x + 10):
        add(name, cyl((xx, y - side * 2, z - 22), (xx, y + side * 4, z - 14.5), .95))
        add(name, cyl((xx, y + side * 4.5, z + 2), (xx, y + side * 4.5, z + 16.5), .7))

# 15) Faroles de popa: brazos curvos de apoyo (v1 ya tenia los 3 faroles)
name = 'Faroles de popa · brazos'
for y in (-38, 0, 38):
    add(name, tube([(-252, y, 150), (-258, y, 156), (-254, y, 164)], .85))
    add(name, ellipsoid((-254, y, 164), (1.4, 1.4, 1.4)))

# 16) Contramesana latina pequena sobre la toldilla (interpretativa:
#     "a veces" en galeones de la epoca; no consta en este barco)
name = 'Contramesana latina (interpretativa)'
x = -228; z0 = deck_z(x) + 8.5
add(name, frustum((x, 0, z0), (x, 0, z0 + 118), 2.2, .9))
add(name, cyl((x, 0, z0 + 92), (x, 0, z0 + 95), 6.5))          # cofa
a = np.array((-262, 0, z0 + 34)); b = np.array((-196, 0, z0 + 122))
add(name, frustum(tuple(a), tuple(b), 1.15, .5))               # antena
add(name, frustum(tuple(a + np.array((0, 0, -2.2))), tuple(b + np.array((0, 0, -2.2))), 2.0, 1.3))
for t in np.linspace(.1, .9, 9):
    p = a * (1 - t) + b * t
    add(name, ellipsoid(tuple(p + np.array((0, 0, -2.2))), (3.0, 2.4, 3.0)))
for side in (-1, 1):  # obenques a la toldilla
    add(name, cyl((x, 0, z0 + 94), (x + 6, side * 26, z0 + 2), .34))
    add(name, cyl((x, 0, z0 + 94), (x - 14, side * 22, z0 + 2), .34))
print('Detalle v2 OK, piezas', len(PARTS), flush=True)


# --- Documento, verificacion y exportacion ---
def slug(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
doc = App.newDocument('GaleonSanBartolome1589_STP_completo_v2')
sheet = doc.addObject('Spreadsheet::Sheet', 'Parametros')
for i, (k, v) in enumerate([('eslora_casco_mm', 504.9), ('eslora_total_baupres_mm', 671.5),
                            ('quilla_limpia_mm', 367.2), ('manga_C7_mm', 159.6),
                            ('cubierta_C7_mm', 88.5), ('altura_quilla_perilla_mm', 546.5),
                            ('cuadernas', 13), ('separacion_estaciones_mm', 37.2),
                            ('espesor_cuaderna_mm', 4.0), ('escala', '1:72')], 1):
    sheet.set('A%d' % i, k); sheet.set('B%d' % i, str(v))
objs = []; report = []
all_shapes = []
for name in sorted(PARTS):
    shapes = PARTS[name]
    comp = Part.makeCompound(shapes)
    obj = doc.addObject('Part::Feature', slug(name))
    obj.Label = name; obj.Shape = comp; objs.append(obj); all_shapes.append(comp)
    solids = comp.Solids
    bad = [s for s in solids if not (s.isValid() and s.isClosed() and s.Volume > 0)]
    bb = comp.BoundBox
    report.append({'pieza': name, 'solidos': len(solids), 'invalidos': len(bad),
                   'volumen_mm3': comp.Volume,
                   'bbox_mm': [bb.XLength, bb.YLength, bb.ZLength],
                   'min_mm': [bb.XMin, bb.YMin, bb.ZMin], 'max_mm': [bb.XMax, bb.YMax, bb.ZMax]})
    if bad: print('INVALIDA', name, len(bad), 'de', len(solids), flush=True)
doc.recompute()
total = Part.makeCompound(all_shapes); bb = total.BoundBox
ship = Part.makeCompound([c for n, c in zip(sorted(PARTS), all_shapes) if not n.startswith('Peana')])
sb = ship.BoundBox
summary = {'piezas': len(PARTS), 'solidos': len(total.Solids),
           'solidos_invalidos': sum(r['invalidos'] for r in report),
           'volumen_suma_solidos_mm3': total.Volume,
           'bbox_total_mm': [bb.XLength, bb.YLength, bb.ZLength],
           'bbox_min_mm': [bb.XMin, bb.YMin, bb.ZMin], 'bbox_max_mm': [bb.XMax, bb.YMax, bb.ZMax],
           'bbox_sin_peana_mm': [sb.XLength, sb.YLength, sb.ZLength],
           'sin_peana_min_mm': [sb.XMin, sb.YMin, sb.ZMin], 'sin_peana_max_mm': [sb.XMax, sb.YMax, sb.ZMax]}
print(json.dumps(summary, indent=1), flush=True)
doc.saveAs(OUT + '/galeon-san-bartolome-stp-completo-v2.FCStd')
Import.export(objs, OUT + '/galeon-san-bartolome-stp-completo-v2.stp')
print('STEP exportado', os.path.getsize(OUT + '/galeon-san-bartolome-stp-completo-v2.stp'), 'bytes', flush=True)
# STL derivado del ensamblaje + STL por pieza para renders
mesh = Mesh.Mesh(total.tessellate(0.25))
mesh.write(OUT + '/galeon-san-bartolome-stp-completo-v2.stl')
summary['stl_triangulos'] = mesh.CountFacets
for r, comp in zip(report, all_shapes):
    m = Mesh.Mesh(comp.tessellate(0.35))
    m.write(OUT + '/parts_stl/' + slug(r['pieza']) + '.stl')
    r['stl_triangulos'] = m.CountFacets
json.dump({'resumen': summary, 'piezas': report},
          open(OUT + '/verificacion.json', 'w'), ensure_ascii=False, indent=1)
print('STL triangulos', mesh.CountFacets, flush=True)
print('FIN', flush=True)
