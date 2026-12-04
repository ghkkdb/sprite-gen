<a name="independent-asset-tools"></a>
# 独立资产工具

> 拥有：背景配方、重复 RGBA 磁贴、投影阴影、共享资产格式、motion/contact 测量值和框架 · 索引： [docs/README.md](README.md)

这些命令在没有精灵生成运行或场景规范的情况下接受完成的艺术品。 `background` 拥有重复瓷砖，`effects` 拥有阴影投影，`qa` 拥有运动测量。 [SCENE 创建](scene.md) 可选地消耗其输出。 Atlas 和字符部件组装保留在 `compose` 中。

<a name="background-recipe"></a>
## 背景配方

使用现有的 [Image 生成器 ](gen.md) 和 [CUTOUT](sheet-slicing.md) 背景艺术。 在生成之前选择图层：

- 绘制建筑及其直接地面，当它们的重叠和透视应该保持固定时。
- 在需要不同的相机视差时将远处的山脉、天空或叶子分开。
- 请求屋顶、树木和标志的完整轮廓，两边都有透明或关键色的边距。 稍后添加空画布无法恢复裁剪的轮廓。
- 将阴影从其光线投射出来时，将阴影分开。 为重复条带生成足够的水平重叠并以显示比例检查连接。

示例提示模板 现有生成器的提示模板：

> 侧视图绘制的 2D 游戏的村庄正面。 建筑物及其直接地面共享一种观点。 完全显示每个屋顶和树冠，上面和两侧都有清晰的边缘。 保持前景路径畅通无阻。 没有人物，没有投影。 使用艺术品中没有的统一键色。 在左右重叠区域中保留匹配的纹理和照明。

使用现有工具生成和删除密钥，然后仅在需要重复时才运行 tile 命令。 此配方不添加生成提供商或所需的精灵阶段。

<a name="repeating-tiles"></a>
## 重复图块

```bash
sprite-gen background-tile --source frontage.png --axis x --period 512 --overlap 32 --out tile.png
```

`--axis x|y` 选择重复方向。 `--period` 是源像素的输出长度； `--overlap` 是用于查找低误差绗缝缝的输入重叠。 输入必须包含请求的周期和重叠的足够像素。 该工具保留 RGBA，编写新的 PNG 和 `<out-stem>.report.json`，并且永远不会覆盖其源。 `--report` 更改 JSON 目标。

该报告根据普通内部差异来衡量连接，包括 light/dark 背景上的 alpha 和颜色。 它记录选定的接缝和源裁剪。 数字连接分数并不能证明架构或轮廓令人信服地重复：检查至少两个相邻的副本。 该工具不会发明缺少的屋顶、透视或风景。

