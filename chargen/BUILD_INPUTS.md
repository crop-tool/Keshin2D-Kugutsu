# Feeding partsgen's build from chargen

What `pipeline.py model` (→ `partsgen/tools/build2.py`) reads, what chargen already knows, and the smallest input set for a working model. Read-only review of partsgen as of 2026-12-08; line numbers are for that state.

## 1. How the build runs

```
pipeline.py face  → eye.py (×2) + build.py   → <work>/eye/, <work>/face/*.png + face/manifest.json
pipeline.py model → build2.py                → <work>/model_out/ → models/<name>/
```

`build2.py` is the only stage that makes the model. It takes 7 positional args and a set of environment variables (`pipeline.py:432-473`):

```
CHARCFG=<char.json> [ENV...] python -I -X utf8 build2.py \
  <01_base_nohair_3x> <03_front_hair_3x> <04_back_hair_3x> <05_twintails_3x|none> <06_mouth_open_3x|none> <face dir> <out dir>
```

chargen can call it directly like that (no `partsgen/chars/<name>/` folder, no `--work` path rules), then copy `out/parts` and `out/model.json` into `models/<name>/` (what `pipeline.py:478-486` does).

**Coordinates.** Every input is on one "work canvas" (partsgen: the 3× upscale, 3072×4608). The build measures the bald head and maps canvas → model with `S = 1056 / (chin − head_top)`, `ox = 1500 − S·cx`, `oy = 111 − S·head_top` (`build2.py:636-637, 647-648, 684-687`; written to `model.json` `fit`). The canvas size is free; only the head's measured box matters.

**Left/right.** File suffix `_L` = screen left = the character's right = engine `R` (`build2.py:983`). Template `eye_r` ↔ partsgen `eyeL` / `20_eye_white_L`.

## 2. Inputs

### 2a. Positional images

| Input | Made by | Required? | If missing |
|---|---|---|---|
| `01_base_nohair_3x.png` (RGBA, transparent background) | draw 01 + upscale | **Yes** | `pipeline.py` exits (`:432`). An RGB file loads as fully opaque (`build2.py:19`), so the background becomes body. `build.py` and `eye.py` crash on RGB (`build.py:89`, `eye.py:356`). |
| `03_front_hair_3x.png` | draw 03 + upscale | **Yes** (pipeline checks it) | Exit. Only used for a hair-minus-bald diff with a **hard-coded pink hue** (`build2.py:608-611`). Red hair comes out empty. If `FRONT_ONLY` is set the diff is thrown away (`:631-634`), so a copy of 01 is fine. |
| `04_back_hair_3x.png` | draw 04 + upscale | **Yes** | Exit. Used as-is for layer `後ろ髪2` (`:642-644`). A fully transparent canvas is fine. |
| `05_twintails_3x.png` | draw 05 | No | Empty `後ろ髪1R/L`. |
| `06_mouth_open_3x.png` | — (old) | No | Empty `口内`/`舌`; the engine draws the mouth as a vector (`mouthVector`) from the mouth-line curve. This is the normal path now. |

### 2b. `face/` (made by `pipeline.py face`, i.e. `build.py` + `eye.py`)

Loaded at `build2.py:62-66`. A missing file becomes an empty layer (`part()`, `:36-40`). The **bold** ones must be non-empty: model curves are measured from their alpha, and an empty layer crashes at `cols.min()` (`:1596-1663`).

| File | Layer | Used for |
|---|---|---|
| **`10_head.png`** | 輪郭ベース | Head top, chin, centre → the whole model scale (`:636-648`); `curves.face` (face half-width per row); blush and shade masks. |
| **`20_eye_white_L/R.png`** | 白目R/L | `curves.eye*` U/L (upper and lower lid lines → blink). Also the size reference for `EYE_FRAME`. |
| **`21_iris_L/R.png`** | 瞳ベースR/L | `curves.eye*.iris` (centroid); blush position. |
| **`22_lash_upper_L/R.png`** | アイライン線R/L | `curves.eye*.lash` (its bottom edge). |
| **`14_mouth_line.png`** | 下唇線 | `curves.mouth` (centre line → vector mouth position and curve). |
| **`13_brow_L/R.png`** | 眉毛R/L | `curves.brow*` (centroid). |
| `23_lash_lower_*`, `24_eyelid_crease_*` | 下まつげ, 二重 | Drawn only. |
| `12_nose.png` | 鼻 | Drawn only. |
| `11_ears.png` (both ears in one file) | 耳R/L | Split at the head centre. Empty is fine (the cleanup at `:576-595` copes), but `EAR` needs it. |
| `40_neck.png`, `41_body.png` | 首, シャツ | Drawn. Empty neck is fine. |
| `17_lip.png` | リップ | Optional. |
| `manifest.json` → `notes.eye_L/eye_R` = `{box, iris_circle_in_box:[cx,cy,r]}` | — | Iris placement for `IRIS_BASE` (`:184-194`), and **required** for `key/` eyes (`:268`) and the eye-canvas pictures (`:221`). `eye_R` is measured in the mirrored picture: `cx_screen = box[2] − cx` (`:191`, `eye.py:386`). Everything else in the manifest is unused by build2. |

