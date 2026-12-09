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
