// Panel language. In English, swaps on-screen text (text nodes, title, aria-label) using the table below.
// Language: ?lang= in the URL, else the EN/JA button's saved choice, else the browser's language (Japanese only for ja-*).
// Japanese names the code uses (expression keys, layer names) are never touched. Untranslated text: window.__i18n.missing.
(() => {
  'use strict';
  const KEY = 'keshin2d.lang';
  const JP = /[぀-ヿ㐀-鿿]/;   // kana or kanji
  const SKIP = 'script,style,textarea,[data-i18n-skip]';
  const ATTRS = ['title', 'aria-label', 'placeholder'];

  // ---- Exact strings (leading/trailing spaces are kept as they are) ----
  const EN = {
    // index.html
    'モデルを切り替えます': 'Switch model',
    'パネルを隠す（H キーでも切り替え）': 'Hide the panel (or press H)',
    '隠す ✕': 'Hide ✕',
    '動かし方': 'Movement',
    'カーソルの方を向きます': 'Looks toward the cursor',
    'マウス': 'Mouse',
    'Web カメラで、顔の動きに合わせます': 'Follows your face through the webcam',
    'カメラ': 'Camera',
    'ひとり芝居を、くり返し再生します': 'Plays a solo skit on a loop',
    'おまかせ': 'Auto',
    '鏡写し（自分が右を向くと、画面でも右へ）': 'Mirror (turn right and the character turns right on screen)',
    '声と口': 'Voice and mouth',
    'マイクで口パク': 'Lip-sync to the mic',
    'マイクの音の大きさ': 'Mic level',
    '表情': 'Expressions',
    '▸ ほかの表情': '▸ More expressions',
    '▾ ほかの表情を閉じる': '▾ Fewer expressions',
    '手': 'Hands',
    '演技': 'Acts',
    '背景と配置': 'Background and position',
    '明るい色': 'Light',
    '暗い色': 'Dark',
    '白': 'White',
    '緑（クロマキー）': 'Green (chroma key)',
    '透過（OBS のブラウザソース用）': 'Transparent (for an OBS browser source)',
    '画面をドラッグで位置、ホイールで大きさ。': 'Drag to move, scroll to resize.',
    '配置を戻す': 'Reset position',
    '好みに合わせる': 'Preferences',
    '動き・髪の色・向きの上限・口': 'motion, hair color, turn limits, mouth',
    'キャラを作る人向け': 'For character makers',
    '細かい値と書き出し': 'fine values and export',
    'キャラの初期値を決めるための項目です。ふだん使うだけなら、開かなくてかまいません。': "These settings decide a character's defaults. For everyday use you can leave this closed.",
    '髪を表示（外すと、顔の確認用）': 'Show hair (untick to check the face)',
    '手で動かす（表情・向き・口）': 'Manual control (expression, direction, mouth)',
    '顔の動き・髪の揺れ（くわしく）': 'Face motion and hair sway (detailed)',
    '今の配置・背景・動かし方・好みの値を入れた URL を作ります': 'Makes a URL with the current position, background, movement mode and preferences',
    'OBS 用の URL をコピー': 'Copy URL for OBS',
    'パネルを出す（H キーでも切り替え）': 'Show the panel (or press H)',

    // Status line
    '画像を読み込み中…': 'Loading images…',
    'WebGL2 が使えません': 'WebGL2 is not available',
    'カメラで追従中': 'Following you through the camera',
    'カメラとモデルを準備中…': 'Preparing the camera and model…',
    'マウスカーソルの方を向きます': 'Looks toward the mouse cursor',
    'ひとり芝居を、くり返し再生します（声は出ません）': 'Plays a solo skit on a loop (no sound)',
    '向きや表情を、手で止めています（上の「動かし方」を押すと、戻ります）': 'Direction and expression are held by hand (press a Movement button above to go back)',
    // Lines the solo skit shows in the status line
    'こんにちはー！': 'Hiii!',
    'みてみて！': 'Look, look!',
    'えへへ…': 'Ehehe…',
    'わっ！': 'Whoa!',
    'もー！': 'Geez!',
    'あはは！': 'Ahaha!',
    'またねー！': 'See you!',

    // Model names (models/index.json)
    'クラゲちゃん': 'Kurage-chan',
    'チワちゃん': 'Chiwa-chan',
    'チワちゃん（チビ）': 'Chiwa-chan (chibi)',
    'クラゲちゃん（チビ）': 'Kurage-chan (chibi)',

    // Expressions (button labels; the code keeps using the Japanese names)
    '通常': 'Neutral',
    'にこ': 'Smile',
    '笑顔': 'Happy',
    '閉じ目': 'Eyes closed',
    '怒り': 'Angry',
    '蔑む': 'Scornful',
    '青ざめ': 'Pale',
    '照れ': 'Shy',
    'ハート': 'Heart eyes',
    'キラキラ': 'Sparkly',
    'ぐるぐる': 'Dizzy',
    '闇': 'Dark',
    'てへ': 'Teehee',
    'わーい': 'Yay',
    'わーい_ω': 'Yay ω',
    'にしし': 'Snicker',
    'にやり': 'Smirk',
    'ウインク': 'Wink',
    'ウインク_控えめ': 'Wink (subtle)',
    'びっくり': 'Surprised',
    'ぽかん': 'Blank',
    'ジト目': 'Deadpan',
    '困り': 'Troubled',
    'ぎゅっ': 'Scrunch',
    'やったー': 'Hooray',
    'がーん': 'Crushed',
    'ぷんぷん': 'Huffy',
    '大泣き': 'Bawling',
    '仰天': 'Astonished',
    '激怒': 'Furious',
    '激怒_怒鳴る': 'Furious (yelling)',
    '驚き': 'Amazed',
    'じとー': 'Side-eye',
    'きらきら': 'Starry-eyed',
    '大笑い': 'Big laugh',
    'ふんっ': 'Hmph',
    '照れ笑い': 'Shy laugh',
    'あきれ': 'Exasperated',
    'どや顔': 'Smug',
    '大喜び': 'Overjoyed',
    'きょとん': 'Puzzled',
    '絶叫': 'Scream',
    '驚き_絵の目': 'Amazed (drawn eyes)',
    '大泣き_絵の目': 'Bawling (drawn eyes)',

    // Hands (js/hands.js, remote.html)
    '両手': 'Both hands',
    '左手': 'Left hand',
    '右手': 'Right hand',
    '手を使わない': 'No hands',
    '手をふる': 'Wave',
    'バイバイ': 'Bye-bye',
    '両手でふる': 'Two-hand wave',
    'ピース': 'Peace',
    'はーい': 'Hand up',
    '両手ピース': 'Double peace',
    'もじもじ': 'Fidget',
    'ちょいちょい': 'Beckon',
    'やれやれ': 'Shrug',
    'いいね': 'Thumbs up',
    'わんこの手': 'Puppy paws',
    '指ハート': 'Finger heart',
    'マイクで歌う': 'Sing with mic',
    'キーの S でも 入り切りできます（歌っている間の スペースキーで、拍を 合わせる）': 'Shortcut key: S (while singing, tap Space to match the beat)',

    // Acts
    'ガチ恋距離': 'Lean in',
    'ドヤ': 'Show off',
    'ひょこっ': 'Pop up',
    'ひょこっ＋動画': 'Pop up + video',

    // Chibi transform (js/twin.js)
    '変身': 'Transform',
    'ちびキャラ': 'Chibi',
    'ちびキャラに変身': 'Turn chibi',
    'もとに戻る': 'Change back',
    'ちびキャラ（読めません）': "Chibi (can't load)",
    'キーの O でも 切り替えられます。チビの間は、演技と 表情だけ（手と マイクは 出ません）': 'Shortcut key: O. While chibi, only acts and expressions work (no hands or mic).',

    // Manual control sliders
    '顔の左右': 'Face left/right',
    '顔の上下': 'Face up/down',
    '顔のかしげ': 'Head tilt',
    '体の左右': 'Body left/right',
    '右目（画面左）': 'Right eye (screen left)',
    '左目（画面右）': 'Left eye (screen right)',
    '笑い目': 'Smiling eyes',
    '下まぶたの細め 右目（画面左）': 'Lower-lid squint, right eye (screen left)',
    '下まぶたの細め 左目（画面右）': 'Lower-lid squint, left eye (screen right)',
    '視線 左右': 'Gaze left/right',
    '視線 上下': 'Gaze up/down',
    '眉の上下': 'Brows up/down',
    '眉の角度': 'Brow angle',
    '眉を髪の上に': 'Brows over hair',
    '目の傾き（困り − / にらみ +）': 'Eye slant (worried − / glare +)',
    'ぎゅっと閉じる': 'Squeeze shut',
    '瞳の大きさ': 'Iris size',
    'ほほの赤み': 'Blush',
    '眉の形（山なり +）': 'Brow shape (arched +)',
    '口の開き': 'Mouth open',
    '口の形': 'Mouth shape',
    '口の幅': 'Mouth width',
    '口のすぼめ': 'Mouth pucker',
    '歯を見せる': 'Show teeth',
    '口の線の波': 'Wavy mouth line',
    '八重歯': 'Fang',
    '舌を出す': 'Tongue out',
    '口の上下の位置': 'Mouth height',
    '口の上の線の反り': 'Upper lip curve',
    '口の下のとがり': 'Lower lip point',
    '口の開く向き（上へ）': 'Mouth opens upward',
    '口の横曲げ（− 画面左 / + 画面右）': 'Mouth skew (− screen left / + screen right)',

    // Face motion and hair sway (detailed), turn limits
    '左右の上限(°)': 'Left/right limit (°)',
    '上向きの上限(°)': 'Upward limit (°)',
    '下向きの上限(°)': 'Downward limit (°)',
    'かしげの上限(°)': 'Tilt limit (°)',
    '顔の奥行き': 'Face depth',
    '髪の揺れやすさ': 'Hair sway',
    '腰のゆれ（全身のモデル）': 'Hip sway (full-body models)',
    '腕の動き（腕のあるモデル）': 'Arm motion (models with arms)',
    '肩をすくめる': 'Shrug',
    '胸の揺れ': 'Bust bounce',
    '胸の重さ（ふわっ ↔ ずっしり）': 'Bust weight (balloony ↔ hefty)',
    '鼻と口の立体感': 'Nose and mouth depth',
    '上下の向きで、鼻と口を目と一緒に動かす': 'Up/down: move nose and mouth with the eyes',
    '横向きで、口の形を左右に崩さない': 'Sideways: keep the mouth shape symmetric',
    '下向きで、口を小さくする': 'Looking down: make the mouth smaller',
    '上下の向きで、口を顔の丸みに沿って曲げる': 'Up/down: bend the mouth along the face curve',
    '横向きで、目と眉を、あご先に合わせて動かす': 'Sideways: move eyes and brows with the chin',
    '斜めで、顔の中心線を傾ける': 'Diagonal: tilt the face center line',
    '下向きで、ほほの輪郭を、目と一緒に下げる': 'Looking down: lower the cheek outline with the eyes',
    '振り向きの髪の流れ': 'Hair flow when turning',
    '髪の房ごとのばらつき': 'Per-strand variation',
    '毛束のふわふわ': 'Hair fluffiness',
    '表情の切り替わりのはずみ': 'Bounce on expression change',
    'まゆ・下まぶたの連動': 'Brow and lower-lid link',
    'まゆのはずみ（目の開きについて）': 'Brow bounce (following eye opening)',
    '体の動き（呼吸・遅れ・ひねり）': 'Body motion (breathing, lag, twist)',
    '体のひねり（顔の向きに、体も少し向く。− で逆向き）': 'Body twist (the body turns a little with the face; − reverses)',
    'ひねりの速さ（大きいほど、顔とほぼ同時に向く）': 'Twist speed (higher turns almost together with the face)',
    '瞳の動く幅（1 = 前と同じ）': 'Iris movement range (1 = original)',
    '瞳が 自分で動く量（0 = 前と同じ。視線の小さな動きが 大きく・こまめに）': 'Iris micro-movement (0 = original; small gaze shifts get bigger and more frequent)',
    '口パクの整理（0 = 前と同じ。「う」を点にしない・丸い口を傾けない）': 'Lip-sync cleanup (0 = original; "u" is not a dot, round mouths are not tilted)',
    '首振りの質（大きく振ると 弧を通る・動き出しは なだらか・止まりぎわが 締まる）': 'Head-turn quality (big turns follow an arc, start gently, settle crisply)',
    '表情を替えた瞬間は、こちらを見る（よそ見・視線の小さな動きを 少しの間 止める）': 'Look at the viewer on expression change (briefly pauses glancing away and small gaze shifts)',
    '口を開けると、あごが 少し下がる': 'The jaw drops a little when the mouth opens',
    '肩の受け（跳ね・かしげ・うなずきに、肩が少し遅れてついていく）': 'Shoulder follow (shoulders lag slightly behind hops, tilts and nods)',
    'まつげの張り出し（横向きで、奥の目尻のまつげが輪郭の外へ出る）': "Lash overhang (when turned, the far eye's lashes stick out past the face outline)",
    '生きている感（全体の強さ）': 'Liveliness (overall strength)',
    '目: 開きのゆらぎ・細める・左右の差': 'Eyes: openness drift, squints, left/right difference',
    '頭: 話しながらうなずく・かしげる': 'Head: nods and tilts while talking',
    '口: 話しながら片側へ曲げる': 'Mouth: curls to one side while talking',
    '体: 跳ねる・沈む（話しはじめ・表情の切り替え）': 'Body: hops and dips (starting to talk, changing expression)',
    'カートゥーン度（表情を切り替えた瞬間の、タメ・伸び縮み・誇張）': 'Cartoon factor (anticipation, squash and stretch, exaggeration on expression change)',
    '漫符（汗・怒りマーク・！？・きらきら）': 'Manga symbols (sweat, anger mark, !?, sparkles)',
    '見え方の口パク（マイク。0 = 前と同じ。1 = 1 拍に 1 つの形・声に 自動で 慣れる）': 'Visual lip-sync (mic; 0 = original; 1 = one shape per beat, adapts to your voice)',
    '形の変わりやすさ（同じ形を 続けにくく）': 'Shape variety (avoid repeating the same shape)',
    '形の割合を ふだんの日本語に 寄せる（多すぎる形を 控える）': 'Match shape frequency to everyday Japanese (tone down overused shapes)',
    '強い拍は 大きい形（あ・お）、弱い拍は 小さい形（い・う）に': 'Strong beats get big shapes (a, o), weak beats small ones (i, u)',
    '形の移り変わりの なめらかさ（秒。0 = すぐ替わる）': 'Shape transition smoothing (sec; 0 = instant)',
    '口の反応の速さ（0 = 前と同じ。声と口の ずれを 縮める）': 'Mouth response speed (0 = original; reduces voice-to-mouth lag)',
    '口を 少し 遅らせる（秒）': 'Delay the mouth slightly (sec)',
    '口パクの 口の開き（マイク。1 = 前と同じ。小さくすると「あ」なども 控えめに）': 'Lip-sync mouth opening (mic; 1 = original; lower makes "a" and others smaller)',
    '細め目: 下まぶたの上がる量（細め 1 で、目の開きの 何割）': 'Squint: lower-lid lift (share of eye opening at squint 1)',
    '細め目: まん中ほど 多く上げる（下まぶたの線が まっすぐに近づく）': 'Squint: lift the middle more (lower-lid line gets straighter)',
    '細め目: 上まぶたも 少し下げる（細め 1 で、目の開きの 何割。0 = 下まぶただけ）': 'Squint: lower the upper lid a little too (share at squint 1; 0 = lower lid only)',
    '細め目: ほほえむとき、下まぶたも 細める（0 = 前と同じ。1 = 細め 0.3）': 'Squint: narrow the lower lids when smiling (0 = original; 1 = squint 0.3)',
    '細め目の 左右の差: 片目を 少し強く（口を曲げた側。0 = 左右同じ）': 'Squint asymmetry: one eye a bit stronger (the mouth-curl side; 0 = even)',
    '細め目の 左右の差: もう片方が 少し遅れる（秒）': 'Squint asymmetry: the other eye lags slightly (sec)',
    '細め目の 左右の差: 左右 別々に ゆっくり揺らぐ': 'Squint asymmetry: each side drifts slowly on its own',
    '細め目: 上を見ると、下まぶたも 少し上がる（0 = 前と同じ）': 'Squint: lower lids rise a little when looking up (0 = original)',
    '黙っている間の 口元（きゅっと・ゆるめる・もにょっ。0 = 前と同じ）': 'Mouth while silent (tighten, relax, mumble; 0 = original)',
    '瞳の立体感: 目線で 瞳孔が 少し遅れる（動いた量の割合。0 = 前と同じ）': 'Iris depth: the pupil lags slightly with gaze (share of movement; 0 = original)',
    '瞳の立体感: 目線で 光が 少し先へ進む（動いた量の割合）': 'Iris depth: the highlight leads slightly with gaze (share of movement)',
    '上を見たときの 光の控え（0 = そのまま・1 = 上目でも光が隠れない量）': 'Highlight when looking up (0 = unchanged; 1 = stays visible even looking up)',
    '演技・手の始まりの 戻り時間（秒。0 = すぐ戻る）': 'Return time when an act or hand gesture starts (sec; 0 = instant)',
    '手が 体と顔に ついていく（0 = 前と同じ = 画面に 貼りついたまま）': 'Hands follow the body and face (0 = original = fixed to the screen)',

    // Iris motion
    '瞳のぷるん': 'Iris jiggle',
    '瞳の中のふくらみ': 'Iris lens bulge',
    '瞳のうるみ': 'Watery shimmer',
    '視線のはずみ': 'Gaze bounce',
    '瞳のつぶれ（まばたきで まぶたに 押される。0 = 無し）': 'Iris squash (pressed by the lids when blinking; 0 = none)',
    '瞳の動き（ぷるん・うるみ）': 'Iris motion (jiggle, shimmer)',
    'まばたきのあと、瞳がぷるんと揺れます。「まばたきさせる」を押すと、すぐに見られます。0 にすると、その動きは無くなります。': 'After a blink the irises jiggle. Press "Blink now" to see it right away. Set a value to 0 to turn that motion off.',
    'まばたきさせる': 'Blink now',
    '瞳の動きを初期値に戻す': 'Reset iris motion',

    // Preferences: motion feel
    '動きの好み': 'Motion feel',
    'おちついた': 'Calm',
    'ふつう': 'Normal',
    '元気': 'Lively',
    '▶ ためしに動かす': '▶ Try it',
    '顔を左右に振って、うなずきます（揺れ方の違いを見るため。動かし方が「マウス」のとき）': 'Shakes the head and nods so you can see the sway (when Movement is set to Mouse)',
    '髪と飾りの揺れ': 'Hair and accessory sway',
    '体の動き（呼吸・ゆれ）': 'Body motion (breathing, sway)',
    "100% が、このキャラの初期の動きです。値を変えると、ためしに顔を振って見せます（揺れ方の違いは、動いたときに見えます）。": "100% is this character's default motion. Changing a value plays a quick head shake (the sway only shows while moving).",

    // Preferences: hair color
    '髪の色': 'Hair color',
    '色合い（もとの色から ずらす）': 'Hue (shift from the original)',
    'あざやかさ': 'Saturation',
    '明るさ': 'Brightness',
    'ハイライトも 一緒に 変える': 'Change highlights too',
    'もとの色': 'Original',
    '黒': 'Black',
    '茶': 'Brown',
    '金': 'Blonde',
    '銀': 'Silver',
    '赤': 'Red',
    'ピンク': 'Pink',
    '紫': 'Purple',
    '青': 'Blue',
    '水色': 'Light blue',
    '緑': 'Green',
    '好きな色を 選ぶ': 'Pick any color',
    '髪（と 眉）の色だけが 変わります。線の色は 変わりません。丸い色見本か、右端の 色えらびで 色を 決めて、スライダーで 整えます。': 'Only the hair (and brow) color changes; the line color stays. Pick a round swatch or the color picker on the right, then fine-tune with the sliders.',

    // Preferences: turn limits
    '向きの上限': 'Turn limits',
    '向きのボタンを押すと、その向きの上限いっぱいで顔が止まります。止めたまま、下の上限を動かして、崩れない所・好みの所に決めてください。': 'Press a direction button to hold the face at that limit. While it is held, move the limits below to where nothing breaks and it looks right to you.',
    '左上': '↖',
    '上': '↑',
    '右上': '↗',
    '左': '←',
    '正面': 'Front',
    '右': '→',
    '左下': '↙',
    '下': '↓',
    '右下': '↘',
    '止めるのをやめる': 'Stop holding',
    '向きを止める前の動かし方（マウスなど）へ戻します': 'Goes back to the movement mode used before (mouse etc.)',
    '顔の動き・髪の揺れを初期値に戻す（向きの上限も）': 'Reset face motion and hair sway (turn limits too)',

    // Preferences: vowels and mic
    '母音の口の大きさ': 'Vowel mouth size',
    '母音を押すと、その口の形で止まります。下のスライダーで、声を出したときの、いちばん大きく開いた形を決めてください。もう一度押すと、止めるのをやめます。': 'Press a vowel to hold that mouth shape, then set its widest open shape with the sliders below. Press it again to let go.',
    'あ': 'a',
    'い': 'i',
    'う': 'u',
    'え': 'e',
    'お': 'o',
    '開き（高さ）': 'Opening (height)',
    '幅': 'Width',
    '上下の位置': 'Vertical position',
    '開く向き（上へ）': 'Opening direction (upward)',
    '丸さ（すぼめ）': 'Roundness (pucker)',
    '上の線の反り': 'Upper line curve',
    '下のとがり': 'Lower point',
    '開き（倍率）': 'Opening (scale)',
    '幅（倍率）': 'Width (scale)',
    '母音の口の形（くわしく）': 'Vowel mouth shapes (detailed)',
    '「好みに合わせる」の「母音の口の大きさ」で母音を選ぶと、その母音の、残りの項目がここに出ます。': 'Pick a vowel under Preferences > Vowel mouth size and the rest of its settings show up here.',
    'マイクの口パク': 'Mic lip-sync',
    '口パクの大きさ': 'Lip-sync size',
    '小さい音を無視': 'Ignore quiet sounds',
    '声の高さ': 'Voice pitch',
    'マイクの感度': 'Mic sensitivity',
    '喋っても 口の開きが小さいときは 上げる（喋ったときに、上の棒が いっぱいまで 伸びるくらいが 目安）': 'Raise this if the mouth barely opens when you talk (aim for the bar above to reach full when you speak)',
    '口の形が声と合わないときは、「声を覚えさせる」を押して、案内のとおりに「あー」「いー」…と 1 つずつ、のばして言ってください。': 'If the mouth shapes don\'t match your voice, press "Learn my voice" and hold each vowel when asked: "aaa", "iii"…',
    'なし（一般的な値 ×「声の高さ」を使っています）': 'none (using typical values × Voice pitch)',
    'マイクを使えませんでした。ブラウザの、マイクの許可を確かめてください。': "Couldn't use the microphone. Check the browser's microphone permission.",
    '声を覚えさせる': 'Learn my voice',
    '「あ」から「お」まで、順に 1 秒ずつ、あなたの声を覚えます': 'Learns your voice for each vowel, "a" to "o", one second each',
    '1 つだけ覚え直す:': 'Redo one:',
    '忘れる': 'Forget',
    '口パクデモ': 'Lip-sync demo',
    'せりふの母音どおりに口を動かします（音は出ません）。もう一度押すと止まります': 'Moves the mouth to the vowels of a line of dialogue (no sound). Press again to stop',
    'あいうえお と言わせる': 'Say a-i-u-e-o',
    '「あ・い・う・え・お」を順に 2 回言わせます（音は出ません）': 'Says "a, i, u, e, o" twice in a row (no sound)',
    '好みを全部もとに戻す': 'Reset all preferences',
    '動きの好み・向きの上限・マイクの口パク・母音の口の大きさを、このキャラの初期値に戻します（覚えた声は、消しません）': "Resets motion feel, turn limits, mic lip-sync and vowel mouth sizes to this character's defaults (your learned voice is kept)",

    // For character makers
    '線の色': 'Line color',
    '口の中（上）': 'Inside of mouth (top)',
    '口の中（下）': 'Inside of mouth (bottom)',
    '舌の色': 'Tongue color',
    '歯の色': 'Teeth color',
    '口の色と線': 'Mouth colors and line',
    '線の太さ': 'Line width',
    '歯の見える幅': 'Visible teeth width',
    '口の色と線を初期値に戻す': 'Reset mouth colors and line',
    '大きさ': 'Size',
    '速さ': 'Speed',
    '止まりやすさ': 'Damping',
    '揺れ物を初期値に戻す': 'Reset swaying parts',
    '目の開き（1 = ふつう・1.2 = 見開く・0 = 閉じる）': 'Eye opening (1 = normal, 1.2 = wide, 0 = closed)',
    '目の大きさ（+0.3 で 1.3 倍）': 'Eye size (+0.3 = 1.3×)',
    '瞳の大きさ（−0.9 で 点・+ で 大きく）': 'Iris size (−0.9 = dot, + = bigger)',
    '視線 左右（− 画面左 / + 画面右。±2 で 白目の端）': 'Gaze left/right (− screen left / + screen right; ±2 = edge of the eye white)',
    '視線 上下（− 上 / + 下）': 'Gaze up/down (− up / + down)',
    '左右の瞳の間（+ 外へ開く / − 寄せる。寄り目・離れ目の直し）': 'Iris spacing (+ apart / − together; fixes cross- or wall-eyed looks)',
    '眉の角度（困り − / 怒り +）': 'Brow angle (worried − / angry +)',
    '喋るときの口を すぼめる（あ・え → お、い → う）': 'Round the mouth when talking (a, e → o; i → u)',
    '差し替えの口の 上下の位置（+ で下。画素）': 'Swap-in mouth height (+ = down; pixels)',
    '差し替えの口の 大きさ（+0.2 で 1.2 倍）': 'Swap-in mouth size (+0.2 = 1.2×)',
    '表情を作る・直す（目・瞳・眉の混ぜ方）': 'Make or fix expressions (eye, iris and brow mix)',
    '表情のボタンを 1 つ選んでから、スライダーを動かすと、その表情の 目・瞳・眉が すぐ変わります（「通常」は 変えられません）。決まったら「この表情の値を書き出す」で 出た文字を 貼ってください。ページを開き直すと、もとの値に戻ります。': 'Pick one expression button, then move the sliders: that expression\'s eyes, irises and brows change right away ("Neutral" can\'t be changed). When you\'re happy, paste the text from "Export this expression". Reloading the page restores the original values.',
    '演技の顔を 選ぶ:': 'Pick an act face:',
    'この表情の値を書き出す': 'Export this expression',
    '今の調整値を書き出す（初期値にする）': 'Export current settings (make them the defaults)',
    '今の調整値を書き出す': 'Export current settings',
    'コピーしました。': 'Copied.',
    '下の文字を選んでコピーしてください。': 'Select the text below and copy it.',
    '上の文字を選んでコピーしてください。': 'Select the text above and copy it.',
    'char.json の同じ名前の項目（tune・params・view・mouthVector・hat・physics_tune・mouthShapes・keyMouthShapes・eyeTune）と置き換えて、モデルを書き出し直すと初期値になります。params（目・視線・眉・瞳・ほほ・口の値）は、「手で動かす」で動かしているときは、そのスライダーの今の値、それ以外のときは、今の初期値です（顔の向き・体の左右・口の開きは 入りません）。view は、今の映す範囲です。「動きの好み」の % は、使う人の好みなので、入りません。':
      'Replace the items with the same names in char.json (tune, params, view, mouthVector, hat, physics_tune, mouthShapes, keyMouthShapes, eyeTune) with this, then re-export the model to make these the defaults. params (eye, gaze, brow, iris, cheek and mouth values) are the current slider values while you use Manual control, otherwise the current defaults (face direction, body left/right and mouth opening are not included). view is the current framing. The % values in Motion feel are personal preferences and are not included.',
    'OBS の「ブラウザ」ソースの URL に貼ってください。起動した黒い窓（サーバー）は、開いたままにします。調整を変えたら、もう一度コピーして貼り直します（マイクの声の覚えは、URL には入りません）。':
      'Paste it as the URL of an OBS "Browser" source. Keep the black window you started (the server) open. If you change settings, copy and paste it again (your learned mic voice is not part of the URL).',

    // Video for "Pop up + video"
    '動画の位置（ひょこっ＋動画）': 'Video position (Pop up + video)',
    '緑の背景を抜く': 'green background keyed out',
    '背景が透明': 'transparent background',
    '止めて 重ねて 見る（位置合わせ）': 'Freeze and overlay (for lining up)',
    '見るコマ（秒）': 'Frame to view (sec)',
    '左右（まん中）': 'Horizontal (center)',
    '上下（まん中）': 'Vertical (center)',
    '音の大きさ': 'Volume',
    '流して見る（演技を出す）': 'Play it (runs the act)',
    '初期値に戻す': 'Reset to default',
    '位置を書き出す': 'Export position',

    // Swaying parts in the bundled models (model.json physics labels)
    '髪飾りのリボン': 'Hair ribbon',
    '髪飾りの鎖としずく': 'Hair chain and drops',
    '胸のリボン': 'Chest ribbon',
    '胸のパールとしずく': 'Chest pearls and drops',
    'クラゲの傘': 'Jellyfish bell',
    '肉球のピアス（画面左）': 'Paw-pad earring (screen left)',
    '肉球のピアス（画面右）': 'Paw-pad earring (screen right)',
    'アホ毛': 'Cowlick',
    'ヘッドホン': 'Headphones',
    'ファスナーの引き手': 'Zipper pull',
    // chargen (st_build.py --ears flick)
    '耳（画面左）': 'Ear (screen left)',
    '耳（画面右）': 'Ear (screen right)',
    '腕（画面左）': 'Arm (screen left)',
    '腕（画面右）': 'Arm (screen right)',
    '前腕（画面左）': 'Forearm (screen left)',
    '前腕（画面右）': 'Forearm (screen right)',

    // remote.html
    'Keshin2D の合図': 'Keshin2D cues',
    'ボタンを押すと、ビューアの画面（URL に cue=1）が動きます。': 'Press a button to drive the viewer (pages opened with cue=1 in the URL).',
    '歌': 'Singing',
    'テンポ': 'Tempo',
    '合わせる': 'Set',
    '「拍をたたく」を 曲に合わせて 3〜4 回 押すと、テンポと 拍の頭が そろいます。': 'Press "Tap beat" 3–4 times along with the song to sync the tempo and the downbeat.',
    'マイクで歌う（入り／切り）': 'Sing with mic (on/off)',
    '拍をたたく': 'Tap beat',
    'ちびキャラに変身（もう一度で、もとに戻る）': 'Turn chibi (press again to change back)',
    'ストリームデッキ・AI の道具からは、': 'From a Stream Deck or AI tools you can send ',
    'のように送れます（番号は、ビューアの窓に出ている番号）。': 'and similar (the number is the port shown in the viewer\'s window).',
    '送りましたが、聞いている画面がありません（ビューアの画面の URL に cue=1 を付けて開いてください）': 'Sent, but no screen is listening (open the viewer with cue=1 in its URL)',
    'ビューアのサーバーに つながりません（start.bat で 開いていますか？）': "Can't reach the viewer's server (did you start it with start.bat?)",
  };

  // Attributes only: the direction buttons show arrows, but their tooltips spell the direction out
  const EN_ATTR = {
    '上': 'Up', '下': 'Down', '左': 'Left', '右': 'Right', '正面': 'Front',
    '上左': 'Up-left', '上右': 'Up-right', '下左': 'Down-left', '下右': 'Down-right',
  };

  const t = (s) => { const r = tr(s); return r === null ? s : r; };   // translate a piece, or keep it as it is
  const vowels = (s) => s.split(' ').map(t).join(' ');
  // ---- Text built from pieces (numbers, file names, names) ----
  const PATTERNS = [
    [/^手（読み込み中… (\d+) \/ (\d+)）$/, (_, a, b) => `Hands (loading… ${a} / ${b})`],
    [/^([▾▸]) 飾りごとに決める（(\d+) 個）$/, (_, a, b) => `${a} Per accessory (${b})`],
    [/^揺れ物（(\d+) 個）$/, (_, a) => `Swaying parts (${a})`],
    [/^▸ ほかの表情（(\d+)）$/, (_, a) => `▸ More expressions (${a})`],
    [/^キーの (\S+) でも 出せます$/, (_, a) => `Shortcut key: ${a}`],
    [/^数字キー (\S+) でも切り替え$/, (_, a) => `Shortcut key: ${a}`],
    [/^髪を (.+) に$/, (_, a) => `Hair: ${t(a)}`],
    [/^「(.)」を初期値に戻す$/, (_, a) => `Reset "${t(a)}" to default`],
    [/^「(.)」だけ、覚え直す$/, (_, a) => `Relearn "${t(a)}" only`],
    [/^覚えた声: (.+)$/, (_, a) => `Learned vowels: ${a in EN ? EN[a] : vowels(a)}`],
    [/^(聞き取れませんでした。もう一度、)?「(.)ー」と、のばして言ってください…(?:（(\d+) \/ (\d+)）)?$/,
      (_, again, v, i, n) => (again ? "Didn't catch that. Once more: say" : 'Say') + ` "${t(v)}…" and hold it` + (i ? ` (${i} / ${n})` : '')],
    [/^「(.)」が聞き取れませんでした。静かな所で、もう一度押してください。$/, (_, a) => `Couldn't hear "${t(a)}". Find a quiet spot and press again.`],
    [/^今の表情: (.+)$/, (_, a) => `Current expression: ${t(a)}`],
    [/^(コピーしました。|下の文字を選んでコピーしてください。|上の文字を選んでコピーしてください。)([\s\S]+)$/, (_, a, b) => `${t(a)} ${t(b)}`],
    [/^clips\/(.+)\/clips\.json の hyokov に 書くと、配信（OBS）でも この位置になります。$/,
      (_, a) => `Put this under "hyokov" in clips/${a}/clips.json and the stream (OBS) will use this position too.`],
    [/^動画: (.+?)（(緑の背景を抜く|背景が透明)）。読み込み中…$/, (_, a, b) => `Video: ${a} (${t(b)}). Loading…`],
    [/^動画: (.+?)（(?:([\d.]+) 秒|長さ不明)・(\d+×\d+)・(緑の背景を抜く|背景が透明)）$/,
      (_, a, sec, size, key) => `Video: ${a} (${sec ? sec + ' s' : 'length unknown'}, ${size}, ${t(key)})`],
    [/^動画を 読めませんでした: (.+)$/, (_, a) => `Couldn't load the video: ${a}`],
    [/^準備中…(.*)$/, (_, a) => `Getting ready…${a}`],
    [/^画像を読み込み中… (.+)$/, (_, a) => `Loading images… ${a}`],
    [/^画像を読み込めません: ([\s\S]*)$/, (_, a) => `Can't load an image: ${a}`],
    [/^カメラを開始できませんでした: ([\s\S]*)$/, (_, a) => `Couldn't start the camera: ${a}`],
    [/^マイクを開始できませんでした: ([\s\S]*)$/, (_, a) => `Couldn't start the microphone: ${a}`],
    [/^送れませんでした: ([\s\S]*)$/, (_, a) => `Couldn't send: ${a}`],
    [/^送りました: (.+)（届いた画面 (\d+)）$/, (_, a, n) => `Sent: ${a} (reached ${n} screen${n === '1' ? '' : 's'})`],
    [/^(.+)（チビ）$/, (_, a) => `${t(a)} (chibi)`],
  ];

  const missing = new Set();
  function tr(s, attr) {
    if (!JP.test(s)) return s;
    const m = /^(\s*)([\s\S]*?)(\s*)$/.exec(s);
    const core = m[2];
    let out = attr && core in EN_ATTR ? EN_ATTR[core] : EN[core];
    if (out === undefined) for (const [re, fn] of PATTERNS) { const r = re.exec(core); if (r) { out = fn(...r); break; } }
    if (out === undefined) { missing.add(core); return null; }
    return m[1] + out + m[3];
  }

  // ---- Applying it to the page ----
  const textDone = new WeakMap();   // text node → { ja, en }
  const attrDone = new WeakMap();   // element → { attr: { ja, en } }
  const skipped = (n) => { const el = n.nodeType === 1 ? n : n.parentElement; return !el || !!el.closest(SKIP); };
  function doText(n) {
    const r = textDone.get(n);
    if (r && n.data === r.en) return;
    const en = tr(n.data);
    if (en === null || en === n.data) return;
    textDone.set(n, { ja: n.data, en });
    n.data = en;
  }
  function doAttrs(el) {
    for (const a of ATTRS) {
      const v = el.getAttribute(a);
      if (!v || !JP.test(v)) continue;
      const en = tr(v, true);
      if (en === null) continue;
      let r = attrDone.get(el); if (!r) attrDone.set(el, (r = {}));
      r[a] = { ja: v, en };
      el.setAttribute(a, en);
    }
  }
  const walker = (root) => document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT,
    { acceptNode: (n) => (n.nodeType === 1 && n.matches(SKIP) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT) });
  function walk(root) {
    if (skipped(root)) return;
    if (root.nodeType === 3) { doText(root); return; }
    if (root.nodeType !== 1) return;
    doAttrs(root);
    const w = walker(root);
    for (let n = w.nextNode(); n; n = w.nextNode()) { if (n.nodeType === 3) doText(n); else doAttrs(n); }
  }
  function restore() {   // back to Japanese without reloading the page
    const w = document.createTreeWalker(document.documentElement, NodeFilter.SHOW_ELEMENT | NodeFilter.SHOW_TEXT);
    for (let n = w.currentNode; n; n = w.nextNode()) {
      if (n.nodeType === 3) { const r = textDone.get(n); if (r && n.data === r.en) n.data = r.ja; textDone.delete(n); continue; }
      const r = attrDone.get(n); if (!r) continue;
      for (const a in r) if (n.getAttribute(a) === r[a].en) n.setAttribute(a, r[a].ja);
      attrDone.delete(n);
    }
  }
  const mo = new MutationObserver((recs) => {
    for (const r of recs) {
      if (r.type === 'childList') { for (const n of r.addedNodes) walk(n); }
      else if (r.type === 'characterData') { if (!skipped(r.target)) doText(r.target); }
      else if (!skipped(r.target)) doAttrs(r.target);
    }
  });
  const OBSERVE = { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS };

  // ---- Which language ----
  const urlLang = (() => { try { const v = new URLSearchParams(location.search).get('lang'); return v === 'en' || v === 'ja' ? v : null; } catch (e) { return null; } })();
  let saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) { /* storage unavailable: Japanese */ }
  const browserLang = /^ja\b/i.test(navigator.language || '') ? 'ja' : 'en';
  let lang = urlLang || (saved === 'en' || saved === 'ja' ? saved : browserLang);

  function paintButtons() {
    for (const b of document.querySelectorAll('[data-lang-toggle]')) {
      b.textContent = lang === 'en' ? 'JA' : 'EN';   // short, so the model picker next to it keeps its room
      b.title = lang === 'en' ? '日本語に切り替える (Switch to Japanese)' : 'Switch to English（英語に切り替える）';
      b.lang = lang === 'en' ? 'ja' : 'en';
    }
  }
  function apply() {
    document.documentElement.lang = lang;
    if (lang === 'en') { walk(document.documentElement); mo.observe(document.documentElement, OBSERVE); }
    else { mo.disconnect(); restore(); }
    paintButtons();
  }
  function setLang(l, save) {
    l = l === 'en' ? 'en' : 'ja';
    if (save) { try { localStorage.setItem(KEY, l); } catch (e) { /* not saved, still switches */ } }
    if (l === lang) return;
    lang = l; apply();
  }
  if (lang === 'en') mo.observe(document.documentElement, OBSERVE);   // catch the page as it is parsed, before it is painted
  const start = () => {
    for (const b of document.querySelectorAll('[data-lang-toggle]')) b.addEventListener('click', () => setLang(lang === 'en' ? 'ja' : 'en', true));
    apply();
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
  // Another open tab (the viewer and remote.html share the setting) switched: follow it, unless this page was opened with ?lang=
  window.addEventListener('storage', (e) => { if (e.key === KEY && !urlLang) setLang(e.newValue, false); });

  window.__i18n = { get lang() { return lang; }, setLang, tr, missing };
})();
