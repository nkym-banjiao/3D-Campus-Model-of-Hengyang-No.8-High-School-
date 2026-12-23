"""Pure-Python V9 跑饭路线 trajectory (no bpy dependency; safe for standalone bundle9.py)."""
import math
import sys
from pathlib import Path

V82_SRC = Path(__file__).resolve().parents[2] / 'V8_2_建模工作稿' / '02_源工程'
if str(V82_SRC) not in sys.path:
    sys.path.insert(0, str(V82_SRC))

from path6 import at6

H = 0.75
A_OBL = (-11.92, 125.57)
B_OBL = (-8.058, 137.82 + 4.80)
OBL_W = math.dist(A_OBL, B_OBL)
OBL_DX = (B_OBL[0] - A_OBL[0]) / OBL_W
OBL_DY = (B_OBL[1] - A_OBL[1]) / OBL_W


def _unit(u):
    return 0.0 if u <= 0.0 else (1.0 if u >= 1.0 else u)


def _ramp(x, a, b):
    return _unit((x - a) / (b - a))


def _ease(x, a, b):
    u = _ramp(x, a, b)
    return u * u * (3.0 - 2.0 * u)


def uv9(x, y):
    return (
        (x - A_OBL[0]) * OBL_DX + (y - A_OBL[1]) * OBL_DY,
        -(x - A_OBL[0]) * OBL_DY + (y - A_OBL[1]) * OBL_DX,
    )


def lift9(x, y, t):
    if t < 41.7 or t > 68.27:
        return 0.0
    if t < 44.8:
        return H * _ramp(uv9(x, y)[1], 0.85, 2.52)
    if t <= 61.0:
        return H
    return H * _ramp(x, 4.0, -30.0)


def turn9(t):
    return -0.157 * min(_ease(t, 12.84, 13.484), _ease(t, 14.855, 14.34))


def run9(t):
    x, y, z = at6(t)
    return x, y + turn9(t), z + lift9(x, y, t)
