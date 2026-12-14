# ComfyUI backend

`tools/comfy.py` sends a picture through a ComfyUI workflow and keeps every output. First use: the "see-through" workflow on ICEBOX, which splits a character picture into layers.

It sits beside partsgen's Forge backend (`partsgen/tools/imagegen.py`) and doesn't replace it. Forge answers one partsgen picture per request; a ComfyUI workflow returns any number of images, and the workflow decides what the job is. Both can be used.

The HTTP calls follow VideoLab's `core/comfy.py` (crop-tool/VideoLab): upload, queue with an empty `extra_pnginfo` workflow (rgthree loaders crash without it), history, `/view`, `/system_stats`. Standard library only.

## Plug in a workflow

1. In ComfyUI, open the working workflow and use **Workflow → Export (API)**. The normal save (UI format) is refused.
2. Save it as `chargen/workflows/seethrough.json`.
3. Fill in `chargen/workflows/seethrough.map.json` (below). `check` lists the node ids to use.
4. Check (read-only, sends nothing):

   ```powershell
   .venv\Scripts\python -I chargen\tools\comfy.py check --map chargen\workflows\seethrough.map.json
   ```

5. Run simple gal (one picture through the workflow):

   ```powershell
   .venv\Scripts\python -I chargen\tools\comfy.py run --map chargen\workflows\seethrough.map.json --out chargen\work\simplegal2 --set image=chargen\work\simplegal2\00_base_g.png
   ```

   Add `--dry-run` to see what would be sent without sending.

## The map

```json
{
  "workflow": "seethrough.json",
  "url": "http://127.0.0.1:8188",
  "timeout": 1800,
  "images": { "image": [["12", "image"]] },
  "values": { "seed": [["30", "seed"]], "prompt": [["6", "text"]] },
  "defaults": { "seed": -1 },
  "outputs": [],
  "layers": { "40": ["04_back_hair", "03b_front_hair", "10_head"], "41": "x_bow" }
}
```

| Key | Meaning |
|---|---|
| `images` | Input name → `[node id, input field]` pairs. The picture given with `--set name=path` is uploaded and its server name goes into each field. Usually the `image` field of a `LoadImage` node. |
| `values` | Same for text and numbers (`--set prompt="..."`, `--set seed=7`). The type follows the workflow's current value. `seed` −1 means random; the seed used is logged. |
| `defaults` | Values used when `--set` doesn't give one. |
| `outputs` | Node ids to collect from. Empty: every node that returned files. |
| `layers` | Output node id → part name, or a list of names for a node that returns a batch (in batch order). Files without a name are saved as `n<node>_<index>.png`. |
| `seethrough_save` | Id of a `SeeThrough_SavePSD` node (see below). Its `layers` entry maps see-through's layer names to part names. |

`--set` with a name the map doesn't route anywhere is an error, so nothing is silently dropped. Text values can use `{out}`, `{run}` and `{tag}` (work folder name, run folder name, map name). Change only the map when the workflow changes. `url` is ComfyUI on this PC (`http://127.0.0.1:8188`); for another address put `{"url": "http://<host>:<port>"}` in `chargen/workflows/comfy.local.json` (git-ignored), or use `--url` or `CHARGEN_COMFY_URL`.

## see-through

`workflows/seethrough.json` is the working workflow (Muse's, API export). `SeeThrough_SavePSD` doesn't report its files to ComfyUI's history. It writes `<prefix>_<time>_<id>_<layer>.png`, a `_depth.png` per layer, and `_layers.json` (each layer's box and depth) to ComfyUI's output folder, and the json's name to `seethrough_psd_info.log`. Its only output is that json's path, so the workflow has a `PreviewAny` node (9) on it, which puts the path in the history. The wrapper reads it (or falls back to the log), refuses a json whose prefix isn't this run's, and fetches every file it names. Each run sets the prefix to `chargen_<work folder>_<run folder>`, so runs never mix. No `/` in the prefix: SavePSD doesn't create folders and fails.

Layers come cropped: `layers.json` and `run.json` give each one's box (left, top, right, bottom) on the input picture. Layers named in the map get the part name; the rest keep see-through's name (`handwear-l.png`). see-through's `-l` is the character's left (screen right), so `irides-l` → `21_iris_R`.

## What a run keeps

Each run gets a new folder, `<out>/<map name>_NNN/` (`seethrough_001`, `_002` …). Nothing is overwritten.

