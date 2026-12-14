"""Turns the source sprite sheet into the even grid the game uses (T4.0, run once by hand).

Source: images/Pixel-Art Rogue Character Sprite Sheet.png (labels, uneven spacing).
Output: Assets/Resources/Sprites/Player.png, 12 x 4 cells of 192 x 136 px.
Each frame is found by its alpha, then placed so the head is centered and the feet
are 4 px above the cell's bottom, so animations don't wobble.
Needs Pillow and numpy: python3 -m pip install pillow numpy
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "Pixel-Art Rogue Character Sprite Sheet.png")
OUT = os.path.join(HERE, "..", "Assets", "Resources", "Sprites", "Player.png")
W, H = 192, 136


def runs(v, mingap):
    """Spans of True in v, joined across gaps up to mingap."""
    out, start, gap, end = [], None, 0, 0
    for i, on in enumerate(v):
        if on:
            if start is None:
                start = i
            gap, end = 0, i
        elif start is not None:
            gap += 1
            if gap > mingap:
                out.append((start, end))
                start = None
    if start is not None:
        out.append((start, end))
    return out


src = Image.open(SRC).convert("RGBA")
body = np.array(src)[:, :, 3] > 40
body[:115, :] = False  # "Idle / Walk / Shoot" headers
body[:, :150] = False  # "Down / Left / Right / Up" labels
rows = [r for r in runs(body.any(axis=1), 8) if r[1] - r[0] > 40]
assert len(rows) == 4, rows
out = Image.new("RGBA", (W * 12, H * 4), (0, 0, 0, 0))
for ri, (r0, r1) in enumerate(rows):
    cols = [c for c in runs(body[r0:r1 + 1].any(axis=0), 12) if c[1] - c[0] > 20]
    assert len(cols) == 12, (ri, cols)
    for ci, (c0, c1) in enumerate(cols):
        ys, xs = np.nonzero(body[r0:r1 + 1, c0:c1 + 1])
        top, bot = ys.min(), ys.max()
        head_x = xs[ys < top + (bot - top) * 0.35].mean()
        crop = src.crop((c0, r0 + top, c1 + 1, r0 + bot + 1))
        x, y = int(round(W / 2 - head_x)), H - 4 - crop.height
        assert x >= 0 and x + crop.width <= W and y >= 0, (ri, ci)
        out.paste(crop, (ci * W + x, ri * H + y), crop)
out.save(OUT)
print("wrote", OUT, out.size)
