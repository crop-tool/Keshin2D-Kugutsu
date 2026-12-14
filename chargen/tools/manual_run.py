"""Make a clean run folder from hand-cut layers (critters: plush, masks), for st_build.py --head whole.

  python manual_run.py <layers folder> <picture> <out run folder> [--eyes keep|drop] [--overlap 24]

<layers folder> holds layers named as in a see-through run (03b_front_hair, 04_back_hair, 10_head, 41_body,
20_eye_white_L/R, 21_iris_L/R, 22_lash_L/R, 12_nose, 14_mouth, 13_brow_L/R, 11_ears_L/R, x_headwear, clothing).
A picture-sized layer is placed whole. A smaller crop needs its box in <layers folder>/run.json with the same size;
otherwise it is skipped (a leftover from another run lands at the top-left corner and floats there).
- The face is taken out of 03b_front_hair (front hair inside 10_head goes; --keep-front to skip): the face moves
  with the head, not with hair sway.
- --ears-from-front: what sticks up out of the front hair above the head becomes 11_ears_L/R (for st_build --ears flick).
  04_back_hair is cleared behind them (it held a still copy that showed when an ear flicked).
- --body chin (default): the body gets everything of the picture below the head's chin, and reaches up under the head,
  so a straight body cut no longer shows as a seam. asis: the body as cut.
- 04_back_hair keeps the head region only: under the body layer it is removed, except --overlap px below the body's
  top edge, so no still copy of the body (or of its outline) sits under the moving one.
- Every part of a layer hidden under a layer drawn above it (back hair < body < ears < head < eyes < front hair) is
  repainted as plain fill from its own visible colors, so when the layers move apart no copied line or eye shows.
  With --eyes keep, that also paints the eyes out of the head, so they can blink.
- --eyes drop (default): no eye layers. A hand cut leaves the eyes painted on the head, so eye layers would only slide
  copies over them. keep: eye layers as cut (color-clean button or glowing eyes on a head with the eyes painted out).
  An iris that is a copy of the eye white is dropped either way.
Writes the layers and a run.json; the source folder is not changed.
"""
import argparse
import json
import os
import shutil

import cv2
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("picture")
ap.add_argument("out")
ap.add_argument("--eyes", choices=["keep", "drop"], default="drop")
ap.add_argument("--overlap", type=int, default=24, help="px of back hair kept under the body's top edge")
ap.add_argument("--body", choices=["chin", "asis"], default="chin")
ap.add_argument("--keep-front", action="store_true", help="leave front hair over the face as cut (real bangs)")
ap.add_argument("--ears-from-front", action="store_true", help="cut the ears sticking up above the head out of the front hair")
a = ap.parse_args()
if os.path.exists(a.out):
    raise SystemExit("%s exists: give a new folder" % a.out)
W, H = Image.open(a.picture).size
rj = os.path.join(a.src, "run.json")
boxes = {o["file"]: o.get("box") for o in json.load(open(rj, encoding="utf-8")).get("outputs", [])} if os.path.exists(rj) else {}
EYES = {"20_eye_white_L.png", "20_eye_white_R.png", "21_iris_L.png", "21_iris_R.png", "22_lash_L.png", "22_lash_R.png"}

keep = {}
for f in sorted(os.listdir(a.src)):
    if not f.endswith(".png") or f.endswith("_depth.png") or f in ("input_image.png", "n8_0.png"):
        continue
    im = Image.open(os.path.join(a.src, f))
    if im.mode != "RGBA":
        continue
    al = np.asarray(im)[..., 3]
    if al.max() < 128:
        continue                                                  # empty (see-through leaves faint alpha everywhere)
    if im.size == (W, H):
        box = [0, 0, W, H]
    else:
        box = boxes.get(f)
        if not box or (box[2] - box[0], box[3] - box[1]) != im.size:
            print("skipped %s: %dx%d crop without a matching box" % (f, *im.size))
            continue
    if f in EYES and a.eyes == "drop":
        print("dropped %s (--eyes drop)" % f)
        continue
    keep[f] = (im, box)

