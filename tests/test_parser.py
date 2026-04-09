import pytest
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.parser import parse


def test_wxdxh_format():
    d = parse("caixa 100x50x30")
    assert d == {'width': 100, 'depth': 50, 'height': 30}

def test_wxdxh_mm_suffix():
    d = parse("100mm x 50mm x 30mm")
    assert d == {'width': 100, 'depth': 50, 'height': 30}

def test_float_dimensions():
    d = parse("12.5x6.25x3.0")
    assert d['width'] == 12.5
    assert d['depth'] == 6.25
    assert d['height'] == 3.0

def test_por_separator():
    d = parse("100 por 50 por 30")
    assert d == {'width': 100, 'depth': 50, 'height': 30}

def test_by_separator():
    d = parse("box 100 by 50 by 30")
    assert d == {'width': 100, 'depth': 50, 'height': 30}

def test_keyword_pt():
    d = parse("largura 100 profundidade 50 altura 30")
    assert d['width'] == 100
    assert d['depth'] == 50
    assert d['height'] == 30

def test_keyword_en():
    d = parse("width 80 depth 40 height 20")
    assert d['width'] == 80
    assert d['depth'] == 40
    assert d['height'] == 20

def test_hole_furo():
    d = parse("caixa 100x50x30 com furo de 20mm")
    assert d['hole_diameter'] == 20

def test_hole_diametro():
    d = parse("100x50x30 furo diâmetro 15")
    assert d['hole_diameter'] == 15

def test_hole_en():
    d = parse("box 100x50x30 hole diameter 20")
    assert d['hole_diameter'] == 20

def test_hole_en_short():
    d = parse("box 100x50x30 hole 20mm")
    assert d['hole_diameter'] == 20

def test_missing_dims_raises():
    with pytest.raises(ValueError, match="missing"):
        parse("uma peça bem bonita")

def test_missing_height_raises():
    with pytest.raises(ValueError):
        parse("100x50")
