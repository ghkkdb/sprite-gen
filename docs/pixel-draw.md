<a name="sprite-gen-pixel-draw--claude-opus-draws-pixel-art-as-a-pixel-grid"></a>
# `sprite-gen pixel-draw` — 克劳德作品将像素艺术绘制为像素网格

> **Experimental.** 动词，它的标志和报告可能在版本之间发生变化，模型绘制的质量
> 因运行而异：期望手动比较候选、重新绘制或修饰 `grid.txt`。 下面的数字来自
> 的一小部分测量运行，而不是基准。

> 拥有：`sprite-gen pixel-draw`：输入，精灵或图标的安全区域，绘制的样式，一组四帧以上一次绘制四帧，运行文件夹和 `report.json`，一个调用的凭据，Gates G1-G8 和他们从精灵生成的东西，行修复，一重绘，候选人之间的选择，消息批次和`--resume`，重新渲染 一个编辑的`grid.txt` ·索引：[docs/README.md](README.md)

模型不画图像 然后缩小到网格。 它编写网格本身：一个按键的
调色板，每帧每行的一行键。 代码检查每一个答案，要求
一次又一次破碎的行，渲染帧，并且在通过的候选中，有一个
视觉呼叫选择。 `grid.txt`——调色板和行——是跑步的真相； 每个PNG都是
派生而来，可以再次派生。

