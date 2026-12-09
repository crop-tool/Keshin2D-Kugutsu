# Forge sourcing block — draft for chargen guide

//TODO: kill this doc and migrate it into NEW_CHARACTER

## The block

Character/pose tags first, then this tail verbatim:

```
[style/quality tags], [character tags], [pose/framing]
cel shading BREAK simple_background, grey_background, blank_background, solid_background, (flat_color:0.65)
```

Negative prompt:

```
cropped hands, arms crossed, hands on hips, gradient_background, two-tone_background, scenery, detailed_background, drop_shadow, shadow, floor, ground, vignette, border, white_border, frame, light_particles, dust, bokeh, depth_of_field, photorealistic
```

Settings: 832x1152, 28 steps, DPM++ 2M Karras, **CFG 5.5** (was 7)

Pose/framing tags that were in test prompts:
`hands visible, cowboy shot, waist up, a-pose, arms at sides separated from body, headroom above head/ears`

## Why grey, not white/cream/green

- A/B (seeds 121081-83): old recipe (`solid cream background`, CFG 7)
  wandered white-ish / white-ish / pink-cream seed to seed. BREAK+white+CFG 5.5
  gave uniform near-white, corner std ~0.5, all three seeds.
- Grey set (nurse/mechanic/barista/librarian, seeds 121091-94): white uniform,
  tank top, blouse, turtleneck and silver hair all separated cleanly — nothing
  white-on-white for flood-key to eat in eyes/clothes. Corner std <=1.0.
- Grey level itself wanders (~145-189) seed to seed; harmless, keying reads
  the corner color.
- Exception: a grey-heavy character (silver/grey fur + grey outfit) — swap
  `grey_background` back to `white_background`, or green if she's white+grey.

## ControlNet A-pose (tested 2026-12-09, after the draft above)

Not always-on, no script wraps it yet — it is per-request
`alwayson_scripts.controlnet` in the txt2img API payload:

- Skeleton: `chargen/template/guides/a-pose.waist.png` (832x1152, tailored:
  big head points, hips low, knees at frame edge). Skeleton proportions
  dictate body proportions — the full-body skeleton gave small heads and
  stretched giantess bodies; the waist skeleton fixed both.
- Model `noobai_openpose_pre`, weight 0.9, Balanced, Crop and Resize,
  guidance 0.0-1.0.
- **Module must be `"None"` capitalized.** Lowercase `"none"` silently
  disables the unit; output is pixel-identical to no ControlNet. Verify by
  diffing same-seed output against a no-ControlNet run.
- Result on the professions set: all four front-facing, symmetric A-pose,
  hands in frame, normal head size. Background corner std ~1.6-2.2 (vs
  <=1.0 prompt-only); flood-key tolerance ~45 absorbs that easily.

Example txt2img payload (skeleton image is base64 of \template\guides\a-pose.waist.png):

```json
{
  "prompt": "<character tags>, hands visible, cowboy shot, waist up, a-pose, arms at sides separated from body, headroom above head, cel shading BREAK simple_background, grey_background, blank_background, solid_background, (flat_color:0.65)",
  "negative_prompt": "full body, cropped hands, arms crossed, hands on hips, gradient_background, two-tone_background, scenery, detailed_background, drop_shadow, shadow, floor, ground, vignette, border, white_border, frame, light_particles, dust, bokeh, depth_of_field, photorealistic",
  "width": 832, "height": 1152, "steps": 28, "cfg_scale": 5.5,
  "sampler_name": "DPM++ 2M Karras", "seed": -1, "save_images": true,
  "alwayson_scripts": {
    "controlnet": {"args": [{
      "enabled": true,
      "module": "None",
      "model": "noobai_openpose_pre",
      "weight": 0.9,
      "image": "<base64 a-pose.waist.png>",
      "resize_mode": "Crop and Resize",
      "guidance_start": 0.0, "guidance_end": 1.0,
      "control_mode": "Balanced", "pixel_perfect": false
    }]}
  }
}
```

POST to `http://x.x.x.x:7860/sdapi/v1/txt2img` on Forge. Response
`images[0]` is the gal, `images[1]` the ControlNet preview. Long prompts
blow the Windows command line — write the JSON to a file and
`curl -d @file.json`, never inline.
