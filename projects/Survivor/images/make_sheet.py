"""Turns a source sprite sheet into the even grid the game uses (T4.0, run by hand).

Sources (labels, uneven spacing, 4 rows x 3 animations x 4 frames) -> outputs:
  player:   images/Pixel-Art Rogue Character Sprite Sheet.png -> Assets/Resources/Sprites/Player.png
  monsters: images/Pixel Monster Animation Sprite Sheet.png   -> Assets/Resources/Sprites/Monsters.png
Each frame is found by its alpha, then placed so the top part (head) is centered and the
feet are 4 px above the cell's bottom, so animations don't wobble.
  effects:  images/Pixel-Art Projectile Effects Sprite Sheet.png -> Assets/Resources/Sprites/Effects.png
Usage: python3 make_sheet.py player|monsters|effects   (needs: python3 -m pip install pillow numpy)
"""
import os
import numpy as np
from PIL import Image

import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SHEETS = {  # name: (source, output, cell width, cell height)
    "player": ("Pixel-Art Rogue Character Sprite Sheet.png", "Player.png", 192, 136),
    "monsters": ("Pixel Monster Animation Sprite Sheet.png", "Monsters.png", 0, 0),  # 0 = fit
}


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


def grid(sheet):
    name, out_name, W, H = SHEETS[sheet]
    SRC = os.path.join(HERE, name)
    OUT = os.path.join(HERE, "..", "Assets", "Resources", "Sprites", out_name)
    src = Image.open(SRC).convert("RGBA")
    body = np.array(src)[:, :, 3] > 40
    body[:115, :] = False  # "Idle / Walk / Shoot" headers
    body[:, :150] = False  # "Down / Left / Right / Up" labels
    rows = [r for r in runs(body.any(axis=1), 8) if r[1] - r[0] > 40]
    assert len(rows) == 4, rows
    frames = []
    for ri, (r0, r1) in enumerate(rows):
        cols = [c for c in runs(body[r0:r1 + 1].any(axis=0), 12) if c[1] - c[0] > 20]
        assert len(cols) == 12, (ri, cols)
        for ci, (c0, c1) in enumerate(cols):
            ys, xs = np.nonzero(body[r0:r1 + 1, c0:c1 + 1])
            top, bot = ys.min(), ys.max()
            head_x = xs[ys < top + (bot - top) * 0.35].mean()
            frames.append((ri, ci, src.crop((c0, r0 + top, c1 + 1, r0 + bot + 1)), head_x))
    if not W:  # smallest cell (multiple of 8) that fits every frame
        half = max(max(hx, f.width - hx) for _, _, f, hx in frames)
        W = int(np.ceil((2 * half + 8) / 8)) * 8
        H = int(np.ceil((max(f.height for _, _, f, _ in frames) + 8) / 8)) * 8
    out = Image.new("RGBA", (W * 12, H * 4), (0, 0, 0, 0))
    for ri, ci, crop, head_x in frames:
        x, y = int(round(W / 2 - head_x)), H - 4 - crop.height
        assert x >= 0 and x + crop.width <= W and y >= 0, (ri, ci)
        out.paste(crop, (ci * W + x, ri * H + y), crop)
    out.save(OUT)
    print("wrote", OUT, out.size, "cell", W, H)


def effects():
    """Effects sheet: rows have 6/4/6/8 frames and loose particles, so the gaps don't
    separate frames. Frames are cut between measured centers and centered in the cell."""
    src = Image.open(os.path.join(HERE, "Pixel-Art Projectile Effects Sprite Sheet.png")).convert("RGBA")
    alpha = np.array(src)[:, :, 3] > 40
    alpha[:, :280] = False  # row labels
    bands = [(20, 150), (150, 330), (330, 495), (495, 710)]  # bullet, muzzle flash, impact, explosion
    centers = [[380, 597, 809, 1026, 1243, 1482], [385, 581, 782, 977],
               [385, 581, 787, 994, 1211, 1412], [385, 581, 776, 1004, 1249, 1499, 1748, 1987]]
    crops = []
    for ri, ((y0, y1), cs) in enumerate(zip(bands, centers)):
        edges = [cs[0] - 110] + [(a + b) // 2 for a, b in zip(cs, cs[1:])] + [min(cs[-1] + 130, src.width)]
        for ci in range(len(cs)):
            ys, xs = np.nonzero(alpha[y0:y1, edges[ci]:edges[ci + 1]])
            box = (edges[ci] + xs.min(), y0 + ys.min(), edges[ci] + xs.max() + 1, y0 + ys.max() + 1)
            crops.append((ri, ci, src.crop(box)))
    w = int(np.ceil((max(c.width for *_, c in crops) + 8) / 8)) * 8
    h = int(np.ceil((max(c.height for *_, c in crops) + 8) / 8)) * 8
    out = Image.new("RGBA", (w * 8, h * 4), (0, 0, 0, 0))
    for ri, ci, c in crops:
        out.paste(c, (ci * w + (w - c.width) // 2, ri * h + (h - c.height) // 2), c)
    path = os.path.join(HERE, "..", "Assets", "Resources", "Sprites", "Effects.png")
    out.save(path)
    print("wrote", path, out.size, "cell", w, h)


if __name__ == "__main__":
    effects() if sys.argv[1] == "effects" else grid(sys.argv[1])
