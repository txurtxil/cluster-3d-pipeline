#!/usr/bin/env python3
"""
Ermita de Santa Catalina de Mundaka — v2 fiel, modelada en Blender (mm).

Correcciones respecto a la v1, tras estudiar 8 fotos de referencia:
- Escalinata DOBLE simétrica pegada a la fachada (no frontal), con
  rellano ante la puerta, muros triangulares de piedra y barandilla.
- Nave más alta y estrecha (76 x 46 mm, alero a 48 mm sobre el suelo).
- Puerta ojival y ventanas mucho más pequeñas, como las reales.
- Óculo con marco en rombo; remate ESCALONADO en los faldones del hastial.
- Sillares de esquina alternos, contrafuertes segmentados, zócalo de
  piedra con bloques en relieve, anexo trasero de piedra y arco en ruina
  alineado con el lateral, con muro bajo irregular detrás.
- Base como meseta del promontorio con muro de contención y camino.

Ejes: X longitud (fachada en +X), Y anchura, Z altura. Unidades: mm.
Genera: .blend editable (piezas con materiales), renders y STL unido.
"""
import math
import os
import random
from pathlib import Path

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

HOME = Path.home()
OUT_STL = HOME / "workspace/your_files/ermita-santa-catalina-mundaka-v3.stl"
OUT_BLEND = HOME / "workspace/your_files/ermita-santa-catalina-mundaka-v3.blend"
RENDER_DIR = HOME / "workspace/ermita-mundaka-3d/renders-v3"
RENDER_DIR.mkdir(parents=True, exist_ok=True)

GROUND = 9.0
PARTS = []          # objetos positivos que formarán la pieza
rng = random.Random(7)

# ------------------------------------------------------------------ escena
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "MILLIMETERS"
scene.unit_settings.scale_length = 0.001

