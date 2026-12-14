"""Run a ComfyUI workflow for chargen and keep every output. See chargen/COMFY.md.

  comfy.py check [--map M]                          server, nodes, and the map's workflow (read-only)
  comfy.py run --map M --out DIR --set image=X ...  send, wait, save outputs into a new DIR/<tag>_NNN/
  comfy.py fetch --map M --out DIR --id PROMPT_ID   save the outputs of an earlier prompt again

HTTP calls follow VideoLab's core/comfy.py (crop-tool/VideoLab): /upload/image, /prompt with an
empty extra_pnginfo workflow (rgthree loaders need it), /history, /view, /system_stats.
Standard library only.
"""
import argparse, hashlib, json, os, random, sys, time, urllib.error, urllib.parse, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
ENV_URL = "CHARGEN_COMFY_URL"
DEFAULT_URL = "http://127.0.0.1:8188"
LOCAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "workflows", "comfy.local.json")  # {"url": ...}, git-ignored
CLIENT_ID = "chargen-" + uuid.uuid4().hex[:8]


# ---------------------------------------------------------------- HTTP
def _http_error(e):
    if isinstance(e, urllib.error.HTTPError):
        try:
            body = e.read().decode("utf-8", "replace")
        except OSError:
            body = ""
        return "HTTP %d %s" % (e.code, body[:2000])
    return "%s: %s" % (type(e).__name__, e)


class Comfy:
    def __init__(self, url):
        self.url = url.rstrip("/")

    def _open(self, req, timeout):
        return urllib.request.urlopen(req if isinstance(req, urllib.request.Request) else self.url + req, timeout=timeout)

    def get(self, path, timeout=30, retries=3):
        last = None
        for i in range(retries):
            try:
                with self._open(path, timeout) as r:
                    return json.loads(r.read().decode("utf-8"))
            except urllib.error.HTTPError:
                raise
            except Exception as e:  # noqa: BLE001  network blips: retry like VideoLab's _get
                last = e
                time.sleep(min(2 ** i, 8))
        raise last

    def post(self, path, body, timeout=30):
        req = urllib.request.Request(self.url + path, data=json.dumps(body).encode("utf-8"), headers={"Content-Type": "application/json"})
        with self._open(req, timeout) as r:
            data = r.read()
            return json.loads(data.decode("utf-8")) if data.strip() else {}

    def upload_image(self, path, name):
        """Returns the name ComfyUI stored it under (it renames instead of overwriting)."""
        boundary = "----chargen" + uuid.uuid4().hex
        parts = []
        for k, v in (("type", "input"), ("overwrite", "false")):
            parts.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n" % (boundary, k, v)).encode())
        parts.append(("--%s\r\nContent-Disposition: form-data; name=\"image\"; filename=\"%s\"\r\nContent-Type: image/png\r\n\r\n" % (boundary, name)).encode())
        parts.append(open(path, "rb").read() + b"\r\n")
        parts.append(("--%s--\r\n" % boundary).encode())
        req = urllib.request.Request(self.url + "/upload/image", data=b"".join(parts), headers={"Content-Type": "multipart/form-data; boundary=" + boundary})
        with self._open(req, 60) as r:
            j = json.loads(r.read().decode("utf-8"))
        return (j.get("subfolder") + "/" if j.get("subfolder") else "") + j["name"]

    def queue(self, workflow):
        return self.post("/prompt", {"prompt": workflow, "client_id": CLIENT_ID,
                                     "extra_data": {"extra_pnginfo": {"workflow": {"nodes": []}}}})

    def view(self, f):
        q = urllib.parse.urlencode({"filename": f["filename"], "subfolder": f.get("subfolder", ""), "type": f.get("type", "output")})
        with self._open("/view?" + q, 300) as r:
            return r.read()


# ---------------------------------------------------------------- map and workflow
def load_map(path):
    m = json.load(open(path, encoding="utf-8"))
    m["_path"] = os.path.abspath(path)
    m["_dir"] = os.path.dirname(m["_path"])
    for k in ("images", "values", "defaults", "layers"):
        m.setdefault(k, {})
    m.setdefault("outputs", [])
    return m


