#!/usr/bin/env python3
"""
Pure Heart Fund video - step 2 of 2: animate the pieces and encode.

    python3 02_render_video.py                      # full 36 s video
    python3 02_render_video.py --stills             # one PNG per scene, no encoding
    python3 02_render_video.py --scene s3_how       # re-encode a single scene

Output: Pure_Heart_Fund_Dangkor_2027.mp4  (1080 x 1920, 30 fps, silent)

HOW IT WORKS
Each scene is a flat brand-coloured background with elements faded in on top,
rising 26 px as they appear. Scenes are encoded one file each with identical
settings, then joined with ffmpeg's concat demuxer using -c copy, so nothing
is re-compressed twice. The first 0.4 s of a scene cross-fades its background
from the previous scene's colour, which is what makes the cuts feel soft.

EDITING GUIDE - everything you would normally want to change is in SCENES:
    dur        seconds the scene lasts
    bg         background colour
    items      (element, width_px, x, y, fade_start_seconds, 'plain'|'round')
               'round' masks the element with rounded corners - used for the
               photos and the navy text cards.
    cards      (x, y, w, h, colour) white rounded panels drawn behind items
Elements are scaled by WIDTH; the height follows the original proportions.
The canvas is 1080 x 1920, so x = (1080 - width) / 2 centres something.

The QR code is deliberately resized with INTER_NEAREST and never moved or
zoomed once visible: it keeps the module edges hard so the code still scans
after H.264 compression. Do not add motion to it.

No fonts are needed - all text comes from the poster image.
"""
import os, sys, argparse, subprocess
import cv2, numpy as np

W, H, FPS = 1080, 1920, 30
EL_DIR = 'elements'
OUTPUT = 'Pure_Heart_Fund_Dangkor_2027.mp4'
SCENE_DIR = 'scenes'

# brand colours, BGR
RED, CREAM, NAVY, WHITE = (63, 37, 217), (214, 243, 255), (99, 42, 31), (255, 255, 255)

SCENES = [
    dict(name='s1_title', dur=4.0, bg=RED,
         items=[('logo',      330, 375,  450, 0.15, 'plain'),
                ('title_kh',  960,  60, 1000, 0.55, 'plain'),
                ('title_en',  600, 240, 1200, 0.95, 'plain')],
         rule=dict(y=1370, w=280, color=CREAM, t=1.3)),

    dict(name='s2_need', dur=5.0, bg=CREAM,
         items=[('photo1',     1000,  40,  560, 0.15, 'round'),
                ('photo2',     1000,  40,  830, 0.45, 'round'),
                ('help195_kh', 1000,  40, 1190, 0.90, 'plain'),
                ('help195_en',  820, 130, 1300, 1.15, 'plain')]),

    dict(name='s3_how', dur=6.0, bg=CREAM,
         cards=[(40, 330, 1000, 1330, WHITE)],
         items=[('qr',        480, 300,  400, 0.20, 'plain'),
                ('scan_kh',   330, 375,  920, 0.60, 'plain'),
                ('scan_en',   265, 408, 1005, 0.75, 'plain'),
                ('scan_khqr', 360, 360, 1070, 0.90, 'plain'),
                ('b1',        900,  90, 1170, 1.15, 'plain'),
                ('b2',        900,  90, 1340, 1.45, 'plain')]),

    dict(name='s4_deadline', dur=3.5, bg=CREAM,
         cards=[(40, 780, 1000, 470, WHITE)],
         items=[('b3', 940, 70, 850, 0.20, 'plain')]),

    dict(name='s5_day', dur=5.0, bg=CREAM,
         items=[('givingday',    1010, 35,  640, 0.15, 'plain'),
                ('participants',  960, 60, 1000, 0.55, 'round')]),

    dict(name='s6_join', dur=5.0, bg=CREAM,
         items=[('join8am', 980, 50,  560, 0.15, 'round'),
                ('tellhr',  980, 50, 1080, 0.55, 'round')]),

    dict(name='s7_volunteer', dur=3.5, bg=CREAM,
         items=[('voluntary',  960, 60,  660, 0.15, 'round'),
                ('contact',   1010, 35,  990, 0.45, 'plain')]),

    dict(name='s8_close', dur=4.0, bg=CREAM,
         band=dict(y=1000, color=RED, t=0.5),
         items=[('anyamount', 960,  60,  520, 0.15, 'plain'),
                ('logo',      330, 375, 1180, 0.95, 'plain'),
                ('title_en',  520, 280, 1620, 1.20, 'plain')]),
]

RISE_PX   = 26      # how far an element drifts up as it fades in
FADE_SEC  = 0.55    # how long one element takes to appear
BGFADE_SEC= 0.40    # background cross-fade at the start of a scene

_cache = {}
def element(name):
    if name not in _cache:
        img = cv2.imread(os.path.join(EL_DIR, f'{name}.png'))
        if img is None:
            sys.exit(f'missing {EL_DIR}/{name}.png - run 01_extract_elements.py first')
        _cache[name] = img
    return _cache[name]

