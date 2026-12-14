# Full-body rig (ported from Keshin2D-Unlimited)

Status, 2026-12-09: engine code ported into `js/avatar.js` (cloud session, no GPU, no own models).
Source: sa2kiryo/Keshin2D-Unlimited @ adfe117 (MIT, credited in `THIRD_PARTY_NOTICES.md`).
Every key below is opt-in: a model that doesn't set it moves and exports exactly as before.

## What landed

| Piece | Keys (in `model.json`) | Needs |
|---|---|---|
| Skirt physics | `physics[].type: "skirt"` (+ `rippleMul`, `phaseOffset`, `flareMul`, `vdown`) | skirt as its own layer, `attach: "body"`, pivot at the waist |
| Arm physics | `physics[].type: "arm"` (+ `inMax`, `side`, `turn`, `liftY`) | upper arm layer; forearm as a second layer with `parent` = upper arm and `at` = elbow |
| Bust physics (this fork) | `bust: {centers: [[x, y], [x, y]], r, heft, gain, layers}` (model px; `r` 280, `heft` 0.5, `gain` 1, `layers` シャツ and its clipped shades) | no new layers: a round area of the body layer around each center moves on its own spring (left and right a little out of tune, lower half moves more, soft limit 16% of `r`), driven by body and head motion. Tune gets "Bust bounce" (0-2) and "Bust weight (balloony ↔ hefty)" (0-1): balloony = fast, light, several bounces; hefty = slow, lags further, settles after one swing. Centers: the middle of each breast in model px (the body layer's `x, y` in model.json plus the point in its picture) |
| Arm pose and motion (this fork) | `arms: {rest, bend, idle, talk, breath, motion}` (degrees, + = toward the body) | needs arm physics; without `arms` nothing changes. Rest angle and elbow bend present an A-pose cut relaxed; idle sway, breathing and talking move the arms; Acts get Wave (W, models without hand art) and Shrug (Q); Tune gets an "Arm motion" slider (0-2, default `motion` or 1). `st_build.py --arms --arm-rest 12` writes it (bend 0.6 × rest) and draws the forearm over the body so the hand passes in front of the hips |
| Physics options (any type) | `at`, `anchorY`, `lenPx`, `k2`, `c2`, `flow`, `bendPow` | nothing |
| Full-body body | `bodyPivot` (px; must be < `yMax`) | body below the pivot fades out over 900 px, so feet stay planted |
| Hip sway | `tune.legSway` (0-2), `hipStatic`, `hipLean`, `legCurve` | `bodyPivot` |
| Body bounce | `bodyY: {up, down, pitchScale, lrDip, lrRef, shakeDip, nodKick, breath, f, d, noFade}` | `bodyPivot` |
| Legs | `legIK: {L: {thigh, shin, hip, knee, ankle, bendDir}, R: {...}, outK, kneeSquash}` | `bodyPivot`; thighs and shins as separate layers |
| Head spring | `headSpring: {f, d}` (e.g. `2.5`, `0.9`) | nothing (mouse/demo mode only) |

Chest physics also reacts to hip sway and bounce now (`stepPhys` takes `body.hip` and `body.by`).

## Deliberately not ported

- `bodyTurn3d`: Unlimited's cylinder turn. Our `bodyTwist` (3D-ish torso twist) already covers it, and is newer.
- `mouthShapes`, `camMouth`, `pinEyes`: the lip-sync / eye-calibration step, later.
- Unlimited's module split: we kept the single `avatar.js`.

## Building a rigged model (2026-12-09, after Muse's pilots)

Put the keys in the build's `char.json`, not in `model.json` (the build overwrites it). `build2.py` passes
`bodyPivot`, `bodyY`, `hipStatic`, `hipLean`, `legCurve`, `legIK`, `headSpring` through, and `tune` as a whole
(write every key: `{"yawMax": 10, "upMax": 5, "downMax": 5, "rollMax": 18, "depth": 1.0, "sway": 2.5, "legSway": 1}`).
Physics on a built layer (the skirt on シャツ) goes in `extras.physics` with `"base": true`. Arm layers and their physics come from `tools/classify.py arms` (NEW_CHARACTER.md, "Arms").

`"frame": "waist"` in `char.json` sets the body cut (`yMax` 3260), the view and `bodyPivot` 2360: the engine fades
the body out over 900 px below the pivot, so 2360 is the highest pivot whose fade ends exactly at the waist cut
(the cut edge stays still). `bust` and `bust_tall` have no pivot (the body turns about the cut, as before).

`legSway` is a panel slider ("Hip sway", in the creator settings) on full-body models only; other models' panels
and exports are unchanged. URL `legSway=` still works.

## What was checked (cloud, 2026-12-09, software render, no GPU)

- `tools/check_repo.py`: all ok (also fixed two stale `README.en.md` links that failed before this work).
- `regress.py shoot` + `compare`, kurage02 and chiwa, 64 poses each, old code vs new: no real difference.
  Only the 3 random `demo_*` shots differ (expected). A few 2-20 pixel specks (max 6 levels) showed up too, but
  repeat shoots showed they're renderer noise: the old code differs from itself the same way, and two fresh
  shoots of the new code match an old shoot pixel for pixel.
- `uicheck.mjs` kurage02 and chiwa: only the known no-GPU timing items fail ("画面が動き続ける" x2, and on kurage02
  sometimes "おまかせからマウスへ戻す"), exactly the same as on the old code.
- `usagi` (Unlimited's own model, NOT MIT: copied in locally, deleted after, never committed) loads in our viewer with no
  console errors. Full-body view `zoom=0.2&cx=1500&cy=3300`. Forced swing (`physPhi=0.25`) bends skirt + arms + forearms;
  looking down sinks the body with feet planted (bodyY); mouse-left moves torso/legs vs `legSway=0`, feet unchanged.

Not checked: how any of it *feels* in motion (needs a human, live), GPU render, our own models (not in git).
Recheck on WORKBENCH: `regress.py shoot` on our models (shiori-b etc.) before/after, same render mode.

## Local facts (from Muse, 2026-12-09)

- None of our local models has skirt/arm physics yet (only simplegal3: 2 `cloth` bows on `pin`), so nothing to preserve.
- First chest-physics subject: nieve-b3; Shiori second, after it works.
- `bust_tall` frame already exists in `chargen/template/template.json` (box [150,-340,2850,2360]): test it before a new frame.
  It only fixes the antler/antenna crop if `align_eyes` targets it (close-set eyes scale the head past the top).
- Critters: manual layer surgery is the main route for separate arms/skirt/chest; See-through for human gals.

## Decided (Crops, 2026-12-09)

1. Waist-up first: the `waist` frame. A `full` frame needs a wider canvas than 3000 px and separate leg layers.
2. `legSway` slider: yes, full-body models only (done).
3. First rig: WD4 (new gal, waist frame); nieve re-cut second, for chest physics.
