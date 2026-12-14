"""Move, scale and rotate a character picture so its eyes land on the template's eye anchors.

  python align_eyes.py <src.png> <out.png> <x y of screen-left eye> <x y of screen-right eye> [--frame bust_tall] [--fit auto|on|off]

Eye points are iris centers in the source picture's pixels. Output: the frame's picture at its generation size
(model frames: bust, bust_tall, waist; see template.json). Empty edges take the source's corner color (its background).
--fit: if the character spills out of the frame (big eyes for her body: hands below the cut, arms past the sides),
shrink her around the eyes until she fits. Content in columns that run off the source's bottom edge (legs, skirt)
may still be cut. auto: only frames with a body (bodyPivot). The eyes then sit off the template anchors.
Also writes <out>.json with the frame, the scale and, after a shrink, "fit" and "fit_center" (template px):
a template point p lands at fit_center + fit * (p - fit_center). st_build.py, classify.py and the build read it.
"""
import cmath
import json
import math
import os
import sys

import numpy as np
from PIL import Image

T = json.load(open(os.path.join(os.path.dirname(__file__), "..", "template", "template.json"), encoding="utf-8"))
MODEL_FRAMES = [n for n, f in T["frames"].items() if "view" in f]
MARGIN = 0.02   # of the frame width, kept clear after a shrink


def overflow_fit(src, s, t, W, H, c, eyes):
    """The shrink (<= 1) around picture point c that keeps the character inside W x H: everything across, and
    down to her hands. Below the eyes only content beside the body counts (a row's run of content that reaches
    neither the columns between the eyes nor a column running off the source's bottom: hands, arms held out);
    the body itself (skirt, legs) may be cut, that is what a waist frame does."""
    a = np.asarray(src).astype(int)
    bg = np.abs(a - a[2, 2]).max(-1) < 40
    sh, sw = bg.shape
    body = np.zeros(sw, bool)
    for x in np.where(~bg[-3:].all(0))[0]:                    # legs, skirt: run off the bottom
        body[max(0, x - 8):x + 9] = True
    ex0, ex1 = sorted([eyes[0], eyes[2]])
    body[int(ex0):int(ex1) + 1] = True
    eye_y = (eyes[1] + eyes[3]) / 2
    need = np.zeros(bg.shape, bool)
    need[:int(eye_y)] = ~bg[:int(eye_y)]
    for y in range(int(eye_y), sh):
        row = ~bg[y]
        d = np.diff(np.r_[0, row.astype(int), 0])
        for x0, x1 in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
            if not body[x0:x1].any():
                need[y, x0:x1] = True
    ys, xs = np.where(~bg)
    ny, nx = np.where(need)
    m = MARGIN * W
    f = 1.0
    for v, lo, hi, cv in (((s * (xs + 1j * ys) + t).real, m, W - m, c.real), ((s * (nx + 1j * ny) + t).imag, m, H - m, c.imag)):
        if not len(v):
            continue
        vmin, vmax = np.percentile(v, 0.02), np.percentile(v, 99.98)   # a stray speck doesn't count
        if vmax > hi:
            f = min(f, (hi - cv) / (vmax - cv))
        if vmin < lo:
            f = min(f, (cv - lo) / (cv - vmin))
    return f


def align(src, eye0, eye1, fill=None, frame="bust", fit="auto"):
    """-> (picture, eye scale, rotation, fit). fit < 1: shrunk around the eye midpoint."""
    fx0, fy0, fx1, _ = T["frames"][frame]["box"]
    W, H = T["frames"][frame]["gen"]
    k = W / (fx1 - fx0)
    t0 = complex((T["anchors"]["eye_r"][0] - fx0) * k, (T["anchors"]["eye_r"][1] - fy0) * k)
    t1 = complex((T["anchors"]["eye_l"][0] - fx0) * k, (T["anchors"]["eye_l"][1] - fy0) * k)
    s0, s1 = complex(*eye0), complex(*eye1)
    s = (t1 - t0) / (s1 - s0)
    t = t0 - s * s0
    src = src.convert("RGB")
    f = 1.0
    if fit == "on" or (fit == "auto" and "bodyPivot" in T["frames"][frame]):
        c = (t0 + t1) / 2
        f = overflow_fit(src, s, t, W, H, c, list(eye0) + list(eye1))
        if f < 1:
            s, t = s * f, c + f * (t - c)
    inv = 1 / s
    ti = -t * inv
    fill = fill or src.getpixel((2, 2))                       # empty edges take the background color
    out = src.transform((W, H), Image.AFFINE, (inv.real, -inv.imag, ti.real, inv.imag, inv.real, ti.imag),
                        resample=Image.BICUBIC, fillcolor=fill)
    return out, abs(s) / f, math.degrees(cmath.phase(s)), f


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {"--frame": "bust", "--fit": "auto"}
    for o in opt:
        if o in a:
            i = a.index(o)
            opt[o] = a[i + 1]
            del a[i:i + 2]
    frame, fit = opt["--frame"], opt["--fit"]
    if len(a) != 6 or fit not in ("auto", "on", "off"):
        sys.exit(__doc__)
    if frame not in MODEL_FRAMES:
        sys.exit("unknown frame %r; model frames: %s" % (frame, ", ".join(MODEL_FRAMES)))
    eyes = [float(v) for v in a[2:6]]
    out, scale, rot, f = align(Image.open(a[0]), eyes[:2], eyes[2:], frame=frame, fit=fit)
    out.save(a[1])
    rec = {"frame": frame, "source": os.path.abspath(a[0]), "eyes": eyes, "scale": round(scale, 4), "rotation": round(rot, 3)}
    if f < 1:
        c = [(T["anchors"]["eye_r"][i] + T["anchors"]["eye_l"][i]) / 2 for i in (0, 1)]
        rec.update(fit=round(f, 4), fit_center=c, picture_scale=round(scale * f, 4))
    json.dump(rec, open(os.path.splitext(a[1])[0] + ".json", "w", encoding="utf-8"), indent=1)
    print("scale %.3f  rotation %.2f deg  frame %s -> %s" % (scale, rot, frame, a[1]))
    if f < 1:
        print("overflowed the frame: shrunk to %.3f around the eyes (picture scale %.3f); eyes sit off the template anchors" % (f, scale * f))

    # steps.log in the work folder: this command, so a rebuild repeats the same flags
    import subprocess, sys, time  # noqa: E401,E402
    with open(os.path.join(os.path.dirname(os.path.abspath(a[1])), "steps.log"), "a", encoding="utf-8") as _f:
        _f.write("%s  [%s] python %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), subprocess.list2cmdline(sys.argv)))
