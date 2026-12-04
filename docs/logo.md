<a name="sprite-gen-logo--typography-from-a-mood-image"></a>
# `sprite-gen logo` — 来自情绪图像的排版

> 拥有：`sprite-gen logo`：由模型中的模型绘制的标题徽标、字标或标题字体 然后将其作为透明的PNG——三个步骤，文件和报告，文本检查及其拒绝，关键选择，徽标哑光及其已知的限制·索引： [docs/README.md](README.md)

自己要求的字体作为一种字体而回归。 向
询问它所属的图片内部——游戏的标题屏幕、海报——该模型将其绘制为该世界的一部分
：其字体、材料和光线来自场景。 所以一个logo
分三个步骤制作：

1. **MOOD**：标题屏幕（16:9）或海报 (2:3) 在简报的风格中，标题为
   。 文本检查将其读回（再次读取误读）； 标题
   在购买下一张图片之前，该模型掉落或拼错了。
   check 还返回标题，`--chroma-key auto` 选取密钥
   ([whichwhich) key](#which-key)）； 在购买字体之前，在其颜色中包含两个键的色调的标题在那里被拒绝
   。
2. **lettering**：作为图像编辑的参考图片编辑的图片编辑，要求
   仅其字体，相同的字母， 材料、颜色、轮廓、发光和
   效果，在平坦的色键上。
3. **MATTE**: 由徽标哑光移除的钥匙（保留了柔和的光泽和部分阿尔法，没有键
   色调），修剪到 带有 2 px 边距的刻字。 在其
   字母内的一个标志，超出它自己的光芒范围，在这里被拒绝，在它的文本被读取
   之前（[SEE-THROW） 字母](#see-through-inside-the-letters))。 徽标的文本是
   在普通背景下再次阅读； 与所要求的文本不同的信件被拒绝。

此路径中没有绘制字体。 一个无法完成的步骤失败并说明了为什么； 它是
永远不会被渲染文本或其他提供商替换。

```bash
sprite-gen logo --provider codex --text "STARFALL" --style "painted fantasy" --out-dir logo/
sprite-gen logo --provider codex --text "Iron Lantern" --subtitle "Chapter One" --style "16-bit pixel art" --out-dir logo/
sprite-gen logo --provider codex --text "별빛 기사" --language Korean --style "painted fantasy" --out-dir logo/
sprite-gen logo --provider codex --text "STARFALL" --mood title-screen.png --out-dir logo/   # start from a picture you have
sprite-gen logo --provider codex --text "STARFALL" --lettering logo/lettering.png --out-dir logo/  # cut again, nothing generated
```

| 选项 | 含义 |
|---|---|
| `--text` | 徽标拼写的标题； 空前被拒绝 |
| `--subtitle` | 一个可选的短行，字母较小的标题并检查 用它|
| `--style`, `--scene` | 风格的词语和心情图片 除标题 |
| `--composition` | `title-screen`（16:9，默认）或 `poster`（2:3）； `--aspect-ratio` 覆盖比率（法典忽略比率：提示说它） |
| `--language` | 字样在 (`Korean`, `Japanese`, …) |
| `--mood PATH` | 从已有标题的图片开始（您有一个标题屏幕，您选择的候选人）：步骤1未生成，其文本仍在读取 |
| `--lettering PATH` | 键上已有的刻字图像再次被切割（在发生哑光更改后，或为 在别处绘制的字母）：没有生成任何东西； 徽标的文字仍为|
| `--chroma-key` | `auto` （默认），`magenta` 或 `green` — [BELOW](#which-key) |
| `--provider`, `--model`, `--quality`, `--resolution` | 作为 `gen`，对于两个图像（[GEN](gen.md)）； 提供商还在自己的读取模型上读取两个文本检查([BOLOW](#the-text-check)) |
| `--out-dir`，`--report` | 文件去哪里； 报告默认为 `<out-dir>/logo.report.json` |

## Files

| 文件 | 什么是 |
|---|---|
| `mood.png` | 第1步：其中有标题的图片（或`--mood`的副本） |
| `lettering.png` | 第2步：在模型上单独刻字，当模型绘制时，|
| `logo.png` | 第 3 步：透明徽标，修剪； 仅在其文本按要求（或无法检查，以下）读取时编写 |
| `logo.rejected.png` | 切割 一个文字没有按要求阅读，或者是在字母中的透明的徽标，保留一旁看 |
| `logo.preview.png` | 黑暗和浅色背景上的徽标并排：光晕或硬边将显示 |
| `logo.report.json` | 报告 |

运行会先移除输出目录中此前生成的 `lettering.png` 和 `logo*.png`，确保生成产物属于本次任务。若 `--lettering` 指向该目录自身的 `lettering.png`，则保留这张输入图并再次抠取。 `--mood` 也可以指向同目录的 `mood.png`。其他可能被运行删除或改写的文件，以及报告文件，若被指定为输入，程序会在处理前拒绝
([run-contract.md §2-b-3](run-contract.md#2-b-3-a-run-never-writes-over-moves-or-deletes-its-inputs)).
运行的工作文件夹是它自己的新文件 (`.logo-work.<pid>-<random>`)；
`.logo-work` 文件夹已经有从未触摸过。

<a name="the-report"></a>
## 报告

`kind: sprite-gen-logo-report`，带`status`：`ok`； `unverified`（徽标已制作，但
无法检查其文本）； `refused`（带`refused_at`：`mood-check`、`key`、`matte`
或 `logo-check`和`reason`）； `failed`（一个步骤失败：提供者拒绝，超时）。
Then:

- `steps.mood`（`source`：`generated`，`given`或`none`；提示发送）， `steps.key`
  （`key`、`source`、`region`和两个键的`scores`： [ key](#which-key)，
  `steps.lettering`（提示，参考，`raw_alpha`）， `steps.matte`（哑光的自己的
  编号，下面）和 `steps.trim`（字体图像中的 `bbox`，大小， `pad_px`);
- `logo`：`size`，`alpha`（`opaque_pct`，`partial_pct`， `empty_pct` 修剪徽标和
  `visible_opaque_share`), `key_hue_left` （颜色仍然带有
  键的色调的可见像素; 0 是目标）和 `see_through_inside` (`px`, `pct_of_visible`,
  `glow_reach_px`, `max_pct` and `wide`:
  [透视 字母](#see-through-inside-the-letters))；
- `text_check.mood` 和 `text_check.logo`（下）；
- `calls`：按顺序排序 — `mood`、`mood-check`、`lettering`、`logo-check`、A Check 的
  每次读取一次调用一次，使用 `reading` (1, 2) 和 `effort` 读取
  （`null` 其中提供者命名为无） — 与其提供商 Model、`auth_source`、
  `transport`、`elapsed_seconds` 图像，以及 `route`：
  `subscription`（AcodeX chatgpt登录，grok登录）或`per-call`（codex api-key登录，
  `XAI_API_KEY`, `OPENAI_API_KEY`; 每个在请求离开之前都说在 stderr 上，因为 sprite-gen 中的每个
  计量调用是）；
- `warnings`.

<a name="the-text-check"></a>
## 文本检查

绘制图像的提供者通过相同的视觉调用读取它们 面向
检查使用（`inspect_image`；代码 `exec` 只读和临时，或同一凭证上的 XAI 或 OpenAI
响应 API）。 它被要求以拼写方式返回文本行，
而不被告知他们应该说什么。 两张支票比较一规则
（`logo.normalize`），文本拼写的内容：

- **KEPT** — 每个字母和数字，以及写在一个上的每一个标记：一个口音，一个元音
  ，一个 virama，a nukta，一个音标，一个有声的标记。 `किला` 读作 `कला`（元音符号
  `ि` 不匹配），`Café` `CAFE`。 口音也算在首都
  上：对于没有口音的大写字母（就像希腊首都所做的那样），给
  赋予标题。 Hangul 是通过其音节比较的，因此写成 Jamo 的 `별` 是 `별`；
- ** 折叠式 AWE** — 案例、兼容性表单（全宽字母、连字、`Ⅳ` 和
  `IV`），字符作为无（连接器，变体选择器），封闭标记（A
  键帽），以及空格、标点符号和符号，上面写着任何标记。 所以`英雄的
  quest` matches `hero的任务！` and `i o n` matches `ion`。

字幕可以在标题之前或之后阅读。 判决是：

|判定|在心情图像|上的标志 |
|---|---|---|
| `match` | 继续刻字 | 发布 `logo.png`， `status: ok` |
| `mismatch`, `no-text` | 拒绝：字体不买 | 拒绝：切割保持为 `logo.rejected.png` |
| `unverified` （调用失败，或者它的答案不是 JSON 要求的） | 一个警告； Go on | `logo.png` 与 `status: unverified` 一起发布并警告：查看预览 |

一个读取风格化的模型 字母可能会误读，同一张图片读两次可以
回来两种方式。 所以读书会拒绝（`mismatch`, `no-text`) 读取一次
更多，达到 `logo.MAX_READS` (2) 读数：一个表示文本通过的读数，并且 只有当
每次读数不同时，图像才被拒绝。 这两项检查都由这一规则决定
(`logo.read_text`)。 不会再询问失败的呼叫：之前没有读取任何内容
检查是 `unverified`，并且在它出现之前进行了误读。 报告中的每一次检查都保留了
判定读数的判决和 `read`、`max_reads` 和 `readings`：每次读数
订单及其编号、判决和所读内容（或为什么不能）。 一个拒绝将
命名为每次读数，这样一个人就可以判断，`--mood`或`--lettering`从已经制作的
文件中重新开始。

如果读者写了一个未绘制的
笔画，第二次阅读只能传递字母错误的图片：永远不会告诉文本应该说什么。 在
合成像素标题绘制的一笔短
输出），下面的法典阅读器在 10 个 10 个读数中读到该音节，而不是
KU，所以无论是一读还是一对二（5）的支票都无法通过。

上测量的文本检查在 `gpt-6-sol` 上读取的文本检查 `high` 推理工作，在每次调用
上命名 `config.toml`（`facing_vision.CODEX_READ_MODEL` 和
`CODEX_READ_EFFORT`）。 检查是一个门，并且它的判决不应该随它运行的机器
改变：向左到每个登录的配置，可以在每个机器上读取相同的图片
和努力，并且报告不能说 哪个。 这些是上面测量的模型和
的努力。 该报告命名了每个
读数的模型和努力。 `--model` 仅命名图像的模型（在 Codex，绘图的驱动程序上，
[GEN](gen.md#the-codex-driver-model)）； 面对的支票读取相同的模型和努力。
XAI 和 OpenAI 检查在他们自己的固定模型上读取，就像面对的检查一样。

<a name="which-key"></a>
## 哪个键

字体保持情绪图像的颜色，哑光需要一个键 no 字母是
的。 刻字图像是在平坦的色键上绘制的，洋红色或绿色，在键的自身色调中的字母颜色
是，按其像素，与键的混合：哑光将其透明地切割（一个
薄荷面料补丁在绿色钥匙上的一封信中出现了一个苍白的半透明补丁）。
情绪检查也返回标题中的框，`--chroma-key auto`（默认）
测量它（`logo_matte.choose_key`，整个图像没有框回来）
在每个键的色调中共享像素。 “按键色调”是 `logo_matte.key_hued`：用于洋红色
MIN(R, B) - G，用于绿色 g - max(r, b)，16 级以上，或浅色调的浅色
主要是关键。

色调为 5% 或更多盒子的键 (`logo_matte.CLASH_HUED_PCT`) 是
标题的颜色之一，未被选择。 当样式或场景 (`--style`, `--scene`) 命名为
颜色在键的色调中，盒子的 1% (`logo_matte.NAMED_CLASH_HUED_PCT`) 已经足够
。 字是 `logo.KEY_COLOUR_WORDS`：绿色、薄荷、石灰、翡翠、翡翠和
黄绿色； 洋红色、紫红色、粉红色、紫色、紫色、李子和兰花。
复数或 -ish 或 -y 结尾计数（“粉红色”）。 Teal、Cyan 和 Lavender 不在
列表中：它们通常的值都不在键的色调中。 一个词永远不会排除一个关键：
盒子也保存风景，所以像素决定，一个词只会降低他们需要的份额。

键之间的按键，按键的色调（洋红色上的粉红色字母）对
进行硬性计算，以及其他所有颜色与键的混合保持多长时间
键的色调，即这种颜色的光泽能保持其淡入淡出的时间
([The Known 限制](#known-limit))。 青色或黄色的光芒将绿色的色调保持在 85% 左右
覆盖范围，洋红色保持在大约一半； 另一种方式的橙色； 白色或奶油色发光
保留。 洋红色赢得平局。

当两个键都是标题的颜色时，没有第三个键：徽标哑光和键
提示仅知道洋红色和绿色。 运行在关键步骤被拒绝（`status: refused`、
`refused_at: key`) 购买刻字图像之前。 该消息给出了每个键的共享
和简报的字样，并说：重新设计标题，没有两种色调中的一种，或
命名为 `--chroma-key` 丢失的键； `--mood <mood.png>` 跳过
下一次运行的情绪图像。

像以前一样保留显式 `--chroma-key magenta` 或 `green`； 当该键是
标题的颜色之一时，一个警告是这样说的：它的色调中的字母是透明的。 使用
`--lettering`，`auto` 读取图像边框上的密钥，并且没有进行颜色检查
。 当您更好地了解字母时，自己命名钥匙。

`steps.key` 记录 `key` (`null` 拒绝时), `source` (`auto`, `explicit`，或`border`
用于`--lettering`，`region`（`lettering-box`或 `image`），以及`scores`下的每个密钥：
`hued_pct`，`hold`，`score`， `named`（该键的色调中的简报的话）、`clash_at_pct`
（5 或 1）和 `clashes`。

<a name="the-logo-matte"></a>
## 标志哑光

`sprite_gen.frames.logo_matte`。 `cutout` 和 `extract` 背后的精灵哑光在短色度距离内倾斜
覆盖范围，适合精灵的单像素边缘：在白色
Glow 它是不透明的白色，保持粉红色的发光和键（一个光环），并切割
的最后五分之一变为无（硬边）。 徽标哑光将每个
像素解释为 `alpha × colour + (1 − alpha) × background`，并使用密钥的
写入颜色：

- **BACKGROUND** 是绘制的关键，一个二次曲面拟合到按键的像素，
  让小插图保持背景； 它的噪音在那里测量。 边界带必须在
  最少半键，否则图像被拒绝 (`the lettering image's border is not the … key`)；
- 一个像素远离色键和没有键色调的是刻字自己的
  材质：不透明，绘制 — 除了与颜色混合的键与颜色的混合
  就在它里面，这是一个字母的抗锯齿边缘；
- 每隔一个像素都是一个混合体。 在一个字母旁边，一个位于密钥
  到字母自己的颜色之一（在字母与键相接的地方学习）——字母的
  抗锯齿边缘——通过投影进行覆盖，以字母的颜色进行覆盖； 任何其他
  混合——一种发光——具有任何颜色所能拥有的最少的覆盖范围，这对于
  明亮、饱和的颜色发出的光泽来说是完全正确的，并且永远不会在颜色中留下密钥的色调；
- 发光的最后一个迹线，在一个像素的噪声下，是根据其微弱的
  邻居的平均值测量的，因此它消失而不是以边缘结束；
- 在 3/255 下的覆盖范围、孤立的微弱点和图片的外部
  4 像素的微弱覆盖（生成的图片的边缘通常带有几个级别的接缝） 关键）是
  清除，透明像素不带颜色。

`steps.matte` 报告背景（`mean`、`spread`、`sigma`、`border_key_pct`）和
像素数：`solid_px`，`edge_px`（调色板的学习位置），`blend_px`（由
解释 颜色），`unmix_px`（发光），`faint_px`，`partial_px`，`specks_cleared_px`，
`frame_seam_cleared_px`， `palette_size`。 带有自己的
透明背景的刻字图像（有时用 alpha 回答编辑）保留在 alpha
(`method: native-alpha`) 上； 被绘制为透明棋盘的钥匙被拒绝。

<a name="see-through-inside-the-letters"></a>
### 字母内透视

键的色调中的字母颜色被切割为与键的混合，并在字母内透出透明
，其中没有光线到达； 在
柜台的字母和水池旁边的光芒逐渐消失，直到它到达它们旁边。 在哑光和装饰之后，
`logo_matte.see_through_inside` 测量该差异上的徽标：透明像素
（255 的覆盖率低于 240，覆盖范围， `INSIDE_ALPHA8`）由不透明的字体围起来（除了不透明的像素外，没有
），并且远离不透明的
字体 比标志自己的光芒到达它旁边。 出路从修剪徽标边缘上的
透明像素开始，贯穿透明像素和
透视像素； 2 px 或较窄的透明间隙不算作一种方式，任何宽度的
透明间隙都不重要。 只有连接到图像边缘的东西是外部，
却狭窄：一个连接到外部的孔，即使是通过一个像素，也在外面。 一个
透明的孔被字母围住是没有出路的：一个O的计数器，或者一个字母颜色
一直切到无，比如在一个画中画出的键的正方形
透视补丁； 因此，在这样的孔周围的透明补丁仍被计入
内部。 透明像素永远不计数，只有透视：一个字母的计数器，
透明并被字母围起来，没有添加任何东西，所以没有发光的大空心字母
给出 0. 同样的出路 决定这两件事：里面有哪些透视像素，以及
Glow 的范围。 Glow's Reach (`glow_reach_px`) 是
透视像素的第 99 个百分位，这些像素与不透明的字体有一条出路，可以到达图片的边缘，
和至少 2 px（字母的抗锯齿边缘）； 唯一出路将
为字母内的孔的透明像素不计入触及范围。

当该份额为 1% (`INSIDE_MAX_PCT`) 的可见字体或更多，徽标是
在哑光步骤拒绝（`refused_at: matte`) 在阅读其文本之前； 没有徽标文本检查
调用。 `logo.rejected.png`和`logo.preview.png`是
书面。 该消息命名共享和密钥，并说：在
另一个键（`--chroma-key <the other key>`, 与 `--mood <mood.png>` 有心情的时候
图像），或在没有该颜色的情况下重新设计标题。 没有选择接受它； 那个
被拒绝的切割是可以查看的。 仅拒绝由徽标哑光 (`steps.matte.method:
logo-unmix`) 制作的剪辑； 测量和报告带有自己的 Alpha
(`native-alpha`) 的刻字图像并报告，而不是拒绝。

`logo.see_through_inside` reports `px`, `pct_of_visible`, `glow_reach_px`, `max_pct` (1.0)
和 `wide`（拒绝时为真）。

在测试中，拼凑字母（方形粉红色、黄油黄色、薄荷色和天蓝色补丁在
李子轮廓中，一个带计数器的字母）在绿色上切割成透明，
和 9.5 百分比可见的字体在内部找到； 相同的字母在
洋红色中没有颜色，在洋红色上，给出 0%。 白色的光芒，深色轮廓的金色字母，带有青色
发光，绿色和洋红色的 O 柜台上汇集了青色光芒，绿色上的橙色光芒，
和像素字母，没有光泽 每个 0%。 绿色的海军字母块，平坦的
颜色，上面挂着薄荷补丁，有薄荷的透明和 17.1 的百分比
可见的字体内部发现； 在
补丁的中间，按键颜色的 9x9 方格，切成无，16.9 %； 有四个这样的正方形，其中两个粘在补丁的
墙壁， 16.6 百分比。 发光的范围在所有三个中保持 2 像素（没有发光）。 跑过，匆匆处理
`sprite-gen logo` 以 `--lettering`, 一格的字母被拒绝 `matte`
的文本被读取之前，一方正方的字母被拒绝 没有是。 薄荷补丁填写了字母，但
用于 4 px 轮廓和一个粘在字母边缘的孔，字母的一个像素在孔和字母周围的钥匙之间留下
，孔被密封和 88.6 可见
字样的百分比位于内部； 当一个像素是键的颜色时，该孔连接到
外部，补丁有一条出路，却找不到任何东西。 Big Hollow O 和
字母，其计数器是透明的，并被字母围起来，没有任何
发光（0 px）。 在中间保持透明的柜台上汇聚一道光辉，洋红色上的白色
发光提供 0 % 的深色金色字母，绿色 0 % 的青色光芒，以及
橙色发光 绿色 0.02 %； 在
most 0.04 %.

<a name="known-limit"></a>
### 已知极限

发光的密集部分，超过其与键的混合仍然显示
密钥的色调，无法从该混合颜色的字母中通过其像素分辨出来，并保留
不透明：在洋红色的柜台上汇聚一盏青色的光芒（过去大约一半覆盖），或
环绕一个小金色闪光的白色核心（过去大约三个） 宿舍：在浅色背景下的
微弱的橄榄铸造）。 在其色调的密钥上共享更多的它保持
它的褪色（`tests/frames/test_logo_matte.py`两边）：这就是
`--chroma-key auto`的重量，字母' 自己的颜色更重要，因为密钥色调中的
字母出现透明。 当 `logo.preview.png` 显示这样的环
在光致密集的地方，通过生成它在另一个键的术语上剪下相同的字母
再次与 `--chroma-key` （或接受戒指：在全尺寸时，它位于发光的内部
最亮部分内）。

透视检查有其自身的限制。 字母颜色一路切到无
到处留下看起来像计数器的孔，并且不计数透明像素，因此找不到
； 将这样的钥匙远离字母是关键选择的工作。 发现一个圆形的
补丁围绕这样的洞。 在不透明的
字母范围内的透明度是发光的，因此在发光的标题中，一个比
更窄的关键色斑块更窄，但没有找到。 一条通往图片边缘的透明补丁是
不在里面：一个字母的外边缘没有轮廓，或者一个孔
连接到外部，即使是一个像素。

## Cost

四到六个调用提供者的标志，名为：两张图像和两个文本检查，每个读数
一次，或者在第一次读取时会拒绝两次。 在订阅（Codex chatgpt 登录，
grok 登录）上，没有每次通话收费； `calls[].route` 说明每条路由在哪条路线上运行。
`--mood` 保存第一张图像，`--lettering` 两者。 拒绝关键步骤的情绪
图像（除非使用 `--mood` 给出）及其文本检查； 字体不买。 哑光步骤中的
拒绝会花费两张图像，并且没有徽标文本检查。 除了检查的
二读之外，没有任何东西单独发送：不会再次询问失败的呼叫，并且
拒绝了，运行结束。

<a name="related"></a>
## 相关文档

- [GEN](gen.md) — 图像调用、提供者及其凭据
- [sheet-Slicing](sheet-slicing.md) — `cutout`，精灵的均匀背景切割
- [CURATION](curation.md) — 可在候选标志之间进行选择 (`unpack-atlas --pngs-dir`)
