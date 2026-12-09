# Full-body rig (ported from Keshin2D-Unlimited)

Status, 2026-12-09: engine code ported into `js/avatar.js` (cloud session, no GPU, no own models).
Source: sa2kiryo/Keshin2D-Unlimited @ adfe117 (MIT, credited in `THIRD_PARTY_NOTICES.md`).
Every key below is opt-in: a model that doesn't set it moves and exports exactly as before.

## What landed

| Piece | Keys (in `model.json`) | Needs |
|---|---|---|
| Skirt physics | `physics[].type: "skirt"` (+ `rippleMul`, `phaseOffset`, `flareMul`, `vdown`) | skirt as its own layer, `attach: "body"`, pivot at the waist |
| Arm physics | `physics[].type: "arm"` (+ `inMax`, `side`, `turn`, `liftY`) | upper arm layer; forearm as a second layer with `parent` = upper arm and `at` = elbow |
| Physics options (any type) | `at`, `anchorY`, `lenPx`, `k2`, `c2`, `flow`, `bendPow` | nothing |
| Full-body body | `bodyPivot` (px; must be < `yMax`) | body below the pivot fades out over 900 px, so feet stay planted |
| Hip sway | `tune.legSway` (0-2), `hipStatic`, `hipLean`, `legCurve` | `bodyPivot` |
| Body bounce | `bodyY: {up, down, pitchScale, lrDip, lrRef, shakeDip, nodKick, breath, f, d, noFade}` | `bodyPivot` |
| Legs | `legIK: {L: {thigh, shin, hip, knee, ankle, bendDir}, R: {...}, outK, kneeSquash}` | `bodyPivot`; thighs and shins as separate layers |
| Head spring | `headSpring: {f, d}` (e.g. `2.5`, `0.9`) | nothing (mouse/demo mode only) |

Chest physics also reacts to hip sway and bounce now (`stepPhys` takes `body.hip` and `body.by`).

## Deliberately not ported

- `bodyTurn3d`: Unlimited's cylinder turn. Our `bodyTwist` (3D-ish torso twist) already covers it, and is newer.
- `legSway` as a panel slider: adding it to `TUNE` changes the panel and every model's export. It is read from
  `model.tune.legSway` (or URL `legSway=`) instead. Add a slider later, shown only for full-body models.
- `mouthShapes`, `camMouth`, `pinEyes`: the lip-sync / eye-calibration step, later.
- Unlimited's module split: we kept the single `avatar.js`.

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

## Open questions for Crops

1. Chargen frame: waist-up first (arms, chest, skirt top) or straight to full body (legs)?
   Waist-up needs `bodyPivot` set somewhere near the waist and enough canvas below it to fade.
2. Should `legSway` get a panel slider (full-body models only), and a `i18n.js` English string?
3. Which of our models gets the first rig: a new full-body gal from the new frame, or a re-cut of an existing one?
