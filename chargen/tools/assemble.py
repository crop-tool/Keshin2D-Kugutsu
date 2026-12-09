"""Hand-assemble a viewer model from a chargen work folder, without partsgen's build.

  python assemble.py <work folder> <model name> [curves from model, default kurage02]

Reads 00_base_g.png, 01_base_nohair.png and parts/*.png + parts.json (cut_parts.py), all in the template's bust
frame. Writes models/<name>/model.json and parts/. Curves (eyes, mouth, face, brows) are borrowed from the donor
model, which works because both sit on the same template. Rough by design: no blink art, no keyshape eyes, and the
mouth is the engine's vector mouth.
"""
import json
import os
import shutil
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
T = json.load(open(os.path.join(ROOT, "chargen", "template", "template.json"), encoding="utf-8"))
work, name = sys.argv[1], sys.argv[2]
donor = sys.argv[3] if len(sys.argv) > 3 else "kurage02"
D = json.load(open(os.path.join(ROOT, "models", donor, "model.json"), encoding="utf-8"))
out_dir = os.path.join(ROOT, "models", name)
if os.path.exists(out_dir):
    shutil.move(out_dir, out_dir + ".old%d" % int(os.path.getmtime(out_dir)))   # keep earlier assemblies
os.makedirs(os.path.join(out_dir, "parts"))

fx0, fy0, fx1, _ = T["frames"]["bust"]["box"]
bald = np.asarray(Image.open(os.path.join(work, "01_base_nohair.png")).convert("RGB")).astype(int)
H, W = bald.shape[:2]
S = (fx1 - fx0) / W                                    # model px per picture px
u8 = lambda m: m.astype(np.uint8)
k = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
px = lambda xm, ym: ((xm - fx0) / S, (ym - fy0) / S)  # model -> picture px
green = (bald[..., 1] > 200) & (bald[..., 0] < 80) & (bald[..., 2] < 140)
dark = bald.max(axis=2) < 120
light = bald.min(axis=2) > 200
layers = []


def add(lname, path, rgb, alpha):
    alpha = (alpha > 0).astype(np.uint8) * 255 if alpha.dtype == bool else alpha
    ys, xs = np.where(alpha > 0)
    if not len(xs):
        print("skip empty", lname)
        return
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    c = rgb[y0:y1, x0:x1].copy()
    c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + 10)   # despill: edges blended with the green background
    im = Image.fromarray(np.dstack([c, alpha[y0:y1, x0:x1]]).astype(np.uint8), "RGBA")
    w, h = round((x1 - x0) * S), round((y1 - y0) * S)
    src = "L%03d.png" % len(layers)
    im.resize((w, h), Image.LANCZOS).save(os.path.join(out_dir, "parts", src))
    layers.append({"id": len(layers), "name": lname, "path": path, "src": src, "x": round(fx0 + x0 * S), "y": round(fy0 + y0 * S),
                   "w": w, "h": h, "opacity": 1, "blend": "normal", "clip": False, "hidden": False})


def add_part(lname, path, part):
    P = json.load(open(os.path.join(work, "parts.json"), encoding="utf-8"))[part]
    x0, y0, w, h = P["px"]
    im = np.asarray(Image.open(os.path.join(work, "parts", part + ".png")).convert("RGBA")).astype(int)
    rgb = np.zeros((H, W, 3), int)
    al = np.zeros((H, W), np.uint8)
    rgb[y0:y0 + h, x0:x0 + w] = im[..., :3]
    al[y0:y0 + h, x0:x0 + w] = im[..., 3]
    add(lname, path, rgb, al)


body = ~green
# head = the face's convex outline and the skull, above the chin
cx, cy = px(*T["anchors"]["chin"])
chin_y = int(cy) + 8
head = body.copy()
head[chin_y:] = False
n, lab = cv2.connectedComponents(u8(head))
head = lab == lab[int(px(*T["anchors"]["nose"])[1]), int(px(*T["anchors"]["nose"])[0])]
head = cv2.morphologyEx(u8(head), cv2.MORPH_CLOSE, k(15)) > 0
face_rgb = bald.copy()

