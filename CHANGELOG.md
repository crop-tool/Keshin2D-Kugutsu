# 変更履歴 / Changelog

このプロジェクトの主な変更を記録します。
All notable changes to this project are recorded here.

## [Unreleased]

### 足した物 / Added

- **パネルの英語の表示。** パネルのいちばん上の「EN」で、パネルと `remote.html` の文字を英語にする（「JA」で日本語に戻る。ブラウザに保存）。URL の `lang=en` でも。変わるのは画面の文字だけで、表情の名前など、コードが使う日本語は変えない。初めは、ブラウザの言語に合わせる（日本語以外のブラウザでは英語。`js/i18n.js`）。 / An English panel: **EN** at the top of the panel switches the panel and `remote.html` to English (**JA** switches back; saved in the browser), as does `lang=en` in the URL. Only on-screen text changes; the Japanese names the code uses (expression names and so on) stay. It starts in the browser's language: English unless the browser is Japanese (`js/i18n.js`).
- **舞台から動かす（URL の `puppet=1`）。** 重ねた親のページが、`window.__stage`（または postMessage）で、見る向き・顔の向き・目・声の口・表情を、毎コマ渡す。その間は、自分のマウスを追わない。書かなければ前と同じ。 / **Stage control (`puppet=1`).** An embedding page drives look direction, head turn, eyes, voice mouth and expression through `window.__stage` (or postMessage); the character stops following its own mouse. Without it, nothing changes.

## [0.2.0] - 2026-12-05

最初の公開版のあとで、足した物と、直した所です。 / Additions and fixes since the first release.

### 足した物 / Added

- **ふだんの動き（体のひねり・見え方の口パク・細め目）・演技 6 つ・手の身ぶり 13 個とマイクで歌う動き・チビへの変身。** どれも、モデルの設定に書いたときだけ効く。クラゲちゃんとチワちゃんに入れた。自分のキャラに付ける手順は `partsgen/GIMMICKS.md`。 / Everyday motion, six acts, thirteen hand gestures, singing with a microphone, and a chibi transformation; all opt-in per model. See `partsgen/GIMMICKS.md`.
- **新しい表情・手の身ぶり・演技を、言葉で頼むための指示文と進め方**（`partsgen/GIMMICK_PROMPT.md`）。 / A prompt and working guide for requesting new gimmicks in plain words.
- **クラゲちゃんが変身するチビ（`chibi_kurage`）。** 作った記録は `partsgen/chars/chibi_kurage/NOTES.md`。耳を顔の内側へ寄せる項目 `ear_inset`（書かなければ前と同じ）を足した。 / A chibi that Kurage transforms into (`chibi_kurage`); new opt-in `ear_inset` setting. チビの姿でも、演技（仰天・激怒・大泣き）が出る。髪の部分ごとに色みをずらす項目 `hair.<部分>.tone_shift`（書かなければ前と同じ）。 / The chibi form also plays the gyoten / gekido / naki acts. New opt-in `hair.<part>.tone_shift`.
- **表情が、22 個から 26 個に**（やったー・がーん・ぷんぷん など）。 / Expressions: 22 → 26.
- **髪の色を変える**（「好みに合わせる」→「髪の色」。髪と眉の色だけが変わり、線の色は変わらない）。 / Hair color control under 好みに合わせる (hair and eyebrows only; line colors stay).
- **マイクの感度**（「マイクで口パク」のすぐ下。喋っても口の開きが小さいときに上げる）。 / A mic sensitivity slider just below the mic lip sync switch.
- **合図**: URL に `cue=1` を付けて開いた画面へ、操作用のページ（`remote.html`）や URL（`/cue?c=hand:wave`）から、手・演技・表情・変身を出す。`tools/serve.py`（`start.bat`・`start.sh`）で開いたときだけ使える。`--lan` を付けると、同じネットワークのスマートフォンからも操作できる（フォルダの中身が、そのネットワークの中から見えるようになるので、家の中だけで使う）。 / Cues: a screen opened with `cue=1` plays hands, acts, expressions and the transformation sent from the remote page (`remote.html`) or by URL (`/cue?c=hand:wave`). Local server only. `--lan` lets a phone on the same network send them (it also exposes this folder to that network, so use it at home only).
- **読み込みの進み具合を出す。** 開いたときに「画像を読み込み中… 57 / 123」と枚数が出る。手の絵と、変身するチビのモデルは、キャラを出したあとで読み込む（最初の表示を、そのぶん遅らせない）。そろうまで、手のボタンは薄く、見出しに進み具合が出る。チビは、読み込みが進んでいる間は待ち、ボタンに「準備中… 40%」と出る。 / Loading now shows progress ("画像を読み込み中… 57 / 123"). The hand artwork and the chibi model load after the character is on screen, so they do not delay the first display; the hand buttons stay dimmed until their artwork is ready, and the chibi button shows a percentage while it loads.
- **簡体字中国語の README**（`README.zh-CN.md`）。日本語の README の全部を訳し、パネルの日本語の表記を残して、意味を添えた（#3 の提案を受けて、今の内容で書いた）。 / A Simplified Chinese README (`README.zh-CN.md`), a full translation of the Japanese one that keeps the Japanese panel labels with their meanings (written against the current contents, following the proposal in #3).