### 2c. Optional pictures (env vars, set when the file exists; `pipeline.py:86-90, 436-470`)

| File (in work) | Env | Adds |
|---|---|---|
| `03b_front_hair_only_3x` | `FRONT_ONLY` | Clean bangs layer 前髪1 (replaces the diff). **chargen's way in for hair.** |
| `09_bangs_only_3x` + `10_side_hair_only_3x` (both) | `BANGS_ONLY`, `SIDE_ONLY` | Side locks 前髪6/7, which sway more than the bangs; 03b becomes the under-layer 前髪2. |
| `11_neck_down_3x` | `NECKDOWN` | Re-cut neck and body from a full neck-down picture (neck hidden under the collar). |
| `12_hat_3x`, `13_ornament_3x` | `HAT`, `ORNAMENT` | Head-attached rigid layers (a hat with a swaying brim; a hair ornament). |
| `20_tears_3x`, `21_sweat_3x` | `TEARS`, `SWEAT` | Expression layers. |
| `30_iris_base`, `31_eye_frame` (one big eye, gen size) | `IRIS_BASE`, `EYE_FRAME` | Clean redrawn iris and eye frame, scaled onto the measured eye (`:152-213`). |
| `33_brow`, `35_ear`, `36_head` | `BROW`, `EAR`, `HEAD` | Clean redrawn brow, ear and head, fitted to the measured boxes (`:418-575`). |
| `22–25, 27_iris_*`, `26_tears_eye` | `IRIS_*`, `TEARS_EYE` | Iris variants (heart, star, …), one-eye tears. 26 also needs `_eyec_ref.json`. |
| `key/eye.json` + `key/eye_*.png`, `key/mouth.json` + `key/mouth_*.png` (from `keyshape.py`) | `KEY_DIR` | `keyEye` / `keyMouth`: blinks and mouth shapes drawn from sheets instead of deforming the base lines. The eye part needs `face/manifest.json`. |
| `hair/locks/hair_locks.json` (from `hairlocks.py` + `hairclumps.py`) | `HAIR_LOCKS` | Hair split into clumps (`hairClumps`), each bending on its own. Replaces 前髪*/後ろ髪2. |
| `<out>_placed.png` per `char.json` `extras.jobs` | `EXTRAS_DIR` | Extra layers (`after`/`replace`) and `physics` swingers (bells, ribbons, ears). |

### 2d. `char.json` keys build2 reads

All optional (defaults in brackets). The ones a flat-colour character will likely want:

