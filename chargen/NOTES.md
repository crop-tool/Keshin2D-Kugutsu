# Notes

## 2026-12-08: first test, "simple gal" (`partsgen/chars/image-0c66edd5.png`)

Server: ICEBOX Forge Neo (`partsgen/forge.json`), Qwen-Image-Edit-2511 (the file is named `Qwen_Image_Edit-Q4_K_M.gguf`; the name doesn't say 2511). About 200 s per 1024² picture. Work files: `chargen/work/simplegal/` (not in git).

**Two pictures in one call didn't work.** The input was `template/guides/base.png` plus her picture as a design reference, with "draw her onto the figure, keep its framing". 1 of 3 came back as the bare template. 2 of 3 pasted her semi-transparently over it (the mannequin's outlines showed through her face), bigger and about 190 px lower than the template. The second picture goes in through partsgen's ImageStitch workaround, and the gray figure was treated as content to keep, not as a guide.

**What got her right: align her ourselves, then send one picture.**
1. Found her iris centers by color (her irises are the only cyan): (489.5, 407.0) and (647.3, 382.0) in her 1152×731 picture.
2. `tools/align_eyes.py design.png aligned.png 489.5 407.0 647.3 382.0`: scale 1.092, rotation 9.0° (undoes her head tilt), eyes exactly on the template anchors.
3. One-picture edit: "complete her neck and shoulders in a simple top; keep the head exactly as it is" (`00_base_aligned_prompt.txt`).

Result (`00_base_aligned_1..3.png`, about 127 s each): the head stayed where it was put in all 3, so the eyes stay on the anchors. Qwen did not draw the top and barely drew the shoulders. #1 completed the cut-off ears but dropped the bow. #2 changed almost nothing and lost an ear. #3 is the best: ears completed, bow and bell kept, collarbones drawn, still no top.

