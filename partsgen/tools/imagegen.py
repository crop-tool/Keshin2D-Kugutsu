# -*- coding: utf-8 -*-
"""絵を描かせる先（バックエンド）を選ぶ。既定は Codex CLI（今までどおり。この道具は何もしない）。

Forge（Stable Diffusion WebUI Forge / Forge Neo の HTTP API。起動に --api が要る）に描かせるのは、次のどちらかを設定したときだけ:
  - partsgen/forge.json がある（partsgen/forge.example.json を写して書き換える。PC ごとの物なので git に入れない。.gitignore 済み）
  - 環境変数 KESHIN2D_IMAGEGEN=forge（forge.json が無ければ、URL などは下の DEFAULTS を使う）
どちらも無ければ、configured() が False を返し、描かせ方は前とまったく同じ（pipeline.py・hairdraw.py・handdraw.py の Codex の処理を、そのまま通る）。

絵ごとに、描かせる先を選べる（forge.json の "jobs"。キーは、出力の名前か番号。* ? の入った名前の型も書ける）:
  "jobs": {"6?_*": {"backend": "codex"}, "01_base_nohair": {"steps": 30, "prompt_suffix": "..."}}
描かせる先の決め方: jobs に "backend" があれば、それ → 環境変数 KESHIN2D_IMAGEGEN → forge.json の "backend" → "codex"。

Forge には、Codex に渡すのと同じ絵（入力の順も同じ）と、Codex への指示文から Codex のためだけの文（ファイルの保存・報告・コードを使わない）を除いた物を渡す。
指示文を Forge 用に書き直したいときは、その指示文と同じフォルダの forge/ に、同じ名前で置く（例 chars/<キャラ>/prompts/forge/prompt_01.txt）。
透過の背景は、Forge では描けないので、単色（key_color）で塗らせて、ここで切り抜く（key_out）。
使い方と設定の項目は partsgen/FORGE.md（英語）。確かめるのは pipeline.py forge-check。
"""
import base64, fnmatch, hashlib, io, json, math, os, re, sys, threading, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PARTSGEN = os.path.dirname(HERE)
CONFIG = os.path.join(PARTSGEN, "forge.json")
ENV = "KESHIN2D_IMAGEGEN"

# forge.json に書かなかった項目の値（Forge Neo + Qwen-Image-Edit-2511 で確かめた）
DEFAULTS = {
    "backend": "forge",                 # forge.json があるときの、既定の描かせる先
    "engine": "qwen-edit",              # qwen-edit: 指示文と見本の絵で描かせる（Qwen-Image-Edit）。sdxl: 絵ごとのレシピ（マスクとタグ）で塗り直す
    "url": "http://127.0.0.1:7860",
    "descriptors": "",                  # sdxl: キャラの特徴のタグ（目の色を必ず入れる）。ふつうは chars/<キャラ>/prompts/forge/descriptors.txt に書く
    "checkpoint": "",                   # 空なら、Forge で今選ばれているモデルのまま
    "modules": [],                      # テキストエンコーダー・VAE（Forge の「VAE / Text Encoder」欄。ファイル名）
    "steps": 20,
    "cfg_scale": 2.5,
    "sampler": "Euler",
    "scheduler": "Simple",
    "seed": -1,
    "negative_prompt": "",
    "prompt_suffix": "",
    "mode": "auto",                     # auto: 1 枚目の入力と、出す絵の縦横の比が同じなら img2img（1 枚目を下地に）、違えば txt2img
    "denoise": 1.0,                     # img2img の強さ（編集のモデルは 0.9 以上）
    "max_side": 1536,                   # 出す絵の長い辺の上限（大きさは、指示文の「1024×1536」などから取る）
    "max_pixels": 1048576,              # Forge に描かせる大きさの上限（画素数。Qwen-Image-Edit は約 100 万画素で学習）。大きい絵は、縦横の比のまま縮めて描かせ、受け取ってから拡大する
    "ref_max_side": 1024,               # 見本の絵の長い辺の上限（大きいと、Forge の 1 枚の時間とメモリが大きく増える）
    "picture_index_base": 0,            # Forge Neo は、見本を Picture 0, Picture 1, … と数える
    "key_color": [0, 255, 0],           # 透過の絵を描かせるときの、背景の色（キャラに無い色にする）
    "key_tolerance": 60,                # 背景とみなす、背景の色からの距離（RGB）
    "key_hole_tolerance": 35,           # まわりとつながっていない所（髪のすき間など）を、背景とみなす距離
    "key_edge": 2,                      # ふちの半透明にする幅（画素）
    "key_dominance": [30, 90],          # key_color が原色（緑・青）のとき: その成分が、ほかの成分より、これだけ大きければ背景（ふちとつながった所 / どこでも）
    "transparent": "auto",              # auto: 指示文が透過の背景を求めているとき（「背景は透過」など）
    "timeout": 900,                     # 1 枚の上限（秒。順番待ちは含めない）
    "restore_ui_model": True,           # 描いたあと、Forge の画面で選んでいたモデルの設定に戻す
}
_LOCK = threading.Lock()                # Forge は 1 枚ずつ描くので、1 枚ずつ送る（時間切れを、順番待ちで使い切らないように）
_cfg = None


