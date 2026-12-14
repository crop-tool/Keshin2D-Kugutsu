# Keshin2D（化身 2D）

<p align="center"><a href="README.jp.md">日本語</a> | <a href="README.md">English</a> | <strong>简体中文</strong></p>

<p align="center"><strong>让角色立绘在浏览器里动起来的 2D 虚拟形象。只用一张立绘，也能做出自己角色的模型。</strong></p>
<p align="center"><strong>A 2D avatar that runs in your browser, with tools to build your own.</strong></p>

<p align="center">Fork notice: Work in progress. Based on [rotejin/Keshin2D](https://github.com/rotejin/Keshin2D/) This fork adds a selectable English overlay for the UI (js/i18n.js, EN/JA in the panel) and local image generation for character building — see partsgen/FORGE.md and the in-progress chargen/ folder. Upstream README below</p>

<p align="center">
  <a href="https://github.com/rotejin/Keshin2D/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/rotejin/Keshin2D/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-blue">
  <img alt="Runs in the browser: WebGL2" src="https://img.shields.io/badge/Browser-WebGL2-0078D6">
  <img alt="Runs offline" src="https://img.shields.io/badge/Runs-offline-brightgreen">
  <a href="https://github.com/sponsors/rotejin"><img alt="Sponsor rotejin" src="https://img.shields.io/badge/Sponsor-rotejin-ea4aaa?logo=githubsponsors&logoColor=white"></a>
  <a href="https://x.com/rotejin"><img alt="X: @rotejin" src="https://img.shields.io/badge/X-%40rotejin-000000?logo=x&logoColor=white"></a>
</p>

<p align="center">
  <img src="docs/images/demo.webp" width="480" alt="用一张立绘做出的角色，跟着鼠标转头，并做出表情和演出">
</p>

<p align="center"><sub>用一张角色立绘，按这个仓库里的工具和流程做出的模型，正在用鼠标操控（这个模型没有随仓库附带）。</sub></p>

Keshin2D 把拆成部件的角色图用 WebGL2 做网格变形，每一帧绘制头部朝向、视线、眨眼、表情、嘴形，以及头发和饰品的摆动。不需要专门的建模软件，运行只需要 Python 和浏览器。

仓库附带 `kurage02`（クラゲちゃん）和 `chiwa`（チワちゃん）两个模型。其中 chiwa 是从一张角色立绘开始，用这个仓库里的工具和流程从头做到尾的模型。两个模型都能做手势和演出，按一个按钮还能变身成 Q 版。

**▶ 在浏览器里试用：<https://rotejin.github.io/Keshin2D/>**（无需安装。可以在面板顶部的下拉框里切换模型）

操作面板跟随浏览器语言（浏览器为日文时显示日文，否则显示英文），可用面板顶部的 EN / JA 切换（会记住选择）。制作角色的文档是日文。本页会说明各个控件的作用，并保留按钮上的日文原文，方便对照。本页译自日文版 [README.md](README.md)，内容如有出入，以日文版为准。

## 需要什么

- **Python 3.8 或更高版本**（只用标准库，不需要另外安装任何东西。已在 3.10 和 3.12 上确认）
- **支持 WebGL2 的浏览器**（已在 Google Chrome 和 Microsoft Edge 上确认。Firefox 和 Safari 尚未确认）
- **操作系统**：在 Windows 上开发，并实际操作确认过。**macOS 和 Linux 只在 GitHub Actions 的运行环境（无界面的 Chrome、无 GPU）里确认过：用 `start.sh` 启动，并通过显示和操作的检查。** 还没有人在真实的 Mac 或 Linux 桌面上动手确认过

想制作自己的角色，还需要下面这些（详见 [partsgen/README.md](partsgen/README.md)，日文）。

- Python 3.10 或更高版本（`numpy`、`opencv-python`、`pillow`），Node.js 22 或更高版本
- **能生成图像的 Codex CLI**（OpenAI。使用需要 OpenAI 的订阅。已用 Windows 版 Codex 应用自带的版本确认）
- Real-ESRGAN（用来放大图像。需要支持 Vulkan 的 GPU。没有随仓库附带，但用一条准备命令就能从发布方下载。见 [partsgen/UPSCALER.md](partsgen/UPSCALER.md)）
- AI 编程代理（Claude Code 等，由它来推进作业）

## 先用附带的模型试试

在本页点 **Code → Download ZIP** 下载并解压，或者用 `git clone`。然后在那个文件夹里，用下面任意一种方式启动。

| 系统 | 启动方法 |
|---|---|
| Windows | 双击 `start.bat` |
| macOS、Linux | 在终端运行 `./start.sh`（无法执行时用 `sh start.sh`。用 ZIP 下载时，执行权限有时会丢失） |
| 通用 | `python tools/serve.py`（有些环境是 `python3`） |

浏览器会打开并显示 kurage02。装了 Google Chrome 就用 Chrome，没有就用默认浏览器。
同时打开的那个窗口（黑色的控制台）是用于显示的小型本地服务器。要停止时，在那个窗口里按 Ctrl+C，或者直接关掉窗口。

- **切换模型**：在面板最上面的下拉框里选择。想一开始就打开 chiwa，用 `start.bat --model chiwa`（`./start.sh --model chiwa`）。
- 使用 8770 端口。如果已被占用，会自动找空闲的端口（最多往后找 20 个）。也可以用 `--port 端口号` 指定。
- 直接双击 `index.html` 打开是不能用的（浏览器会阻止从本地文件读取）。请务必用上面的方法打开。

![平时的画面](docs/images/viewer.jpg)

## 能做什么

- **三种操控方式**：鼠标（看向光标）、摄像头（跟随你脸部的动作）、自动（独角戏）
- **26 种表情**，以及麦克风口型同步（嘴形会随你发出的元音变化）
- **6 种演出**（超近距离、得意脸、探头、大哭、震惊、暴怒）：按一个按钮或按键，就会做出一整段有看点的动作
- **13 种手势**（挥手、比耶、手指比心等），以及拿着麦克风唱歌的动作
- **变身成 Q 版**（两个附带模型都可以。再按一次变回原样）
- **头发和饰品的摆动**（一束束的头发、蝴蝶结、耳环、呆毛等），强度可以按喜好调整。**头发的颜色**也能改
- 可以透明输出到 **OBS** 的浏览器来源。还可以用「指令」，从别的页面或工具，让直播中的画面做出手势、演出和表情
- **用一张立绘就能做出新角色**（靠图像生成和附带的工具。见[制作自己的角色](#制作自己的角色)）
- 摄像头的画面和麦克风的声音只在浏览器内部处理，不会发送到外部

## 附带的模型

| kurage02（クラゲちゃん） | chiwa（チワちゃん） |
| --- | --- |
| <img src="docs/images/kurage02.jpg" alt="kurage02 的表情、转头、手势和演出" width="380"> | <img src="docs/images/chiwa.jpg" alt="chiwa 的表情、转头、手势和演出" width="380"> |
| 默认打开的模型。伞帽、发饰和胸前的蝴蝶结会摆动 | 呆毛和耳环会摆动 |
| `models/kurage02/` | `models/chiwa/` |
| 变身后的 Q 版：`models/chibi_kurage/` | 变身后的 Q 版：`models/chibi/` |

<p align="center"><img src="docs/images/chibi.jpg" alt="Q 版的 kurage02 和 chiwa" width="560"></p>

`partsgen/chars/` 里还放着各个附带模型（包括两个 Q 版）的设置（`char.json`）、给图像生成的提示词（`prompts/`），以及制作和复查时的记录（`NOTES.md`，日文）。

chiwa 是一边做，一边修正工具和流程文档完成的（记录：[partsgen/chars/chiwa/NOTES.md](partsgen/chars/chiwa/NOTES.md)）。

附带的模型，包括两个 Q 版和手部的图（`hands/`），全部和程序一样采用 MIT License（见[许可证](#许可证)）。

## 画面的操作

左边的面板从上到下分成三部分。平时只用最上面的部分。

**平时的画面**

| 操作（面板上的文字） | 内容 |
|---|---|
| 模型下拉框（最上面） | 切换模型（附带的模型和自己做的模型） |
| EN / JA（最上面） | 在英文和日文之间切换面板（一开始跟随浏览器语言）。只改变画面上的文字。选择会保存在浏览器里，对 `remote.html` 也有效 |
| 動かし方（操控方式） | マウス = 看向鼠标光标，カメラ = 用摄像头跟随你的脸，おまかせ = 循环播放约 14 秒的独角戏。按下 マウス 时，表情也会恢复为通常 |
| マイクで口パク（麦克风口型同步） | 让嘴随你的声音开合，嘴形会随元音（あいうえお）变化。右边显示音量。如果说话时音量条只伸出一点、嘴张得很小，就调高正下方的 マイクの感度（麦克风灵敏度） |
| 口パクデモ（口型演示） | 不出声，演示说话时的嘴 |
| 表情 | 包括通常在内共 26 种。常用的 8 种（含通常）排在上面，也可以用数字键 1〜8 切换。其余在 ほかの表情（其他表情）里 |
| 手 | 13 种手势（分为双手、左手、右手和不用手的动作）和 マイクで歌う（拿麦克风唱歌）。也可以按按钮上写的按键。唱歌期间，可以用空格键打拍子。刚打开时，在读取手部图片的期间，按钮会显示为淡色 |
| 演技（演出） | ガチ恋距離（超近距离）、ドヤ（得意脸）、ひょこっ（探头）、大泣き（大哭）、仰天（震惊）、激怒（暴怒）。按按钮，或者按钮上写的按键（L、D、K、N、E、A），就会做出一整段动作 |
| 変身（变身） | ちびキャラに変身（按键 O）变成 Q 版，再按一次变回原样。如果在 Q 版读取完成之前按下，按钮会显示「準備中… 40%」（准备中），读取完成后立即变身。Q 版期间只能用演出和表情（没有手势和麦克风） |
| 背景 | 亮色、暗色、白色、绿色（绿幕抠像用）、透明 |
| 位置与大小 | 在画面上拖动来移动，滚轮缩放，双击复原 |
| 隠す（隐藏） | 隐藏操作面板（也可以用 H 键切换）。隐藏后移动鼠标，左上角会出现显示面板的按钮（☰） |

**好みに合わせる（按喜好调整）**（点击展开）

![按喜好调整](docs/images/viewer_prefs.jpg)

| 项目 | 内容 |
|---|---|
| 動きの好み（动作偏好） | 头发和饰品的摆动、身体的动作（呼吸和晃动）、瞳孔的弹动，用相对于该角色默认动作的百分比来设定（100% 为默认）。可以用 おちついた・ふつう・元気（沉稳、普通、活泼）一次切换三项。改动数值后，角色会摇一下头给你看效果 |
| 飾りごとに決める（按饰品分别设定） | 可以逐个设定该角色身上的饰品（蝴蝶结、链子、耳环等）。数量和名称因角色而异 |
| 髪の色（头发颜色） | 用色卡、滑块或自选颜色来改变头发（和眉毛）的颜色。线条的颜色不变。按 もとの色（原来的颜色）恢复 |
| 向きの上限（朝向上限） | 按九个方向的按钮，脸会停在该方向的上限位置。在停住的状态下，可以调整左右、上、下、歪头的上限 |
| マイクの口パク（麦克风口型） | 口型的大小、忽略小的声音、声音的高低。嘴形和声音对不上时，用 声を覚えさせる（让它记住你的声音），会按「あ」到「お」的顺序引导你 |
| 母音の口の大きさ（元音的嘴形大小） | 按下某个元音，嘴会停在那个嘴形，可以设定张开程度、宽度和上下位置 |

**キャラを作る人向け（面向角色制作者）**：这里是用来决定角色默认值的详细项目（手动操控、脸部动作和头发摆动的详细数值、各个摆动物的数值、瞳孔的动作、今の調整値を書き出す（导出当前调整值））。平时使用不需要打开。

调整过的数值和位置会保存在浏览器里（按模型保存。端口号变了，就是另一份保存）。按 好みを全部もとに戻す（全部恢复默认），可以恢复为该角色的默认值。

### 在 OBS 里使用

按面板最下面的 **OBS 用の URL をコピー**（复制 OBS 用的 URL），就会生成一个带有当前位置、操控方式和调整值的 URL。把它粘贴到 OBS「浏览器」来源的 URL 里（服务器要保持运行）。
调整值只保存在浏览器里，而 OBS 有自己的保存位置，所以要通过这个 URL 传过去。改了调整之后，要重新复制、粘贴一次。

手写时，最短的形式如下（`model=` 是要用的模型名）。

```text
http://127.0.0.1:8770/index.html?model=kurage02&ui=0&bg=transparent
```

`ui=0` 不显示操作面板，`bg=transparent` 让背景透明。宽度和高度请配合直播画面设定。

**在 OBS 里的实际表现还没有确认过**（包括鼠标跟随、摄像头和麦克风在 OBS 的浏览器来源里能否使用）。
不顺利的时候，也可以在普通浏览器里用 `bg=green`（绿色背景）打开，对那个窗口做窗口捕获，再用色度键抠掉绿色。

### 用指令操控

在画面的 URL 里加上 `cue=1` 打开，这个画面就会根据发送到本地服务器的「指令」（cue），做出手势、演出和表情。这是为了从别的浏览器或按钮工具，操控正在直播的画面（OBS 的浏览器来源等）。

- **遥控页面**：打开 `http://127.0.0.1:8770/remote.html`，按上面的按钮。
- **用 URL 发送**：像 `http://127.0.0.1:8770/cue?c=hand:wave` 这样打开（返回 `ok <收到指令的画面数>`）。指令有 `hand:<名称>`（手势）、`act:<名称>`（演出）、`expr:<表情名>`、`chibi:toggle`（变身）、`sing:toggle`（拿麦克风唱歌），手势和演出的名称列在 `remote.html` 里。
- **从手机**打开遥控页面时，用 `start.bat --lan`（`./start.sh --lan`）启动。**这样，这个文件夹里的内容会对同一网络内的设备可见。请只在家里的网络中使用。**

指令只有在用 `start.bat`、`start.sh` 或 `python tools/serve.py` 打开时才能用（在 GitHub Pages 这类只放文件的静态托管上不能用）。只有加了 `cue=1` 打开的画面才会接收指令。

### URL 参数

写在 `index.html?` 后面，用 `&` 连接。

| 参数 | 示例 | 内容 |
|---|---|---|
| `model` | `model=chiwa` | 要打开的模型（`models/` 里的文件夹名。不写则为 `kurage02`） |
| `hair` | `hair=0` | 不显示头发（用于检查脸部。不指定则显示头发） |
| `ui` | `ui=0` | 不显示操作面板 |
| `bg` | `bg=transparent` | 背景（`room`、`dark`、`white`、`green`、`transparent`） |
| `mode` | `mode=demo` | 操控方式（`mouse`、`camera`、`demo` = 自动） |
| `exp` | `exp=笑顔` | 表情（用日文的表情名）。指定后，会停在该表情显示 |
| `yaw`、`pitch`、`roll` | `yaw=20` | 脸的左右、上下、歪头（度）。指定后，会停在该朝向显示 |
| `cx`、`cy`、`zoom` | `zoom=2&cy=800` | 显示的中心和大小（指定后，不使用保存的位置） |
| `cue` | `cue=1` | 接收指令（见上面的「用指令操控」） |
| `chibi` | `chibi=1` | 从 Q 版开始（用于能变身的模型） |
| `twin` | `twin=0` | 不使用变身（不读取 Q 版模型） |
| `hands` | `hands=0` | 不使用手（不读取手部的图） |
| `puppet` | `puppet=1` | 由嵌入本页的父页面（StageCraft 等舞台工具）驱动角色，角色不再跟随自身的鼠标。父页面写入 `window.__stage`（或用 postMessage 发送 `{ stage: {...} }`）：`look: {x, y}`（−1〜1，与鼠标位置含义相同）、`head: {yaw, pitch, roll}`（角度，替换朝向）、`gaze: {x, y}`（仅眼睛）、`vow: {a, i, u, e, o, vol}`（说话的嘴型，0〜1；`null` 时闭嘴）、`expr`（表情名）。眨眼和平时的晃动照常 |
| `lang` | `lang=en` | 面板语言（`ja` 或 `en`）。只对这个页面有效，不改变已保存的选择 |

另外，キャラを作る人向け 里的滑块项目，也可以用名称指定（例如 `yawMax=25`。名称见 `js/avatar.js` 里的 `PARAMS` 和 `TUNE`）。一次传入全部调整值的 `set=`，由「OBS 用の URL をコピー」按钮生成。

## 制作自己的角色

从一张角色立绘出发，用图像生成（Codex CLI）重新画出各个部件，再用附带的工具切出、摆放，导出模型。

1. **准备**
   按 [partsgen/README.md](partsgen/README.md) 里「準備」一节，准备好 Python 环境、Real-ESRGAN 和 Codex CLI（是否准备齐全，可以用一条命令确认）。
2. **把图的位置和名字交给 AI**
   在这个文件夹里打开 AI 编程代理（Claude Code 等）。粘贴 [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) 里的提示词，**只改两行：角色立绘的位置，和想取的名字（英文字母和数字）**，然后交给它。
3. **在停下来的地方，看过再决定**
   基准图看起来像不像那个角色；头发设计的方案；动起来时的感觉。代理会在这三处停下来请你确认，其余的由代理推进。

做好的模型会放进 `models/<名称>/`，可以在面板最上面的下拉框里，或者用 `start.bat --model <名称>` 打开。

- **「一条指示就总能做出同样质量的东西」这一点，还没有确认到。** 到目前为止的角色，都是在途中一边修正工具和流程文档一边做完的。遇到的问题和解决办法已经写进流程文档，但还没有只凭修正后的流程文档，把一个新角色从头做一遍（已确认的范围，写在 `partsgen/MASTER_PROMPT.md` 的开头）。
- 生成结果每次都不同，所以成品会有差异。AI 能检查的只有静止的画面，动起来的感觉请自己实际操作确认。在意的地方，直接用自己的感受说出来就够了（比如「像纸片一样飘」「感觉没有穿在耳朵上」）。
- 制作角色的工具（`partsgen/`）是在 Windows 上开发和确认的，在 macOS 和 Linux 上没有确认过（只是运行查看器的话，见上面的「需要什么」）。Windows 用户名是日文的电脑也能用。
- 提示词、流程文档和记录都是日文。能读日文的代理可以直接照着做。
- 交给它的图，请用自己有权使用的图。

制作附带的 chiwa 时观察到的事、决定的数值和遇到的问题，记录在 [partsgen/chars/chiwa/NOTES.md](partsgen/chars/chiwa/NOTES.md)。

## 文档

下面的文档以日文为主（变更历史和参与开发的说明附有英文）。

| 目的 | 阅读 |
| --- | --- |
| 制作自己的角色（需要的东西、准备、流程） | [partsgen/README.md](partsgen/README.md) |
| 交给代理的提示词 | [partsgen/MASTER_PROMPT.md](partsgen/MASTER_PROMPT.md) |
| 完整流程（阶段 0〜8、设置项目、各章的注意点） | [partsgen/WORKFLOW.md](partsgen/WORKFLOW.md) |
| 质量标准、检查方法、失败与修正 | [partsgen/KNOWHOW.md](partsgen/KNOWHOW.md) |
| 给做好的角色加上平时的动作、演出、手势和变身 | [partsgen/GIMMICKS.md](partsgen/GIMMICKS.md) |
| 用自己的话拜托代理添加新的表情、手势、演出（提示词） | [partsgen/GIMMICK_PROMPT.md](partsgen/GIMMICK_PROMPT.md) |
| 从一张立绘做到底的例子（chiwa） | [partsgen/chars/chiwa/NOTES.md](partsgen/chars/chiwa/NOTES.md) |
| 面向编程 AI 的作业规则 | [AGENTS.md](AGENTS.md) |
| 变更历史 | [CHANGELOG.md](CHANGELOG.md) |
| 参与开发 | [CONTRIBUTING.md](.github/CONTRIBUTING.md) |
| 使用的第三方组件及其许可证 | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

文件夹结构：

| 位置 | 内容 |
|---|---|
| `index.html`、`js/avatar.js` | 查看器和引擎 |
| `js/keyshape.js` | 用画好的图（关键形状）的变形来驱动眼睛和嘴 |
| `js/lipsync.js`、`js/liplook.js` | 麦克风口型同步（音量和元音，以及嘴形的选择方式） |
| `js/hands.js`、`hands/<名称>/` | 手势及其图（附带的是 `kurage02` 和 `chiwa` 的） |
| `js/twin.js` | 变身成 Q 版 |
| `js/toon.js` | 配合表情出现的汗滴、怒气符号等小图（漫画符号）。调高 キャラを作る人向け 里的 カートゥーン度（卡通度）时才会出现（默认值为 0，即不出现） |
| `js/clip.js` | 在演出里插入视频的机制（只对放了 `clips/<名称>/clips.json` 的模型有效。附带的模型没有使用） |
| `js/i18n.js` | 面板和 `remote.html` 的英文显示（EN 按钮）。表里没有的文字仍显示日文 |
| `remote.html` | 发送指令用的遥控页面 |
| `models/<名称>/` | 模型（`model.json` 和 `parts/*.png`）。附带的是 `kurage02`、`chiwa`，以及变身用的 Q 版 `chibi_kurage`、`chibi` |
| `models/index.json` | 面板的模型下拉框里显示的模型列表（用 `tools/serve.py` 打开时，自己做的模型也会自动加进去） |
| `tools/serve.py` | 用于显示的本地服务器（`start.bat`、`start.sh` 使用它） |
| `tools/check_repo.py` | 检查仓库内容是否齐全 |
| `vendor/mediapipe/` | 摄像头的脸部追踪（MediaPipe Tasks Vision 0.10.14 和 Face Landmarker 模型。`SHASUMS256.txt` 里是获取时的校验和） |
| `chargen/` | 角色生成器（开发中）：生成部件时使用的固定布局 |
| `partsgen/` | 制作新角色的工具和流程文档。`partsgen/chars/` 里是附带模型的设置、提示词和记录 |
| `docs/images/` | 本说明使用的图 |

不用服务器，放在只放文件的静态托管（GitHub Pages 等）上也能运行。这种情况下，模型下拉框里显示的是 `models/index.json` 里写的模型。

## 遇到问题时

### 从 ZIP 启动时出现 Windows 的警告

因为是从网上下载的文件，打开 `start.bat` 时，可能会出现「Windows 已保护你的电脑」之类的警告。解压 ZIP 之前，右键点击 ZIP → **属性** → 勾选下方的 **解除锁定** → **确定**，然后再解压，就不会再出现这个警告。

### 显示「Python 3.8 or later was not found.」

没有安装 Python，或者版本太旧。请从 <https://www.python.org/downloads/> 安装，然后再打开 `start.bat`。

### 什么都不显示，或者一直停在「画像を読み込み中…」

「画像を読み込み中…」的意思是「正在读取图像」。

- 第一次打开时，需要读取图片（附带的模型每个约 11 MB）。如果「画像を読み込み中… 57 / 123」里的数字在增加，说明还在读取中。网速慢的时候，可能要等几十秒。
- 请确认是不是直接打开了 `index.html`（地址以 `file:///` 开头，就是直接打开的）。请用 `start.bat`、`start.sh` 或 `python tools/serve.py` 打开。
- 关掉黑色的窗口（服务器）就无法显示了。请保持打开。
- 如果面板的 動かし方 下面显示「WebGL2 が使えません」（无法使用 WebGL2），说明浏览器不支持。请用 Google Chrome 或 Microsoft Edge 打开。

### 摄像头不能用

按下 カメラ 后，浏览器会请求使用摄像头的权限。如果当时没有允许，请从地址栏左侧的图标重新允许摄像头。如果面板的 動かし方 下面显示「カメラを開始できませんでした」（无法启动摄像头），也请确认有没有别的应用正在使用摄像头。

### 麦克风不能让嘴动起来

打开 マイクで口パク 后，浏览器会请求使用麦克风的权限。如果说话时右边的音量条只伸出一点、嘴张得很小，就调高正下方的 マイクの感度（麦克风灵敏度），以说话时音量条能伸到头为准。如果音量条动得很好，嘴的动作却很小，就在 好みに合わせる → マイクの口パク 里调大口型的大小。嘴形和声音对不上时，用同一处的 声を覚えさせる。

### 动作变得奇怪，或者想把调整恢复原样

按 好みに合わせる 最下面的 好みを全部もとに戻す，就会恢复为该角色的默认值。位置和大小，双击画面即可复原。

### 自己做的模型没有出现在下拉框里

- 请确认 `models/<名称>/model.json` 是否存在。
- 用 `start.bat`、`start.sh` 或 `python tools/serve.py` 打开的话，会自动出现。在只放文件的静态托管（GitHub Pages 等）上，要在 `models/index.json` 里加一行名称。

### 在 Linux 上，面板的文字变成 □

没有安装日文字体。请安装 Noto Sans CJK 等日文字体（Ubuntu、Debian 用 `sudo apt install fonts-noto-cjk`）。图和动作不受影响。也可以按面板顶部的 EN，改用英文显示。

## 更新到新版本

**用 git 获取的**：停掉服务器（黑色窗口）→ `git pull` → 打开 `start.bat`。

**用 ZIP 获取的**：把新的 ZIP 解压到另一个文件夹，再从旧文件夹里，把自己做的模型（`models/<名称>/`）和它的设置（`partsgen/chars/<名称>/`）复制到相同的位置。

调整值保存在浏览器里，会照常使用。没有安装任何东西，所以不用时，把整个文件夹删掉即可（调整值在清除浏览器的「网站数据」后消失）。

## 提问与问题反馈

请从 [Issue](https://github.com/rotejin/Keshin2D/issues/new/choose) 选择模板填写。希望写明的内容见 [SUPPORT.md](.github/SUPPORT.md)。安全漏洞请不要写在公开的 Issue 里，按 [SECURITY.md](.github/SECURITY.md) 的方法报告。

其他事情想联系作者，请到 X（[@rotejin](https://x.com/rotejin)）。

## 隐私

- **摄像头**：脸部追踪使用 MediaPipe（Google）。它已随仓库附带（`vendor/mediapipe/`），所以不联网也能用。摄像头的画面只在浏览器内部使用，不录像，也不发送。
- **麦克风**：只在浏览器内部检测音量和元音。不录音，也不发送。
- 查看器不向外部通信。调整值和位置保存在你自己的浏览器里。
- 只有在使用「指令」（`cue=1`）时，画面会和你电脑上的本地服务器（`127.0.0.1`）保持连接。这同样不会传到电脑外面（用 `--lan` 启动时，同一网络内的设备可以访问这个文件夹的内容和指令的入口）。

## 已知问题

- chiwa：朝斜下方转到底时，里侧的眼睛会稍微越过脸的轮廓（有头发时，看起来像在轮廓处被切断）。
- kurage02：朝斜上方看时，靠前的耳朵显得偏大。
- 摄像头追踪和麦克风口型同步，只确认到能用测试用的视频和声音运作。对真实的脸和声音跟得准不准，还没有充分确认。
- 各个模型没修好的地方和没确认的地方，写在 `partsgen/chars/<名称>/NOTES.md` 的后半部分。

## 关于名称

「化身」（日语读作 keshin）是英语 avatar 一词原本含义的译词。Keshin2D 不是 Live2D 公司的产品，也不能读取 Live2D 的模型（模型是本仓库自有格式的 `model.json` 和部件的 PNG）。它也不是 OpenAI、Anthropic、Google 的官方工具。

## 许可证

- [MIT License](LICENSE)。程序（`js/`、`tools/`、`partsgen/` 等）、附带的模型 `kurage02`、`chiwa`、`chibi`、`chibi_kurage`（`models/` 里的图和 `model.json`）、手部的图（`hands/`）以及 `docs/images/` 里的图，都同样采用 MIT（只有 `vendor/mediapipe/` 里附带的 MediaPipe 是 Apache License 2.0）。把附带的模型当作自己的虚拟形象使用、修改、用于直播或商业用途，在遵守 MIT 条件（保留版权声明和许可证全文）的前提下都是自由的。
- 使用的第三方组件及其许可证：[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)

用自己的图做出的角色属于你（请遵守原图的权利和图像生成服务的条款）。
