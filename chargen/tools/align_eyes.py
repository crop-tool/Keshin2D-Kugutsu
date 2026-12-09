"""Move, scale and rotate a character picture so its eyes land on the template's eye anchors.

  python align_eyes.py <src.png> <out.png> <x y of screen-left eye> <x y of screen-right eye> [--frame bust_tall]

Eye points are iris centers in the source picture's pixels. Output: the bust frame (or --frame) at its generation size; bust_tall has room above the head for ears and crowns; empty edges
take the source's corner color (its background).
"""
import cmath
import json
import math
import os
import sys

from PIL import Image

T = json.load(open(os.path.join(os.path.dirname(__file__), "..", "template", "template.json"), encoding="utf-8"))


def align(src, eye0, eye1, fill=None, frame="bust"):
    fx0, fy0, fx1, _ = T["frames"][frame]["box"]
    W, H = T["frames"][frame]["gen"]
    k = W / (fx1 - fx0)
    t0 = complex((T["anchors"]["eye_r"][0] - fx0) * k, (T["anchors"]["eye_r"][1] - fy0) * k)
    t1 = complex((T["anchors"]["eye_l"][0] - fx0) * k, (T["anchors"]["eye_l"][1] - fy0) * k)
    s0, s1 = complex(*eye0), complex(*eye1)
    s = (t1 - t0) / (s1 - s0)
    t = t0 - s * s0
    inv = 1 / s
    ti = -t * inv
    src = src.convert("RGB")
    fill = fill or src.getpixel((2, 2))                       # empty edges take the background color
    out = src.transform((W, H), Image.AFFINE, (inv.real, -inv.imag, ti.real, inv.imag, inv.real, ti.imag),
                        resample=Image.BICUBIC, fillcolor=fill)
    return out, abs(s), math.degrees(cmath.phase(s))


if __name__ == "__main__":
    a = sys.argv[1:]
    frame = "bust"
    if "--frame" in a:
        i = a.index("--frame")
        frame = a[i + 1]
        del a[i:i + 2]
    if len(a) != 6:
        sys.exit(__doc__)
    out, scale, rot = align(Image.open(a[0]), (float(a[2]), float(a[3])), (float(a[4]), float(a[5])), frame=frame)
    out.save(a[1])
    print("scale %.3f  rotation %.2f deg  -> %s" % (scale, rot, a[1]))