def _load():
    global _cfg
    if _cfg is None:
        if os.path.isfile(CONFIG):
            try:
                with open(CONFIG, encoding="utf-8") as f:
                    _cfg = json.load(f)
            except ValueError as e:
                sys.exit("partsgen/forge.json is not valid JSON: %s" % e)
            if not isinstance(_cfg, dict):
                sys.exit("partsgen/forge.json must be a JSON object")
        else:
            _cfg = None
    return _cfg


def configured():
    """Forge の設定（forge.json か、環境変数 KESHIN2D_IMAGEGEN）があるか。無ければ、道具は前と同じに動く"""
    return bool(os.environ.get(ENV)) or _load() is not None


def settings():
    s = dict(DEFAULTS)
    s.update({k: v for k, v in (_load() or {}).items() if not k.startswith("_") and k != "jobs"})
    return s


def _job_entries(job_id, out):
    """forge.json の jobs のうち、この絵に当てはまる物（書いた順）"""
    keys = [k for k in (job_id, out) if k]
    for pat, v in ((_load() or {}).get("jobs") or {}).items():
        if pat.startswith("_") or not isinstance(v, dict):
            continue
        if any(fnmatch.fnmatchcase(k, pat) for k in keys):
            yield v


def job_settings(job_id, out):
    s = settings()
    for v in _job_entries(job_id, out):
        s.update({k: x for k, x in v.items() if not k.startswith("_")})
    return s


def backend_for(job_id, out=None):
    """その絵を描かせる先（"codex" か "forge"）"""
    if not configured():
        return "codex"
    pinned = [v["backend"] for v in _job_entries(job_id, out) if v.get("backend")]
    if pinned:
        b = pinned[-1]
    elif os.environ.get(ENV):
        b = os.environ[ENV]
    elif _load() is not None:
        b = _load().get("backend", DEFAULTS["backend"])
    else:
        b = "codex"
    b = str(b).strip().lower()
    if b not in ("codex", "forge"):
        sys.exit("Unknown image backend %r (use \"codex\" or \"forge\"; set in %s or partsgen/forge.json)" % (b, ENV))
    return b


def codex_needed(jobs=None):
    """Codex CLI が要るか。jobs は [(job_id, out), ...]（None なら、設定から分かる範囲で）"""
    if not configured():
        return True
    if jobs is not None:
        return any(backend_for(j, o) == "codex" for j, o in jobs)
    if backend_for("", "") == "codex":
        return True
    return any(isinstance(v, dict) and str(v.get("backend", "")).lower() == "codex" for v in ((_load() or {}).get("jobs") or {}).values())


def forge_used():
    """Forge に描かせる絵があるか（既定が forge か、jobs に "backend": "forge" がある）"""
    if not configured():
        return False
    if backend_for("", "") == "forge":
        return True
    return any(isinstance(v, dict) and str(v.get("backend", "")).lower() == "forge" for v in ((_load() or {}).get("jobs") or {}).values())


# ---------------------------------------------------------------- HTTP
def _url(s, path):
    return s["url"].rstrip("/") + path