Python API：`make_tile(image, period, *, axis="x", overlap=32)` 和 `inspect_tile(image, axis="x")` 在 `sprite_gen.background.tile` 中。 前者返回图像和报告； 后者仅衡量。 `inspect_tile` 是一个图块连接的一个度量：[`pixel-draw`](pixel-draw.md#gates) 的 g4 瓷砖 seam 询问它 沿着 x 和 y 平铺并警告它说 `needs-review` 的位置。

<a name="shared-asset-input"></a>
## 共享资产输入

`shadow`、`inspect-motion` 和场景使用 `sprite_gen.spec.assets.load_asset(source, *, state=None, fps=None, anchor=None)`。 它返回一个包含有序RGBA帧的`FrameSequence`，以秒为单位的持续时间，源像素锚点，源文件和元数据。 `size`、`duration`、`frame_at(t, loop=True)` 和 `fingerprints()` 公开共享视图。 输入保持不变。

支持输入：

| 输入 | 时序和选择 |
|---|---|
| 静态 PNG | 一帧； 默认持续时间一秒 |
| 一个外部 `sprite-gen-asset` 描述符 | 以秒为单位的显式有序帧持续时间 |
| `video-loop` 输出 `name.strip.json` | 读取匹配 `name.strip.png`； `frames`、`w`、`h`、`delay_ms` 定义条带 |
| 运行时图谱 `manifest.json` | 读取 `sprite_sheet_alpha`、`frame_layout.rows` 矩形和 `animation.rows` 时序； 多状态图集需要 `--state` |

任意文件夹或动画 GIF 不是隐式帧序列。 导出其帧并明确描述顺序和持续时间：

```json
{
  "kind": "sprite-gen-asset",
  "version": 1,
  "anchor": [32, 80],
  "frames": [
    {"file": "frames/step-0.png", "duration": 0.1},
    {"file": "frames/step-1.png", "duration": 0.2},
    {"file": "frames/step-2.png", "duration": 0.1}
  ]
}
```

帧路径相对于描述符进行解析。 所有框架共享一张画布。 默认锚点是画布坐标中的底部中心 `(width / 2, height)`； 它不会从可见像素中猜测脚的位置。 对于独立的 shadow/motion 命令，`--fps` 显式替换帧持续时间，并且 `--anchor-x` / `--anchor-y` 一起覆盖锚点。 首选必须由场景一致地重复使用的元数据的外部描述符。

<a name="projected-shadows"></a>
## 投影阴影

```bash
sprite-gen shadow --source walk.strip.json --out-dir shadows/ \
  --squash 0.25 --shear 0.8 --opacity 0.4 --blur 3 --color 20,15,30
```

输出包含`frame-NNN.png`、水平`shadow.png`和`shadow.asset.json`以及生成的锚点和原始持续时间。 `--state`、`--fps` 和配对锚覆盖使用共享输入契约。

`squash` 垂直控制投影长度，`shear` 控制横向，`opacity`，`blur`， `color` 控制外观。 正剪切将像素投射到左侧的锚点上方。 投影画布包括整个阴影和模糊边距。

Python API：`project_shadow(image, anchor, *, squash=0.25, shear=0.8, opacity=0.4, blur=3, color=(20,15,30)) -> (image, anchor)`。 将返回的阴影锚放在精灵的世界锚处。 Scene 使用其灯光设置调用相同的函数； 没有单独的场景阴影算法。

<a name="motion-and-contact-evidence"></a>
## 动作和联系人证据

```bash
# Read-only analysis: absent reliable contact, stride remains unverified.
sprite-gen inspect-motion --source walk.strip.json --out motion.json

# Manual same-foot stance evidence, zero-based inclusive ranges:
sprite-gen inspect-motion --source walk.strip.json \
  --contacts 0:4,8:12 --foot-box 20,70,32,10 --facing right --out stance.json
```

`--contacts` 声明了**SAME 跟踪的FOOT** 的连续源帧。 `--foot-box x,y,width,height` 是一个固定的源画布 ROI，它可以在整个声明的跨度内隔离该脚。 从实际剪辑中选择值； 这些示例坐标不是默认值。 在 ROI 中有两个可见的脚、一个 absent/airborne 脚、不一致的基线或不充分的不同姿势使测量未经验证。 手动接触是用户提供的假设：仅靠轮廓几何形状无法证明地面接触。

`--facing left|right` 是一个注释。 它不会翻转像素、更改测量符号或设置场景方向。 没有 `--out`，JSON 将转到标准输出。 分析永远不会删除或编辑框架。

Python API：`analyze_motion(sequence, *, contacts=None, foot_box=None, facing=None) -> dict`中的`sprite_gen.qa.motion`。

| 报表字段 | 含义 |
|---|---|
| `frame_count`、`duration_seconds` | 完整的原始序列计数和经过的时间，包括重复的姿态保持 |
| `duplicate_frames` | 精确图像，相邻精确，精确轮廓和接近轮廓重复计数； 近使用IOU >= 0.98 |
| `frames`, `bbox_stats`, `anchor_px`, `edge_contact` | 每帧定时，测量 bounds/anchor 偏移和画布边缘接触 |
| `motion` | 可见和轮廓变化； 无行走方向推理 |
| `contact_candidates`, `confidence`, `warnings`, `method` | 接触测量、拒绝原因和测量假设 |
| `stride_verified` | `true` 仅当声明的接触和隔离ROI通过立场检查时 |
| `stride_px_per_second` | 源中的绝对立场速度 pixels/second，否则 `null` |
| `foot_velocity_px_per_second` | 有符号姿态脚速度，正向图像右侧， 否则 `null` |
| `source_fingerprints` | 源路径 SHA-256 映射绑定 到加载的输入，对于陈旧测量拒绝 |
| `sequence` | source/state、FPS 覆盖、帧数、大小、锚和有效的每帧持续时间； 场景必须与源指纹 |

重复跟踪姿势保持完整的经过持续时间。 速度使用不同的姿势开始时间； 重复保存添加时间，但不添加独立投票。 最后一次保持保留了剪辑持续时间的一部分，而不发明一个后续的位移终点。 置信度是一种有条件的启发式，而不是校准的接触概率。

Scene 仅使用匹配所选资产的验证测量值，并要求相对于声明的平面或世界有明确的方向。 测量不会自动将步幅应用于任何场景或精灵。

<a name="frames-shown-again"></a>
## 帧再次显示

```bash
# A figure layer or keyed frames (RGBA): read by alpha.
sprite-gen inspect-holds --source figures/ --holds web/assets --scene roof --gate

# A clip filmed on a key colour, a still background, or a renderer's log of the cells.
sprite-gen inspect-holds --source clip.mp4 --key green
sprite-gen inspect-holds --source frames/ --box 400,120,300,520
sprite-gen inspect-holds --log cells.jsonl --log-figure hero --log-figure figures

# A cut, its own intended holds listed.
sprite-gen inspect-holds --source loop/walk.strip.json --gate
```

`inspect-holds` 计数，图中显示画面上显示的图片的帧：在屏幕上静止为一帧，然后消失 上。 它会读取任何使它产生的交付：剪辑、剪辑连接成一个移动、一个逐帧渲染的场景。 帧按读取顺序从 0 编号（文件夹的 PNG 按名称顺序、视频帧、条带单元）； `--frames FROM-TO` 读取这些帧和 `FROM` 之前的帧，与之比较。 没有任何改变。

读取图中的四种方式之一：

| 方式 | 读取 | |
|---|---|---|
| alpha（默认） | 帧的alpha； 将几个数字分开，分别是它们的位置，然后从帧到帧 | 一个在清晰背景下呈现的图形层，键控帧，条带 |
| `--key auto\|green\|magenta\|white` | 以`video-frames`键为键的每一帧，然后是其alpha | A 剪辑以关键色（MP4 或帧）拍摄的剪辑 |
| `--box x,y,w,h` | 每帧的盒子，到位 | 在不移动的背景下的一个数字 |
| `--log FILE` 带`--log-figure KEY` | 每个图中的单元格显示： 一行JSON对象一行，一行一帧从0； `KEY` 包含一个单元格（字符串或数字，以空格连接的对象，在未显示的情况下为空）或列表（`figures` 给出 `figure0`， `figure1`, ...) | 记录其单元的渲染器； 准确，无像素读取 |

