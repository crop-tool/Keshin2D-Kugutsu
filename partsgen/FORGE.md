# Drawing with a local Forge instead of Codex

partsgen normally has the **Codex CLI** draw every picture with OpenAI's GPT-Image, which uses your OpenAI plan.
This page shows how to switch some or all of that drawing to **Stable Diffusion WebUI Forge** on your own PC, through Forge's HTTP API.

- **Codex is still the default.** Nothing changes until you create `partsgen/forge.json` or set the environment variable `KESHIN2D_IMAGEGEN=forge`.
- This is **scaffolding**: the switch, the connection check and the plumbing work, but a local model does not do everything GPT-Image does. Some pictures still need Codex, a hand-made mask or a person's eye. See [What moves well and what doesn't](#what-moves-well-and-what-doesnt).
- It was built and tested with **Forge Neo** (`sd-webui-forge-neo`, commit `d70373eb`, Oct 2026) on an RTX 3080 Ti with 12 GB of VRAM and 16 GB of RAM.

## Two engines

| Engine | Model | How a picture is described | Status |
|---|---|---|---|
| `sdxl` (default in the example) | An SDXL/Illustrious checkpoint. Tested: `novaFurryXL_ilV180A` | A small **recipe** per picture: what area to repaint (a mask) and booru-style English tags. Adapted from the inpaint driver in `mesh-avatar-studio/work/cv-rig/forge-variants.py` | Works on the test PC |
| `qwen-edit` | Qwen-Image-Edit-2511 with its text encoder and VAE | The Codex prompt itself (written instructions such as "remove the hair") plus the same reference pictures | Plumbing works; too slow on the test PC (see below). Meant for a PC with 24 GB of VRAM and a Forge that supports Qwen |

**Don't use Krea for any of this.** A Krea inpaint request hung Forge at step 0 for 13 minutes, so the `sdxl` engine refuses Krea, and refuses to run without a checkpoint named.

## What you need

| Thing | Why | Notes |
|---|---|---|
| Forge started with `--api` | partsgen talks to `http://127.0.0.1:7860/sdapi/v1/…` | Add `--api` to `COMMANDLINE_ARGS` in `webui-user.bat`. Keep Forge running while partsgen draws. To use Forge on another PC, start it with `--api --listen` and put that PC's address in `url`. The API has no password, so only do that on a network you trust. |
| For `sdxl`: an SDXL checkpoint | Draws the repainted areas | Tested: `novaFurryXL_ilV180A.safetensors` with the VAE `SDXLLowerMemoryUse_v10.safetensors` |
| For `qwen-edit`: Qwen-Image-Edit | Follows the Codex prompts | `qwen-image-edit-2511-*.gguf`, the text encoder `qwen_2.5_vl_7b_fp8_scaled.safetensors` and the VAE `qwen_image_vae.safetensors`, plus Forge's built-in *ImageStitch Integrated* for the 2nd and later reference pictures. Together they need about 20 GB. |
| The usual partsgen setup | Python `.venv`, Real-ESRGAN and so on | [README.md](README.md) ("準備"). Codex is not needed for pictures that go to Forge. |

## Set it up

Run these from the repository's top folder in PowerShell.

1. Start Forge with `--api` and wait until its page loads.
2. Copy the example settings (the example uses the `sdxl` engine with novaFurryXL):

   ```powershell
   Copy-Item partsgen\forge.example.json partsgen\forge.json
   ```

3. Check `url`, `checkpoint` and `modules` in `partsgen/forge.json` (see [Settings](#settings)). `forge.json` is personal to your PC and git ignores it.
4. Check the connection. This lists every checkpoint and module your Forge has, and confirms that the ones you named exist:

   ```powershell
   .venv\Scripts\python -I partsgen\tools\pipeline.py forge-check
   ```

   `pipeline.py check` (the general readiness check) also shows the Forge lines once `forge.json` exists. Codex then shows as optional (`--`) instead of missing.

5. For `sdxl`, write the recipes for the pictures you want Forge to draw (next section). Pin everything else to Codex, or it fails with "no SDXL recipe".

## SDXL recipes

SDXL can't read partsgen's Japanese instructions, so each picture it draws needs a recipe. Put it in the character's folder as `partsgen/chars/<character>/prompts/forge/<output name>.json`, for example `prompts/forge/01_base_nohair.json` or `prompts/forge/62_mouth_sheet.json`. You can also write the same keys in `forge.json` under `"jobs"`. Examples are in [chars/_template/forge_example/](chars/_template/forge_example/).

Also put the character's tags in `prompts/forge/descriptors.txt` (one line). **It must pin the eye colour**, for example `1girl, solo, orange eyes, fair skin, headphones around neck`. Without the eye colour, the eyes drifted to another colour in the other project. A recipe can set its own `"descriptors"`: a mouth close-up should not mention eyes, so it sets `"descriptors_check": false`.

A recipe is one of three kinds:

- **`inpaint`**: repaint the masked area of one input picture with the tags, then paste the untouched original back everywhere outside the mask. Use it for removing things (hair, a head), adding things (tears, sweat) and changing an expression.
- **`img2img`**: redraw the whole input picture at a given strength (`denoise`). Use it for clean-up redraws.
- **`sheet`**: repaint the same masked area once per frame with different tags, and tile the frames into a grid (for example the 3×3 mouth sheet `62`). `null` frames use the input unchanged. partsgen's expression-sheet tools cut the sheet into an even grid and line each cell up with the reference, so tiled frames work with them.

| Key | Meaning |
|---|---|
| `recipe` | `inpaint`, `img2img` or `sheet` |
| `input` | Which input picture to start from, by the name the prompt uses (`base`, `nohair`, `mouth`, `eye` …). Default: the first one. |
| `tags`, `negative` | Booru-style English tags to add or avoid. The prompt becomes `style, descriptors, tags`. The default `style` is `anime style, detailed face, clean lineart, flat color`. A default negative list (blurry, low quality, extra eyes, photorealistic …) is always included. |
| `mask` | Mask picture, relative to the recipe's folder, the same size as the input. White means repaint. If the PNG has transparency, transparent means repaint (the other project's convention). |
| `mask_poly`, `mask_rect` | Instead of a mask picture: polygons in input-picture pixels, or `[x0, y0, x1, y1]` as fractions of the input size |
| `mask_grow` | Grow the mask by this many pixels |
| `denoise`, `inpainting_fill`, `padding`, `mask_blur` | Inpaint settings. Defaults: 0.85; 1 (start from the original); 48; 4. To remove something, use `denoise: 1.0` with `inpainting_fill: 0` (start from blurred surroundings). |
| `alpha` | Transparency of the result. `source` (default): keep the input's transparency. `key`: inside the mask, cut out a flat `key_color` background, so add `green background, simple background` to the tags. `none`: no transparency. |
| `frames`, `grid` | For `sheet`: a list of `{"tags": …, "negative": …}` or `null`, and `[columns, rows]` |
| `steps`, `cfg_scale`, `seed`, `checkpoint` … | Override any global setting for this picture |

How a picture is drawn: the input picture is put on white (or on `key_color` with `alpha: key`). Forge's *only masked* inpainting repaints the masked area with 48 pixels of context at about 1 megapixel. The result is pasted back into the original outside the mask, and the transparency is restored. With `seed: -1` each frame gets a random seed; with a fixed seed, frame *i* uses seed + 111·*i*.

## Switch between Codex and Forge

Who draws a picture is decided in this order (the first match wins):

1. **Per picture**: `"backend"` in a matching `"jobs"` entry of `forge.json`.
2. **For this run**: the environment variable `KESHIN2D_IMAGEGEN` (`forge` or `codex`).
3. **Default**: `"backend"` in `forge.json` (the example has `"forge"`).
4. **No `forge.json` and no variable**: Codex, exactly as before.

```powershell
# One run with Codex, without editing forge.json:
$env:KESHIN2D_IMAGEGEN = "codex"; .venv\Scripts\python -I partsgen\tools\pipeline.py draw mychara 00; Remove-Item Env:KESHIN2D_IMAGEGEN

# Back to Codex for good: delete partsgen\forge.json, or set "backend": "codex" in it.
```

To keep some pictures on Codex and send the rest to Forge, pin them in `forge.json`:

```json
"jobs": {
  "00":        {"backend": "codex"},
  "0[3-5]*":   {"backend": "codex"},
  "front_in_*": {"backend": "codex"}
}
```

The keys of `"jobs"` are output names (`01_base_nohair`, `62_mouth_sheet`, `design_front`, `front_in_2`, `74_hands_f`) or picture numbers (`01`, `62`). `*`, `?` and `[…]` work as wildcards. When several entries match, they are applied in the order written.

The switch covers all three drawing tools: `pipeline.py draw`, `hairdraw.py` (hair) and `handdraw.py` (hands).

## Where to look

For each picture, the job folder (`<work folder>/_jobs/j<number>/`, `…/hair/jobs/<name>/` or `…/_hands/_jobs/j<number>/`) holds:

- `out.txt`: what was sent (settings, the full prompt), the seed, how long it took, or Forge's error message.
- `<name>_mask.png` (`sdxl`): the mask that was used. `<name>_raw.png` (`qwen-edit`): Forge's picture before the background was cut out.
- `<name>.png`: the result that partsgen copies into the work folder, the same as with Codex.

As with Codex, a picture that is redrawn keeps its previous version in `_tries/`, and the tool writes a check picture on a green background to `_check/`. Forge draws one picture at a time, so partsgen queues Forge jobs even when you list several numbers. `timeout` applies to each picture (each frame of a sheet) and doesn't count waiting in line.

The request loads the checkpoint named in `forge.json`, which unloads what your Forge UI was using. With `restore_ui_model: true` (the default), Forge's settings point back at your UI's model afterwards, but the next generation in the UI has to reload it.

## Settings

All of these are optional in `forge.json`. Any of them except `backend`, `url` and `jobs` can also be set per picture.

| Key | Default | Meaning |
|---|---|---|
| `backend` | `"forge"` | Default drawer when `forge.json` exists: `"forge"` or `"codex"` |
| `engine` | `"qwen-edit"` (the example sets `"sdxl"`) | `sdxl` or `qwen-edit` |
| `url` | `http://127.0.0.1:7860` | Forge's address |
| `checkpoint` | empty | Checkpoint to load (as `forge-check` lists it, without ` [hash]`). Required for `sdxl`. |
| `modules` | `[]` | VAE / text encoder files (Forge's "VAE / Text Encoder" box) |
| `steps`, `cfg_scale`, `sampler`, `scheduler`, `seed` | 20, 2.5, Euler, Simple, -1 (the SDXL example: 24, 7, DPM++ 2M, Karras) | Sampling. For img2img and inpainting, Forge runs `steps × denoise` steps. |
| `descriptors` | empty | Character tags for `sdxl`; usually in the character's `prompts/forge/descriptors.txt` |
| `max_pixels` | 1048576 | Forge draws at most about this many pixels; partsgen enlarges the result to the size the tools expect |
| `timeout` | 900 (the example: 300) | Seconds per picture |
| `restore_ui_model` | `true` | Point Forge's settings back at the UI's model after each picture |
| `key_color`, `key_tolerance`, `key_hole_tolerance`, `key_edge` | `[0, 255, 0]`, 60, 35, 2 | Flat background colour to cut out, and how strictly (border-connected, enclosed gaps such as between hair strands, soft-edge width) |
| `qwen-edit` only: `mode`, `denoise`, `ref_max_side`, `max_side`, `transparent`, `prompt_suffix`, `negative_prompt`, `picture_index_base` | auto, 1.0, 1024, 1536, auto, —, —, 0 | See below |

### The `qwen-edit` engine

It sends the Codex prompt, minus the lines that only make sense for Codex ("use the image generation tool", "save it as …png", "report the path", the alpha-channel note). A first line maps the pictures (`Picture 0 = base.png, Picture 1 = nohair.png`). If the first picture has the output's shape, it is used as the img2img starting point (`mode: auto`); otherwise all pictures are references. When the prompt asks for a transparent background, Forge is asked for a flat `key_color` background, which is then cut out. A Forge-only prompt can replace the Codex one: put a file with the same name in a `forge/` folder next to it (for example `prompts/forge/prompt_01.txt`).

On the test PC (12 GB GPU, 16 GB RAM), Qwen-Image-Edit-2511 Q3 plus its 9 GB text encoder did not fit in memory. Loading took about 8 minutes, and the first of 20 steps had not finished after another 7 minutes. Expect it to need a 24 GB GPU and 32 GB of RAM.

## What moves well and what doesn't

partsgen asks for about 40–50 pictures per character. With the `sdxl` engine:

| Pictures | What they ask | With SDXL inpainting |
|---|---|---|
| 62–68 mouth sheets | Frames of the same mouth | Good fit: one inpaint per frame inside a mouth mask |
| 61, 63, 65, 67 eye sheets | Frames of the same eye with **no iris** (white only) | Partly: closed/half/smiling frames inpaint well, but "white eye, no iris" is hard for SDXL |
| 01 remove hair, 11 neck down, 36 head without face parts, 20/21 tears/sweat | Remove or add something in a known area | Plausible with a mask; check the result closely |
| 30, 31, 33, 35, 22–27 single parts drawn big | Isolate one part (an iris, an eyebrow) on a transparent background | Weak: SDXL redraws the crop but doesn't isolate the part |
| 00 front view | Redraw the original drawing into a straight-on base picture | No (pose change). Keep on Codex, or start from a picture that is already front-facing |
| 03, 03b, 04, 05, 12, 13 | Keep only one layer, completing what was hidden | Weak |
| Hair (`hairdraw.py`) and hands (`handdraw.py`) | Restyle, or draw one marked lock in place | Not tried |

What depends on GPT-Image and doesn't carry over:

- **Following written instructions.** SDXL needs a mask and tags for every picture. Someone (you or the coding agent) has to make the mask, and a mask is only easy when you know where the thing is.
- **Transparent output.** Handled with `alpha: source` (keep the input's) or `alpha: key` (cut out a flat background). Edges can keep a faint rim. Parts that are the key colour are cut out by mistake, so change `key_color` for a green character.
- **Isolating one part on a clean background**, and **inventing what was hidden** (the back hair under the front hair).

## Tested so far

- `pipeline.py forge-check` and `pipeline.py check` against Forge Neo with both engines' settings.
- `sdxl`: `pipeline.py draw` with a throwaway copy of the bundled Chiwa character. Pictures were rendered from the Chiwa avatar, since the original work folder isn't in the repository: `01` (remove the hair, using a mask taken from the viewer's with-hair and hairless renders) and `62` (the 3×3 mouth sheet, 8 repainted frames).
- `qwen-edit`: one picture (`00`) sent. It timed out on the test PC for memory reasons.
- With no `forge.json` and no `KESHIN2D_IMAGEGEN`, the tools take the unchanged Codex path. That was checked with a stand-in `codex` program against the previous version of the code: same requests, same output files, same messages. No real Codex CLI or character work folders were on the test PC.

Not tested: `hairdraw.py` and `handdraw.py` on Forge, eye sheets, a whole character, and other Forge builds and models.
