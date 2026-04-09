"""
Parse free-text descriptions of mechanical parts into structured dimension dicts.

Returned dict keys (all values in mm):
  width        - X axis (required)
  depth        - Y axis (required)
  height       - Z axis (required)
  hole_diameter - diameter of through-hole along Z (optional)
"""

import re


def parse(text: str) -> dict:
    dims = {}

    # --- Dimensions ---

    # "WxDxH" or "W por D por H" or "W by D by H" (with optional mm suffix)
    sep = r'\s*(?:[xX×]|por|by)\s*'
    num = r'(\d+(?:\.\d+)?)(?:\s*mm)?'
    m = re.search(num + sep + num + sep + num, text, re.IGNORECASE)
    if m:
        dims['width'] = float(m.group(1))
        dims['depth'] = float(m.group(2))
        dims['height'] = float(m.group(3))

    # Keyword dimensions (Portuguese + English), e.g. "largura 100mm"
    _kw(dims, 'width',  text, [r'largura', r'width',  r'comprimento'])
    _kw(dims, 'depth',  text, [r'profundidade', r'depth',  r'largura(?!.*largura)'])
    _kw(dims, 'height', text, [r'altura', r'height', r'espessura'])

    # --- Hole ---

    # "furo de 20mm", "furo diâmetro 20", "hole diameter 20", "hole 20mm"
    for pat in [
        r'furo\s+(?:de\s+)?(?:di[aâ]metro\s+)?(\d+(?:\.\d+)?)(?:\s*mm)?',
        r'furo\s+(?:di[aâ]metro\s+)(\d+(?:\.\d+)?)(?:\s*mm)?',
        r'hole\s+(?:diameter\s+)?(\d+(?:\.\d+)?)(?:\s*mm)?',
        r'di[aâ]metro\s+(?:do\s+furo\s+)?(\d+(?:\.\d+)?)(?:\s*mm)?',
    ]:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            dims['hole_diameter'] = float(m.group(1))
            break

    # --- Validate ---
    missing = [k for k in ('width', 'depth', 'height') if k not in dims]
    if missing:
        raise ValueError(
            f"Cannot parse dimensions: missing {missing}.\n"
            f"  Input: {text!r}\n"
            f"  Tip: use formats like '100x50x30' or 'largura 100 profundidade 50 altura 30'"
        )

    return dims


def _kw(dims: dict, key: str, text: str, patterns: list):
    """Extract a single dimension by keyword if not already set."""
    if key in dims:
        return
    for pat in patterns:
        m = re.search(pat + r'\s+(\d+(?:\.\d+)?)(?:\s*mm)?', text, re.IGNORECASE)
        if m:
            dims[key] = float(m.group(1))
            return
