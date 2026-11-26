#!/usr/bin/env python3
"""Extract a figure by a human/agent-verified PDF-coordinate rectangle.

Use after visually inspecting a page. Never claim that an auto-detected crop is correct.
"""
import argparse
from pathlib import Path
import fitz


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pdf', type=Path, required=True)
    p.add_argument('--page', type=int, required=True, help='1-based page number')
    p.add_argument('--clip', type=float, nargs=4, required=True, metavar=('X0','Y0','X1','Y1'),
                   help='PDF points in PyMuPDF coordinate space')
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--scale', type=float, default=2.5)
    args = p.parse_args()
    with fitz.open(args.pdf) as doc:
        if not (1 <= args.page <= len(doc)):
            p.error('Invalid page number')
        page = doc[args.page-1]
        rect = fitz.Rect(*args.clip)
        if rect.is_empty or rect.is_infinite or args.scale <= 0:
            p.error('Invalid clip rectangle or scale')
        if not page.rect.contains(rect):
            p.error(f'Clip exceeds page bounds {page.rect}')
        pix = page.get_pixmap(matrix=fitz.Matrix(args.scale, args.scale),
                              clip=rect, alpha=False)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        pix.save(args.output)
        print(f'Extracted p.{args.page}, PDF clip {args.clip} -> {args.output} ({pix.width}x{pix.height})')
        print('Visually inspect the image and confirm figure number, scope, caption and source before finalizing metadata.')


if __name__ == '__main__':
    main()
