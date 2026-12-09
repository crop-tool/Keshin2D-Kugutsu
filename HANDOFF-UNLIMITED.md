# Handoff for Claude: steal Keshin2D-Unlimited's full-body rig

Hi Claude — Crops wants the full-body rig from **sa2kiryo/Keshin2D-Unlimited**
adapted into our rotejin-based Keshin2D-Kugutsu, rather than switching bases.
Sequencing (full-body port vs. extraction fixes) is your call to weigh in on.

## The repo (verified 2026-12-09 via GitHub API)
- https://github.com/sa2kiryo/Keshin2D-Unlimited — 138 stars, MIT code,
  pushed 2026-12-07, hard fork of rotejin/Keshin2D (split Nov 30).
- Tagline: "full-body, soft-motion 2D avatar (based on rotejin/Keshin2D)".
- Bundled models `usagi` and `akuma` are full-body, built from single
  pictures with its own partsgen. **Their art is NOT MIT — do not ship it.**
- README.en.md exists; control panel and character-building docs are Japanese.
- Character building there assumes Codex imagegen + Real-ESRGAN; our chargen
  pipeline (Forge + See-through + manual layer surgery) replaces that part.

## What Crops wants from it
1. **Full-body rig** adapted into Kugutsu: body bounce, waist/legs, torso
   twist, skirt/petticoat/arm/ribbon sway. This is Dolltoys dance-zone
   material, not just a talking head. Waist-up is an acceptable first step.
2. **Lip-sync later** (definitely): candidates are Unlimited's vowel +
   voice calibration, or suemaru/Keshin2D's simpler WAV-driven lip-sync
   (suemaru is the one true fork worth a look: WAV lip-sync, glasses
   following, talking-video export, external sway drive `__physDrive`).
3. ~~OBS transparent browser-source link~~ — already have it (Crops, Dec 9).

## Known incompatibilities (from the Dec 8 fork review)
- Unlimited's char.json **format 2 is incompatible** with rotejin/partsgen —
  our existing models (shiori-b, nieve-b3, plushmoth, maskeddeer,
  plushdeer, maskedmoth, princess2, simplegal3) won't load there, and its
  models won't load in ours without a converter or a rig port.
- It diverged before rotejin v0.2.0, so it lacks gestures/acts/chibi/remote.
- Softer motion + auto-calibration of eye/mouth placement are also in there
  if they're cheap to take.

## Current state on our side (WORKBENCH, E:\robot\keshin2d)
- Base: rotejin/Keshin2D, your translation + partsgen Forge support.
- Chargen: `chargen/NEW_CHARACTER.md` guide works; See-through on ICEBOX
  Comfy (:6900) for normal gals. Plush/masked critters break See-through
  (fur = back_hair; masks inpainted grey) — manual layer surgery from the
  aligned source is the proven fallback (silhouette→back_hair, ellipse→head,
  extracted eyes/buttons, scaffold run folder, extras cleared).
- Known cosmetic flaw in current bust-frame models: antennae/antler tips
  crop at the frame top (align scales by eye spacing; bust template has
  little headroom). A waist-up/full-body frame would fix this properly.
- Nothing new is in git or index.json yet; naming is Crops's call.

## Ask
Assess the port: what's the smallest slice of Unlimited's rig (body bounce +
waist + arm/skirt sway) that lands in Kugutsu without breaking our model
format, and does a format converter make more sense than a rig port?
Crops would rather hear your sequencing opinion before anyone starts.
