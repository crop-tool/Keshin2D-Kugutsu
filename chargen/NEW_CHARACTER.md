# A new character, start to finish

How simplegal3 was made, as steps. Hand this file to an agent as its task, with the picture and a short name. Read COMFY.md and NOTES.md first. Run Python as `.venv\Scripts\python -I`. Keep every generated file; each step writes new files, never over old ones.

**Picture:** one character, facing front, chest up, both eyes visible. Work folder: `chargen/work/<name>/` (not in git).

1. **Green background.** Flatten the picture onto pure green (0, 255, 66). A transparent background goes straight on green. A white or busy one has to be keyed out first: fill inward from the picture's edges (flood fill, tolerance about 45 from the corner color), never replace a color across the whole picture, or light hair and skin that match the background turn green too, and that can't be undone later. Check that no part of the character is close to that green.
2. **Line up with the template.** Find both iris centers in picture px (by color when the irises are a unique color; otherwise look and measure by hand), then:
   `chargen\tools\align_eyes.py <picture> <work>\00_base_g.png <xR> <yR> <xL> <yL>` (R = screen left eye). Check the result is 1024×1024 with the head inside the frame. Ears, crowns or tall hair cut off at the top: add `--frame bust_tall` (more room above, character drawn smaller) and pass the same `--frame` to `st_build.py` in step 6.
   Then clean it: `chargen\tools\green_clean.py <work>\00_base_g.png <work>\00_base_gc.png` (exact background green, green spill off the edges, loose specks removed) and use the cleaned picture from here on.
3. **Separate touching same-colored parts** (only when they really match: princess2's lavender dress against deep purple hair split fine as it was). see-through merges neighbors of the same color (simple gal's red shirt vanished into her red hair). If clothing touches hair or skin of a similar color, recolor the clothing (simple gal: swap red and blue, `work/simplegal2/shirt_blue.py`) and keep the script that undoes it.
4. **Split into layers** (about 3 to 5 min per run on ICEBOX; tell the user before starting):
   `chargen\tools\comfy.py run --map chargen\workflows\seethrough.map.json --out <work> --set image=<work>\00_base_g.png`
   Runs vary a lot by seed. Do 2 or 3, and pick one that has `10_head` (face), both `20_eye_white_*` and `41_body` (topwear) with real content. Keep resolution 1024.
5. **Undo the recolor** on the clothing layer (simple gal: `shirt_red.py` → `41_body_red.png`).
6. **Build folder:** `chargen\tools\st_build.py <run folder> <work>\00_base_g.png <work>\build --shirt <clothing file>` (`--headwear split` only for two separate bows, as on simple gal). Check the printed head top against the template's; the build's scale should come out near 1.
7. **Build the model** (the command in NOTES.md, "partsgen's build on simple gal works"), then copy `build\model_out\parts` and `model.json` to `models/<name>/`.
8. **Look at it:** `partsgen\tools\regress.py shoot <name> <out> --poses "front=yaw=0;left=yaw=-25;right=yaw=25;up=pitch=-25;closed=exp=笑顔"`, view each at 800 px or more, and zoom on where hair, ears and accessories attach. Then show the user, who watches it move.

Known gaps: back hair painted in by see-through is blotchy; whole-mouth and one-piece lash layers are used as they are; eyebrows can be faint; extras are pinned to the head, so a collar or necklace goes into the body layer.