for s in "LR":
    w, i = keep.get("20_eye_white_%s.png" % s), keep.get("21_iris_%s.png" % s)
    if w and i and w[1] == i[1] and np.array_equal(np.asarray(w[0])[..., 3] > 128, np.asarray(i[0])[..., 3] > 128):
        del keep["21_iris_%s.png" % s]
        print("dropped 21_iris_%s: a copy of the eye white" % s)

src = np.asarray(Image.open(a.picture).convert("RGB")).astype(np.uint8)
SIL = ~((src[..., 1].astype(int) - np.maximum(src[..., 0], src[..., 2]) > 60) & (src[..., 1] > 120))   # not the green background
Yg = np.arange(H)[:, None] * np.ones((1, W), int)
ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
NEAR_BG = cv2.dilate((~SIL).astype(np.uint8), ell(9)) > 0


def full(f):
    """A picture-sized layer as an RGBA array (None if missing or a crop)."""
    return np.asarray(keep[f][0]).copy() if f in keep and keep[f][1] == [0, 0, W, H] else None


def put(f, x):
    keep[f] = (Image.fromarray(np.clip(x, 0, 255).astype(np.uint8), "RGBA"), [0, 0, W, H])


head, front = full("10_head.png"), full("03b_front_hair.png")
hm = head[..., 3] > 128 if head is not None else None
EARS = np.zeros((H, W), bool)                                              # ears cut above the head: nothing stays behind them
if hm is not None and hm.any():
    hy = np.where(hm.any(1))[0]
    htop, hbot, hh = hy.min(), hy.max(), hy.max() - hy.min()
    hx = np.where(hm.any(0))[0]
    hcx = (hx.min() + hx.max()) / 2
    if front is not None and a.ears_from_front:
        ctop = np.where(hm.any(0), hm.argmax(0), int(htop + 0.35 * hh))   # the head's top outline per column
        up = (front[..., 3] > 128) & (Yg < ctop[None, :]) & ~hm            # cut along the head's outline, not a flat line
        n, lab, st, cen = cv2.connectedComponentsWithStats(up.astype(np.uint8))
        for i in sorted(range(1, n), key=lambda i: -st[i, 4])[:2]:
            ear = lab == i
            ext = (cv2.dilate(ear.astype(np.uint8), np.ones((int(0.08 * hh) * 2 + 1, 5), np.uint8)) > 0) & hm & (Yg > htop)   # root, under the head
            e = np.zeros((H, W, 4), np.uint8)
            e[ear] = front[ear]
            e[ext, :3], e[ext, 3] = src[ext], 255
            f = "11_ears_L.png" if cen[i][0] < hcx else "11_ears_R.png"
            put(f, e)
            front[ear, 3] = 0
            EARS |= ear
            print("%s: %d px from the front hair (+%d px of root under the head)" % (f, ear.sum(), (ext & ~ear).sum()))
    if front is not None and not a.keep_front:
        inside = cv2.erode(hm.astype(np.uint8), ell(7)) > 0
        print("03b_front_hair: took %d px of face out" % int(((front[..., 3] > 0) & inside).sum()))
        front[inside, 3] = 0
        keep_ = cv2.dilate(cv2.morphologyEx((front[..., 3] > 128).astype(np.uint8), cv2.MORPH_OPEN, ell(9)), ell(5)) > 0
        print("03b_front_hair: dropped %d px of slivers along the head" % int(((front[..., 3] > 0) & ~keep_).sum()))
        front[~keep_, 3] = 0                                               # thin strips left along the head's edge
    if front is not None:
        put("03b_front_hair.png", front)
    body = full("41_body.png")
    if a.body == "chin" and body is not None:
        fm = front[..., 3] > 128 if front is not None else np.zeros((H, W), bool)
        low = SIL & (Yg > hbot) & ~fm & (body[..., 3] < 128)
        under = (Yg > hbot - 0.25 * hh) & (Yg <= hbot) & hm                 # neck, under the chin
        body[low, :3], body[low, 3] = src[low], 255
        body[under & (body[..., 3] < 128), 3] = 255                         # painted below
        put("41_body.png", body)
        print("41_body: +%d px below the chin, +%d px under it" % (low.sum(), (under).sum()))

