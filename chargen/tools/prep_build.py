"""Write a partsgen build folder (chargen/BUILD_INPUTS.md §4) from a chargen work folder, by color cuts.

  python prep_build.py <work folder> <build folder>

Canvas: the template's bust frame at model scale (2400×2400), so model = canvas + (300, -40).
Inputs from the work folder: 01_base_nohair.png (green background) and parts/ + parts.json (cut_parts.py).
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
T = json.load(open(os.path.join(ROOT, "chargen", "template", "template.json"), encoding="utf-8"))
work, out = sys.argv[1], sys.argv[2]
os.makedirs(os.path.join(out, "face"), exist_ok=True)

fx0, fy0, fx1, fy1 = T["frames"]["bust"]["box"]
CW, CH = fx1 - fx0, fy1 - fy0
bald = np.asarray(Image.open(os.path.join(work, "01_base_nohair.png")).convert("RGB")).astype(int)
H, W = bald.shape[:2]
S = CW / W
u8 = lambda m: m.astype(np.uint8)
k = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))
px = lambda name: [int(v) for v in (((T["anchors"][name][0] - fx0) / S), ((T["anchors"][name][1] - fy0) / S))]
P = json.load(open(os.path.join(work, "parts.json"), encoding="utf-8"))
green = (bald[..., 1] > 200) & (bald[..., 0] < 80) & (bald[..., 2] < 140)
dark = bald.max(axis=2) < 120
light = bald.min(axis=2) > 200
body = ~green


def despill(rgb):
    c = rgb.copy()
    c[..., 1] = np.minimum(c[..., 1], np.maximum(c[..., 0], c[..., 2]) + 10)
    return c


def save(path, rgb, mask):
    """Picture-px rgb + mask -> canvas-sized RGBA."""
    a = (mask > 0).astype(np.uint8) * 255 if mask.dtype == bool else mask.astype(np.uint8)
    im = Image.fromarray(np.dstack([despill(rgb), a]).astype(np.uint8), "RGBA").resize((CW, CH), Image.LANCZOS)
    im.save(path)


def part_mask(name):
    x0, y0, w, h = P[name]["px"]
    im = np.asarray(Image.open(os.path.join(work, "parts", name + ".png")).convert("RGBA")).astype(int)
    rgb = np.zeros((H, W, 3), int)
    a = np.zeros((H, W), np.uint8)
    rgb[y0:y0 + h, x0:x0 + w] = im[..., :3]
    a[y0:y0 + h, x0:x0 + w] = im[..., 3]
    return rgb, a


# head: skin and outline above the chin, connected to the nose
chin_y = px("chin")[1] + 8
head = body.copy()
head[chin_y:] = False
n, lab = cv2.connectedComponents(u8(head))
nx, ny = px("nose")
head = cv2.morphologyEx(u8(lab == lab[ny, nx]), cv2.MORPH_CLOSE, k(15)) > 0
head_rgb = bald.copy()

# eyes (_L = screen left = template eye_r)
for s, anc in (("L", "eye_r"), ("R", "eye_l")):
    ex, ey = px(anc)
    box = np.zeros((H, W), bool)
    box[ey - 60:ey + 55, ex - 90:ex + 90] = True
    irgb, ia = part_mask("iris_" + ("r" if s == "L" else "l"))
    irm = ia > 0
    walls = cv2.dilate(u8(dark & ~irm), k(3)) > 0
    n, lab = cv2.connectedComponents(u8((light | irm) & ~walls & box))
    white = cv2.morphologyEx(u8(lab == lab[ey, ex]), cv2.MORPH_CLOSE, k(7)) > 0
    lash = (cv2.dilate(u8(white), k(25)) > 0) & dark & box & ~white
    wy = np.where(white)[0]
    upper = lash & (np.arange(H)[:, None] < (wy.min() + wy.max()) / 2)
    lower = lash & ~upper
    save(os.path.join(out, "face", "20_eye_white_%s.png" % s), np.full((H, W, 3), 255), white)
    save(os.path.join(out, "face", "21_iris_%s.png" % s), irgb, irm)
    save(os.path.join(out, "face", "22_lash_upper_%s.png" % s), bald, upper)
    save(os.path.join(out, "face", "23_lash_lower_%s.png" % s), bald, lower)
    head_rgb[white | irm | upper | lower] = 255
    # brows: hidden under her bangs, but the build measures them; a short stroke in the lash color
    bx, by = px("brow_r" if s == "L" else "brow_l")
    m = np.zeros((H, W), np.uint8)
    cv2.ellipse(m, (bx, by + 6), (34, 8), 0, 200, 340, 1, 4, cv2.LINE_AA)
    save(os.path.join(out, "face", "13_brow_%s.png" % s), np.tile(np.array([55, 35, 35]), (H, W, 1)), m > 0)

# mouth line and nose: the dark pixels inside small boxes around the anchors
mx, my = px("mouth")
mbox = np.zeros((H, W), bool)
mbox[my - 25:my + 40, mx - 75:mx + 75] = True
mouth = mbox & head & (bald.min(axis=2) < 200)
save(os.path.join(out, "face", "14_mouth_line.png"), bald, mouth)
head_rgb[mbox & head & (bald.min(axis=2) < 245)] = 255
nbox = np.zeros((H, W), bool)
nbox[ny - 25:ny + 20, nx - 20:nx + 20] = True
nose = nbox & head & dark
save(os.path.join(out, "face", "12_nose.png"), bald, nose)
head_rgb[nose] = 255
save(os.path.join(out, "face", "10_head.png"), head_rgb, head)
save(os.path.join(out, "face", "11_ears.png"), bald, np.zeros((H, W), bool))

# neck and body
rest = body & ~head
shirt = cv2.morphologyEx(u8(rest & (bald[..., 0] > 180) & (bald[..., 1] < 110)), cv2.MORPH_CLOSE, k(9)) > 0
low = np.arange(H)[:, None] > (1500 - fy0) / S                     # arms below the sleeves go with the body
save(os.path.join(out, "face", "40_neck.png"), bald, rest & ~shirt & ~low)
save(os.path.join(out, "face", "41_body.png"), bald, shirt | (rest & low))

# whole-picture inputs
save(os.path.join(out, "01_base_nohair_3x.png"), bald, body)
save(os.path.join(out, "03_front_hair_3x.png"), bald, body)      # only satisfies the build; FRONT_ONLY replaces its diff
hrgb, ha = part_mask("hair")
save(os.path.join(out, "03b_front_hair_only_3x.png"), hrgb, ha)
hair_col = np.median(hrgb[(ha > 0) & (hrgb[..., 0] > 228)], axis=0).astype(int)
back = cv2.erode(u8(ha > 0), k(15)) > 0                             # flat, outline-free, shrunk: fills gaps behind the head
save(os.path.join(out, "04_back_hair_3x.png"), np.tile(hair_col, (H, W, 1)), back)
# accessories as build "extras": each one a canvas-sized <out>_placed.png, put right above the bangs (listed top first)
ACC = [("bell", "鈴"), ("bow_r", "リボン右"), ("tassel", "房"), ("bow_l", "リボン左"), ("catear_l", "猫耳L"), ("catear_r", "猫耳R")]
jobs, layers = {}, []
for i, (part, lname) in enumerate(ACC):
    if part not in P:
        continue
    rgb, a = part_mask(part)
    save(os.path.join(out, "x_%s_placed.png" % part), rgb, a)
    jobs["9%d" % i] = {"out": "x_" + part}
    layers.append({"name": lname, "job": "9%d" % i, "after": "前髪1", "path": "頭/ピン留め"})
physics = [
    {"id": "bowR", "label": "Big bow", "type": "cloth", "attach": "pin", "layers": ["リボン右"], "pivot": [0.5, 0.5], "gain": 0.5, "k": 150, "c": 12.5},
    {"id": "bowL", "label": "Small bow", "type": "cloth", "attach": "pin", "layers": ["リボン左"], "pivot": [0.8, 0.5], "gain": 0.4, "k": 150, "c": 12.5},
    {"id": "tassel", "label": "Tassel", "type": "pendulum", "attach": "pin", "layers": ["房"], "pivot": [0.5, 0.0], "hang": True, "gain": 1, "k": 80, "c": 4.6},
    {"id": "bell", "label": "Bell", "type": "pendulum", "attach": "pin", "layers": ["鈴"], "pivot": [0.5, 0.1], "hang": True, "gain": 0.8, "k": 90, "c": 5},
]
json.dump({"bang_shadow": {"opacity": 0}, "pad_top": 120, "view": {"cy": 830, "zoom": 0.85},
           "extras": {"jobs": jobs, "layers": layers, "physics": physics},
           "mouthVector": {"line": "#4a2a2a", "lineWidth": 3.5, "inside": ["#c94f5e", "#d45c68"], "tongue": "#ff8a92",
                           "teeth": "#ffffff", "teethMax": 16, "style": 2, "tongueLight": "#ff9aa0"},
           "talkDemo": "こんにちは。きょうも よろしくね。えへへ。みてくれて、ありがとー。"},
          open(os.path.join(out, "char.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", out)
