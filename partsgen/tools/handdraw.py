# -*- coding: utf-8 -*-
"""手のギミック（実験 7）の絵を、Codex に描かせる。

  python handdraw.py <キャラ> ref              見本 2 枚（style.png・hands.png）を、作業フォルダの _hands/ に作る
  python handdraw.py <キャラ> draw 70 71 …     描かせる（番号ごとに 1 枚。同時に走らせる。1 枚 約 80〜120 秒）

番号と、指示文・保存する名前（char.json には、まだ のせていない。ここに書く）:
  70・72 … そで 1 本だけ（prompts/prompt_70.txt。72 は、同じ指示文の 2 枚目）
  71・73 … 手のシート（パー・軽く閉じた手・ピース。prompts/prompt_71.txt。73 は 2 枚目）。**ごつい・男性の手に見える、と言われた**
  74・75 … 手のシートの 描き直し（華奢な 女の子の手。prompts/prompt_74.txt。75 は 2 枚目）
  76・77 … 手の形の 1 枚目（実験 41: 大きさを合わせる パー・グー・指さし・サムズアップ。prompts/prompt_76.txt。見本は style.png と hands_now.png）
  78・79 … 手の形の 2 枚目（実験 42: 大きさを合わせる パー・ハートの左半分・指ハート・わんこの手。prompts/prompt_78.txt）
  80・81 … マイクを握った手（実験 43: 大きさを合わせる パー・まっすぐ・口の方へ 傾けた。prompts/prompt_80.txt）
  82・83 … 顔に当てる手（実験 45: 大きさを合わせる パー・手の甲で 指をそろえる・手の甲で 指を少し開く・しーっ。prompts/prompt_82.txt）
  84・85 … 直しの 1 枚目（実験 46: 大きさを合わせる パー・手の甲側の ハートの右半分・爪の側の しーっ・小さいマイクを 指の背の側から 握る手。prompts/prompt_84.txt。見本に hands_back・mic_ref も）
  86・87 … 直しの 2 枚目（実験 46: 大きさを合わせる パー・縦に立てた手（いえいえ）・こちらを指す手・指つんつん。prompts/prompt_86.txt）
  手首の曲げは 絵に 描き込む（動きの 手首の角度 a2 を 大きくすると、手の絵の 腕の部分が そで口から はみ出す。実験 46）
見本:
  style.png … いまのモデルを重ねた絵（作業フォルダの model_out/_composite.png）の、肩から胸のあたり（絵柄の見本。線の太さ・塗り）
  hands.png … 作者の 手の下描き（作業フォルダの hands_src_user.png。形と構図の見本）
  hands_now.png … OK をもらった 今の手のシート（74_hands_f.png を 灰色の上に。実験 41 から、新しい形の 見本）
  hands_back.png・mic_ref.png … 82・80 のシートを 灰色の上に（実験 46。手の甲の 描き方・マイクの 色と柄の 見本。make_ref は 作らない = 手で 作った）
画像生成は、作者の使用量を使う。走らせる前に、枚数と時間を伝えること。
描かせる先は、既定で Codex。partsgen/forge.json か環境変数 KESHIN2D_IMAGEGEN=forge があれば、Forge（imagegen.py・partsgen/FORGE.md）。
"""
import os
import shutil
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kenv  # noqa: E402
import imagegen  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
JOBS = {"70": ("70_sleeve", "70"), "72": ("72_sleeve_b", "70"), "71": ("71_hands", "71"), "73": ("73_hands_b", "71"),
        "74": ("74_hands_f", "74"), "75": ("75_hands_f_b", "74"),
        "76": ("76_hands_g", "76", ("style", "hands_now")), "77": ("77_hands_g_b", "76", ("style", "hands_now")),
        "78": ("78_hands_h", "78", ("style", "hands_now")), "79": ("79_hands_h_b", "78", ("style", "hands_now")),
        "80": ("80_hands_mic", "80", ("style", "hands_now")), "81": ("81_hands_mic_b", "80", ("style", "hands_now")),
        "82": ("82_hands_face", "82", ("style", "hands_now")), "83": ("83_hands_face_b", "82", ("style", "hands_now")),
        "84": ("84_hands_fix_a", "84", ("style", "hands_now", "hands_back", "mic_ref")), "85": ("85_hands_fix_a_b", "84", ("style", "hands_now", "hands_back", "mic_ref")),
        "86": ("86_hands_fix_b", "86", ("style", "hands_now", "hands_back")), "87": ("87_hands_fix_b_b", "86", ("style", "hands_now", "hands_back"))}   # 3 つめ: 渡す見本（書かなければ style・hands）
STYLE_BOX = (560, 1700, 1741, 2488)      # 絵柄の見本の範囲（重ねた絵の画素 = モデルの座標の y に 約 585 を足した物。1.3 倍して 1536 × 1024）