def server_url(m=None, cli=None):
    """--url, then CHARGEN_COMFY_URL, then chargen/workflows/comfy.local.json, then the map's url."""
    local = json.load(open(LOCAL, encoding="utf-8")).get("url") if os.path.exists(LOCAL) else None
    return cli or os.environ.get(ENV_URL) or local or (m or {}).get("url") or DEFAULT_URL


def load_workflow(m):
    p = os.path.join(m["_dir"], m["workflow"])
    if not os.path.exists(p):
        raise SystemExit("workflow file not found: %s" % p)
    wf = json.load(open(p, encoding="utf-8"))
    if isinstance(wf, dict) and "prompt" in wf and isinstance(wf["prompt"], dict) and "nodes" not in wf:
        wf = wf["prompt"]
    if isinstance(wf, dict) and "nodes" in wf and "links" in wf:
        raise SystemExit("%s is ComfyUI's UI format. Save it with Workflow > Export (API) instead." % p)
    bad = [k for k, v in wf.items() if not (isinstance(v, dict) and "class_type" in v)]
    if bad:
        raise SystemExit("%s: not an API-format workflow (entries without class_type: %s)" % (p, ", ".join(bad[:5])))
    return wf, p


def targets(m):
    """[(input name, kind, node id, field)] for every mapped target."""
    out = []
    for kind in ("images", "values"):
        for name, tos in m[kind].items():
            for node, field in tos:
                out.append((name, kind, str(node), field))
    return out


def check_map(m, wf):
    """Problems with the map against this workflow, as text lines."""
    errs = []
    for name, kind, node, field in targets(m):
        if node not in wf:
            errs.append("%s %r -> node %s: no such node in the workflow" % (kind[:-1], name, node))
        elif field not in wf[node].get("inputs", {}):
            errs.append("%s %r -> node %s (%s): it has no input %r (has: %s)" % (kind[:-1], name, node, wf[node]["class_type"], field, ", ".join(wf[node].get("inputs", {}))))
        elif isinstance(wf[node]["inputs"][field], list):
            errs.append("%s %r -> node %s.%s is wired to another node; set a widget input instead" % (kind[:-1], name, node, field))
    for node in list(m["outputs"]) + list(m["layers"]):
        if str(node) not in wf:
            errs.append("output node %s: no such node in the workflow" % node)
    st = str(m.get("seethrough_save") or "")
    if st and "filename_prefix" not in wf.get(st, {}).get("inputs", {}):
        errs.append("seethrough_save %s: not a node with a filename_prefix" % st)
    return errs


def prepare(m, wf, given, names=None):
    """Put the given values into a copy of the workflow. Returns (workflow, values actually used).
    Text values may use {out}, {run}, {tag} (work folder, run folder, map name)."""
    wf = json.loads(json.dumps(wf))
    used = {}
    vals = dict(m["defaults"])
    vals.update(given)
    for name in given:
        if not (m["images"].get(name) or m["values"].get(name)):
            raise SystemExit("input %r goes nowhere: map it to a node in the map's \"images\" or \"values\"" % name)
    for name in m["images"]:
        if name not in vals and m["images"][name]:
            raise SystemExit("image input %r has no value: pass --set %s=<picture>" % (name, name))
    for name, kind, node, field in targets(m):
        if name not in vals:
            continue
        v = vals[name]
        if kind == "values":
            old = wf[node]["inputs"][field]
            if name == "seed" and int(v) < 0:
                v = random.randint(0, 2 ** 32 - 1)
                vals[name] = v
            elif isinstance(old, bool):
                v = str(v).lower() in ("1", "true", "yes")
            elif isinstance(old, int):
                v = int(v)
            elif isinstance(old, float):
                v = float(v)
            elif isinstance(v, str) and names:
                v = v.format(**names)
        wf[node]["inputs"][field] = v
        used.setdefault(name, v)
    return wf, used