- the layer images, named by `layers`, as ComfyUI returned them (alpha kept)
- `input_image.png`: a copy of what was sent
- `sent_workflow.json`: the exact workflow sent, with the values filled in
- `run.json`: server, workflow hash, inputs, seed, prompt id, time taken, status, and each file's server name
- `log.txt`

ComfyUI keeps its own copy only from save nodes, so the workflow needs a **Save Image** node for each output; `check` says NG without one. Preview outputs are fetched too.

If a run times out, ComfyUI keeps working. Collect it later from the id in `log.txt`:

```powershell
.venv\Scripts\python -I chargen\tools\comfy.py fetch --map chargen\workflows\seethrough.map.json --out chargen\work\simplegal2 --id <prompt id>
```

## Part names

Use the names partsgen's build reads (BUILD_INPUTS.md), so the layers can go into a build folder next:

| Name | Holds |
|---|---|
| `01_base_nohair` | everything but hair and accessories |
| `03b_front_hair`, `04_back_hair` | bangs and front hair; hair behind the head |
| `10_head`, `11_ears`, `12_nose`, `14_mouth_line` | face skin, ears, nose, mouth |
| `13_brow`, `20_eye_white`, `21_iris`, `22_lash_upper`, `23_lash_lower` | per eye; add `_L` (screen left) or `_R` if the layer has one side only |
| `40_neck`, `41_body` | neck; shirt and body |
| `x_<name>` | accessories: `x_catear`, `x_bow`, `x_bell` |

see-through gives one lash layer per eye, and a whole mouth, so those are named `22_lash_L` and `14_mouth`; they still need splitting for the build.

## Later: batching many characters

Not built. Wait until the per-character steps settle (more steps are coming). The plan:

- **Submit now, collect later.** `run` submits one job and waits. Split it: `submit` queues and writes the prompt id into the run folder; `collect` fetches every finished run folder (the code `fetch` uses). ComfyUI runs its queue in order, so dozens can be left overnight.
- **Group by stage, not by character.** ComfyUI keeps a model loaded between jobs that use it. Queue every character's base edit, then everyone's see-through, then all the touch-ups, so each model loads once per stage. ICEBOX has 32 GB of RAM; a model swap costs minutes.
- **Stops for people stay separate stages.** Choosing a base, a hair design or a variant sheet ends a stage: pick in the evening, queue the rest overnight, review in the morning.
- **Never mix runs.** Every run already has its own server-side prefix and its own folder; keep that per character and stage.

## Status (2026-12-08)

- Tested against stand-in servers: upload, queue, wait, refused workflows, failed runs, `fetch`, and see-through collection replaying Muse's real files (fetched files byte-identical).
- Live on ICEBOX (RTX 3090): `work/simplegal2/seethrough_002`, 189 s, 26 layers. This time `face` (full skin oval) and both `eyewhite` layers came out. The red shirt still went into the back hair (`topwear` empty), and the back hair is blotchy where it was painted in. `seethrough_001` failed (prefix with a folder). Recoloring the shirt blue first gave a full shirt layer (`st_blueshirt_001`); see NOTES.md.
- Qwen-Image-Edit workflows (Muse): `qwen-edit` (picture + instruction; tested live by Muse), `qwen-masked-edit` (white = repaint, original pasted back outside the mask), `qwen-edit-refs` (plus `ref1`, `ref2`; needs both). Maps pass `check` on ICEBOX; masked and refs not run yet. Example:

  ```powershell
  .venv\Scripts\python -I chargen\tools\comfy.py run --map chargen\workflows\qwen-masked-edit.map.json --out chargen\work\<char> --set image=<picture> --set mask=<mask> --set prompt="..."
  ```
- Muse's run (`work/gal999/`): clean front hair, ears, irises, lashes, brows, mouth, nose, and the bow with bell as `headwear`. Back hair is painted in behind the head, but blotchy. No `face` and no `eyewhite` layer came out, `topwear` is empty, and the red shirt went into the back hair. 8 layers are empty (full-size, alpha under 40).

## The layer classifier

`workflows/classifier.json` + `classifier.map.json` (Muse, 2026-12-09): the Qwen-Edit workflow with the `Qwen_Edit_Spine2D_Ver2` LoRA (strength 0.9, `strength` in the map) and a "classify into layers" prompt (`prompt`). One output, `sheet.png`: the character's parts in colored boxes. `tools/classify.py` turns it into arm layers (NEW_CHARACTER.md, "Arms").
