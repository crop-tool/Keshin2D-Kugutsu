"""Write a partsgen build folder (BUILD_INPUTS.md §4) from a see-through run (comfy.py), instead of color cuts.

  python st_build.py <run folder> <picture sent> <build folder> [--shirt 41_body_red.png]

Layers are placed by their box from run.json on the 1024 picture, then scaled onto the 2400² bust canvas
(model = canvas + (300, -40)). The face layer stops at the hairline, so the template figure's skull is added
above it: the build measures the model scale from 10_head's top and chin.
"""
import argparse
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
T = json.load(open(os.path.join(ROOT, "chargen", "template", "template.json"), encoding="utf-8"))
ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("picture")
ap.add_argument("out")
ap.add_argument("--shirt", default="41_body.png")
ap.add_argument("--frame", default="bust", help="the template frame the picture was aligned to (align_eyes.py --frame)")
ap.add_argument("--headwear", choices=["whole", "split"], default="whole", help="split: two bows, cut at the face center (simple gal)")
a = ap.parse_args()
os.makedirs(os.path.join(a.out, "face"), exist_ok=True)

fx0, fy0, fx1, fy1 = T["frames"][a.frame]["box"]
CW, CH = fx1 - fx0, fy1 - fy0
src = np.asarray(Image.open(a.picture).convert("RGB")).astype(int)
H, W = src.shape[:2]
S = CW / W
py = lambda name: (T["anchors"][name][1] - fy0) / S
u8 = lambda m: m.astype(np.uint8)
k = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
R = json.load(open(os.path.join(a.run, "run.json"), encoding="utf-8"))
boxes = {o["file"]: o["box"] for o in R["outputs"] if o.get("box")}


def layer(name):
    """A run layer as a full-picture float RGBA array (zeros if missing)."""
    out = np.zeros((H, W, 4), float)
    p = os.path.join(a.run, name)
    if not os.path.exists(p):
        return out
    im = np.asarray(Image.open(p).convert("RGBA")).astype(float)
    im[im[..., 3] < 24, 3] = 0  # see-through leaves faint alpha noise everywhere; the build would count it as content
    n, lab, st, _ = cv2.connectedComponentsWithStats(u8(im[..., 3] > 0))
    im[np.isin(lab, [i for i in range(1, n) if st[i, 4] < 30]), 3] = 0  # and a stray pixel in a corner
    x0, y0 = boxes.get(name, boxes.get(name.replace("_red", ""), [0, 0]))[:2]
    h, w = min(im.shape[0], H - y0), min(im.shape[1], W - x0)
    out[y0:y0 + h, x0:x0 + w] = im[:h, :w]
    return out


def save(path, im):
    c = im.copy()
    c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + 10)  # green spill from the background
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGBA").resize((CW, CH), Image.LANCZOS).save(path)


def over(dst, s):
    al = s[..., 3:] / 255
    out = dst.copy()
    out[..., :3] = s[..., :3] * al + dst[..., :3] * (1 - al)
    out[..., 3] = s[..., 3] + dst[..., 3] * (1 - al[..., 0])
    return out


def only(im, m):
    out = im.copy()
    out[..., 3] *= m
    return out


Y = np.arange(H)[:, None] * np.ones((1, W))

# head = see-through face + the template figure's skull above the hairline (hidden under the hair)
face = layer("10_head.png")
fa = face[..., 3] > 128
ys, xs = np.where(fa)
top = ys.min()
fig = Image.open(os.path.join(ROOT, "chargen", "template", "guides", "base.png")).convert("L")  # drawn on the bust frame
bx0, by0, bx1, _ = T["frames"]["bust"]["box"]
Sb = (bx1 - bx0) / fig.width
fig = fig.transform((W, H), Image.AFFINE, (S / Sb, 0, (fx0 - bx0) / Sb, 0, S / Sb, (fy0 - by0) / Sb), fillcolor=255)
fig = np.asarray(fig) < 250
n, lab = cv2.connectedComponents(u8(fig & (Y < py("chin"))))
nx, ny = int((T["anchors"]["nose"][0] - fx0) / S), int(py("nose"))
hair = (layer("03b_front_hair.png")[..., 3] > 128) | (layer("04_back_hair.png")[..., 3] > 128)
hair_top = np.where(hair[:, int(fa.any(0).nonzero()[0].mean())])[0].min()
skull = (lab == lab[ny, nx]) & (Y < top + 40) & (Y >= hair_top + 12)  # her skull, not the template's: never above the hair
cols = np.where(fa[top:top + 40].any(0))[0]
skull[:, :max(cols.min() - 30, 0)] = False
skull[:, cols.max() + 30:] = False
skull = cv2.morphologyEx(u8(skull | fa), cv2.MORPH_CLOSE, k(21)) > 0
head = np.zeros((H, W, 4))
head[skull] = [255, 255, 255, 255]
head = over(head, face)
print("head top %d (template %.0f), chin %d (template %.0f), face layer top was %d" % (np.where(head[..., 3] > 128)[0].min(), py("head_top"), np.where(head[..., 3] > 128)[0].max(), py("chin"), top))
save(os.path.join(a.out, "face", "10_head.png"), head)
save(os.path.join(a.out, "face", "11_ears.png"), np.zeros((H, W, 4)))
save(os.path.join(a.out, "face", "12_nose.png"), layer("12_nose.png"))
save(os.path.join(a.out, "face", "14_mouth_line.png"), layer("14_mouth.png"))