eyes = {}
for side, anc in (("R", "eye_r"), ("L", "eye_l")):
    ex, ey = [int(v) for v in px(*T["anchors"][anc])]
    box = np.zeros((H, W), bool)
    box[ey - 60:ey + 55, ex - 90:ex + 90] = True
    # eye white: the light area around the eye center, walled in by the lashes (iris painted white first)
    iris = np.asarray(Image.open(os.path.join(work, "parts", "iris_" + side.lower() + ".png")).convert("RGBA"))
    P = json.load(open(os.path.join(work, "parts.json"), encoding="utf-8"))["iris_" + side.lower()]
    irm = np.zeros((H, W), bool)
    irm[P["px"][1]:P["px"][1] + P["px"][3], P["px"][0]:P["px"][0] + P["px"][2]] = iris[..., 3] > 0
    walls = cv2.dilate(u8(dark & ~irm), k(3)) > 0
    n, lab = cv2.connectedComponents(u8((light | irm) & ~walls & box))
    white = lab == lab[ey, ex]
    white = cv2.morphologyEx(u8(white), cv2.MORPH_CLOSE, k(7)) > 0
    lash = cv2.dilate(u8(white), k(25)) > 0
    lash &= dark & box & ~white
    wy, wx = np.where(white)
    mid = (wy.min() + wy.max()) / 2
    upper = lash & (np.arange(H)[:, None] < mid)               # moves down with the lid
    lower = lash & ~upper                                      # lower lid line: stays, fades
    eyes[side] = (white, irm, upper, lower, (wx.min(), wx.max(), wy.min(), wy.max()))
    face_rgb[upper | lower] = 255                              # the face underneath shows no open-eye lines
    face_rgb[white | irm] = 255                         # the face underneath: no iris, no lash duplicates needed
# mouth: the engine draws a vector mouth, so erase the painted smile
mx, my = [int(v) for v in px(*T["anchors"]["mouth"])]
mbox = np.zeros((H, W), bool)
mbox[my - 25:my + 40, mx - 75:mx + 75] = True
face_rgb[mbox & head & (bald.min(axis=2) < 245)] = 255    # all of the smile, soft edges included

