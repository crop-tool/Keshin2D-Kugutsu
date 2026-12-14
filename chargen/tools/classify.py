"""Use the layer classifier (chargen/workflows/classifier.json, Qwen-Edit + Spine2D LoRA) for arm layers.

  python classify.py pieces <classifier run> <picture> <out folder>
      Cuts every piece out of the sheet by its box color, places each on the picture (features, then the outline),
      and writes piece_NN.png (sheet crop), placed_NN.png (picture-sized mask) and pieces.json + a contact sheet.
  python classify.py arms <pieces folder | outline> <picture> <build folder> [--elbow 0.42]
      After st_build.py: the two placed pieces that land beside the torso become arms. Each arm is cut pixel-exact
      from the picture inside its placed outline, split at the elbow into upper arm and forearm (extras with arm
      physics: shoulder pivot, forearm parented at the elbow, attach body), and taken out of the body layer (the
      shoulder joint is filled underneath, so the arm can swing without a hole).

`arms outline` skips the classifier: for arms held away from the body (A-pose), each arm is cut off at its armpit
(the deepest notch in the outline). Use it whenever there is background between arm and body below the armpit.

The sheet's pieces are repainted and may be re-posed, so they are only used to find the outline; the pixels come
from the picture. The box colors vary from run to run: a piece's role comes from where it lands.
"""
import argparse
import json
import os

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
T = json.load(open(os.path.join(ROOT, "chargen", "template", "template.json"), encoding="utf-8"))
ell = lambda n: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n))


def rgb(p):
    return np.asarray(Image.open(p).convert("RGB"))


def silhouette(pic):
    g = pic.astype(int)
    return ~((g[..., 1] - np.maximum(g[..., 0], g[..., 2]) > 60) & (g[..., 1] > 120))


def sheet_pieces(sheet):
    """Box backgrounds are large flat saturated areas; pieces are what sits on them."""
    hsv = cv2.cvtColor(sheet, cv2.COLOR_RGB2HSV)
    flat = (hsv[..., 1] > 150) & (hsv[..., 2] > 150)
    q = (hsv[..., 0].astype(int) // 12) * flat                        # hue bins of the saturated pixels
    pieces = []
    for b in np.unique(q[flat]):
        n, lab, st, _ = cv2.connectedComponentsWithStats((flat & (q == b)).astype(np.uint8))
        for i in range(1, n):
            x, y, w, h, area = st[i]
            if area < 0.02 * sheet.shape[0] * sheet.shape[1]:
                continue
            box = np.zeros(flat.shape, bool)
            box[y:y + h, x:x + w] = True
            bg = cv2.morphologyEx((lab == i).astype(np.uint8), cv2.MORPH_CLOSE, ell(5)) > 0
            fg = box & ~bg
            fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, ell(5)) > 0
            fg[y:y + 4, :] = fg[y + h - 4:y + h, :] = False
            fg[:, x:x + 4] = fg[:, x + w - 4:x + w] = False
            m, lb, s2, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8))
            for j in range(1, m):
                if s2[j, 4] >= 1500:
                    pieces.append({"box": [int(x), int(y), int(w), int(h)], "hue": int(b) * 12 * 2, "mask": lb == j})
    return pieces


def place(sheet, piece, pic, sil):
    """Similarity transform sheet -> picture for one piece: SIFT matches + RANSAC, scored by outline overlap."""
    sift = cv2.SIFT_create()
    m8 = piece.astype(np.uint8) * 255
    k1, d1 = sift.detectAndCompute(cv2.cvtColor(sheet, cv2.COLOR_RGB2GRAY), cv2.dilate(m8, ell(9)))
    k2, d2 = sift.detectAndCompute(cv2.cvtColor(pic, cv2.COLOR_RGB2GRAY), cv2.dilate(sil.astype(np.uint8) * 255, ell(9)))
    if d1 is None or d2 is None or len(k1) < 6:
        return None
    good = [a for a, b in cv2.BFMatcher().knnMatch(d1, d2, k=2) if a.distance < 0.8 * b.distance]
    if len(good) < 6:
        return None
    src = np.float32([k1[g.queryIdx].pt for g in good])
    dst = np.float32([k2[g.trainIdx].pt for g in good])
    M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=6, maxIters=5000)
    if M is None:
        return None
    s = float(np.hypot(M[0, 0], M[1, 0]))
    if not 0.4 < s < 2.5:
        return None
    warped = cv2.warpAffine(m8, M, (pic.shape[1], pic.shape[0]), flags=cv2.INTER_NEAREST) > 0
    if not warped.any():
        return None
    inside = float((warped & sil).sum()) / warped.sum()
    return {"M": M.tolist(), "scale": round(s, 3), "inliers": int(inl.sum()), "inside": round(inside, 3), "mask": warped}


