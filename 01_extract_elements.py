#!/usr/bin/env python3
"""
Pure Heart Fund video - step 1 of 2: cut the poster into pieces.

Instead of re-typing the Khmer (which risks transcription errors in the
subscripts and vowel marks), every block of text, both photos, the logo and
the KHQR code are cut straight out of the artwork. The video therefore shows
the poster's own pixels.

    python3 01_extract_elements.py poster.png

Writes ./elements/<name>.png and ./elements/meta.json.

The boxes below are in POSTER pixels and assume the 1588 x 2246 artwork.
If the poster is re-exported at another size, run with --scale, e.g. a
3176 x 4492 export (exactly 2x) needs:  --scale 2
If the LAYOUT changes, the boxes must be re-measured; the easiest way is
    python3 01_extract_elements.py poster.png --grid
which writes grid.png with a 100 px coordinate grid drawn over the poster.
"""
import sys, os, json, argparse
import cv2

REFERENCE_WIDTH = 1588          # the artwork these boxes were measured on
OUT = 'elements'

# name -> (x0, y0, x1, y1) in poster pixels
BOXES = {
    # --- red header band -------------------------------------------------
    'title_kh'    : (  50,   20, 1080,  192),   # អំណោយតូច ជំនួយធំ
    'title_en'    : (  60,  196,  900,  285),   # Small gift, big help
    'logo'        : (1270,   30, 1515,  290),   # Yorkmars / Pure Heart Fund
    # --- photographs (inner image only, red band and frame excluded) -----
    'photo1'      : ( 105,  355,  772,  512),
    'photo2'      : ( 832,  340, 1492,  492),
    # --- the ask ---------------------------------------------------------
    'help195_kh'  : (  70,  548,  985,  614),   # ជួយ 195 គ្រួសារ ...
    'help195_en'  : (  70,  614,  815,  658),   # Help 195 families ...
    # --- left white card: how to give ------------------------------------
    'qr'          : ( 104,  696,  396,  988),   # KHQR - keep square
    'scan_kh'     : ( 405,  770,  672,  832),   # ស្កេនដើម្បីបរិច្ចាគ
    'scan_en'     : ( 405,  832,  625,  876),   # Scan to give
    'scan_khqr'   : ( 405,  876,  730,  908),   # KHQR - CHHUN YEAK LAY
    'b1'          : ( 100,  995,  812, 1105),   # bullet 1: scan the QR code
    'b2'          : ( 100, 1138,  812, 1326),   # bullet 2: via department head
    'b3'          : ( 100, 1338,  812, 1572),   # bullet 3: closes 31 Dec 2026
    'anyamount'   : ( 100, 1600,  812, 1794),   # ចំនួនប៉ុន្មានក៏ជួយបានដែរ ...
    # --- right column ----------------------------------------------------
    'givingday'   : ( 835,  686, 1520,  878),   # yellow card, incl. rounded corners
    'participants': ( 865,  910, 1510, 1078),   # inside the navy card
    'join8am'     : ( 865, 1080, 1510, 1368),
    'tellhr'      : ( 865, 1375, 1510, 1538),
    'voluntary'   : ( 865, 1538, 1510, 1700),
    'contact'     : ( 835, 1758, 1520, 1966),   # white card, incl. rounded corners
}

# brand colours sampled from the poster, in BGR (OpenCV order)
PALETTE = {
    'red'   : ( 63,  37, 217),
    'cream' : (214, 243, 255),
    'navy'  : ( 99,  42,  31),
    'yellow': ( 77, 216, 255),
    'white' : (255, 255, 255),
}


def draw_grid(img, path='grid.png'):
    g = img.copy()
    h, w = g.shape[:2]
    for x in range(0, w, 100):
        cv2.line(g, (x, 0), (x, h), (0, 200, 255), 2)
        cv2.putText(g, str(x), (x + 4, 30), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 255), 2)
    for y in range(0, h, 100):
        cv2.line(g, (0, y), (w, y), (0, 200, 255), 2)
        cv2.putText(g, str(y), (4, y - 6), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 255), 2)
    cv2.imwrite(path, g)
    print(f'wrote {path} - open it to read off new box coordinates')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('poster', help='the high-resolution poster image')
    ap.add_argument('--scale', type=float, default=None,
                    help='multiply every box by this (default: poster width / %d)' % REFERENCE_WIDTH)
    ap.add_argument('--grid', action='store_true', help='only write grid.png and exit')
    a = ap.parse_args()

    img = cv2.imread(a.poster)
    if img is None:
        sys.exit(f'cannot read {a.poster}')
    h, w = img.shape[:2]
    print(f'poster: {w} x {h}')

    if a.grid:
        draw_grid(img)
        return

    k = a.scale if a.scale else w / REFERENCE_WIDTH
    if abs(k - 1.0) > 0.001:
        print(f'scaling boxes by {k:.4f}')

    os.makedirs(OUT, exist_ok=True)
    meta = {'palette': PALETTE, 'elements': {}}
    for name, (x0, y0, x1, y1) in BOXES.items():
        X0, Y0, X1, Y1 = (round(v * k) for v in (x0, y0, x1, y1))
        X0, Y0 = max(0, X0), max(0, Y0)
        X1, Y1 = min(w, X1), min(h, Y1)
        piece = img[Y0:Y1, X0:X1]
        if piece.size == 0:
            sys.exit(f'box for "{name}" falls outside the image - re-measure with --grid')
        cv2.imwrite(f'{OUT}/{name}.png', piece)
        meta['elements'][name] = {'box': [X0, Y0, X1, Y1],
                                  'size': [piece.shape[1], piece.shape[0]]}
        print(f'  {name:13s} {piece.shape[1]:4d} x {piece.shape[0]:4d}')

    json.dump(meta, open(f'{OUT}/meta.json', 'w'), indent=1)
    print(f'\n{len(BOXES)} elements written to ./{OUT}/')
    print('next:  python3 02_render_video.py')


if __name__ == '__main__':
    main()