由 alpha 或 `--key` 读取，一个数字是一个帧的实心像素（alpha 超过 8，在 0..255 上），聚集在彼此的 6 px 内； 每个这样的组是框架的一部分。 零件是一个斑点，不被读取，它容纳了框架最大部分像素的 2% 以下，或低于 64 像素； 64 px 地板永远不会超过框架最大部分的一半。 所以一个帧的最大部分总是一个数字，但它的像素很少，最大部分的一半或更大的部分也是一个数字：一帧中的两个小数字都被读取。 远离图形的 1、2 和 3 px 的点，在每一帧上都不读，在一个大数字旁边或 63 像素的一个旁边。 使用 `--box` 时，框中不包含 alpha 的像素（框架清晰，或框位于框架边缘）的框中没有显示任何图形； 两个这样的框架不再显示图片。

一个不透明的框架，其背景移动不读：它的背景将更多的像素从一帧更改为下一帧，因此无法将保持的图片和移动的图像分开。 没有 `--key`、`--box` 或 `--log` 的不透明帧被拒绝（退出 2）。 通过其图形层、键或日志读取此类交付。

以新比例绘制图形、转动或子像素位置的渲染器每次都会重新绘制一个保留的图片：帧中的像素比下面的规则更改了更多的像素，并且不被读作保持。 通过它的日志读取这样的渲染。