def cmd_pieces(a):
    sheet = rgb(os.path.join(a.run, "sheet.png"))
    pic = rgb(a.picture)
    if sheet.shape != pic.shape:
        sheet = np.asarray(Image.fromarray(sheet).resize((pic.shape[1], pic.shape[0]), Image.LANCZOS))
    sil = silhouette(pic)
    os.makedirs(a.out, exist_ok=False)
    out, tiles = [], []
    for i, p in enumerate(sheet_pieces(sheet)):
        ys, xs = np.where(p["mask"])
        crop = np.dstack([sheet, p["mask"].astype(np.uint8) * 255])[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        Image.fromarray(crop, "RGBA").save(os.path.join(a.out, "piece_%02d.png" % i))
        r = place(sheet, p["mask"], pic, sil)
        rec = {"piece": i, "box": p["box"], "hue": p["hue"], "area": int(p["mask"].sum())}
        if r and r["inside"] > 0.6:
            Image.fromarray(r.pop("mask").astype(np.uint8) * 255).save(os.path.join(a.out, "placed_%02d.png" % i))
            rec.update(r)
            ov = pic.copy()
            ov[cv2.imread(os.path.join(a.out, "placed_%02d.png" % i), 0) > 0] //= 2
            tiles.append(ov)
        print("piece %02d hue %3d area %6d: %s" % (i, p["hue"], rec["area"], ("placed, scale %.2f, %d inliers, %.0f%% on the character" % (r["scale"], r["inliers"], 100 * r["inside"])) if "M" in rec else "not placed"))
        out.append(rec)
    json.dump(out, open(os.path.join(a.out, "pieces.json"), "w", encoding="utf-8"), indent=1)
    if tiles:
        sm = [np.asarray(Image.fromarray(t).resize((t.shape[1] // 3, t.shape[0] // 3))) for t in tiles]
        Image.fromarray(np.hstack(sm)).save(os.path.join(a.out, "placed_sheet.png"))


def arm_axis(m):
    ys, xs = np.where(m)
    pts = np.c_[xs, ys].astype(float)
    c = pts.mean(0)
    v = np.linalg.svd(pts - c, full_matrices=False)[2][0]
    if v[1] < 0:
        v = -v                                                          # pointing down the arm
    t = (pts - c) @ v
    return c, v, t, pts


def snap(m, sil, reach=48):
    """Move and turn a placed mask a little so its outline lies on the silhouette's edges (chamfer distance)."""
    H, W = sil.shape
    edge = cv2.Canny(sil.astype(np.uint8) * 255, 50, 150)
    dist = cv2.distanceTransform((edge == 0).astype(np.uint8), cv2.DIST_L2, 5)
    ys, xs = np.where(m)
    cx, cy = xs.mean(), ys.mean()
    best = (1e9, None)
    for ang in range(-10, 11, 2):
        R = cv2.getRotationMatrix2D((cx, cy), ang, 1.0)
        mr = cv2.warpAffine(m.astype(np.uint8), R, (W, H), flags=cv2.INTER_NEAREST)
        oy, ox = np.where(cv2.morphologyEx(mr, cv2.MORPH_GRADIENT, ell(3)) > 0)
        for dy in range(-reach, reach + 1, 4):
            for dx in range(-reach, reach + 1, 4):
                yy, xx = oy + dy, ox + dx
                ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
                if ok.mean() < 0.95:
                    continue
                d = float(np.minimum(dist[yy[ok], xx[ok]], 30).mean())
                if d < best[0]:
                    best = (d, (R, dx, dy))
    if best[1] is None:
        return m, 1e9
    R, dx, dy = best[1]
    R = R.copy(); R[:, 2] += [dx, dy]
    return cv2.warpAffine(m.astype(np.uint8), R, (W, H), flags=cv2.INTER_NEAREST) > 0, best[0]


def extend_up(arm, sil, side):
    """Pieces often start at the elbow: follow the silhouette's outer edge up to the shoulder (where it turns
    inward) and add a strip of the arm's width along it."""
    ys, xs = np.where(arm)
    y0 = ys.min()
    widths = [int((arm[y]).sum()) for y in range(y0, y0 + max(int(0.15 * (ys.max() - y0)), 3))]
    w = max(int(1.15 * np.median(widths)), 8)                              # the arm's width near its top, not one row
    out = arm.copy()
    prev, y = None, y0 - 1
    while y > 0:
        xr = np.where(sil[y])[0]
        if not len(xr):
            break
        xo = xr.min() if side == "L" else xr.max()
        if prev is not None and abs(xo - prev) > 6:                        # the edge turns over the shoulder
            break
        lo, hi = (xo, xo + w) if side == "L" else (xo - w, xo)
        out[y, max(lo, 0):min(hi, sil.shape[1])] = True
        if y % 4 == 0:
            prev = xo
        y -= 1
    return out & sil, y0 - y


def outline_arms(sil, cx, chin, pic=None):
    """Arms held well away from the body (A-pose), without the classifier: each armpit is the deepest notch in the outline
    on its side below the chin; the arm is what lies past a line through it, across the arm, joined to the fingertips.
    Arms that touch the body down to the hips (sleeves against the chest) are not found this way: tried and dropped
    (see NOTES.md, the librarian)."""
    H, W = sil.shape
    n, lab, st, _ = cv2.connectedComponentsWithStats(sil.astype(np.uint8))
    body = lab == 1 + int(np.argmax(st[1:, 4]))
    cnts, _ = cv2.findContours(body.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea)
    d = cv2.convexityDefects(c, cv2.convexHull(c, returnPoints=False))
    pick = {}
    for side in ("L", "R"):
        best = None
        for s0, e0, f0, depth in d.reshape(-1, 4):
            fx, fy = c[f0][0]
            if fy < chin or (fx < cx) != (side == "L") or depth / 256 < 20:
                continue
            if best is None or depth > best[3]:
                best = (s0, e0, f0, depth)
        if best is None:
            continue
        s0, e0, f0, depth = best
        a = c[f0][0].astype(float)
        ends = [c[s0][0].astype(float), c[e0][0].astype(float)]
        tip = max(ends, key=lambda q: abs(q[0] - cx) + 0.2 * q[1])           # the hand: farther out (and lower)
        v = (tip - a) / np.linalg.norm(tip - a)
        yy, xx = np.mgrid[0:H, 0:W]
        t = (xx - a[0]) * v[0] + (yy - a[1]) * v[1]
        m = body & (t > 3)                                                   # past the line through the armpit
        k, lb = cv2.connectedComponents(m.astype(np.uint8))
        ti = lb[int(tip[1]), int(tip[0])] or lb[np.clip(int(tip[1]) - 3, 0, H - 1), np.clip(int(tip[0]), 0, W - 1)]
        if not ti:
            continue
        arm = lb == ti
        if arm.sum() > 0.25 * body.sum():
            print("arm %s: the cut through the armpit took %d%% of the body; skipped" % (side, 100 * arm.sum() // body.sum()))
            continue
        pick[side] = ({"piece": -1, "armpit": [int(a[0]), int(a[1])], "depth": round(depth / 256, 1)}, arm)
        print("arm %s: armpit (%d, %d), notch %d px deep" % (side, a[0], a[1], depth / 256))
    return pick

def search_arms(pdir, recs, sil, cx, chin):
    """Arms from the feature-placed pieces: long, within about 60° of hanging straight down, below the chin, beside the face. A missing side is the
    other arm mirrored across the body's middle. Each is snapped onto the picture's outline."""
    H, W = sil.shape
    cands = []
    for r in recs:
        if "M" not in r or r["inside"] < 0.85:
            continue
        m = cv2.imread(os.path.join(pdir, "placed_%02d.png" % r["piece"]), 0) > 0
        c, v, t, _ = arm_axis(m)
        length, ys = t.max() - t.min(), np.where(m)[0]
        if length > 4 * m.sum() / max(length, 1) and abs(v[1]) > 0.5 and ys.min() > chin and abs(c[0] - cx) > 0.1 * W:
            cands.append((length, r, m, "L" if c[0] < cx else "R"))
    pick = {}
    for length, r, m, side in sorted(cands, key=lambda z: -z[0]):           # the longest: whole arms over forearms
        if side not in pick:
            pick[side] = (dict(r), m)
    rows = sil[int(chin):int(chin + 0.3 * H)]
    mid = float(np.median([np.where(row)[0].mean() for row in rows if row.any()]))   # the body's middle
    for side, other in (("L", "R"), ("R", "L")):
        if side not in pick and other in pick:
            r, m = pick[other]
            pick[side] = (dict(r, mirrored=True), np.ascontiguousarray(np.roll(m[:, ::-1], int(round(2 * mid - (W - 1))), axis=1)))
    for side in list(pick):
        r, m = pick[side]
        m2, d = snap(m, sil)
        r["snap"] = round(d, 1)
        pick[side] = (r, m2)
        print("arm %s: piece %d%s, outline off by %.1f px on average after snapping" % (side, r["piece"], " (mirrored)" if r.get("mirrored") else "", d))
    return pick

def cmd_arms(a):
    pic = rgb(a.picture)
    H, W = pic.shape[:2]
    sil = silhouette(pic)
    recs = [] if a.pieces == "outline" else json.load(open(os.path.join(a.pieces, "pieces.json"), encoding="utf-8"))
    char = json.load(open(os.path.join(a.build, "char.json"), encoding="utf-8"))
    fx0, fy0, fx1, fy1 = T["frames"][char["frame"]]["box"]
    CW, CH = fx1 - fx0, fy1 - fy0
    al = char.get("align", {})                                           # align_eyes.py shrank her to fit (st_build.py passes it on)
    f, fc = al.get("fit", 1), al.get("fit_center", [0, 0])
    cx = (fc[0] + f * (T["anchors"]["nose"][0] - fc[0]) - fx0) * W / CW  # face center, picture px
    chin = (fc[1] + f * (T["anchors"]["chin"][1] - fc[1]) - fy0) * W / CW
    pick = outline_arms(sil, cx, chin, pic) if a.pieces == "outline" else search_arms(a.pieces, recs, sil, cx, chin)
    if not pick:
        raise SystemExit("no piece fits an arm in the picture")
    S = CW / W
    save = lambda path, im: Image.fromarray(np.clip(im, 0, 255).astype(np.uint8), "RGBA").resize((CW, CH), Image.LANCZOS).save(path)
    body_p = os.path.join(a.build, "face", "41_body.png")
    body = np.asarray(Image.open(body_p).convert("RGBA").resize((W, H), Image.LANCZOS)).astype(np.uint8).copy()
    ex = char.setdefault("extras", {})
    if not isinstance(ex, dict):
        ex = char["extras"] = {}
    ex.setdefault("jobs", {}); ex.setdefault("layers", []); ex.setdefault("physics", [])
    allarm = np.zeros((H, W), bool)
    for side, (r, m) in sorted(pick.items()):
        if a.pieces == "outline":
            arm, grown = m, 0                                                # the picture's own outline, shoulder to hand
        else:
            arm = cv2.dilate(m.astype(np.uint8), ell(7)) > 0
            arm &= sil
            n, lab, st, _ = cv2.connectedComponentsWithStats(arm.astype(np.uint8))
            arm = lab == 1 + int(np.argmax(st[1:, 4]))
            arm, grown = extend_up(arm, sil, side)
        if grown > 8:
            print("arm %s: extended %d px up to the shoulder" % (side, grown))
        rest = (body[..., 3] > 128) & ~arm & ~allarm
        thin = rest & (cv2.dilate(arm.astype(np.uint8), ell(17)) > 0) & ~(cv2.dilate(cv2.morphologyEx(rest.astype(np.uint8), cv2.MORPH_OPEN, ell(13)), ell(3)) > 0)
        arm |= thin                                                          # slivers of arm edge the outline missed
        c, v, t, pts = arm_axis(arm)
        t0, t1 = t.min(), t.max()
        te = t0 + a.elbow * (t1 - t0)
        tt = np.full((H, W), -1e9)
        tt[pts[:, 1].astype(int), pts[:, 0].astype(int)] = t
        upper, fore = arm & (tt < te + 6), arm & (tt >= te - 6)            # a little overlap at the elbow
        sh = c + v * (t0 + 0.06 * (t1 - t0))                                # shoulder pivot, just inside the top
        el = c + v * te
        names = {"upper": "腕%s上" % side, "fore": "腕%s下" % side}
        for part, msk in (("upper", upper), ("fore", fore)):
            im = np.dstack([pic, msk.astype(np.uint8) * 255])
            save(os.path.join(a.build, "x_arm%s_%s_placed.png" % (side, part)), im)
            job = "7%d" % (len(ex["jobs"]) % 10)
            while job in ex["jobs"]:
                job = str(int(job) + 1)
            ex["jobs"][job] = {"out": "x_arm%s_%s" % (side, part)}
            ex["layers"].append({"name": names[part], "job": job, "after": "シャツ", "path": "体/腕"})
        ys, xs = np.where(upper)
        yf, xf = np.where(fore)
        rel = lambda p, xx, yy: [round((p[0] - xx.min()) / max(np.ptp(xx), 1), 3), round((p[1] - yy.min()) / max(np.ptp(yy), 1), 3)]
        sgn = -1 if side == "L" else 1
        ex["physics"] += [
            {"id": "arm" + side, "label": "腕（画面%s）" % ("左" if side == "L" else "右"), "type": "arm", "attach": "body",
             "layers": [names["upper"]], "pivot": rel(sh, xs, ys), "side": sgn},
            {"id": "fore" + side, "label": "前腕（画面%s）" % ("左" if side == "L" else "右"), "type": "arm", "attach": "body",
             "parent": "arm" + side, "layers": [names["fore"]], "pivot": rel(el, xf, yf), "side": sgn},
        ]
        allarm |= arm
        print("arm %s: piece %d, %d px, shoulder (%.0f, %.0f), elbow (%.0f, %.0f) picture px" % (side, r["piece"], arm.sum(), sh[0], sh[1], el[0], el[1]))
    # body without the arms; under each arm's top (the shoulder joint) the body is filled instead of cut
    top = np.zeros((H, W), bool)
    for side, (r, m) in pick.items():
        arm = allarm & (cv2.dilate(m.astype(np.uint8), ell(9)) > 0)
        c, v, t, pts = arm_axis(arm)
        tt = np.full((H, W), 1e9)
        tt[pts[:, 1].astype(int), pts[:, 0].astype(int)] = t
        top |= arm & (tt < t.min() + 0.22 * (t.max() - t.min()))
    cut = allarm & ~top
    fill = top & (body[..., 3] > 0)
    body[cut, 3] = 0
    if fill.any():
        edge = cv2.dilate((~sil).astype(np.uint8), ell(15)) > 0             # the outline would darken the fill
        hole = fill | (edge & (cv2.dilate(fill.astype(np.uint8), ell(41)) > 0)) | ((body[..., 3] < 128) & (cv2.dilate(fill.astype(np.uint8), ell(41)) > 0))
        painted = cv2.inpaint(np.ascontiguousarray(body[..., :3]), hole.astype(np.uint8), 9, cv2.INPAINT_TELEA)
        body[fill, :3] = painted[fill]                                       # only the filled joint changes
    Image.fromarray(body, "RGBA").resize((CW, CH), Image.LANCZOS).save(body_p)
    json.dump(char, open(os.path.join(a.build, "char.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("body: %d arm px cut, %d px at the shoulders filled" % (cut.sum(), fill.sum()))


ap = argparse.ArgumentParser()
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("pieces"); p.add_argument("run"); p.add_argument("picture"); p.add_argument("out")
p = sub.add_parser("arms"); p.add_argument("pieces"); p.add_argument("picture"); p.add_argument("build")
p.add_argument("--elbow", type=float, default=0.42, help="where the elbow is, from shoulder (0) to the fingertips (1)")
a = ap.parse_args()
cmd_pieces(a) if a.cmd == "pieces" else cmd_arms(a)

# steps.log in the work folder: this command, so a rebuild repeats the same flags
import subprocess, sys, time  # noqa: E401,E402
with open(os.path.join(os.path.dirname(os.path.abspath(a.build if a.cmd == 'arms' else a.out)), "steps.log"), "a", encoding="utf-8") as _f:
    _f.write("%s  [%s] python %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), subprocess.list2cmdline(sys.argv)))