# ---------------------------------------------------------------- run
def new_run_dir(out, tag):
    os.makedirs(out, exist_ok=True)
    for i in range(1, 10000):
        d = os.path.join(out, "%s_%03d" % (tag, i))
        try:
            os.makedirs(d)
            return d
        except FileExistsError:
            continue
    raise SystemExit("no free run folder in %s" % out)


def write_new(path, data):
    """Never overwrite: add _2, _3 ... to the name instead."""
    stem, ext = os.path.splitext(path)
    n = 1
    while True:
        p = path if n == 1 else "%s_%d%s" % (stem, n, ext)
        try:
            with open(p, "xb") as f:
                f.write(data)
            return p
        except FileExistsError:
            n += 1


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def wait(c, pid, timeout, log):
    t0 = time.time()
    last = 0
    while True:
        h = c.get("/history/" + pid, timeout=60)
        if pid in h:
            return h[pid]
        if time.time() - t0 > timeout:
            log("still not finished after %.0f s; ComfyUI keeps running it. Get it later with: fetch --id %s" % (time.time() - t0, pid))
            return None
        if time.time() - last > 30:
            last = time.time()
            try:
                q = c.get("/queue", timeout=30)
                running = any(x[1] == pid for x in q.get("queue_running", []))
                pending = [x[1] for x in q.get("queue_pending", [])]
                where = "running" if running else ("waiting, %d ahead" % pending.index(pid) if pid in pending else "not in the queue")
                log("%4.0f s  %s" % (time.time() - t0, where))
            except Exception as e:  # noqa: BLE001
                log("%4.0f s  queue unreadable: %s" % (time.time() - t0, _http_error(e)))
        time.sleep(2)


def error_text(entry):
    st = entry.get("status") or {}
    if st.get("status_str") != "error":
        return None
    for kind, d in st.get("messages", []):
        if kind == "execution_error":
            return "node %s (%s): %s" % (d.get("node_id"), d.get("node_type"), (d.get("exception_message") or "").strip()[:1500])
    return "failed: " + json.dumps(st)[:1500]


def _safe(name):
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in name)


def collect_seethrough(c, m, wf, run_dir, log, seen, texts=()):
    """SeeThrough_SavePSD writes <prefix>_<time>_<id>_<tag>.png (+ _depth.png) and a _layers.json into ComfyUI's
    output folder, and the name of that json into seethrough_psd_info.log. History doesn't list them, so read the
    log, check the json belongs to this run's prefix, and fetch everything it names."""
    saved = []
    node = str(m.get("seethrough_save") or "")
    if not node:
        return saved
    prefix = wf[node]["inputs"]["filename_prefix"]
    sub, base = os.path.dirname(prefix), os.path.basename(prefix)
    info, where = None, None
    for t in texts:  # a PreviewAny node on SavePSD's info_file puts its server path in the history
        t = t.replace("\\", "/")
        if "/output/" in t:
            rel = t.split("/output/", 1)[1]
            sub = os.path.dirname(rel)
            if rel.endswith(".json"):
                info, where = os.path.basename(rel), sub
    for s in ([] if info else [sub, ""] if sub else [""]):
        try:
            info = c.view({"filename": "seethrough_psd_info.log", "subfolder": s, "type": "output"}).decode("utf-8").strip()
            where = s
            break
        except Exception:  # noqa: BLE001
            continue
    if not info:
        log("see-through: no seethrough_psd_info.log on the server; layers not fetched")
        return saved
    jname = info.splitlines()[-1].strip()
    if not jname.startswith(base + "_"):
        log("see-through: the server's latest layers file is %s, not from this run (prefix %s); not fetched" % (jname, base))
        return saved
    jdata = c.view({"filename": jname, "subfolder": where, "type": "output"})
    write_new(os.path.join(run_dir, "layers.json"), jdata)
    L = json.loads(jdata.decode("utf-8"))
    names = m["layers"].get(node) or {}
    for i, l in enumerate(L.get("layers", [])):
        tag = l.get("name", "layer%d" % i)
        part = names.get(tag) if isinstance(names, dict) else None
        for key, suffix in (("filename", ""), ("depth_filename", "_depth")):
            fn = l.get(key)
            if not fn or (where, fn) in seen:
                continue
            seen.add((where, fn))
            f = {"filename": fn, "subfolder": where, "type": "output"}
            local = write_new(os.path.join(run_dir, (part or _safe(tag)) + suffix + ".png"), c.view(f))
            saved.append({"node": node, "index": i, "tag": tag, "part": part, "box": [l.get("left"), l.get("top"), l.get("right"), l.get("bottom")],
                          "depth_median": l.get("depth_median"), "server": f, "file": os.path.basename(local)})
            if not suffix:
                log("saved %-28s %-12s box %s" % (os.path.basename(local), tag, saved[-1]["box"]))
    return saved


