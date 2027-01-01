"""Cuts the aircraft views out of the redrawn 2912x1440 sheet.

Not part of the build: gen_patch.py only copies the finished PNGs of Tools/skins into
the feature folder, so this script is run by hand when the art is replaced. It needs
Pillow and numpy (pip install pillow numpy) and the sheet itself, which the author kept
in Downloads; the file is recognised by its size, because the name is Cyrillic and gets
mangled in some shells. Output: Textures for Vertibird and Vertihawk (north, south,
east - the fourth view is the mirrored east) plus their red paint masks, all on one
shared square canvas so the scale is the same in every direction.

The sheet has a baked-in transparency checker and a baked label in every tile. Both are
removed by connectivity: the checker tones are matched loosely, the background is filled
from the tile border (the black outline of the hull stops the fill, so the grey hull -
which is very close to one of the checker tones - is never eaten), and then only the
main figure is kept, which drops the label, the tile separators and the ringing specks
the lossy WebP left around the outlines.
"""
import os
import numpy as np
from PIL import Image

DOWNLOADS = r"C:\Users\twai\Downloads"
TARGET_SIZE = 3646042
OUT = (r"C:\Users\twai\.cline\data\workspaces\chat\rimworld-hmc-nobility\twaiks"
       r"\Tools\skins\vertibird")
TMP = r"C:\Users\twai\.cline\data\workspaces\chat\out-tmp"

COLS, ROWS = 4, 2
ROTS = ["north", "south", "east"]          # the fourth column is a mirror of east
ROW_NAMES = ["Vertibird", "Vertihawk"]
TONE_TOL = 8


def shifts(mask, start):
    padded = np.pad(mask, 1, mode="constant", constant_values=start)
    out = []
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            out.append(padded[1 + dy:1 + dy + mask.shape[0],
                              1 + dx:1 + dx + mask.shape[1]])
    return out


def dilate(mask, n=1):
    for _ in range(n):
        grown = mask.copy()
        for part in shifts(mask, False):
            grown |= part
        mask = grown
    return mask


def erode(mask, n=1):
    for _ in range(n):
        shrunk = mask.copy()
        for part in shifts(mask, True):
            shrunk &= part
        mask = shrunk
    return mask


def geodesic(seed, allowed, limit=4000):
    """Everything reachable from seed through allowed, 8-connected."""
    current = seed & allowed
    for _ in range(limit):
        grown = dilate(current, 1) & allowed
        if grown.sum() == current.sum():
            return current
        current = grown
    return current


def find_sheet():
    for name in os.listdir(DOWNLOADS):
        full = os.path.join(DOWNLOADS, name)
        if name.lower().endswith(".webp") and os.path.isfile(full) \
                and os.path.getsize(full) == TARGET_SIZE:
            return full
    raise SystemExit("sheet not found")


sheet = Image.open(find_sheet()).convert("RGB")
data = np.asarray(sheet).astype(np.int16)
tile_w, tile_h = sheet.width // COLS, sheet.height // ROWS
print("sheet", sheet.size, "tile", tile_w, tile_h)

flat = data.reshape(-1, 3)
colors, counts = np.unique(flat, axis=0, return_counts=True)
tones = [np.array(colors[i], dtype=np.int16) for i in np.argsort(-counts)[:2]]
print("checker tones:", [tuple(int(v) for v in t) for t in tones])
# The checker pixels are grey in the narrow value range of the two tones, including the
# blends of the cell stitches and the WebP noise: no colour cast, not too dark, not too
# bright. The hull of the aircraft sits in the same value range, but it is enclosed by a
# black outline, so the fill that starts at the tile border cannot reach it.
maxc = data.max(axis=2)
minc = data.min(axis=2)
candidate = (maxc <= 72) & (minc >= 26) & ((maxc - minc) <= 9)

sprites = {}
for row, aircraft in enumerate(ROW_NAMES):
    for col, rot in enumerate(ROTS):
        top, left = row * tile_h, col * tile_w
        piece = data[top:top + tile_h, left:left + tile_w]
        cand = candidate[top:top + tile_h, left:left + tile_w]

        border = np.zeros_like(cand)
        border[:4, :] = border[-4:, :] = True
        border[:, :4] = border[:, -4:] = True
        bg = geodesic(border, cand)
        art = ~bg
        # the sheet's tile separators and frame belong to no aircraft
        art[:2, :] = art[-2:, :] = art[:, :2] = art[:, -2:] = False

        # keep only the figure around the middle of the tile: every aircraft is centred
        # there, while the baked label, the separators and the WebP ringing are not
        seed = np.zeros_like(art)
        centre = (art.shape[0] // 2, art.shape[1] // 2)
        for radius in range(0, min(art.shape) // 2):
            found = False
            for dy in range(-radius, radius + 1):
                for dx in range(-radius, radius + 1):
                    y, x = centre[0] + dy, centre[1] + dx
                    if art[y, x]:
                        seed[y, x] = True
                        found = True
                        break
                if found:
                    break
            if found:
                break
        main = geodesic(seed, art)
        main = erode(main, 1)

        rows = np.where(main.any(axis=1))[0]
        cols = np.where(main.any(axis=0))[0]
        y0, y1 = int(rows[0]), int(rows[-1]) + 1
        x0, x1 = int(cols[0]), int(cols[-1]) + 1
        rgb = np.clip(piece[y0:y1, x0:x1], 0, 255).astype(np.uint8)
        alpha = (main[y0:y1, x0:x1] * 255).astype(np.uint8)
        sprite = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
        sprites[(aircraft, rot)] = sprite
        print("%-10s %-6s cut %4d x %4d (bg pixels %d)"
              % (aircraft, rot, sprite.width, sprite.height, int(bg.sum())))

canvas_side = max(max(s.width, s.height) for s in sprites.values())
print("canvas side:", canvas_side)

report = {}
for aircraft in ROW_NAMES:
    for rot in ROTS:
        sprite = sprites[(aircraft, rot)]
        out = Image.new("RGBA", (canvas_side, canvas_side), (0, 0, 0, 0))
        out.alpha_composite(sprite, ((canvas_side - sprite.width) // 2,
                                     (canvas_side - sprite.height) // 2))
        out.save(os.path.join(OUT, "%s_%s.png" % (aircraft, rot)))
        mask = Image.new("RGBA", (canvas_side, canvas_side), (255, 0, 0, 0))
        mask.paste(Image.new("RGBA", (canvas_side, canvas_side), (255, 0, 0, 255)),
                   (0, 0), out.split()[3])
        mask.save(os.path.join(OUT, "%s_%sm.png" % (aircraft, rot)))
        report.setdefault(aircraft, []).append(
            (rot, sprite.width / float(canvas_side), sprite.height / float(canvas_side)))
        out.save(os.path.join(TMP, "cut_%s_%s.png" % (aircraft, rot)))

for aircraft, rows in report.items():
    print(aircraft)
    for rot, fw, fh in rows:
        print("   %-6s silhouette %.3f x %.3f of the canvas" % (rot, fw, fh))
print("written to", OUT)