def scaled(name, width):
    src = element(name)
    height = max(1, round(src.shape[0] * width / src.shape[1]))
    if name == 'qr':                 interp = cv2.INTER_NEAREST   # keep modules crisp
    elif width < src.shape[1]:       interp = cv2.INTER_AREA
    else:                            interp = cv2.INTER_CUBIC
    return cv2.resize(src, (width, height), interpolation=interp)

def rounded_mask(h, w, r):
    m = np.zeros((h, w), np.uint8)
    cv2.rectangle(m, (r, 0), (w - r, h), 255, -1)
    cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
        cv2.circle(m, (cx, cy), r, 255, -1)
    return cv2.GaussianBlur(m, (0, 0), 1.1)        # soften the corner stair-stepping

def blit(canvas, img, x, y, alpha=1.0, mask=None):
    h, w = img.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return
    sub = img[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    dst = canvas[y0:y1, x0:x1].astype(np.float32)
    a = np.full(sub.shape[:2], alpha, np.float32)
    if mask is not None:
        a = a * (mask[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32) / 255.0)
    a = a[..., None]
    canvas[y0:y1, x0:x1] = np.clip(dst * (1 - a) + sub * a, 0, 255).astype(np.uint8)

def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)

def frames_of(scene, prev_bg, only=None):
    n = int(round(scene['dur'] * FPS))
    bg, pbg = np.array(scene['bg'], np.float32), np.array(prev_bg, np.float32)
    prepared = []
    for (name, width, x, y, start, kind) in scene['items']:
        img = scaled(name, width)
        mask = rounded_mask(img.shape[0], width, 24) if kind == 'round' else None
        prepared.append((img, x, y, start, mask))

    for i in ([only] if only is not None else range(n)):
        t = i / FPS
        base = pbg * (1 - ease(t / BGFADE_SEC)) + bg * ease(t / BGFADE_SEC)
        canvas = np.empty((H, W, 3), np.uint8)
        canvas[:] = base.astype(np.uint8)

        if scene.get('band'):
            b = scene['band']
            a = ease((t - b['t']) / 0.6)
            if a > 0:
                blit(canvas, np.full((H - b['y'], W, 3), b['color'], np.uint8),
                     0, b['y'] + int((1 - a) * 60), a)

        for (x, y, w, h, colour) in scene.get('cards', []):
            a = ease((t - 0.08) / 0.5)
            blit(canvas, np.full((h, w, 3), colour, np.uint8), x, y, a, rounded_mask(h, w, 36))

        if scene.get('rule'):
            r = scene['rule']
            a = ease((t - r['t']) / 0.5)
            if a > 0:
                blit(canvas, np.full((6, r['w'], 3), r['color'], np.uint8),
                     (W - r['w']) // 2, r['y'], a)

        for (img, x, y, start, mask) in prepared:
            a = ease((t - start) / FADE_SEC)
            if a <= 0:
                continue
            blit(canvas, img, x, y + int((1 - a) * RISE_PX), a, mask)

        yield canvas

def encode(scene, prev_bg):
    path = os.path.join(SCENE_DIR, f"{scene['name']}.mp4")
    tmp = path + '.tmp.mp4'                       # rename only on a clean exit,
    p = subprocess.Popen(                         # so a killed render leaves no
        ['ffmpeg', '-y', '-loglevel', 'error',    # short file that still plays
         '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
         '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast',
         '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp],
        stdin=subprocess.PIPE)
    for f in frames_of(scene, prev_bg):
        p.stdin.write(f.tobytes())
    p.stdin.close()
    if p.wait() != 0:
        sys.exit(f"ffmpeg failed on {scene['name']}")
    os.replace(tmp, path)
    return path

def prev_background(index):
    return CREAM if index == 0 else SCENES[index - 1]['bg']

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stills', action='store_true', help='write one PNG per scene and stop')
    ap.add_argument('--scene', help='re-encode only this scene, then rejoin')
    a = ap.parse_args()

    if a.stills:
        os.makedirs('stills', exist_ok=True)
        for i, sc in enumerate(SCENES):
            busiest = int(round((sc['dur'] - 0.2) * FPS))   # end of scene = most on screen
            frame = next(frames_of(sc, prev_background(i), only=busiest))
            cv2.imwrite(f"stills/{sc['name']}.png", frame)
            print('stills/' + sc['name'] + '.png')
        return

    os.makedirs(SCENE_DIR, exist_ok=True)
    for i, sc in enumerate(SCENES):
        if a.scene and sc['name'] != a.scene:
            if not os.path.exists(os.path.join(SCENE_DIR, f"{sc['name']}.mp4")):
                sys.exit(f"{sc['name']}.mp4 is missing - run without --scene once first")
            continue
        print(f"  {sc['name']:13s} {sc['dur']:4.1f}s")
        encode(sc, prev_background(i))

    with open('concat.txt', 'w') as fh:
        for sc in SCENES:
            fh.write(f"file '{SCENE_DIR}/{sc['name']}.mp4'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0',
                    '-i', 'concat.txt', '-c', 'copy', OUTPUT], check=True)
    print(f'\n{OUTPUT}  -  {sum(s["dur"] for s in SCENES):.1f}s, '
          f'{os.path.getsize(OUTPUT)/1e6:.2f} MB')

if __name__ == '__main__':
    main()