feats = []
for s in ("L", "R"):
    white, iris, lash, brow = (layer(n % s) for n in ("20_eye_white_%s.png", "21_iris_%s.png", "22_lash_%s.png", "13_brow_%s.png"))
    wy = np.where(white[..., 3] > 128)[0]
    mid = (wy.min() + wy.max()) / 2
    up, lo = only(lash, Y < mid), only(lash, Y >= mid)
    for n, im in (("20_eye_white_%s", white), ("21_iris_%s", iris), ("22_lash_upper_%s", up), ("23_lash_lower_%s", lo), ("13_brow_%s", brow)):
        save(os.path.join(a.out, "face", (n % s) + ".png"), im)
    feats += [white, iris, up, lo, brow]

# neck; body = arms (picture pixels below the sleeves that no layer took) + every clothing layer, collar on top
neck = layer("40_neck.png")
shirt = layer(a.shirt)
CLOTHES = ["bottomwear.png", "legwear.png", "handwear-r.png", "handwear-l.png", a.shirt, "neckwear.png"]
clothes = [layer(f) for f in CLOTHES]
bh = layer("04_back_hair.png")
seen_hair = (layer("03b_front_hair.png")[..., 3] > 128) | ((bh[..., 3] > 128) & (np.abs(bh[..., :3] - src).max(-1) < 60))  # back hair also paints behind the arms
taken = seen_hair | np.any([c[..., 3] > 128 for c in clothes], axis=0)
green = (src[..., 1] > 200) & (src[..., 0] < 80) & (src[..., 2] < 140)
arms = ~green & ~taken & (Y > (1500 - fy0) / S)
arms = cv2.morphologyEx(u8(arms), cv2.MORPH_OPEN, k(3)) > 0
body = np.zeros((H, W, 4))
body[arms] = np.dstack([src, np.full((H, W), 255)])[arms]
for c in clothes:
    body = over(body, c)
save(os.path.join(a.out, "face", "40_neck.png"), neck)
save(os.path.join(a.out, "face", "41_body.png"), body)

bald = over(over(body, neck), head)
for f in [layer("12_nose.png"), layer("14_mouth.png")] + feats:
    bald = over(bald, f)
save(os.path.join(a.out, "01_base_nohair_3x.png"), bald)
save(os.path.join(a.out, "03_front_hair_3x.png"), bald)  # only satisfies the build; FRONT_ONLY replaces its diff
save(os.path.join(a.out, "03b_front_hair_only_3x.png"), layer("03b_front_hair.png"))
save(os.path.join(a.out, "04_back_hair_3x.png"), layer("04_back_hair.png"))

# accessories as build extras (top first): headwear (whole, or the two bows), then animal ears (see-through calls them ears)
hw = layer("x_headwear.png")
cx = (T["anchors"]["nose"][0] - fx0) / S
X = np.arange(W)[None, :] * np.ones((H, 1))
ACC = ([("bow_r", "リボン右", only(hw, X >= cx)), ("bow_l", "リボン左", only(hw, X < cx))] if a.headwear == "split" else [("headwear", "髪飾り", hw)])
ACC += [("catear_l", "猫耳L", layer("11_ears_R.png")), ("catear_r", "猫耳R", layer("11_ears_L.png"))]
jobs, layers = {}, []
for i, (part, lname, im) in enumerate(ACC):
    if im[..., 3].max() < 128:
        continue
    save(os.path.join(a.out, "x_%s_placed.png" % part), im)
    jobs["9%d" % i] = {"out": "x_" + part}
    layers.append({"name": lname, "job": "9%d" % i, "after": "前髪1", "path": "頭/ピン留め"})
physics = [] if a.headwear != "split" else [
    {"id": "bowR", "label": "Big bow", "type": "cloth", "attach": "pin", "layers": ["リボン右"], "pivot": [0.5, 0.3], "gain": 0.5, "k": 150, "c": 12.5},
    {"id": "bowL", "label": "Small bow", "type": "cloth", "attach": "pin", "layers": ["リボン左"], "pivot": [0.8, 0.3], "gain": 0.4, "k": 150, "c": 12.5},
]
json.dump({"bang_shadow": {"opacity": 0}, "pad_top": 120 + T["frames"]["bust"]["box"][1] - fy0, "view": {"cy": 830, "zoom": 0.85},
           "extras": {"jobs": jobs, "layers": layers, "physics": physics},
           "mouthVector": {"line": "#4a2a2a", "lineWidth": 3.5, "inside": ["#c94f5e", "#d45c68"], "tongue": "#ff8a92",
                           "teeth": "#ffffff", "teethMax": 16, "style": 2, "tongueLight": "#ff9aa0"},
           "talkDemo": "こんにちは。きょうも よろしくね。えへへ。みてくれて、ありがとー。"},
          open(os.path.join(a.out, "char.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", a.out)