def collect(c, m, entry, run_dir, log, wf=None):
    """Save every file the history entry lists. Mapped layers get their part name. Returns the list written."""
    saved = []
    seen = set()
    keep = [str(x) for x in m["outputs"]]
    for node, out in sorted((entry.get("outputs") or {}).items(), key=lambda kv: (len(kv[0]), kv[0])):
        if keep and node not in keep and node not in m["layers"]:
            continue
        files = [f for v in out.values() if isinstance(v, list) for f in v if isinstance(f, dict) and "filename" in f]
        names = m["layers"].get(node)
        if isinstance(names, str):
            names = [names]
        if isinstance(names, dict):
            names = None
        for i, f in enumerate(files):
            seen.add((f.get("subfolder", ""), f["filename"]))
            ext = os.path.splitext(f["filename"])[1] or ".png"
            part = names[i] if names and i < len(names) and names[i] else None
            local = write_new(os.path.join(run_dir, (part or "n%s_%d" % (node, i)) + ext), c.view(f))
            saved.append({"node": node, "index": i, "part": part, "server": f, "file": os.path.basename(local)})
            log("saved %-28s node %s #%d  (%s %s/%s)" % (os.path.basename(local), node, i, f.get("type"), f.get("subfolder", ""), f["filename"]))
    if wf is not None:
        texts = [t for out in (entry.get("outputs") or {}).values() for t in (out.get("text") or []) if isinstance(t, str)]
        saved += collect_seethrough(c, m, wf, run_dir, log, seen, texts)
    return saved


