"""
Generate triangle meshes from parsed dimension dicts.

Each triangle is a numpy array of shape (3, 3): [[x1,y1,z1],[x2,y2,z2],[x3,y3,z3]].
Winding order follows the right-hand rule (outward normals).

Pipeline: parse dict → make_solid() → list[np.ndarray]
"""

import math
import numpy as np


def make_solid(dims: dict) -> list:
    """Entry point. Returns a list of triangles for the described solid."""
    w, d, h = dims['width'], dims['depth'], dims['height']

    if 'hole_diameter' in dims:
        r = dims['hole_diameter'] / 2
        max_r = min(w, d) / 2
        if r >= max_r:
            raise ValueError(
                f"Hole diameter {dims['hole_diameter']} mm too large for "
                f"{w}×{d} mm face (max {max_r * 2 - 1e-6:.2f} mm)."
            )
        return _box_with_hole(w, d, h, r)

    return _box(w, d, h)


# ---------------------------------------------------------------------------
# Primitives
# ---------------------------------------------------------------------------

def _tri(a, b, c) -> np.ndarray:
    return np.array([a, b, c], dtype=float)


def _box(w: float, d: float, h: float) -> list:
    """Solid box with origin at (0,0,0). 12 triangles, outward normals."""
    tris = []

    # Bottom (-Z)
    tris += [_tri([0,0,0], [w,d,0], [w,0,0]),
             _tri([0,0,0], [0,d,0], [w,d,0])]
    # Top (+Z)
    tris += [_tri([0,0,h], [w,0,h], [w,d,h]),
             _tri([0,0,h], [w,d,h], [0,d,h])]
    # Front (-Y)
    tris += [_tri([0,0,0], [w,0,0], [w,0,h]),
             _tri([0,0,0], [w,0,h], [0,0,h])]
    # Back (+Y)
    tris += [_tri([0,d,0], [0,d,h], [w,d,h]),
             _tri([0,d,0], [w,d,h], [w,d,0])]
    # Left (-X)
    tris += [_tri([0,0,0], [0,0,h], [0,d,h]),
             _tri([0,0,0], [0,d,h], [0,d,0])]
    # Right (+X)
    tris += [_tri([w,0,0], [w,d,0], [w,d,h]),
             _tri([w,0,0], [w,d,h], [w,0,h])]

    return tris


def _box_with_hole(w: float, d: float, h: float, r: float, n_seg: int = 64) -> list:
    """
    Box with a vertical cylindrical through-hole of radius r centred on the face.
    The hole axis is parallel to Z.
    """
    cx, cy = w / 2, d / 2

    # Circle sample points
    angles = [2 * math.pi * i / n_seg for i in range(n_seg)]
    inner = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in angles]

    # Outer boundary: project each ray from centre to rectangle edge
    outer = [_ray_rect_hit(cx, cy, a, w, d) for a in angles]

    # Rectangle corners and their angles from the centre
    rect_corners = [(w, 0), (w, d), (0, d), (0, 0)]
    corner_angles = [_norm(math.atan2(ry - cy, rx - cx)) for rx, ry in rect_corners]

    # 2-D annular triangulation (CCW → +Z outward normal)
    ann = _annular_face(inner, outer, angles, rect_corners, corner_angles, n_seg)

    tris = []

    # Bottom (z=0, outward normal −Z): flip winding b↔c
    for a2, b2, c2 in ann:
        tris.append(_tri([a2[0], a2[1], 0], [c2[0], c2[1], 0], [b2[0], b2[1], 0]))

    # Top (z=h, outward normal +Z): keep winding
    for a2, b2, c2 in ann:
        tris.append(_tri([a2[0], a2[1], h], [b2[0], b2[1], h], [c2[0], c2[1], h]))

    # Outer side walls (same as plain box)
    tris += [
        # Front (-Y)
        _tri([0,0,0], [w,0,0], [w,0,h]), _tri([0,0,0], [w,0,h], [0,0,h]),
        # Back (+Y)
        _tri([0,d,0], [0,d,h], [w,d,h]), _tri([0,d,0], [w,d,h], [w,d,0]),
        # Left (-X)
        _tri([0,0,0], [0,0,h], [0,d,h]), _tri([0,0,0], [0,d,h], [0,d,0]),
        # Right (+X)
        _tri([w,0,0], [w,d,0], [w,d,h]), _tri([w,0,0], [w,d,h], [w,0,h]),
    ]

    # Inner cylinder wall (outward normal points toward hole centre)
    for i in range(n_seg):
        i1 = (i + 1) % n_seg
        p0 = [inner[i][0],  inner[i][1],  0]
        p1 = [inner[i1][0], inner[i1][1], 0]
        p2 = [inner[i1][0], inner[i1][1], h]
        p3 = [inner[i][0],  inner[i][1],  h]
        # Winding verified to give inward-radial outward normal
        tris += [_tri(p0, p3, p2), _tri(p0, p2, p1)]

    return tris


