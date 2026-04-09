#!/usr/bin/env python3
"""
Text-to-STL agent.

Usage:
    python agent.py "caixa 100x50x30"
    python agent.py "caixa 100x50x30 com furo de 20mm"
    python agent.py                   # prompts for input
    python agent.py --out minha_peca.stl "100x50x30"
"""

import sys
import time
import argparse

from src.parser import parse
from src.cad_engine import make_solid
from src.exporter import save


def main():
    ap = argparse.ArgumentParser(description="Generate STL from a text description.")
    ap.add_argument('description', nargs='*', help="Part description (quoted or multiple words)")
    ap.add_argument('--out', default='output.stl', metavar='FILE', help="Output STL path")
    args = ap.parse_args()

    text = ' '.join(args.description).strip()
    if not text:
        text = input("Descreva a peça (ex: caixa 100x50x30 com furo de 20mm): ").strip()

    t0 = time.time()

    try:
        dims = parse(text)
    except ValueError as e:
        print(f"[parser error] {e}", file=sys.stderr)
        sys.exit(1)

    try:
        triangles = make_solid(dims)
    except ValueError as e:
        print(f"[cad error] {e}", file=sys.stderr)
        sys.exit(1)

    save(triangles, args.out)

    elapsed = time.time() - t0
    print(f"STL gerado: {args.out}  ({len(triangles)} triângulos, {elapsed:.2f}s)")
    print(f"Dimensões : {dims}")


if __name__ == '__main__':
    main()