neck_shirt = body & ~head
# the face layer stops a little above the bangs' lower edge; the skull above is hair's job (front and back copies)
hp = json.load(open(os.path.join(work, "parts.json"), encoding="utf-8"))["hair"]["px"]
hair_a = np.zeros((H, W), bool)
hair_a[hp[1]:hp[1] + hp[3], hp[0]:hp[0] + hp[2]] = np.asarray(Image.open(os.path.join(work, "parts", "hair.png")))[..., 3] > 0
cx_ = int(px(*T["anchors"]["nose"])[0])
col = hair_a[:int(px(*T["anchors"]["eye_r"])[1]), cx_ - 60:cx_ + 60]
bangs_bottom = int(np.where(col.any(axis=1))[0].max())
head_face = head.copy()
head_face[:bangs_bottom - 45] = False
# back copy: flat hair color, no outlines, shrunk, so it only fills gaps behind the face and never shows its own edges
hair_rgb = np.zeros((H, W, 3), int)
hair_rgb[hp[1]:hp[1] + hp[3], hp[0]:hp[0] + hp[2]] = np.asarray(Image.open(os.path.join(work, "parts", "hair.png")).convert("RGB"))
hair_col = np.median(hair_rgb[hair_a & (hair_rgb[..., 0] > 228)], axis=0)
back = cv2.erode(u8(hair_a), k(15)) > 0
add("後頭部", "後ろ髪", np.tile(hair_col.astype(int), (H, W, 1)), back)
shirt = neck_shirt & (bald[..., 0] > 180) & (bald[..., 1] < 110)
shirt = cv2.morphologyEx(u8(shirt), cv2.MORPH_CLOSE, k(9)) > 0
neck = neck_shirt & ~shirt
add("首", "上半身", bald, neck)
add("シャツ", "上半身", bald, shirt | (neck_shirt & (np.arange(H)[:, None] > px(0, 1500)[1])))
add("輪郭ベース", "頭/顔/輪郭", face_rgb, head_face)
base = np.asarray(Image.open(os.path.join(work, "00_base_g.png")).convert("RGB")).astype(int)
LASH = (55, 35, 35)
for side in ("R", "L"):
    white, irm, upper, lower, (x0, x1, y0, y1) = eyes[side]
    add("白目" + side, "頭/顔/瞳" + side, np.full((H, W, 3), 255), white)
    add("瞳ベース" + side, "頭/顔/瞳" + side, base, irm)
    add("下まつげ" + side, "頭/顔/瞳" + side, bald, lower)
    add("アイライン線" + side, "頭/顔/瞳" + side, bald, upper)
    # drawn closed eye (∪) and smiling eye (∩): simple arcs in the lash color, sized to the eye
    eh = y1 - y0
    for lname, yc, sag in (("閉じ目", y0 + eh * 0.55, -eh * 0.22), ("笑い目", y0 + eh * 0.7, eh * 0.3)):   # sag < 0: ∪
        m = np.zeros((H, W), np.uint8)
        xs_ = np.linspace(x0 - 4, x1 + 4, 40)
        t = (xs_ - (x0 + x1) / 2) / ((x1 - x0) / 2 + 4)
        pts = np.column_stack([xs_, yc - sag + sag * t * t]).astype(np.int32)   # vertex at the middle, ends at yc
        cv2.polylines(m, [pts], False, 1, 5, cv2.LINE_AA)
        add(lname + side, "頭/顔/瞳" + side, np.tile(np.array(LASH), (H, W, 1)), m > 0)
for lname in ("口内", "舌", "下唇線", "リップ"):            # the mouth code wants these textures; the vector mouth draws instead
    stub = np.zeros((H, W), np.uint8)
    stub[my:my + 4, mx:mx + 4] = 1
    add(lname, "頭/顔/口", np.full((H, W, 3), 200), stub)
    layers[-1]["hidden"] = True
add_part("前髪下地", "頭/前髪", "hair")
for lname, part in (("猫耳L", "catear_l"), ("猫耳R", "catear_r"), ("リボン左", "bow_l"), ("リボン右", "bow_r"), ("房", "tassel"), ("鈴", "bell")):
    add_part(lname, "頭/ピン留め", part)

keep = ["view", "fit", "size", "yMax", "tune", "params", "neck", "mouthVector", "mouthShapes", "eyeTune", "browAmp", "browTint",
        "lashOver", "noseAxis", "hairWrap"]
model = {kk: D[kk] for kk in keep if kk in D}
PHYS = [  # sway for the soft hanging things; the cat ears stay rigid
    {"id": "bowR", "label": "Big bow", "type": "cloth", "attach": "pin", "layers": ["リボン右"], "pivot": [0.5, 0.5], "gain": 0.5, "k": 150, "c": 12.5},
    {"id": "bowL", "label": "Small bow", "type": "cloth", "attach": "pin", "layers": ["リボン左"], "pivot": [0.8, 0.5], "gain": 0.4, "k": 150, "c": 12.5},
    {"id": "tassel", "label": "Tassel", "type": "pendulum", "attach": "pin", "layers": ["房"], "pivot": [0.5, 0.0], "hang": True, "gain": 1, "k": 80, "c": 4.6},
    {"id": "bell", "label": "Bell", "type": "pendulum", "attach": "pin", "layers": ["鈴"], "pivot": [0.5, 0.1], "hang": True, "gain": 0.8, "k": 90, "c": 5},
]
model.update({"layers": layers, "curves": D["curves"], "physics": PHYS,
              "talkDemo": "こんにちは。きょうも よろしくね。えへへ。みてくれて、ありがとー。"})
json.dump(model, open(os.path.join(out_dir, "model.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", out_dir, "with", len(layers), "layers")
