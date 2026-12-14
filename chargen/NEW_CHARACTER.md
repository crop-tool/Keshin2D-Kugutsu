# A new character, start to finish

How simplegal3 was made, as steps. Hand this file to an agent as its task, with the picture and a short name. Read COMFY.md and NOTES.md first. Run Python as `.venv\Scripts\python -I`. Keep every generated file; each step writes new files, never over old ones.

**Picture:** one character, facing front, both eyes visible. Work folder: `chargen/work/<name>/` (not in git).

What makes a good source:
- Waist up (cowboy shot), generated that way, not cut from a full-body picture.
- For arms that move: arms held a little away from the body (A-pose), with background visible under each armpit, hands fully in the picture and not touching the skirt or hips. Sleeves pressed to the body from shoulder to hip (WD4) can't be cut into arm layers.
- Hair that doesn't hang across the arm-body gap, nothing held in the hands.
- Clothing in colors that differ from hair and skin (see-through merges touching same-colored parts, step 3).
- Solid gray background (below). Any aspect ratio: `align_eyes.py` crops and pads to the frame.

Frame by pose: arms down at the sides → `waist`; arms held out (A-pose wider than the bust) → `waist_wide`; chest up → `bust` / `bust_tall`. Full body: not yet (no frame, no leg layers).
Big eyes for the head (most anime faces) make a character large in the frame: `align_eyes.py` sizes her by eye spacing. If its printed scale is well above 1, check the aligned picture: hands can end up past the frame's edge (the librarian's did, even in `waist_wide`).
- Generate it in the frame you'll use (chest up, or waist up for `waist`), not full body: `align_eyes.py` prints the scale, and above about 2 the edges turn blocky and the green fringe gets wide (jackal-casual came from a full-body picture at 3.49).
- Background: a solid green background in the prompt tints the character and pulls it toward poster art. Generate on solid gray, then key it to green as in step 1. Gray over white: white eyes, clothes and uniforms survive the key instead of merging with the background. Gray-heavy character: white, or a color nowhere on the character.

**Generating the source (Forge, novaFurryXL).** Tested 2026-12-09: this package gave a flat background every seed (corner std under 1), where the old ad-hoc cream tail wandered white to pink-cream. Prompt: character and framing tags, then the fixed tail

`cel shading BREAK simple_background, grey_background, blank_background, solid_background, (flat_color:0.65)`

BREAK starts a fresh CLIP chunk so the background tags don't bleed into the character. Negatives add: `gradient_background, two-tone_background, scenery, detailed_background, drop_shadow, shadow, floor, ground, vignette, border, white_border, frame, light_particles, dust, bokeh, depth_of_field`. CFG 5.5 (7 overcooks contrast and halos), DPM++ 2M Karras, 28 steps. The gray level wanders seed to seed; harmless, step 1 keys from the corner color.

Facing and pose are still seed luck from prompt alone (three of four test gals drifted three-quarter). For a fixed A-pose, add ControlNet openpose with the synthetic skeleton `template/guides/a-pose.waist.png` (832x1152, tailored waist proportions: big head points, hips low; skeleton proportions dictate body proportions, a full-body skeleton gives small heads and stretched bodies): model `noobai_openpose_pre`, weight 0.9, Balanced, Crop and Resize. API gotcha: the preprocessor module must be `"None"` capitalized; lowercase `"none"` silently disables the unit and the output is pixel-identical to no ControlNet. Check by diffing against a no-ControlNet run at the same seed.

**`steps.log`:** every chargen tool (and `build2.py` run for a chargen work folder) appends its exact command to `<work>\steps.log` when it succeeds. Rebuild from it, never from memory: a rebuild without the original flags dropped a jackal's eye whites and put the librarian's ears over her hair.