# ---------------------------------------------------------------------------
# Annular face triangulation
# ---------------------------------------------------------------------------

def _annular_face(inner, outer, angles, rect_corners, corner_angles, n_seg) -> list:
    """
    Triangulate the planar annular region between inner circle and outer rectangle.

    Returns list of (a, b, c) 2-D point tuples, CCW winding (→ +Z outward normal).
    """
    tris = []

    for i in range(n_seg):
        i1 = (i + 1) % n_seg
        a_i  = angles[i]
        a_i1 = angles[i1] if i < n_seg - 1 else 2 * math.pi

        pi  = inner[i]
        pi1 = inner[i1]
        oi  = outer[i]
        oi1 = outer[i1]

        # Find rectangle corners whose angle from centre falls in (a_i, a_i1)
        corners_in = [
            (_norm(ca - a_i), rect_corners[j])
            for j, ca in enumerate(corner_angles)
            if _angle_between(ca, a_i, a_i1)
        ]
        corners_in.sort(key=lambda x: x[0])   # CCW order within segment

        # CCW polygon for this wedge: [pi, oi, corners..., oi1, pi1]
        # Fan-triangulate from pi over the rest.
        rest = [oi] + [c for _, c in corners_in] + [oi1, pi1]
        for j in range(len(rest) - 1):
            tris.append((pi, rest[j], rest[j + 1]))

    return tris


# ---------------------------------------------------------------------------
# Geometry helpers
# ---------------------------------------------------------------------------

def _norm(a: float) -> float:
    """Normalise angle to [0, 2π)."""
    return a % (2 * math.pi)


def _angle_between(ca: float, a_start: float, a_end: float) -> bool:
    """Is angle ca strictly inside the CCW arc from a_start to a_end?"""
    ca      = _norm(ca)
    a_start = _norm(a_start)
    a_end   = _norm(a_end)
    if a_start < a_end:
        return a_start < ca < a_end
    # Arc wraps around 0
    return ca > a_start or ca < a_end


def _ray_rect_hit(cx: float, cy: float, angle: float,
                  w: float, d: float) -> tuple:
    """
    Intersection of a ray from (cx, cy) at direction angle with the
    axis-aligned rectangle [0, w] × [0, d]. Returns (x, y).
    """
    cos_a, sin_a = math.cos(angle), math.sin(angle)
    eps = 1e-10
    t_best = float('inf')

    def _try(t, coord, lo, hi):
        nonlocal t_best
        if t > eps and lo - eps <= coord <= hi + eps:
            if t < t_best:
                t_best = t

    if cos_a >  eps: _try((w - cx) / cos_a, cy + ((w - cx) / cos_a) * sin_a, 0, d)
    if cos_a < -eps: _try(-cx / cos_a,       cy + (-cx / cos_a) * sin_a,       0, d)
    if sin_a >  eps: _try((d - cy) / sin_a, cx + ((d - cy) / sin_a) * cos_a, 0, w)
    if sin_a < -eps: _try(-cy / sin_a,       cx + (-cy / sin_a) * cos_a,       0, w)

    return (cx + t_best * cos_a, cy + t_best * sin_a)