### 直した所 / Fixed

- **操作パネルの行（スライダー・口の色）を、`model.json` の名前や値を HTML として埋め込んで作っていた。** 細工した `model.json` のモデルを置いて開くと、その中のスクリプトが、ビューアの画面で動いた。今は、名前は文字として、値は入力欄の値としてだけ入れる（見た目と動きは同じ）。 / The control panel rows (sliders, mouth colours) were built by putting names and values from `model.json` into HTML, so a crafted `model.json` could run a script in the viewer. Names are now set as text and values as input values only (the panel looks and works the same).
- **`pipeline.py model` で、モデルの名前に `..` や空を渡すと、書き出しの差し替えで、リポジトリそのものや `models/` を消してしまうことがあった。** 今は、ビューアで開ける名前（英数字と `_`・`-`）だけを受け付ける（`shots`・`audit`・`fidelity` も同じ）。`tools/check_repo.py` で、これを確かめる。 / `pipeline.py model` could delete the repository or `models/` when given `..` or an empty model name; it now accepts only names the viewer can open (letters, digits, `_` and `-`), as do `shots`, `audit` and `fidelity`. `tools/check_repo.py` checks this.
- **クラゲちゃんの演技の口（仰天・激怒）が、チワちゃんの口の色替え（片側の牙つき）だった。** 牙の無い、クラゲちゃんの形に替えた（`partsgen/chars/kurage02/actmouth_make.py`）。 / Kurage's act mouths (gyoten, gekido) were recolored copies of Chiwa's, fang included. Replaced with fangless shapes of her own.
- **Web カメラ: 首をかしげると、アバターが逆へ傾いていた。** 鏡写し（初期値）なら、鏡と同じ側へ、鏡写しを外すと、映像と同じ側へ傾く。 / Webcam: head tilt (roll) was reversed.
- **Web カメラ: まばたきのあとの、瞳の小さな弾みが、片目だけ出る・左右でずれて出る・ふだんから目の細い人では出ない、ことがあった。** カメラのときは、両目をまとめて見て、まばたきなら両目一緒に、ウインクなら、その目だけ弾く。 / Webcam: the small pupil bounce after a blink could fire on one eye only, out of sync, or never.
- **「▶ ためしに動かす」を押しても、顔が動かないことがあった**（押した瞬間と、画面の 1 コマの区切りのずれ）。 / The "try it" preview button sometimes did nothing.
- **同梱の 2 体: 目を半分ほど閉じると、目頭のまつげの先が、帯から離れて、上へ折れて見えた。** 目のキーに、まつげの帯の絵だけが使う上のふち（`Tb`）を足した。 / Bundled models: the inner tip of the upper lash folded upward on half-closed eyes.

### キャラを作る道具（partsgen）

- `keyshape.py eye` に `--inner-taper <割合>`（書かなければ、前と同じ）。上の、目頭のまつげの先の直し。`partsgen/WORKFLOW.md` の段階 5c。
- **固い飾り（真珠の鎖・樹脂の花・ブローチ）を、顔や体の向きで伸び縮みさせない設定。** 帽子・傘から下がる鎖は `frame.surf: "hat"` と `hang`、髪に留めた固い花は `extras.pins` の `"stand": true`、胸に下がる真珠は `solid`。首の下の限界 `neck_ymax` も足した。どれも、書かなければ前と同じ。分け方と付け方は、`partsgen/WORKFLOW.md` の「硬い小物」の表と、`partsgen/KNOWHOW.md`。 / Opt-in settings that keep rigid accessories (pearl chains, resin flowers, brooches) from stretching as the head and body turn, plus `neck_ymax`. See the rigid accessories table in `partsgen/WORKFLOW.md`.
- チビを作る手順と「必ず見る所」、揺れ物の多いキャラの作り方（固い物と柔らかい物の分け方・振り子の速さを長さで決める・細い物を途切れさせない）を、手順書に足した（`partsgen/GIMMICKS.md`・`WORKFLOW.md`・`KNOWHOW.md`）。 / The guides now cover building a chibi form and characters with many swinging accessories.

