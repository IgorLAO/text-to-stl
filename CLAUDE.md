# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Goal

Build an agent that receives a text description of a mechanical part with dimensions and automatically generates a `.stl` file. See `objetivo.prd` for the full spec.

## Architecture

```
Text → Parser → JSON → CAD Engine → STL
```

- **Parser** (`src/parser.py`): Regex-based. Converts free-text with dimensions into `{width, depth, height, hole_diameter?}` (all mm). Supports Portuguese and English keywords and `WxDxH` / `W por D por H` / `W by D by H` formats.
- **CAD Engine** (`src/cad_engine.py`): Pure numpy triangle mesh generator — no external CAD lib. `make_solid(dims)` dispatches to `_box()` (12 triangles) or `_box_with_hole()`. Winding follows right-hand rule (outward normals) throughout.
- **Exporter** (`src/exporter.py`): Wraps `numpy-stl` to write binary STL from a list of `(3,3)` numpy arrays.

## Dimension Rules

- Default unit: **mm**
- `"100x50"` = width × depth (X × Y)
- `"altura"` / height = Z axis
- Ambiguous text is a known limitation for MVP

## Commands

```bash
# Install dependencies
python3 -m pip install -r requirements.txt

# Generate STL
python3 agent.py "caixa 100x50x30"
python3 agent.py "caixa 100x50x30 com furo de 20mm" --out minha_peca.stl
python3 agent.py           # interactive prompt

# Run all tests
python3 -m pytest tests/ -v

# Run a single test
python3 -m pytest tests/test_parser.py::test_wxdxh_format -v
```

## Key Implementation Details

**Box with hole** (`_box_with_hole` in `cad_engine.py`): The cylindrical through-hole is centred on the face. Top/bottom annular faces are triangulated by projecting `n_seg=64` rays from the face centre to the rectangle boundary, fan-triangulating each wedge, with special handling for rectangle corners that fall within a segment's angular range. Cylinder wall uses inward-radial outward normals. Hole must be smaller than `min(w,d)/2`.

**Parser precedence**: The `WxDxH` regex is tried first; keyword patterns only fill dimensions not already set. `_kw()` short-circuits on first keyword match per axis.

**Triangle data contract**: Each triangle is `np.ndarray` shape `(3, 3)`. The exporter writes `m.vectors[i] = tri` directly — normals are recomputed by `numpy-stl`.

## STL File Reference

`stl-files/` contains reference binary STLs (3D Warehouse / Thingiverse) to validate that generated output is parseable by standard tools (`numpy-stl`, MakerBot, PrusaSlicer).

## Success Criteria

- Generated STL is geometrically valid (no NaNs, correct bounds, watertight)
- End-to-end generation completes in < 5 seconds
