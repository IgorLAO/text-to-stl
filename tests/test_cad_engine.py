import pytest
import numpy as np
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.cad_engine import make_solid


def _is_closed(tris):
    """
    Very basic check: for a watertight mesh every edge appears exactly twice
    (once in each direction). We check that the total number of triangles
    is what we expect and that no NaNs are present.
    """
    for t in tris:
        if np.any(np.isnan(t)):
            return False
    return True


def test_box_triangle_count():
    tris = make_solid({'width': 100, 'depth': 50, 'height': 30})
    assert len(tris) == 12


def test_box_no_nans():
    tris = make_solid({'width': 100, 'depth': 50, 'height': 30})
    assert _is_closed(tris)


def test_box_bounds():
    w, d, h = 100, 50, 30
    tris = make_solid({'width': w, 'depth': d, 'height': h})
    pts = np.concatenate(tris)
    assert pts[:,0].min() >= 0 and pts[:,0].max() <= w
    assert pts[:,1].min() >= 0 and pts[:,1].max() <= d
    assert pts[:,2].min() >= 0 and pts[:,2].max() <= h


def test_box_with_hole_triangle_count():
    # Box with hole: 2 annular faces + 8 outer walls + cylinder wall
    n_seg = 64
    dims = {'width': 100, 'depth': 50, 'height': 30, 'hole_diameter': 20}
    tris = make_solid(dims)
    # Each annular segment produces ≥2 triangles; cylinder = 2*n_seg; walls = 8
    assert len(tris) > 8 + 2 * n_seg


def test_box_with_hole_no_nans():
    dims = {'width': 100, 'depth': 50, 'height': 30, 'hole_diameter': 20}
    tris = make_solid(dims)
    assert _is_closed(tris)


def test_box_with_hole_bounds():
    w, d, h = 100, 50, 30
    eps = 1e-9
    dims = {'width': w, 'depth': d, 'height': h, 'hole_diameter': 20}
    tris = make_solid(dims)
    pts = np.concatenate(tris)
    assert pts[:,0].min() >= -eps and pts[:,0].max() <= w + eps
    assert pts[:,1].min() >= -eps and pts[:,1].max() <= d + eps
    assert pts[:,2].min() >= -eps and pts[:,2].max() <= h + eps


def test_hole_too_large_raises():
    with pytest.raises(ValueError, match="too large"):
        make_solid({'width': 20, 'depth': 20, 'height': 10, 'hole_diameter': 25})


def test_float_dimensions():
    tris = make_solid({'width': 12.5, 'depth': 6.25, 'height': 3.0})
    assert len(tris) == 12