### 確かめた範囲

- Web カメラの 2 つは、顔の写真から作った動画と、決めたまばたきの値を、Chrome のテスト用の偽のカメラに流して確かめた。**本物のカメラ・人の顔の動きでは、まだ確かめていない。**
- 合図は、手元の PC の中（`127.0.0.1`）で、送った合図が画面に届いて動くことを確かめた。`--lan` でのスマートフォンからの操作と、OBS のブラウザソースの中での動きは、この確かめに入っていない。

## [0.1.0] - 2026-11-25

最初の公開版です。 / First public release.

### ビューア

- キャラクターの絵を、ブラウザ（WebGL2）で動かす 2D アバター。顔の向き・視線・まばたき・表情 22 個・口・髪と飾りの揺れ。
- 動かし方は 3 つ: マウス、Web カメラ（同梱の MediaPipe。インターネットなしで動く）、おまかせ（約 14 秒のひとり芝居）。
- マイクの口パク（声の母音で、口の形が変わる）と、口パクデモ。
- 操作パネルは 3 層（ふだんの画面・好みに合わせる・キャラを作る人向け）。パネルの上の欄で、モデルを切り替える。
- OBS のブラウザソース用の URL（透過・パネルなし・調整した値つき）。
- 外への通信なし。調整した値は、ブラウザに保存する。
- 起動は `start.bat`・`start.sh`・`python tools/serve.py`（Python の標準ライブラリだけ）。ファイルを置くだけの場所（GitHub Pages など）でも動く。

### 同梱のモデル

- クラゲちゃん（`kurage02`）と、チワちゃん（`chiwa`）。どちらも MIT License。
- チワちゃんは、絵 1 枚から、このリポジトリの道具と手順で、最後まで通して作ったモデル（記録は `partsgen/chars/chiwa/NOTES.md`）。

### キャラを作る道具（partsgen）

- キャラクターの絵 1 枚から、画像生成（Codex CLI）と道具で、モデルを作る手順書・指示文・道具（Windows で確かめた）。
- 目と口を、描かせた差分シートから「キーの形」にして動かす作り。髪を、大きな房のパーツで揺らす作り。飾り・帽子・動物の耳などの揺れ物。
- 確かめる道具: 画面の操作の自動確認（40 項目）、決まった姿勢の撮影と画素での比較、実際の時間の録画、揺れの回数を数える道具。

### 文書と検証

- README（日本語・英語）、新しいキャラを作る手順書（日本語）、AI のコーディングエージェント向けの手引き（`AGENTS.md`）。
- セキュリティポリシー、サポート、開発への参加の案内、Issue と Pull Request のテンプレート。
- リポジトリの検査（`tools/check_repo.py`）と、GitHub Actions での自動検査。

### English

- A 2D avatar that runs in the browser (WebGL2): head turn, gaze, blinks, 22 expressions, mouth shapes, hair and accessory physics.
- Three ways to drive it: the mouse, a webcam (bundled MediaPipe, works offline) and a scripted idle act. Microphone lip sync that picks mouth shapes from vowels.
- A three-level control panel, a model selector, and a URL for an OBS browser source. No outside network access; tuning values stay in the browser.
- Starts with `start.bat`, `start.sh` or `python tools/serve.py` (Python standard library only), and also runs from static hosting such as GitHub Pages.
- Bundled models: kurage02 and chiwa, both under the MIT License. chiwa was built end to end from a single character image with the tools in this repository.
- `partsgen/`: tools, a workflow and an agent prompt for building a model from a single character image with an image-generating Codex CLI (documentation in Japanese; tested on Windows).
- Japanese and English READMEs, a guide for coding agents (`AGENTS.md`), security, support and contributing guides, issue and pull request templates.
- Repository checks (`tools/check_repo.py`) and CI on GitHub Actions.

[0.2.0]: https://github.com/rotejin/Keshin2D/releases/tag/v0.2.0
[0.1.0]: https://github.com/rotejin/Keshin2D/releases/tag/v0.1.0
