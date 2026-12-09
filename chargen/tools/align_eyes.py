"""Move, scale and rotate a character picture so its eyes land on the template's eye anchors.

  python align_eyes.py <src.png> <out.png> <x y of screen-left eye> <x y of screen-right eye> [--frame bust_tall]

Eye points are iris centers in the source picture's pixels. Output: the frame's picture at its generation size
(model frames: bust, bust_tall, waist; see template.json). Empty edges take the source's corner color (its background).
Also writes <out>.json with the frame, so st_build.py picks it up without a second --frame.
"""
import cmath
import json
import math
import os
import sys

from PIL import Image

T = json.load(open(os.path.join(os.path.dirname(__file__), "..", "template", "template.json"), encoding="utf-8"))
MODEL_FRAMES = [n for n, f in T["frames"].items() if "view" in f]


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
    if frame not in MODEL_FRAMES:
        sys.exit("unknown frame %r; model frames: %s" % (frame, ", ".join(MODEL_FRAMES)))
    eyes = [float(v) for v in a[2:6]]
    out, scale, rot = align(Image.open(a[0]), eyes[:2], eyes[2:], frame=frame)
    out.save(a[1])
    json.dump({"frame": frame, "source": os.path.abspath(a[0]), "eyes": eyes, "scale": round(scale, 4), "rotation": round(rot, 3)},
              open(os.path.splitext(a[1])[0] + ".json", "w", encoding="utf-8"), indent=1)
    print("scale %.3f  rotation %.2f deg  frame %s -> %s" % (scale, rot, frame, a[1]))
