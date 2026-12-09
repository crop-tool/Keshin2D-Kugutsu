"""Clean a picture on the green background (0, 255, 66) before see-through. Writes a new file.

  python green_clean.py <in.png> <out.png> [--speck 600]

- strongly green pixels become exactly the background green (holes between hair strands included);
- mixed edge pixels lose their green spill (green channel capped at max(red, blue));
- specks: non-green blobs smaller than --speck px (not touching the character) become background.
Leaves the character's own colors alone unless they are green, so check that nothing on her is green first.
"""
import argparse
import os
import shutil

import cv2
import numpy as np
from PIL import Image

KEY = np.array([0, 255, 66])
ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("out")
ap.add_argument("--speck", type=int, default=600, help="separate blobs smaller than this many px are removed; lower it for small floating parts")
a = ap.parse_args()

im = np.asarray(Image.open(a.src).convert("RGB")).astype(int)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
bg = (g - np.maximum(r, b) > 90) & (g > 150)
spill = ~bg & (g > np.maximum(r, b) + 8)
out = im.copy()
out[bg] = KEY
out[..., 1] = np.where(spill, np.maximum(r, b), out[..., 1])

n, lab, st, _ = cv2.connectedComponentsWithStats((~bg).astype(np.uint8), connectivity=8)
small = [i for i in range(1, n) if st[i, 4] < a.speck]
specks = np.isin(lab, small)
out[specks] = KEY
Image.fromarray(out.astype(np.uint8)).save(a.out)
side = os.path.splitext(a.src)[0] + ".json"  # align_eyes.py's frame record travels with the picture
if os.path.exists(side):
    shutil.copyfile(side, os.path.splitext(a.out)[0] + ".json")
print("background %d px, despilled %d px, specks removed %d px in %d blobs" % (bg.sum(), spill.sum(), specks.sum(), len(small)))