两张图片是一张图片，由一个切割的单元格读取（[loop-repair.md 部分 7](loop-repair.md)）： 大多数 `CHANGED_MAX` 的像素在其缩略图上的缩略图和绘制时的变化都超过了 `PIXEL_SAME`。 该图单独读取，每对首先放置在其 Alpha 框相遇的位置，然后在其最少像素变化的 `SEARCH_PX` (3) 像素内：跟随图形的相机在屏幕上移动其保持的图片，它仍然是再次显示的图片。 触摸的数字为 1。

`--holds FILE` 将传递方式命名为 hold 列表，格式为 a hold 列表中写入：`{"holds": [{"scene", "figure", "from", "to", "reason"}]}`，帧 `from` 到 `to` 包括在内。 一个文件夹读取其下的每个 `*.holds.json`，并重复 `--holds`。 `scene` 和 `figure` 可能会被排除在外，用于一个视频或每个数字的列表； 为一个 `--scene` 名称读取命名场景的列表（没有 `--scene` 被拒绝）。 无缘无故的保留，或其 `from` 位于其 `to` 之后，拒绝该列表。 一条带子自己的`holds`（持有其切割方式，`motion-hold`，`drawn`，`opening`，`closing`） 并且在其包裹中读取循环的条带（它的第一个单元格对它的最后一个：在第 0 帧保持）。

报告（stdout和`--report PATH`）给出了每个图形的`frames`，`steps`（它之前的帧相对于帧读取；在遍历的循环读取的循环中，包装是一个步骤）， `holds`、`listed`、`unlisted`、`unlistedRuns`和`listedRuns`，各运行`from`， `to` 和 `drawings`（单元格名称，或图片首次显示的帧），列出的运行其 `reason`、`unlisted` `inspected`（一步或多步读取的数字）； `read_by`、`first_frame`、`wrap`，列表读取和规则的编号。 `--gate` 退出 1 任何保持不在列表中，否则为 0； 没有它，命令会退出 0，无论它找到什么，未列出的 hold 是 stderr 上的一条线。 错误退出2。

之前对帧没有读取帧的读数是错误的，而不是没有找到保持的读数：它退出 2，有或没有 `--gate`。 它的报告仍然打印在 stdout 上并写入 `--report`，`inspected` 0，stderr 上的一行说明了原因。 这是没有帧的情况（一个空文件夹；`--frames`，从文件夹的最后一帧开始，视频，条带或日志；没有行的日志），其中没有帧显示一个图形（清晰的帧；每个像素都有 alpha 8 或 下；一个不留任何东西的键；一个不容纳的框；一个日志，其`--log-figure`键在任何行中没有单元格，或者在一行中的两个帧上没有显示图形（例如一帧）。 对于三个清晰的帧，这条线是：

```
inspect-holds: no frame was read against the frame before: no figure on frames 0-2 (no pixel with alpha over 8)
```

Python API： `inspect(figures, *, first=0, start=None, listed=(), wrap=False, same=None)`, `alpha_figures(frames)`, `log_figures(path, keys)`, `same_figure(a, b)` 和 `read(...)` 在 `sprite_gen.qa.holds`. `inspect(...)` 和 `read(...)` 提高 `NothingRead` 没有读过的地方； `NothingRead` 是一个 `ValueError`和它的 `report` 属性是报告，与 `inspected` 0.