- `mouthVector` [kurage02's pinks], `bang_shadow` [pink, 0.75; use `{"opacity": 0}` for cel shading], `shade` [kurage colours], `tune` [`yawMax 10 …`], `params` [`mouthForm −0.1, mouthWidth 0.85`] (`:1043-1082, 1665-1668`).
- `pad_top` [0]. Needed if anything sits above the top of the model (her cat ears reach model y≈−33). Also `view`.
- `frame` [none = body cut at 2360]: a model frame from `template.json` (`bust`, `bust_tall`, `waist`); sets `yMax` (the frame's bottom), `view` when not given, and `bodyPivot` when the frame has one. Added 2026-12-09.
- Empty measured layers (`白目`, `瞳ベース`, `アイライン線`, `下唇線`, `眉毛`) no longer crash the build: the curve comes from the other eye layers, else the template anchors (2026-12-09). `mouthVector: null` draws no mouth.
- `alpha_full` [off]. Set ~250 if generated alpha tops out at 254.
- `extras` (`jobs`/`layers`/`physics`/`pins`), `physics_tune`, `hair_rigid`, `hat`, `layer_order`.
- Fit fixes, only for generated cleanup pictures: `iris_scale`, `iris_dy`, `iris_mirror`, `brow_scale`, `ear_scale`, `head_fit_*`, `head_tone*`, `eye_frame.*`, `key_eye_*`, `key_mouth_scale`, `*_shift`, `neck_*`.
- Passed straight into `model.json` (`:1821`): `browAmp, lashOver, expr, castShadow, headDrop, hairColor, hands, acts, …`. Also `talkDemo`, `mouthShapes`, `eyeTune`, `keyEyeRest`.

The `face` stage (not build2) reads: `eyeL`/`eyeR` (box + polylines; R in mirrored coords), `build.seed_head/seed_neck/brow_L/brow_R/nose/mouth`, and the colour thresholds `tone_*`, `skin_*`, `iris_hue`, `iris_circle`, `eye_*`, `ear_ymax`, `neck_ymax`, `lip`.

## 3. What chargen already knows (and partsgen re-derives)

| partsgen step | Derives | chargen already has |
|---|---|---|
| Stage 4 by hand: `grid.py` zooms → `eyeL/eyeR` boxes, polylines, `build.*` boxes and seeds (WORKFLOW stage 4) | Where the eyes, brows, nose and mouth are | `template.json` anchors and frames (`eye_r`, `brow_r`, `mouth`, …). Mirror `_r` for `_l`. |
| `eye.py` iris search by hue + circle fit (`eye.py:58-84`) | Iris centre and radius | Iris centres (`align_eyes.py` puts them on `eye_r`/`eye_l` anchors); `parts.json` iris boxes give the radius. Write `iris_circle` or the manifest directly. |
| `build.py` head/neck/ear/body split by skin-tone flood fill (`build.py:96-149`) | Region masks | Flat colours: one exact colour key per region, plus the template torso/chin line. |
| `build.py` brow/nose/mouth unmixing against estimated skin (`build.py:63-78, 167-175`) | Feature layers | Flat colours: exact colour cuts, no unmixing needed. |
| `pipeline.py eyec_ref` (`:164-185`), `extra_ref` → `_ref_62.json` | Crop boxes for eye and mouth sheets | `frames.eye_r` / `frames.mouth` are already 3:2 boxes. Write `_eyec_ref.json` (`{"box", "center"}`) and `_ref_62.json` (`{"box"}`) from them, in canvas coords. |
| `upscale.py` on every picture (WORKFLOW stage 3) | 3× canvas | Not needed for flat art: cut at gen size, scale the masks (nearest) or the RGBA (Lanczos) onto the canvas. |
| build2 head measure → `S, ox, oy` (`:636-687`) | Canvas → model fit | Known in principle: bust px → model = `(300 + 2.34375·x, −40 + 2.34375·y)`. **Keep this one**: the engine assumes a 1056 px head, and a character's head won't exactly match kurage02's. Check that the printed `scale` is ≈ 1/canvas-scale; if it drifts, her head differs from the template. |

**Recommended canvas:** the bust frame at model scale, 2400×2400, so `model = canvas + (300, −40)` and S ≈ 1. partsgen's morphology sizes and area thresholds are tuned for a head about 1350 px tall; 1056 is close enough. Name the files `*_3x.png` anyway; the names are fixed.

## 4. Smallest working set (flat-colour character)

Goal: the face turns, the eyes blink, the mouth lip-syncs, the hair sways. No generated pictures at all.

```
work/
  01_base_nohair_3x.png     bald base, RGBA, background keyed out
  03_front_hair_3x.png      copy of 01 (only satisfies pipeline; diff discarded)
  03b_front_hair_only_3x.png  all front hair (→ FRONT_ONLY → 前髪1)
  04_back_hair_3x.png       back hair, or fully transparent
  face/10_head 11_ears 12_nose 13_brow_L/R 14_mouth_line
       20_eye_white_L/R 21_iris_L/R 22_lash_upper_L/R 23_lash_lower_L/R
       40_neck 41_body .png   (all canvas-sized RGBA)
  face/manifest.json        {"notes": {"eye_L": {...}, "eye_R": {...}}}
char.json                   {"bang_shadow": {"opacity": 0}, "mouthVector": {...her colours}, "pad_top": 100}
```

How each motion works with only this:
- **Face turn:** the engine deforms the layers around `curves.face` (from 10_head) and the head box.
- **Blink:** with no `key/`, the engine closes the eyes by moving the upper lash down to the lower lid line (`curves.eye*` from 白目 + アイライン線).
- **Lip-sync:** the vector mouth (`mouthVector`) is drawn on `curves.mouth` (from 下唇線). 06 and the mouth sheets aren't needed.
- **Hair sway:** 前髪1 sways as "bangs"; 後ろ髪2 as back hair (`js/avatar.js:1316-1320, 1872`).

What chargen must make itself, since `pipeline.py face` won't work on simplegal: `build.py` and `eye.py` assume a tinted skin. `skinlike_mask` hard-codes `G<240, B<243, R−G>…` (`common.py:52`), and the head flood asserts its seed is skin-toned (`build.py:103-108`). Her pure-white skin fails both. With flat colours, cutting these layers by colour is easier and more exact anyway:
- Head = skin ∪ outline, above the chin line, minus the ears. Neck = skin below the chin, above the shirt. Body = the rest. Eye white = the white inside the eye frame; iris = cyan; upper lash = dark, above the white's mid-line; lower lash = dark, below it.
- Brows, nose and the mouth line: the dark pixels inside the template frames.
- The manifest: the iris circle from the cyan disc (centre and half-width) in eye-box coords; the R eye mirrored.

**Optional extras, roughly in order of value for her:**

| Add | Gives | Cost |
|---|---|---|
| Split 03b into `09_bangs_only` + `10_side_hair_only` (e.g. at chin height) | Long side hair swings more than the bangs | Free (cut). |
| `extras` with `_placed.png` + `physics` (bell, tassel, bows), or `13_ornament` (bows) | Swinging bell and bows | Free. Every `extras.jobs` entry needs a dummy `ref: {"name": …}` or `pipeline.py` crashes (`pipeline.py:118-123`); build2 itself only reads `out`. |
| Cat ears as `extras` `after: "前髪1"` (or `12_hat`) | Ears move with the head over the hair | Free. Needs `pad_top`. |
| Real back hair (hidden part) in 04 | No holes behind the head when it turns | 1 Qwen inpaint (NOTES: placeholder + "finish it"). |
| `key/` from eye1/eye2 and mouth1/mouth2 sheets | Hand-drawn blink, expressions, mouth shapes | 4 sheet generations + `keyshape.py`. Needs the manifest and `_eyec_ref.json` / `_ref_62.json`. |
| `30_iris_base`, `31_eye_frame`, `36_head` | Cleaner eye and head edges | Mostly not needed for flat art: colour cuts are already clean. |
| `hair_locks.json` (clumps) | Per-clump bending | Large (hairdraw design/parts/draw/locks, 30+ min). A hand-written `hair_locks.json` from colour-region splits is possible (format: the `man[...]` entries written in `hairlocks.py` around lines 450–565). |

## 5. Inefficiencies worth cutting

1. **`build.py` computes layers nobody reads.** The hair diff, ribbon detection and front/side/back split (`build.py:237-324`) and the placeholder mouth inside and tongue (`:326-340`) are written to `face/`, but build2 loads only the list at `build2.py:62-66`. Nothing else in partsgen reads `30_hair_front`, `31_hair_side`, `32_hair_back`, `34_ribbons`, `15_mouth_inside` or `16_tongue`. This is also the only reason `face` needs `00_base_3x` (plus the recompose check at `:373-382`). `skip_hair_diff` turns part of it off; the mouth part has no switch.
2. **build2 always diffs 03 against 01 with a pink-only hue test** (`build2.py:598-629`), even when `FRONT_ONLY`, `BANGS_ONLY` or `HAIR_LOCKS` replace the result, and `pipeline.py:432` requires 03 regardless. Any non-pink hair yields an empty front layer.
3. **Dead full-canvas arrays:** `cut`/`wgt` (`build2.py:638-639`) are never used. `wgt` is a full-canvas float32 (~57 MB at 3072×4608).
4. **Every layer is held as full-canvas float32** (`part()` `:36-40`, `_place` `:85-93`, `EMPTY` `:703`). On a 3× canvas that's ~230 MB per layer (RGB + alpha), with 20–40 layers alive. A 2400² canvas cuts this to roughly 40%; cropping to bounding boxes would cut it far more.
5. **The 3× upscale step** (WORKFLOW stage 3, about 1.5 min per 10 pictures) exists to sharpen painted art for the colour thresholds. For flat colours it adds nothing.
6. **The face location is manual** (stage 4: `probe.py` colours, `grid.py` boxes, seeds and polylines in char.json, then rerun until masks look right). The template makes all of it computable.
7. **Iris positions are measured twice:** circle-fit in `eye.py`, then re-centred vertically in build2 when `EYE_FRAME` is used (`build2.py:199-205`), because the fit drifts. chargen knows the centre.
8. **`pipeline.py model` couples to `partsgen/chars/<name>/char.json` and a kenv work folder** (`pipeline.py:105-131`). That's fine for partsgen, but chargen is simpler calling build2 directly, as in §1.

None of these are wrong for partsgen's painted-art path. Items 1–3 are safe cleanups behind switches; 4 is a larger refactor. chargen avoids 1, 2, 5, 6 and 7 by writing `face/` and the hair files itself.

## Not verified

This is from reading the code. Nothing was run: no `face` or `model` on simplegal, and no partsgen code was changed. The minimal set in §4 is what the code paths imply; the first real run should confirm that build2 doesn't trip on the copied 03 or a transparent 04, and that the printed `scale` is near 1.