if "04_back_hair.png" in keep and "41_body.png" in keep:
    bh, body = full("04_back_hair.png"), full("41_body.png")
    bm = body[..., 3] > 128
    top = np.where(bm.any(0), bm.argmax(0), H)                    # the body's top edge, per column
    inside = bm & (np.arange(H)[:, None] > top[None, :] + a.overlap)  # overlap only under that edge, not along the sides
    n = int(((bh[..., 3] > 0) & inside).sum())
    bh[inside, 3] = 0
    keep["04_back_hair.png"] = (Image.fromarray(bh, "RGBA"), keep["04_back_hair.png"][1])
    print("04_back_hair: removed %d px inside the body" % n)
if EARS.any() and full("04_back_hair.png") is not None:
    bh = full("04_back_hair.png")
    gone = (cv2.dilate(EARS.astype(np.uint8), ell(5)) > 0) & ~hm & (bh[..., 3] > 0)  # a still copy showed when the ear flicked
    bh[gone, 3] = 0
    put("04_back_hair.png", bh)
    print("04_back_hair: removed %d px behind the ears" % gone.sum())

ORDER = ["04_back_hair.png", "41_body.png", "11_ears_L.png", "11_ears_R.png", "10_head.png",
         "20_eye_white_L.png", "20_eye_white_R.png", "21_iris_L.png", "21_iris_R.png", "22_lash_L.png", "22_lash_R.png", "03b_front_hair.png"]
for i, f in enumerate(ORDER):
    x = full(f)
    if x is None:
        continue
    cover = np.zeros((H, W), bool)
    for g in ORDER[i + 1:]:
        y = full(g)
        if y is not None and not (f.startswith("11_ears") and g.startswith("11_ears")):
            cover |= y[..., 3] > 128
    m = cover & (x[..., 3] > 0)
    if not m.any() or not (x[..., 3] > 0)[~m].any():
        continue
    ys, xs = np.where(m)
    y0, y1, x0, x1 = max(ys.min() - 40, 0), min(ys.max() + 41, H), max(xs.min() - 40, 0), min(xs.max() + 41, W)
    known = (x[..., 3] > 128) & ~m & ~NEAR_BG                          # green fringe would tint the fill
    sub = x[y0:y1, x0:x1, :3].copy()
    hole = (~known[y0:y1, x0:x1]).astype(np.uint8)
    fill = cv2.inpaint(np.ascontiguousarray(sub[..., ::-1]), hole, 9, cv2.INPAINT_TELEA)[..., ::-1]
    x[y0:y1, x0:x1, :3][m[y0:y1, x0:x1]] = fill[m[y0:y1, x0:x1]]
    put(f, x)
    print("%s: %d hidden px repainted as plain fill" % (f, m.sum()))

os.makedirs(a.out)
outs = []
for f, (im, box) in keep.items():
    im.save(os.path.join(a.out, f))
    outs.append({"file": f, "box": box})
shutil.copyfile(a.picture, os.path.join(a.out, "input_image.png"))
json.dump({"manual": True, "from": os.path.abspath(a.src), "inputs": {"image": {"source": os.path.abspath(a.picture)}}, "outputs": outs},
          open(os.path.join(a.out, "run.json"), "w", encoding="utf-8"), indent=1)
print("wrote %s: %s" % (a.out, " ".join(sorted(keep))))

# steps.log in the work folder: this command, so a rebuild repeats the same flags
import subprocess, sys, time  # noqa: E401,E402
with open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "steps.log"), "a", encoding="utf-8") as _f:
    _f.write("%s  [%s] python %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), subprocess.list2cmdline(sys.argv)))
