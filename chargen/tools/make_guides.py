"""Draw chargen's template guides from chargen/template/*.json.

  python make_guides.py                          -> chargen/template/guides/ (base figure, labeled guide, sheet layouts)
  python make_guides.py tile <bust.png> <slot> <out.png>
      Cut the slot's frame out of a bust-frame picture (e.g. 01_base_nohair) and tile it into the slot's sheet,
      so every cell starts as the same crop at the same spot.
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TDIR = os.path.join(ROOT, "chargen", "template")
OUT = os.path.join(TDIR, "guides")
T = json.load(open(os.path.join(TDIR, "template.json"), encoding="utf-8"))
S = json.load(open(os.path.join(TDIR, "slots.json"), encoding="utf-8"))
SLOTS = {s["id"]: s for s in S["slots"]}

FILL, LINE, BG = (236, 231, 226), (118, 112, 106), (255, 255, 255)
COLORS = {"bust": (90, 90, 90), "head": (60, 120, 200), "eye_r": (220, 60, 60), "brow_r": (230, 140, 30),
          "iris_r": (150, 70, 200), "ear_r": (40, 160, 90), "mouth": (200, 40, 140)}


def font(px):
    for f in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, px)
        except OSError:
            pass
    return ImageFont.load_default()


def catmull(pts, n=12):
    p = np.array(pts, float)
    p = np.vstack([p[0], p, p[-1]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3))
    out.append(p[-2])
    return [tuple(q) for q in out]


def shape(canvas, alpha, at):
    """Paste one silhouette (alpha, model px) at `at` (canvas px): outline ring, then fill."""
    a = alpha.point(lambda v: 255 if v > 127 else 0)
    ring = a.filter(ImageFilter.MaxFilter(13))
    canvas.paste(Image.new("RGB", a.size, LINE), at, ring)
    canvas.paste(Image.new("RGB", a.size, FILL), at, a.filter(ImageFilter.MinFilter(3)))


def figure():
    """The base figure in model px, cropped to the bust frame."""
    x0, y0, x1, y1 = T["frames"]["bust"]["box"]
    im = Image.new("RGB", (x1 - x0, y1 - y0), BG)
    md = os.path.join(ROOT, "models", T["figure"]["from_model"])
    model = json.load(open(os.path.join(md, "model.json"), encoding="utf-8"))
    by = {L["name"]: L for L in model["layers"]}

    def layer(name):
        L = by[name]
        shape(im, Image.open(os.path.join(md, "parts", L["src"])).convert("RGBA").getchannel("A"), (L["x"] - x0, L["y"] - y0))

    layer(T["figure"]["layers"][0])   # the neck goes under the torso
    left = catmull(T["figure"]["torso"])
    nx, ny = left[0]
    collar = [(3000 - nx - 70, ny + 35), (1500, ny + 42), (nx + 70, ny + 35)]
    torso = left + [(left[-1][0], 2500), (3000 - left[-1][0], 2500)] + [(3000 - x, y) for x, y in reversed(left)] + collar
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).polygon([(x - x0, y - y0) for x, y in torso], fill=255)
    shape(im, m, (0, 0))
    for name in T["figure"]["layers"][1:]:
        layer(name)
    return im


def to_px(box, frame, size):
    """A model-px box -> pixel box in a picture of `size` that shows `frame`."""
    fx0, fy0, fx1, fy1 = T["frames"][frame]["box"]
    sx, sy = size[0] / (fx1 - fx0), size[1] / (fy1 - fy0)
    return [round((box[0] - fx0) * sx), round((box[1] - fy0) * sy), round((box[2] - fx0) * sx), round((box[3] - fy0) * sy)]


def guides(base, frames=True):
    g = base.copy()
    d = ImageDraw.Draw(g)
    f = font(13)
    for name, fr in T["frames"].items():
        if "view" in fr or not frames:  # model frames (bust, waist...) aren't crops of the bust picture
            continue
        b = to_px(fr["box"], "bust", g.size)
        d.rectangle(b, outline=COLORS[name], width=2)
        d.text((b[0] + 4, b[1] + 2), name, fill=COLORS[name], font=f)
    for name, (x, y) in T["anchors"].items():
        px = to_px([x, y, x, y], "bust", g.size)[:2]
        d.line([(px[0] - 6, px[1]), (px[0] + 6, px[1])], fill=(0, 0, 0), width=1)
        d.line([(px[0], px[1] - 6), (px[0], px[1] + 6)], fill=(0, 0, 0), width=1)
    return g


def crop(bust_img, frame):
    fr = T["frames"][frame]
    return bust_img.crop(to_px(fr["box"], "bust", bust_img.size)).resize(tuple(fr["gen"]), Image.LANCZOS)


def tile(cell_img, sheet, labels=False):
    sh = S["sheets"][sheet]
    W, H = sh["size"]
    cols, rows = sh["grid"]
    out = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(out)
    f = font(22)
    for i, name in enumerate(sh["cells"]):
        c, r = i % cols, i // cols
        x0, x1 = round(c * W / cols), round((c + 1) * W / cols)
        y0, y1 = round(r * H / rows), round((r + 1) * H / rows)
        out.paste(cell_img.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
        if labels:
            d.rectangle([x0, y0, x1 - 1, y1 - 1], outline=(160, 160, 160))
            d.text((x0 + 8, y0 + 6), "%d %s" % (i + 1, name if name != "-" else "(open, unchanged)"), fill=(200, 30, 30), font=f)
    return out


def main():
    if len(sys.argv) == 5 and sys.argv[1] == "tile":
        src, slot, out = sys.argv[2], SLOTS[sys.argv[3]], sys.argv[4]
        tile(crop(Image.open(src).convert("RGB"), slot["frame"]), slot["sheet"]).save(out)
        print("wrote", out)
        return
    os.makedirs(OUT, exist_ok=True)
    fig = figure()
    base = fig.resize(tuple(T["frames"]["bust"]["gen"]), Image.LANCZOS)
    base.save(os.path.join(OUT, "base.png"))
    g = guides(base)
    g.save(os.path.join(OUT, "base_guides.png"))
    big = guides(fig.resize((2048, 2048), Image.LANCZOS), frames=False)   # sharper crops for the sheet previews
    for s in S["slots"]:
        if "sheet" in s:
            tile(crop(big, s["frame"]), s["sheet"], labels=True).save(os.path.join(OUT, "sheet_%s.png" % s["sheet"]))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