def cmd_run(a):
    m = load_map(a.map)
    wf, wf_path = load_workflow(m)
    errs = check_map(m, wf)
    if errs:
        raise SystemExit("the map doesn't fit the workflow:\n  " + "\n  ".join(errs))
    given = dict(kv.split("=", 1) for kv in a.set)
    for name in m["images"]:
        if name in given and not os.path.isfile(given[name]):
            raise SystemExit("picture not found: %s" % given[name])
    c = Comfy(server_url(m, a.url))
    tag = a.tag or os.path.splitext(os.path.basename(m["_path"]))[0].replace(".map", "")
    wf2, used = prepare(m, wf, {k: (os.path.basename(v) if k in m["images"] else v) for k, v in given.items()},
                        {"out": os.path.basename(os.path.normpath(a.out)), "run": tag + "_NNN", "tag": tag})
    if a.dry_run:
        print("dry run: would send %s to %s with %s" % (os.path.basename(wf_path), c.url, json.dumps(used, ensure_ascii=False)))
        return
    run_dir = new_run_dir(a.out, tag)
    lines = []

    def log(s):
        print(s)
        lines.append(time.strftime("%H:%M:%S ") + s)

    rec = {"server": c.url, "map": m["_path"], "workflow": wf_path, "workflow_sha256": sha(wf_path), "client_id": CLIENT_ID,
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "inputs": {}}
    up = {}
    for name in m["images"]:
        if name not in given:
            continue
        src = given[name]
        h = sha(src)
        local = write_new(os.path.join(run_dir, "input_%s%s" % (name, os.path.splitext(src)[1] or ".png")), open(src, "rb").read())
        up[name] = c.upload_image(src, "chargen_%s_%s.png" % (tag, h[:12]))
        rec["inputs"][name] = {"source": os.path.abspath(src), "sha256": h, "copy": os.path.basename(local), "uploaded_as": up[name]}
        log("uploaded %s as %s" % (src, up[name]))
    vals = dict(given)
    vals.update(up)
    wf2, used = prepare(m, wf, vals, {"out": os.path.basename(os.path.normpath(a.out)), "run": os.path.basename(run_dir), "tag": tag})
    for k, v in used.items():
        rec["inputs"].setdefault(k, {})["value"] = v
    write_new(os.path.join(run_dir, "sent_workflow.json"), json.dumps(wf2, ensure_ascii=False, indent=1).encode("utf-8"))
    log("sending %s (%d nodes) to %s: %s" % (os.path.basename(wf_path), len(wf2), c.url, json.dumps(used, ensure_ascii=False)))
    t0 = time.time()
    try:
        r = c.queue(wf2)
    except Exception as e:  # noqa: BLE001
        rec["error"] = _http_error(e)
        log("ComfyUI refused the workflow: " + rec["error"])
        finish(run_dir, rec, lines)
        sys.exit(1)
    pid = rec["prompt_id"] = r["prompt_id"]
    log("queued as %s" % pid)
    entry = wait(c, pid, float(a.timeout or m.get("timeout", 1800)), log)
    rec["seconds"] = round(time.time() - t0, 1)
    if entry is None:
        rec["error"] = "timeout"
        finish(run_dir, rec, lines)
        sys.exit(1)
    err = error_text(entry)
    rec["status"] = entry.get("status")
    rec["outputs"] = collect(c, m, entry, run_dir, log, wf2)
    if err:
        rec["error"] = err
        log("ComfyUI failed after %.0f s: %s" % (rec["seconds"], err))
    else:
        log("done in %.0f s, %d files in %s" % (rec["seconds"], len(rec["outputs"]), run_dir))
        with open(os.path.join(a.out, "steps.log"), "a", encoding="utf-8") as f:   # the work folder's chain of commands
            f.write("%s  [%s] python %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), os.getcwd(), __import__("subprocess").list2cmdline(sys.argv)))
    finish(run_dir, rec, lines)
    sys.exit(1 if err or not rec["outputs"] else 0)


def finish(run_dir, rec, lines):
    write_new(os.path.join(run_dir, "run.json"), json.dumps(rec, ensure_ascii=False, indent=1).encode("utf-8"))
    write_new(os.path.join(run_dir, "log.txt"), ("\n".join(lines) + "\n").encode("utf-8"))


def cmd_fetch(a):
    m = load_map(a.map)
    c = Comfy(server_url(m, a.url))
    h = c.get("/history/" + a.id)
    if a.id not in h:
        raise SystemExit("ComfyUI has no history for %s (still running, or the server restarted)" % a.id)
    run_dir = new_run_dir(a.out, (a.tag or "fetch"))
    lines = []

    def log(s):
        print(s)
        lines.append(time.strftime("%H:%M:%S ") + s)

    rec = {"server": c.url, "map": m["_path"], "prompt_id": a.id, "fetched": time.strftime("%Y-%m-%d %H:%M:%S"), "status": h[a.id].get("status")}
    p = h[a.id].get("prompt")
    wf = p[2] if isinstance(p, list) and len(p) > 2 else None  # the workflow as sent (VideoLab app.py reads it the same way)
    rec["outputs"] = collect(c, m, h[a.id], run_dir, log, wf)
    finish(run_dir, rec, lines)


# ---------------------------------------------------------------- check
def check(map_path=None, url=None, say=None):
    """Read-only. Prints ok/NG lines; True when everything needed is there."""
    ok_all = [True]

    def put(ok, text):
        ok_all[0] &= bool(ok)
        (say or (lambda o, t: print(("ok   " if o else "NG   ") + t)))(ok, text)

    m = load_map(map_path) if map_path else None
    c = Comfy(server_url(m, url))
    try:
        st = c.get("/system_stats", timeout=10, retries=1)
    except Exception as e:  # noqa: BLE001
        put(False, "ComfyUI at %s is not reachable (%s). Start it with --listen, or set \"url\" in chargen/workflows/comfy.local.json / %s" % (c.url, _http_error(e), ENV_URL))
        return False
    sysi = st.get("system", {})
    devs = ", ".join("%s %.1f/%.1f GB free" % (d.get("name", "?"), d.get("vram_free", 0) / 2 ** 30, d.get("vram_total", 0) / 2 ** 30) for d in st.get("devices", []))
    put(True, "ComfyUI %s at %s answers (%s)" % (sysi.get("comfyui_version", "?"), c.url, devs or "no device info"))
    q = c.get("/queue")
    put(True, "queue: %d running, %d waiting" % (len(q.get("queue_running", [])), len(q.get("queue_pending", []))))
    info = c.get("/object_info", timeout=120)
    put(True, "%d node types installed" % len(info))
    see = sorted(k for k, v in info.items() if "seethrough" in (k + str(v.get("display_name", "")) + str(v.get("category", ""))).lower().replace("-", "").replace(" ", "").replace("_", ""))
    put(True, "see-through nodes: %s" % (", ".join(see) if see else "none found"))
    if not m:
        return ok_all[0]
    try:
        wf, p = load_workflow(m)
    except SystemExit as e:
        put(False, str(e))
        return False
    put(True, "workflow %s: %d nodes" % (os.path.basename(p), len(wf)))
    missing = sorted({v["class_type"] for v in wf.values() if v["class_type"] not in info})
    put(not missing, "every node type is installed" if not missing else "node types missing on the server: " + ", ".join(missing))
    savers = [k for k, v in wf.items() if v["class_type"] in info and info[v["class_type"]].get("output_node") and v["class_type"] != "PreviewImage"]
    put(bool(savers), "save nodes: %s" % (", ".join("%s (%s)" % (k, wf[k]["class_type"]) for k in savers) if savers else "none. Add a Save Image node for every output, so ComfyUI keeps a copy"))
    errs = check_map(m, wf)
    for e in errs:
        put(False, e)
    if not errs:
        put(True, "map fits: " + (", ".join("%s -> %s.%s" % (n, node, f) for n, _, node, f in targets(m)) or "no inputs mapped yet"))
    if not m["images"] or not any(m["images"].values()):
        loads = [k for k, v in wf.items() if v["class_type"].startswith("LoadImage")]
        put(False, "no image input mapped. LoadImage nodes in the workflow: %s" % (", ".join("%s.image" % k for k in loads) or "none"))
    outs = [k for k, v in wf.items() if v["class_type"] in info and info[v["class_type"]].get("output_node")]
    print("     output nodes (for \"outputs\"/\"layers\"): %s" % ", ".join("%s %s" % (k, wf[k]["class_type"]) for k in outs))
    return ok_all[0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("--map")
    p.add_argument("--url")
    p = sub.add_parser("run")
    p.add_argument("--map", required=True)
    p.add_argument("--out", required=True, help="work folder; each run gets a new <tag>_NNN folder in it")
    p.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="an input from the map (image path, prompt, seed ...)")
    p.add_argument("--tag")
    p.add_argument("--url")
    p.add_argument("--timeout", type=float)
    p.add_argument("--dry-run", action="store_true")
    p = sub.add_parser("fetch")
    p.add_argument("--map", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--id", required=True)
    p.add_argument("--tag")
    p.add_argument("--url")
    a = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "check":
        sys.exit(0 if check(a.map, a.url) else 1)
    {"run": cmd_run, "fetch": cmd_fetch}[a.cmd](a)


if __name__ == "__main__":
    main()
