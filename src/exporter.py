"""
Write a list of triangles to a binary STL file using numpy-stl.
"""

import numpy as np
from stl import mesh


def save(triangles: list, path: str) -> None:
    """
    triangles: list of np.ndarray, each shape (3, 3) — [[x1,y1,z1], …]
    path:      output file path (e.g. 'output.stl')
    """
    m = mesh.Mesh(np.zeros(len(triangles), dtype=mesh.Mesh.dtype))
    for i, tri in enumerate(triangles):
        m.vectors[i] = tri
    m.save(path)