def _get(s, path, timeout=15):
    with urllib.request.urlopen(_url(s, path), timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _post(s, path, body, timeout):
    req = urllib.request.Request(_url(s, path), data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def _http_error(e):
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = e.read().decode("utf-8", "replace")
        except OSError:
            body = ""
        return "HTTP %d %s" % (e.code, body[:600])
    return "%s: %s" % (type(e).__name__, e)


# ---------------------------------------------------------------- 指示文
CODEX_ONLY = [re.compile(p) for p in (
    r"^\s*\d+\.\s*必ず画像生成ツール",              # rules.txt の 1（コードを使わない）
    r"^\s*最後に、保存したファイル",                  # 報告
    r"アルファ（不透明度）が\s*0",                    # rules.txt の 6（Codex が透過を見誤る対策）
    r"ほかのファイルは作らないでください",
)]
TRANSPARENT_RE = re.compile(r"背景は透過|透過にしてください|透過の背景|透過背景|transparent background", re.I)
SIZE_RE = re.compile(r"(\d{3,4})\s*[×xX]\s*(\d{3,4})")


def adapt_prompt(text):
    """Codex への指示文から、Codex のためだけの文（画像生成ツールを使う・作業フォルダに保存する・報告する）を除く"""
    t = text.replace("\r\n", "\n")
    t = re.sub(r"（作業フォルダにも同じもの[^）]*）", "", t)
    t = re.sub(r"作業フォルダにも同じもの[^。\n]*。", "", t)
    t = t.replace("画像生成ツール（image generation）を使って、", "").replace("画像生成ツール（image generation）で", "")
    t = re.sub(r"描き、\s*作業フォルダに[^。\n]*?保存してください", "描いてください", t)
    t = re.sub(r"[^。\n]*作業フォルダに[^。\n]*保存[^。\n]*。", "", t)
    return "\n".join(l for l in t.split("\n") if not any(p.search(l) for p in CODEX_ONLY)).strip()


def forge_prompt_file(src):
    """指示文 src の Forge 用の書き直し（同じフォルダの forge/ に、同じ名前）。無ければ None"""
    if not src:
        return None
    p = os.path.join(os.path.dirname(src), "forge", os.path.basename(src))
    return p if os.path.isfile(p) else None


def _color_name(c):
    return "RGB(%d, %d, %d) (#%02X%02X%02X)" % (c[0], c[1], c[2], c[0], c[1], c[2])


def build_prompt(s, text, names, prompt_src, subs, transparent):
    """Forge に渡す指示文。見本の絵の番号と名前の対応を前に、背景の塗り方を後ろに付ける"""
    body = None
    if s.get("prompt_file"):
        p = s["prompt_file"] if os.path.isabs(s["prompt_file"]) else os.path.join(PARTSGEN, s["prompt_file"])
        body = open(p, encoding="utf-8").read()
    elif s.get("prompt"):
        body = s["prompt"]
    elif forge_prompt_file(prompt_src):
        body = open(forge_prompt_file(prompt_src), encoding="utf-8").read()
    if body is not None:
        for k, v in (subs or {}).items():
            body = body.replace("{" + k + "}", str(v))
        body = body.strip()
    else:
        body = adapt_prompt(text)
    if transparent:
        body = body.replace("背景は透過にしてください", "背景は、最後の Background の指示どおり、単色で塗りつぶしてください")
    head = ""
    if names:
        b = int(s.get("picture_index_base", 0))
        head = ("Reference pictures, in this order: " + ", ".join("Picture %d = %s.png" % (b + i, n) for i, n in enumerate(names))
                + ". The instructions below refer to them by these file names. Draw one new picture.\n\n")
    tail = ""
    if transparent:
        k = _color_name(s["key_color"])
        tail += ("\n\nBackground: fill every background pixel with one flat, uniform color, pure %s. "
                 "The background must be completely plain: no gradient, shadow, floor, glow, texture, frame or text. "
                 "Do not use this color anywhere on the subject." % k)
    if s.get("prompt_suffix"):
        tail += "\n\n" + str(s["prompt_suffix"]).strip()
    return head + body + tail


# ---------------------------------------------------------------- 絵
def _snap(v):
    return max(64, int(round(v / 16.0)) * 16)


def out_size(s, text, first, hint):
    """出す絵の大きさ: jobs の size → 道具が決めた大きさ → 指示文の「1024×1536」など → 1 枚目の入力の大きさ。長い辺は max_side まで"""
    if s.get("size"):
        w, h = s["size"]
    elif hint:
        w, h = hint
    else:
        m = SIZE_RE.search(text or "")
        if m:
            w, h = int(m.group(1)), int(m.group(2))
        elif first is not None:
            w, h = first.size
        else:
            w, h = 1024, 1024
    lim = float(s.get("max_side") or 0)
    if lim and max(w, h) > lim:
        r = lim / max(w, h)
        w, h = w * r, h * r
    return _snap(w), _snap(h)


def gen_size(s, w, h):
    """Forge に描かせる大きさ（max_pixels まで縮める。縦横の比は保つ）"""
    mp = float(s.get("max_pixels") or 0)
    if mp and w * h > mp:
        r = math.sqrt(mp / (w * h))
        return _snap(w * r), _snap(h * r)
    return w, h


def _flatten(im, color):
    from PIL import Image
    im = im.convert("RGBA")
    bg = Image.new("RGBA", im.size, tuple(int(v) for v in color) + (255,))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def _b64(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _cap(im, lim):
    from PIL import Image
    if lim and max(im.size) > lim:
        r = float(lim) / max(im.size)
        im = im.resize((max(1, int(round(im.width * r))), max(1, int(round(im.height * r)))), Image.LANCZOS)
    return im


def _nearest(mask):
    """各画素から、いちばん近い mask の画素の座標（[H, W, 2]）"""
    import numpy as np, cv2
    _, lbl = cv2.distanceTransformWithLabels((~mask).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    zy, zx = np.where(mask)
    table = np.zeros((lbl.max() + 1, 2), np.int64)
    table[lbl[zy, zx]] = np.stack([zy, zx], 1)
    return table[lbl]


def key_out(im, key, tol=60, hole_tol=35, edge=2, dominance=(30, 90)):
    """単色の背景を切り抜いて、透過の絵にする。
    背景の色が、緑・青のような原色（key_color の 1 つの成分が、ほかより 128 以上大きい）なら、色の「その成分が勝っている度合い」で見分ける
    （グリーンバックと同じ。SDXL は、頼んだ緑をそのまま塗らず、薄い緑・ミント色で塗ることがある）。そうでなければ、背景の色からの距離で見分ける。
    背景 = 絵のふちからつながった、背景らしい所（と、つながっていなくても、とても背景らしい所 = 髪のすき間など）。
    ふちの edge 画素は、いちばん近い中身の色 F と、いちばん近い背景の色 B の混ざり具合から、不透明度を決め、背景の色を抜く"""
    import numpy as np, cv2
    from PIL import Image
    a = np.asarray(im.convert("RGB")).astype(np.float32)
    k = np.asarray(key, np.float32)
    c = int(np.argmax(k)); o = [i for i in range(3) if i != c]
    primary = k[c] - k[o].max() >= 128
    border = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    if primary:
        dom = a[..., c] - np.maximum(a[..., o[0]], a[..., o[1]])            # 背景の成分が、ほかの成分より、どれだけ大きいか
        cand, hole = dom > dominance[0], dom > dominance[1]
    else:
        near = border[np.linalg.norm(border - k, axis=1) < 120]
        bg0 = np.median(near, axis=0) if len(near) >= 0.25 * len(border) else k
        d = np.linalg.norm(a - bg0, axis=2)
        cand, hole = d < tol, d < hole_tol
    n, lab = cv2.connectedComponents(cand.astype(np.uint8), connectivity=4)
    edge_lab = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    core = np.isin(lab, edge_lab[edge_lab > 0]) | hole
    band = (cv2.dilate(core.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=max(1, int(edge))) > 0) & ~core
    solid = ~core & ~band
    bg = np.median(a[core], axis=0) if core.any() else k
    alpha = np.where(core, 0.0, 1.0).astype(np.float32)
    if band.any() and solid.any() and core.any():
        # 帯の画素ごとに、いちばん近い中身の色 F と背景の色 B を取り、C = α·F + (1−α)·B として α を出す
        by, bx = np.where(band)
        fs, bs = _nearest(solid)[by, bx], _nearest(core)[by, bx]
        F, B, C = a[fs[:, 0], fs[:, 1]], a[bs[:, 0], bs[:, 1]], a[by, bx]
        fb = F - B
        al = np.clip(((C - B) * fb).sum(1) / np.maximum((fb * fb).sum(1), 1.0), 0, 1)
        alpha[by, bx] = al
        safe = np.maximum(al, 1e-3)[:, None]
        col = np.where(al[:, None] > 0.02, np.clip((C - (1 - al[:, None]) * B) / safe, 0, 255), F)
        if primary:                                                          # 背景の色のにじみを抜く（その成分を、ほかの成分の大きい方まで）
            col[:, c] = np.minimum(col[:, c], np.maximum(col[:, o[0]], col[:, o[1]]) + 8)
        a[by, bx] = col
    a[alpha <= 0] = 0
    out = np.dstack([a, alpha * 255.0]).round().clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA"), bg


# ---------------------------------------------------------------- 描かせる
def _write_log(path, log):
    open(path, "w", encoding="utf-8", newline="\n").write("\n".join(log) + "\n")


def _request(s, mode, body, log):
    """Forge に 1 回頼む（1 枚ずつ）。返り値は (絵, info, エラー)。経過は log に足す"""
    from PIL import Image
    t0 = time.time()
    with _LOCK:
        t1 = time.time()
        err = None
        try:
            r = _post(s, "/sdapi/v1/%s" % mode, body, timeout=float(s["timeout"]))
        except Exception as e:  # noqa: BLE001  時間切れ・接続できない・Forge の中の失敗
            err = _http_error(e)
            if "timed out" in err.lower():
                try:
                    _post(s, "/sdapi/v1/interrupt", {}, timeout=10)
                except Exception:  # noqa: BLE001
                    pass
    took = time.time() - t1
    if err:
        log.append("error after %.0f s: %s" % (took, err))
        return None, {}, "Forge: %s" % err[:200]
    info = {}
    try:
        info = json.loads(r.get("info") or "{}")
    except ValueError:
        pass
    imgs = r.get("images") or []
    if not imgs:
        log.append("no image in the response: " + json.dumps({k: v for k, v in r.items() if k != "images"}, ensure_ascii=False)[:1500])
        return None, info, "Forge returned no image"
    log.append("%s done in %.0f s (waited %.0f s)  seed %s  model %s" % (mode, took, t1 - t0, info.get("seed"), info.get("sd_model_name")))
    info["_took"] = took
    return Image.open(io.BytesIO(base64.b64decode(imgs[0].split(",", 1)[-1]))), info, None


def _base_body(s, w, h, seed=None):
    body = {"width": w, "height": h, "steps": int(s["steps"]), "cfg_scale": float(s["cfg_scale"]), "sampler_name": s["sampler"],
            "scheduler": s["scheduler"], "seed": int(s["seed"] if seed is None else seed), "batch_size": 1, "n_iter": 1,
            "send_images": True, "save_images": True,
            "override_settings": {}, "override_settings_restore_afterwards": bool(s.get("restore_ui_model", True))}
    if s.get("checkpoint"):
        body["override_settings"]["sd_model_checkpoint"] = s["checkpoint"]
    if s.get("modules"):
        body["override_settings"]["forge_additional_modules"] = list(s["modules"])
    return body


def forge_generate(job_dir, out, names, text, prompt_src=None, subs=None, size=None, job_id=None, chardir=None):
    """job_dir にある見本の絵（<名前>.png。names の順）と指示文 text で、Forge に 1 枚描かせ、job_dir/<out>.png に書く。
    記録は job_dir/out.txt（Codex と同じ場所）。返り値は (できたか, 一言)。
    engine が "sdxl" なら、指示文は使わず、キャラの prompts/forge/<出力の名前>.json（レシピ）で描く（sdxl_generate）"""
    s = job_settings(job_id, out)
    if str(s.get("engine", "qwen-edit")).lower() == "sdxl":
        return sdxl_generate(s, job_dir, out, names, text, size, job_id, chardir)
    from PIL import Image
    log_path = os.path.join(job_dir, "out.txt")
    log = ["backend: forge (qwen-edit)  url: %s" % s["url"]]
    ims = [Image.open(os.path.join(job_dir, n + ".png")) for n in names]
    tr = s.get("transparent", "auto")
    transparent = bool(TRANSPARENT_RE.search(text or "")) if tr == "auto" else bool(tr)
    prompt = build_prompt(s, text, list(names), prompt_src, subs, transparent)
    W, H = out_size(s, text, ims[0] if ims else None, size)          # 道具に返す大きさ
    w, h = gen_size(s, W, H)                                           # Forge に描かせる大きさ
    fill = s["key_color"] if transparent else (255, 255, 255)
    flat = [_flatten(im, fill) for im in ims]
    mode = s.get("mode", "auto")
    if mode == "auto":
        mode = "img2img" if flat and abs(math.log((flat[0].width / float(flat[0].height)) / (w / float(h)))) < 0.02 else "txt2img"
    body = _base_body(s, w, h)
    body.update({"prompt": prompt, "negative_prompt": s.get("negative_prompt", "")})
    refs = flat
    if mode == "img2img":
        if not flat:
            return False, "img2img needs at least one input picture"
        body.update({"init_images": [_b64(flat[0].resize((w, h), Image.LANCZOS))], "denoising_strength": float(s["denoise"]), "resize_mode": 0})
        refs = flat[1:]
    if refs:
        body["alwayson_scripts"] = {"ImageStitch Integrated": {"args": [True, [_b64(_cap(r, s.get("ref_max_side"))) for r in refs], int(s.get("ref_max_side") or 0)]}}
    shown = {k: v for k, v in body.items() if k not in ("prompt", "init_images", "alwayson_scripts")}
    log.append("mode: %s  size: %dx%d (drawn at %dx%d)  inputs: %s  transparent: %s" % (mode, W, H, w, h, ", ".join("%s %dx%d" % (n, im.width, im.height) for n, im in zip(names, ims)), transparent))
    log.append("request: " + json.dumps(shown, ensure_ascii=False))
    log.append("prompt:\n" + prompt)
    raw, info, err = _request(s, mode, body, log)
    if err:
        _write_log(log_path, log)
        return False, err
    raw.save(os.path.join(job_dir, out + "_raw.png"))
    if raw.size != (W, H):
        raw = raw.convert("RGB").resize((W, H), Image.LANCZOS)        # 縮めて描かせた絵を、頼んだ大きさへ（切り抜く前に）
    if transparent:
        res, bg = key_out(raw, s["key_color"], s["key_tolerance"], s["key_hole_tolerance"], s["key_edge"], s["key_dominance"])
        log.append("keyed background %s (asked for %s)" % (tuple(int(v) for v in bg), tuple(s["key_color"])))
    else:
        res = raw.convert("RGB")
    res.save(os.path.join(job_dir, out + ".png"))
    _write_log(log_path, log)
    return True, "(Forge %d s, seed %s)" % (info["_took"], info.get("seed"))


# ---------------------------------------------------------------- SDXL（マスクを塗り直す。mesh-avatar-studio の forge-variants.py をもとにした）
# SDXL は、日本語の指示文（「髪を取り除いて」）を読めない。絵ごとに「レシピ」を書く:
#   <キャラ>/prompts/forge/<出力の名前>.json（例 chars/mychara/prompts/forge/01_base_nohair.json）か、forge.json の jobs:
#   {"recipe": "inpaint" | "img2img" | "sheet",
#    "input": 下地にする見本の名前（書かなければ 1 枚目）,
#    "tags": 描く物のタグ（booru 式。英語）, "negative": 描かない物のタグ,
#    "mask": マスクの絵（このフォルダからの相対か、絶対パス。下地の絵と同じ大きさ。透過の所 = 塗り直す。透過の無い絵は白 = 塗り直す）
#    "mask_poly": [[[x, y], ...], ...]（下地の絵の画素での多角形。mask の代わり）, "mask_rect"・"mask_ellipse": [x0, y0, x1, y1]（下地の絵の大きさに対する割合。四角・楕円）,
#    "inpaint_full_res": true（既定。マスクのまわりだけを大きくして描く）/ false（絵の全体を見せて描く。口・目のような小さい所は false。true だと、小さな顔を描き込まれた）,
#    "mask_grow": マスクを広げる画素, "denoise": 0.85, "padding": 48, "mask_blur": 4,
#    "alpha": "source"（下地の透過のまま。既定）| "key"（マスクの中は、key_color の背景を描かせて切り抜く）| "none",
#    "frames": [{"tags": …, "negative": …} または null（下地のまま）, ...], "grid": [横, 縦]（"sheet": 1 コマずつ塗り直して、格子に並べる）}
# キャラの特徴のタグ（descriptors。目の色を必ず入れる。入れないと、目の色が変わった）は、<キャラ>/prompts/forge/descriptors.txt か forge.json の "descriptors"
SDXL_STYLE = "anime style, detailed face, clean lineart, flat color"
SDXL_NEGATIVE = "blurry, low quality, deformed, extra eyes, watermark, text, photorealistic, 3d render"


def _recipe(job_id, out, chardir):
    """絵のレシピと、そのフォルダ。後に書いた物が勝つ: 既定の値 → forge.json の全体の値 → キャラの prompts/forge/<出力の名前>.json → forge.json の jobs"""
    r, rdir = {}, None
    if chardir:
        rdir = os.path.join(chardir, "prompts", "forge")
        p = os.path.join(rdir, out + ".json")
        if os.path.isfile(p):
            with open(p, encoding="utf-8") as f:
                r = json.load(f)
    merged = settings()
    merged.update({k: v for k, v in r.items() if not k.startswith("_")})
    for v in _job_entries(job_id, out):
        merged.update({k: x for k, x in v.items() if not k.startswith("_")})
    return merged, rdir, bool(r)


def _descriptors(r, chardir):
    """キャラの特徴のタグ: その絵のレシピ（か jobs）に書いた物 → キャラの prompts/forge/descriptors.txt → forge.json の全体の値"""
    own = (r.get("descriptors") or "").strip()
    if own and own != (settings().get("descriptors") or "").strip():
        return own                              # 口だけの絵などは、目の色を入れない（目を描き足される）。レシピに "descriptors_check": false
    p = os.path.join(chardir, "prompts", "forge", "descriptors.txt") if chardir else None
    if p and os.path.isfile(p):
        return open(p, encoding="utf-8").read().strip()
    return own


def _mask(r, rdir, size):
    """塗り直す所 = 255 の L の絵（下地の絵と同じ大きさ）"""
    import numpy as np, cv2
    from PIL import Image
    W, H = size
    m = np.zeros((H, W), np.uint8)
    if r.get("mask"):
        p = r["mask"] if os.path.isabs(r["mask"]) else os.path.join(rdir or "", r["mask"])
        im = Image.open(p)
        if im.size != (W, H):
            im = im.resize((W, H), Image.NEAREST)
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            a = np.asarray(im.convert("RGBA"))[..., 3]
            m |= np.where(a == 0, 255, 0).astype(np.uint8)          # forge-variants.py の決まり: 透過の所 = 塗り直す
        else:
            m |= np.where(np.asarray(im.convert("L")) > 127, 255, 0).astype(np.uint8)
    polys = r.get("mask_poly") or []
    if polys and isinstance(polys[0][0], (int, float)):
        polys = [polys]
    for poly in polys:
        cv2.fillPoly(m, [np.array(poly, np.int32)], 255)
    if r.get("mask_rect"):
        x0, y0, x1, y1 = r["mask_rect"]
        m[int(y0 * H):int(y1 * H), int(x0 * W):int(x1 * W)] = 255
    if r.get("mask_ellipse"):                                           # 割合で書いた箱に内接する楕円（口・目など。四角より、継ぎ目が出にくい）
        x0, y0, x1, y1 = r["mask_ellipse"]
        cv2.ellipse(m, (int((x0 + x1) / 2 * W), int((y0 + y1) / 2 * H)), (int((x1 - x0) / 2 * W), int((y1 - y0) / 2 * H)), 0, 0, 360, 255, -1)
    g = int(r.get("mask_grow") or 0)
    if g > 0:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * g + 1, 2 * g + 1)))
    return Image.fromarray(m, "L")


def _drop_islands(im, mask, min_area):
    """マスクの中に、切り抜いたあと残った、小さな離れ小島（消し残しの線のかけら）を消す。マスクの外は、さわらない"""
    import numpy as np, cv2
    from PIL import Image
    a = np.asarray(im.convert("RGBA")).copy()
    m = np.asarray(mask) > 127
    n, lab, st, _ = cv2.connectedComponentsWithStats((a[..., 3] > 0).astype(np.uint8), connectivity=8)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] < min_area:
            sel = lab == i
            if m[sel].all():
                a[sel] = 0
    return Image.fromarray(a, "RGBA")