MATS = {}
def mat(name, rgb, rough=0.9, metal=0.0, noise_scale=0.10, var=0.20, bump=0.35):
    """Material procedural: variación de color y relieve por ruido (Cycles)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.75
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    dark = tuple(max(0.0, c*(1-var)) for c in rgb)
    light = tuple(min(1.0, c*(1+var)+0.03) for c in rgb)
    ramp.color_ramp.elements[0].color = (*dark, 1.0)
    ramp.color_ramp.elements[1].color = (*light, 1.0)
    bump_node = nt.nodes.new("ShaderNodeBump")
    bump_node.inputs["Strength"].default_value = bump
    bump_node.inputs["Distance"].default_value = 0.6
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    nt.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    MATS[name] = m
    return m

ESTUCO = mat("Estuco ocre", (0.66, 0.50, 0.31), noise_scale=0.055, var=0.34, bump=0.5)
PIEDRA = mat("Piedra", (0.40, 0.38, 0.35), noise_scale=0.16, var=0.30, bump=0.7)
PIEDRA_OSC = mat("Piedra oscura", (0.27, 0.26, 0.24), noise_scale=0.18, var=0.28, bump=0.7)
TEJA = mat("Teja", (0.55, 0.22, 0.11), 0.85, noise_scale=0.22, var=0.26, bump=0.4)
HIERBA = mat("Hierba", (0.20, 0.40, 0.16), noise_scale=0.30, var=0.32, bump=0.6)
CAMINO = mat("Camino", (0.62, 0.56, 0.45), noise_scale=0.20, var=0.24, bump=0.5)
OSCURO = mat("Hueco oscuro", (0.05, 0.045, 0.04), 0.95)
METAL = mat("Barandilla", (0.10, 0.11, 0.13), 0.5, 0.6)
BRONCE = mat("Campana", (0.32, 0.22, 0.10), 0.45, 0.7)
MADERA = mat("Puerta", (0.15, 0.09, 0.05), 0.9, noise_scale=0.35, var=0.30, bump=0.5)

# ------------------------------------------------------------------ helpers
def make_obj(name, verts, faces, material=None, part=True):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    # orientar normales de forma consistente
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    if material:
        mesh.materials.append(material)
    if part:
        PARTS.append(obj)
    return obj

def box_geom(x0, x1, y0, y1, z0, z1):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),
         (x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    return v, f

def add_box(name, x0, x1, y0, y1, z0, z1, material, part=True):
    v, f = box_geom(x0, x1, y0, y1, z0, z1)
    return make_obj(name, v, f, material, part)

def merged_boxes(name, boxes, material, part=True):
    """boxes: lista de (x0,x1,y0,y1,z0,z1). Un solo objeto."""
    verts, faces = [], []
    for b in boxes:
        v, f = box_geom(*b)
        off = len(verts)
        verts += v
        faces += [tuple(i + off for i in face) for face in f]
    return make_obj(name, verts, faces, material, part)

def merged_rot_boxes(name, items, material, part=True):
    """items: (centro, tamaño, rotación_euler_grados)."""
    verts, faces = [], []
    for center, size, rot in items:
        sx, sy, sz = (s / 2 for s in size)
        corners = [(-sx,-sy,-sz),(sx,-sy,-sz),(sx,sy,-sz),(-sx,sy,-sz),
                   (-sx,-sy,sz),(sx,-sy,sz),(sx,sy,sz),(-sx,sy,sz)]
        m = Matrix.Translation(center) @ Euler(
            tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
        off = len(verts)
        verts += [tuple(m @ Vector(c)) for c in corners]
        faces += [tuple(i + off for i in face) for face in
                  [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]]
    return make_obj(name, verts, faces, material, part)

def prism_geom(profile, axis, a0, a1):
    """Extruye perfil 2D. axis 'x': perfil (y,z); 'y': (x,z); 'z': (x,y)."""
    def pt(p, a):
        if axis == "x": return (a, p[0], p[1])
        if axis == "y": return (p[0], a, p[1])
        return (p[0], p[1], a)
    n = len(profile)
    verts = [pt(p, a0) for p in profile] + [pt(p, a1) for p in profile]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j + n, i + n))
    return verts, faces

def add_prism(name, profile, axis, a0, a1, material, part=True):
    v, f = prism_geom(profile, axis, a0, a1)
    return make_obj(name, v, f, material, part)

def merged_prisms(name, items, material, part=True):
    """items: (perfil, eje, a0, a1)."""
    verts, faces = [], []
    for profile, axis, a0, a1 in items:
        v, f = prism_geom(profile, axis, a0, a1)
        off = len(verts)
        verts += v
        faces += [tuple(i + off for i in face) for face in f]
    return make_obj(name, verts, faces, material, part)

def arch_profile(half_w, z_base, z_spring, z_top, pointed=True, n=12):
    pts = [(-half_w, z_base), (-half_w, z_spring)]
    if pointed:
        rise = z_top - z_spring
        c = (rise * rise - half_w * half_w) / (2 * half_w)
        r = half_w + c
        a0, a1 = math.pi, math.atan2(rise, -c)
        arc = []
        for i in range(1, n):
            a = a0 + (a1 - a0) * i / n
            arc.append((c + r * math.cos(a), z_spring + r * math.sin(a)))
        pts += arc + [(0.0, z_top)] + [(-x, z) for x, z in reversed(arc)]
    else:
        arc = []
        for i in range(1, n):
            a = math.pi - math.pi * i / n
            arc.append((half_w * math.cos(a),
                        z_spring + (z_top - z_spring) * math.sin(a)))
        pts += arc  # el arco ya va de izquierda a derecha pasando por la clave
    pts += [(half_w, z_spring), (half_w, z_base)]
    return pts[::-1]  # antihorario

def arch_prism(name, half_w, z_base, z_spring, z_top, axis, a0, a1,
               center=0.0, pointed=True, material=None, part=True):
    prof = [(center + u, z) for u, z in
            arch_profile(half_w, z_base, z_spring, z_top, pointed)]
    return add_prism(name, prof, axis, a0, a1, material, part)

def apply_bool(target, cutter, operation="DIFFERENCE"):
    mod = target.modifiers.new("bool", "BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    target.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    target.select_set(False)
    bpy.data.objects.remove(cutter, do_unlink=True)

def add_cylinder(name, center, radius, depth, rot_deg, material, part=True,
                 vertices=32):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=vertices, radius=radius, depth=depth, location=center,
        rotation=tuple(math.radians(a) for a in rot_deg))
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if part:
        PARTS.append(obj)
    return obj

def add_torus(name, center, major, minor, rot_deg, material, part=True):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major, minor_radius=minor, major_segments=36,
        minor_segments=10, location=center,
        rotation=tuple(math.radians(a) for a in rot_deg))
    obj = bpy.context.object
    obj.name = name
    if material:
        obj.data.materials.append(material)
    if part:
        PARTS.append(obj)
    return obj

def cylinder_between(name, p0, p1, radius, material, part=True):
    p0, p1 = Vector(p0), Vector(p1)
    mid = (p0 + p1) / 2
    direction = p1 - p0
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=14, radius=radius, depth=direction.length, location=mid)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(
        direction.normalized())
    if material:
        obj.data.materials.append(material)
    if part:
        PARTS.append(obj)
    return obj

def lathe(name, profile_rz, center_xy, material, segments=28):
    """Revolución alrededor de Z. profile_rz: [(r,z),...] de abajo a arriba."""
    cx, cy = center_xy
    verts, faces = [], []
    for r, z in profile_rz:
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
    rings = len(profile_rz)
    for k in range(rings - 1):
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((k*segments+i, k*segments+j,
                          (k+1)*segments+j, (k+1)*segments+i))
    # tapas con centro
    bot = len(verts); verts.append((cx, cy, profile_rz[0][1]))
    top = len(verts); verts.append((cx, cy, profile_rz[-1][1]))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((bot, j, i))
        faces.append((top, (rings-1)*segments+i, (rings-1)*segments+j))
    return make_obj(name, verts, faces, material)


# ------------------------------------------------------------------ detalle v3
def merged_ellipsoids(name, items, material, seg=9, rings=6):
    """items: (centro, radios, rotación_euler_grados). Piedras redondeadas."""
    verts, faces = [], []
    for center, radii, rot in items:
        m = Matrix.Translation(center) @ Euler(
            tuple(math.radians(a) for a in rot), "XYZ").to_matrix().to_4x4()
        off = len(verts)
        # polos únicos + anillos intermedios (sin triángulos degenerados)
        verts.append(tuple(m @ Vector((0, 0, radii[2]))))
        for k in range(1, rings):
            phi = math.pi * k / rings
            for i in range(seg):
                th = 2 * math.pi * i / seg
                local = Vector((radii[0]*math.sin(phi)*math.cos(th),
                                radii[1]*math.sin(phi)*math.sin(th),
                                radii[2]*math.cos(phi)))
                verts.append(tuple(m @ local))
        bot = len(verts)
        verts.append(tuple(m @ Vector((0, 0, -radii[2]))))
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((off, off+1+j, off+1+i))
            last = off + 1 + (rings-2)*seg
            faces.append((bot, last+i, last+j))
        for k in range(rings - 2):
            r0 = off + 1 + k*seg
            r1 = r0 + seg
            for i in range(seg):
                j = (i + 1) % seg
                faces.append((r0+i, r0+j, r1+j, r1+i))
    return make_obj(name, verts, faces, material)

def merged_cylinders(name, items, material, seg=10):
    """items: (p0, p1, radio). Cilindros entre puntos, un solo objeto."""
    verts, faces = [], []
    for p0, p1, r in items:
        p0, p1 = Vector(p0), Vector(p1)
        axis = (p1 - p0).normalized()
        helper = Vector((0, 0, 1)) if abs(axis.z) < 0.9 else Vector((1, 0, 0))
        u = axis.cross(helper).normalized()
        v = axis.cross(u).normalized()
        off = len(verts)
        for p in (p0, p1):
            for i in range(seg):
                a = 2 * math.pi * i / seg
                verts.append(tuple(p + r*(math.cos(a)*u + math.sin(a)*v)))
        c0, c1 = len(verts), len(verts) + 1
        verts += [tuple(p0), tuple(p1)]
        for i in range(seg):
            j = (i + 1) % seg
            faces.append((off+i, off+j, off+seg+j, off+seg+i))
            faces.append((c0, off+j, off+i))
            faces.append((c1, off+seg+i, off+seg+j))
    return make_obj(name, verts, faces, material)

def rubble_stones(origin, u_axis, v_axis, normal, width, height,
                  sw=3.4, sh=2.7, depth=0.85, skip=None):
    """Piedras de mampostería en relieve sobre una cara rectangular.
    origin: esquina inferior; u/v: vectores unitarios en la cara;
    normal: vector unitario saliente. skip(u,v)->bool para huecos."""
    items = []
    o, u, v, n = Vector(origin), Vector(u_axis), Vector(v_axis), Vector(normal)
    row = 0
    vv = sh * 0.5
    while vv < height:
        uu = sw * 0.5 + (sw * 0.45 if row % 2 else 0.0)
        while uu < width:
            if skip is None or not skip(uu, vv):
                j1, j2 = rng.uniform(-0.35, 0.35), rng.uniform(-0.25, 0.25)
                c = o + u*(uu+j1) + v*(vv+j2) + n*rng.uniform(0.05, 0.30)
                # radios según orientación de la cara
                radii = [0.0, 0.0, 0.0]
                for axis_vec, size in ((u, sw*0.52), (v, sh*0.52), (n, depth)):
                    k = max(range(3), key=lambda i: abs(axis_vec[i]))
                    radii[k] = size * rng.uniform(0.85, 1.12)
                items.append((tuple(c), tuple(radii),
                              (rng.uniform(-7, 7), rng.uniform(-7, 7),
                               rng.uniform(-9, 9))))
            uu += sw * rng.uniform(0.92, 1.05)
        vv += sh * rng.uniform(0.92, 1.02)
        row += 1
    return items

# ================================================================ BASE
# Meseta del promontorio: polígono irregular, roca abajo, hierba arriba
poly = [(84,0),(80,28),(64,46),(26,55),(-34,54),(-70,44),(-86,23),(-90,0),
        (-86,-23),(-70,-44),(-34,-54),(26,-55),(64,-46),(80,-28)]
def frustum(name, poly_pts, z0, z1, scale0, material):
    bot = [(x*scale0, y*scale0) for x, y in poly_pts]
    n = len(poly_pts)
    verts = [(x, y, z0) for x, y in bot] + [(x, y, z1) for x, y in poly_pts]
    faces = [tuple(range(n-1, -1, -1)), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, j+n, i+n))
    return make_obj(name, verts, faces, material)

frustum("Promontorio roca", poly, 0, 7.0, 0.94, PIEDRA_OSC)
frustum("Meseta hierba", poly, 7.0, GROUND, 0.99, HIERBA)

# Muro bajo de contención siguiendo el borde (hueco ante el camino)
wall_items = []
for i in range(len(poly)):
    x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]
    mx, my = (x0+x1)/2, (y0+y1)/2
    if mx > 66 and abs(my) < 18:
        continue  # entrada del camino
    length = math.hypot(x1-x0, y1-y0)
    ang = math.degrees(math.atan2(y1-y0, x1-x0))
    # inset hacia el centro
    d = math.hypot(mx, my) or 1
    ix, iy = mx - mx/d*2.6, my - my/d*2.6
    wall_items.append(((ix, iy, GROUND + 1.1), (length + 1.6, 2.4, 2.2),
                       (0, 0, ang)))
merged_rot_boxes("Muro de contención", wall_items, PIEDRA)

# Camino de acceso hasta el rellano
add_box("Camino", 52, 83, -7.5, 7.5, GROUND, GROUND + 0.8, CAMINO)

# ================================================================ NAVE
NX0, NX1 = -40.0, 40.0      # fondo / fachada (17,4 m)
HW = 28.5                   # semianchura (12,4 m)
EAVE = GROUND + 45.5        # alero 9,9 m
RIDGE = EAVE + 13.6         # cumbrera 12,85 m
nave = add_prism("Nave",
                 [(-HW, GROUND-1), (HW, GROUND-1), (HW, EAVE), (0, RIDGE),
                  (-HW, EAVE)], "x", NX0, NX1, ESTUCO)

# Zócalo de piedra + bloques en relieve
add_box("Zócalo", NX0-0.8, NX1+0.8, -HW-0.9, HW+0.9, GROUND, GROUND+8, PIEDRA)
blocks = []
for side in (1, -1):
    for row, z0 in enumerate((GROUND+0.6, GROUND+3.0, GROUND+5.4)):
        x = NX0 - 0.5 + (2.0 if row % 2 else 0.0)
        while x < NX1 - 2:
            ln = rng.uniform(4.0, 7.0)
            y0, y1 = (HW+0.75, HW+1.15) if side > 0 else (-HW-1.15, -HW-0.75)
            blocks.append((x, min(x+ln, NX1+0.5), y0, y1, z0, z0+2.0))
            x += ln + 0.45
for row, z0 in enumerate((GROUND+0.6, GROUND+3.0, GROUND+5.4)):
    y = -HW + (2.0 if row % 2 else 0.0)
    while y < HW - 2:
        ln = rng.uniform(4.0, 6.5)
        if abs(y + ln/2) > 8:   # tras la escalinata no hace falta
            blocks.append((NX1+0.75, NX1+1.15, y, min(y+ln, HW), z0, z0+2.0))
        y += ln + 0.45
merged_boxes("Bloques del zócalo", blocks, PIEDRA_OSC)

# Contrafuertes laterales segmentados (3 vanos)
butt_items, band_boxes = [], []
for side in (1, -1):
    for xc in (36.0, 12.0, -12.0, -36.0):
        yw, yo = side*(HW-2), side*(HW+4.2)
        prof = [(yw, GROUND), (yo, GROUND), (yo, EAVE-6.5),
                (side*(HW+0.5), EAVE-0.6), (yw, EAVE-0.6)]
        if side < 0:
            prof = prof[::-1]
        butt_items.append((prof, "x", xc-3.0, xc+3.0))
        z = GROUND + 7
        while z < EAVE - 8:
            y0, y1 = (HW+4.05, HW+4.35) if side > 0 else (-HW-4.35, -HW-4.05)
            band_boxes.append((xc-3.15, xc+3.15, y0, y1, z, z+0.55))
            z += 7.4
merged_prisms("Contrafuertes", butt_items, PIEDRA)
merged_boxes("Bandas contrafuertes", band_boxes, PIEDRA_OSC)

# Sillares de esquina alternos (fachada y fondo)
quoin_boxes = []
for fx, sgn in ((NX1, 1), (NX0, -1)):
    for side in (1, -1):
        z, i = GROUND + 7, 0
        while z < EAVE - 2.5:
            h = 4.2
            long_side = 4.6 if i % 2 == 0 else 2.8
            xa = fx - sgn*0.4
            xb = fx + sgn*0.65
            ya = side*(HW - long_side)
            yb = side*(HW + 0.65)
            quoin_boxes.append((min(xa,xb), max(xa,xb), min(ya,yb), max(ya,yb),
                                z, z+h))
            # retorno lateral del sillar
            xa2 = fx - sgn*long_side
            ya2, yb2 = side*(HW-0.4), side*(HW+0.65)
            quoin_boxes.append((min(xa,xa2), max(xa,xa2), min(ya2,yb2),
                                max(ya2,yb2), z, z+h))
            z += h + 0.5
            i += 1
merged_boxes("Sillares de esquina", quoin_boxes, PIEDRA)

# Cornisa bajo alero
for side in (1, -1):
    y0, y1 = (HW-0.4, HW+1.5) if side > 0 else (-HW-1.5, -HW+0.4)
    add_box(f"Cornisa {side}", NX0-0.4, NX1, y0, y1, EAVE-2.2, EAVE-0.5, PIEDRA)

# ================================================================ TEJADO
def roof_prism(name, x0, x1, hw, eave_top, ridge_top, material):
    yo = hw + 3.4
    prof = [(-yo, eave_top-1.9), (-hw+1.2, eave_top-4.6),
            (0, ridge_top-3.0), (hw-1.2, eave_top-4.6), (yo, eave_top-1.9),
            (yo, eave_top), (0, ridge_top), (-yo, eave_top)]
    return add_prism(name, prof, "x", x0, x1, material)

ROOF_EAVE, ROOF_RIDGE = EAVE + 1.9, RIDGE + 2.2
roof_prism("Tejado", NX0-3.2, NX1+0.6, HW, ROOF_EAVE, ROOF_RIDGE, TEJA)

def tile_detail(x0, x1, hw, eave_top, ridge_top, prefix):
    """Teja curva: canales cilíndricos por hiladas solapadas."""
    yo = hw + 3.4
    rise, run = ridge_top - eave_top, yo
    slope = math.hypot(run, rise)
    courses = 6
    items = []
    for side in (1, -1):
        # dirección de la pendiente (alero -> cumbrera) y normal
        d = Vector((0, -side*run/slope, rise/slope))
        nrm = Vector((0, side*rise/slope, run/slope))
        eave_pt = Vector((0, side*yo, eave_top))
        x = x0 + 1.4
        while x < x1 - 0.8:
            for c in range(courses):
                s0 = slope * c / courses - 0.7
                s1 = slope * (c + 1) / courses + 0.55
                off = nrm * (0.28 + 0.16*c + rng.uniform(-0.05, 0.05))
                p0 = eave_pt + d*s0 + off; p0.x = x
                p1 = eave_pt + d*s1 + off; p1.x = x
                items.append((tuple(p0), tuple(p1), 1.18))
            x += 2.55
    merged_cylinders(prefix+" teja curva", items, TEJA, seg=9)
    # cumbrera de tejas segmentadas
    ridge_items = []
    x = x0 + 0.6
    while x < x1 - 1.5:
        ridge_items.append(((x, 0, ridge_top-0.35),
                            (min(x+4.3, x1-0.2), 0, ridge_top-0.35), 1.72))
        x += 4.05
    merged_cylinders(prefix+" cumbrera tejas", ridge_items, TEJA, seg=11)

tile_detail(NX0-3.2, NX1+0.6, HW, ROOF_EAVE, ROOF_RIDGE, "Tejado")

# Remate escalonado del hastial: perfil continuo en escalera (fotos)
coping_items = []
for side in (1, -1):
    steps = 8
    y_start, z_start = HW + 0.4, EAVE - 0.4
    y_end, z_end = 3.4, RIDGE + 0.7
    dy = (y_start - y_end) / steps
    dz = (z_end - z_start) / steps
    prof = [(side*y_start, z_start - 2.6)]
    y, z = y_start, z_start
    prof.append((side*y, z))
    for i in range(steps):
        y -= dy
        prof.append((side*y, z))          # huella
        z += dz
        prof.append((side*y, z))          # contrahuella
    prof.append((side*y_end, z_end - 2.6))
    if side < 0:
        prof = prof[::-1]
    coping_items.append((prof, "x", NX1 - 0.55, NX1 + 0.85))
merged_prisms("Remate escalonado hastial", coping_items, PIEDRA)

# ================================================================ ESPADAÑA
ESP_X0, ESP_X1 = 33.8, 40.6
esp = add_prism("Espadaña",
                [(-6.4, RIDGE-5.5), (6.4, RIDGE-5.5), (5.2, RIDGE+1.5),
                 (5.2, RIDGE+12.5), (3.9, RIDGE+15.2), (-3.9, RIDGE+15.2),
                 (-5.2, RIDGE+12.5), (-5.2, RIDGE+1.5)],
                "x", ESP_X0, ESP_X1, PIEDRA)
# sillería de los bordes de la espadaña
esp_quoin = []
for side in (1, -1):
    z = RIDGE + 2.0
    while z < RIDGE + 12.2:
        y0, y1 = (4.15, 5.5) if side > 0 else (-5.5, -4.15)
        esp_quoin.append((ESP_X1-1.3, ESP_X1+0.3, y0, y1, z, z+2.3))
        z += 2.9
merged_boxes("Sillares espadaña", esp_quoin, PIEDRA)
# hueco de la campana
cutter = arch_prism("corte campana", 2.35, RIDGE+2.2, RIDGE+10.2, RIDGE+13.2,
                    "x", ESP_X0-2, ESP_X1+2, pointed=True, part=False)
apply_bool(esp, cutter)
# losa + pirámide + cruz
add_box("Losa espadaña", ESP_X0-0.8, ESP_X1+0.8, -6.1, 6.1,
        RIDGE+15.0, RIDGE+16.4, PIEDRA_OSC)
bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=6.4, radius2=0.05,
                                depth=3.4, location=(37.2, 0, RIDGE+18.0),
                                rotation=(0, 0, math.radians(45)))
pyr = bpy.context.object; pyr.name = "Pirámide espadaña"
pyr.scale = (0.62, 1.0, 1.0)
pyr.data.materials.append(PIEDRA); PARTS.append(pyr)
# viga y campana
add_box("Viga campana", 36.2, 38.2, -3.0, 3.0, RIDGE+10.9, RIDGE+11.9, MADERA)
lathe("Campana", [(2.45, RIDGE+4.6), (2.65, RIDGE+5.2), (2.1, RIDGE+7.6),
                  (1.25, RIDGE+9.6), (0.65, RIDGE+10.6), (0.65, RIDGE+11.2)],
      (37.2, 0), BRONCE)

# ================================================================ PUERTA Y ÓCULO
SILL = GROUND + 5.5    # cota del rellano
# marco ojival con dovelas
frame = arch_prism("Marco puerta", 5.45, SILL-0.4, SILL+15.2, SILL+20.6,
                   "x", NX1-0.5, NX1+0.95, pointed=True, material=PIEDRA)
cutter = arch_prism("corte marco", 4.05, SILL-1, SILL+14.2, SILL+19.2,
                    "x", NX1-1.5, NX1+2, pointed=True, part=False)
apply_bool(frame, cutter)
grooves = []
for ang_deg in (-62, -38, -14, 14, 38, 62):
    a = math.radians(ang_deg)
    grooves.append(((NX1+0.98, 4.75*math.sin(a), SILL+14.2+4.75*math.cos(a)),
                    (0.3, 0.38, 1.7), (ang_deg, 0, 0)))
merged_rot_boxes("Dovelas puerta", grooves, PIEDRA_OSC)
# hueco rebajado + hoja + reja
cutter = arch_prism("corte puerta", 4.05, SILL-0.2, SILL+14.2, SILL+19.2,
                    "x", NX1-3.1, NX1+0.7, pointed=True, part=False)
apply_bool(nave, cutter)
arch_prism("Hoja puerta", 3.8, SILL, SILL+13.8, SILL+18.7,
           "x", NX1-3.1, NX1-2.15, pointed=True, material=MADERA)
grille = [(NX1-2.1, NX1-1.35, gy-0.30, gy+0.30, SILL+0.6, SILL+16.8)
          for gy in (-3.0, -1.5, 0.0, 1.5, 3.0)]
grille += [(NX1-2.1, NX1-1.35, -3.7, 3.7, z, z+0.6)
           for z in (SILL+4.2, SILL+8.6, SILL+13.0)]
merged_boxes("Reja puerta", grille, METAL)

# óculo con marco en rombo
OC_Z = SILL + 29.0
diamond = [(8.4*math.cos(math.radians(22.5+45*k))*(1.0 if k % 2 == 0 else 0.62),
             OC_Z + 8.4*math.sin(math.radians(22.5+45*k))*(1.0 if k % 2 == 0 else 0.62))
            for k in range(16)]  # estrella de 8 puntas
oc_frame = add_prism("Marco rombo óculo", diamond, "x", NX1-0.5, NX1+0.85, PIEDRA)
cutter = add_cylinder("corte óculo", (NX1, 0, OC_Z), 3.65, 6, (0, 90, 0),
                      None, part=False)
apply_bool(oc_frame, cutter)
cutter = add_cylinder("corte óculo 2", (NX1-1.2, 0, OC_Z), 3.65, 5.4, (0, 90, 0),
                      None, part=False)
apply_bool(nave, cutter)
add_cylinder("Cristal óculo", (NX1-3.7, 0, OC_Z), 3.6, 1.6, (0, 90, 0), OSCURO)
add_torus("Anillo óculo", (NX1+0.55, 0, OC_Z), 3.9, 0.6, (0, 90, 0), PIEDRA_OSC)
merged_boxes("Cruceta óculo",
             [(NX1-3.1, NX1-2.3, -0.38, 0.38, OC_Z-3.55, OC_Z+3.55),
              (NX1-3.1, NX1-2.3, -3.55, 3.55, OC_Z-0.38, OC_Z+0.38)], METAL)

# Ventanas redondas laterales (pequeñas y altas, una por vano)
for side in (1, -1):
    for xc in (24.0, 0.0, -24.0):
        zc = EAVE - 11.0
        cutter = add_cylinder("corte ventana", (xc, side*(HW-0.8), zc), 3.35,
                              6.5, (90, 0, 0), None, part=False)
        apply_bool(nave, cutter)
        add_cylinder("Cristal ventana", (xc, side*(HW-3.9), zc), 3.3, 1.6,
                     (90, 0, 0), OSCURO)
        add_torus("Anillo ventana", (xc, side*(HW+0.35), zc), 3.65, 0.62,
                  (90, 0, 0), PIEDRA)
        merged_boxes("Cruceta ventana",
                     [(xc-0.36, xc+0.36, side*(HW-3.3)-0.45, side*(HW-3.3)+0.45,
                       zc-3.25, zc+3.25),
                      (xc-3.25, xc+3.25, side*(HW-3.3)-0.45, side*(HW-3.3)+0.45,
                       zc-0.36, zc+0.36)], METAL)
# ventana trasera
cutter = add_cylinder("corte trasera", (NX0+0.8, 0, EAVE-10), 3.1, 6.5,
                      (0, 90, 0), None, part=False)
apply_bool(nave, cutter)
add_cylinder("Cristal trasera", (NX0+3.9, 0, EAVE-10), 3.05, 1.6, (0, 90, 0), OSCURO)
add_torus("Anillo trasera", (NX0-0.35, 0, EAVE-10), 3.4, 0.6, (0, 90, 0), PIEDRA)

# ================================================================ ESCALINATA DOBLE
# Rellano ante la puerta y dos tramos pegados a la fachada
add_box("Rellano", NX1-0.5, 53.0, -8.5, 8.5, GROUND, SILL, PIEDRA)
add_box("Zócalo rellano", NX1-0.5, 53.8, -9.3, 9.3, GROUND, GROUND+2.4, PIEDRA_OSC)
step_boxes, cheek_items = [], []
for side in (1, -1):
    prof = [(side*7.8, GROUND), (side*27.8, GROUND), (side*7.8, SILL)]
    if side < 0:
        prof = prof[::-1]
    cheek_items.append((prof, "x", 51.9, 53.0))
    for i in range(7):
        y_a = 8.5 + i*2.7
        y_b = y_a + 2.9
        top = SILL - (i+1)*(SILL-GROUND)/7.6
        y0, y1 = (y_a, y_b) if side > 0 else (-y_b, -y_a)
        step_boxes.append((NX1-0.3, 52.05, y0, y1, GROUND, top))
merged_prisms("Muelles escalinata", cheek_items, PIEDRA)
merged_boxes("Peldaños", step_boxes, PIEDRA_OSC)
# barandilla: postes + pasamanos inclinado en cada tramo y frente del rellano
post_boxes = []
for side in (1, -1):
    for yy in (8.7, 13.6, 18.5, 23.4, 27.2):
        base_z = SILL - max(0.0, (yy-8.5)/19.3)*(SILL-GROUND)
        post_boxes.append((52.05, 52.85, side*yy-0.4, side*yy+0.4,
                           base_z-0.5, base_z+7.3))
    cylinder_between(f"Pasamanos {side}", (52.45, side*8.2, SILL+7.5),
                     (52.45, side*27.6, GROUND+7.8), 0.55, METAL)
    cylinder_between(f"Barra media {side}", (52.45, side*8.2, SILL+3.9),
                     (52.45, side*27.6, GROUND+4.2), 0.4, METAL)
for yy in (-8.2, 0.0, 8.2):
    post_boxes.append((52.05, 52.85, yy-0.4, yy+0.4, SILL-0.5, SILL+7.3))
merged_boxes("Postes barandilla", post_boxes, METAL)
cylinder_between("Pasamanos rellano", (52.45, -8.5, SILL+7.5),
                 (52.45, 8.5, SILL+7.5), 0.55, METAL)

# ================================================================ ANEXO TRASERO
AX0, AX1 = -56.5, -38.5
AHW = 26.0
A_EAVE, A_RIDGE = GROUND+28.0, GROUND+34.0
annex = add_prism("Anexo",
                  [(-AHW, GROUND-1), (AHW, GROUND-1), (AHW, A_EAVE),
                   (0, A_RIDGE), (-AHW, A_EAVE)], "x", AX0, AX1, PIEDRA)
# hiladas de piedra del anexo
course_boxes = []
z = GROUND + 3.4
while z < A_EAVE - 1:
    for side in (1, -1):
        y0, y1 = (AHW-0.3, AHW+0.26) if side > 0 else (-AHW-0.26, -AHW+0.3)
        course_boxes.append((AX0+0.4, AX1-0.4, y0, y1, z, z+0.55))
    course_boxes.append((AX0-0.26, AX0+0.3, -AHW+0.4, AHW-0.4, z, z+0.55))
    z += 3.6
merged_boxes("Hiladas anexo", course_boxes, PIEDRA_OSC)
roof_prism("Tejado anexo", AX0-3.0, AX1+1.6, AHW, A_EAVE+1.7, A_RIDGE+2.0, TEJA)
tile_detail(AX0-3.0, AX1+1.6, AHW, A_EAVE+1.7, A_RIDGE+2.0, "Anexo")
# ventanas ojivales del anexo y puerta trasera
for side in (1, -1):
    cutter = arch_prism("corte ventana anexo", 2.8, GROUND+8.5, GROUND+18.0,
                        GROUND+22.0, "y", side*AHW-3.4 if side > 0 else -AHW-0.8,
                        side*AHW+0.8 if side > 0 else -AHW+3.4,
                        center=-47.5, pointed=True, part=False)
    apply_bool(annex, cutter)
    arch_prism("Hoja ventana anexo", 2.55, GROUND+8.7, GROUND+17.7, GROUND+21.5,
               "y", side*(AHW-3.2)-0.45, side*(AHW-3.2)+0.45,
               center=-47.5, pointed=True, material=OSCURO)
cutter = arch_prism("corte puerta anexo", 3.6, GROUND+0.4, GROUND+13.5,
                    GROUND+18.2, "x", AX0-0.8, AX0+3.2, pointed=True, part=False)
apply_bool(annex, cutter)
arch_prism("Hoja puerta anexo", 3.35, GROUND+0.5, GROUND+13.1, GROUND+17.7,
           "x", AX0+2.3, AX0+4.0, pointed=True, material=MADERA)

# ================================================================ ARCO Y MUROS EN RUINA
# Muro con arco alineado con el lateral +Y, tras el anexo
arch_wall_prof = [(-84.0, GROUND), (-56.5, GROUND), (-56.5, GROUND+23.0),
                  (-62.0, GROUND+23.0), (-63.5, GROUND+20.0),
                  (-71.0, GROUND+21.0), (-74.0, GROUND+17.5),
                  (-84.0, GROUND+18.5)]
arch_wall = add_prism("Muro con arco", arch_wall_prof, "y", 23.5, 27.3, PIEDRA)
cutter = arch_prism("corte arco", 5.2, GROUND-1, GROUND+12.0, GROUND+17.2,
                    "y", 22.5, 28.3, center=-70.0, pointed=False, part=False)
apply_bool(arch_wall, cutter)
band = arch_prism("Dovelas arco", 6.8, GROUND, GROUND+12.0, GROUND+18.8,
                  "y", 23.1, 27.7, center=-70.0, pointed=False, material=PIEDRA_OSC)
cutter = arch_prism("corte dovelas", 5.2, GROUND-1.0, GROUND+12.0, GROUND+17.2,
                    "y", 22.5, 28.3, center=-70.0, pointed=False, part=False)
apply_bool(band, cutter)
# muro bajo irregular al otro lado y cierre trasero roto
add_prism("Muro bajo -Y",
          [(-82, GROUND), (-56.5, GROUND), (-56.5, GROUND+7.5),
           (-64, GROUND+8.6), (-72, GROUND+6.2), (-82, GROUND+7.2)],
          "y", -27.3, -23.5, PIEDRA)
add_prism("Muro trasero roto",
          [(-26, GROUND), (26, GROUND), (26, GROUND+5.8), (10, GROUND+7.2),
           (-6, GROUND+5.2), (-26, GROUND+6.6)],
          "x", -84.5, -81.0, PIEDRA)


# ================================================================ DETALLE V3
# Mampostería en relieve: contrafuertes, zócalo, anexo, arco, muros
stones = []
for side in (1, -1):
    n = (0, side, 0)
    for xc in (36.0, 12.0, -12.0, -36.0):   # frentes de contrafuerte
        stones += rubble_stones((xc-3.0, side*(HW+4.2), GROUND+1.2),
                                (1, 0, 0), (0, 0, 1), n, 6.0, EAVE-GROUND-9.5,
                                sw=3.0, sh=3.3, depth=0.8)
    # zócalo lateral
    stones += rubble_stones((NX0, side*(HW+0.9), GROUND+0.4),
                            (1, 0, 0), (0, 0, 1), n, NX1-NX0, 7.4,
                            sw=4.2, sh=2.6, depth=0.75)
    # anexo lateral (con hueco de ventana)
    stones += rubble_stones((AX0, side*AHW, GROUND+0.5),
                            (1, 0, 0), (0, 0, 1), n, AX1-AX0, A_EAVE-GROUND-1.5,
                            sw=3.4, sh=3.0, depth=0.8,
                            skip=lambda u, v: abs(u-9.0) < 3.6 and 7.5 < v < 23.5)
# zócalo frontal y fondo del anexo
stones += rubble_stones((NX1+0.8, -HW, GROUND+0.4), (0, 1, 0), (0, 0, 1),
                        (1, 0, 0), 2*HW, 7.4, sw=4.2, sh=2.6, depth=0.75,
                        skip=lambda u, v: abs(u-HW) < 10.5)
stones += rubble_stones((AX0, -AHW, GROUND+0.5), (0, 1, 0), (0, 0, 1),
                        (-1, 0, 0), 2*AHW, A_EAVE-GROUND-1.5,
                        sw=3.6, sh=3.0, depth=0.8,
                        skip=lambda u, v: abs(u-AHW) < 4.6 and v < 19.5)
# muro del arco, ambas caras (sin tapar el hueco)
for yy, sgn in ((27.3, 1), (23.5, -1)):
    stones += rubble_stones((-84.0, yy, GROUND+0.5), (1, 0, 0), (0, 0, 1),
                            (0, sgn, 0), 27.5, 16.8, sw=3.5, sh=3.0, depth=0.8,
                            skip=lambda u, v: abs(u-14.0) < 7.6 and v < 18.6)
# muro bajo -Y y trasero
stones += rubble_stones((-82.0, -27.3, GROUND+0.4), (1, 0, 0), (0, 0, 1),
                        (0, -1, 0), 25.5, 6.8, sw=3.6, sh=2.8, depth=0.8)
stones += rubble_stones((-84.5, -26.0, GROUND+0.4), (0, 1, 0), (0, 0, 1),
                        (-1, 0, 0), 52.0, 5.6, sw=3.8, sh=2.8, depth=0.8)
# carrillos de la escalinata (cara frontal triangular)
for side in (1, -1):
    stones += rubble_stones((53.0, side*8.2, GROUND+0.3), (0, side, 0),
                            (0, 0, 1), (1, 0, 0), 19.0, SILL-GROUND-0.4,
                            sw=3.2, sh=2.2, depth=0.7,
                            skip=lambda u, v, s=side: v > (SILL-GROUND)*(1-u/20.0)-0.6)
merged_ellipsoids("Mampostería en relieve", stones, PIEDRA)
print("Piedras de mampostería:", len(stones))

# Estuco pelado: parches irregulares de piedra vista (foto de detalle)
patch_items = []
def patch(cx, cy, cz, r, axis):
    pts = []
    for k in range(13):
        a = 2*math.pi*k/13
        rr = r * rng.uniform(0.35, 1.2)
        if axis == "x":
            pts.append((cy + rr*math.cos(a), cz + rr*0.8*math.sin(a)))
        else:
            pts.append((cx + rr*math.cos(a), cz + rr*0.8*math.sin(a)))
    if axis == "x":
        patch_items.append((pts, "x", cx-0.30, cx+0.38))
    else:
        sgn = 1 if cy > 0 else -1
        patch_items.append((pts, "y", cy-sgn*0.30, cy+sgn*0.38))
patch(NX1+0.02, -17, GROUND+26, 4.4, "x")
patch(NX1+0.02, 18, GROUND+17, 3.4, "x")
patch(NX1+0.02, -13, GROUND+38, 2.9, "x")
patch(NX1+0.02, 15, GROUND+34, 2.5, "x")
for side in (1, -1):
    patch(30, side*(HW+0.02), GROUND+22, 3.9, "y")
    patch(-2, side*(HW+0.02), GROUND+30, 3.1, "y")
    patch(-27, side*(HW+0.02), GROUND+16, 3.5, "y")
# parches retirados: a esta escala parecían pegatinas; el moteado va en el material

# Losas individuales del remate escalonado
slab_items = []
for side in (1, -1):
    for i in range(8):
        t = (i + 0.5) / 8
        y_c = side * (HW + 0.4 - t*(HW + 0.4 - 3.4))
        z_c = EAVE - 0.4 + t*(RIDGE + 0.7 - EAVE + 0.4)
        slab_items.append(((NX1+0.2, y_c, z_c+0.35), (1.9, 3.7, 0.75),
                           (side*24, 0, rng.uniform(-2, 2))))
# losas retiradas: el remate escalonado continuo ya da el perfil de la foto

# Canalones y bajantes
gutter_items = []
for side in (1, -1):
    gutter_items.append(((NX0-3.0, side*(HW+3.9), ROOF_EAVE-0.7),
                         (NX1+0.6, side*(HW+3.9), ROOF_EAVE-0.7), 0.95))
    gutter_items.append(((AX0-2.8, side*(AHW+3.9), A_EAVE+1.0),
                         (AX1+1.4, side*(AHW+3.9), A_EAVE+1.0), 0.85))
    for gx in (NX1-1.5, NX0+1.5):
        gutter_items.append(((gx, side*(HW+3.9), ROOF_EAVE-0.7),
                             (gx, side*(HW+3.55), ROOF_EAVE-3.2), 0.62))
        gutter_items.append(((gx, side*(HW+3.55), ROOF_EAVE-3.2),
                             (gx, side*(HW+3.55), GROUND+1.2), 0.62))
merged_cylinders("Canalones y bajantes", gutter_items, METAL, seg=10)

# Cruz de forja con remates
cross_items = [((37.2, 0, RIDGE+19.2), (37.2, 0, RIDGE+26.2), 0.34),
               ((37.2, -2.5, RIDGE+23.9), (37.2, 2.5, RIDGE+23.9), 0.30)]
merged_cylinders("Cruz de forja", cross_items, METAL, seg=9)
finials = [((37.2, yy, zz), (0.62, 0.62, 0.62), (0, 0, 0))
           for yy, zz in ((0, RIDGE+26.5), (-2.75, RIDGE+23.9),
                          (2.75, RIDGE+23.9), (0, RIDGE+22.2))]
merged_ellipsoids("Remates cruz", finials, METAL, seg=10, rings=7)

# Sillería frontal de la espadaña
esp_blocks = []
z = RIDGE + 1.8
while z < RIDGE + 14.6:
    for yy in (-4.3, 4.3):
        if abs(yy) > 2.6 or z > RIDGE + 13.4:
            esp_blocks.append((ESP_X1-0.4, ESP_X1+0.35, yy-1.05, yy+1.05,
                               z, z+2.15))
    z += 2.65
merged_boxes("Sillería espadaña", esp_blocks, PIEDRA_OSC)

# Rocas del acantilado, montículos de hierba, losas del camino
rocks = []
for i in range(len(poly)):
    x0, y0 = poly[i]; x1, y1 = poly[(i + 1) % len(poly)]
    for t in (0.18, 0.5, 0.82):
        mx, my = x0+(x1-x0)*t, y0+(y1-y0)*t
        d = math.hypot(mx, my) or 1
        rocks.append(((mx-mx/d*rng.uniform(0.5, 2.5),
                       my-my/d*rng.uniform(0.5, 2.5),
                       rng.uniform(3.9, 5.6)),
                      (rng.uniform(3.2, 6.0), rng.uniform(2.6, 4.6),
                       rng.uniform(1.8, 3.1)),
                      (rng.uniform(-18, 18), rng.uniform(-18, 18),
                       rng.uniform(0, 180))))
merged_ellipsoids("Rocas del promontorio", rocks, PIEDRA_OSC, seg=8, rings=5)
mounds = []
tries = 0
while len(mounds) < 46 and tries < 400:
    tries += 1
    mx, my = rng.uniform(-80, 78), rng.uniform(-48, 48)
    if -60 < mx < 56 and abs(my) < 35:      # edificio y escalinata
        continue
    if mx > 50 and abs(my) < 11:            # camino
        continue
    if (mx/76.0)**2 + (my/45.0)**2 > 0.80:  # fuera de la meseta
        continue
    mounds.append(((mx, my, GROUND-0.05),
                   (rng.uniform(2.6, 5.2), rng.uniform(2.2, 4.2),
                    rng.uniform(0.5, 0.9)), (0, 0, rng.uniform(0, 180))))
merged_ellipsoids("Montículos de hierba", mounds, HIERBA, seg=9, rings=5)
slabs = []
x = 55.0
while x < 81:
    for yy in (-3.9, 3.9):
        slabs.append(((x+rng.uniform(-0.4, 0.4), yy+rng.uniform(-0.3, 0.3),
                       GROUND+0.95), (5.6, 6.6, 0.55),
                      (0, 0, rng.uniform(-2.5, 2.5))))
    x += 6.4
merged_rot_boxes("Losas del camino", slabs, CAMINO)

# Mesa de picnic y banco (se ven en las fotos del entorno)
picnic = []
px, py = 14.0, 43.0
ca, sa = math.cos(math.radians(12)), math.sin(math.radians(12))
def prot(dx, dy, z, size):
    picnic.append(((px+dx*ca-dy*sa, py+dx*sa+dy*ca, z), size, (0, 0, 12)))
for dy in (-3.4, 0, 3.4):
    prot(0, dy, GROUND+4.6, (13.0, 2.9, 0.7))
for dy in (-6.4, 6.4):
    prot(0, dy, GROUND+2.7, (13.0, 2.6, 0.7))
for dx in (-4.6, 4.6):
    for dy in (-5.6, 5.6):
        prot(dx, dy, GROUND+1.9, (0.9, 0.9, 3.8))
    prot(dx, 0, GROUND+3.9, (0.8, 12.4, 0.8))
merged_rot_boxes("Mesa de picnic", picnic, MADERA)
bench = [((62.0, -34.0, GROUND+2.6), (11.0, 3.0, 0.7), (0, 0, -24)),
         ((58.4, -32.4, GROUND+1.3), (0.9, 2.8, 2.6), (0, 0, -24)),
         ((65.6, -35.6, GROUND+1.3), (0.9, 2.8, 2.6), (0, 0, -24))]
merged_rot_boxes("Banco", bench, MADERA)


# Ápice del hastial bajo la espadaña (sin hueco negro) y estrella del óculo
add_prism("Ápice hastial", [(-7.5, RIDGE-3.0), (7.5, RIDGE-3.0), (0, RIDGE+4.6)],
          "x", NX1-2.0, NX1+0.7, PIEDRA)
star = []
for k in range(16):
    a = math.radians(90 + 22.5*k)
    rr = 6.9 if k % 2 == 0 else 5.1
    star.append((rr*math.cos(a), OC_Z + rr*math.sin(a)))
star_obj = add_prism("Estrella óculo", star, "x", NX1-0.3, NX1+0.62, PIEDRA_OSC)
cutter = add_cylinder("corte estrella", (NX1, 0, OC_Z), 3.7, 6, (0, 90, 0),
                      None, part=False)
apply_bool(star_obj, cutter)

# ------------------------------------------------------------------ aplicar transformaciones
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.object.select_all(action="DESELECT")
print(f"Piezas: {len(PARTS)} objetos")

# guardar .blend editable (antes de unir)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT_BLEND))
print("Blend guardado:", OUT_BLEND)

# ================================================================ RENDERS
scene.render.engine = "CYCLES"   # CPU: Workbench/Eevee piden libEGL (ausente)
scene.cycles.device = "CPU"
scene.cycles.samples = 32
scene.cycles.use_denoising = True
bpy.ops.object.light_add(type="SUN", location=(140, -90, 220),
                         rotation=(math.radians(52), math.radians(18),
                                   math.radians(-38)))
sun = bpy.context.object
sun.data.energy = 3.2
sun.data.angle = math.radians(4)
scene.render.resolution_x = 1200
scene.render.resolution_y = 850
scene.render.film_transparent = False
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.88, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.55

cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 46
cam_data.clip_end = 1200
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

def render(name, location, target=(0, 0, 42)):
    cam.location = location
    direction = Vector(target) - Vector(location)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(RENDER_DIR / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("Render:", name)

if os.environ.get("ERMITA_SKIP_RENDER") != "1":
    views = os.environ.get("ERMITA_VIEWS", "01,02,03,04,05").split(",")
    if "01" in views: render("01-frontal-tres-cuartos", (185, 140, 115))
    if "02" in views: render("02-frontal", (250, 0, 66))
    if "03" in views: render("03-lateral", (-10, 255, 76))
    if "04" in views: render("04-trasera", (-185, -140, 115))
    if "05" in views: render("05-detalle-fachada", (165, 105, 52), target=(18, 0, 40))

# ================================================================ EXPORTAR PIEZAS
# La unión booleana secuencial de Blender se rompe con contactos
# coplanares y detalles solapados; se exportan las piezas y la unión
# final a un único sólido la hace unir_stl.py (motor manifold).
PARTS_STL = HOME / "workspace/ermita-mundaka-3d/partes-v3.stl"
bpy.ops.object.select_all(action="DESELECT")
for o in PARTS:
    if o.name in bpy.data.objects:
        o.select_set(True)
bpy.ops.wm.stl_export(filepath=str(PARTS_STL), export_selected_objects=True,
                      global_scale=1.0, use_scene_unit=False,
                      forward_axis="Y", up_axis="Z", apply_modifiers=True)
print("Piezas exportadas:", PARTS_STL, os.path.getsize(PARTS_STL), "bytes")
print("BLENDER_V3_OK")
