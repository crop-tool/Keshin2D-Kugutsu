# chargen

Character generator (work in progress). A fixed layout, so generated pictures land where the rig expects them instead of being measured and refitted per character.

- `template/template.json`: the layout, in the viewer's model coordinates. These are the coordinates partsgen already fits every character to: head top y=111, chin y=1167, face center x=1500, body cut at y=2360. `anchors` are fixed points; `frames` are the crops pictures are generated in (`box` in model px, `gen` = picture size). Frames with a `view` are model frames (`bust`, `bust_tall`, `waist`): a character is aligned to one, and it also sets the model's body cut (`box` bottom), default view and, for `waist`, the body pivot. Its name goes in `char.json` as `"frame"`. `_r` means the character's right (screen left), as in the layer names.
- `template/slots.json`: the pictures to generate, in order, with the frame each is drawn in and what it is made from. The IDs match partsgen's picture names so its tools can take the results. `pick: true` means generate a few and choose. `sheets` are the variant grids, with cells in the order `partsgen/tools/keyshape.py` reads them.
- `tools/make_guides.py`: draws `template/guides/`: the base figure (the input for `00_base`), a labeled guide, and sheet previews. `make_guides.py tile <bust picture> <slot> <out>` repeats a frame's crop into its sheet so every cell starts aligned; use the 3× upscaled picture as the source.

- `tools/prep_build.py <work folder> <build folder>`: writes the inputs for partsgen's `build2.py` by color cuts (see BUILD_INPUTS.md and NOTES.md for the command). The preferred route.
- `tools/st_build.py <see-through run> <picture> <build folder>`: the same inputs from see-through layers (COMFY.md). Better than color cuts. Steps for a new character: [NEW_CHARACTER.md](NEW_CHARACTER.md).
- `tools/classify.py pieces|arms`: arm layers (upper arm, forearm, arm physics) from the layer classifier's sheet (`workflows/classifier.json`).
- `tools/manual_run.py <layers> <picture> <run folder>`: a clean run folder from hand-cut layers (plush and masked critters), for `st_build.py --head whole`.
- `tools/assemble.py <work folder> <name>`: builds `models/<name>/` straight from cut parts, borrowing a bundled model's curves (rough; see NOTES.md).
- `tools/align_eyes.py`: moves, scales and rotates a character picture so its eyes land on the template's eye anchors, in the chosen frame (written to `<picture>.json`). Test results so far are in [NOTES.md](NOTES.md).

The base figure's head, ears and neck are the bundled `kurage02` model's shapes.
- `tools/comfy.py`: runs a ComfyUI workflow (first: see-through layer splitting) and keeps every output. Setup in [COMFY.md](COMFY.md).

Not done yet: generating with it on the Qwen endpoint, and placing the single-part pictures (30–36), which still go through partsgen.