def make_ref(work):
    from PIL import Image
    d = os.path.join(work, "_hands")
    os.makedirs(d, exist_ok=True)
    comp = Image.open(os.path.join(work, "model_out", "_composite.png")).convert("RGBA").crop(STYLE_BOX)
    bg = Image.new("RGBA", comp.size, (128, 128, 128, 255)); bg.alpha_composite(comp)
    bg.convert("RGB").resize((1536, 1024), Image.LANCZOS).save(os.path.join(d, "style.png"))
    src = Image.open(os.path.join(work, "hands_src_user.png")).convert("RGBA")
    bg = Image.new("RGBA", src.size, (128, 128, 128, 255)); bg.alpha_composite(src)
    bg.convert("RGB").save(os.path.join(d, "hands.png"))
    now = os.path.join(d, "74_hands_f.png")
    if os.path.isfile(now):   # 実験 41: OK をもらった 今の手のシート（新しい形の 見本）
        src = Image.open(now).convert("RGBA")
        bg = Image.new("RGBA", src.size, (128, 128, 128, 255)); bg.alpha_composite(src)
        bg.convert("RGB").save(os.path.join(d, "hands_now.png"))
    print("見本:", os.path.join(d, "style.png"), os.path.join(d, "hands.png"), os.path.join(d, "hands_now.png") if os.path.isfile(now) else "")


def draw_one(work, chardir, exe, n, res, timeout=480):
    out, pn = JOBS[n][:2]
    refs = JOBS[n][2] if len(JOBS[n]) > 2 else ("style", "hands")
    d = os.path.join(work, "_hands")
    src = os.path.join(chardir, "prompts", "prompt_%s.txt" % pn)
    prompt = open(src, encoding="utf-8").read().replace("{OUT}", out)
    job = os.path.join(d, "_jobs", "j" + n)
    shutil.rmtree(job, ignore_errors=True); os.makedirs(job)
    args = []
    for name in refs:
        shutil.copy(os.path.join(d, name + ".png"), os.path.join(job, name + ".png")); args += ["-i", name + ".png"]
    open(os.path.join(job, "prompt.txt"), "w", encoding="utf-8", newline="\n").write(prompt)
    t0 = time.time(); note = ""
    if imagegen.backend_for(n, out) == "forge":
        _, note = imagegen.forge_generate(job, out, list(refs), prompt, prompt_src=src, subs={"OUT": out}, job_id=n, chardir=chardir)
    else:
        try:
            with open(os.path.join(job, "out.txt"), "wb") as log:
                subprocess.run([exe, "exec", "--skip-git-repo-check", "-s", "workspace-write", "-C", job] + args + ["-"],
                               input=prompt.encode("utf-8"), stdout=log, stderr=subprocess.STDOUT, cwd=job, timeout=timeout)
        except subprocess.TimeoutExpired:
            note = "（%d 秒で打ち切り）" % timeout
    got = os.path.join(job, out + ".png")
    if os.path.isfile(got):
        dst = os.path.join(d, out + ".png")
        if os.path.isfile(dst):                       # やり直しのときは、前の絵を残す
            k = 1
            while os.path.isfile(os.path.join(d, "_tries", "%s_try%d.png" % (out, k))):
                k += 1
            os.makedirs(os.path.join(d, "_tries"), exist_ok=True)
            shutil.move(dst, os.path.join(d, "_tries", "%s_try%d.png" % (out, k)))
        shutil.copy(got, dst)
        from PIL import Image
        im = Image.open(dst)
        res[n] = "%3d 秒 %s %s  大きさ %s  %s" % (time.time() - t0, note, out + ".png", im.size, im.mode)
    else:
        res[n] = "%3d 秒 失敗 %s  記録: %s" % (time.time() - t0, note, os.path.join(job, "out.txt"))


def main():
    char, cmd = sys.argv[1], sys.argv[2]
    work = kenv.char_work(char)
    chardir = os.path.join(os.path.dirname(HERE), "chars", char)
    if cmd == "ref":
        make_ref(work); return
    exe = None
    if not imagegen.configured() or imagegen.codex_needed([(n, JOBS[n][0]) for n in sys.argv[3:]]):
        exe = kenv.codex_exe()
        if not exe:
            sys.exit("Codex CLI が見つかりません。環境変数 CODEX_EXE に codex の実行ファイルを指定してください。")
    ns = sys.argv[3:]
    res, th = {}, []
    for n in ns:
        t = threading.Thread(target=draw_one, args=(work, chardir, exe, n, res)); t.start(); th.append(t)
    for t in th:
        t.join()
    for n in ns:
        print(n, res.get(n))


if __name__ == "__main__":
    main()
