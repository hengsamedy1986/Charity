# Pure Heart Fund — campaign video builder

Turns the "អំណោយតូច ជំនួយធំ / Small gift, big help" poster into a 36-second
vertical video (1080 × 1920, 30 fps, silent) for Telegram and Facebook.

Re-running these two scripts on the same poster reproduces the delivered
`Pure_Heart_Fund_Dangkor_2027.mp4` byte for byte.

---

## Why it works this way

The video does **not** re-typeset the Khmer. Every line of text, both
photographs, the Yorkmars / Pure Heart Fund mark and the KHQR code are cut
straight out of the poster artwork and animated as images. That means:

* no risk of a wrong subscript, vowel mark or `ៈ` creeping into the Khmer;
* the video always matches the printed poster exactly;
* no fonts need to be installed to render it.

The cost is that **the box coordinates are tied to the poster layout**. Change
the wording or move a block on the poster and the boxes must be re-measured
(see "If the poster changes" below).

---

## Requirements

```
python3 -m pip install opencv-python numpy
```
plus **ffmpeg** on the PATH (`ffmpeg -version` should print something).

---

## Usage

Put the high-resolution poster next to the scripts as `poster.png`, then:

```bash
python3 01_extract_elements.py poster.png     # cuts 21 pieces into ./elements/
python3 02_render_video.py                    # encodes ./Pure_Heart_Fund_Dangkor_2027.mp4
```

Takes about 30 seconds on a normal laptop.

Useful extras:

| Command | What it does |
|---|---|
| `python3 02_render_video.py --stills` | One PNG per scene into `./stills/`. Fast — use this to check a layout change before spending a full render. |
| `python3 02_render_video.py --scene s3_how` | Re-encodes one scene only, then rejoins. |
| `python3 01_extract_elements.py poster.png --grid` | Writes `grid.png`, the poster with a 100 px coordinate grid over it, for reading off new box numbers. |

---

## The eight scenes

| # | Scene | Secs | Content |
|---|---|---|---|
| 1 | `s1_title` | 4.0 | Logo, អំណោយតូច ជំនួយធំ, *Small gift, big help* |
| 2 | `s2_need` | 5.0 | Both photographs, ជួយ 195 គ្រួសារ … |
| 3 | `s3_how` | 6.0 | KHQR, *Scan to give*, the two ways to donate |
| 4 | `s4_deadline` | 3.5 | Donations close 31 Dec 2026 |
| 5 | `s5_day` | 5.0 | Giving day Sun 17 Jan 2027, who is going |
| 6 | `s6_join` | 5.0 | Leaving at 8 AM, tell HR by 31 Dec |
| 7 | `s7_volunteer` | 3.5 | Voluntary, limited places, 098 404 050 |
| 8 | `s8_close` | 4.0 | ចំនួនប៉ុន្មានក៏ជួយបានដែរ …, closing logo |

---

## Making changes

Everything worth adjusting lives in the `SCENES` list at the top of
`02_render_video.py`.

* **Re-order or re-time** — change `dur`, or move a `dict(...)` up or down.
* **Move or resize something** — each item is
  `('element_name', width_px, x, y, fade_start_seconds, 'plain' | 'round')`.
  Elements are scaled by **width**; height follows automatically. The canvas is
  1080 wide, so `x = (1080 - width) / 2` centres a block.
  `'round'` masks the corners — used for the photos and the navy cards.
* **Cut the video shorter** — delete whole scenes from the list. Nothing else
  needs touching; the background cross-fades re-chain themselves.
* **Change the pace of the animation** — `RISE_PX`, `FADE_SEC`, `BGFADE_SEC`.

### Two things not to change

1. **The QR code.** It is resized with `INTER_NEAREST` and never moved or
   zoomed while visible. That is what keeps the module edges hard enough to
   survive H.264 compression and still scan off a phone screen. Adding motion
   or a smooth resize to it will quietly break scanning — and it will still
   *look* fine, so nobody notices until donations stop arriving.
2. **The poster resolution.** The boxes assume the 1588 × 2246 artwork. A
   smaller export (for example a 733 px wide screenshot) makes the QR
   unscannable and the text soft. Use `--scale` for a proportional re-export;
   re-measure for anything else.

### If the poster changes

1. `python3 01_extract_elements.py new_poster.png --grid`
2. Open `grid.png`, read off the new `(x0, y0, x1, y1)` for the blocks that moved.
3. Update `BOXES` in `01_extract_elements.py`.
4. `python3 01_extract_elements.py new_poster.png` then `--stills` to check.
5. Full render.

Keep crops a few pixels **inside** a white card's edge — catching the card
border leaves a thin coloured line down the side of the element in the video.

---

## Sound

The video is silent on purpose: most people watch Telegram and Facebook with
the sound off. To add music or a Khmer voice-over, drop the MP4 into Canva
(Uploads tab) and add the track there.