def _sdxl_one(s, r, base, mask, tags, negative, seed, log):
    """下地 base（RGBA）の mask の所を、tags で塗り直す（inpaint）。mask が None なら、絵の全体を描き直す（img2img）。返り値は (RGBA の絵, info, エラー)"""
    from PIL import Image
    W, H = base.size
    alpha = str(r.get("alpha", "source")).lower()
    fill = tuple(r["key_color"]) if alpha == "key" else (255, 255, 255)
    init = _flatten(base, fill)
    w, h = gen_size(r, W, H)
    w, h = max(64, w // 8 * 8), max(64, h // 8 * 8)
    body = _base_body(r, w, h, seed)
    body.update({"prompt": tags, "negative_prompt": negative, "init_images": [_b64(init)],
                 "denoising_strength": float(r.get("denoise", 0.85)), "resize_mode": 0})
    if mask is not None:
        body.update({"mask": _b64(mask), "mask_blur": int(r.get("mask_blur", 4)), "inpainting_fill": int(r.get("inpainting_fill", 1)),
                     "inpaint_full_res": bool(r.get("inpaint_full_res", True)), "inpaint_full_res_padding": int(r.get("padding", 48)),
                     "inpainting_mask_invert": 0})
    log.append("request: " + json.dumps({k: v for k, v in body.items() if k not in ("init_images", "mask")}, ensure_ascii=False))
    img, info, err = _request(s, "img2img", body, log)
    if err:
        return None, info, err
    img = img.convert("RGB").resize((W, H), Image.LANCZOS)
    info["_raw"] = img                                                  # SDXL の絵（重ねる前）。<出力>_raw.png に残す
    if alpha == "key":
        keyed, bg = key_out(img, r["key_color"], r["key_tolerance"], r["key_hole_tolerance"], r["key_edge"], r["key_dominance"])
        log.append("keyed background %s inside the mask" % (tuple(int(v) for v in bg),))
    else:
        keyed = img.convert("RGBA")
    if mask is None:
        res = keyed if alpha == "key" else img.convert("RGBA")
        if alpha == "source":
            res.putalpha(base.split()[3])
    else:
        # マスクの外は、下地のまま（forge-variants.py と同じ: 塗り直した所だけを使い、透過は下地に戻す）
        res = Image.composite(keyed, base, mask)
        if alpha == "source":
            res.putalpha(base.split()[3])
        elif alpha == "key":
            res = _drop_islands(res, mask, int(r.get("min_island", 400)))
    if alpha == "none":
        res = res.convert("RGB")
    return res, info, None


def sdxl_generate(s, job_dir, out, names, text, size, job_id, chardir):
    from PIL import Image
    log_path = os.path.join(job_dir, "out.txt")
    log = ["backend: forge (sdxl)  url: %s" % s["url"]]
    r, rdir, found = _recipe(job_id, out, chardir)
    if "krea" in str(r.get("checkpoint") or "").lower() or not r.get("checkpoint"):
        # Krea で塗り直しを頼むと、Forge が 1 歩目で止まった（mesh-avatar-studio、2026-12-07。13 分）。モデルは必ず名指しする
        _write_log(log_path, log + ["refused: checkpoint %r" % r.get("checkpoint")])
        return False, "SDXL needs an SDXL \"checkpoint\" in partsgen/forge.json (e.g. novaFurryXL_ilV180A.safetensors); Krea or none is refused (Krea inpaint hangs Forge)"
    kind = str(r.get("recipe") or "").lower()
    if kind not in ("inpaint", "img2img", "sheet"):
        where = os.path.join(rdir, out + ".json") if rdir else "partsgen/forge.json \"jobs\""
        log.append("no SDXL recipe for %s (looked in %s)" % (out, where))
        _write_log(log_path, log)
        return False, "no SDXL recipe for %s: write %s (see partsgen/FORGE.md), or pin it to \"codex\"" % (out, where)
    desc = _descriptors(r, chardir)
    if r.get("descriptors_check", True) and "eye" not in desc.lower():
        _write_log(log_path, log + ["descriptors missing or without eye colour: %r" % desc])
        return False, ("SDXL needs character descriptors that pin the eye colour, e.g. \"orange hair, orange eyes, dog ears\" "
                       "(prompts/forge/descriptors.txt of the character, or \"descriptors\" in forge.json)")
    src = r.get("input") or (names[0] if names else None)
    if src not in names:
        _write_log(log_path, log + ["input %r is not one of %s" % (src, names)])
        return False, "recipe input %r is not one of this picture's inputs (%s)" % (src, ", ".join(names))
    base = Image.open(os.path.join(job_dir, src + ".png")).convert("RGBA")
    style = r.get("style", SDXL_STYLE)
    neg0 = ", ".join(x for x in (r.get("negative_base", SDXL_NEGATIVE), r.get("negative_prompt", "")) if x)
    mask = None if kind == "img2img" else _mask(r, rdir, base.size)
    if mask is not None:
        mask.save(os.path.join(job_dir, out + "_mask.png"))
        if not mask.getbbox():
            _write_log(log_path, log + ["the mask is empty"])
            return False, "the SDXL mask for %s is empty (mask / mask_poly / mask_rect)" % out
    log.append("recipe: %s  input: %s %dx%d  descriptors: %s  (recipe file: %s)" % (kind, src, base.width, base.height, desc, "yes" if found else "no, forge.json only"))
    seed0 = int(r.get("seed", -1))
    if kind == "sheet":
        frames = r.get("frames") or []
        cols, rows = [int(v) for v in (r.get("grid") or [3, 3])]
        if not frames or len(frames) > cols * rows:
            _write_log(log_path, log + ["bad frames/grid"])
            return False, "sheet recipe needs 1..%d frames for grid %dx%d" % (cols * rows, cols, rows)
        W, H = out_size(r, text, base, size)
        sheet = Image.new("RGBA", (W, H), (255, 255, 255, 255))
        cw, ch = W / float(cols), H / float(rows)
        took, made = 0.0, 0
        for i, fr in enumerate(frames):
            if fr:
                tags = ", ".join(x for x in (style, desc, fr.get("tags", "")) if x)
                neg = ", ".join(x for x in (neg0, fr.get("negative", "")) if x)
                log.append("frame %d prompt: %s  | negative: %s" % (i, tags, neg))
                img, info, err = _sdxl_one(s, r, base, mask, tags, neg, -1 if seed0 < 0 else seed0 + i * 111, log)
                if err:
                    _write_log(log_path, log)
                    return False, "frame %d: %s" % (i, err)
                took += info.get("_took", 0); made += 1
                info["_raw"].save(os.path.join(job_dir, "%s_raw%d.png" % (out, i + 1)))
            else:
                img = base
            cell = Image.new("RGBA", img.size, (255, 255, 255, 255)); cell.alpha_composite(img.convert("RGBA"))
            x0, y0 = int(round((i % cols) * cw)), int(round((i // cols) * ch))
            x1, y1 = int(round((i % cols + 1) * cw)), int(round((i // cols + 1) * ch))
            sheet.paste(cell.resize((x1 - x0, y1 - y0), Image.LANCZOS), (x0, y0))
        sheet.convert("RGB").save(os.path.join(job_dir, out + ".png"))
        _write_log(log_path, log)
        return True, "(Forge SDXL %d of %d frames drawn, %d s)" % (made, len(frames), took)
    tags = ", ".join(x for x in (style, desc, r.get("tags", "")) if x)
    neg = ", ".join(x for x in (neg0, r.get("negative", "")) if x)
    log.append("prompt: %s\nnegative: %s" % (tags, neg))
    img, info, err = _sdxl_one(s, r, base, mask, tags, neg, seed0, log)
    if err:
        _write_log(log_path, log)
        return False, err
    info["_raw"].save(os.path.join(job_dir, out + "_raw.png"))
    W, H = out_size(r, text, base, size)
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    img.save(os.path.join(job_dir, out + ".png"))
    _write_log(log_path, log)
    return True, "(Forge SDXL %d s, seed %s)" % (info.get("_took", 0), info.get("seed"))


# ---------------------------------------------------------------- 確かめる
def check(say=None, verbose=True):
    """Forge に届くか・設定のモデルがあるかを確かめる。say(ok, text) で 1 行ずつ出す。全部 ok なら True"""
    s = settings()
    ok_all = [True]

    def put(ok, text):
        ok_all[0] &= bool(ok)
        (say or (lambda o, t: print(("ok   " if o else "NG   ") + t)))(ok, text)

    src = "partsgen/forge.json" if _load() is not None else "defaults (no partsgen/forge.json)"
    eng = str(s.get("engine", "qwen-edit")).lower()
    print("Image backend: default %s, Forge engine %s  (%s; %s=%s)" % (backend_for("", ""), eng, src, ENV, os.environ.get(ENV, "")))
    if eng == "sdxl" and "krea" in str(s.get("checkpoint") or "krea").lower():
        put(False, "engine sdxl needs an SDXL \"checkpoint\" (not Krea, not empty): Krea inpaint hangs Forge")
    try:
        models = _get(s, "/sdapi/v1/sd-models")
    except Exception as e:  # noqa: BLE001
        put(False, "Forge API at %s is not reachable (%s). Start Forge with --api, or fix \"url\" in partsgen/forge.json" % (s["url"], _http_error(e)))
        return False
    put(True, "Forge API at %s answers (%d checkpoints)" % (s["url"], len(models)))
    try:
        opts = _get(s, "/sdapi/v1/options")
        put(True, "Forge's current checkpoint (in its UI): %s" % opts.get("sd_model_checkpoint"))
    except Exception as e:  # noqa: BLE001
        put(False, "could not read Forge options: %s" % _http_error(e))
    names = set()
    for m in models:
        t = m.get("title", "")
        names.update({t, t.split(" [")[0], m.get("model_name", ""), os.path.basename(m.get("filename", ""))})
    ck = s.get("checkpoint")
    if ck:
        put(ck in names, "checkpoint %r %s" % (ck, "found" if ck in names else "NOT found (see the list below)"))
    else:
        put(True, "no checkpoint set: Forge will use whatever its UI has selected")
    try:
        mods = {x.get("model_name") for x in _get(s, "/sdapi/v1/sd-modules")}
        for m in s.get("modules") or []:
            put(os.path.basename(m) in mods, "module %r %s" % (m, "found" if os.path.basename(m) in mods else "NOT found"))
    except Exception as e:  # noqa: BLE001
        mods = set()
        put(not s.get("modules"), "could not list Forge modules: %s" % _http_error(e))
    try:
        sc = _get(s, "/sdapi/v1/scripts")
        has = all("imagestitch integrated" in [x.lower() for x in sc.get(k, [])] for k in ("txt2img", "img2img"))
        put(has or eng == "sdxl", "ImageStitch Integrated (qwen-edit uses it for the 2nd and later reference picture) %s" % ("is available" if has else "is missing" + ("" if eng == "sdxl" else ": this Forge can only use one picture per job")))
    except Exception as e:  # noqa: BLE001
        put(False, "could not list Forge scripts: %s" % _http_error(e))
    try:
        sm = {x.get("name") for x in _get(s, "/sdapi/v1/samplers")}
        put(s["sampler"] in sm, "sampler %r %s" % (s["sampler"], "found" if s["sampler"] in sm else "NOT found: " + ", ".join(sorted(sm))))
        sch = {x.get("label") for x in _get(s, "/sdapi/v1/schedulers")} | {x.get("name") for x in _get(s, "/sdapi/v1/schedulers")}
        put(s["scheduler"] in sch, "scheduler %r %s" % (s["scheduler"], "found" if s["scheduler"] in sch else "NOT found: " + ", ".join(sorted(x for x in sch if x))))
    except Exception:  # noqa: BLE001
        pass
    if verbose:
        print("\nCheckpoints in this Forge (use the text before \" [\" as \"checkpoint\"):")
        for m in sorted(models, key=lambda m: m.get("title", "").lower()):
            print("  " + m.get("title", ""))
        if mods:
            print("\nModules (text encoders / VAEs, for \"modules\"):")
            for m in sorted(x for x in mods if x):
                print("  " + m)
    return ok_all[0]