**Body (second pass on #3, `body.py`, `body_fill.py` in the work folder).** All passes inpaint with a mask from y=545 down, so the head can't change (measured: 0.0 change above the mask). About 125 s each.
1. Masked area left white: Qwen keeps it white. Barely any change (`00_base_body_1`).
2. The template's gray torso pasted into the empty area: Qwen draws bare shoulders and collarbones and ignores "red top" (`00_base_body_ph_1`).
3. Gray torso plus a flat red block: a top appears, but the placeholder's outer edges stay (`00_base_body_phred_1`).
4. **What worked:** fill the chest of #2's own body outline with flat red (outlines thickened first, or the fill leaks through gaps), then "redraw the red placeholder as a simple red top" (`00_base_body_fill_1`): a T-shirt with neckline, sleeves and folds, in her style.

So Qwen-Edit follows shapes and colors far more than words for what to add. Give it a rough flat-color placeholder and ask it to finish it.

Flaw: a faint seam at y≈545 across her lower face and hair, where the mask starts (above her chin). Start the mask just under the chin.

Seam fixed: rebuilt the input with the untouched head down to y=640 and masked from y=622 (just under her neck shadow; her chin line is at y=579) → `00_base.png` (= `00_base_body_fill_m622_1`).

**Bald base (`01_base_nohair`): 5 Qwen calls, none usable. Stopped here.**
1. "Remove all her hair…" on `00_base`, 3 candidates: 2 changed nothing; 1 removed the cat ears and bow but kept all the hair.
2. Bald placeholder made by color (`nohair_placeholder.py` → `nohair_input.png`). Hair R≈247 vs shirt R≈216 separates cleanly. It removes hair, ears, bow and bell, keeps the face cut out by its outline, draws an ellipse skull, and fills in shirt or background where hair hung over the shoulders. Then "clean this up", 2 candidates: one returned it nearly unchanged; the other erased her head outline (her skin is pure white like the background, so the face floats).
The placeholder is close to usable as-is. Left: red bumps above the shoulders (from bridging the hair strands over the shirt), and short line stubs beside her eyes where the bangs' sides were.

Takeaways: Qwen-Edit-2511 won't remove things or invent a bald head on request. For flat-color art, the color cut does most of the work, and Qwen adds little. White skin on a white background is a trap: generate on a colored background, or key the background before any cleanup pass.

**Green background (user's suggestion) fixed the bald base.** The user recolored an earlier picture's background to pure green (`00_base_green.png`). Being an older picture, it had to be realigned: `align_eyes.py` (now fills empty edges with the source's background color) → `00_base_g.png`, eyes on the anchors.
- Bald placeholder by color on green (`nohair_placeholder_g.py`): background, white skin, hair (R≈240–250) and shirt (R≈215) all separate. The face region must be the face's convex outline, or an eye that touches the bangs gets painted over as scalp.
- 3 Qwen cleanups: #1 unfinished; #2 changed only the background; #3 was the nicest drawing, but its eyes moved 10–15 px and the skin turned peach, so it wouldn't line up with the base.
- Final `01_base_nohair.png` = the color-cut placeholder plus two small code fixes: a stray hair line by the neck, and the neck shadow restored under the chin. Leftovers sit where hair covers them in the model: stubs at the temples, dashes on the shoulder tops.
- Watch out: Qwen often replaces the background color it's asked to keep (got light green, dark slate, blue-gray). Pure white skin also defeats partsgen's eye-white detection. A deliberate skin tint for the whole set may be needed later.

**Parts cut without generation (`cut_parts.py` → `parts/*.png`, positions in `parts.json`, model px).**
- body (bald, with eyes), body_noiris (iris discs painted white), iris_r, iris_l.
- overlay = base minus bald base, split into hair, catear_l/r, bow_l/r, tassel, bell. Split by enclosed regions: each outlined fill region goes whole to the part whose area holds its center, and outline pixels go to the nearest part. Cutting with rectangles and triangles sliced through the art; regions don't.
- Rough: part of the cat ears' black rims went to the hair; old hair outlines over the shirt stayed in the hair layer.
- Still needs Qwen: hair hidden behind the head and bows (back hair), splitting bangs from back hair, the eye and mouth sheets.

**End-to-end without partsgen (`tools/assemble.py chargen/work/simplegal simplegal` → `models/simplegal/`, not in git).**
- Borrowed kurage02's measured curves (eyes, mouth, face outline, brows) and settings. They fit because both sit on the same template.
- Layers: back-hair copy (flat color, no outlines, shrunk), neck, shirt, face (bald, eyes and smile cleared, cut off just above the bangs' lower edge), per eye: white, iris, lower lash, upper lash, closed-eye arc (∪) and smiling-eye arc (∩) drawn in code, hair as one front layer, cat ears, two bows, tassel, bell.
- The mouth is the engine's vector mouth, so lip-sync works with no mouth art. The engine needs four mouth-texture layers to exist anyway (hidden stubs).
- Sway: both bows (cloth), tassel and bell (pendulums). The cat ears are rigid.
- Lessons: the hair must not be marked rigid (rigid hair lets the face show through when turning); a back-hair copy with outlines shows doubled edges; remove the green tint from every layer's edges.
- Visible flaws: a cyan sliver under closed lids (the engine doesn't hide the iris on its own closed-eye swap), a floating sliver of ear rim at strong tilts, the bald base's shoulder dashes, and a white strip beside the cheek near the full right turn (yaw +25).

**partsgen's build on simple gal works (`tools/prep_build.py` → `build2.py` called directly, per BUILD_INPUTS.md §4) → `models/simplegal_b/`.**
- `prep_build.py` writes the build folder by color cuts on a 2400² canvas (the bust frame at model scale): bald base, hair as `03b` (FRONT_ONLY), a flat back-hair copy as `04`, a copy of 01 as `03`, and `face/` (head, eye whites, irises, upper/lower lashes, mouth line, nose, neck, body, plus small stand-in brows, since hers are hidden by the bangs and the build needs them). Accessories go in as `extras` (`after: 前髪1`, path `頭/ピン留め`) with the same sway settings. Framing: `view` from kurage02.
- Command: `CHARCFG=<b>/char.json FRONT_ONLY=<b>/03b_front_hair_only_3x.png EXTRAS_DIR=<b> python -I -X utf8 partsgen/tools/build2.py <b>/01_base_nohair_3x.png <b>/03_front_hair_3x.png <b>/04_back_hair_3x.png none none <b>/face <b>/model_out`, then copy `model_out/parts` and `model.json`.
- Measured scale 1.05: her head is slightly smaller than the template's. It ran first try with no Forge, 44 layers.
- Better than the hand-assembled `simplegal` at turns (no white strip at yaw +25, ears stay attached), because the curves are hers. Same cyan sliver under closed lids. Use this route; `assemble.py` is the fallback.

**Template changes this showed:**
- Cat ears and anything else above the head get cut off: the bust frame needs headroom above y=−40.
- Rotating a tilted picture leaves a diagonal edge where her picture ended. The edit has to paint over it.
- Every Forge request now sets `save_images: true` (it was false, so Forge kept nothing).

Next ideas: give 2511 the template as a pose or sketch condition instead of a mannequin to copy; a ComfyUI setup on ICEBOX is in progress.

## 2026-12-08: see-through on ComfyUI (ICEBOX), `work/simplegal2/`

ComfyUI 0.47, RTX 3090, about 190 s per run at resolution 1024. Runs vary a lot by seed.
- `seethrough_002` (1024): face, eye whites, ears, hair, eyes, bow all came out clean. No shirt layer: the red shirt went into the back hair.
- `st_res1280_001` (1280, 308 s): worse. No face, eye whites or ears; gray neck. Keep 1024.
- **`st_blueshirt_001`: shirt recolored blue before splitting (`shirt_blue.py`) → a complete `topwear` layer.** see-through groups same-colored neighbors, so give touching parts different colors, then recolor the layer back (`shirt_red.py` → `41_body_red.png`). Also got both bows in `headwear`.
- Still rough in every run: back hair is painted in behind the head but blotchy, with a faint ghost of the shirt.

**simplegal3: the first model from see-through layers** (`tools/st_build.py` → `build2.py` → `models/simplegal3/`, not in git). Layers from `simplegal2/st_blueshirt_001`, shirt recolored back to red. No Qwen and no color cuts for the parts.
- `st_build.py` places each layer by its box from `run.json`, splits each lash layer at the eye white's middle (upper/lower), puts the arms (picture pixels below the sleeves that no layer took) under the shirt, and splits `headwear` at the face center into the two bows. Cat ears and bows are extras, as in `prep_build.py`.
- The face layer stops at the hairline, and the build measures the model scale from `10_head`'s top. The template figure's skull is added above it, but clipped to 12 px under her hair top: the template's skull is taller than hers and showed as a white bump between the ears. Scale 1.02.
- see-through leaves faint alpha (under 24) all over its layers and a stray pixel in a corner. Both stretched layer boxes to the whole picture; `st_build.py` drops them.
- Shot at yaw ±25, pitch, closed eyes: no doubled outlines, eyes close cleanly, hair and bows stay attached. Not checked in motion by a person.
- Left: the back hair is blotchy (visible between strands at the shoulders); the cat ears' cut-off base shows as a straight edge across the top of the hair; brows are thin; the mouth is the engine's vector mouth.
- `st_build.py` later: `--headwear whole` is now the default (one rigid layer; `split` is simple gal's two bows), every clothing layer (bottomwear, legwear, handwear, topwear, neckwear) goes into the body, and the arms test no longer assumes red hair. Re-running simple gal with `--headwear split` matches the built simplegal3 except a thin line of arm outline.

## 2026-12-09: princess2 (`partsgen/chars/example-princess.png`), the second character through NEW_CHARACTER.md

Shaded art, transparent background (alpha 254, set to 255 before putting her on green), purple irises (measured by eye: (377.5, 273.8) and (493.8, 286.3)). `align_eyes.py`: scale 1.49, rotation −6.1°.
- 3 see-through runs, about 190 s each: `st_plain_001`, `st_plain_002` and `st_teal_001` (dress hue-turned to teal by `dress_teal.py`; patchy on shaded art and caught some hair highlights).
- **Only `st_plain_001` kept her cat ears and tiara;** the other two returned human ears and lost the cat ears. Its dress came out separate from the hair without recoloring: light lavender against deep purple is enough contrast. Recolor only parts that really match.
- `st_build.py` (headwear whole: the tiara) → build2, scale 0.92 → `models/princess2/` (the old partsgen `models/princess` untouched). Turns, pitch and closed eyes look right in still shots.
- Flaw: her ears, tiara and hair reach the top of the bust frame and are cut off flat there. The template needs headroom above the head (noted for simple gal too).

## 2026-12-09: headroom and green cleanup

- `template.json` has a second frame, `bust_tall` ([150, −340, 2850, 2360]): 300 model px more above the head, same body cut, so the character is drawn at 1024/2700 instead of 1024/2400. Opt-in with `align_eyes.py --frame bust_tall` and `st_build.py --frame bust_tall`; the default `bust` is unchanged (simple gal and princess2 rebuild byte-identical). The princess's ears and tiara fit inside it (`work/princess3/`).
- Muse's shiori picture had green inside her light hair and specks in the background: the background had been replaced by color across the whole picture. `tools/green_clean.py` sets strong green to the exact key, takes the green spill off mixed edge pixels, and removes blobs under 600 px. It can't bring back hair the key already turned green; re-key from the source by filling from the edges.
- With `bust_tall`, `st_build.py` also raises char.json `pad_top` by 300 (to 420); at 120 the viewer cut the ear tips flat. princess3 (`st_tall_002`, the run that kept the cat ears) shows whole ears and tiara. Default frame unchanged (princess2 rebuild byte-identical).

## 2026-12-09: Muse's holistic fixes (frame, hand cuts, empty layers)

From Muse's notes after piloting the critters, WD4 and plushmoth-rig overnight.

- **Frame is one setting.** `template.json` model frames (`bust`, `bust_tall`, `waist`) carry their default `view`, and `waist` its `bodyPivot` (2360). `align_eyes.py --frame` writes `<picture>.json`; `green_clean.py` copies it; `st_build.py` reads it (a different `--frame` is refused, and so is a picture whose shape doesn't fit the frame) and writes `"frame"` into `char.json`; `build2.py` takes `yMax` from the frame's bottom, `view` (unless given) and `bodyPivot` (unless given). This replaces Muse's `MODEL_YMAX` stopgap and the hand-edited `view`, `yMax` and `bodyPivot` in WD4's `model.json`. No `frame` in `char.json`: as before (shiori-b's build folder and princess3's bust_tall run, before the `over()` fix below, rebuild byte-identical). `build2.py` also passes the rig keys (`bodyPivot`, `bodyY`, `legIK`, `headSpring`, `hipStatic`, `hipLean`, `legCurve`) through from `char.json`.
- **Floating X:** the hand-cut critters reused a see-through run folder with every box rewritten to the whole picture, so leftover crops (maskeddeer's brows, ears, headwear) were placed at the top-left corner. `st_build.py` now skips a layer whose size doesn't match its box, and `tools/manual_run.py` makes a clean run folder from hand-cut layers instead.
- **Ghost body:** the critters' `04_back_hair` was the whole silhouette. `manual_run.py` removes it under the body layer, keeping 24 px only under the body's top edge (the first version kept that strip along the sides too, and the body's outline still doubled when it moved).
- **Live check by Crops (re-cut critters):** X gone, but they still come apart: maskedmoth shows horizontal seams at the shoulder cut, plushdeer's forehead wobbles apart from its brows and its muzzle overlaps the neck, plushmoth's stock vector mouth sat on top of her painted one (now `--mouth none`). Cause: the hand cut splits continuous art along straight lines and ellipses with nothing painted behind any piece, so every cut shows once the parts move. see-through works for people because it paints in what each layer hides. WD4's bow drifted on turns (an extra pinned at one head point): now `extras.pins` with `follow: auto`.
- **Empty layers:** `build2.py` no longer crashes or writes NaN on empty eye, lash, mouth or brow layers (two places: the curves and the blush position); it takes the curve from the other eye layers, else the template anchors. So nothing needs filling with copies (the copies made WD4's mouth line an eye, and maskeddeer's mouth the mask's bottom).
- **Dark line at the body cut:** `st_build.py`'s `over()` blended soft edges as if empty pixels were black. Fixed (straight alpha). On princess3 only soft-edge pixels change (opaque ones next to them by 4 levels on average, at most 14).
- **Ears under the hair:** `st_build.py --ears human` puts see-through's ears into the build's own ear layers (behind the face, under the hair; shiori-b), `--ears under` keeps animal ears as extras just under the bangs.
- **WD4 through see-through (waist, 1024×1536):** see-through fits the picture into its 1024 square at 2/3 size (`n8_0.png` shows black side bars); `st_build.py` maps the run back. Run 1 (216 s): clean face, eyes, hair, ears, body with skirt; run 2 (191 s): broken face, no skirt. Both dropped her red bow: `work/wd4/bow_extra.py` cuts it by color as an extra. Muse's rig settings (bodyPivot 2700, bodyY, skirt on シャツ, legSway 1) moved into `build_st1/char.json`.
- **Re-cut critters** (`manual_v2/` → `build_v2/`, `--head whole`): no template skull on a hand-cut head (it was the white box behind plushmoth's antennae, and it shrank the scale), eye layers dropped (they were copies sliding over the painted eyes), `--mouth none` on the masks and plushdeer (no mouth layer; the vector mouth would draw at the template's spot). plushmoth keeps see-through's own mouth, nose and brows. Old models kept in `work/<name>/model_prev_1209_<model>/`.

## 2026-12-09: code pass 2 (Muse's jackals)

- Green fringe: `st_build.py` now despills every layer near the green background and cuts 1 px off where it touches it (`--edge`). The jackals' wider fringe came from a tiny head scaled 3.49× (a full-body source): generate in the frame's framing instead.
- Hand cut, without per-character tuning (`manual_run.py`): face out of the front hair, body below the chin and up under the head, hidden parts repainted as plain fill (the green fringe kept out of the fill's colors), ears cut from the front hair along the head's outline (`--ears-from-front`; a flat cut showed as a line across the ears), thin front-hair slivers along the head dropped. On jackal-casual at yaw −25: no doubled face, ears whole; the jagged edges are the picture's.
- Ear flicks: the engine already had it (`sprout` physics with `twitch`, princess's cat ears). `st_build.py --ears flick` puts the ears behind the head with princess's values and the pivot at the ear's base. Each ear gets the per-accessory slider in Preferences (耳（画面左）/ Ear (screen left)); the twitch now follows that slider too (0 = no flicks; 100%, the default, is as before).
- ComfyUI: Muse's classifier (Qwen_Edit_Spine2D_Ver2) and Copy Pose workflows work on ICEBOX. The classifier's boxes are repainted pieces in a sheet, so using them for arm and skirt layers needs a tool that places each piece back on the picture; not done yet.

## 2026-12-09: arm layers from the layer classifier (jackal-regal)

- Two classifier runs (240 s, 224 s): both split the arms out cleanly; run 1 gave whole arms with hands (red box) and forearm segments (yellow), run 2 whole arms in yellow. Box roles differ per run, as Muse said.
- Placing pieces: SIFT on black latex finds few matches (2–23 inliers). It placed run 1's whole screen-left arm well; the screen-right arm pieces matched the left arm too (mirror images). An outline search (inside the character, background around) failed: even the right placement had only 15% background around it, since the arm touches the body and hair along most of its length.
- What works (`classify.py arms`): feature-placed arm pieces, the missing side mirrored across the body's middle, snapped onto the picture's outline (chamfer: 8–14 px mean distance left), extended up along the outer edge to where it turns over the shoulder (the pieces start near the elbow: 232/240 px added), thin body slivers beside the arm handed to the arm. Elbow at 0.42 of shoulder-to-fingertips.
- Built and installed as jackal-regal (Muse's kept as `model_prev_1209_jackal-regal`): at rest it matches the picture; with `physPhi=0.25` the upper arms turn at the shoulder and the forearms follow at the elbow; her long hair shows behind the arm that swings out. Not watched in normal motion.

## 2026-12-09: Madison (A-pose), the wide waist frame, outline arms

- Muse's Madison failed for two reasons: the `waist` frame is only bust-wide, so her A-pose hands were cut off at the picture edges, and that see-through run had no eye whites (her eyes showed closed).
- New frame `waist_wide` ([-300, -340, 3300, 3260], square 1024): room past both sides, and see-through takes a square picture whole (no 2/3 letterbox; same face detail as `waist`). `build2.py` pads the model canvas sideways for it (layer x can go negative). Default path unchanged (shiori-b byte-identical).
- Her head is small for her eye spacing, so the build scale is 1.48: her body comes out 1.48× larger than the template assumes and her hands fell below the 3260 body cut. For `waist_wide` (`"fit": "picture"`) the body cut, pivot and view now follow the scale (yMax 4427, pivot 3094, view cy 1450 zoom 0.405). `bust`, `bust_tall` and `waist` keep their model-px values. `align_eyes.py`'s scale doesn't show this; the build's printed `scale` does: well above 1.2, expect the waist cut to bite unless the frame is `waist_wide`.
- Two see-through runs (263 s, 462 s while ICEBOX had another job): both clean, eyes included. Two classifier runs: arms separated, but feature placement put her repainted, re-bent arm piece across her chest. `classify.py arms outline` (no classifier): armpits at the two deepest outline notches (385 and 380 px deep), arm = what lies past a line through the armpit, across the arm. Built and installed as madison (Muse's kept as `model_prev_1209_madison`): at rest matches the picture, `physPhi=0.3` swings both arms from the shoulder with the forearms following; no console errors. Not watched in normal motion.

## 2026-12-09: the librarian (gray background, arms against the body, glasses)

- Gray background (Crops: gray generations come out foggy): keyed by filling from the edges (tolerance 14 per channel on this one), then `green_clean.py`: no leftover patches, a 1 px purplish halo at the hair edge that `st_build.py`'s edge trim removes.
- Her arms touch her chest and hips down to the cuffs. Both outline approaches failed: the deepest notch is the hand-hip gap; the top of the arm-torso gap is at the cuffs; tracing the outline stroke up from there worked on one side only and broke Madison. Back to the notch version (Madison unchanged, checked).
- What works for see-through characters: see-through put each sleeve on its own `handwear` layer, painted in behind the chest. `st_build.py --arms` makes them arm layers (under the body, arm physics). `eyewear` (her glasses) is now a head-pinned layer under the bangs; before, it was dropped.
- Open: her eyes are 76 px apart in an 832 px picture, so eye alignment makes her large (scale 1.535) and her hands fall outside even `waist_wide` (a taller frame was tried and removed: she overflows the sides then). Fix to make: `align_eyes.py` shrinks a character to fit the frame when eye alignment overflows it, and the later tools take the eyes' place from `<picture>.json` instead of the template anchors.

## 2026-12-09: shrink-to-fit alignment, ears behind hand-cut critters

- `align_eyes.py` sizes by eye spacing, so a character with big eyes for her body overflowed even `waist_wide` (the librarian at 1.535: hands below the cut). Now, in the waist frames, it shrinks her around the eye midpoint until the content beside the body (hands, arms held out) and everything above the eyes fits, with a 2% margin; legs and skirt running off the source's bottom may still be cut. `<picture>.json` gets `fit` and `fit_center` (template px: a template point p lands at center + fit·(p − center)).
- `st_build.py` (face center, chin, skull figure, eye fallback, arm line), `classify.py arms` and `build2.py` (fallback anchors, body pivot) move the template anchors with her; `char.json` `"align"` carries it to the build, which then lets the body cut follow the picture (as `"fit": "picture"`) and frames the view from the top down to the body cut.
- Librarian: `waist_wide` at fit 0.652, new see-through run (`seethrough_003`, 193 s), `--arms`: head top on the moved anchor (194/194), both hands in, arms swing from the shoulder, body pivot at her waistband. Default path unchanged: shiori-b, princess3 and the librarian's unshrunk picture (`--arms`) rebuild byte-identical through `build2.py`.
- Hand-cut ears (`manual_run.py --ears-from-front`) left a plain-fill copy of each ear in `04_back_hair` that showed when the ear flicked (both jackals). The back hair is now cleared behind the ears; on jackal-regal only those 9359 px change.

## 2026-12-09: rebuild safety (steps.log, --ears auto, recomposite check)

- Two rebuilds went wrong only because the original flags weren't written down (librarian: default `--ears over` put her ears over her hair; jackal-casual: `manual_run.py` without `--eyes keep` lost her eye whites). Every chargen tool now appends its command to `<work>/steps.log`; `build2.py` does too, with its environment, when the work folder already has one.
- `st_build.py --ears auto` (new default): an ear layer centered below halfway between head top and brows is human, else animal (`over`). Princess3 still gets `over`, shiori-b now gets `human` without the flag; otherwise identical to before.
- Recomposite check at the end of `st_build.py`: layers stacked in build order, compared with the picture; a layer on top that differs (>60) where a layer under it matches (<40) is reported (at least 15% of the layer's size or 300 px, after a 3 px open), with `recomposite.png`. Flags: librarian with `--ears over` (387 px of ear over hair and glasses); shiori-b's hairpin drawn over the hair it passes behind; princess3's ear bases over the hairline. Clean: librarian (auto), madison, jackal-casual.
- jackal-casual rebuilt with the ear fix and installed (the previous model kept in its work folder): no ghost ear mid-flick, eyes kept.

## 2026-12-09: arm pose and motion (`arms`)

- Arms only hung from the shoulder as springs (±5°, a tiny sine as idle), so every A-pose cut stayed in the A-pose. New opt-in `arms` block (engine): rest angle and elbow bend added outside the springs' soft limit, idle sway (two sines, left and right out of step), breathing (out on the inhale), talking (scaled by the voice envelope), gestures as timed curves (Wave: upper arm out 55°, forearm up 95° and waving at 2.2 Hz; Shrug: forearms out 55°), an Arm motion slider.
- Librarian with `--arm-rest 12`: arms hang closer, hands in front of the skirt; the wave reads as a wave (first try had the forearm folding across the chest: inward is − for raising). Shoulder and elbow stay joined mid-wave; a small notch at the inner elbow.
- Regress (GPU, 64 shots each): kurage02, chiwa, librarian_fit and jackal-regal (arm physics, no `arms`) identical but `demo_*` and two kurage02 shots that differ by less than the old engine against itself. `uicheck` 45/45 on kurage02 and chiwa.
- Not done: point and hands-on-hips need new hand art; the shrug has no shoulder lift yet.

## 2026-12-09: bust physics (`bust`)

- Opt-in `bust` block (engine): each breast is a 2D spring that moves a round area of the body layer (falloff (1−d²)², lower half weighted up to 1, upper 0.55), so no layer cutting. Left/right detuned (0.94/1.07). Driven by body sway/turn/hip, breath and act bounce, and 5% of head velocity (chest-up models barely move their body). Weight slider lerps k 110→32, c 3.2→6.8, inertia 0.75→1.45.
- Nieve (test copy `models/nieve_bust`: the installed model, which is `nieve-b/build/model_out_v3`, plus `bust: {centers: [[1258, 1993], [1718, 1993]], r: 300}`): recorded with livecap, cursor jump at 1.5 s, shine spots tracked against the hibiscus (outside the area). First pass moved 2-3 px: drive ×4 (x), ×5 (y). Then balloony: ±6 px at 900 px / zoom 1.1, bounces every ~0.55 s, gone in ~2 s; hefty: 11 px lag, one slow swing, settled in ~1.3 s. No tearing at the area's edge; the shirt's inner edges follow.
- Not done: size control; centers are measured by hand (no build option yet).