将其用于小资产：物品图标、道具、怪物、角色、四个面向
方向、草稿行走周期、草地或水砖——或高达 64 的手绘动作 帧
([下面](#more-than-four-frames))。 它是在 `claude-opus-5-5` 上
2026-10-12（250幅16-48像素的12个受试者的图纸，由视觉模型判断为针对其
用 GPT 图像制作的主题 按精灵生成的功能缩小了：

- 32 像素及以下的单一资产可发货，并以 16 像素和 16 像素击败缩小的 GPT 图像和
  on 字符，其中一像素细节（眼睛、皮带、闪光）从
  开始而不是平均离开；
- 48 像素（8 个可发货）但是测量的边缘； 过去 48 像素，绘画
  样式，或用户提供的图片中的字符，使用 [`gen`](gen.md) 和
  [pixel-unfake](pixel-unfake.md) 代替；
- 步行循环使身体保持一致，但腿几乎没有改变两个接触式
  框架之间的侧面：它是修饰的草稿，并且跑步是这样说的（G6 警告）。 一个实循环属于
  [video → 回路管道 ](video-pipeline.md)；
- 每次保留固定调色板 (`pico8`)，材料渲染的成本明显；
- 一个答案有时会花费每个令牌的思考，却没有写出任何东西：密集的小图案瓷砖
  （鹅卵石）在 2026-10-12 的努力 xhigh 和一套四 48 px 帧在努力，所有
  64,000 代币，在 2026-10-14 — 运行将其再次拉低一倍。

它在您的 **claude 订阅 first** 上运行，如 `codex` 和 `grok` `claude` 二进制
（克劳德代码）与订阅一起登录，每个通话都通过它并且每个
调用都不花费任何费用——它与计划的使用限制相符。 只有在没有订阅登录的情况下，它才会在
`ANTHROPIC_API_KEY` 上运行，其中 **every 呼叫按 call** 计费； 在
第一个请求离开之前，运行在 stderr 上是这样说的，而 `report.json` 将其成本相加。 请参阅 [ 哪个凭据运行
on](#which-credential-a-call-runs-on).

## Quick Start

```bash
claude   # once: sign in with /login (a Pro, Max, Team or Enterprise plan); or
export ANTHROPIC_API_KEY=<your Claude Console key>   # per-call billing, used only without a login

# one sprite, 32x32, two candidates, the vision pick
sprite-gen pixel-draw --out-dir runs/slime \
  --subject "A green slime monster: a glossy jelly blob with two black eyes and a white highlight, front view."

# an inventory icon at 16 px, PICO-8 colours only
sprite-gen pixel-draw --out-dir runs/potion --kind icon --size 16 --palette pico8 \
  --subject "An inventory icon of a red health potion: a round glass flask with a cork stopper."

# four directions in one call (say what each frame is in the subject)
sprite-gen pixel-draw --out-dir runs/knight-4dir --frames down,up,left,right \
  --subject "A small RPG knight, standing idle: down = facing the viewer, up = back turned, left and right = profiles."

# a walk cycle draft
sprite-gen pixel-draw --out-dir runs/knight-walk --frames walk1,walk2,walk3,walk4 --walk-cycle \
  --subject "A small RPG knight, side view facing right, walking."

# a repeating tile, twenty of them at half price: --batch
sprite-gen pixel-draw --out-dir runs/grass --kind tile --batch \
  --subject "A top-down grass ground tile: short green grass with a few lighter blades and small darker tufts."

# one motion of twelve frames, four a call, in a style of its own, at ten frames a second
sprite-gen pixel-draw --out-dir runs/twirl --spec twirl.json --duration-ms 100
```

`twirl.json` — 一个框架是一个名称，或一个名称和该框架显示的内容：

```json
{
  "subject": "A small swordsman, side view facing right.",
  "size": 48,
  "motion": "he spins the sword once around his hand and catches it",
  "style": "no outline: selective outlining only where a shape meets its own colour, shadows hue-shifted toward blue",
  "frames": [
    {"name": "s01", "pose": "standing, the sword held low"},
    {"name": "s02", "pose": "the wrist turns, the blade rising"},
    "s03", "s04", "s05", "s06", "s07", "s08", "s09", "s10", "s11",
    {"name": "s12", "pose": "the sword caught, back where it started"}
  ]
}
```

成功 报告打印在 STDOUT 上并写入 `<out-dir>/report.json`； 选取的
候选文件位于运行文件夹的顶部。

<a name="inputs"></a>
## 输入

| 标志 | 值（默认值） | 它的作用 |
|---|---|---|
| `--subject TEXT` | 字 | 画什么。 对于几帧，说出每一帧的内容（框架名称列出了模型，它们的含义来自您的单词）。 |
| `--spec FILE` | json对象 | `subject`, `size`, `kind`, `frames`, `walk_cycle`, `palette`, `style`, `motion`, `duration_ms` 而不是旗帜； 一种 `frames` 进入可能是 `{"name": ..., "pose": ...}`，将该姿势放在框架自己的提示行上。 文件中给出的密钥和作为标志的键都需要旗帜，在一行说（[运行合同](run-contract.md#1-pipeline-stages)). |
| `--size N` | 8–48 (32) | 帆布侧像素； 每帧是 n×n，一个精灵或图标的身体大小与 [safe Area](#the-safe-area) 大小（26×26 at 32）。 最好在 32 或更少时测量。 |
| `--kind` | `sprite`， `icon`, `tile` (`sprite`) | 精灵和图标有透明的背景和身体周围的边缘（除非 `--style` 另有说明，暗轮廓）； 瓷砖填充每个像素并无缝重复。 |
| `--frames a,b,…` | 1–64 名称（一帧 `--kind`) | 最多画四张 **IN 一调用**，所以他们共享一调色板和一种设计； 一次抽出更多（[BOLOW](#more-than-four-frames)）。 名称是字母、数字、`_` 和 `-`。 |
| `--walk-cycle` | 标志 | 四帧接触、传递、 接触，通过：提示是这样，G6 将它们作为一项动作并检查腿部的侧面。 |
| `--motion TEXT` | 字 | 按顺序排列的帧是一种运动 — 提示中用你的话说， 和 G6 仅在地面行中失败一帧：报告了随姿势和保持帧变化的高度 ([GATES](#gates))。 不是为了效果，它的框架已经是一生了。 |
| `--style TEXT` | 字（种类自己） | 取入，代替类的风格句子（[BELOW](#the-style)）。 挑选法官反对相同的词。 |
| `--duration-ms N` | 至少10 (150) | `anim.gif` 的帧（以及效果的 `delay_ms`），以毫秒为单位； GIF 保持百分之一秒。 |
| `--palette` | `free[:N]` (`free:16`)、`pico8`、`#RRGGBB,…` 或文件 | 自由调色板最多允许 n 个颜色； 一个固定的只允许它的颜色。 文件是 JSON（列表，或 `{"colors": [...]}`）或每行一种颜色（`RRGGBB` 或 `#RRGGBB`，`;` 注释 — Lospec 的 `.hex`）。 |
| `--candidates K` | 1–6 (2) | 为请求绘制的答案，每个都是自己的； 一选（G7）。 |
| `--effort` | `medium`， `high`、`xhigh` (`high`) | 每幅图的思维力。 |
| `--format` | `chargrid`, `json` (`chargrid`) | 模型如何编写网格。 无论哪种方式，`grid.txt` 都是一个字符网格。 |
| `--batch` | 标志 | 半价报文批次抽取并等待 对于批次（下）。 批量仅存在于 API 上，因此即使在订阅时，整个运行也使用 `ANTHROPIC_API_KEY`。 |
| `--batch-wait S` | 秒 (3600) | 运行结束前等待一批多长时间未完成； `--resume` 稍后收集它。 `0` 提交和返回。 仅在其内等待结束时才会再次询问被拒绝状态或读取结果。 |
| `--max-tokens N` | 1024–128000 (32000 1 框架，64000 更多）| 输出上限的每幅图，思维包括。 |
| `--pick` | `vision`, `human` (`vision`) | 在通过的候选人中挑选。 |
| `--out-dir DIR` | 一个新的或空的文件夹 | 运行文件夹。 |
| `--resume` | 标志 | 继续运行 `--out-dir` 来自其 `request.json`（下）。 |
| `--grid FILE` | A `grid.txt` | 检查并渲染编辑过的网格； 没有模型调用（下）。 |

<a name="what-a-run-does"></a>
## 对每个候选者进行什么运行

独立（并行或一批）：

1. **DRAW** AT `--effort` ，并根据输入：主题、画布、框架
   （以及行走周期或运动， 以及每帧显示的内容），调色板规则，种类的
   背景，[ 安全区域 A](#the-safe-area) 和 [STYLE](#the-style)，以及确切的输出格式。 一台
   多于四帧的集合一次抽出四帧，一个接一个又一次地调用
   （[below](#more-than-four-frames)）； 步骤 2 和 3 是每个 Call 自己的。
2. **g1 parse.** 答案是严格的 （[below](#gates)）。 一排一键太长或太短，
   不在调色板中的键，最后缺少行 - 这些行将返回到
   上的模型，每行都有上方和下方的行和列标尺，它回答
   `ROW <frame> <n>: <row>` 对拼接的线（努力中等，大约 $0.01 和 6 秒
   ）。 最多两轮。
3. **redraw, ** 在修理后仍然坏了一个答案，或超出行的问题（没有块，
   一个破损的调色板，a 帧丢失，太多行），以同样的努力再次绘制。 一个答案
   花费了所有 `--max-tokens` 的想法，没有再写 **one 努力 lower**
   (xhigh → 高→中→低）。 最多抽出两次电话； 仍然失败的呼叫结束其
   candidate.
4. **G2–G6 和 G8** 在绘制所有帧的像素上。 G2、G3 和 G6 不及格； G4、G5、步行检查和 G8
   （经过物理帽的框架，脚离地板排）警告； G8 还在信息行中记录了一个经过安全
   区域的框架，该区域没有任何要求。 G3、G4、G5和G8是判断
   Sprite-gen已经在别处做出的，要求而不是复制 （[below](#what-it-takes-from-sprite-gen)）。
5. **g7 pick.** 两个或多个候选通过的，一个愿景调用（`claude-opus-5-5`，努力
   低， 结构化输出）在一张纸上查看所有它们，在字母下洗牌，每个分数和
   是最好的； 有了 `--pick human` 没有人挑选，候选人等待一个人。
   单独通过的一种是选择。

a refusal 报到，该候选人不再被吸引。 没有任何东西可以追溯到
之外的另一种模式、提供商或努力，超出了一个降低的重绘。

<a name="the-safe-area"></a>
## 安全区域

绘制 32×32 精灵的像素艺术家没有填充细胞：身体坐落在 26×26 左右，以及
举剑， 一个演员或一个效果可能会越过它。 Sprite-Gen在
布置的每个单元周围保持相同的储备- [`prepare`](run-contract.md)的安全边际， 9.4% 侧面，地板 — `pixel-draw` 从那里获取
的数字，而不是保留自己的数字：

| 帆布 | 边距 | 安全区域 | 楼层行（从 1 计数） | 物理上限 |
|---|---|---|---|---|
| 8–10 | 0 | 整幅画布 | 最后一行 | 帆布 |
| 16 | 1 | 14×14 | 15 | 16×15 |
| 24 | 2 | 20×20 | 22 | 24×22 |
| 32 | 3 | 26×26 | 29 | 32×29 |
| 48 | 4 | 40×40 | 44 | 48×44 |

安全区域是人体平均大小的目标，而不是墙壁。 精灵或图标的提示
以行和列的形式表示该模型可以计算：与安全区域大小有关的身体； 姿势或
需要房间的细节——凸起的武器、长刀、效果、宽站姿——可以越过它
进入边缘，直到画布边缘，四个角像素保持透明； 对于一个精灵来说，
脚在地板排，安全区域的底排，在每一帧中。 那是一排`prepare`的拟合
将一个框架接地，所以在这里绘制的精灵所在的精灵生成的其他精灵的精灵的其他精灵的位置相同大小
立。 （`gen --layout-guide` 将其地板线进一步拉入一处：这是一个图像
的空间，一旦视频移动，就可以摆动，在这里绘制的网格就是框架本身。）

G8 检查它（[下面](#gates)) 与判断 sprite-gen 在拍摄图片到
像素 — 一种功能，`safe_area_fit` IN [`frames/extract.py`](../sprite_gen/frames/extract.py)
规则写一次，在 [pixel-unfake.md](pixel-unfake.md#pixel_unfake-mode): G8 把它交给每一帧的
不透明盒子，画布作为单元格。 它永远不会让候选人失败。 G8 还警告当一个精灵的脚离开
地板行：身体盒子——行和列的不透明像素的数量至少是
最完整的行和列，这是一个刀片， 股线或火花不存在——在其上方或下方（
苍蝇或浮动被告知同一层并获得相同的警告）。 G6 比较了
安全区域内的框架：升高的武器或一帧中扔进边缘的效果使人物的高度
和地板原样。 `--grid` 用自己的大小来测量网格，每边都自己不是
方形的。 瓷砖没有边距：它填充每个像素并重复。

在 `claude-opus-5-5` 上测量，一位候选人，2026-10-13 — 七幅图：骑士
和巫师站立，行走和攻击 32 PX，骑士站在 16 像素。 每一个都将其
车身放在安全区域内，每一帧都站在地板排上，让画布边缘清晰；
刀片、吸管和火花到达边缘的一到两个像素。 在之前的提示下，
要求填满画布，同一个骑士（2026-10-12）身高29-31 px，靴子在地板排下方
，一排 它的步行道将羽流放在画布边缘。 与 Walk Drafts 一样，一名 Wizard Walk 将其
绘制了两个传球帧，但 G6 失败。 当提示仍然
只要求边缘和画布边缘清晰时，这七个是绘制的； 让一个姿势离开的措辞
经过安全区域尚未测量。

<a name="the-style"></a>
## 样式

除非 `--style` 给一个，每种都要求自己的风格，在
prompt:

| 种 | 风格句子 |
|---|---|
| `sprite`, `icon` | 干净可读的二维RPG像素艺术：轮廓周围的深色（不是纯黑色）轮廓，每种材质2-3个色调，光线 左上角，无抗混叠噪声，无杂散单像素 |
| `tile` | 2D RPG的干净、可读的像素艺术：每种材质2-3个色调，左上角的光线，没有嘈杂的单像素散斑|
| `effect` | 无（其背景线已显示无暗轮廓和抗锯齿） |

`--style TEXT` (SPEC `style`) 取代了该句子的位置，在你的单词中，只有那句话：
必须保持的种类 — 透明的背景， [安全区域A](#the-safe-area)和
地板排，一种填充每个像素并重复无边界重复的图块
中心。 Pick 评判使用相同的词代替其固定的“清洁轮廓和
大纲”。没有 `--style` 两个提示符都是字节的字节，因此开始运行
在读取其调用之前 `--resume`.

像素艺术没有暗轮廓，是两个值得命名的习惯：

- ** 选择性轮廓**（选择性）：形状的边缘是自己颜色的较深色调，或
  的颜色 与所有东西相遇，而不是一条黑暗的线条，它掉落在点燃的
  一侧与背景相交的地方；
- **HUE Shifting**：阴影朝着较冷的色调（皮肤朝着红紫色，黄色头发朝向
  ）移动 和一个更温暖的亮点，而不是更暗和更浅。

```bash
sprite-gen pixel-draw --out-dir runs/knight-soft --size 48 --subject "A small knight, standing." \
  --style "no outline: selective outlining only where a shape meets its own colour, shadows hue-shifted toward blue, highlights toward yellow"
```

<a name="more-than-four-frames"></a>
## 超过四帧

一呼一通最多画四帧：一层的答案是一种调色板和一种设计，这就是
保持一组帧的相同的原因。 一组更多的帧——最多 64 个，一个由几个
秒的手绘运动——一次绘制 4 个，一个又一个调用（一个效果在
中保持 2-8 帧 调用：

- 每个呼叫的提示命名所有帧，说明它是哪个帧以及绘制
  (`This is answer 3 of 12: it draws s09, s10, s11, s12 (frames 9-12).`) 并携带运动
  以及它自己的每个框架所显示的内容；
- 第一个调用后的每个调用的调色板，并再次写入不变。 答案添加的密钥
  被拒绝，使用它的行用于
  调色板下的行修复； 它改变的颜色被放回去。 两者都记录在 G1 的 `recovered`
  (`palette_added`, `palette_changed`);
- 在第一帧和之前的四个帧显示之后的每个调用，正如
  答案所写的网格（一个 ```` ```reference） ```` 块），因此运动从它的
  所在的位置继续进行，以及从哪里开始的设计。 写为密钥的帧是关于 1,200 令牌的 48 px
  （Opus 自己的答案，记录在 2026-10-12 到 14，写道 2.0 字符 32 px 和 2.5 处的令牌
  48 px），因此这五个添加了大约 6,000 输入令牌 — 关于 $0.02 价格低于 - 一个电话
  ，其思想和答案的思维和答案有数以万计的输出令牌；
- 行修复和一重绘是每个调用自己的（`c1-part2-gen1`、`c1-part2-gen1-fix1`、
  `c1-part2-gen2`）； 仍然失败的呼叫结束其候选，并且每帧
  绘制门一次；
- `--resume` 通过其 ID 读取每个回调：后面的调用的提示是从之前的答案中构建的
  ，因此它再次是相同的提示。 有了 `--batch`，每个调用都是自己的一批，
  因为下一个需要帧前面的帧。

在第一个请求之前，运行在 stderr 上说它将要绘制的内容 — `[pixel-draw] 46
帧（最多 64 个）：12 次调用最多 4 帧的候选，总共 24 幅图纸； 每个可能
写入多达 64000 个输出令牌，包括思考，并且在候选人的第一个调用之后的每个调用
读取其调色板和多达 5 帧已经绘制，大约 5880 输入 令牌`。

预览和挑选表将框架分成八行。 Claude 4.7 和更高版本的模型读取
图像的长边未缩放到 2576 像素和 4784 块 28×28 像素； 一个较大的是缩放
DOWN，它模糊了像素艺术（[VISION](https://platform.claude.com/docs/en/build-with-claude/vision)、
“分辨率和令牌” 成本”，阅读 2026-10-15）。 在最大的较小的
整个放大处绘制的图纸，最适合的是 - 最近邻，因此每个像素保持正方形块（
48 帧处有 46 帧，两个候选者： ×3 代替 ×5)。

## Gates

| 门 | 检查 | 故障 |
|---|---|---|
| G1 解析 | 一块； 调色板线 `<key> #RRGGBB`（`.` 是透明的，没有别的）； 要求的帧数，每行N行N行N列调色板键|行问题→行修复（两轮），然后重绘； 其他任何事情 → 一次重绘。 按代码恢复并记录：单帧写入没有其`FRAME`线或其他名称的帧，以另一个顺序的帧，标记为其他标记的围栏，没有`END`线； 一个不止一次写入它的块的答案——第一次尝试，然后“更正：”和块——是从读写的最后一个块中读取的（当没有完成时，最后一个它的行可以被修复），`block_many` 说哪个； 后来的呼叫调色板为第一个呼叫的（`palette_added`、`palette_changed`、[ABOVE](#more-than-four-frames)） |
| G2 调色板 | 使用的不透明颜色 ≤ 极限； 仅固定调色板的颜色 | 失败 |
| G3 Alpha | 每帧的背景由判断 `gen` 读取生成的RAW BY(`alpha_verdict`) [gen.md](gen.md#transparent-output--strategy-per-provider)）：`real-alpha`至少是像素的5%和一像素边框的一半 0，`no-alpha` 无。 Sprite/icon：`real-alpha`，绘制的东西，四个透明的角落。 瓷砖：`no-alpha` | 故障 |
| G4 瓷砖缝 | 每个瓷砖 按 `background-tile` 报告 (`inspect_tile`, [asset-tools.md](asset-tools.md#repeating-tiles)）：对方块自身邻居的包边 | 警告 `needs-review` 及其原因——本地措施，永远不会证明瓷砖重复干净； 查看`tiled-3x3.png` |
| G5杂散像素|孤立像素 sprite/icon 由判断 the matte cleanup 擦除它们 (`isolated_dots`, [chroma-alpha.md](chroma-alpha.md#chromamode-ycbcr--chrominance-plane-matting-opt-in)）：不透明的，在它们的八个邻居中没有不透明的像素——一个像素只在角落接触到另一个，如在对角线中 中风，被加入 | 警告 |
| G6 帧 | 在每一帧的底行相同，高度在一像素内，没有两帧相同； 一个精灵或图标的行是在 [ 安全区域中测量的，A](#the-safe-area)，因此在一帧中升高或火花到边距中的火花不是更高的数字（边距是 G8）。 使用 `--motion` 或 `--walk-cycle` 的帧是一种运动，其规则被写入一次，在 [`pixel_gates.py`](../sprite_gen/gen/pixel_gates.py)：只有接地行失败； 一个变化的高度被问到身体是改变了大小还是只改变了它的姿势。 使用 `--walk-cycle`：触点框架相差至少 40% 的平均触点 ↔通过差 | 失败； 一个运动，改变大小的身体警告，随着姿势和保持的框架而变化的高度是信息线； 行走检查警告（“弱腿交替——修饰腿”）|
| G8 安全区域 | Sprite/icon：每帧对[safe的不透明盒 Area](#the-safe-area) 和物理上限，由像素捕捉自己的判断（`safe_area_fit`， [pixel-unfake.md](pixel-unfake.md#pixel_unfake-mode)） 一个以地板排结尾的精灵的身体盒子 | 永远不会失败：越过物理帽，脚离开地板排，警告说； 经过上限的安全区域是一条信息行 (`info`)，它不要求任何东西。 低于 11 px 边距为 0：安全区域和盖子是画布 |
| G7 挑选 | 两个或更多通过：愿景 挑选（或一个人）| 一个失败的选秀结束运行 `pick_failed`，候选保留 |

<a name="what-it-takes-from-sprite-gen"></a>
## 精灵生成的东西

`pixel-draw` 是一种新的图片方式，而不是一套新的规则。 其中 sprite-gen 已经
回答动词问的问题，它要求该功能； 一个属于它自己的部分说明了为什么。

| 零件 | 取自 | 规则所有者 |
|---|---|---|
| 安全区域的编号（保证金，楼层行） | `prepare` 的细胞归一化（`gen.prepare.normalize_cell`） | [run-contract.md](run-contract.md) |
| G3 透明背景 | `gen.chroma.alpha_verdict`，`classify_raw_alpha` 读取 | 的 RAW [gen.md](gen.md#transparent-output--strategy-per-provider) |
| G4 瓦片 接缝 | `background.tile.inspect_tile`, `background-tile` 的连接措施 | [asset-tools.md](asset-tools.md#repeating-tiles) |
| G5 像素 | `frames.extract.isolated_dots`，YCbCr 哑光清理的孤立像素 | [chroma-alpha.md](chroma-alpha.md#chromamode-ycbcr--chrominance-plane-matting-opt-in) |
| G8 安全区域 | `frames.extract.safe_area_fit`，像素快照的判断； 一帧的不透明盒子，`frames.extract.solid_alpha_bbox` | [pixel-unfake.md](pixel-unfake.md#pixel_unfake-mode) |
| `--spec` 和具有相同键的标志 | `gen.base.flags_over_spec`， `prepare --request`的答案：一行说| [run-contract.md](run-contract.md#1-pipeline-stages) |
| G6 One Motion：改变的高度——身体的大小，还是它的姿势？ | `video.gait_fallback.size_change` ON `body_size`（高度、质量、宽度），阅读 `video-loop --body-height` 对夹子的第一帧进行切割，要求每帧对抗第一帧 安全区域内| [video-pipeline.md](video-pipeline.md) (`--body-height`) |
| `--style` 的名称和含义：来电者的话中的样式 | `prepare --style` | [run-contract.md](run-contract.md#1-pipeline-stages) |
| `--motion` 的名称和含义：来电者的话中的动作 | `video-prompt --motion` | [prompt-assembly.md](prompt-assembly.md#the-callers-own-words) |
| `--duration-ms` 的名称和含义：GIF 帧的时间（毫秒） | `compose-cycle --duration-ms` | — |
| 再次发送一个呼叫，和等待 | `gen.retry`，每个直接提供商调用的规则 | [gen.md](gen.md#a-refused-request-sent-again) |
| A调色板颜色 读取和写入 | `util.hexcolor` | — |
| `run(**kwargs)` | `util.cli_kwargs.namespace_from_kwargs` | — |
| `anim.gif` | `util.gif_utils.save_clean_gif` | — |
| 选单检查器 | `qa.preview.checker`，联系表的| — |
| 行，打印报告| `gen.base.announce_api_billing`，`gen.base.print_json` | [gen.md](gen.md) |
| 订阅登陆 先，无一键 | `gen.claude_login.resolve_credential`，订购 `gen.xai.resolve_credential` 为 grok 保留； `gen.base.env_api_key` 读取的密钥； `gen.base.provider_subprocess_env` | [ 哪个凭据运行的凭据 on](#which-credential-a-call-runs-on) |
| 拒绝线 | `gen.refusal` (`CONTENT_POLICY`) | — |
| 什么结束通话无人接听，及其文字； A 拒绝的身体 | `gen.xai` (`NO_ANSWER`, `no_answer_reason`, `error_body`) | — |

自己的，因为精灵一代中没有任何作用：网格及其解析（G1），行修复，调色板
规则（`--palette`），`frame-<name>.png` 的编码器（字节仅取决于像素，枕头的
没有）， G2 对规则的计数，G6（绘制集合中的一个像素高度 — `extract` 的尺寸
检查是针对一帧哑光破碎的帧，低于 35% 或超过 275% 中间帧的区域），行走检查（
视频路径的腿读出一个拍摄周期的步骤，不是两个画的接触框交换腿），
3×3平铺，视觉选择，消息批次 和`--resume`（`video-resume`再次请求
ID；收集批次，并每次接听的呼叫回读），在`report.json`中的成本
在其调色板上显示了几个调用，并显示了它的框架（精灵 gen 中没有其他任何内容绘制
网格），一个多次写入其块的答案，以及选择表
Claude 读取未缩放（没有其他动词发送 Claude 这么大的表）。 G6 在一像素内的高度
对于不是一个运动的帧保持自己的高度； 运动要求图像路径的大小读取
above.

<a name="the-run-folder"></a>
## 运行文件夹

```
<out-dir>/
  request.json            the resolved request (what --resume reads)
  report.json             everything below, and what it cost
  grid.txt                the picked candidate's grid: the truth, editable, diffable
  palette.json            its keys and colours, the rule, the colours used
  frame-<name>.png        each frame at its own size, byte for byte reproducible
  preview-x<s>.png        the frames side by side in rows of eight, nearest-neighbour ×s (about 256 px a frame)
  tiled-3x3.png           a tile repeated 3×3 (×s)
  anim.gif                two or more frames, --duration-ms each (150 ms; a frame held is one GIF frame shown as long) (×s)
  candidates/c1/…         the same files for every candidate whose grid parsed whole
  calls/<id>.json         every model call: prompt, answer, thinking summary, usage, request id
  batches/<id>.json       every batch submitted, the moment it was
  pick-sheet.png          the sheet the vision pick looked at
```

顶级文件是选取的候选人，复制的。 使用 `--pick human`，或者当没有任何
通过时，没有：候选在 `candidates/` 下。

`frame-<name>.png` 由 sprite-gen 自己的编码器（存储的 deflate 块）编写：其字节依赖于
的像素，所以相同 `grid.txt` 在任何机器和任何枕头或
zlib 构建中提供相同的文件。 预览、平铺和 GIF 是眼睛的视图。

### `report.json`

| Field | |
|---|---|
| `status` | `ok`，`failed`（无候选）， `refused`（每个候选人拒绝），`pick_failed`，`unfinished`（尚未收集的批次） |
| `request` | 解析的输入（`palette` 及其规则和颜色；`style`， `motion`、`poses`和`duration_ms`) |
| `chosen`、`files`、`warnings`、`info` | 选取的候选、其顶级文件、警告（值得一看， 也许是重绘）及其信息行（无事可做） |
| `pick` | `by`（`vision`/`only`/`human`）、`best` `labels`、`sheet`和`verdict` |
| `candidates[]` | 每个候选：`status`，`reason`， `effort` 的答案，`generations`（呼叫ID），`redraws`（在调用后，为什么，在哪个努力），`repairs`（要求行，回答，仍然是 破损）、`G1`（问题和收回的内容）、`gates`（G2-G6 和 G8 及其措施）、`warnings`、`info`、 `files`，以及在多个调用上绘制的集合 `parts`（每个调用的帧和它所绘制的努力；`effort` 是最低的） |
| `auth_source` | 运行调用运行的内容，如其记录所示：`claude-login`（订阅）， `ANTHROPIC_API_KEY`，或`mixed` in `auth_sources`（在其他凭证下恢复运行） |
| `calls[]` | 每次呼叫：`id` (`c1-gen1`, `c1-gen1-fix1`, `c1-part2-gen1` 用于在多个调用中绘制的集合，`pick`），`purpose`，`mode`（`subscription` / `realtime`/`batch`）、`auth_source`、`model`、`effort`、`max_tokens`、 `request_id`、`message_id`、`batch_id`、`stop_reason`、`stop_details`、`usage` IT）、`thinking_tokens`、`cost_usd`、`seconds`，以及用于失败的呼叫 `error` 和 `billed` |
| `batches[]` | 每批：`id`，`custom_ids`， `submitted_at`、`collected`、`ended_at`、`waited_seconds` |
| `usage`、`cost_usd`、`seconds` | 总计通话时间和运行墙时间 |

`cost_usd` 不适合对订阅进行调用（其`usage` 被保留：它对
计划计数）， 并且在按键上的公布价格（下图）中，每个通话的使用量为一半。 它是
按 API 自己的使用情况计数的调用成本，而不是控制台账单。 每一个令牌的价格是
是一种功能，`anthropic_api.billed_tokens`：输入、输出、缓存读取和缓存
按其生命周期写入（`usage.cache_creation` 五分钟和一小时计数；
不拆分它们写五分钟的答复），每个都在回复给出的情况下计算 — 来电者定价
以其自己的速率显示的呼叫相同的拆分。

## Failures

运行在 stderr 上以一行结束非零，报告说其余部分：

- **候选均未通过质检**，输出 `pixel-draw: no candidate passed the gates (c1: <reason>; c2: …)`。
- **提供方拒绝全部候选**，输出 `pixel-draw: refused by the provider's content policy (stop_reason=refusal category=<category>); every candidate was refused`。
- **a 调用 failed** — API 在以
  请求的方式回答人性文件之前拒绝的请求 Cap, 500, 529 overloaded) 什么都不做，再次被要求
  两次，每个等待在 stderr 上说（[a 拒绝发送请求 再次](gen.md#a-refused-request-sent-again)）。
  其他任何东西 — 400，被拒绝的密钥，502、503 或 504，在启动
  （写的内容可能会计费） - 以 API 的行（密钥屏蔽）结束该候选人，并且
  不再被问到。
- **A 批次未收集** — `unfinished`，下方。

<a name="message-batches-and---resume"></a>
## 消息批次和 `--resume`

`--batch` 通过消息批次发送图纸，其中收费一半，可能需要长达 24 小时
（大多数完成在一内）。 行维修和拨片保持实时：它们的成本约为一分钱，
将每个都添加一个批次等待。 批次记录在 `batches/<id>.json` 中
submitted.

如果它没有在 `--batch-wait` 中结束，则运行结束 `unfinished`，将批次命名为
收集它的命令：

```bash
sprite-gen pixel-draw --out-dir runs/grass --resume
```

`--resume` 从 `request.json` 读取请求（生成标志被拒绝），读取每个
已从 `calls/` 回复已回复的电话，而不是再次询问，已经收集了一批
提交而不是再次提交，并继续进行。 以错误结尾的呼叫，以及
中断的实时呼叫，再次被询问。 由另一个构建的 `calls/` 记录
请求比 `request.json` 中的请求停止运行而不是被重复使用。

## Editing `grid.txt` — `--grid`

```bash
sprite-gen pixel-draw --grid runs/slime/grid.txt --out-dir runs/slime-edit [--kind sprite] [--palette free:16] [--walk-cycle] [--motion TEXT] [--duration-ms N]
```

读取字符网格（框架和大小是它所拥有的），运行 G1（不修复：问题是
报告了它的框架和行）和 G2-G6 和 G8——网格自身大小的安全区域——并写入
相同的文件和没有呼叫的报告。
通过 `--kind`、`--palette`、`--walk-cycle` 和 `--motion` 网格绘制； 运行的
`request.json` 有它们。 `--duration-ms` 次 `anim.gif` 重新； `--style` 属于图纸，是
在这里拒绝。

<a name="which-credential-a-call-runs-on"></a>
## 在

`claude_login.resolve_credential` 每次运行一次，按顺序回答一次 `codex` 和 `grok` 保持：

1. ** 订阅登录。** `claude auth status --json` 在环境中被请求
   将运行的调用。 `claude.ai` (`/login`) 或 `oauth_token` (`claude setup-token`) 是
   订阅：每次调用 — 绘图、行修复、 选中 — 运行未修改的
   `claude` 二进制文件（`claude -p`），没有工具，没有写入会话
   CLAUDE.md、Hook、Skill、Plugin或MCP服务器加载（`--safe-mode`）。 模型、工作量、
   系统提示、输出上限 (`CLAUDE_CODE_MAX_OUTPUT_TOKENS`)、pick 的模式及其工作表作为
   二进制标志和 stream-json 消息； 答案如 API 一样回来了。
2. **`ANTHROPIC_API_KEY`**，只有当没有订阅登录时才在这里（没有安装`claude`，没有人
   已登录或使用密钥、密钥助手或云帐户登录的 Claude 代码）。 按通话收费，
   在第一个请求离开之前在 stderr 上说。
3. 在创建运行文件夹之前，两者都不是拒绝命名。

`SPRITE_GEN_LOGINS=off` 跳过第一步：`claude` 不运行，关键是一条路由
（[Subscription 登录 Off](gen.md#subscription-logins-off)）。 `SPRITE_GEN_ANTHROPIC_BASE_URL` 发送
通过另一个地址的消息、批次和批次的结果文件
（[提供商地址](gen.md#provider-addresses)）。

孩子永远不会看到 `ANTHROPIC_API_KEY` 或 `ANTHROPIC_AUTH_TOKEN` — 在打印模式下，二进制使用
每当有一个存在时，也不是调用 Claude 代码会话自己的变量。 登录是
在这里但拒绝通话、已过期或已达到其使用限制未能使该通话发生； 那个
run 永远不会自行切换到密钥。 `--batch` 是 API 的消息批次，因此它将密钥命名为
并且不要求登录。 在停止和报告之前，通过二进制的一呼叫可能需要
`SPRITE_GEN_CLAUDE_CALL_TIMEOUT_SECONDS` (1800)； 在密钥上，一个
套接字读取流可能会等待`SPRITE_GEN_CLAUDE_READ_TIMEOUT_SECONDS`（300）——API发送
`ping`s，而模型认为，所以 流静音流长了。

到达输出上限的答案不是由二进制切割的：它要求一个延续，它在另一条消息中进行
，并且答案是从每个消息中按顺序读取的
`result` 只持有最后一部分）。 当延续未完成时，它会失败，“超出 N
输出令牌最大值”； 这被读作 API 的 `stop_reason: max_tokens`，因此在任一路由上重新绘制 1
的努力都会发生。

订阅路由是为在他们自己的机器上运行精灵生成的人，登录他们的
自己的计划。 Anthropic 允许最终用户使用
自己的订阅登录未修改的 Claude 代码二进制文件，并且不允许通过 1 个
路由其他人的请求 （[LEGAL 和合规性](https://code.claude.com/docs/en/legal-and-compliance.md)）：
为其他人绘制在 `ANTHROPIC_API_KEY` 上运行 — 其容器中不存在登录名，因此
是它获得的路线。

<a name="model-effort-and-price"></a>
## 型号、精力和价格

| | 值 | 源 |
|---|---|---|
| 型号 | `claude-opus-5-5` | 型号 API `GET /v1/models/claude-opus-5-5`, 2026-10-12：输出上限 128,000 令牌 |
| 思维 | `{type: adaptive, display: summarized}` | 该模型采用的唯一模式（`disabled` 和令牌预算为 400s）； 摘要使流保持活力，并保存在 `calls/` |
| 努力 | `output_config.effort`，总是发送|模型自己的默认值是`medium`，所以运行永远不会离开它隐式|
| 价格 | 4 美元输入，每百万代币 20 美元的产出； 思维被称为输出； 消息批次 | platform.claude.com 定价，2026-10-12 |

此前以 32 像素单候选做过实时测试。中位数下，`high` 约花费 0.17 美元，耗时约 80 秒，
xhigh $0.59 和 2–5 分钟，中等 $0.10 和大约 50 秒； 判断质量在
之间几乎没有移动，这就是为什么 high 是默认值。 中高频更频繁地破坏电网（四分之一或
更多答案为 32 像素，对阵 XHIGH 的第六个） — 行修复修复了其 29 个损坏答案中的 21 个
拥有。 Xhigh 单独结束了五次，没有写在令牌上限。

这个动词的运行，2026-10-12，32 px，努力，两个候选人和愿景选择：a
精灵 $0.39 在 104 秒内，一个图标 $0.31 in 79, 一个瓷砖 $0.21 in 56, 一个四帧步行周期 $0.96
在 274. 单帧的一张图上花费 $0.09–0.20，一排修复 $0.01–0.02
$0.01.

传输是 urllib 上的原始 https，就像其他提供者一样：运行时依赖表面
保持枕头和麻木 ([SECURITY.md](../SECURITY.md))。
