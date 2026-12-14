"""Write a partsgen build folder (BUILD_INPUTS.md §4) from a see-through run (comfy.py), instead of color cuts.

  python st_build.py <run folder> <picture sent> <build folder> [--shirt 41_body_red.png] [--ears under]

Layers are placed by their box from run.json on the picture, then scaled onto the frame's canvas at model scale
(bust: 2400², model = canvas + (300, -40)). The frame comes from align_eyes.py's <picture>.json, or --frame, else bust;
so does a shrink-to-fit (template anchors move with her; char.json "align" passes it on).
char.json gets the frame, and the build takes the body cut, view and body pivot from it. The face layer stops at the hairline,
so the template figure's skull is added above it: the build measures the model scale from 10_head's top and chin.
A layer whose size doesn't match its run.json box (a crop left in a hand-made run folder) is skipped.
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
ap.add_argument("--frame", help="the template frame the picture was aligned to (default: from <picture>.json, else bust)")
ap.add_argument("--headwear", choices=["whole", "split"], default="whole", help="split: two bows, cut at the face center (simple gal)")
ap.add_argument("--ears", choices=["auto", "over", "under", "human", "flick"], default="auto",
                help="auto: human if the ears sit beside the face, over if they stick up above it; "
                     "over: animal ears on top of the hair; under: just under the bangs; human: the build's own ear layers, behind the face; "
                     "flick: animal ears behind the head that sway and twitch now and then (sprout physics)")
ap.add_argument("--head", choices=["face", "whole"], default="face",
                help="face: see-through's face layer, stops at the hairline (the template skull is added); whole: a hand-cut whole head")
ap.add_argument("--mouth", choices=["vector", "none"], default="vector", help="none: no drawn mouth (masks; no mouth layer to draw on)")
ap.add_argument("--arms", action="store_true", help="see-through's sleeve layers (handwear) and the hands below them become arm layers with arm physics")
ap.add_argument("--elbow", type=float, default=0.42, help="with --arms: the elbow, from shoulder (0) to fingertips (1)")
ap.add_argument("--arm-rest", type=float, help="with --arms: hang the arms this many degrees in from the picture's pose (char.json arms; "
                                                 "the forearm then draws over the body so the hand passes in front of the hips)")
ap.add_argument("--edge", type=int, default=1, help="px of every layer cut away where it touches the green background (0: keep the fringe)")
a = ap.parse_args()
os.makedirs(os.path.join(a.out, "face"), exist_ok=True)
side = os.path.splitext(a.picture)[0] + ".json"
REC = json.load(open(side, encoding="utf-8")) if os.path.exists(side) else {}
side = REC.get("frame")
if a.frame and side and a.frame != side:
    raise SystemExit("--frame %s, but %s was aligned to %s" % (a.frame, a.picture, side))
a.frame = a.frame or side or "bust"

fx0, fy0, fx1, fy1 = T["frames"][a.frame]["box"]
CW, CH = fx1 - fx0, fy1 - fy0
src = np.asarray(Image.open(a.picture).convert("RGB")).astype(int)
H, W = src.shape[:2]
if abs(H / W - CH / CW) > 0.01:
    raise SystemExit("picture is %dx%d, but frame %s is %dx%d model px: wrong --frame?" % (W, H, a.frame, CW, CH))
S = CW / W
SHRINK, FC = REC.get("fit", 1), REC.get("fit_center")                    # align_eyes.py shrank her to fit: anchors move with her
tp = lambda name: [FC[i] + SHRINK * (T["anchors"][name][i] - FC[i]) for i in (0, 1)] if SHRINK != 1 else T["anchors"][name]
ty = lambda v: FC[1] + SHRINK * (v - FC[1]) if SHRINK != 1 else v              # a template y (model px)
py = lambda name: (tp(name)[1] - fy0) / S
u8 = lambda m: m.astype(np.uint8)
k = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
# green fringe: near the background key, take the green out of every layer and cut its outer edge back (inner edges stay)
KEY = u8((src[..., 1] - np.maximum(src[..., 0], src[..., 2]) > 90) & (src[..., 1] > 150))
SPILL = cv2.dilate(KEY, k(9)) > 0
FRINGE = (cv2.dilate(KEY, k(2 * a.edge + 1)) > 0) if a.edge > 0 else np.zeros(KEY.shape, bool)
R = json.load(open(os.path.join(a.run, "run.json"), encoding="utf-8"))
boxes = {o["file"]: o["box"] for o in R["outputs"] if o.get("box")}


def run_fit():
    """see-through fits a non-square picture into its square (centered): run px -> picture px, or None."""
    pv, ip = os.path.join(a.run, "n8_0.png"), os.path.join(a.run, "input_image.png")
    if not (os.path.exists(pv) and os.path.exists(ip)) or Image.open(ip).size != (W, H) or Image.open(pv).size == (W, H):
        return None
    rw, rh = Image.open(pv).size
    k = min(rw / W, rh / H)
    print("run is %dx%d: picture fitted at %.3f, offset %.1f, %.1f" % (rw, rh, k, (rw - W * k) / 2, (rh - H * k) / 2))
    return k, (rw - W * k) / 2, (rh - H * k) / 2


FIT = run_fit()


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
    box = boxes.get(name, boxes.get(name.replace("_red", "")))
    if box and len(box) == 4 and (box[2] - box[0], box[3] - box[1]) != (im.shape[1], im.shape[0]):
        if im[..., 3].max() > 0:
            print("skipped %s: %dx%d picture, but its run.json box is %s (left over from another run?)" % (name, im.shape[1], im.shape[0], box))
        return out
    x0, y0 = (box or [0, 0])[:2]
    if FIT:
        k, fx, fy = FIT
        pm = im.copy()
        pm[..., :3] *= pm[..., 3:] / 255                                   # premultiplied, so edges don't darken
        pm = cv2.resize(pm, (max(1, round(im.shape[1] / k)), max(1, round(im.shape[0] / k))), interpolation=cv2.INTER_CUBIC)
        pm = np.clip(pm, 0, 255)
        pm[..., :3] = np.where(pm[..., 3:] > 0, pm[..., :3] * 255 / np.maximum(pm[..., 3:], 1e-3), 0)
        im, x0, y0 = np.clip(pm, 0, 255), int(round((x0 - fx) / k)), int(round((y0 - fy) / k))
        im, x0, y0 = im[max(0, -y0):, max(0, -x0):], max(0, x0), max(0, y0)
    h, w = min(im.shape[0], H - y0), min(im.shape[1], W - x0)
    out[y0:y0 + h, x0:x0 + w] = im[:h, :w]
    return out


def save(path, im):
    c = im.copy()
    c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + 10)  # green spill from the background
    c[SPILL, 1] = np.minimum(c[SPILL, 1], np.maximum(c[SPILL, 0], c[SPILL, 2]))
    c[FRINGE, 3] = 0
    Image.fromarray(np.clip(c, 0, 255).astype(np.uint8), "RGBA").resize((CW, CH), Image.LANCZOS).save(path)


def over(dst, s):
    """s over dst, straight alpha (a transparent dst adds no color: no dark fringe on soft edges)."""
    sa, da = s[..., 3:] / 255, dst[..., 3:] / 255
    oa = sa + da * (1 - sa)
    out = dst.copy()
    out[..., :3] = (s[..., :3] * sa + dst[..., :3] * da * (1 - sa)) / np.maximum(oa, 1e-6)
    out[..., 3] = oa[..., 0] * 255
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
if SHRINK == 1:
    fig = fig.transform((W, H), Image.AFFINE, (S / Sb, 0, (fx0 - bx0) / Sb, 0, S / Sb, (fy0 - by0) / Sb), fillcolor=255)
else:
    fig = fig.transform((W, H), Image.AFFINE, (S / Sb / SHRINK, 0, (FC[0] * (1 - 1 / SHRINK) + fx0 / SHRINK - bx0) / Sb,
                                               0, S / Sb / SHRINK, (FC[1] * (1 - 1 / SHRINK) + fy0 / SHRINK - by0) / Sb), fillcolor=255)
fig = np.asarray(fig) < 250
n, lab = cv2.connectedComponents(u8(fig & (Y < py("chin"))))
nx, ny = int((tp("nose")[0] - fx0) / S), int(py("nose"))
hair = (layer("03b_front_hair.png")[..., 3] > 128) | (layer("04_back_hair.png")[..., 3] > 128)
hc = np.where(hair[:, int(fa.any(0).nonzero()[0].mean())])[0]
hair_top = hc.min() if len(hc) else 0
skull = (lab == lab[ny, nx]) & (Y < top + 40) & (Y >= hair_top + 12)  # her skull, not the template's: never above the hair
cols = np.where(fa[top:top + 40].any(0))[0]
skull[:, :max(cols.min() - 30, 0)] = False
skull[:, cols.max() + 30:] = False
skull = cv2.morphologyEx(u8(skull | fa), cv2.MORPH_CLOSE, k(21)) > 0
head = np.zeros((H, W, 4))
if a.head == "face":
    head[skull] = [255, 255, 255, 255]
head = over(head, face)
print("head top %d (template %.0f), chin %d (template %.0f), face layer top was %d" % (np.where(head[..., 3] > 128)[0].min(), py("head_top"), np.where(head[..., 3] > 128)[0].max(), py("chin"), top))
save(os.path.join(a.out, "face", "10_head.png"), head)
ears = [layer("11_ears_R.png"), layer("11_ears_L.png")]
if a.ears == "auto":                                                     # a human ear sits at eye height; an animal ear above the brows
    ey = [np.where(e[..., 3] > 128)[0] for e in ears]
    ey = [(y.min() + y.max()) / 2 for y in ey if len(y)]
    a.ears = "human" if ey and np.mean(ey) > (py("head_top") + py("brow_r")) / 2 else "over"
    if ey:
        print("ears: %s (center y %.0f, head top %.0f, brows %.0f; --ears to choose)" % (a.ears, np.mean(ey), py("head_top"), py("brow_r")))
save(os.path.join(a.out, "face", "11_ears.png"), over(*ears) if a.ears == "human" else np.zeros((H, W, 4)))
save(os.path.join(a.out, "face", "12_nose.png"), layer("12_nose.png"))
save(os.path.join(a.out, "face", "14_mouth_line.png"), layer("14_mouth.png"))

feats = []
for s in ("L", "R"):
    white, iris, lash, brow = (layer(n % s) for n in ("20_eye_white_%s.png", "21_iris_%s.png", "22_lash_%s.png", "13_brow_%s.png"))
    wy = np.where(white[..., 3] > 128)[0]
    mid = (wy.min() + wy.max()) / 2 if len(wy) else py("eye_r")  # no eye white: the build falls back to the template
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
arms = ~green & ~taken & (Y > (ty(1500) - fy0) / S)
arms = cv2.morphologyEx(u8(arms), cv2.MORPH_OPEN, k(3)) > 0
# --arms: each sleeve (handwear, painted in where the chest hides it) plus the hand below its cuff is an arm, not body
ARMS = []
if a.arms:
    n_, lab_ = cv2.connectedComponents(u8(arms))
    for f, c in zip(CLOTHES, clothes):
        if not f.startswith("handwear") or c[..., 3].max() < 128:
            continue
        near = cv2.dilate(u8(c[..., 3] > 128), k(15)) > 0
        hand = np.isin(lab_, [i for i in np.unique(lab_[near & arms]) if i])
        im = np.zeros((H, W, 4))
        im[hand] = np.dstack([src, np.full((H, W), 255)])[hand]
        ARMS.append(over(im, c))
        arms &= ~hand
body = np.zeros((H, W, 4))
body[arms] = np.dstack([src, np.full((H, W), 255)])[arms]
for f, c in zip(CLOTHES, clothes):
    if not (ARMS and f.startswith("handwear")):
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
cx = (tp("nose")[0] - fx0) / S
X = np.arange(W)[None, :] * np.ones((H, 1))
ACC = ([("bow_r", "リボン右", only(hw, X >= cx)), ("bow_l", "リボン左", only(hw, X < cx))] if a.headwear == "split" else [("headwear", "髪飾り", hw)])
ACC += [("eyewear", "眼鏡", layer("eyewear.png"))]                        # glasses: pinned to the head, under the bangs
if a.ears != "human":
    ACC += [("catear_l", "猫耳L", ears[0]), ("catear_r", "猫耳R", ears[1])]
jobs, layers, EAR_PHYS = {}, [], []   # ear values: princess's cat ears (partsgen/chars/princess)
for i, (part, lname, im) in enumerate(ACC):
    if im[..., 3].max() < 128:
        continue
    save(os.path.join(a.out, "x_%s_placed.png" % part), im)
    jobs["9%d" % i] = {"out": "x_" + part}
    layers.append({"name": lname, "job": "9%d" % i, "after": "シャツ" if a.ears == "flick" and lname.startswith("猫耳") else "前髪1", "path": "頭/ピン留め"})
    if a.ears == "flick" and lname.startswith("猫耳"):
        ys, xs = np.where(im[..., 3] > 0)
        ry = ys.min() + 0.65 * (ys.max() - ys.min())                     # the base, where the ear leaves the head
        rx = xs[np.abs(ys - ry) < 3].mean()
        left = xs.mean() < cx
        EAR_PHYS.append({"id": "ear" + ("L" if left else "R"), "label": "耳（画面%s）" % ("左" if left else "右"), "type": "sprout",
                         "layers": [lname], "pivot": [round((rx - xs.min()) / max(xs.max() - xs.min(), 1), 2), round((ry - ys.min()) / max(ys.max() - ys.min(), 1), 2)],
                         "frame": {"surf": "side", "z": 0.1, "zx": 0.3, "stand": False}, "gain": 1.0, "k": 100, "c": 8, "squash": 1.0, "max": 0.2, "grav": 0.12,
                         "twitch": {"every": [5, 11] if left else [6, 13], "kick": -0.9 if left else 0.9, "n": 2, "gap": 0.14}})
physics = [] if a.headwear != "split" else [
    {"id": "bowR", "label": "Big bow", "type": "cloth", "attach": "pin", "layers": ["リボン右"], "pivot": [0.5, 0.3], "gain": 0.5, "k": 150, "c": 12.5},
    {"id": "bowL", "label": "Small bow", "type": "cloth", "attach": "pin", "layers": ["リボン左"], "pivot": [0.8, 0.3], "gain": 0.4, "k": 150, "c": 12.5},
]
physics += EAR_PHYS
for im in ARMS:                                                              # upper arm + forearm, split at the elbow
    ys, xs = np.where(im[..., 3] > 128)
    pts = np.c_[xs, ys].astype(float)
    c0 = pts.mean(0)
    v = np.linalg.svd(pts - c0, full_matrices=False)[2][0]
    v = -v if v[1] < 0 else v
    t = (pts - c0) @ v
    t0, t1 = t.min(), t.max()
    te = t0 + a.elbow * (t1 - t0)
    side = "L" if c0[0] < cx else "R"
    tt = np.full((H, W), np.nan)
    tt[ys, xs] = t
    tt = cv2.dilate(np.nan_to_num(tt, nan=-1e6).astype(np.float32), k(5))   # soft edge pixels too
    parts = {"upper": im.copy(), "fore": im.copy()}
    parts["upper"][..., 3] *= tt < te + 6
    parts["fore"][..., 3] *= tt >= te - 6
    sh, el = c0 + v * (t0 + 0.06 * (t1 - t0)), c0 + v * te
    for part, pim in parts.items():
        save(os.path.join(a.out, "x_arm%s_%s_placed.png" % (side, part)), pim)
        jobs["8%s%d" % (side, part == "fore")] = {"out": "x_arm%s_%s" % (side, part)}
        # under the body: the sleeve goes on behind the chest (see-through painted it in), and the body covers the shoulder joint
        layers.append({"name": "腕%s%s" % (side, "上" if part == "upper" else "下"), "job": "8%s%d" % (side, part == "fore"),
                       "after": "シャツ" if part == "fore" and a.arm_rest is not None else "首", "path": "体/腕"})
    rel = lambda p_, m_: [round(float((p_[0] - np.where(m_)[1].min()) / max(np.ptp(np.where(m_)[1]), 1)), 3), round(float((p_[1] - np.where(m_)[0].min()) / max(np.ptp(np.where(m_)[0]), 1)), 3)]
    sgn, nm = (-1, "左") if side == "L" else (1, "右")
    physics += [{"id": "arm" + side, "label": "腕（画面%s）" % nm, "type": "arm", "attach": "body", "layers": ["腕%s上" % side], "pivot": rel(sh, parts["upper"][..., 3] > 128), "side": sgn},
                {"id": "fore" + side, "label": "前腕（画面%s）" % nm, "type": "arm", "attach": "body", "parent": "arm" + side, "layers": ["腕%s下" % side], "pivot": rel(el, parts["fore"][..., 3] > 128), "side": sgn}]
    print("arm %s: %d px, shoulder (%.0f, %.0f), elbow (%.0f, %.0f) picture px" % (side, len(ys), sh[0], sh[1], el[0], el[1]))
order = [{"name": l["name"], "under": "前髪1"} for l in layers if (a.ears == "under" and l["name"].startswith("猫耳")) or l["name"] == "眼鏡"]
json.dump(dict({"frame": a.frame, "bang_shadow": {"opacity": 0}, "pad_top": 120 + T["frames"]["bust"]["box"][1] - fy0},
               **({"align": {"fit": SHRINK, "fit_center": FC}} if SHRINK != 1 else {}),
               **({"layer_order": order} if order else {}), extras={"jobs": jobs, "layers": layers, "physics": physics},
           mouthVector=None if a.mouth == "none" else {"line": "#4a2a2a", "lineWidth": 3.5, "inside": ["#c94f5e", "#d45c68"], "tongue": "#ff8a92",
                                                       "teeth": "#ffffff", "teethMax": 16, "style": 2, "tongueLight": "#ff9aa0"},
           talkDemo="こんにちは。きょうも よろしくね。えへへ。みてくれて、ありがとー。",
           **({"arms": {"rest": a.arm_rest, "bend": round(0.6 * a.arm_rest, 1)}} if ARMS and a.arm_rest is not None else {})),
          open(os.path.join(a.out, "char.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", a.out)


def recomposite(stack):
    """Stack the layers in build order and compare with the picture: where a layer is on top but differs from the
    picture, and a layer under it matches, it is in front of something the picture shows in front of it."""
    top = np.full((H, W), -1)
    for i, (_, im) in enumerate(stack):
        top[im[..., 3] > 200] = i
    below = np.zeros((H, W), bool)
    bad, flag = [], np.zeros((H, W), bool)
    comp = np.zeros((H, W, 4))
    for _, im in stack:
        comp = over(comp, im)
    for i, (name, im) in enumerate(stack):
        off = np.abs(im[..., :3] - src).max(-1)
        m = cv2.morphologyEx(u8((top == i) & ~green & (off > 60) & below), cv2.MORPH_OPEN, k(3)) > 0
        if m.sum() >= min(300, max(60, 0.15 * (im[..., 3] > 128).sum())):   # small parts (ears) count at 15% of their size
            ys_, xs_ = np.where(m)
            flag |= m
            bad.append("%s covers what the picture shows in front of it: %d px around x %d-%d, y %d-%d (picture px)" % (name, m.sum(), xs_.min(), xs_.max(), ys_.min(), ys_.max()))
        below |= (im[..., 3] > 128) & (off < 40)
    for b in bad:
        print("recomposite: " + b)
    if bad:                                                              # picture | build's stack, flagged px in red
        c = comp[..., :3] * comp[..., 3:] / 255 + src * (1 - comp[..., 3:] / 255)
        c[flag] = [255, 0, 0]
        Image.fromarray(np.hstack([src, c]).clip(0, 255).astype(np.uint8)).save(os.path.join(a.out, "recomposite.png"))
    print("recomposite: layer order matches the picture" if not bad else "recomposite: check the layer order above (--ears, --head, extras)")


EMPTY = np.zeros((H, W, 4))
recomposite([("back hair", bh), ("ears", over(*ears) if a.ears == "human" else EMPTY), ("neck", neck)]
            + [("arm", im) for im in ARMS] + [("body", body), ("ears", over(*ears) if a.ears == "flick" else EMPTY), ("head", head),
               ("nose", layer("12_nose.png")), ("mouth", layer("14_mouth.png"))] + [("eye/brow", f) for f in feats]
            + [("glasses", layer("eyewear.png")), ("ears", over(*ears) if a.ears == "under" else EMPTY), ("front hair", layer("03b_front_hair.png")),
               ("headwear", hw), ("ears", over(*ears) if a.ears == "over" else EMPTY)])

# steps.log in the work folder: this command, so a rebuild repeats the same flags
import subprocess, sys, time  # noqa: E401,E402
with open(os.path.join(os.path.dirname(os.path.abspath(a.out)), "steps.log"), "a", encoding="utf-8") as _f:
    _f.write("%s  [%s] python %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), subprocess.list2cmdline(sys.argv)))
