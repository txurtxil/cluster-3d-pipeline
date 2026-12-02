# -*- coding: utf-8 -*-
"""Parámetros compartidos del San Bartolomé. Unidades: milímetros; Z vertical."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator

SCALE = 1 / 72
L = 504.9
STERN, BOW = -L / 2, L / 2
XB = np.array([-85., 85.])
KEEL_CLEAN = 367.2
KEEL_HALF = KEEL_CLEAN / 2
FRAME_THICKNESS = 4.0
FALSE_KEEL_THICKNESS = 4.0
SLOT_WIDTH = 4.25
JOINT_HEIGHT = 12.0
HALF_JOINT = JOINT_HEIGHT / 2
MAIN_DECK_C7 = 88.5
DOWEL_X = np.array([(xa + xb) / 2 + dx
                    for xa, xb in ((STERN, XB[0]), (XB[0], XB[1]), (XB[1], BOW))
                    for dx in (-42., 42.)])
DOWEL_Z_OFFSET = 3.2

# C1…C13: 37,2 mm entre ejes; C7 = crujía y manga máxima.
STATIONS = np.arange(13, dtype=float) * 37.2 - 223.2
xs = np.array([STERN, *STATIONS, BOW])
bs = np.array([30., 38.3, 57.1, 57.1, 71.7, 71.7, 79.8, 79.8,
               76., 76., 65.3, 65.3, 40., 40., .8])
hs = np.array([142., 140., 128.3, 128.3, 112.1, 112.1, 95., 95.,
               93.8, 93.8, 101.7, 101.7, 105.4, 105.4, 108.])
BINT = PchipInterpolator(xs, bs)
HINT = PchipInterpolator(xs, hs)
# Arrufo medio para el forro: suaviza los escalones de castillos y alcázar.
# Las cintas siguen esta línea, no los quiebros locales de las barandillas.
ARRUFO = PchipInterpolator(
    np.array([STERN, -223.2, -148.8, -74.4, 0., 74.4, 148.8, 223.2, BOW]),
    np.array([142., 132., 113., 98., 95., 96., 101., 105.4, 108.])
)
T = np.array([0, .04, .10, .25, .45, .65, .82, 1.])
F = np.array([0, .30, .50, .76, .94, 1., .98, .86])
FINT = PchipInterpolator(T, F)

# Forro exterior: tracas que siguen el arrufo y tres cintas anchas.
# Los valores son posiciones normalizadas entre quilla y coronamiento;
# así las líneas se elevan hacia proa y popa como en las fotografías.
WALE_LEVELS = (0.43, 0.69, 0.88)
STRAKE_LEVELS = tuple(np.arange(.04, .96, .032))
WALE_HALF_HEIGHT = 1.75       # mm, incluye el bisel de la banda
WALE_PROJECTION = .72         # mm de relieve real, también presente en STL
STRAKE_GROOVE_WIDTH = .22     # mm a cada lado del eje de la junta
STRAKE_GROOVE_DEPTH = .24     # mm

assert len(STATIONS) == 13
assert np.allclose(np.diff(STATIONS), 37.2)
assert math.isclose(STATIONS[6], 0, abs_tol=1e-9)
assert math.isclose(2 * float(BINT(0)), 159.6, abs_tol=1e-9)

def breadth(x):
    return float(BINT(np.clip(x, STERN, BOW)))

def sheer(x):
    return float(HINT(np.clip(x, STERN, BOW)))

def smooth_sheer(x):
    return float(ARRUFO(np.clip(x, STERN, BOW)))

def deck_z(x):
    # En C7: 95,0 - 6,5 = 88,5 mm exactos.
    return sheer(x) - 6.5

def keel_z(x):
    # Quilla limpia recta entre ±183,6; roda/codaste se elevan suavemente.
    d = max(0., (abs(float(x)) - KEEL_HALF) / (L / 2 - KEEL_HALF))
    return 26.0 * d * d

def side_y(x, z, side=1, relief=True):
    """Superficie exterior con tracas y cintas de relieve imprimible."""
    H = sheer(x)
    base = keel_z(x)
    t = float(np.clip((z - base) / max(1e-9, H - base), 0, 1))
    relief_span = max(1., smooth_sheer(x) - base)
    s = (z - base) / relief_span
    b = breadth(x)
    y = b * float(FINT(t))
    if relief and b > 1:
        fac = min(1, b / 30)
        # Bandas de sección casi rectangular y bordes biselados, no tubos.
        in_wale = False
        for level in WALE_LEVELS:
            d = abs(s - level) * relief_span
            if d < WALE_HALF_HEIGHT:
                in_wale = True
                plateau = WALE_HALF_HEIGHT - .50
                rise = WALE_PROJECTION if d <= plateau else WALE_PROJECTION * (WALE_HALF_HEIGHT - d) / .50
                y += fac * rise
        # La manga histórica incluye el relieve: nunca se sobrepasa la sección maestra.
        y = min(y, b)
        # Juntas longitudinales reales. Las cintas interrumpen las tracas.
        if not in_wale:
            for level in STRAKE_LEVELS:
                d = abs(s - level) * relief_span
                if d < STRAKE_GROOVE_WIDTH:
                    y -= fac * STRAKE_GROOVE_DEPTH * (1 - d / STRAKE_GROOVE_WIDTH)
                    break
    return side * y


def inner_side_y(x, z, side=1):
    """Superficie interior única usada por forro y cuadernas; sin relieve exterior."""
    base = keel_z(x) + 3.2
    top = sheer(x) + 5.0
    t = float(np.clip((z - base) / (top - base), 0, 1))
    b = max(.35, breadth(x) - 3.2)
    return side * b * float(FINT(t))


assert math.isclose(deck_z(0), MAIN_DECK_C7, abs_tol=1e-9)
assert math.isclose(keel_z(-KEEL_HALF), 0, abs_tol=1e-9)
assert math.isclose(keel_z(KEEL_HALF), 0, abs_tol=1e-9)