**Frame** (`template/template.json`, chosen once in step 2): `bust` (chest up), `bust_tall` (the same, with room above the head for ears, antlers, crowns), `waist` (waist up, a 1024×1536 picture, for the body rig in FULLBODY_RIG.md), `waist_wide` (waist up with room for arms held out: a square 1024 picture, so see-through needs no letterbox; its body cut, pivot and view follow the build's scale, see NOTES). The frame sets the picture size, the body cut, the default view and (waist) the body pivot. `align_eyes.py` writes it to `<picture>.json`; `green_clean.py` and `st_build.py` read it from there, and `char.json` carries it to the build.

**Route:** people → see-through (steps 3–6). Plush and masked critters → hand cut (below): see-through takes fur for back hair and paints over masks. See-through eyes are much better than hand-cut ones, so use it whenever the character is a person, waist frame included.

1. **Green background.** Flatten the picture onto pure green (0, 255, 66). A transparent background goes straight on green. A white or busy one has to be keyed out first: fill inward from the picture's edges (flood fill, tolerance about 45 from the corner color), never replace a color across the whole picture, or light hair and skin that match the background turn green too, and that can't be undone later. Check that no part of the character is close to that green.
2. **Line up with the template.** Find both iris centers in picture px (by color when the irises are a unique color; otherwise look and measure by hand), then:
   `chargen\tools\align_eyes.py <picture> <work>\00_base_g.png <xR> <yR> <xL> <yL> --frame <frame>` (R = screen left eye). Check the head is inside the picture; ears or tall hair cut off at the top of `bust`: use `bust_tall`. In the waist frames, a character with big eyes for her body (hands below the cut, arms past the sides) is shrunk around the eyes until she fits (`--fit auto`, the default; `on` for bust frames, `off` to never shrink); the printed line says so, and `<picture>.json` records it for the later steps.
   Then clean it: `chargen\tools\green_clean.py <work>\00_base_g.png <work>\00_base_gc.png` (exact background green, green spill off the edges, loose specks removed) and use the cleaned picture from here on.
3. **Separate touching same-colored parts** (only when they really match: princess2's lavender dress against deep purple hair split fine as it was). see-through merges neighbors of the same color (simple gal's red shirt vanished into her red hair). If clothing touches hair or skin of a similar color, recolor the clothing (simple gal: swap red and blue, `work/simplegal2/shirt_blue.py`) and keep the script that undoes it.
4. **Split into layers** (about 3 to 5 min per run on ICEBOX; tell the user before starting):
   `chargen\tools\comfy.py run --map chargen\workflows\seethrough.map.json --out <work> --set image=<work>\00_base_gc.png`
   Runs vary a lot by seed. Do 2 or 3, and pick one that has `10_head` (face), both `20_eye_white_*` and `41_body` (topwear) with real content. Keep resolution 1024.
   A `waist` picture (1024×1536) is fitted into see-through's 1024 square at 2/3 size; `st_build.py` maps it back, but the face has 2/3 the detail of a bust run. Check that big accessories survived: both WD4 runs dropped her bow, so it was cut from the picture by color and added as an extra (`work/wd4/bow_extra.py`, run after step 6).
5. **Undo the recolor** on the clothing layer (simple gal: `shirt_red.py` → `41_body_red.png`).
6. **Build folder:** `chargen\tools\st_build.py <run folder> <work>\00_base_gc.png <work>\build --shirt <clothing file>` (`--headwear split` only for two separate bows, as on simple gal; ears are picked by where they sit (`--ears auto`: beside the face, human, behind the face and under the hair; above the brows, animal, over the hair; the printed `ears:` line says which); `--ears human` or `over` to choose; `--ears under` for animal ears whose base the bangs cover; `--ears flick` for animal ears that sway and twitch now and then, behind the head). Check the printed head top against the template's; the build's scale should come out near 1. Then read the `recomposite:` lines: the layers are stacked in build order and compared with the picture, and any layer that covers what the picture shows in front of it is named with where (picture px; `build\recomposite.png` shows the spots in red). Fix the flag or extra that put it there (`--ears under` for ear bases over the hairline), or note why it's fine. Every layer loses its green spill and 1 px of its edge where it touches the green background (`--edge 0` to keep it).
7. **Build the model** (the command in NOTES.md, "partsgen's build on simple gal works"), then copy `build\model_out\parts` and `model.json` to `models/<name>/`. Settings go in `build\char.json` (rig keys: FULLBODY_RIG.md), never into `model.json` by hand: the next build overwrites it.
8. **Look at it:** `partsgen\tools\regress.py shoot <name> <out> --poses "front=yaw=0;left=yaw=-25;right=yaw=25;up=pitch=-25;closed=exp=笑顔"`, view each at 800 px or more, and zoom on where hair, ears and accessories attach. Then show the user, who watches it move.

## Hand cut (plush, masks)

From the aligned, cleaned picture, cut these as picture-sized RGBA layers into a new folder, named as in a see-through run:
- `04_back_hair`: the head region only: head, hair, ears, horns, neck, everything above the shoulders. Never the whole silhouette: a body in it stays still under the moving body and shows as a ghost.
- `41_body`: everything below the neck, shoulders included, cut along the hair and the chin, not a straight line: a straight cut through fur or clothing shows as a seam once the head and body move apart.
- `03b_front_hair`: hair and accessories in front of the face.
- `10_head`: the whole head (its outline, or an ellipse), eyes and mouth painted as they are.
- Eyes (`20_eye_white_*`, `21_iris_*`, `22_lash_*`) only when they separate cleanly by color (`--eyes keep` below paints them out of the head); otherwise leave them painted on the head.
- Ears that stick up above the head (jackals, moth antennae) can stay in `03b_front_hair`: `--ears-from-front` cuts them out along the head's outline.
- Nothing else. Don't fill missing parts (brows, mouth, lashes) with copies of other layers: the build takes empty ones from the template. Copies show up as a mouth on a mask, an eye where the mouth goes, or an X floating in a corner.

Then `chargen\tools\manual_run.py <layers folder> <picture> <work>\manual` and `st_build.py <work>\manual <picture> <work>\build --head whole` (`--mouth none` when there is no mouth to draw on, as on a mask; `--ears flick` with `--ears-from-front`). Steps 7 and 8 as above. `manual_run.py` makes a clean run folder (correct boxes, crops from other runs left out) and, without per-character settings:
- takes the face out of the front hair (`--keep-front` for real bangs over the forehead);
- gives the body everything below the chin and reaches it up under the head (`--body asis` to skip), so a straight body cut doesn't show;
- trims the back hair to the head region;
- repaints every hidden part of a layer as plain fill from its own colors, so layers that move apart show no copied lines or eyes (with `--eyes keep`, this paints the eyes out of the head, so they blink).

Remaining limits: the fill is plain color, so a big gap still shows as a flat patch, and a fur tuft cut into another piece still moves with that piece.

## Arms (classifier)

For arm physics (FULLBODY_RIG.md), after step 6 (or the hand cut's `st_build.py`).

**See-through characters: `st_build.py --arms` (step 6).** see-through puts each sleeve on its own layer (`handwear`), painted in where the chest hides it. With `--arms`, each sleeve plus the hand below its cuff becomes upper arm and forearm (`--elbow 0.42`), under the body, with arm physics, instead of going into the body. Add `--arm-rest 12` (degrees) to hang them in from the A-pose, with idle and talking motion and the Wave/Shrug acts (`arms` in FULLBODY_RIG.md); for classifier arms, add the same `arms` block to `char.json` by hand and set the forearm layers' `after` to `シャツ`. Glasses (`eyewear`) always go in as a layer pinned to the head, under the bangs. The librarian: both sleeves, behind her chest, swinging.

**Arms held well away from the body (A-pose): no classifier.** `chargen\tools\classify.py arms outline <picture> <build folder>` cuts each arm off at its armpit (the deepest notch in the outline) and does the rest as in step 3 below. Madison: both arms with hands, first try.

**Arms beside the body:**
1. `chargen\tools\comfy.py run --map chargen\workflows\classifier.map.json --out <work> --set image=<picture>` (Qwen-Edit + the Spine2D classifier LoRA on ICEBOX, about 4 min). It returns a sheet of colored boxes with the character's pieces, repainted and sometimes re-posed; which box holds what changes from run to run. Do 2 runs.
2. `chargen\tools\classify.py pieces <work>\classifier_NNN <picture> <work>\pieces_NNN`: cuts each piece out of the sheet and places it on the picture by features (`placed_sheet.png`).
3. `chargen\tools\classify.py arms <work>\pieces_NNN <picture> <build folder>`: takes the arm-shaped pieces that landed beside the body (a missing side is the other arm mirrored), snaps them onto the picture's outline, follows the outline up to the shoulder, cuts each arm pixel-exact from the picture and splits it at the elbow (`--elbow 0.42` of shoulder to fingertips). It adds upper arm and forearm as extras with `arm` physics (shoulder pivot, forearm hung from the upper arm at the elbow) and takes the arms out of the body, filling the shoulder joint underneath.
4. Build (step 7). Check with `physPhi=0.25` in the URL (a forced swing) and at rest.

Limits: the elbow is a fraction, not found in the picture; arms raised, bent or crossing the body aren't handled; the filled shoulder shows as a flat patch when an arm swings far out.

Known gaps: back hair painted in by see-through is blotchy; whole-mouth and one-piece lash layers are used as they are; eyebrows can be faint; extras are pinned to the head, so a collar or necklace goes into the body layer; hand-cut critters without clean eye layers keep painted eyes (no blink) and, with `--mouth none`, don't lip-sync.
