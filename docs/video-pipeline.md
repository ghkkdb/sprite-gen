<a name="video--sprite-pipeline-engine-ssot"></a>
# 视频 → Sprite 管道 (Engine SSOT)

> 拥有：管道 B 引擎契约：状态画布、键控帧、真周期和一击循环， strip/GIF/WebP，单场比赛的根部运动和空气重定时，障碍板涂漆和擦除（--prop-plate），批次，一组单张，步行或跑步的停止·索引： [docs/README.md](README.md)

仍然是一个完整的运动集：静止被填充到画布中
需要，Grok Imagine 将其动画化到位，剪辑按帧逐帧设置，一个
无缝循环被切割成条带、透明 GIF 和 WebP — 每个阶段
测量并报告，没有任何东西默默地恢复。

```
still ──video-canvas──▶ canvas.png ──video──▶ clip.mp4 ──video-frames──▶ keyed/*.png ──video-loop──▶ strip · gif · webp ──video-cycle-align──▶ one cycle length (a set)
                    │                     ▲                                                       └── video-set runs all four per (direction, state), then aligns each walk or run across its directions
                    └──video-prompt──▶ your agent's video MCP (ZCRE)
```

| 动词 | 模块 | IN → OUT |
|---|---|---|
| `sprite-gen video-canvas` | `sprite_gen/video/canvas.py` | 静止 → 填充静止（状态画布）+ 报告 |
| `sprite-gen video` | `sprite_gen/gen/video.py` ([GEN](video.md)) | 静止+提示 → MP4 + 报告 |
| `sprite-gen video-prompt` | `sprite_gen/video/clip_prompt.py` |（方向，状态）→ 提示 `video-set` 发送一个由视频 MCP 在您的代理上制作的剪辑 ([below](#a-clip-from-a-video-mcp-on-your-agent--zcre)) |
| `sprite-gen video-frames` | `sprite_gen/video/frames.py` | MP4 → `raw/`、`keyed/` RGBA帧（拒绝时`keyed.refused/`）+报告|
| `sprite-gen video-loop` | `sprite_gen/video/loop.py` | 键控帧 → `cycle/`， `<name>.strip.png` + `.strip.json`, `<name>.gif`, `<name>.webp` + 报告 |
| `sprite-gen video-set` | `sprite_gen/video/batch.py` | 基数 × 状态 → 每项一文件夹， `set.report.json`, `table.md` |
| `sprite-gen video-cycle-align` | `sprite_gen/video/align.py` | 一行走或跑步的循环目录，每个方向一根 → 一周期长度，每一个环路转动到一次脚踏，+ 报告 ([LOOP) 维修](loop-repair.md) 第4节) |
| `sprite-gen video-sway` | `sprite_gen/video/sway.py` | A 循环目录 + 一个椭圆 -> 带该区域随身体摇摆的条带、GIF 和 WebP（旧名称 `video-follow`）（[Section 6](#6-the-sway-layer--video-sway)）|
| `sprite-gen video-sway-inspect` | `sprite_gen/video/sway_inspect.py` | A 循环目录 + 椭圆 `video-sway` -> 记录每个单元中每个单元的位置以及移动中的变化，以及每个单元的两块板； 仅读取循环目录([Section 6](#inspecting-a-sway--video-sway-inspect)) |
| `sprite-gen video-set-sheet` | `sprite_gen/video/set_sheet.py` | 一套循环目录 `--view` → 一张纸：按罗盘顺序、一间单元大小、一根地线、每排被切割、+ 记录和可选的中心图片； 仅读取循环目录（[Section 7](#7-one-sheet-for-a-set--video-set-sheet)）|
| `sprite-gen video-stop` | `sprite_gen/video/stop.py` | 键控帧 + 步行或运行循环 → 一击停止带 (`loop: false`, `hold_last: true`), GIF, WebP, 报告 ([Section 8](#8-a-walk-or-run-that-stops--video-stop)) |
| `sprite-gen video-chain` | `sprite_gen/video/chain.py` | 片 一幅画布上的键控剪辑作为一个动作播放，当来电者给出 → `keyed/`, `chain.report.json` |

<a name="1-canvas--the-input-frame-decides-the-output-frame"></a>
## 1. 画布 输入帧决定输出帧

Grok Imagine 保留输入图像的框架和 **忽略 `aspect_ratio` 上
图像到视频**。 所以画布
是 Motion 状态的属性，由一张表 (`STATE_CANVAS`) 所有。

一个仍然裁剪的
在皇冠上只得到一个季度——通过 `--headroom 0.26` 或更多的时间来进行高架摆动。

`--shape tall|wide|square` 覆盖行； `--headroom` / `--lead` / `--trail` 调整房间
（`--trail` 是主体后面的宽度的空分数，对于攻击前拉回的武器
）； `--facing left` 镜像宽广的布局。 一个角落不是一种平面颜色
的蒸馏器被拒绝 - 非平面背景不能在没有猜测的情况下扩展。

**A 步行或从侧面跑步 保持静止位置（`GAIT_ROOM`）。** 从侧面拍摄，步幅
到达站立式轮廓前； 在它后面，在图片的平面上，步幅和落在身体后面的部分（一条大
尾巴，一件长外套）从它身边摆动。 当遇到左边或右边时，`video-frames` 拒绝
剪辑（[第 3 节](#3-frames--extract-key-check-the-edges))。 所以 `walk` 和 `run` 行读取蒸馏器的房间
(`canvas.gait_room`) 当视图是 `side`。 房间是轮廓与正方形左右边缘之间的空列
排在静止位置（`max(w, h)` 宽，仍居中，因此仍比宽度高
侧）。 它在两个方面：在主体前面（它面对的方式）和后面，每个都作为
剪影的高度。 轮廓是归一化的每个像素，它们不是
的确切键（`canvas.subject_box`；在 `--key white` 底座上，每个像素大于角落的角容差）。
每侧保持其`GAIT_ROOM`：SHILOWORD 高度的0.15 和后面的0.25，
用于步幅和身体后面的任何痕迹。 保持较少的一侧会获得它所缺少的整个像素，并且正方形以相同的行数增长，所有这些都在静止位置之上。 所以框架保持
方形和蒸馏器从未缩放。 一个离开房间两边的静止得到它之前得到的画布，字节为字节。

广场被加宽而不是移动到 16:9 宽行：在 1:1 和宽行
拍摄步行 （`GAIT_WIDE`、0.28 和 0.20 后面） 将正方形静物的主题拍摄到大约三分之二的高度 A
1:1 剪辑提供它。 仅读取侧视图（`ROOM_VIEWS`）：一条对角行走向图片中的一半，
将前部或后部完全行走。 在步行的范围内读取跑步。

报表的 `room` 记录视图、剪影框上的静止、`front_px` / `behind_px` 及其
分数 `front` / `behind`, `need` / `need_px` (各方的绑定),
`short` （在边界下方的边，前面先），`added_px`
（每边获得的列）和`added_rows`（平方在静止物上方获得的行）。 加宽帆布的
`why` 说明了原因。 `video-set` 传递每个项目的视图并将
`room` 进入项目的 `canvas` （与 `why` 当广场扩大时）。 `video-canvas` 只读房间
以 `--view side`; 没有 `--view`，画布和以前一样是状态的行。 `--shape square` 保留
仍然是自己的广场，`--shape wide` 像以前一样在 `GAIT_WIDE` 上行走或跑步，以及
`--fit tight` 没有增加房间。

房间从精灵生成的东西，以及新增功能：

| 部分 | 取自 | 为什么 |
|---|---|---|
| 静止的 | `canvas.subject_box` 的轮廓：读数 `--fit tight` 主体的行，加宽到它的列（`subject_rows`变成`subject_box`；紧密读取它的行，字节换字节） | 一读出主题所在的位置 画布归一化 |
| 参考图的底色 | `canvas.normalize_key` 将 `cutout` 得到的全透明像素涂成精确色键。这些像素会由 `video-frames` 移除 | 视频各帧应保留主体轮廓 |
| 读入的正方形，放置 | `pad_canvas` 的方行（`max(w, h)` 站在底部边缘）| 房间在框架中计算剪辑是由|
| 视图名称 | `handedness.VIEWS`，其中 `video-prompt --direction` 和 `video-set --base` 以 | 一词汇量 |
| 门 房间保持夹子关闭 | `video-frames`' 边缘接触检查 (`frames.edge_contact`, `frames.classify_edge_contact`)，不变 | 画布看不到剪辑； 大门仍然判断它 |
| 写新：`gait_room`，`GAIT_ROOM`，`ROOM_VIEWS` | — | 没有引擎功能读取，在剪辑存在之前，房间 A 的动作需要在静止位置周围。 `frames.extract.safe_area_fit` 根据片状单元的安全区域，而不是在蒸馏器一侧的房间来判断成品框架的尺寸。 一旦剪辑存在，边检查将读取帧。 |

**`--fit tight` 没有房间。** 是固定体高低的框架
剪辑分辨率：上面的房间使主体成为剪辑的一小部分，
`--body-height` 目标必须对其进行升级。 离开帧的运动被剪切：配对
with `video-frames --allow-subject-edge-contact`.

** 画布拥有键归一化。** 图像模型绘制“`#00FF00`”一点
每次运行和视频模型几乎完全重现
输入颜色。 因此，当
平角是一个 green/magenta 关键在 *任何* 亮度（`--key auto`,
默认；`--key green|magenta` 坚持，当角落不是
系列），静止的背景被重新绘制到 **exact 声明的 key** 和
填充是相同的纯键。 一个在哑光中幸存下来的角落会响亮
（静止器不在发动机可以切割的键上）。 `--key white` 保持旧行为：无
色键，填充是角落颜色。

<a name="prop-plate---prop-plate"></a>
### 螺旋板：`--prop-plate`

越过障碍物（跳马，越过低墙）需要清除一些东西。 当用文字询问背景颜色的墙壁时，视频模型会绘制一块黑色板，而键控则将平板放在键控框中。 因此，障碍物被涂成静止的夹子，由平坦的洋红色板 RGB (255, 0, 255) 制成，在绿色钥匙上没有进行键控，后来的擦除通道被移除。 `video-canvas --prop-plate` （默认关闭）将此板在主体前方的一侧绘制（`--facing`), 站在主体的脚行上（板的底行是主体的底行）。 尺寸从 `canvas.subject_box` 在其背景被归一化为确切的绿色键的画布上，它的高度为 0.49 对象高度，其厚度为 0.20，它的近侧是 0.84 主体前面的主体高度。 标志需要一个绿色钥匙和 `--report`。 如果键不是绿色，则运行不会写入画布并拒绝（“--prop-plate 在绿色钥匙上涂上洋红色板”），如果 `--report` 省略，为状态 `effect` （“效果保留其源画布；下降 --prop-plate")，或者如果板落在面向侧面的画布边缘（--shape 广阔， --lead)"). 报告记录 `prop_plate`: `box` （左、上、右、下画布像素中的底部，右下一过去）， `rgb`, `subject`, 和 `of_subject_height` (`height`, `width`, `gap`)。 这个盒子和颜色（`rgb`) 是用于绘画和擦除的单个值； `video-frames` 从报告中读取它们，没有第二个副本，颜色是盘子的正面、侧面和顶部的颜色。

`video-frames --prop-plate <canvas report json>` 采用 Canvas 报表路径，将运行的输入连接起来永远不会覆盖。 如果文件不是画布报告或没有板（“没有板；画布是在没有 --prop-plate 的情况下制作的”），则在帧提取前检查并拒绝。

一个视频模型被告知保持相机仍然可以平移，跟随主体，并且可以将主体推开的盘子推开，因此在第一帧之后，盘子不再是放置画布的位置。 因此，在画布报告中的框和颜色（`prop_plate.rgb`）中在帧上找到该板（没有`rgb`的报表，在键入任何内容之前被拒绝，与 `video-frames: --prop-plate: <path> holds no plate colour (prop_plate.rgb); make the canvas again with video-canvas --prop-plate`）。 画布盒通过框架尺寸与画布尺寸的比率被携带到框架上，每个轴向外（`start_box`）圆形。 在到达板的对角线（在 `start_box` 上测量）的窗口中搜索每一帧，经过第一帧的 `start_box`，并且在每一帧最后找到的盒子最后找到的框。 一个没有盘子的框架保留了最后一个盒子。 板的前片是每个通道上 48 个板子颜色的像素，并排或在角落连接，每个像素至少保持框架上板面积的 1% (`PIECE_SHARE`)。 正面是盒子中每个颜色的像素跨度，因此在其前面的一块板被整个切割成两个。

摄像机跟随身体，视频模型还可以将平板绘制为厚度的盒子：正面旁边的阴影面和在其上方的顶部，板的颜色较暗。 找到正面后，在同一窗口中找到侧面和顶部：像素是板的颜色阴影，这意味着板的颜色乘以亮度 `k` 0.4 (`SHADE_LEAST`) 和 1 (`k` 是最不平方拟合的像素点颜色)，每个通道在 `k` 乘以 48 `k` 乘以颜色，因此容差随颜色变暗。 它们仅在并排或在角落（直接或通过其他色调）连接到前部时才计算，并且仅在框架上至少 1% 的板块面积（`PIECE_SHARE`，与正面的碎片相同的地板）中进行计数。 不读为一面的东西：主体与盘子分开的阴影（不连接到它）； 黑暗的洋红色编解码器混合了主体的轮廓与盘子相交的地方（太薄了）； 主体的一小块隐藏的部分低于（4 px 轮辋带走那条子的地板）。 没有肤色：测试了八种肤色，与盘子的颜色混合，作为编解码器混合边缘，最深的（92、51、23）仅从板材的0.47中读取为阴影 (238, 206, 178) 来自 0.78； 黑色和 0.35 的板子颜色不是阴影，而在 0.4 上，它是一。 框架报告的方框跨越正面、侧面和顶部，从中搜索下一帧； `tilt` 仅在正面测量。

在经过的运行中，找到板块的每个键控框架在切换前，在板的像素（现在的正面、侧面和顶部）、每条方向和对角线周围的 4 像素边缘 (`rim`) 内。 擦除在帧上进行解码，而不是在哑光或边缘通道上进行解码。 找到的像素变得完全透明，轮辋内的任何像素都在红色和蓝色铅绿化超过 35 并且彼此之间的 90 范围内（板、它的边缘或主体边缘像素，编解码器着色洋红色），或者它是板的线 边缘融合到键中。 编解码器的 4:2:0 色度使线条没有颜色（灰色、深红色、淡绿色），因此它被读取的位置和内容：按键颜色的像素的 2 px 内（每个通道在 48 内 键的亮度（Rec. 601 权重）在板的亮度和键之间的 40 之间，以及它们在它们之间的轴上的色调（40 加上的红色和蓝色加上 0.35 的平均值 来自绿色）。 编解码器还可以将蓝灰色环形到该行中，没有颜色规则从牛仔布中显示，或经过它的淡绿色，位于板的 4 px 边缘之外，模型可以绘制比任何阴影更暗和更红的盒子的远边 洋红色规则也不会读取阴影，在它之外有一条灰色线，因此当它位于一个块中时剩下的内容（不透明的像素并排或在角落连接）完全在板的像素和颜色规则所占用的 4 px 内。 盘子前面的主体保持像素：它的皮肤、布料和头发位于板到键轴上，它的暗轮廓比那个亮度跨度更暗，它的白色更浅，并且超越了 4 个像素到达的对象的一部分保持不变，其余部分与其余部分保持一致。 其像素触摸它的线。 拒绝运行将盘子放在他们拒绝的文件夹中。

帧报表添加 `prop_plate`：`canvas_report`、`start_box`、`rim`、`frames`、 `frames_changed`、`erased_px`、`not_found`（未发现框架板）、`touching`（不透明像素停留在边缘内的帧：板材 满足主题）、`side_touching`（`side_touch_px` 以上的帧）和 `rows`，每帧 1 个，带有 `frame`， `found` 和找到板的地方，`box`（前、边和上、右、下一帧的帧像素），`plate_px`（正面的像素）， `side_px`（侧面和顶部的像素连接到前面），`tilt`（度数正面的长轴从直立，顺时针方向在框架上顺时针方向转动），`erased_px`， `touch_px` 和 `side_touch_px`（保持在 4 px 以内的不透明像素）。 遇到这样的帧的运行会为每个列表打印一个警告行，命名前六个帧并计算其余部分：`--prop-plate: no plate found in N frame(s) (...)`（那里没有擦除，因此它们显示的任何板块仍在其中），`--prop-plate: the plate meets the subject in N frame(s) (...)` （查看这些帧）和 `--prop-plate: the plate's shaded side or top meets the subject in N frame(s) (...): they went with the plate, and within 4 px of them the subject's pixels stay but for those tinted magenta; look at the subject's edge there`。

边缘传球（`--decontam`，见 [CHROMA 和 alpha](chroma-alpha.md#decontam--give-the-edge-the-subjects-own-colour-back)）在运行的第一帧上学习主体的调色板，板所在的位置 与主题一样不透明。 借助 `--prop-plate`，该板在该框架上的位置（其前、侧和顶部像素以及周围的 4 像素轮辋）被排除在调色板中所学的内容之外，而内部则将其关键色共享决定是否调色板 没有钥匙，所以盘子的洋红色和它的色调不是作为主体拥有的颜色来学习的。 没有 `--prop-plate` 通行证像以前一样学习。 `video-loop` 擦除框架切割不带板； `video-set` 不涂漆或擦除板。

擦除留给眼睛的东西：主体自己的灰色，位于盘子和钥匙之间，与盘子靠在盘子上，与混合线相连； 一块主题 盘子完全切断了板的像素和颜色规则的 4 px 内，而边缘线的其余部分则停留在主体像素接触并超越它的位置； 一个框架没有找到（对象覆盖了所有它，或者它比它自己的对角线移动得更远）保留了它显示的任何盘子。 警告行将这些帧命名。 在 28 项综合测试中（一个夹子滑动 4 px 一个框架，一帧转 12 度，一帧没有它，一个固定的盘子在两帧中绘制 1 px，一个 `boxed` 剪辑平移 4 像素 框架 将板绘制为带有阴影面 (178, 0, 166) 和顶部 (200, 0, 196) 的盒子，加宽 1 像素 一帧高达 10 像素和一条深色远边线，以及一个图形交叉 在`boxed`的第八帧中，在板的前面和手放在它的上方的手上，它的侧面或顶部没有像素，或围绕它们的线，没有洋红色，留在三个夹子的任何键状框架中，每个 行的`side_px`位于绘制的侧面和顶部收缩之间，并增长1px（0中没有边的帧），`plate_px`保持在图形清晰的前方的5％以内，图形（手 包括）仅丢失边缘像素 编解码器着色的洋红色（其核心内最多有 2 个帧；在手臂的 942 像素的手框中 12 与 4.2.0 中的 9 个相抗，它没有一个核心），并且远离每个 框架的板 帧与没有 `--prop-plate` 的帧（边缘传送关闭）的帧是字节相同的。 不添加其他保护、重试或测量。

```bash
sprite-gen video-canvas --still still.png --out canvas.png --state jump --key green --facing right --prop-plate --report canvas.json
# film canvas.png into clip.mp4 (section 2)
sprite-gen video-frames --clip clip.mp4 --out-dir frames --key green --reference canvas.png --prop-plate canvas.json
sprite-gen video-loop --frames-dir frames/keyed --out-dir loop --fps 24 --state jump
```

## 2. Clip — `sprite-gen video`

for 循环，在平面上提示 **IN 位置，均匀进度，返回到 START** 运动
色度填充（“在跑步机上行走”，“跳……返回到确切的起点
站姿…每次都一样高"). `video-set` 携带这些模板
（`MOTION_TEXT`/`VIEW_TEXT`）。 他们描述了“对于这种体型”的步态，从不
命名四肢。

有两个四分之三的视图，`front_diagonal` 和 `back_diagonal`：转向
是的，等距游戏的角色向下走到右边的方式（翻过来，他们面对
左； 一侧有物品的角色将其绘制为面向左侧的，请参阅
[handedness](#handedness--an-item-on-one-side)).

来电者自己的动议段落 (`build_prompt(motion=...)`) 获得相同的 `HOLD_TEXT` 句子
之后，一次：请求解释器在静止之前写入其运动
存在并且不知道另一只手的项目在哪里绘制，因此它写了编舞和
引擎说什么停留在原地。

`build_prompt(direction, state, character, facing, motion=...)` 接受来电者自己的动作
段落 — 关于主题的整个句子，例如请求解释器写的
请求 — 代替内置状态句。 框架、相机、背景和设计
规则保留引擎，攻击保留其 `HOLD_TEXT` 句子之后的句子。 一种
walk 或 run 将 `GAIT_HOLD_TEXT` 用于在段落之后查看其视图：如果在跑步机上并始终面向查看器，则它会保留为
，远离查看器或 `{facing}` 一直以来，
来电者描述了步态（偷偷摸摸，游行，懒散漫步），引擎将其保持在
spot.

**A 正面或背面从中段开始。** `video-set` 在
画布之前执行此操作（`--walk-start redraw`，默认值）： `sprite-gen gen --ref <base>` 每前线或
回路，在基地自己的密钥上，保存为 `walk-start.png` 并在其报告中重复使用，同时
提示和基地是 相同； `--walk-start as-given` 拒绝基于无色键的基础，
将其从底座本身拍摄。 侧面和对角线的步行，以及其他所有状态，从基地拍摄。

<a name="a-body-that-is-not-a-person----body-plan"></a>
### 一个不是人的身体 — `--body-plan`

`video-set --body-plan`, `video-prompt --body-plan`, `gen --direction --body-plan`, `prepare
--body-plan` and
`build_prompt(body_plan=...)`, `walk_start_prompt(body_plan=...)`, `still_view_text(body_plan=...)`,
`gen.still_prompt(body_plan=...)` 名称的名称 (`sprite_gen/video/body_plan.py`)：
`biped`（默认值）、`quadruped` 或 `legless` 字符，或每个数字 1 个 `<figure>=<plan>`
场景 (`--body-plan "the man=biped" --body-plan "the horse=quadruped"`)。 任何其他机构都得到：

| 句子 | 对于不是一个 biped 的身体 |
|---|---|
| 攻击 | `ATTACK_TEXT_ANY_BODY`: 同一定时罢工“用它已经持有的东西，或者如果它什么都没有的话用它自己的身体”，然后 `HOLD_TEXT_ANY_BODY["attack"]`：它持有的任何东西都以同样的方式保持，罢工不使用的部分停留在它被绘制的地方，没有手数。 哪个部分撞击（咬，头对接，前脚）没有被猜测：一个知道的来电者说 `--motion`，哪个得到 `HOLD_TEXT_ANY_BODY` 之后 |

仅在剪辑上测量两足句。 其他人说身体缺乏的部分也没有
测量。 一个应用
用 `still_view_text` 和 `build_prompt` 的胶片将静态本身通过相同的
`body_plan` 从那仍然。

<a name="the-sheet-rows--prepare---body-plan"></a>
#### 工作表行 — `prepare --body-plan`

运行记录 `sprite-request.json` 中的计划为 `body_plan`（没有一台），并且 运行
从该请求中重新准备了它。
请求自己的 `action` 是它自己的词，是
从未重写。

<a name="a-clip-from-a-video-mcp-on-your-agent--zcre"></a>
### 来自视频 MCP 上的视频 MCP 的剪辑 — ZCRE

Sprite-Gen 从不调用视频 MCP。 当您自己的代理（Claude，Codex）有一个连接时 - ZCRE 的
远程 MCP （`https://mcp.zcre.ai/mcp`，使用您自己的 Zcre 帐户登录，从您自己的付款
中登录 学分，根据 Zcre 的条款）- 代理使用 MCP 的工具和精灵生成的
休息，逐步使用动词 `video-set` 运行： `video-prompt` 打印提示 `video-set`
将发送，`video-frames` 和 `video-loop` 切割每个 MP4 所保存的代理，并进行步行或 在
两个或多个方向上运行切割 `video-cycle-align` 给他们一个周期长度，每个方向都转动以启动
脚踏（[LOOP） 修复](loop-repair.md) 第4节。 `video-set` 本身不在该路由上运行，因此
仅在您运行时才会发生集合的操作： `--view` 将静态视图命名为 `video-canvas`，为 `video-set`
可以保持其空间（[SECTION 1](#1-canvas--the-input-frame-decides-the-output-frame)）。 跨越边界的是 PNG、提示和
和 MP4。

```bash
sprite-gen video-canvas --still still.png --state walk --facing right --view side --out item/canvas.png --report item/canvas.report.json
sprite-gen video-prompt --direction side --state walk --facing right --no-last-frame --json > item/prompt.json
# the agent, with its ZCRE tools and grok-imagine-video-1.5: prepare_upload for item/canvas.png and the
# transfer it describes, query_zcre upload to confirm it, query_zcre quote with prompt.json's prompt and
# duration, the credits shown to the user and approved, create_generation with that quote, query_zcre
# status until it succeeds, the output saved as item/clip.mp4
sprite-gen video-frames --clip item/clip.mp4 --out-dir item/frames --spill auto --reference item/canvas.png
sprite-gen video-loop --frames-dir item/frames/keyed --out-dir item/loop --fps <fps in item/frames/frames.report.json> --state walk --cycle auto --anchor motion-auto --view side --facing right --name side-walk
# a set, once the walk is cut in every direction (each as above, in its own folder):
sprite-gen video-cycle-align --loop-dir front/loop --loop-dir side/loop --loop-dir back/loop --view front --view side@right --view back --report walk.cycle-align.json
```

用 `--anchor motion-auto` 切断步行或跑步。 这条路线上的一个夹子没有结束框架来带它
回到第一帧的大小，`motion-auto` 是测量剪辑大小的锚
并在循环搜索之前保持它
（[Section 4](#4-loop--period-first-seam-second-then-the-gait-floor)）； `video-loop` 自己的默认为
步行或跑步， `body`，没有。 跳跃不需要 `--anchor`: `motion-auto` 被拒绝的状态
不是步行或跑步的状态。 `--fps` 是帧报表自己的，从来不是手写的数字。 给出
剪辑的视图 (`--view`) 以便读取标记循环的交叉点的正面、背面或对角行走；
`video-set` 传递每个项目的视图并切割出
default.

以这种方式搜索循环的行走或运行 设置阶段是同一步 `video-set` 运行 环路被切割（`--align-cycles auto`，它的
默认）：每个方向上的一个`--loop-dir`，每个方向相同的行走或跑步，一个`--view`每个
订购，因此每个环路都以相同的脚着地开始，无论其视野如何将
分开。 一个落在两个源帧之间的帧是通过Rife制作的，在需要一个
并且没有安装Rife的情况下，命令失败； `--between nearest` 无。 一个视图不能
分开的循环 - 或者用太小的边距告诉它们分开 (`foot_why` `low-margin`) — 启动
在其较大的罢工中，并在报告的 `unnamed_feet` 下列出，其两个罢工框架在
`cycle/`：先看第一个，说哪个自己的脚着地，然后再次运行相同的对齐方式
`--foot <loop>=left|right` — 仅该环路转动以启动
(`start_foot_source: "given"`).
每个对齐循环的报告行（以及它的 `strip.json`，在 `cycle_align` 下）记录其节拍
(`beat`)：对齐的距离在他们自己的时间中移动了多远，以节拍为单位； 下
`--between auto` 一个框架 rife 无法干净地制作在其两个部分的另一个部分中再次制作
源帧或其震动由其旁边的帧共享，较近的源帧将
打破节拍； 在没有保留它的地方，循环在警告中命名。 `--view` 的循环
`back` 或 `back_diagonal` 也可用于连续两次踩踏同一脚 (`same_foot`)，
在警告中命名，其剪辑的任何其他剪辑是否会交替； `--same-foot refuse`
在改写任何内容之前停止集合（两者都解释在
[LOOP 修复](loop-repair.md) 第4节。

`video-set` 自己的对齐（`batch.align_gaits`）省略了一个名为拍摄再次拍摄的循环
`start-stop`，一个环，其切割没有见证整个循环（`cycle-unwitnessed`：它的交叉点
留在未见证的台阶上，或其切割保持 切割见证），它可以容纳半个或两个周期，
或其身体四次上升和下降的循环（`cycle-four-steps`：它持有两个循环，其中
条带数两步， 并对齐一周期，它会播放两倍的速度：它的循环保持为
切割，其余的在没有它的情况下对齐，该州的记录将其命名为 `left_out` 及其
的原因。 一个循环遗漏了一个循环，它的步进屏幕怀疑它是一个步骤，它的警告是什么
解决了这个问题（`video-loop --steps 1`），正如 `video-cycle-align` 在这样的循环上停止时所说的那样。

`video-prompt --json` 还给出了持续时间（国家自己的，如 `video-set`），剪辑
是否在画布上结束 (`last_frame`)、环形切割 (`cycle`) 和画布、剪辑、框架和带占位符的循环
命令； 正面或背面添加了 `start_still`，中间步骤的重绘 `video-set`
在其画布之前制作（`sprite-gen gen --ref`，您的图像提供商）。 `--character`、`--motion`、`--model` 和 `--body-plan` 到达
提示，到达 `build_prompt`。 ZCRE 路由支持：

| | 通过 ZCRE 的 MCP |
|---|---|
| 型号 | `grok-imagine-video-1.5` (GROK IMAGINE Pro)，仅限影像视频。 那里没有 Lite 模型，因此 `LITE_WALK_TEXT` 永远不会适用。 |
| 端帧 | 无。 `--no-last-frame` 拒绝 `video-set` 电影固定的内容——空闲、攻击、在对角线上行走或跑步 (`pins_last_frame`)。 `--unpinned` 无论如何都会拍摄一个，并带有一个警告：提示要求均匀节奏的重复（一次攻击的攻击），搜索循环而不是整个切割，并且可能无法关闭。 从侧面步行、跑步和跳跃，前后是路线。 |
| 分辨率 | 480p, 720p, 1080p. 剪辑保持画布的比例。 |
| 面向 | `video-set` 的面观不在这条路线上运行； 检查静止面 `--facing`。 |

<a name="handedness--an-item-on-one-side"></a>
### 一侧的物品

一只手腕上的手表，头部的一根别针，一个肩膀上的包：一个右侧的视野
将物品放在另一边。 镜像保持默认 — 五个视图显示八个方向 —
因为绘制左侧视图的成本再次相同。 对于必须保持原位的角色，
将它们绘制出来，并说出该项目的位置。

** 项目，一次。** `--handed "<item>=<left|right> [body part]"` 命名一个项目和角色自己的
侧面它在（`handedness.parse`; 可重复）： `"the black smartwatch=left wrist"`。 发动机工作
在每个视图中的那一侧的位置（`handedness.placement`).

**The Still.** `sprite-gen gen --direction <view> [--facing right|left] --handed …` 添加引擎的
查看句子 （`still_view_text`，一个对角线或正面绘制的）和，每个项目，
惯用语句（`handedness.text`）：该项目仅在自己的左手腕上，右手腕有
无； 那个手腕在这个视图中的位置（在图片的右侧，在另一侧）； 并且这些
句子决定了所附图片显示的一面。 侧视图或对角视图需要 `--facing`，
前视图或后视图都不需要。 使用 `--handed` 时，`--facing-fix mirror` 被拒绝，`regen` 永远不会
回归镜像一个仍然相反的重试：镜像移动项目。 不要附上
项目位于另一侧的图片 — 镜像静止图像或以错误方式绘制的侧面图片：首先使用
`handed-check` 进行检查。 正面或背面图片，项目的一侧是平坦的，是安全的参考。

一个剪辑保留了它的第一帧显示的内容并弥补了它隐藏的内容。 在
远臂，仍然画边 **双臂中的中段**，并说出你的姿势
提示符中说出姿势 引擎的句子说的是物品显示的位置，而不是角色的位置：

> 被抓住的步伐：远臂向前摆动，前臂和伸出的手臂在
> 胸前，清楚 身体的轮廓，手腕上的手表在视野中；
> 近臂摆动回过身体，显示整个

`video-prompt --json` 将此命名为 `still_needs` （和 stderr），和 `video-set` 在每个
项目的 `still_needs`，每当步行或跑步在侧视图的远手腕或手上有物品时。

没有句子静止手臂：手臂随行走。 另一只手臂被称为光秃秃的，从来没有作为
的清单，它不能穿什么——一个夹子提示，列出了把它拉到那里。

**left-facing views, draw.** `video-set --facing right,left` 对角线和对角视图
的方式， 各自仍然： `--base side@right=E.png --base side@left=W.png --base front_diagonal@right=SE.png --base front_diagonal@left=SW.png …`gen --direction … --facing …`调用
- 发动机从不将其翻转一遍。

**朝向检查。** 使用 `sprite-gen handed-check --strip <loop>.strip.png --direction <view> [--facing …] [--state walk] --handed … --marker '#RRGGBB'`，也可以使用 `--image` 或 `--frames-dir`。程序按角色身上独有的饱和色定位目标配件，例如手表表盘，然后逐帧检查位置。

`--strap '#RRGGBB' --zone TOP,BOTTOM` 添加了没有标记的项目的带：身体的那些行中的
颜色（高度的部分），侵蚀了轮廓掉落 出，更宽和
比1.6 百分比的身高和远离每个标记斑点，是
显示的另一个地方。 它是选择加入的，因为深色很常见——轮廓、帽子、腿上的运动涂片——以及
该区域是角色的手腕高度。 `--board` 绘制每一帧，其斑点（绿色为
预期，红色不）和带框，用于像素无法判断的带状：未标记的项目，隐藏在的项目
错误的手。 失败的退出代码为 1。

<a name="3-frames--extract-key-check-the-edges"></a>
## 3. 帧 — 提取、键、检查边

`ffmpeg` 每帧提取； 记录剪辑的真实 FPS（从未假设）。

从主体的色调中选择关键的
([chroma-alpha.md](chroma-alpha.md))。

该报告还携带每帧 alpha 覆盖和 **edge-contact check**，在
specks 消失后读取 top/left/right 4 像素频段中的像素为接触。 每个接触像素是
按其 *RAW* 颜色和它所在的键控框架的部分分类（它的不透明像素、角落）
加入他们，因为斑点被读取）：声明的密钥的色调家族中没有其他任何东西
它是**`residual`**（背景是哑光没有擦除）； 其他任何东西都是 **`subject`** —
连接到主体的键色像素。 他们俩
不同消息中的缺陷失败：`video-canvas` 处的仅残差接触点
（使碱基静止并再生）； 主题接触也意味着模型
紧和指向 taller/wider 画布。 当两者都发生时，消息名称两者。
`residual` 也可以在真正的受试者的抗锯齿边缘报告
触摸边缘（带有低 alpha 的按键着色的混合像素），因此“框架太紧”
剩余数较少的消息仍然是一个框架问题，而不是一个关键问题。
`--allow-edge-contact` 关闭整个检查。 `--allow-subject-edge-contact`
仅接受边缘处的主体 — 裁剪 `--fit tight` 画布选择 —
并且仍然失败，仅键到达边缘的帧，这是一个键控缺陷
无论框架。

当从拿着障碍板的画布拍摄时，`video-frames --prop-plate` 会在切换前从每个关键帧中擦除板（[Section 1](#prop-plate---prop-plate)）。

**A 绘图由自己的 Frame** 切割。 半身像或半长的图纸从
本身（它的袖子在左侧剪掉，头发在顶部）。 在其剪辑的每一帧中，
对象都触及了这些边缘，并且没有更高或更宽的画布为其提供空间。 新的默认值，`edge_policy: "border"`，
读取剪辑第一帧上的绘图自身边框（键控，其斑点被擦除）。 侧面（顶部，
左侧或右侧）是当对象的最外行或列上的像素
覆盖至少 2% 长度时的边框 （`BORDER_MIN_FRACTION`，0.02）。 放牧
边缘的股线的覆盖范围少于此； 那里的图纸切割得更多。 仅在
边缘附近的像素，在 4 像素带内但不在最外线，不会形成边框。 此读数由 `frames.extract.own_border` 使用 `FRAME_SIDES` 和 `BORDER_MIN_FRACTION` 实现。 呼吸层的 `pixel` 模式在措辞拒绝被推过边界的框架时使用相同的功能 （[呼吸](breathing.md)）。

边框一侧的主体联系人在每一帧中都被接受，无论它在哪一边。
任何一侧的主体触点仍然是夹子装得太紧而被拒绝，使用相同的
和以前一样的消息。 示例：顶部和左手左侧的胸部切割
拒绝了。 拒绝消息中的数字（最差帧的顶部/左/右 PX）现在是
边框不占用像素，并排。 所以一个呼叫者读取这些数字以选择一个
更高或更宽的画布读取需要空间的侧面，而不是边框侧面。

剩余的关键背景仍然被拒绝，除了一例外：身体的边缘哑光剪裁
松散。 将按键颜色混合到其中的细轮廓带有键的色调，因此
哑光抹掉了大部分，并且可以在头发的头发边缘留下几个像素，在它们的头发上
拥有； 按颜色读取它们是残留的。 仅当所有
这些成立：它位于边界一侧； 同一帧的主体到达那一侧的带； 整体
片段容纳少于 8 个像素（`SPECK_MIN_PX`，斑点大小）； 和作品的每个像素
位于框架主体的 10 像素（`RIM_REACH`）内。 距离计为正方形：每条路
对角线一个像素是 1。主体是框架的最大片段，将一个像素保持在
键的颜色，因为斑点通道将最大的部分读作身体。 整件作品在
中很重要：一个 8 像素的 8 像素的作品被拒绝。 角像素位于两个带中； 仅当双方
接受时才接受。

当一个边被读作边框时，`video-frames`
在报告中将一行打印在stderr上并指向`edge_border`。 已知极限：在已经是边界的一侧，
新离开框架的一侧被接受，因为从位置上不能分辨出它沿边缘移动的
。

** 拒绝运行 leave**。 现在 `keyed/` 仅在通过
那通过了。 框架在它旁边的隐藏工作文件夹中键入，重命名 `keyed/` 何时
跑步通过，然后离开 `keyed.refused/` 当它被拒绝时（通过边缘检查，或
帧以 0 % 透明度为关键）。 被拒绝的运行没有 `keyed/`，甚至没有更早的运行：
在运行开始读取剪辑时删除较早的运行。 一个通道移除
`keyed.refused/`。 报告（`frames.report.json` 或 `--report`）以任意方式编写。 由参数错误（未知标志
值，缺少剪辑）停止的运行不涉及任何内容。

<a name="3a-spill--key-colour-the-model-painted-into-the-subject"></a>
## 3A。 溢出 — 关键颜色 绘制到主题中的模型

视频模型不仅将键留在主体周围。 它将其涂成 *ONTO*
主题 — 抛光金属的绿色光泽，浅色表面上的色调。 这些像素是
不透明的，通常是来自边缘的许多像素，并且形成远大于 Chroma
发动机的捕获溢出盖（集群高达 0.5 的主题百分比）。 发动机故意单独留下一个大的
键色补丁，因为在静止状态下，它通常是主体自己的
键色材料。 在剪辑中通常不是。

静止的夹子是从定居中制作的。 `video-frames --spill` 需要：

| 模式 | 修正了什么 |
|---|---|
| `small`（默认） | 仅有小的密钥着色集群 — 静态管道的规则，字节相同的输出 |
| `full` | 任意大小的密钥色集群，包括淡色（仅颜色：alpha 不变） |
| `auto` | 密钥 `--reference`（静止）与相同的哑光 并按照 `full` 使用的阈值计算其内部密钥色调像素； A 股 ≤ 0.5 % 表示仍没有自己的键色材 → `full`，否则 `small` |

`video-set` 通行证 `--spill auto` 与每个项目的 `canvas.png` 作为参考（覆盖
`--spill small|full`），因此一个无绿色的角色会失去反射，而
性格那个 *是* 绿色保持其颜色。 微小的口音或深色、仅边缘的材料可以低于该参考测试； 使用 `--spill small` 在保存这些是必不可少的。

### Edges: `--decontam`

`--spill` 修复绘制到主题中的关键颜色； 其边缘的股线和轮廓是一个不同的问题：H.264 4:2:0 Chroma 将钥匙混合成一到三个像素宽的任何东西，在红发上留下橄榄边缘或在疏漏下变成橙色。 `video-frames` 和 `video-set` 默认为 `--decontam auto`，将每个边缘像素重新解释为本地关键背景与主体拥有的颜色的混合，并将该颜色写在像素的观察到的亮度上。 哪里 `auto` 无法运行（白键，或没有内部深度超过 6 px 的主体）和以下 `--alpha-mode brightness`，它将帧与键入的帧完全一样，并在报告中记录原因。 在斯德尔， `video-frames` 打印一行警告（和 `video-set` 将其列在 `warnings`) 当 `auto` 没有在任何框架上运行，没有跳过框架，找到关键色的主题材料，或者在哑光键入它们时将边缘像素保留在一个小的关键色部分旁边。

pass `--decontam off` 保持哑光。 方法、防护和测量：[chroma-alpha.md](chroma-alpha.md#decontam--give-the-edge-the-subjects-own-colour-back)。

<a name="3b-canvas-shape-for-raised-limbs-and-wide-costumes"></a>
## 3B。 用于凸起的四肢和宽大的服装的帆布形状

`video-set` 从州排中挑选画布，从
的房间里散步或跑步 （[Section 1](#1-canvas--the-input-frame-decides-the-output-frame)，`GAIT_ROOM`）。 两件不是跳跃或
攻击的东西仍然会留下1:1框架：庆祝活动中抬起的四肢，以及
比身体宽的服装（裙子，面纱， 持有的物体）。 两者都失败了 `video-frames` 的
边缘接触检查 — 剪辑已完成，帧被切割，运行停止在
门处。 状态表现在将 `cheer`、`wave` 和 `celebrate` 路由到宽画布上，
`video-set --shape wide` 将其强制为每个状态 批次时服装是
的原因。 一个人行走或跑步，仍然留下大尾巴或宽大的服装空间不再需要
`--shape wide`：它的正方形被仍然缺乏的房间加宽。

<a name="video-processing-pipeline-and-terminal-gate"></a>
## 视频处理管道和终端门

```bash
sprite-gen video-canvas --still still.png --state death --out canvas.png
sprite-gen video-prompt --direction side --state death > prompt.txt
sprite-gen video --image canvas.png --prompt-file prompt.txt --duration 3 --resolution 480p --out clip.mp4
sprite-gen video-frames --clip clip.mp4 --out-dir frames --spill auto --reference canvas.png
sprite-gen video-loop --frames-dir frames/keyed --fps 24 --state death --cycle once --out-dir out
```

在上面的顺序中，将 24 替换为 `fps` 值来自 `frames.report.json`。 对于批量操作， `sprite-gen video-set --end-frame` 采取 `ITEM=PATH` (e.g., `--end-frame side-death=final.png`)。 无缝门或包裹校正，Nonloop 坚持 `--anchor none` 和 `--fit state`，没有可选的覆盖来锚定。 看 [states-and-frames.md](states-and-frames.md) 对于状态表。

这提供了一个保守的几何屏幕； 视觉上检查语义姿势。

在 `sprite-gen video` 中，`--image` 是起始帧，`--last-frame` 是结束帧。 省略终端画布参数时的默认执行是默认的。 非循环剪辑缓存标识包括最终图像 SHA256； 一个更改的终端引脚缓存被拒绝，直到用户显式 `--force` 重新生成。

<a name="4-loop--period-first-seam-second-then-the-gait-floor"></a>
## 4. 循环 — 周期 先，接缝第二，然后步态地板

`--min-len/--max-len` 覆盖窗口 — 在
设置的每条路径上 Cut 的长度、步态后备、`--steps` 和一击故障转移包括； 在
之外进行切割会失败而不是被编写。

见 [LOOP 评论 ](loop-review.md)
可视化查看合同和手动覆盖。

**HELD 单元格：找到、填充、修复、再读：每个切割的默认步骤。** 相邻单元显示相同图片的剪切（显示两次或三次的帧：一个模型停滞，一个模型的速度，携带到另一个的速率 通过重复帧）在它播放时停止。 `video-loop` 读取它为它们制作的每个剪辑（循环，一次性，一次，一次返回，因此，`video-set` 的每个剪辑和来自 `video` 的剪辑的每个剪辑），并默认使每次运行 它们再次与之前的姿势和之后的姿势（`--fill-held auto`）之间的Rife的帧，切割的长度，节拍和第一个单元保持，一个静止的部分保持不动。 循环被读取为环：在其最后一个单元格上结束的运行再次朝向它的第一个单元格进行，最后一个显示第一个单元格图片的单元（剪切一个单元格太长）也再次进行，第一个单元格从未改变。 运行时间长于三个单元，在包裹中连接的运行时间超过三个单元，切割的末端播放了一次，剪切两或三（有限的动画，`held_fill.drawn`）保持拍摄，因此没有帧之间的运行 故障，或再次显示旁边图片的框架），以警告命名； a 保持运动装置列在地带的 `holds` (`{from, to, kind, reason}`) 中。 然后修复运行并再次读取切割以进行他们离开的运行，再次以相同的方式制作 (`held_fill.again`)。 报告和条带元数据记录了保持运行（第一个单元格，有多少，`keep` 保持在一个）和单元格上的姿势（`held_fill`）； 告诉对方一行：`poses/cells`，例如 `24/27` 之前和 `27/27` 之后。 在没有 rife 的情况下，电池以拍摄方式传输，并有一个警告命名运动和安装线； `--fill-held off` 像以前一样切割，没有再次读取。 行走和运行一组对齐（`video-set --align-cycles auto`，`video-cycle-align`）从帧中对齐，从不从帧中填充，并在末端填充，每个循环都以读取和填充为对齐 `video-loop` 填充一个循环，拍摄时保持为 `cycle.source/`。 在 `video-set --align-cycles auto` 中，它对齐的行程和运行方式被切割成胶片 (`--fill-held off`)，因此它的环路在对齐之前永远不会被填充； 当有人使用默认填充运行 `video-loop` 并随后将循环与 `video-cycle-align` 对齐时（不是通过 `video-set`），`video-loop` 已经填充了这些循环。 当 `video-loop` 以剪辑的速率（无 `--out-fps`）在一个循环中再次使 HOLD 单元格出现时，一旦填充的切割通过每个门及其 GIF 和 WebP，它就会第二次使用剪辑的帧 `--fill-held off` 并保持在它旁边的 `cycle.source/` （报告中的 `cycle_source`），因此 `video-cycle-align` 从 `cycle.source/` 对齐 剪辑的框架（在其他地方对齐时携带 `cycle.source/`；只有在缺失的地方才会再次从剪辑框架中剪切 `video-cycle-align`）。 要求高于其剪辑速率（24 fps 剪辑上的 `--out-fps 60`；对齐集合的 `video-cycle-align --out-fps`）由帧之间的帧组成，从不再次显示帧（[LOOP 修复](loop-repair.md) 第7节。

** 基本周期：记录，从不切割像素的字。** 重复每个
P 帧的运动每 2p 重复一次 好吧，2p 可以是更好的重复：一个剪辑在两张上绘制的剪辑（一个新的
每隔一个帧绘制一次），它的周期是奇数个帧，显示每个周期的半个图
离开之前，所以轮廓下降 比 1 个更深的两个循环，
上方的最小值是两个循环。 单独播放，循环很干净； 重新采样到其他环路
保持一个循环的集合的长度（[LOOP 修复](loop-repair.md) 第4节） 速度。

发动机不会将其缩短。 半个步态循环，双腿回到原位，近距离交换
； 两条腿画的相似（一种颜色的裤子，白色的毛皮），一步
和一个真正的循环半幅图是 ** 相同的图片**。 所以
`video-loop` 缩短了它总是削减的时间段，只有 **records** 它的一半或三分之一显示
(`cycle.fundamental`, `sprite_gen/video/period.py`).

**a 在步态地板下切割是一步：剪辑被要求两个，切的被命名为半步
给它没有。** a 在偶数步的步骤中行走或运行循环——两个，一个周期； 一个
步的循环每次回合都在同一条腿上前行。 步态楼层 (`LoopProfile.min_seconds`: WALK 0.6 S,
RUN 0.35 S) 是一个周期为 1 步的持续时间。 半周期后卫在
中读取它的整帧，圆形，以在候选中进行选择：在 24 fps (0.33 s) 处进行 8 帧长的运行切割。
此类周期性切割（`--cycle auto` 或 `periodic`），其步数不计数 — 无 `cycle.steps`：不是
剪辑的 交叉点、`--steps` 或保持侧的两个长度——是一步。

在 `--anchor motion-auto` 下被切割两个长度，夹子说它容纳了两个
(`loop._two_lengths`)。 一步，腿又回到了原位，换了个地方，把
两个都画得一样（一种颜色的裤子），轮廓重复； 身体的转身，
的阴影和衣服的褶皱只回来了两步。 所以每个长度[2l − 1, 2l + 1]
（在显式中 `--min-len`/`--max-len`) 被切割为 `--steps 1` 切割它，并且关于每个 cut 的包裹
（它的两侧的两个帧， `TWO_LENGTHS_AROUND`) 拍摄时的帧在
在一根长度上，相同的框架（`two_lengths_on`)。 最接近的 **0.85**
（`period.STEP_RATIO_MAX`，步进屏幕的比例为相同的比例，屏幕显示的比例相同 在
整个剪辑上，在接缝门和接缝
POP 门的位置进行，就像它们将循环一样； `cycle.steps` 为 `{"COUNT": 2, "BY": "两长", "first_cut",
“窗口”}` and `循环。two_lengths` records `first_cut`, `试过了` (each length's cut: `近`, `一、
`ratio`，或为什么没有读取，`cut`和`taken`。 帧被读取为拍摄，而不是在搜索的
距离：分析画布通过其读取的漂移移动每一帧，一个垂直的斜率在夹子上，
和一个被打开的框架倾斜的斜率比相距一步更远的帧
身体在原地运行的位置，因此两个长度读取都没有。 一个漂移 剪辑确实只行走
在更远的地方读得更远：它保持一步，从不加倍。
如此选择的切割然后像其他任何人一样（`loop._witnessed`，docs/loop-repair.md
第 3 节，“步数”）。

a 剪辑没有两个 - 两个长度在不近处，一个长度在同一张图片上，没有
切割的窗口，一个不会通过它的大门 - 并且任何其他锚点下的切割都保留为切割，记录在
`cycle.half_step`（`rule`、`state`、`seconds`、`gait_floor` 秒和帧， `why` 步骤是
不计数，`two_steps`：剪切和夹子是否固定，`two_lengths`：为什么剪辑给出
无）并在警告行中命名（`loop.half_step`，`HALF_STEP_RULE`）。 `--steps 1` 切割两个长度
long.

** 在搜索或 cut** 之前保持大小（默认为 `--size-hold auto`）。 从它的第一帧拍摄的步行或跑步剪辑通常在播放时通常会增长或收缩，因此在第一帧之后的一个周期不是第一个的大小，并且环路会弹出。 在 `--size-hold auto` 下，使用 `--anchor motion-auto`（在循环搜索之前）自动行走或运行切割或使用 `--cycle fixed` 手动切割任何锚（在读取切割之前，在整个剪辑上） 第一帧的尺寸。 当剪辑的高度在剪辑上变化 1% 或更多时，读取一个周期，框架会缩小到第一帧的大小。 在保持尺寸和脚部爬升或下沉的第一帧高度的 1% 或更多的情况下，框架也会移动，因此它们的脚站在第一帧的行上。 这可以阻止后退的步行在包裹处的跳跃移动到位：运动锚的精细搜索在 28 排内修正了在切口上方的爬升，但当脚爬得比这进一步爬得更远时，车身锚只会侧向移动框架。

切割的接缝和步数是在保持的框架上测量的。 仅在切割本身显示变化的情况下举行固定切割，将切割的每一帧与剪切长度的框架一周期进行比较，或者，在剪辑在该框架之前结束的地方，与框架提前一周期，并且脚仅在切割显示它们移动的地方移动。 如果剪辑没有显示变化，则按拍摄方式进行剪辑，报告说明原因。 报告记录 `size_hold` 以 `padding_ltrb`，记录 `size_hold.feet` 保持大小时，还记录 `size_hold.cut_frames` 在固定的固定切割上。 用 . 固定剪切 `--anchor motion` 记录移动的目标框 `size_hold.anchor_regions`。 下自动搜索 `--anchor body`, `feet`，或 `none`, `--cycle pinned`，不举行步行或跑步的州削减。 `video-loop-repair` 通过这些动作再次按住它们来恢复从其源帧的固定切割（没有它们的报告，来自 3.1.0，未恢复）。

在固定切割上传递 `--size-hold off` 可使已拍摄帧像素保持像素并记录 `size_hold: {"applied": false, "why": "--size-hold off"}`。 在 `--anchor motion-auto` 下，`--size-hold off` 会首先搜索拍摄的帧，但如果第一次搜索没有发现循环，步态后备仍会缩减 3% 或更多的大小变化，脚离开拍摄并再次搜索。

**A 导入被排除在Search**（步行和跑步，`--cycle auto`或`periodic`）之外。 视频
模型可能会在剪辑的第一帧中重新构造一个小对象：身体在半秒内增长（或收缩）第三个
或更多，然后以其新尺寸行走。 它发现了什么，它拒绝了什么，在剪辑自己的帧编号中说：
一切 `start` 和 `context_pair_range` 在报告中 `cycle`，也拒绝了候选人，所以削减了
(`--cycle fixed --start`) 是它们命名的帧。 切割 调用方名称 (`fixed`, `pinned`) 是来电者的帧，是否导入。

** 车身转弯被切割 搜索避免。** 一个视频模型被要求以静止的角度行走的视频模型有时会在剪辑内转动身体：后对角行走转为 全后视图半和后。 一个环在转弯处切割的身体摆动着身体。 每次使用 `--anchor motion-auto` 步行或跑步都会读取每一帧以查找转弯。 当另一个窗口容纳一个循环时，没有切割保持转弯框架的窗口。 搜索以 `the body turns (clip frames a-b)` 的原因拒绝该窗口。 保留转弯的夹子交叉处的两步切割被省略（`step_count.turned_out` 计算它们），保持侧的窗户长度也长了两个。

读数（`torso-side-v2` IN `sprite_gen/video/body_turn.py`）读取每个帧的躯干对着剪辑的第一帧：静止的剪辑是从一个站立的姿势。 无论剪辑是否在导线上打开，视频模型在第一帧上将静止图像重新构图到行走的大小，切割搜索会将其重新构图。 它在导入后的第一帧中不读：该框架是步幅的姿势，步行会在半个周期内绘制步幅的镜子，因此，合成行走不转，与之相对，每步大步都读一个转弯（最起码） -0.34)。 对照仍拍摄的小号，相同的合成步行（其大小由0.6拍摄的前8帧）至少在不转动的地方读取+0.87（+0.92 导入）； 翻转帧 30 到 40，它的翻转帧从 32 到 38，与没有引线的帧相同，最小 -0.71 (-0.63 没有引线)。 0 下 4 帧的转弯，从 8 个位置绘制（从镜子上方的镜子 8 到 15、10 到 17、12 到 19、14 到 21、16 到 23、20 到 27 的帧上方， 24 到 31 和 30 到 37），每个帧都读取了相同的 4 帧，并使用引线进行了读取（帧 10 到 13 用于在第 8 到 15 帧上绘制的转弯，依此类推）； `torso-side-v1` 读了 8 个中的 7 个，而不是在第 10 到 17 帧上绘制的 7 个，无论是带导入还是没有它。 躯干作物从脖子的半身下移，以头部的中心为中心，与第一框架的躯干一样宽。 在`torso-side-v2`中，每个帧的箱顶和蒸馏器的躯干宽度在指定的绑定`MASS_SHARE` = 0.01下按质量读取，与Speck绑定相同的百分之一 `sprite_gen/video/frames.py` (`SPECK_MIN_FRACTION`)。 盒子的顶部是在其上方百分之一以上的框架实心像素的行中，并且从静止躯干行的列中读取头部的中心宽度（裁剪的宽度，为每一帧保留） 百分之一的行在它们旁边的实心像素。 在 `torso-side-v1` 下，盒子从框架的最顶部实心像素和躯干行最外层的宽度处运行，因此一块与身体分开的部分移动了它们：在合成步行者上，一个 3 px 的斑点在头顶上 10 框架读取这些帧的转弯，头部附近的 6 px 斑点读取转弯，头部旁边的 6 px fleck 单独读取整个夹子的转弯（第 1 至 72 帧），一个装饰物在头部旁边松动 转动行走，从头部上方的 30 到 39 帧上的天线也隐藏了转弯。 `MASS_SHARE` 失误：在 0.005 头顶上的天线（1px 宽和 31 px 高，0.008 的 Walker's 像素，从头部上方的头部切开） 30 到 39）在盒子上方，步行每步读取一个转弯（第 14 至 22、37 至 46 和 62 至 70）； 在 0.008 和 0.009 上，没有合成读数变化； 在 0.011 上，带有 70 px 尾部的前步行者从较早的帧中读取了其转弯之一； 在 0.0125 上，30 到 39 帧（49 像素）的头顶上的 7 个 PX 斑点不再位于盒子的顶部，并且其帧显示没有转弯。 在测试套件的 42 个命名步行者中，`torso-side-v1` 读取 8 个错误和 `torso-side-v2` 无，并且跨越 186 个放置 3 px 斑点的 3 像素斑点，沿帆布顶部的任何位置，带有天线或 Whisker 在 30 到 39 的框架上松散，`torso-side-v1` 在 34 处读取转弯，`torso-side-v2` 为无。 盒子的底部是框架的最后一行，正如 `torso-side-v1` 所读到的：盒子的一端没有按质量读取。 腿交叉的地方每一个跨步，它们都将像素放在彼此上面，并且底部按质量读取（在其下方有百分之一的框架实心像素的行，当读取的时候）与它们一起上升：在导入行走中，在它的最后一行的大多数帧中的实线行上的行 和腿交叉的地方有 3 排，用它移动作物的行； 无论哪种方式，步行者翻转第 30 至 40 帧，以及从 8 个地方绘制的 4 帧转弯，带导入和没有引线的行者，读取他们在相同框架上的转弯。 颈部是第一帧中最窄的行，在其高度的 10% 到 55% 之间，占领带上的最顶部行。 一个没有脖子比它的头部窄的身体（一个引擎盖向下延伸到肩膀）在该范围的顶部有最窄的行，因此它的作物握住了头部和胸部，它们随身体转动。 在一个合成的连帽助行器上，脖子的高度是 0.11 的高度（范围的顶行），它的转弯读作有颈部的步行者（至少 -0.67； +0.91 不转的地方）。 每个作物都以头部的中心为中心（`HEAD_CORE` = 0.5）：身体顶部 15% 的实心像素的中间，现在仅占据这些行的列 `HEAD_CORE` (0.5, 一半) 最完整的列的实心像素，因此在头部旁边的一个 6 px 或一个剪裁的装饰物不算在内。 在 0.3，在静止计数中，一个 6 px 斑点在头部旁边的柱子，静止器的中心移动 1.5 px； 在 0.35，装饰品的柱子在头数旁边松动，它移动 0.9 PX。 每帧在 `TOL` 内的最接近的静止位置读取时（在下一段中描述），Fleck 的行走仍然显示没有转弯，装饰行者仍然读取其对帧 32 到 38 的转弯。没有合成。 Walker 的读数随着 `HEAD_CORE` 的变化而变化，从 0 到 0.9（该套件的 42 个名为 Walkers 和其他 27 个合成步行者）。 在命名的绑定 `HEAD_REACH` = 0.3 下，该中间现在在身体高度的 `HEAD_REACH` 内的像素上再次读取，直到它沉降； 这些行中没有像素位于更远的地方，中间是像以前一样的普通质量中心。 一个部分在头部（它自己的节拍上的一个尾巴，一个固定的道具）在每个秋千上拉动一个普通的大众中心，然后将躯干解读为随之转动。 测试套件的侧行走者在 45 帧节拍上带有 60 像素的尾部，每次挥杆时都会读取转弯（最少 -0.19）； 使用 `HEAD_REACH` 读取无（最少 +0.11）并像以前一样被切割（在其上，0.3 读取无转弯和 0.35 秋千）。 在这些行的 `HEAD_REACH` 中没有实心像素的地方，顶部的部分分开在中间的两侧（一个支柱与头部相距高，与它分开，或者任何像素太小而无法放置在附近），顶部不知道哪个 部分是头部，所以帧不被读取：它的`side`为NULL，`body_turn`增益`unread`，`{frames, why}`的列表 到），虽然第一帧未读取的剪辑记录 `read: false`、`why` 和 VERDICT `not-read`，但在没有读取的情况下对相同的剪切和字节进行一次剪切搜索。 最大的部分不是用于头部，因为一个支柱可以权衡头部的作用：测试套件的合成步行者在它旁边（它的头部高度和它的手柄上的装饰物），装饰品和头部容纳相同数量的实心 那些行中的像素，每行513，中间落在它们之间，并且它的39.6 px中没有像素（132像素主体的0.3），以道具为中心的裁剪将显示身体 不做，切断搜索会从切割中留下，否则 `--body-turn refuse` 会拒绝。 读数不会选择任何内容的所有其他地方也没有被读取，从不读为0并且从不以中间为中心 没有像素保持：第一帧的躯干行没有实心像素（身体上方的部分位于盒子上方，因此它最窄的行位于间隙中；在合成步行器上 头顶上方 240 像素的三角旗，脖子上写着 0.11，从那里的一半盒子是空的）； 无宽的作物（一列宽在头部中央下方的躯干，或一像素高的主体）； 一种没有任何东西的作物，它会读到 0，一个躯干就像它的镜子一样接近静止； 和没有框架的剪辑； 一个没有被读取的帧结束了一系列转动的框架，就像一个没有身体的框架一样。

每个作物的轴是头部中心列的中间（C 列跨越 C 到 C + 1）。 作物的边缘位于它们落在像素之间的位置：裁剪从周围的框架中重新采样，并围绕轴镜像。 一个身体是它自己的镜子，它的头像它的头像它自己的中心落在任何地方：步行者把所有的东西都拉成一个灰色（它的轮廓，它自己的镜子，它在第 150 列中间的镜子）读出它的头部和肩膀和它的躯干 0.000000 离开他们的镜子。 `torso-side-v1` 将盒子的每个边缘四舍五入到整个像素，并将裁剪围绕盒子的中间，列的边缘，半个像素偏离轴：在一个灰色中，头部和肩部放置 0.050 离开他们的镜子和躯干 0.028, 侧轮廓不显示的一面。 以其自己的语气静止读数 0.102 关闭它的镜子（`torso-side-v1`: 0.146)。 静止和每一帧也被读到头部轴的任一侧的轴，因为头部的柱子各占满列像素的一半移动头部的中心：一列3 px宽和12 px 高，6 px 向右 头部和顶部下的 2 行（36 px，在步行者的百分之一下；它的每列容纳头带的 19 行中的 12 行），将其移动到 1.4 PX。 单独阅读中心， `torso-side-v1` 在静止翻转的第 1 到 72 帧中阅读带有该列的步行（至少 -0.14），随着列入行者的第 30 到 39 帧的列转到那里（至少 -0.18). `torso-side-v2` 无转（最少 +0.64 和 +0.83），翻转 30 到 40 帧的相同步行者读取他们对框架 32 至 38 的翻转。在同一位置的 6 px 正方形静止保存在每列的 6 行中 `HEAD_CORE`，不移动中心； `torso-side-v1`，将头部的中心读取为普通的质量中心，将其翻转到第 1 至 72 帧（至少 -0.14)。 与剧照中心阅读 0.25 无论哪种方式都关闭 1 像素，步行读取无转弯和无框侧移动 0.07 （最多 0.062, 在 0.5 像素）； `torso-side-v1` 阅读步行转身 0.75 px 右（最少 -0.06)。 除了围绕头部轴的作物外，每种作物都围绕轴切割 `STEP` (0.25 px) 分开它的任一侧，每个边都像裁剪一样宽。 `GUARD` = 2.5 PX：围绕轴的静止器的头部和肩部被围绕着每个轴的镜子读取 2.5 的px； 他们的一方（`still_side`，一面 `SIDE_SHOWN_MIN` bounds) 是 1 减去这些相关性中最大的 1，它们离最近的镜子有多远。 `TOL` = 2 px：静止器的躯干围绕其头部轴的 2 px 内的每个轴裁剪，并围绕每个轴进行镜像。 每一帧的躯干，围绕着它自己的头部轴，被读到剧照的躯干上，在它们最近的镜子上被读到： `side` = (v.s - v.m) / (1 - s.m), v.s 是其与这些作物的最大相关性，而 v.m 是这些镜子的最大相关性，而 s.m 是具有这些镜子的 Still 躯干作物中最大的 - S.M 是报告的 `torso_still_side`)。 在 `GUARD` 从 0 到 2.0，步行者从后面看到正方形，3 x 12 px 列 6 px 的头部右侧是静止的谎言 0.093 （在 2.0) 到 0.256 （在 0）离最近的镜子，在 `SIDE_SHOWN_MIN`，所以静止被阅读，但它的行走是谎言 0.000 在中位数（`walk_side`)，在 下 `WALK_SIDE_MIN`，所以剪辑不被读取； 以 `WALK_SIDE_MIN` 同样设置为 0，它读取的是 turns not not （帧 15 到 21 和 39 到 43），这些值的每一个都 在 2.25 静止的谎言 0.075 关闭它最近的镜子，没有被读取。 在 2.5 它谎言 0.060 关闭它，在 3 和 4 0.053，不读。 在 `STEP` 1 px 仍然存在 0.093 关闭它最近的镜子并被阅读，但它的行走在于 0.000 并且剪辑未被读取； 以 `WALK_SIDE_MIN` 在 0 时，它还显示匝数（第 3 到 9、27 到 32 和 51 到 57）； 在 0.75 静止的谎言 0.075 关闭它并且不被读取； 在 0.5 在它下面也没有被读取。 在 `TOL` 0，在第 30 到 39 帧旁边的头上带有 3 x 12 或 2 x 18 px 列的导入助行器读取第 30 至 39 帧的翻转（至少 -0.26 使用 3 x 12 像素色谱柱， -0.25 与 2 x 18）； 从 0.5 到 4 它读取无。 边距 `TOL` 2：每帧的头部中心但静止距离相同的距离，导入行者首先读取转弯 3.75 PX 右侧（第 1 至 4 帧），以及带有 60 px 尾巴的侧行者及其手臂 3.25 px 左； 在 `TOL` 1，在 2.5 和 2.25 PX。 仅读取蒸馏器的中心，就没有合成步行者以 4 像素的速度读取转弯。

每一帧的 `side` = (v.s - v.m) / (1 - s.m)，其中 v 是帧的裁剪，第一帧的和 m 第一帧的镜像是关于头部的中心（每个单位的亮度 alpha 和 阿尔法）； V.S 和 V.M 各自在第一帧的躯干作物上取最大值，并在其头部轴的 `TOL` 中的轴上进行镜像，而 S.M 在第一帧的最大自身作物中使用这些镜子。 值 1 表示躯干显示静止显示的一侧； 0 表示它与镜子一样接近静止（从后面或前面看到的正方形物体）； 在 0 下表示它面向蒸馏器的镜子。 步行改变的姿势移动两个相关性； 一个转弯将它们分开。 每个剪辑仅针对其自己的第一帧读取，而不是针对指定的运动或方向。 四个命名的模块常量定义报告字段 `bounds`，边界是否读取剪辑以及什么算作转弯。 `SIDE_SHOWN_MIN` = 0.08 设置 Still 的头部和肩部（其身体的顶部 45%）远离他们最近的镜子 `GUARD` 完全可以读取剪辑。 在它的下方是正方形的（正面或背面），并且饰面没有被读出，因为后面的步道的远处将它的躯干放在靠近镜子的每一步。 关于他们最近的镜子，在一个角度看到的合成步行者 0.090 或更多的东西（连帽步行者 0.090，导入行者 0.098，平原行者 0.102, 带有 60 px 尾部的侧行者 0.397); 沃克从背后看到的广场 0.0002 关闭它，并在其头部旁边有一个 36 px 的部分（一个 3 x 12 或 2 x 18 px 列，或 6 x 6 px 正方形，与头部或 6 px 相靠，在任一侧） 0.049 于 0.060。 在 0.06, 读取 3 x 12 px 列 6 px 的正方行者的静止位置，但它的行走不是； 在 0.095 连帽行走者没有被阅读。 报告字段 `walk_side` 在 `body_turn` 和绑定 `WALK_SIDE_MIN` (0.045) 门前或后行走，他们仍然孤独地显示一面。 对于蒸馏器之后的每一帧，它的头部和肩部（身体的顶部 45%，裁剪它的头部与蒸馏器的裁剪一样宽）与蒸馏器及其镜子进行比较。 `GUARD` (2.5 px) 蒸馏器的中心中心，靠近镜子的静止位置 (v.s - v.m)； `walk_side` 是每个帧的静止后的读取帧的中值，不包括任何翻转的帧 `HELD_MAX` (0.5 % 的绘图最后计算了实心像素，因此每幅图纸都计算一次。 方形行走的每一帧都位于静止镜的附近，因为它的框架半大步位于静止位置附近，因此每帧的中值都倾向于夹子比另一个的步幅更长的步幅：对于从后面看到的合成步行者，它仍然占据了 6 帧 迈进它的步伐（静止 0.148 离最近的镜像），每个步幅的前半部分的每张图都保持了 3 帧和第二个半帧的每张图 1 帧（147 帧），每个帧的中值都位于 0.075 (0.074 在它的头部旁边有一个 36 像素的作品），在 `WALK_SIDE_MIN`和剪辑被读取，在 19 至 29、67 到 77 和 115 到 115 到 115 到 125 的转弯时，没有警告线，而没有警告线，而对每幅图纸进行一次计算，它的行走就在于 0.000，在 ons 上绘制，它不被读取，带有警告行。 一个剪辑通过编解码器和键控来读取，它们几乎没有保持固定的框架：当同一个步行者（仍然占据 6 帧的步幅时，每个步幅的前半部分的每幅画都保持 3 帧和每个 1 帧的后半部分， 147帧）在CRF 0、18、23和28处通过libx264，并通过 `video-frames`'键控，其74帧中最多有2个返回与之前相同的像素， 其余的高达 0.9 % 的实心像素翻转（在 0.5 % in 99 中的 99 中，在 CRF 23 上，libx264 的默认设置）。 在不同的像素处再次计数，它的行走是 0.076 到 0.083 ，它读到它不做的转弯，而在 `HELD_MAX` 下计数一次，它最多位于 0.013 并未读取。 与绘图相对应的次数计算，每次将 `HELD_MAX` 移动到上次计数时，都会计算一个大或慢的身体。 合成行走者一步一步，每幅画都在 0.4 百分比前帧的实心像素：从后面看到的正方形（它仍然把 6 帧放进它的步幅）它的 `walk_side` 位于 `WALK_SIDE_MIN` 下，它没有被读取； 以一个角度看它的 `walk_side` 位于 `WALK_SIDE_MIN` 上并被读取。 合成步行者的绘图翻转了 1.9 % 或更多的前图中的实心像素，除了带有 70 像素尾部的前行走线（一张图中的0.44 %，另一幅图中没有） 无论哪种方式； 它的 `walk_side` 从 0.013 移动到 0.000，所以现在合成广场走在 0.000上。 仍然经过 `SIDE_SHOWN_MIN` 和 `walk_side` 之间的位置 -0.045 和 +0.045，步行是正方形： `read` 是 false, `verdict` 是 `not-read` (`why` 开始“行走是正方形”），并且循环被切割，因为单独搜索切割它。 在 `--body-turn warn` 和 `refuse`, `video-loop` 下，打印一条警告行“video-loop：警告：步行读取正方形显示一侧的静止图像（still_side”），给出静态的一侧和 `walk_side`，命名它可以是什么（前部或后部行走，或在大部分行走中转动的身体，面对相机或镜子），说明其正面没有读取，并以“检查环路的面向”结尾； `body_turn.square(reading)` 返回此文本或无。 `TURN_SIDE_MAX` = 0 将任何低于 0 的帧标记为转动。 `TURN_RUN_MIN` = 4 需要连续 4 个转动的帧或更多帧才能计为转弯。 回合以帧为单位，在剪辑播放它们的时间，而不是在图纸中：两人的步行距离与绘制的轮廓一样长，在图纸的一半中。 较短的倾角是步行者自己的。 一个合成的步行者对着它的镜子连续 3 帧显示甚至没有转弯 0.61 在 0 以下； 连续4帧读取一帧。 一个没有转弯（或一个未读）的剪辑被搜索一次，与以前完全一样：相同的剪切，相同的字节。

在没有转弯的窗口中，没有窗口保持一个循环，标志 `--body-turn` 决定结果。 在 `warn`（默认值）下，搜索再次像以前一样运行，并且之前的剪切保持一条警告线，其中包含命名转动的帧、最少的读数及其帧、绑定、切割和它所持有的转弯帧的警告线。 在没有切割的情况下，剪辑被拒绝之前被拒绝的词（`video-loop: no periodic cycle found`），在命名转弯的警告行之后。 与旧的拒绝线相匹配的应用程序会不断匹配它们。 在 `refuse`（需要 `--anchor motion-auto`）下，剪辑被自己拒绝，第一行运行打印：`video-loop: the body turns in the walk`。 这条线将转动的框架命名，最少的阅读和它的框架，绑定，没有将这些框架排除在外的切割包含两个步骤重复（或者，找到了保持转弯的切割，哪个切割和哪些框架），以及将其再次拍摄的处方，将躯干和臀部保持在 还是角度。 什么都没有交出； 该报告是用 `status: failed` 编写的。 应用程序生成器可以将重拍规则（例如 `loop-body-turned`）附加到此拒绝线。 在 `--anchor motion-auto` 下步行或跑步的每份报告都包括 `body_turn` 字段：`reading` (`torso-side-v2`)、`bounds` (四) `reference`（0：读取的帧，剪辑的第一个，导入与否），`still_side`，`walk_side`，`read`（真或假）， `why`（未读）、`neck`、`torso_still_side`、`side`（每帧读数）、`turns`（每个 `{from, to, least, at}`）、`mode`（`warn`或`refuse`）、`verdict`、`refused`（拒绝多少个窗口） 对于它），`cut`（`frames`，切割的第一个和最后一个剪辑帧，以及它所持有的转动帧的`holds`），`avoiding`（搜索的 拒绝回避的搜索没有找到任何东西），以及 `unread`（`{frames, why}` 的列表，每个原因与它适用的帧，仅出现在至少一帧未被读取的地方）。 `verdict`是`none`（读，无转）的之一，`not-read`（正方形，与显示侧的静止图像的正方形的行走，没有主体的第一帧，或第一帧 读取无法读取（没有头到中心，它的躯干行没有实心像素，或者没有宽度或没有宽度的裁剪），`clear`（一个转，切割不保留任何东西），`avoided` （窗户被拒绝转弯，切掉它，`kept`（没有转弯就没有切割；保持一个循环；保持切割，警告），`unfound`（没有循环的循环或没有它；拒绝，如前，拒绝， 警告），或 `refused` (`--body-turn refuse`)。 该命令的 JSON 摘要获得读取转弯的 `body_turn` (`verdict`, `turns`, `cut`) 的位置。

它看不到的内容：
- 一个正方形（正面或后面的步道）没有被读取，因此看不到转向对角线的正面或后面的步行道。
- 走到静止镜上 大约一半的框架位于镜子附近的镜像中，没有被读出，并带有警告线：合成行走者在其 73 帧中的 39 到 41 处转向镜子 他们的中间（38 到 41 连帽），即 52% 到 56% 的夹子； 超过 38 或更少（37 连帽）或 42 或更多，转弯时读取它。
- 每24 帧周期（58 到 67 %）的 14 到 16 帧的行走的行程不读，带有警告线； 超过 13 个或更少的内容被读取。
- 走到正方形并保持在那里（转身面对相机并走向它，或转身停留）的 73 帧中的 41 或更多帧（56 % 及更多；40 或更多；40 或更多；40 或更多；40 或更多； 连帽）是一个方形的行走在它的框架上，没有被读出，带有警告线； 例如，步行者在第 24 帧处转动并保持在末端（49 帧）的是 0.006。
- 仅在绘图的 `HELD_MAX` 下最后计数的实心像素翻转下方的情况下对帧进行一次计数。 剪辑在自己的绘图中播放较慢（未固定）的步幅的一部分，或在 `HELD_MAX` 上的噪音下保持框架（在 CRF 28，一些合成行走者的握持框架下），逐帧计算，因此正方形步行 以这种方式播放的是朝向该部分的中位数的蒸馏器的镜子； 在 `WALK_SIDE_MIN` 上，它被读取并读取它不产生的转弯。 并且在绘图的 `HELD_MAX` 下翻转的图纸（大步或慢速步行者在其大步转弯处）被绘制为保持的图纸，不计数。
- 一个浅转弯：每条步幅向侧面转动的四分之三步行道为浅，4 帧以下的下降，或不低于 0 的一侧，是步行者自己的。
- 它不在没有的地方走一走：转弯前的帧也不重复，避免转弯发现没有循环； 读数会改变给出的原因，而不是结果。
- 一个身体的高度在其高度的 10% 到 55% 处是腰部（没有脖子和头比它的腰部窄），它的作物从腰部开始； 没有这样的身体被测量过。
- 一个唯一的侧面区别是其摆动臂的车身，对称对称的头部（测试套件的合成侧行者，头部中心两侧的两个手臂，一个音调分开） （最少-0.50，每半个周期），因为它的步幅是它自己的镜子。 每个窗口都有这样的转弯，因此 `warn` 保持搜索之前的切割，字节为字节，但 `refuse` 会拒绝它。
- 一个剪辑，它的第一个框架包含一个与头部一样高的支柱并与它分开的部分（或身体上方的部分在其躯干行上）根本没有被读取，因此看不到它的转弯。
- 一块在身体百分之一以上的一块被读作身体自己的：头顶上的 7 像素斑点 30 到 39（3849 像素步行者的 49 像素） 并且这些帧被读作转弯，如 `torso-side-v1` 下。
- 盒子的底部是最后一排：脚下的一块分开的盒子将盒子向下延伸到它。 在某些帧中（3 到 10 像素正方形，脚踏踏板下方 1 到 45 像素，在 30 到 39 帧），盒子向下延伸到它，没有转弯。 在脚下足够远的地方（从大约 25 px 下方，距离取决于作品的尺寸，在合成步行者上），剧照的躯干读作自己的镜子，并且没有读取夹子（判决 `not-read`，切割为 单独搜索将其削减），如在 `torso-side-v1` 下。
- 颈部在其高度的 2% 分开时读取颈部：较高或较短的像素可以将颈部移动到该网格的一步，并且每一帧的躯干都与它一起排列。
- 一块在蒸馏器的头部和肩部（它的头或手臂）旁边的一块可以使夹子未读：身体百分之一以下的碎片（一列或一排 1 或 3 像素宽、近正方形、L 或对角线； 12， 24、36 或 38 像素），放置在头的行中的右侧或左侧（相对于它或分开），在头部（对着它、分开或在它的角落）、在颈部或手臂旁边，在静止的情况下，在每一帧中 但是，在四个不转动的步行者中，每个行人中的静止或框架 30 到 39: 957 位置（普通步行者、导入式步行者、带罩的步行者和带有 60 像素尾巴的侧行者），每个人的位置 当键控擦除它们时，框架的碎片首先被删除（`frames.drop_specks` 及其默认值）。 在每帧的百分之一下方的作品中，它们被键控（863、372、808 和 148 个位置）绘制并留下，没有一个转弯； 11、1、22 和 0 将夹子留在静止位置，每块静止点中的一块，头部的 6 或 20 像素（34 中的 21 个）或手臂 (13) 旁边，将静止器的头部和肩部放在下面 0.08 关闭他们最近的镜子。
- 由于头部旁边的一块而仍然显示一侧的前部或后部现在没有被阅读。 此案例由 `WALK_SIDE_MIN` 关闭：当 `SIDE_SHOWN_MIN` 降低到 0.06（或 `GUARD` 设置为 2） `STEP` 为 1），但它的行走不是（`walk_side` 0.000）； 只有使用 `WALK_SIDE_MIN` 也在 0 处读取转弯（帧 15 到 21 和 39 到 43）。 在仍然经过 `SIDE_SHOWN_MIN` 的情况下，步行是正方形的，`video-loop` 在 `--body-turn warn` 和 `refuse` 下打印一条警告线，开头为“video-loop： 警告：行走读成正方形，显示一侧（still_side”并结束“检查循环的面”，给出静止器的一侧和 `walk_side`，命名它可以是什么（前行或后行，或身体） 这在大部分步行中转向，面对相机或镜子），并表示它的正面没有被读取，而切割及其字节仍然是搜索所造成的。
- `GUARD` 和 `TOL` 是帧的像素，而不是身体的共享。 普通步行者绘制的 1.5，2 和 3 倍大，3 x 12 px 的柱子在其头部旁边绘制的大倍数（在每个尺寸的百分之一下）： 柱子移动头部的中心 1.8、2.7和4.0 PX，行走读数无转，最少+0.78，+0.44和 +0.31（没有列+0.85，+0.92和+0.94）； 翻转 30 到 40 帧，每个帧都读取其对帧 32 到 38 的翻转。较大的主体的边缘变窄。
- 超过 447 个合成匝数 6 到 12 帧（从第 4 帧到 62 帧；在一帧、两张和 8 帧导入之后）， `torso-side-v2` 读取每一帧 `torso-side-v1` 读取为转动，在相同的帧或更多帧上，以及 14 圈 `torso-side-v1` 不读； 54个剪辑读取其他帧 `torso-side-v1`，并且没有剪辑在哪里 `torso-side-v1` 读到一个转弯 `torso-side-v2` 没有。 这 54 个剪辑中的每一个都被剪掉了 `video-loop` 下 `--body-turn warn` 每次阅读： 37 避免他们在两者下轮流（判决 `avoided`); 13 在哪里 `torso-side-v1` 读无转 避免转弯 `torso-side-v2` 阅读； 3 是 `clear` 在两者下； 1 在哪里 `torso-side-v1` 读不转是 `clear` 转弯 `torso-side-v2` 读。 没有任何削减 `torso-side-v2` 握住一个框架 `torso-side-v1` 转身看下去 `torso-side-v1` 离开，没有剪辑从 `avoided` 或 `clear` 于 `kept`, `unfound` 或 `refused`.

大门，全部失败：无周期（配置文件，低于记录的`periodicity_min`），环缝比`--seam-max`（2.0），GIF/WebP重新打开和检查 （帧数，`loop=0`，透明角，WebP 中没有 alpha 0 下的 RGB）。 在每个行走或运行循环中，步进门读取图纸之间的单元格，并在其不是像素抖动的最大步长除以其他步骤的平均值时拒绝循环，超过 `STEP_RATIO_MAX` （2.5）； 一步是像素的抖动，当它的绘图与上一个绘图对齐时，最多需要 `STEP_JITTER_PX` (1.5) 拍摄的帧像素，通过覆盖率测量，因此颜色没有效果，并且该移动的步骤被撤回 在 2.5 内的平均值内。 步行或跑步的固定切割读取夹脚交叉以判断切割，拒绝在包裹处交换腿的奇怪步数。 两项检查均由 `--seam-max` 通过 2.5 取消； 参见 `docs/loop-repair.md` 第 3 节“阶梯门”。 当轮廓的顶部（头部或它位于其上方的部分）跳入循环的第一帧时，其次数超过 `--seam-pop-max` 的次数（默认值），也拒绝了由其缝比（不是固定的夹子）选定的每个行走或运行环路（不是固定夹） 10; `jolt.seam_pop.pop`，播放时在循环中读取）； 无法读取的顶部不被拒绝（`seam_pop_gate` 表示 `unreadable`）。 `--seam-max` 不抬起这个门； `--seam-pop-max off` 将其关闭，留下警告线； 参见 `docs/loop-repair.md` 第 3 节，“接缝流行门”。

参见 [LOOP 修复](loop-repair.md)。

**HELD 图纸：记录在每个循环上。** 一个视频模型可以拍摄 12 幅图纸的行走 24 个
FPS 剪辑，每张图为两帧（“两张”或三张：“三分之一”）。 这里没有任何拒绝：按自己的速度播放一个保持循环是普通的
有限动画。 当 `video-cycle-align` 拉伸它时很重要（[LOOP REPAIRZ](loop-repair.md)
第 4 节，“保留图纸”）。

**EVERY 切脚：记录在每次步行上。** `video-loop` 读取切割长度的每个切割
clip （在任何导入后）保持（在任何导入后），每个行走或
运行的键控帧上，并将其记录为 `clip_feet` `strip.json`及其报告：`length`、`cuts`、
`same_foot`（同脚两步几步）， `alternate`、`unread`、`seam_in_step`（
接缝落入一步内的切割）和`same_foot_at`（
所做的每个剪辑框架）。 无论视图如何，这都被记录下来； `video-cycle-align` 仅在视图读取
的情况下读取它（返回和 back_diagonal；[LOOP 修复](loop-repair.md) 第4节，“同脚两次”）。

<a name="one-shot-actions----cycle-autoperiodicone-shot"></a>
### 一枪动作 — `--cycle auto|periodic|one-shot`

一个视频模型被要求“一遍又一遍”跳跃，有时会跳一次，代表
的其余部分。 那不是一个时期，周期性门是这么说的。 对于
表示 *are* 的单一动作（`jump`，`attack`，未知状态；从未 `walk`、
`run`、`idle`) `auto` 然后运行第二个不同的检测器而不是故障。

故障转移是显式的：`cycle.kind = "one-shot"` 和 `periodic_attempt` 保留
两个决策。 条带侧车携带 `kind` 和 `loop: false`，因此场景加载器
在触发器上播放一次。 GIF/WebP 仍然循环，同样的接缝和
动画门应用。 `--cycle periodic` 拒绝弱周期候选人；
`--cycle one-shot` 强制返回检测。 静止的剪辑、抖动和动作
没有观察到的返回失败。 由
`--anchor motion-auto` 拒绝的步行或跑步 搜索命名它测量和拒绝的窗口，最好的第一个
([LOOP 评论](loop-review.md)，“步态后备”）。 `--cycle fixed --start N --length L` 跳过检测并切割
那些帧 — 对于周期性门的重复次数太少但
周期已知的剪辑。 这是一个明确的
指令，不是故障转移：报告说`kind = "fixed"`，和seam gate仍然
applies.

每一个`video-loop` 拒绝写 `status = "failed"`（选择、运动锚、
跳跃修复、JOLT 门、针门、接缝门、无物体条带和
GIF 或 webp 无法写入或验证失败）现在删除了在输出文件夹中移交的早期
切割：`cycle/`，`<name>.strip.png`，`<name>.strip.json`，
`<name>.gif`、`<name>.webp`、`cycle.source/`（由`video-loop`保留在其旁边，或通过后面的对齐），以及 `follow.source.png`（在后面的跟进中保留在它们旁边）。
拒绝运行的切割已经写成（没有主体、针和缝门、gif 和
webp 的条带）保留为 `cycle.refused/` 以查看。 通过的下一个切割将其移除； 在
切割之前拒绝的一种拒绝。 参数错误与任何内容无关。

`--cycle pinned` 用于固定在其第一帧上结束的剪辑（`video --last-frame` 设置为
起始图像）。 循环是每一帧，但最后一个重新渲染，所以
包装就像进入最后一帧的步骤一样。 在固定帧重绘第一个帧的情况下，`--wrap-blend auto`（默认值）在最后半秒内将第一帧的图纸（仅重绘）记录为 `wrap_blend`。 经过 `--wrap-blend off` 切割，但 [ 接缝 Bridge](loop-repair.md#the-seam-bridge-a-loop-that-is-not-a-walk-whose-wrap-jumps) 仍然可以围绕非步行或跑步的环绕环绕框架进行框架； 对于这样的循环，传递早期字节的 `--repair off --wrap-blend off`。 有关门控和混合规则，请参见 [LOOP 修复](loop-repair.md#6-the-redrawn-wrap-a-pinned-clip-whose-last-frame-the-model-drew-again)。

`--cycle once --start S --length L` 播放这些帧一次，从一个较长的动作中切断，使
在没有姿势的情况下稳定下来（[root） 运动](#root-motion--a-cut-played-once-where-the-body-is-what-it-stands-on-its-air))。

仅在其两端帧返回时接受单次切割：端部帧之间的距离最多是身体在它们之间的距离的四分之一
`ONE_SHOT_RETURN_MAX` (0.25)。 其他现有规则适用于
之间的内容（对比或移动的质量在 `ONE_SHOT_MIN_MOVED` 0.4 中，至少有四个有效帧，至少
三倍 框架之间的阶梯，两侧的休息框架）。 身体穿过画布的跳跃降落在
没有站立，所以没有两帧返回，一发剪辑拒绝它。 在没有对返回的情况下，拒绝行将
最接近的返回：`the clip does not come back to a pose it left: the closest return, frames A-B, is R of its departure away, over 0.25 (moved M, need 0.4)`。
写的报告 `--report` 收获 `cycle.closest_return` 带钥匙 `pair`, `ratio`, `seam`, `departure` 和 `moved`.

用 `video-loop --cycle once --start S --length L` 切断这种跳跃，从最近的返回的帧开始： pass
`--start A` 和 `L` = B - A + 1，然后移动任一端。 一对确实返回但介于两者之间的不是动作
（对比度太小或移动，少于四个活动帧，或在其
帧之间的三倍下的距离下的偏离，或根本没有对的地方， 拒绝提供如前的 3.12.0 线路：
`the clip never leaves its rest pose and returns with observed endpoints (moved M, need 0.4)`.

`--cycle once-return` 用于结尾回到首帧姿势的片段，对应 `video-set --play once-return`。它保留包括末帧在内的所有帧，让引擎播放一次后回到起始姿势。 [播放模式](#play-modes)

输出：

- `cycle/frame-NNN.png` — 循环帧，在 Alpha 0 擦洗下的 RGB，分离的斑点
  低于 1% 的身体被擦除。
- `<name>.strip.png` + `<name>.strip.json` — 横条（联合裁剪，每侧有 8 个透明
  列，即使拍摄对象到达框架的一侧 边缘，**NO 底部
  PAD** 让脚相接，底部对齐，≤ 64 个单元 **AND ≤ 32 000 px wide** 因为
  chrome 拒绝 32 767 px 附近的图像 — 上限位于像素上，因此 650 px 单元允许 49
  单元和元表示 `subsampled`; ≤ 520 px 高) 具有 `w · h · body_h · delay_ms·
  cycle_frames · cycle_seconds`. `body_h` 是 **站立高度** — 脚接触地板的最高框架。 缩放跳条 — 其单元格包括
  空气室——由 `body_h`，不是 `h`，它的大小与步行条的大小相同；
  `--body-height N` 在管道中进行缩放，因此每个状态都以相同的
  字符大小（`--strip-height` 保持上限）。 `delay_ms = cycle_seconds / frames`，因此
  24 fps 剪辑产生 41.67 MS 单元； 以 24 fps 的速度渲染以每帧
  保持一个单元格（24 FPS 单元的 30 FPS 渲染是 5:4 下拉和抖动）。
- **CELLS** 按其覆盖范围缩放并分开颜色（`resize_cell`；A 小区
  按原样复制）。 覆盖范围保持了Lanczos的边缘，在最少和
  之间，颜色混合的源像素的覆盖率最高，因此在
  轮廓之外没有任何东西溢出，没有任何东西打开。 颜色是预乘颜色的混音，
  滤镜没有负瓣，所以每个像素的颜色都是它下面的颜色的混合。 每个
  通道都保持在其下方的颜色内，但关键色调的过剩（绿色：
  `G - max(R, B)`）不存在：由红色与一个LED混合的颜色由蓝色LED 由于
  远，因此一个单元可以携带比其下的任何源像素更多的关键色调。 每个混合颜色的过滤器
  在单元格中以及单元格稍后缩放的任何位置都可以执行此操作；
  重采样不知道键和上限（`tests/video/test_strip_resample.py`）。 一号
  将一个单元与键条进行比较的操作，源恢复，处理它本身
  ([loop-comparison.md](loop-comparison.md#what-a-restored-cell-is)). The
  GIF 和 webp 是从这些单元中剪切的。 该功能位于 `sprite_gen/util/resample.py`
  中，是每个用 lanczos 缩放键盘画面的地方的重新采样：安装在其单元上的行框和旁边的双
  像素非假帧 (`extract`)、切片图表 (`slice-sheet`) 和
  场景图层 (`scene-render`) 也通过它。 它的双胞胎
  `transform_cell` 对移动、缩放、旋转或剪切键控的
  图片的位置进行了同样的双向（步态） 回退的缩放帧（`video-loop`，“步态
  回退”中 [loop-review.md](loop-review.md)) 和平滑行
  (`curation.apply_transform`) 上的策划变换。 覆盖率保持了 Bicubic 的优势，保持了
  2 x 2 源像素的覆盖范围，颜色混合，颜色是预乘
  颜色的双线性混合。 像素行的精选变换样本最近的
  且未触及。 场景 GIF 的 ffmpeg 降级保持 lanczos：它缩放不透明的复合
  帧，其中没有任何东西被低覆盖率划分。
- `<name>.gif` — `n_out` 在整个周期中均匀帧，1 位 alpha，处置 2，`loop=0`。 `--n-out` 和
  `--gif-fps` 仍然覆盖； `--strip-height` 上限 cell/strip/GIF 高度。 扩展
  需要明确的 `--body-height` 目标，并且仍然尊重该上限。
- `<name>.webp` — 相同帧、无损、`img2webp -exact`。

<a name="root-motion--a-cut-played-once-where-the-body-is-what-it-stands-on-its-air"></a>
### root motion — 一次切割：身体在哪里，它的立场，它的空气

一个与身体一起演奏的剪辑（`once`，`once-return`， `one-shot`：跳跃、跳高、罢工；不是效果的
生命周期）在条带侧车中携带其根部运动， `root_motion`，默认。 细胞是切割的
(`sprite_gen/video/root_motion.py`)。 一切都在地带的单元格上读取，在它们播放时：

- `root` — 每个单元的根，在单元格的左上角：主体的质量中心（其平均值的平均值） 像素，
  alpha over 0，因为 `inspect-motion` 读取帧的 `centroid_px`）。 **A 游戏在
  车身位置上绘制单元 K 的位置。** 以根的步骤移动身体，播放拍摄的剪辑； 通过游戏自己的物理物理
  移动它会在游戏的路径上播放相同的单元格。 单元格保持剪辑的像素（跳跃在其单元内上升），因此游戏
  在一个地方绘制每个单元格，无需读取键就可以获得拍摄的动作。
- `ground_y` — 楼层的行，单元 PX：剪辑中任意帧到达的最低行。 一个小区站在其上，其
  最低体行位于其 4 个源 PX 内（`nonloop.on_floor`，框架的长立高度为显示）。
- `contacts` — 地面上的每个单元 (`by: ground`) 或联系人在
  剪辑帧上的主叫方名称 `inspect-motion` 的跨度 (`--contact hand=12:20`): 一手在墙上的夹子没有拉画，没有楼层
  shows.
- `air` — 每组单元格都没有接触： `takeoff` 和 `landing`（前后的细胞），`seconds` 在
  他们之间，`apex_px` 起飞、单元 PX) 和 `apex_cell`。 起飞或
  着陆不在切割中的空气有 `seconds: null`。
- 带 `--meters-per-px M`（拍摄时的夹子像素的米像素：在
  条带的 `body_src_h` 上的站立高度（米））： `meters_per_px`（一个小区PX）、`root_m`（每个根的根、米、UP
  阳性）和每个AIR的`apex_m`。

告诉对方一行、秒和顶点的每一个空气（`air 0.42 s, apex 0.21 m`：总结的`air`，一个
`video-set` item's `loop.air`).

根是质心（质心），而不是身体部位：在空中，无论胳膊和腿做什么，它都是落在抛物线上的点
。 在一个合成跳跃下，其质量中心在已知重力下飞行，它是
在 0.46 PX 内读取（0.47 身体站立高度的百分比，`tests/video/test_root_motion.py`）。 当双腿折叠和
拉伸时，它会在身体内部移动百分之几的高度，因此将身体
部分固定在其路径上的游戏会读取该部分自身。

**a 移除较长的运动 — `--cycle once --start S --length L`.** 运行中的保管库无姿势，
so `once` 找不到端，`one-shot` 没有返回。 鉴于这两者，`once` 播放
(`terminal.kind: given`) 的那些剪辑帧，其结束姿势未读。

** 考虑到自身长度、重力和速度的空气 — `--air-retime gravity=G,air=T,speed=V`.** 每台空气及其
起飞及其起飞 降落在切割中有`T`秒，`G` m/s²的重力和`V` m/s的速度
他们，每个剪辑自己的地方没有给定（它的重力读出根线从起飞到
着陆）。 `G` 和 `V` 需要 `--meters-per-px`。 再次按其速率进行切割（`--out-fps` 或夹子）：
单元到起飞和从降落的速度从降落，空气在其新的秒数内均匀分布，每个
显示夹子的姿势，在两帧之间，在
落在它们之间的两个帧之间（`held_fill.at_times` 之间的帧之间） [ 保存的单元](loop-repair.md) 获取），从不
帧再显示。 然后，每个空气单元被整个像素移动，直到它的根站在
起飞根到登陆处； 着陆和每个单元在它的移动距离与空气
一样远的地方移动，因此种植了一只种植的脚。 起飞前的起飞、着陆和单元是
拍摄的帧。 条带侧车的 `air_retime` 说明了所要求的内容，对于每台空气，`seconds_before` 和
`seconds`、`apex_before_px` 和 `apex_px` (`apex_m`)，使用的重力和速度，`moved_along_px`； 细胞，
再次显示的细胞，在细胞上摆姿势； `root_motion` 在重新定时单元上读取。 没有这种空气的切割，
或环，被切割成拍摄并说明原因。 没有安装 rife 和一个框架，空气被切割成胶片，
警告命名运动、它的气室和安装线； 以剪辑速率（每个
单元格）给自己秒数的空气不需要。 `video-set --air-retime --meters-per-px` 双手对每一次切割。

以冲向墙面、手接触墙后跳离并落地为例，可用 `--cycle once --start 10 --length 40 --contact hand=12:20 --meters-per-px 0.005 --air-retime gravity=9.81,air=0.6,speed=4`。离墙后至落地前的目标时间为 0.6 秒，重力为 9.81 m/s²，水平速度为 4 m/s。24 FPS 下取 14 帧，报告会给出实际约 0.583 秒和运动顶点。

精灵生成的功能，以及新增内容：

| 问题 | 判定来源 |
|---|---|
| 一帧中的身体 | `qa.motion.centroid`, `inspect-motion` 的 `centroid_px`, 取出 `analyze_motion` |
| 在楼层 | `nonloop.on_floor` 条带的站立高度规则，取出 `loop.build_strip` |
| 指定的联系人跨度 | `qa.motion.contact_spans`, `inspect-motion --contacts` |
| 在两帧之间的时间，判断，再也没有显示帧 | `held_fill.at_times`，取出`held_fill.upsample`，一帧要制作的Rife（`loop._located`） |
| 对单元格 | `held_fill.same_steps`, `held_fill.reading` |
| 空气、秒和顶点； 夹子的重力； 单元在抛物线上的时间和位置 | 新（`root_motion.read`，`retime`）：没有发动机功能读取空气或重力 |

在 `speed=` 的位置跳跃到 `--facing` 的方式。 降落在高于夹子地板的东西（一个盒子，
一个窗台）上，读作空气，直到身体落到地板上：用 `--contact` 命名。

<a name="5-set--the-batch"></a>
## 5. 设置 — 批次

`sprite-gen video-set --base side=side.png --base front=front.png --states idle,walk,run,jump,attack --out-dir set/`
运行画布 → 视频 → 帧 → 每个（方向，状态）的循环。 XAI 团队配额
是 **2 每秒请求 **：启动是
(`--start-gap 2`)； 每个剪辑运行一次。 片段长度
是每个州自己的默认值（3 秒，攻击 2 秒），除非 `--duration` 为所有人设置 1 个，并且
攻击或空闲剪辑被固定在其画布上结束 并切割整体（`--cycle pinned`）。 各州使用不同形状的画布（方形、高、宽）、
，因此相同的角色在不同像素高度拍摄； `--body-height N` 为每个状态的循环提供
相同的站立高度目标，并在整个集合中保持字符大小为 1。 在低
`--resolution`时，`--fit tight`将每个项目都无空间地构图，以便
到达目标的范围缩小而不是向上缩放，并让被摄对象到达帧 边缘。 项目
是幂等的（除非 `--force` 重复使用现有剪辑）； 一种故障仅停止
其项目，并在 `table.md` 中列出了其阶段和错误。 当任何项目失败时，退出代码为非零
。

从其基本重绘的中间步骤（`--walk-start redraw`，默认；1 个
图像生成，每个 `--still-provider` 挑选提供商；请参阅 §2）。 请参阅 [LOOP 修复](loop-repair.md) 第4节。

`--video-provider higgsfield` 与 `--video-model` 让批量任务通过 `sprite-gen video --provider higgsfield` 生成每段视频。其默认模型接受 4 至 15 秒的片段，可使用 `--duration 4` 或更长时长。 [视频生成选项](video.md#higgsfield)

<a name="play-modes"></a>
### 播放 模式

`--play` 给出了运动作为请求的值的方式，`--motion` 给出了
运动的自语，因此运动没有状态的运动 — 一个拳头，在桌子上打字，是以您自己的名字拍摄的
。 模式和预设为 `sprite_gen/video/play.py`。

```bash
sprite-gen video-set --base side=side.png --base front=front.png --states idle,punch,type_at_desk,slash \
  --play punch=once-return --motion "punch=It throws one straight punch with its front fist and pulls it back." \
  --play type_at_desk=loop --motion "type_at_desk=It sits at a desk and types on a keyboard." \
  --play slash=lifetime --motion "slash=A white crescent arcs from left to right." --out-dir set/
```

| `--play` | 剪辑 | 提示要求 | 切割 (`video-loop --cycle`) | `strip.json` |
|---|---|---|---|---|
| `loop` | 作为拍摄状态：固定在其第一帧的空闲或攻击，对角视图中固定的行走或跑步，任何其他未固定的 | 均匀 节奏重复，或返回第一个姿势，其中固定 | `pinned` 进行空闲或攻击，否则 `periodic` | `loop: true` |
| `once-return` | 固定在其第一帧 | 一个动作，然后第一个姿势（在你的文字之后：`It does this once, then returns to the exact pose of the first frame.`） | `once-return`：整个剪辑，它的最后一帧，也被pin封锁 | `loop: false`，`hold_last: false`，`returns: true`； 第一个和最后一个单元是第一个姿势 |
| `once-hold` | 未固定（`--end-frame ITEM=PATH` 引脚 A 终端姿势） | 一个动作，它的最后一个姿势为0.4 S | `once`：第一个绘图不是它的定居姿势，一个不变的车身轮廓内的变化（一个终端） 由自己的身体几何体组成的状态）| `loop: false`，`hold_last: true` |
| `lifetime` | 以效果框定并固定到空的黑框 | 出现并消失的效果 | `lifetime` | `loop: false`, `blend: add` |

`STATE=…` 适用于该状态的每个视图和 `ITEM=…` (`side-punch=…`) 到一项，其自己的
值胜过其状态。

命名状态是预设。 无`--play` 每一个状态都被拍摄、提示和剪切：`effect`
作为终身，六个终端状态（`death`， `fall`、`land`、`cast`、`hurt_hold`、`transform`) 作为
一次保持和 其他所有状态作为一个循环，每个都有自己的句子，画布行和剪切。 一种性质的状态只播放该模式 — `effect`
A 生命周期、终端状态 A 一次保持、循环状态 (`idle`、`walk`、 `run`、`talk`、`blink`、
`breathe`) 一个循环——另一个动作是以自己的名字拍摄的。 命名状态的句子是
用于其预设模式，以及攻击（一次打击，然后恢复到确切的起始姿势）中
一次返回：相同的提示和相同的固定剪辑，切割整个并播放一次。 在任何其他
模式，对于一个词，引擎不命名，模式自己的句子命名运动（`执行
'punch' 动作一次到位，然后返回确切的起始姿势。`) unless `--motion` 给出一个。

一种模式 请求名称是切割的：请求的 `loop` 作为循环 (`periodic`) 和
不重复时拒绝，从来没有像预设的 `auto` 剪辑那样失败
`jump` 或未命名状态的可能是 ([ONE-SHOT ACTIONS](#one-shot-actions----cycle-autoperiodicone-shot))。
Canvas 行是该状态的（您自己的电影在正方形上默认的运动；`--shape` 变宽
集合中的每一个画布），除了生命周期被框定为一个效果，无论它的名字如何。

`video-prompt --play MODE` 对其他地方制作的剪辑做同样的事情：记录的 `play`，`last_frame`，
`cycle` 和命令遵循该模式。 没有端框的源拍摄一次仅返回
`--unpinned`，作为搜索的返回值（`--cycle one-shot`：REST，动作，REST；`loop: false`），
拒绝终身。

未在剪辑模型上测量：您自己的运动的句子（`PLAY_TEXT`，`RETURN_TEXT`）。
一次返回模板是使用 (`ACTION_COMMON_TEXT`) 拍摄的攻击模板。

<a name="6-the-sway-layer--video-sway"></a>
## 6. 摇摆层 — `video-sway`

夹子模型绘制步行的身体移动，但悬挂的是柔软的部分（胸部，腹部，袋子上 带子）主要以身体为一件移动，即使提示者要求它弹跳。 摇摆层将其摆在一个切割环上：环形身体的柔软部分随着身体自身的运动而摇摆，在 `video-cycle-align` 之后，将条带的一个椭圆作为阻尼的物质移动到身体的鲍勃上。

`video-sway` 取代`video-follow`（Python：`sprite_gen.video.sway`，`sway_loop`，`sway_offsets`）。 旧名（`video-follow`、`video-follow-inspect`、`sprite_gen.video.follow`、`follow_loop`、`follow_offsets`、`sprite_gen.video.follow_inspect`） 运行，生成相同的文件，并在消息中打印它们的旧名称。 在密钥 `sway` 或 `follow` 下读取回路的记录。 此版本仍将其写在 `follow` 下，切割条仍为 `follow.source.png`，检查仍写 `follow-inspect.json`、`follow-inspect.source.png`，以及 `follow-inspect.moved.png` 具有相同的密钥，因此读取这些名称的工具继续工作。 将书面名称移至 `sway` 是后来与读取它们的工具一起进行的更改。

```bash
sprite-gen video-sway --loop-dir set/front-walk/loop --region 136,164,60,50 [--region ...] \
  [--gain 2.5] [--on-fold refuse|lower] [--freq 2.4] [--zeta 0.6] [--board follow.png] \
  [--read-on <sha256> [--read-on-cut STRIP]] [--stretch-floor D] [--gain-across G] \
  [--band PX|auto] [--band-margin PX|auto] [--band-up FLAT[,PX|auto]] [--hold-mask MASK.png|DIR] \
  [--region-mask MASK.png|DIR [--region-rim SCALE] [--region-shrink PX] [--region-crease] \
   [--region-over [--region-over-solid] [--region-rim-round] [--region-membrane N [--region-membrane-unpin] \
    [--region-clear-alpha A] [--region-floor-beside N] [--region-own-outline G]] [--hold-mask MASK.png|DIR]] \
   [--region-shear S]]
sprite-gen video-sway --frames set/front-idle/loop/cycle --out swayed --region cx,cy,rx,ry[,flat] [--fps F] \
  [--breathe breathed/breathe.json [--lag 0.15]] [--reference FRAME.png] [--gain G] [--gain-across G] [--on-fold ...] [--stretch-floor D] \
  [--band PX|auto] [--band-margin PX|auto] [--band-up FLAT[,PX|auto]] [--hold-mask MASK.png|DIR] \
  [--region-mask MASK.png|DIR [--region-rim SCALE] [--region-shrink PX] [--region-crease] \
   [--region-over [--region-over-solid] [--region-rim-round] [--region-membrane N [--region-membrane-unpin] \
    [--region-clear-alpha A] [--region-floor-beside N] [--region-own-outline G]] [--hold-mask MASK.png|DIR]] \
   [--region-shear S]]
```

- **The Region** 是条带第一个单元格中的一个椭圆，单元格像素
  （`cx,cy,rx,ry`；可重复）。 它与身体的鲍勃一起携带，从一个细胞到另一个细胞。 有人让
  说它在哪里——引擎没有找到它：看第一个单元格（或者向视觉模型
  询问每个方向的四个数字一次；镜像方向占据镜子的区域）。
- **The Motion** 是人体自身：每个细胞的身体距离第一个细胞的距离有多远，向上和
  向下和侧向 侧。 `--freq` (2.4 Hz) 和 `--zeta`
  (0.6) 设置零件； `--gain` (2.5) 缩放物理答案，仅此而已。 在前面
  在 600 像素的身体中使用 12 像素的鲍勃行走，该车身的移动速度约为 ±5 像素； `--gain 1` 的质量为
  测量，`0` 按原样回馈带。
- **ONLY 区域移动。** 在其内的每个像素被移动的偏移乘以1
  在中心和边缘 0 (cos²)，取样为预乘双线颜色； 外面没有
  像素变化。 一个如此大的动作，以至于重量的斜率将图片折叠起来
  （偏移 × π / (2 · 半径) ≥ 1) 被拒绝：降低 `--gain` 或给出更大的区域半径。
  每个区域的偏移为 0 的单元格被复制字节的字节，包括清晰像素下的颜色； 这适用于每个摇摆，包括 `--gain 0`。 移动会清除这种颜色。
- **`--on-fold lower`** 降低您的增益，而不是按地区拒绝。 没有区域低于 1，
  测量的质量：必须是 **HELD** — 它根本不移动，所以
  跟进永远不会悄悄地比它所回答的运动更弱——并在 stderr 和 in 中命名
  记录。 默认保持 `refuse`； 一个不折叠的条带在任何一个都相同。
- ** 写什么**：循环本身的条带，gif和webp（动画重新打开和
  检查了） `video-loop` 检查它们）。
  `cycle/` 保留为切割。 原本保留为 `follow.source.png` 的地带； 运行
  `video-sway` 再次从中读取，因此第二次运行永远不会移动移动的条带。 `--board` 在
  位于最低和最高部分的位置之前和之后，将单元写在白色上。
- **Order**：在 `video-cycle-align` 之后。 对齐从切割中重建了条带，删除了
  `follow.source.png` 和 `follow` 记录，并这么说（`follow_cleared` 在其循环行中）； 一种
  新剪裁 `video-loop` 也删除它们。 运行 `video-sway` 之后再次 - 与
  `--read-on` 读取区域的切割区域（下图）。
- A 一击 (`kind: one-shot`) 被拒绝：跟进是循环的稳态。

<a name="regions-read-on-the-cut-followed-on-the-aligned-loop----read-on"></a>
#### 区域在切割上读取，跟随对齐的循环 — `--read-on`

区域是某人查看的区域：在它们被读取的第一个单元格中。
对齐会旋转一个循环以开始脚踏，因此它的第一个单元是另一个单元； 给定相同的
区域，`video-sway` 再次从该单元格 0 中读取运动，并且区域降落在另一个
身体的位置，一个拉伸的循环通过运动重新读取它们。 `--read-on <sha256>`
将它们读取的条带命名 — 其文件的 sha256，在任何后续处理之前（64
小写十六进制数字） 在读取任何内容之前被拒绝）：

- **`recut`**：在该循环自身源剪辑的另一个剪辑上读取区域
  `--read-on-cut STRIP`。 当两个记录在 `source_cut`
  （它的 `source`）中命名相同的源时，它会将切割配对，此循环的切割在其单元格中保存切割单元 0 的源帧 J。
  报告 `video-loop` 写在旁边的切割不再是寻找或读取 `--read-on-cut`、
  并且不需要在条带旁边。 现在，每个剪辑仅通过其细胞记录来读取。
  `video-loop` 将其写入条带的记录（`<name>.strip.json`，而不是报告）
  `cell_record`, 绑定到条带 `cell_record.strip_sha256`, 条带的SHA256
  的条带 PNG 的 SHA256 描述。 `cell_record.cells` 每条带上的条目为一个条目，按顺序：`source_frame`,
  单元格的源帧是（整数）； `anchor_move_px`，切割的锚移动的位置
  在作物之前的那个框架，跨越和向下，在整个 px 中（没有（没有（没有）`[0, 0]`) 在 `--anchor none`,
  圆(`wrap_dx_px` x k / l) 对切长帧K的`--anchor body`和
  的左和顶 `padding_ltrb` 加上该帧在 `shifts_xy` 的入口在 `--anchor motion` 和
  `--anchor motion-auto`）； `scale`，将剪辑的帧保持在一个大小的每个步骤的系数
  切割前将框架缩放，`size_hold`（大小保持）和 `gait_fallback`
  （步态后备），1 步进没有夹住夹子的框架； 和 `as_filmed`，正确
  单元格是拍摄的帧，但它的锚点移动。 它在切割末端的像素是
  在任何维修之前，其像素已锚定（收据`video-loop`在其报告中写道，
  `source_projection.before_repair_pixels_sha256`)，并且没有一步将剪辑的框架保持在一种尺寸。
  一个单元跳跃修复，缝桥，重叠的包裹或再次制作的包裹混合物，给出
  Way 或 Redrew 没有像它的像素那样拍摄； 没有读取这些步骤的列表。 在剪辑中
  `--out-fps`（每个单元在自己的时间制作的单元格，比切割的单元多有帧），
  `cell_record` 仍然每个单元保存一个条目，现在以与 cut 相同的方式读取重新定时的 cut
  在 `--out-fps`：每个单元的 `source_frame` 是单元所在的帧，对于一个单元格
  两个帧在其时间或之前（接缝的框架读取它），
  帧的 `anchor_move_px` 和 `scale`。 `as_filmed` 仅在单元格的像素所在的地方为 true
  帧的像素在任何修复之前固定，因此重复帧的单元是拍摄的，
  和两个帧之间的单元格，一个单元移动到抛物线或沿，以及每个单元格 a
  剪切放置在较大画布上的重定时没有像拍摄的那样，`video-sway --read-on-cut` 不
  配对它们。 起飞前的细胞既没有移动也没有放置在较大的画布上
  保持拍摄。 `video-loop` 现在
  在每次切割的报告中写入收据 (`source_projection`)，但 `--anchor feet` 和
  终生剪切，所以也是 在 `--anchor motion` 和 `motion-auto` (`recipe`
  `motion-anchor-correction-v1`)。 在从其切割（`cycle_align`）对齐的环上，对齐的
  条带是另一个条带，因此 `video-cycle-align` 不会将 `cell_record` 带给它。 它的第一个
  对齐保留了切割的带状记录，字节的字节，在切割的帧旁边作为拍摄的
  (`cycle.source/<name>.strip.json`)，并且后来的对齐保持它。 切割的记录是从该文件中读取
  ，绑定到条带的对齐的源名称
  (`cycle_align.origin.strip_sha256`)； 位于被切割单元J和
  的对齐的单元上的区域被携带在`transported`携带它们时。 在未对齐的循环中，从那里携带的单元 j 和
  上读取它们。 区域中心，`--region-mask` PNG和单个`--hold-mask` PNG
  将像素移动像素到单元 j 的整个像素移动 两种作物和单元格大小设置
  将帧分开，每个裁剪在帧上拍摄时：其 `source_rect` 较少 小区的
  `anchor_move_px`。 一个像素最多可能位于 `RECUT_DRIFT` (1.0 px) 关闭该移动的任何地方
  小区中的任何位置。 该对的策略现在是 `same-clip/source-frame/whole-px-shift/2`。 然后两个单元是
  比较的：在移位时放置在该循环单元J上的切割单元0必须是相同的像素(RGBA)
  ，无论它们在哪里重叠。 以这种方式将记录更改为将帧称为拍摄时将帧保存到该
  帧的像素。 在读取作物之前，运行被拒绝不匹配，并且循环保留为
  ，表示并命名字段：没有 `cell_record` 的切割（一个切割 `video-loop`
  写之前写了一：3.5.0 或之前制作的每个剪辑，在 cut `--read-on-cut` 名称或
  上（“它没有记录 (cell_record)，作为在写
  之前制作的剪辑视频循环”）； 另一个条带的记录（`cell_record.strip_sha256` 不是地带的 SHA256）；
  记录，不提供其单元格，因为 `video-loop` 写入它，命名该字段，例如
  `cell_record.cells[2].source_frame`（`cell_record` 不是对象，`cells` 每个单元格中没有一个条目
  条带，一个小区的条目不是 对象，`source_frame` 不是整数，`anchor_move_px` 不是
  两个完整的 px，一个 `scale` 因子缺失或不是正数， `as_filmed` 不是真或假）；
  一个从剪辑中对齐的环，其切割记录没有像拍摄的
  (`cycle.source/<name>.strip.json`) 那样被保存在其帧旁边； 一条记录没有剪辑它被切割（`source_cut`），
  两个不同剪辑的剪辑，或者一个源帧这个循环的剪辑不保存。 每个单元的条目
  都是以这种方式读取的，不仅是单元配对。 如果任一单元配对的单元被
  缩放（其 `scale.size_hold` 或 `scale.gait_fallback` 不是 1：没有整个 PX 移位，则拒绝不匹配也会发生
  比例），或不像拍摄（`as_filmed` false）。 为此仅读取两个配对的单元；
  单元在其他地方的切割中，保持缩放或修复使这对保持原样。
  refusal no-match 如果两个单元在
  shift处重叠的像素不相同，说明有多少px不同，或者条带`--read-on-cut`名称是 一个从切割中对齐的环
  (`cycle_align`)，其单元不是切割的帧。 运行是
  拒绝不确定如果剪切记录没有作物，如果作物、比例和锚设置超过 1 px
  的像素，或者如果一个对齐的环路不包含切割单元 j 的单元格。 `STRIP`是Cut的
  条带PNG，其字节必须有SHA256 `--read-on`名称，其旁边是
  `video-loop` 使用相同的文件名写入 1 个，以 `.json` 代替 `.png`，拒绝使用
  "--read-on-cut 命名条带 --read-on 以其SHA256命名； 它需要 --read-on“当 `--read-on`
  当任何一个文件丢失时，没有给出并且“想要条带的PNG及其旁边的记录”。
  masks被单独移动，没有多边形生长，没有缩放，而
  将离开单元格的掩码像素拒绝运行，并且在下拒绝了一个掩码文件夹（每个单元格）
  `--read-on-cut` 与“在另一个切割上读取的区域 (--read-on-cut) 单独绘制在其单元 0 上：
  给一个PNG”。 `video-sway` 采取 `--read-on-cut` 上 `--loop-dir` 只有，和 `video-sway-inspect`
  不接受。
- **`no-match`**，拒绝：另一个剪辑，另一个剪辑没有记录对与这个
  （`--read-on-cut` 将切割命名为“切割”），这里没有任何条带被切割或对齐。
  再次定位此条带上的区域。

<a name="a-least-area-each-move-leaves----stretch-floor-d"></a>
#### 每次移动的最小面积 - `--stretch-floor D`

折叠规则使一个区域不折叠，因此让该区域最陡的像素几乎占用
没有来源：在许多像素上绘制一条线。 `--stretch-floor D`（0 到以下
1) 要求每个区域的移动至少保留其面积的每个像素。 在从对齐的环路上
切割，也给`--read-on`：然后根据切割的运动读取地板，因此降低了一个转动的环，
按削减方式持有或拒绝。

<a name="a-cycles-frames-at-their-own-size---frames----out-"></a>
#### 一个循环的帧大小：`--frames <folder> --out <new folder>`

一个环路的条带最多容纳 64 个单元和 32,000 PX，因此大帧的循环被切割以适应它。 条带保持交付格式； `video-sway --frames <folder> --out <new folder> [--fps F]` 在切割之前摇摆整个循环。

- ** 帧** 是按名称顺序的pngs，全尺寸，从`video-loop` `cycle/`文件夹或输出 `sprite-gen breathe`。 区域以帧像素为单位。 `--frames` 和 `--loop-dir` 是替代品，需要一种。
- **The Output** 包含其原始名称下的移动帧，其旁边是 `sway.json`。 输出必须是新的或空的，并且不能等于、内部或包含框架文件夹（与真实路径相比）； 在制作任何东西之前，拒绝不相等的帧大小。 失败的运行不会留下任何内容，并且仅读取框架文件夹。
- **时间** 来自 `--fps` 或者，对于整个 `video-loop` `cycle/`，来自循环的条带元。 一个冲突的 `--fps` 被拒绝。 其他框架文件夹需要 `--fps` 除非 `--breathe` 提供驱动器。 `--read-on` 和 `--read-on-cut` 被拒绝 `--frames`; `--frames` 要求 `--out`; `--out` 和 `--fps` 被拒绝 `--loop-dir`.
- ****中的记录`sway.json`有`frames`，`frame_ms` 呼吸），与循环的 `follow` 相同的记录，`source` 命名框架文件夹。 以帧的全尺寸读取身体运动：缩小的帧首先给出其他偏移量，大帧读取可能需要几分钟。 旧名称 `video-follow --frames ...` 写入相同的字节。

<a name="on-the-breath---breathe-"></a>
#### 呼吸：`--breathe <breathe.json>`

在呼吸怠速时，身体只移动一两个像素，而头部保持静止； 轮廓将其转换为整个像素阶跃，阻尼的质量会响应这些步骤，因此该部分几乎不会以默认设置移动或在进一步推进时摇晃到步骤。 `--breathe <breathe.json>` 从呼吸层的呼吸中驱动零件。

- **The Record** 是在呼吸帧旁写的 `breathe.json`； 它提供配置、阶段和 `resolved.anatomy`。 其配置的 `inhale` 是吸入式共享； 没有它的记录读作默认的 0.40。 它的配置的 `start_cell` 和 `loop_cells` 表示帧是哪些单元； 没有它们的记录从其第一个单元中读取为循环本身。 仅接受 `mode: smooth`； 像素呼吸被拒绝，因为它的行波移动第一个细胞。 配置必须通过呼吸层的检查，在记录的共享、起始单元和循环单元中重新计算相位，并且必须匹配记录（因此，在匹配时，将接受在另一个共享中写入的 `breath_peaks` 相位），并且 `frames`，相数和摇摆的细胞数必须一致。 以同样的方式检查手写的记录，并且可以说明在其他地方制作的呼吸的吸气份额。
- **The Drive** 在记录的吸入份额中使用呼吸层自己的呼吸曲线。 该部分跟随胸部升高，由`--lag`的呼吸，并被`gain`移动到胸部升力和晚期提升之间的间隙，对抗胸部的上升 `chest_dir`; 0点直上，使偏移点直下。
- **REST**：第一个单元格，休息和关闭之间的偏移量为零。 每个细胞的椭圆仍然由身体的轮廓携带。
- **The lag** 是 1 呼吸，高于 0 和 `1/π` 的份额； 默认 0.15。 更长的滞后到达更远，达到峰值； 到达取决于滞后而不是呼吸长度。
- **a loop** 是一个呼吸行，其记录携带 `loop_cells` 和 `start_cell`： 一种方式，在循环的节拍上呼吸。 延伸的单元格 I 与循环单元 (start_cell + I) MOD loop_cells 的偏移量完全相同，来自拉伸的第一个单元。 折叠规则 (`--on-fold`) 和 `--stretch-floor` 读取循环的整个呼吸，循环的每个相位，不仅拉伸所携带的相位，因此拉伸与其循环的增益相同，并且它们之间的接缝没有 跳跃。 记录的 `reach_px`、它的 `fold` 块和地板的 `least_cell` 是循环的； `least_cell` 是循环的一个单元。
- ** 参考帧**：`--reference FRAME.png` 命名当不是第一个帧时读取的帧，通常是循环集的第一个 细胞； 区域是从它携带的，就像在环路自己的单元格上一样。 `body_px`和`body_worn_px`来自它，`body_bob_px`也跨越它，`sway.json`用文件的文件记录`reference` `path` 和 `sha256`。 拒绝框架的另一尺寸的框架。 没有它，区域将在第一帧上读取。
- ** 设置和记录** 在身体运动上使用默认的`--gain` 1 对2.5。 `--freq` 和 `--zeta` 被 `--breathe` 拒绝； `--fps` 被 `--breathe --frames` 拒绝； `--lag` 需要 `--breathe`； `--reference` 被 `--loop-dir` 拒绝。 记录的 `drive` 携带 `kind: breath`、`breathe_sha256`、`lag`、`lift_px`、`heading_deg`、 `inhale`、`start_cell`、`loop_cells`和`breaths`或`breath_peaks`代替`freq_hz`， `zeta` 和 `harmonics`。 它的方式是 `common-lay/breath-late/cos2-bilinear/1`。 `--loop-dir` 在其条带每相有一个单元时也接受此驱动器。

```bash
sprite-gen breathe <cycle> <breathed> --mode smooth --breaths 2
sprite-gen video-sway --frames <breathed> --out <swayed> --breathe <breathed>/breathe.json --region <cx,cy,rx,ry>
sprite-gen breathe way-out/ way-out-breathed/ --mode smooth --breaths 2 --loop-cells 96 --start-cell 40 --reference loop/frame-000.png
sprite-gen video-sway --frames way-out-breathed --out way-out-swayed --breathe way-out-breathed/breathe.json --reference loop/frame-000.png --region <cx,cy,rx,ry>
```

<a name="a-region-moved-whole-and-across-apart-from-down-cxcyrxryflat---gain-across-g"></a>
#### a region a region 整个移动，并跨越： `cx,cy,rx,ry,flat`，`--gain-across G`

`--region cx,cy,rx,ry[,flat]` 给一个区域一个可选的第五个数字， `flat`，从 0 到 0.9：从中心到边缘的共享方式的全部移动； 在剩下的路上，重量从 1 下降到 0 cos²。 仅由 cos² 加权的大区域将其外部向内压； 一个平坦的区域可以整个部分移动，而不是在上面放置许多小圆圈。

折叠规则和 `--stretch-floor` 读取平面中心后的半径，半径较小 x `(1 - flat)`，记录的 `fold.regions[i].radius_px` 是减小半径。 0 或 1 的 `flat` 给出了四个数字区域的条带、记录和检查字节的字节。 范围之外的值被拒绝。

`--gain-across G` 单独设置增益，`--gain` 将增益降低； 没有它，跨使用 `--gain`。 当 `--on-fold lower` 或底板降低一个区域的增益时，其跨移动的比例相同。 `--gain 0` 与非零 `--gain-across` 被拒绝。 该记录携带 `gain_across`，横跨增益的 `gain` 移动，并且仅在给定时携带 `gain_across_requested`。

<a name="a-region-moved-as-one-mass---band-pxauto---band-margin---band-up"></a>
#### a 区域移动为 1 质量：`--band PX|auto`、`--band-margin`、`--band-up`

不带 `--band`， 一个区域的重量在椭圆中心为 1，在其边缘下降到 0 的 cos²。 在大柔软的部分（胸部）上，只有中间完全移动； 其余部分被压入或拉伸。 第五个区域参数 `flat` 从中心移动了一个分量，但在同一个椭圆内，所以部分自身的像素在移动时仍然到达下降的斜率，然后折叠规则读取一个小半径。

`--band PX|auto` 将每个区域作为一个质量移动。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、记录和其他所有内容都保留字节的字节字节。 重量为 1 比该区域的椭圆上方的边距（平坦部分）生长，在 `PX` px 带上的 cos² 下降到 1 到 0，沿该区域中心的射线测量。 外椭圆的半径是平坦部分的半径加上带。 经过带的权重为 0。整个部分通过单元格的偏移量移动，只有周围的东西给出。 在每个区域的频段之外没有像素变化，字节为字节，包括清晰像素下的颜色。

`--band-margin PX|auto` (默认 `auto`) 控制权重在每个方向上保持 1 的距离。 在 `auto` 模式中，边距为 `ceil(reach) + 1`，它是移动的范围加一像素：零件的一个像素着陆，只有平面部分到达零件移动时，权重仍然为 1。 先读取请求增益的移动范围（`--gain`），然后分两个阶段读出带和边距。 `--band auto` 是 `ceil(reach x pi / 2) + 1`，移动不折叠的最窄带。

折叠规则以其最窄的带而不是其半径读取每个区域：移动折叠 `reach x pi / (2 x band) >= 1` 的位置。 当移动折叠时，`--on-fold lower` 会像以前一样降低增益，`--on-fold refuse` 拒绝“折叠一个区域的 n px 的带；降低 --gain 或给出更宽的区域的带 --band”。 唱片的 `fold.regions[i].radius_px` 是乐队。 如果移动通过折叠规则并且仍然在某个单元格中折叠图像（`jacobian_min` 0 或以下），则它被拒绝为引擎的故障并且没有写任何内容。

扁平椭圆和外层的形状不同（在 `--band-up` 下方的中心，扁平部分短，带长），在其环上测量的带比其 PX 窄，因此重量下降比折叠规则更陡。 在折叠规则之后，沿移动的每个区域的最陡坡度被读取到每个单元的每个像素上：每单位增益，在增益`1`的移动最多，点缀着权重的梯度，到达。 由增益 `g` 移动的像素保留了 `1 - g x steepest` 的面积，因此该区域折叠了 `g x steepest >= 1` 的位置。 `--on-fold refuse` 拒绝，命名单元格和像素所保持的区域所要求的增益，并说降低`--gain`或给出更宽的`--band`（或`--band-up`， 给予时）。 `--on-fold lower` 将该区域的增益降低到最大的 `0.01` 阶梯数，其最陡坡度保持在 `1` 下； 保留一个将处于增益下的区域 `1`，并且只有在每个区域被保留时才会拒绝运行。 记录的 `follow.band.regions[i].steepest` 持有 `per_gain`、`cell` 和 `ratio`（增益次数 `per_gain`，以下） `1` 在任何书面条带上）。 经过折叠规则并仍然在某个单元格（`jacobian_min` 0 或以下）中折叠图像的动作被拒绝，因为发动机的故障并且没有写任何内容，作为最陡坡后的最后一次检查。

`--band-up FLAT[,PX|auto]` 为该区域中心上方的部分提供了自己的形状。 平坦部分停止 `FLAT`（超过 0，最多 1 个）中心上方的垂直半径，并且在该重量超过 `PX` PX 的情况下。 当省略或设置为 `auto` 时，`PX` 为波段，或至于区域顶部上方的 `HANG_PAST` (3 px)，以更进一步：整个椭圆移动 至少一些，上面没有任何东西被压住。 上部给出，其余部分移动（对于悬挂在肩膀上的胸部，肩部保持在原位）。 没有`--band-up`，上面的形状与下面相同。 `--band-margin` 和 `--band-up` 需要 `--band`； 单独他们被拒绝。

以 `--band`，每个区域由自己的像素而不是身体轮廓的布局携带到每个单元格中。 读取的单元格中的区域椭圆下的实体像素（alpha 128 或更多）（第一个单元格；参考帧 `--reference`; 或在 `--read-on` 传输时，在循环的每个单元格中从读取区域的单元格中搜索切割的第一个单元格。 `CARRY_SEARCH` (9) 整个像素与之前单元格所在区域的像素的位置（围绕单元自身的身体仅位于之前的单元格所在的位置，或者区域被读取的单元格）；或者，与 `--reference`，对于第一个单元），通过这些像素上的预乘颜色的最小平方差，通过单元边缘计数为清晰。 一个抛物线通过最小的差异和它的跨越和向下给出子像素位置。 如果不确定（最少在 9 px 搜索边缘，与超过 1 px 的位置绑在一起，或者差异不会向上或向下弯曲，例如未图案化的布料），该区域由身体的躺在该单元格中携带。 每个这样的单元在stderr上以记录键结尾的警告行中命名 `follow.band.lay` 上 `--loop-dir` 和 `sway.json band.lay` 上 `--frames`，和记录的 `carry_basis` 报告 `{"reading": "outline-lay", "region": "own-pixels"}`.

结合 `--band` 有一个地区的第五个数字 `flat` （除了 0，它算作四个数字并被接受）或与 `--stretch-floor` 被拒绝的原因和非零退出； 什么都没有写。 超出范围的值（0 或更小的带，负边距，a `FLAT` 0 或以上 1，或不是数字的文本或 `auto`) 被命令行 2 出口拒绝。只有四个分类帐计数警告： `band_on_regions_px`, `pressed_px`, `stretched_px` 和 `outside_moved_px`。 对于某些单元格中的每个不是 0，stderr 上的一条警告行表示有多少个单元，最多有多少 px 和哪个单元格（对于 `pressed_px` 和 `stretched_px` 也是最小或最多的区域和在哪里），以记录键结尾： `follow.band.ledger.<key>` 上 `--loop-dir`, `sway.json band.ledger.<key>` 上 `--frames`. `jacobian_min` 没有警告。 该选项适用于 `--loop-dir` 和 `--frames ... --out ...` 一样，在 下 `--read-on` 将从其切割中携带的转动环移动到切割单元的单元格中。 别名 `video-follow` 接受相同的标志。 `video-sway-inspect` 不拿 `--band`.

<a name="pixels-a-band-leaves-as-they-are---hold-mask"></a>
#### 像素 a 带离开的是： `--hold-mask`

`--hold-mask MASK.png|DIR` 设置带子移动并离开的像素，它们所属的人物的任何部分，例如悬挂在移动胸部的手臂，或腰带或下方的裙子。 乐队的移动场本身没有改变。 它仅适用于 `--band`，或与 `--region-mask` 和 `--region-over` 一起工作，它将图层遗漏的像素命名，只有区域掩码不覆盖（区域保留它们覆盖并移动的区域） 它们），并且在带上每个像素都保存它； 没有`--band`和`--region-over`，它被拒绝的消息是“--hold-mask保持像素原样，而在带子周围移动其区域；它需要--band” （一个非零退出，没有写任何东西，循环保持原样）。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、帧和记录对于字节保持字节为字节，就像单独使用 `--band` 一样（和以前一样没有 `--band`）。

掩码是在单元格上绘制的区域（第一个单元格；带有 `--reference` 的参考帧；或在 `--read-on` 下，切割的第一个单元格所在的单元格）下，像素表示单元格的大小。 在 PNG 的 alpha 为 128 (`ALPHA_SOLID`) 或更高的位置保持一个像素； 其中 PNG 没有 alpha，其中灰度值为 128 或更大。 当作为一种面具给予时，它被分成 8 个连接的部分。 每块都由自己的实体像素（Alpha 128 或更多）携带到每个单元格中，使用带子用于携带区域的相同搜索（`carry_mask`，由乐队的 `carry_own` 构建）： 从单元格中绘制的顺序，在 `CARRY_SEARCH` (9) px 内的单元格之前，通过预乘颜色的最小平方差，以及子像素位置的抛物线。 如果不确定（例如未图案化的布料）或作品没有覆盖实心像素，则由身体的躺在该单元中携带，并有一条警告线命名它。 然后通过 `HOLD_GROW` (3) px 分成 4 个邻居的步骤种植携带的碎片，在零件握住的地方改变其形状的位置可能会发生什么。 或者，`--hold-mask` 按文件名顺序获取一个 PNG 文件夹，每个单元格 1 个； 每个都像在其单元中一样保存（没有携带，没有生长）。

在每个单元格中，三组像素被字节保存：掩码的像素（携带和生长，或给定）； 软边缘，即 `edge` 中不不透明的每个像素（0 和 255 以下的 alpha），其中 `edge = ceil(reach) + HOLD_EDGE` 和 `HOLD_EDGE` 是 2 px（到达是频段的移动范围）； 和空气，它是相同距离内的每个清晰像素（alpha 0）。 这也使面罩旁边的间隙的半透明边缘保持了半透明的边缘，例如腰部的凹槽。

当带子读取时，每个其他像素都被读取（预乘的双线性，相同的采样），除了读入保持内容的读数停止短。 在一个牢房里，一举一动 `s` 乘以一个方向（组的偏移量是其增益的一种运动）。 对于每个像素，代码在四个采样像素到达保持像素或其中一个像素之前，可以找到读取可以沿该方向返回多远的距离 `HOLD_MARGIN` (1) 其中的 PX (`free_back`，一次跟随八分之一像素）。 读回去 `f = min(s, h)` PX，在哪里 `h` 是 `HOLD_SLOPE` (0.5) 乘以自由距离，然后采取至少以内 `HOLD_ROUND` （1）每条路平均并平均，然后降低直到没有像素超过 `HOLD_SLOPE` 在其 8 个邻居中的任何一个（`read_share`)。 这一举措的份额最多上升 `HOLD_SLOPE` 在任意方向上的每个像素，并且部分从零件本身中拉出的间隙，按顺序拉伸。 阅读 `p - f x o` (`o` 移动的单位方向）需要 `1 - d_o f` 来源的区域：在哪里 `f = h` 阅读至少需要 `1 - HOLD_SLOPE` 源的区域，在整个邻居之间读取，正如分类帐所读取的那样，至少是 `1 - HOLD_SLOPE x (|ox| + |oy|)` （至少 `1 - HOLD_SLOPE x sqrt(2)`，关于 0.29)，而在哪里 `f = s` （整个动作）一个read占据乐队移动自己的区域，超过0的地方，无论乐队没有折叠； 哪里 `f` 从一转变成另一，两个邻居和绑定不成立，分类账分别读取这些像素（`read_turn_folded_px`, `read_turn_least`)。 一个读取的四个像素仍然接触到一个像素（实体像素可能无法读取任何保持的像素；清晰的像素可能无法读取保持的像素）从它们承载的一半或更多的重量（“重整化”）中读取，或者走回 1/`HOLD_STEPS` (1/16）一次移动直到他们这样做（“行走”）。 每次读取都需要整个移动并且不触及任何保持像素，单元格是带的字节，字节表示字节。

在条带元数据下 `follow.hold` （和 `hold` 在 `sway.json` 上 `--frames`)，唱片店 `policy` (`own-pixels-grown/kept-edge-air/read-short-sloped/1`), `asked` (`per_cell`, 和 `sha256`: 文件的文件，或每个文件的列表）， `grow_px` （3；文件夹为空）， `edge_px`, `margin_px` (1), `slope` (0.5), `round_px` (1) 和 `steps` （16）。 它记录 `pieces` （每件作品 `px` 和 `box` 在单元格上绘制，为文件夹清空）， `carry` (`search_px` 9 个，每个单元和块 `px`, `from` (`base`, `pixels` 或 `lay`), `why` 为躺着， `least`, 和 `curvature`，文件夹为空），和 `lay` (`{cell, piece, why}` 对于由外行携带的每件作品）。 它的 `ledger` 每个单元的列表，与 `<key>_max` 数值旁边的值： `held_px`, `soft_px`, `air_px`, `short_px`, `renormalised_px`, `walked_px`, `read_folded_px` （不透明的像素，不保存和不在一个保持的值旁边，其读数占据源面积的 0 或更少，读出每次读取所采取的移动 `jacobian` 读取它）， `read_folded_edge_px` （在保持像素旁边，部分在掩码下移动，读意为跳转）， `read_least` （第一种读取的最小区域，读取的最小区域， 以及其中： [区域，x，y]; null 没有移动的地方）， `read_turn_folded_px`和 `read_turn_least` （对于第一个读取的像素类型相同 从整个移动到持有的股票，绑定不成立）。 stderr 上的警告行，每行一行，报告由 lay 携带的一块（有多少个单元格以及为什么，以 `follow.hold.lay` 上 `--loop-dir` 或 `sway.json hold.lay` 上 `--frames`)，和为 `renormalised_px`, `walked_px`, 和 `read_folded_px` 当在某个单元格中不为 0 时（在多少个单元格中，最多有多少 px 和在哪个单元格中，以结尾 `follow.hold.ledger.<key>` 上 `--loop-dir` 或 `sway.json hold.ledger.<key>`)。 命令 stdout JSON 增益 `hold` 以 `pieces` （计数）， `lay_cells`, 和 `read_folded_px_max`.

在非零退出的情况下拒绝运行，不写并保持循环，当使用 `--hold-mask` 没有 `--band` 和 `--region-mask` 时 （“--hold-mask 保持像素在它们周围的区域时保持像素；它需要--band”），或使用`--region-mask` 不带`--region-over` （“--region-mask 已经保存了区域之外的每个可见像素；--hold-mask 是带的，或者与 --region-over 的像素一起离开的像素”）； 当一个掩码的大小不如单元格时（“--hold-mask是WxH，单元格是WxH：在单元格上绘制蒙版，像素表示像素”）； 当一个掩码不保存像素（“不保存像素（alpha 128 或更多，或没有 alpha 的光）”）； 未读文件时（“...：不读取（...）”）； 当 PNG 的文件夹计数与单元格数不匹配时（“--hold-mask 包含 n 个掩码，并且有 m 个单元格：一个文件夹按名称顺序提供每个单元格一个掩模”）； 或者当文件夹中没有 png 时（“一个没有 png 的蒙版文件夹”）。 该选项适用于 `--loop-dir` 和 `--frames ... --out ...` 以及 `--read-on` 下的选项。 别名 `video-follow` 采用相同的标志。 `video-sway-inspect` 不采用 `--hold-mask`。

<a name="a-region-given-as-a-mask---region-mask"></a>
#### 一个作为掩码给出的区域：`--region-mask`

仅使用 `--region` 的区域是权重从其中心下降的椭圆，而 `--band` 一个由边距生长的椭圆在其外部的一块像素上移动，因此无论哪种方式，该部分附近的像素都会随之移动： 腹部或腰部下方，手臂旁边有一只手臂。 `--region-mask MASK.png|DIR` 将该区域作为零件自身像素的掩码而不是椭圆的权重：零件移动，其外的每个可见像素及其软边保持其在每个单元格中的字节数，以任何增益。 椭圆 (`--region`) 仍然是必需的：它们仍然说每个区域的增益（折叠规则和 `--on-fold`）以及 `--band-up` 的形状所在的位置。 默认为关闭； 当它没有被读取或写入时，条带、帧和记录是字节的字节（使用 `--band`，带有 `--band` 和 `--hold-mask`，并且两者都没有）。

掩码是在读取区域的单元格上绘制的PNG（第一个单元格；参考框 `--reference`; 或在 `--read-on`，切割的第一个单元格所在的单元，像素的像素大小。 一个像素在掩码中，其中 png 的 alpha 为 128 (`ALPHA_SOLID`) 或更多； 其中 PNG 没有 alpha，其中灰度值为 128 或更多（完全读取为 `--hold-mask` 读取其PNG）。 或者，它需要一个 PNG 文件夹，每个单元格，按文件名顺序排列，其中每个单元都是给定的区域中的区域（无携带）。 何时 `--region-crease` 被传递（默认为关闭），在佩戴之前，面具的下边缘移动到其下方的折痕（`crease_of`）：在掩模的每列中，其最低像素的实体像素中有一个实心像素（该部分位于更多的图形上），最暗的实心像素0.299 R + 0.587 G + 0.114 b) 从 `CREASE_UP` (5) 低于该最低像素的行 `CREASE_DOWN` (3) 找到它下面的行； 然后将行作为中位数 `CREASE_SPAN` (2) 列（5 列），向下取整； 掩模在该行下方切割并用列的实心像素填充到它，而最低像素下方有清晰像素的列（零件的自由边缘，在空中）保持原样。 在 `--region-shrink PX` 下（默认 `SHRINK_DEFAULT`, 2; 0 保持掩码；一个整数，0 或更多） 而它的4个邻居都在掩码中；通过单元的边缘没有是），因此绘制的一个大的掩模将位于部分外面的东西。 折痕先跑，然后收缩。 使用 `--region-crease`，面罩在磨损之前的折痕处结束，磨损 (`--region-shrink`) 也将整个面罩佩戴在折痕行中，就像其他所有边缘一样。 因此，记录的 `mask.box` 结束折痕行上方的 `--region-shrink` 行（默认为 2 行）。 在 `--region-over`下，该区域再次向下延伸到每个单元格中的折痕（参见该小节）。 一个掩模由其自己的像素（`carry_region`）携带到每个单元格中：在其绘制的单元格上修剪（在佩戴之前）的掩模的实心像素（alpha 128 或更多），与带的搜索匹配（`carry_match`: `CARRY_SEARCH`, 9 px , 子像素位置的抛物线, 在从它被绘制的单元格的循环顺序中。 在每个单元格中搜索两个猜测：首先是之前的单元格所在的区域（从它被绘制的单元格中绘制的，对于第一个单元），第二个圆单元自己的身体放置（轮廓的运动）； 对与此有较小差异的猜测（之前的单元格在平局）的猜测中说出（“之前”或“放置”）。 既不安定（没有图案的布料，搜索边缘最少的布料），单元格保持细胞的携带，从不单独放置，记录和警告行说明哪个单元格和为什么（对于每个猜测，为什么它没有沉降），因为一个部分从一个单元格移动到 接下来，轮廓可以在轮廓变化的地方远离它。 磨损的掩码由该进位移动（读取双线性，它覆盖的像素的一半或更多），并且在每个单元格中，区域是那些在该单元格中是实心的像素。

在每个单元中，像素被划分成集合（`region_sets`）。 如上所述，该区域是该单元格中的掩模像素。 它的软边是每个像素在 `REGION_SOFT` (2) 的 4 个邻居步长中不不透明（0 和 128 以下的阿尔法）不透明，也不在区域之外的另一个实心像素旁边； 它随区域移动。 保持像素是所有其他可见像素（Alpha over 0），每个单元都将其字节保留在每个单元中。 空气是 `ceil(reach) + REGION_AIR` (2 px) 区域内的每个清晰像素 (alpha 0) 的每个区域的 8 个邻居步长，其中 reach 是移动的到达区域移动的范围； 该区域进入其中，而更远的清晰像素保持清晰。 `--region-over` 会改变软边缘和保持的像素，如下面的部分所述。

在该区域上，其软边和空气重量为 `sin²(pi/2 x d)`，其中 `d` 是到 rim 单位中最近保持像素的距离：椭圆 `Lx` PX 跨和 `Ly` PX 向下， `d = min over held pixels q of sqrt(((x - qx)/Lx)² + ((y - qy)/Ly)²)`和 1 其中没有保持像素更接近（准确地计算，沿着每一行的最少，然后通过 `rim_distance`向下每一列）。 其他地方的权重为 0。因此，保持像素的权重为 0，并在区域内上升到 1（整个移动），至少 `Lx` 跨和 `Ly` 从每个保持的像素向下。 `Lx` 和 `Ly` 被读出移动：每个从折叠规则的最小带开始，以最大程度地移动到单元格上， `ceil(most x pi / 2) + 1`, 次 `--region-rim SCALE` （默认 `RIM_DEFAULT`, 1.0; 1 或更多），四舍五入； 然后两者都加宽，一次一个px，直到 `(pi/2) x sqrt((dx/Lx)² + (dy/Ly)²)` 最多是 `RIM_SLOPE` (0.9) 在每个单元格中，其中 dx 和 dy 是单元格在增益中移动和向下移动的区域，这些区域移动（`rim_bands`)。 移动不会折叠，因为 `sin²(pi/2 x d)` 最多上涨 `pi/2` 每单位 `d`, 和 `d` 最多上涨 `1/Lx` 每个 px 和 `1/Ly` 每个 px 向下，因此沿移动像素至少保持 `1 - RIM_SLOPE` (0.1) 的面积，并且移动比保持的像素更远，因此没有读取会降落在具有一半权重的保持像素上。 更广泛 `--region-rim` (1.5，说）使边缘更温和：部分移动较少。 没有 `--band-up`，折叠规则在下没有半径 `--region-mask` （改为从移动中读取轮辋），并且不会降低任何增益：在记录中，每个区域的折叠条目具有 `radius_px` 空， `ratio` 0 和 `gain_limit` 空。 `--gain` 像以前一样设置零件移动的距离，并且分类帐记录每个单元像素移动的最多区域。

使用 `--band-up FLAT[,PX|auto]` 时，权重是 RIM 和上产量中的较小者，其中收益是带 `--band auto --band-margin auto --band-up FLAT[,PX|auto]` 的权重（每个区域的椭圆由其自身像素携带） 一个乐队携带它）； 因此，在中心上方的零件在其下方产生轮辋规则。 产量被检查为带：折叠规则读取其最窄的波段，然后其最陡坡（在 `--on-fold refuse` 下拒绝，说给 `--band-up` 一个更宽的带，在 `--on-fold lower` 下的增益 降低）； 然后在增益区域移动时读取轮辋。 外行的收益率在 `--band` 下发出警告。

该区域的每个像素、其软边缘和空气在整个移动过程中使用预乘双线性采样（波段的采样，`draw_held` 没有短读）进行读取。 从其他三个像素中读取其四个像素的读数，它们的重量的一半或更多（“重新归一化”），否则一次移动它的移动的 1/`HOLD_STEPS` (1/16) （“行走”）； 轮辋使读数不把一半的重量放在保持的像素上，所以步行计数为0。在`--region-over`下，步行计数不再总是0：在区域下方的数字下方的空中读取，超过带子，可以取出该数字的一个保持像素 并被退回（并且，对于这些不是 0 的任何计数，警告行报告它）。

在条带元数据下 `follow.region_mask` （和 `region_mask` 在 `sway.json` 上 `--frames`)，唱片店 `policy` (`own-pixels-mask/held-outside/rim-sin2/1`), `asked` (`per_cell`, `sha256`：文件的文件或每个文件的列表， `rim`：规模， `shrink_px`, `crease`: true/false, `up`: `{flat, band}` 或 null ，当给定时， `over: true`, `hold` （持有面罩的 `{per_cell, sha256}`，或为空），和 `shear: S`), `soft_px` (2) 和 `air_px` (`ceil(reach) + 2`)。 它记录 `rim` (`across_px` 对于 lx， `down_px` 对于 ly， `least_px`: 它开始的两个乐队， `slope`: 最陡 `(pi/2) x sqrt(...)` 在单元格上， `slope_bound`: 0.9，当给定时， `shear_px` ([across, down]: 剪切的最小边缘要求））； `mask` (`px`：其像素数与 `box`和 `carried_by_px`：它所携带的实心像素； 文件夹为空）； `crease` （每个掩码， `rows`：按列键，每列的行， `free_columns`；不询问时为空）； `carry` (`search_px` 9 和 `cells`: 每个单元 `px`, `from`: `base`, `pixels` 或 `before`, `guess`: `before` 或 `lay` 由其像素携带， `why` 保存单元格之前的单元格， `least`和 `curvature`； 文件夹为空）； `kept` (`{cell, why}` 对于之前保持单元携带的每个单元格）； 和 `up` （作为频段记录的上产量形状： `reach_px`, `band_px`, `margin_px`，每个区域 `flat_px`, `band_px` 和 `steepest`，它的 `carry` 和 `lay`; 没有 `--band-up`的空值。 条带的 `carry_basis` 是乐队的（`CARRY_BASIS_BAND`).

记录的 `ledger` 列表，每个单元格都有 `<key>_max` 列表： `region_px`, `soft_px`, `air_px`, `held_px`, `held_changed_px` （持有像素不保留字节的字节；0）， `move_most` ([px，x，y] 移动最多的区域像素；null 使用 `move_most_max`, `pressed_px`, `pressed_box`, `area_least`, `stretched_px`, `stretched_box`, `area_most` （频段的分类帐计算它们：在 `PRESSED` 0.85 或 `STRETCHED` 1.15 上方留下的实心移动像素）， `folded_px` （移动像素 移动占据源面积的 0 或更少）， `jacobian_min` （任何移动像素占用的最小区域；移动和读取是一字段）， `read_held_weight` ([weight, x, y]: 读取的四个像素放在保持像素上的最大权重； null null where none), `read_held_half_px` (读出一半或更多), `renormalised_px`和 `walked_px`。 stderr 上的警告行，每条，报告保持细胞携带之前的细胞（”--region-mask 保持单元之前在n个单元中的携带，它自己的像素既不是圆形所在的单元，也不是围绕着层（单元k：为什么;...）”，结束 `follow.region_mask.kept`); 一个区域，其 `--band-up` 产量由外行携带（结束 `follow.region_mask.up.lay`); 和 `held_changed_px`, `pressed_px`, `stretched_px`, `read_held_half_px`, `renormalised_px` 和 `walked_px` 当某些单元格不是0时：“--region-mask: <what> 在 n 个单元格的 x 中，高达 m px (cell k)" （用于按压和拉伸的最小或最大区域和位置），结束 `follow.region_mask.ledger.<key>` 上 `--loop-dir` 和 `sway.json region_mask.ledger.<key>` 上 `--frames`。 命令 stdout JSON 增益 `region_mask` 以 `kept_cells`, `rim_px` ([lx, ly]), `move_most_px` 和 `walked_px_max`.

作为最后一次检查，拒绝运行，命名为引擎的故障，如果 `jacobian_min` 为 0 或在任何单元格下，则无写任何内容：“--region-mask 的 RIM (LX px 跨越，向下) 保持移动 r px 最多取一个像素区域的0.9，并且cell k的移动将图片完全折叠（...）；这是引擎的故障 - 什么也没写”。 在非零退出的情况下也拒绝运行，不写任何内容并保持原样：使用 `--band`（“--region-mask 移动该区域自己的像素并保持周围的每个可见像素，重量下降到内部边缘 它；--band 将一个椭圆移动到它外面的一个带上：给其中一个”）； 与 `--band-margin` （“--band-margin 形成带；使用 --region-mask 读取移动 (--region-rim)”）； 一个区域的第五个数字 `flat` （“--region-mask 给出区域作为掩码，区域的第五个数字（平面，...）塑造椭圆的权重：将区域作为掩码 cx,cy,rx,ry 与 --region-mask"); 使用 `--stretch-floor`（“--stretch-floor 读取来自区域中心的权重；使用 --region-mask，边缘随着移动而变宽”）； 带`--hold-mask`不带`--region-over`（“--region-mask已经保存了区域外的每个可见像素；--hold-mask是带的，或者与--region-over 其层遗留下来的像素”）； 在 `--region-over` 下，`--hold-mask` 被拒绝为频段的 `--hold-mask` PNG 读数拒绝（大小、无像素、不读取、文件夹计数、无 PNG）； 当 `--region-rim` 低于 1 或不有限时，例如 `nan`（“--region-rim 是轮辋开始处的折叠规则的最小带，1 或更多；得到 x”）； 当`--region-shrink`为负时，对于python调用者，对于不是整数的`region_shrink`也不是整数（“--region-shrink是掩码佩戴的px，一个整数，0或 更多；得到 x"); 当 `--region-rim` 时，`--region-shrink` 或 `--region-crease` 不带 `--region-mask`（“--region-rim、--region-shrink 和 --region-crease 形状区域掩码；他们需要 --region-mask"); 当 `--region-over` 时，`--region-over-solid`、`--region-rim-round`、`--region-shear` 或 `--region-membrane` 没有 `--region-mask` （“--region-over、--region-over-solid、--region-rim-round、--region-shear和--region-membrane塑造一个区域掩码；他们需要 --region-mask"); 当 `--region-membrane-unpin`、`--region-clear-alpha`、`--region-floor-beside` 或 `--region-own-outline` 没有 `--region-mask` 时（“--region-membrane-unpin， --region-clear-alpha、--region-floor-beside 和 --region-own-outline 塑形区域掩膜；他们需要 --region-mask")； 当`--region-clear-alpha`在1到127之外，或者不是python调用者的整数时（“--region-clear-alpha是一个像素被读取为清晰的alpha，一个整数从1到127（在一个实体下） 像素）；有 x"); 当 `--region-floor-beside` 为负或不是整体时（“--region-floor-beside 是 px，一个整数，0 或更多；有 x”）； 当 `--region-own-outline` 为负或不是整体时（“--region-own-outline 是 px，一个整数，0 或更多；有 x”）； 当`--region-shear`为0或以下，或不有限时（“--region-shear是最重要的一种方式，一种方式可以通过另一种方式上升，px一个px，超过0；得到x”；对于python调用者，一个值 那不是一个数字给出“--region-shear是px一个px，超过0；得到x”）； 当一个掩码的大小不如单元格时（“--region-mask 是 WxH，单元格是 WxH：在单元格上绘制蒙版，像素表示像素”）； 当一个文件夹保存不是单元格数的pngs计数时（“--region-mask 保存n个掩码，有m个单元格：一个文件夹按名称顺序提供每个单元格一个掩码”）； 当掩模覆盖的单元格没有实心像素时（“--region-mask 没有绘制它所绘制的单元格的实心像素：没有要携带的区域”）； 当收缩不留下任何东西时（“--region-shrink n 将区域掩码戴上：没有像素可以移动”）； 并且由于 `--hold-mask` 的 PNG 读取拒绝：当文件未被读取时，当遮罩不包含像素或文件夹没有 PNG 时。

选项（`--region-mask`、`--region-over`、`--region-over-solid`、`--region-rim-round`、`--region-membrane`、 `--region-shear`、`--region-membrane-unpin`、`--region-clear-alpha`、`--region-floor-beside`和`--region-own-outline`）在`--loop-dir`和ON上工作 `--frames ... --out ...` （帧获得带状单元和相同的记录），使用 `--reference`，以及在 `--read-on` 下，其中从剪切中携带的转动环路被移动到单元格中。 别名 `video-follow` 采用相同的标志。 `video-sway-inspect` 不带它们。

<a name="a-region-laid-over-the-figure-under-it---region-over"></a>
#### 一个区域覆盖在其下方的数字上：`--region-over`

仅使用 `--region-mask`，该区域外的每个可见像素都是边缘的锚（在保持像素处的权重为 0 并在边缘上方以 `sin²(pi/2 x d)` 上升）。 区域位于更多图形上（位于其下方身体的部分），位于其下边缘引脚下方的保持像素位于边缘：下边缘几乎不移动，而零件的其余部分则在移动。 `--region-over` 将区域放在其下方的数字之上。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、帧和记录是字节的字节。

每个单元格（`layer_sets`，然后 `lay_over`），在区域的下边（每列：该列下该区域的最低像素下的第一行的行；对于超过该区域侧面的列，在 区域最近的列，最左边的领带；在该区域的列和`air` PX中每边；`air` = `ceil(reach) + REGION_AIR`，与空气相同的到达区域 移动到），每个保持的像素，无论是否实心，都不是边缘的锚（`--hold-mask` 中的一个像素都没有离开）。 因此，下边缘与区域的其余部分一起移动。 该带是该区域及其软边缘的 `air` 8 邻段步进中的那些像素（实心与否）。 它们也移动，并在它们上绘制层。 层（`lay_over`）仅绘制带子：区域自身的像素（区域、其柔和边缘和对抗空气的轮廓，预先乘以）在移动时读取，由它们的alpha铺设在层的像素自身颜色上 （alpha over 0），波段像素的字节没有； 它的轮廓像素是单独的层。 区域移动的空气由 `draw_held` 在移动时绘制，因此它显示了移动带来的内容，而不是旁边的固定数字。 在该区域从其下方提起图形的情况下，其像素在移动时读取其下边缘下方的图形（没有自己的列读取，不再有夹子的第一行）。 将一块 `--hold-mask` 留在下边缘下方：它保留其字节，并读取该区域将从其他像素中读取它，因此没有孔打开； 这些像素都不计入提升（该部分不再被拉入升降机中）。 由于区域提升像素的位置在移动时是普通读取的，因此图形的软面旁边的区域像素，其读出的是软的一面，而空气经过它的内容与所读的一样柔软：该区域向图形移动的位置，该区域在该柔软面上的列显示比行中的一侧更薄。 该地区离开。 `draw_held`的计数（`renormalised_px`，`walked_px`，`read_held_weight`）现在读取它绘制的每个像素：区域，软边，空气和区域提升的位置 （带子和膜移动的东西不是为它们保留的像素）。 因此，在 `--region-over` 下，步行计数不再总是 0：在区域下方的数字旁边，通过波段，可以获取该数字的一个保持像素并被走回（并且，对于这些不是 0 的计数，警告行报告 它）。 分类帐记录 `lifted_px`：在移动时读取的区域的像素在该区域及其软边缘下方的一半以下，在其下边缘下方的像素上的一半或更多。

在 `--region-over` 下，该区域的软边缘是 `REGION_SOFT` 中的每个像素不不透明（0 以上，低于 128）（2）该区域的 4 个邻居步长，除了另一个实心像素或 不，没有人被排除在外； 它随区域移动。 （没有 `--region-over`，该区域外另一个实心像素旁边的一个软像素被固定。）在它下面的图形旁边，它会作为该区域轮廓的幽灵留在后面。 在该区域的下边缘下，只有这样一个不接触区域（8-neighbour）外的实心像素的像素是软边缘； 一种可以做到的是人物自己的柔软面，它留在原处（它在乐队中）。 一个实心带像素，是该区域自身对抗空气的轮廓（在一个既不是实体也没有被遗弃的像素，区域和它的软边缘的 2 px 内，并且没有接触到区域外的其他实体像素）与图层一起离开空气并留下空气 它。 与其下方的图形接触的轮廓像素或遗漏的像素保持其字节的字节。

使用 `--region-over` 时，`--hold-mask MASK.png|DIR` 将该图层的像素命名为像素，例如放在零件上的手臂。 像素 `--hold-mask` 命名的区域掩码在该单元格中覆盖的区域的名称是：它们随之移动，不是边缘的锚点，也不是固定的。 只有它命名的区域蒙版没有覆盖的像素像以前一样被遗漏：区域的，从不在它的柔软边缘，从不在带子或膜中，从来没有被 `--region-own-outline` 长大，永远不会被拉过； 保持，边缘的锚，保持它们的字节。 只有 `--region-over` 也是如此。 在一个频段（`--band` 和 `--hold-mask`，另一个路径）每个像素 `--hold-mask` 名称都像以前一样保持，它命名的像素永远不会是区域。 掩码被读取并完全按照带的`--hold-mask`（在单元格上绘制的一个PNG，分割成8个连接的部分，每个由自己的固体像素携带并由`HOLD_GROW`生长） px，当一块由外行携带时带有相同的警告；或按名称顺序保存每个单元格一个 PNG 的文件夹）。 记录的保持像素和分类帐计数然后是绘制单元保留的那些：每个保持的像素，但带子像素着陆。

使用 `--region-crease`，在每个单元格中，该区域再次到达折痕处 (`crease_reach`)：折痕的行（它的列和在单元格上绘制的行；两条折痕列之间的列 更接近一个人的行，左边的人在领带上被带入单元格，通过蒙版的携带（圆形到最近的一半到均匀；行向下舍入），并且在区域中包含像素的每个折痕列中，单元格的实心像素从 区域的最低像素到折痕的行加入该区域。 折痕是图片自己的边缘，因此层在每个单元格中都到达它，而在其他地方仍然佩戴面罩。 没有 `--region-over` 没有什么可以回头：磨损的面具是区域。

在记录中， `asked` 收获 `over: true` 和 `hold` （持有面罩的 `{per_cell, sha256}`，或 null）仅当 `--region-over` 被给予。 创纪录收益 `over`: `policy` (`under-edge-free/band-laid-by-alpha/air-and-lift-by-move/crease-reach/2`), `band_px` （乐队的触手可及， `ceil(reach) + 2`）和 `left_out` （没有 `--hold-mask`; 其他 `grow_px` （3，或文件夹为空）， `pieces` (`{px, box}` 每件； 没有文件夹）， `carry` (`search_px` 9 和每个单元 每块的携带，作为一个货舱； 文件夹为空），和 `lay` (`{cell, piece, why}` 对于由外行携带的每件作品））。 STDERR上的一条警告行命名了一个遗留物被放置在其中的单元格：“--hold-mask （什么 --region-over 离开）由身体的躺在n个细胞中携带，它自己的像素没有确定（cell k，片段i：为什么；...）”，结束 `follow.region_mask.over.left_out.lay` （或 `sway.json region_mask.over.left_out.lay` 上 `--frames`).

每个小区，仅使用 `--region-over`，分类帐以其 `<key>_max` 列出每个计数：`band_px`，`over_px`（带像素层覆盖一半或更多，其轮廓 不计数），`edge_px`（与图层相连的轮廓），`lifted_px`（移动时读取的区域的像素在该区域及其软边的一半以下，在其下边缘的像素上的一半或更多）， `left_out_px`（像素 `--hold-mask` 命名区域掩码覆盖的区域，该区域保留），`cover_depth_px`（层覆盖带的深度：从区域及其软边到的直线距离 它所覆盖的最远像素；最多可到达带的范围）和`edge_folded_px`（在1px内折叠，4-neighbour，保持像素的位置：图层停止的位置，波段保持其字节 移动到 0，即图层的边缘，而不是移动的折叠；这些被计数，并且 `folded_px`、`jacobian_min` 和上次检查的拒绝像以前一样读取其他移动像素）。 `draw_held`的计数（`renormalised_px`，`walked_px`，`read_held_weight`）现在读取它绘制的每个像素：区域、软边、空气和区域提升的位置 （带子和膜移动的东西不是为它们保留的像素）。

<a name="the-rim-widened-for-the-shear---region-shear-s"></a>
#### 剪切变宽的边缘：`--region-shear S`

单边宽度（`Lx` 横跨，`Ly` 向下）被读出单独沿着这种方式移动（`rim_bands`）。 大部分向下移动的零件具有一个狭窄的边缘，因此它的向下移动从 0 上升到整个移动，仅跨越几个 px：跨过高达 `pi/2 x (most move down) / Lx` PX 的边缘的步长，这显示为沿零件侧面的撕裂。

`--region-shear S`（每像素点数，0 以上）加宽边缘，使以一种方式移动以另一种方式在边缘上升，最多每 PX： `Lx` 至少 `ceil(pi/2 x (most move down) / S)` 和 `Ly` 至少 `ceil(pi/2 x (most move across) / S)`，在增益区域中的单元格上的最大值（`shear_floor`）。 每个都被视为较大的，并且边缘 `rim_bands` 读取（在其扩展为 `RIM_SLOPE` 之后），因此它只会降低斜率。 `--region-rim` 仍然缩放它开始的边缘。 没有它，边缘会像以前一样读取。 与扩大 `--region-rim` 不同的是，随着各路的移动而双向扩大，`--region-shear` 以另一条路移动。

在记录中，`asked` 仅在给定时获得 `shear: S`，`rim` 增益 `shear_px` （[across, down]: 剪切最少的边缘要求）仅在给予时才要求。

带 `--region-over` 或 `--region-shear` 时，分类账还读取区域的边沿，每个单元格：
- `step_across_most` 和 `step_down_most`：两个像素并排和两个像素之间绘制的移动步数最多，在单元格中显示为切割，`|m(p) - m(q)|` PX，以及其中（`[step, x, y]`，x 和 y 两者的左或上像素；null 其中没有两个）（`move_steps`）； 在 `--region-over` 下，不会读取频段的像素（图层在它们上面滑动）。 在单元上，它们最大的记录为 `step_across_max` 和 `step_down_max`。
- `still_strip`：条带一个不在其侧叶上的区域（`still_strip`）：该区域的每行，在每次运行的每一行，有多少实体像素位于 图的一侧（一个像素不是实心的，或者一个像素 `--hold-mask` 离开），没有一个是区域的（0：区域到达它的一侧）。 出路再次与该区域或单元的边缘相遇的一端未被读取。 它记录每个单元 `{median, most, ends, covered}`：中值和最大宽度，读取的端数，有多少不超过整个边缘（`Lx`）； null 没有端被读取。
- `tip`：区域的尖端（`tip_shape`）：`TIP_COLS`（10）最外边的列（右侧或左侧），其最外边的列，其像素中的更多像素接触空气（ 就在领带上）； 这些列及其行的窗口与 `TIP_AIR` (8) PX 周围的空气 (`box`)； `TIP_RING` (3) PX 内的像素环与窗口中的空气中的空气，保留了 `TIP_OFF` (2) 另一个实体像素 (`ring_px`) 内的像素； `shape_px`：绘制的轮廓与最适合它的移位移动的源轮廓有多远，在该偏移上的环上的 `|alpha drawn - alpha source moved|` 的总和（`TIP_SEARCH` 内的整个 px (6) px，然后是四分之一和二十的一个 px 圆形），超过环上源 alpha 的梯度之和：平均 px 尖端的轮廓一旦移动被移走，尖端的轮廓就会偏离它自己的形状（0：尖端整体移动）； `shift`：这种转变； 和 `move_mean`：从移动字段中的尖端自身实心像素的平均移动（移位在其上的任何位置都适合直线轮廓，因此偏移不是移动的度量）。 它是每个单元格记录的，或者在区域没有像素的地方为空。 在单元上，`tip_shape_max` 和 `tip_move_max` 记录 `[value, cell]`。

<a name="only-the-solid-pixels-under-it---region-over-solid"></a>
#### 仅其下方的实心像素：`--region-over-solid`

仅在 `--region-over` 下，该区域下边的每个保持像素，无论是否实心，都不是 边缘和下边缘的软像素接触区域外的实心像素是图形自己的软面，留在带中。 使用 `--region-over-solid` 时，只有下边缘下方的实心像素（Alpha 128 或更多）从边缘中自由放置，并放置在带中以供图层绘制。 那里的其余部分（alpha 1 到 127）留在原处，仍然是边缘的锚，并且永远不会被拉过。 区域的软边缘（`REGION_SOFT` 中的像素不不透明（2）4-邻居的区域，没有被遗漏）也与其下边缘下的区域一起，无论它接触到什么，而不是交给图形 它触摸区域外的实心像素。

该选项需要 `--region-over`； 没有它，运行会被拒绝（“--region-over-solid 表示放置在图形上的区域下的哪些像素被布置；它需要 --region-over”）。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、帧和记录是字节的字节。

在记录中，`asked` 仅在给定时获得 `over_solid: true`，`over` 增益 `solid: "under-edge-solid-free/soft-edge-with/1"` (`OVER_SOLID_POLICY`) 仅在给定时。

<a name="the-rim-held-round-beside-it---region-rim-round"></a>
#### 在它旁边的轮辋：`--region-rim-round`

在 `--region-over` 下，位于下边缘的是没有边缘的锚。 在该区域旁边的保持的数字（在列中没有到达其下边缘的列中）在其最近列中的区域下边缘的行中停止。 在该区域的下边沿更低的地方，该角下方的区域的像素在边缘的高度 `Ly` 上与其相距较远。 `Ly` 是下移的折叠规则带（`rim_bands`：最下移次数 pi/2，向上四舍五入，加上 1 像素，仅在斜率最多时才加宽 `RIM_SLOPE`、0.9），所以它只是宽到不能折叠，不够宽，不能轻轻地上升。 `--region-shear` 只通过移动来扩展 `Ly`，这对于大部分向下移动并保持 `Ly` 的部分来说很小，因此向下移动在这几行上上升 `pi/2 x (move down) / Ly` 每像素 PX。 这会在该区域内产生从一行到下一排的陡峭步骤。

`--region-rim-round` 将边缘圆放在该区域旁边。 该区域旁边的保持像素（在它未到达的列中，其下边缘，`floor`）保持边缘圆形。 它们的距离与轮辋的两个宽度中的宽度一样宽（`r = max(Lx, Ly)`），与以前一样宽。 在拐角下方，下移最多每 PX 上升 `pi/2 x (move) / r` PX。 标志需要 `--region-over`； 没有它，运行被拒绝（“--region-rim-round 将边缘圆放在图形上方的区域旁边，其下边缘不容纳任何东西；它需要 --region-over”）。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、帧和记录是字节的字节。

在记录中，`asked` 仅在给定时才获得 `rim_round: true`。 `rim` 仅在给出时才获得 `round` (`{policy: "beside-above-floor/round-wider-width/1", px: r}`, `RIM_ROUND_POLICY`)。

<a name="a-membrane-under-its-lower-edge---region-membrane-n"></a>
#### 下缘下的膜：`--region-membrane N`

`--region-membrane N`（一个整数，0 或更多）用它的移动来拉伸区域下方的数字，而不是让区域滑过它。 它需要 `--region-over`； 没有它，运行被拒绝（“--region-membrane 将图形移动到覆盖在它上面的区域；它需要 --region-over”）。 一个负值或非整体值被拒绝（“--region-membrane 是膜到达该区域的下边缘多远，一个整数 px 经过第一个，0 或更多；得到 x”）。 区域的下边缘（`below` 集，实心与否，以及 `--region-over-solid` 的非不透明像素）在该区域的 n + 1 px 内（直线） PX，一个圆形边缘 n + 1 px 宽）作为膜移动，省略了 `--hold-mask` 遗漏的像素，并勾勒出与图层一起带的带子上的像素。 膜（`--region-membrane N`）现在通过通道而不是共轭梯度求解。 它移动的每个像素从该区域的最近像素的移动开始，其软边缘的移动（在 n + 2 轮中，每个尚未到达的像素在 8 邻居处，取出其移动的平均值；一个像素从未到达的位置保持其移动。 自己），作为其与它们的距离的 cos² 下降到 n + 1 px。 然后通过一次，所有的都一次，每个都成为其4个邻居的平均移动的平均值（区域自己在区域上的移动，它的软边和它在带子上的轮廓；每个其他图形像素上的0；一个清晰的像素不是 邻居），直到传球不移动 `MEMBRANE_STEP` (1E-4 px) 或更多，`MEMBRANE_PASSES` (1200) 最多通过。 不再遗漏任何一块：膜的每个像素都会被它移动（遗漏一块没有其他图形像素的旧规则）。

膜像素是通过它们的移动（`draw_held`）绘制的，并且永远不会铺设：图层绘制的带丢失了它们，并且它们没有被握住。 移动从该区域的最后一行到其下方的行，按区域滑过图形时所采取的步骤的份额向下移动。 太短的膜可以折叠图片。 当一个折叠落在一个膜像素上或1个像素（8邻）内时，最终检查通过命名膜拒绝，报告悬挂在n + 1 px、细胞和像素区域上的移动，并指出需要更长的膜或较小的移动， 以“没有写入”结尾（而不是将折叠称为引擎故障的轮辋消息）。 默认为关闭； 当它没有给出时，它的任何内容都不会被读取或写入，条带、帧和记录是字节的字节。

在记录中， `asked` 收获 `membrane_px: N` 只有当给予时。 `asked` 收获 `membrane_unpin: true`, `clear_alpha: A`, `floor_beside_px: N` 和 `own_outline_px: G`，每个仅当给定 `--region-membrane` （和 n，g 超过 0）。 `over.membrane` 记录 `policy` (`under-edge-within-n/spread-cos2-start/figure-4-mean-passes/2`, `MEMBRANE_POLICY`), `reach_px` (N + 1), `step_px` (1e-4) 和 `passes_most` （1200）。 每个单元的分类帐记录（与 `<key>_max` 摘要）： `membrane_px` （像素移动）， `membrane_most` ([PX，X，Y] 其中最之一移动，或 NULL 在没有移动的地方），并且 `membrane_folded_px` （在膜上或其 1 px 内折叠）。

<a name="the-membranes-own-keys---region-membrane-unpin---region-clear-alpha---region-floor-beside---region-own-outline"></a>
#### 膜本身的键：`--region-membrane-unpin`、`--region-clear-alpha`、`--region-floor-beside`、`--region-own-outline`

`--region-membrane-unpin`：膜的移动也不是边缘的锚，因此该区域的移动不会在其下边缘下方的第一行下降到无（使用 `--region-over-solid` 一个不透明的像素在下边缘移动） 没有它的膜和轮辋的锚）。

`--region-clear-alpha A`（从 1 到 127 的整数）： alpha a 下的一个像素被设置为清晰 区域移动和保持（它的软边，被保持的像素，空气，它的下方 边缘、带）和膜的图形； 单元的字节保持自己的状态。 人物旁边的一片尘土，什么也没有。

`--region-floor-beside N`（整数，0或更多；没有它的0）：除了该区域的列外，它的下边是该侧n px内列的最低像素，而不是其最近列的列 一个人。

`--region-own-outline G`（一个整数，0或更多；0为没有它）：在集合之前，该区域在g 中增长4个邻居的实体像素 4-邻居的清晰像素步长，从不在其下边的线下（最近区域列的最低区域像素下的每一列的行，生长在生长之前的区域），从不离开像素`--hold-mask`。 其面具被带入单元格的轮廓与它一起移动：这些像素是该区域的，不是保持的，没有锚点。

拒绝（非零退出，没有写，循环原样）：没有 `--region-mask` 的四个中的任何一个：“--region-membrane-unpin，--region-clear-alpha， --region-floor-beside 和 --region-own-outline 塑造区域掩模膜；他们需要 --region-mask"； `--region-clear-alpha` 外面的 1 到 127，或者不是 python 调用者的整数：“--region-clear-alpha 是一个像素被读取的 alpha 清晰，一个整数从 1 到 127（在实心像素下）； 有x”； `--region-floor-beside` 负或不整：“--region-floor-beside 是 px，整数，0 或更多；有 x”； `--region-own-outline` 负或不整：“--region-own-outline 是 px，整数，0 或更多；有 x”。 在记录中，`asked` 获得 `membrane_unpin: true`、`clear_alpha: A`、`floor_beside_px: N` 和 `own_outline_px: G` `--region-membrane`（和 n，g 超过 0）。 所有四个选项都只有 `--region-membrane`（每个都需要 `--region-mask` 给出；使用区域掩码但没有膜，它们没有任何形状：相同的字节和相同的记录，没有一个命名）； 默认全部关闭； 关、条带、帧和记录是字节的字节。 它们在 `--loop-dir` 和 `--frames ... --out ...` 上工作，使用 `--reference` 和 `--read-on` 下； 别名 `video-follow` 将它们带走； `video-sway-inspect` 没有。

<a name="inspecting-a-sway--video-sway-inspect"></a>
### 检查摇摆 — `video-sway-inspect`

椭圆在第一个单元格中给出，有人在那里看。 它被身体的运动所携带，没有人看过：一个在胸前摆动的手臂在胸部的椭圆中，随着它的移动，胸部自己的颜色的袖子也是如此，没有多少颜色。 摇摆层不读取像素所属的内容。 `video-sway-inspect`（旧名`video-follow-inspect`）写出某人需要看的东西，并没有移动：

```bash
sprite-gen video-sway-inspect --loop-dir set/front-run/loop --region 136,164,60,50 [--region …] \
  [--gain 2.5] [--on-fold refuse|lower] [--freq 2.4] [--zeta 0.6] [--read-on <sha256>] [--stretch-floor D] \
  [--breathe <breathe.json> [--lag 0.15]] [--gain-across G] --out-dir inspect/front-run [--scale 2] [--columns 8]
```

- 它需要`--breathe`， `--lag`、`--gain-across` 和平面区域与 `video-sway` 一样，并且停留在没有 `--frames` 的循环目录中。
- ** 不读椭圆内的东西。** 每个区域都写 `ownership: "unknown"` 在
  中的每个单元，第一个 包括，从它的中心到它的边缘； 在
  猜测上没有标记或保持单元格。 `solid_px` 计算椭圆（alpha ≥ 128）下的身体轮廓，而不是它们的
  像素。 说出哪个单元格单独容纳部分是为看起来
  在电池板上切割，并为第二个阅读器分开。
  `video-sway` 没有这样的列表：它移动每个单元。
- `follow-inspect.source.png` 将单元格作为切割；
  `follow-inspect.moved.png` 将它们写成 `video-sway` 将它们写、铺设和环状。
  它们是两个文件，因此无论谁说椭圆内的东西都可以被赋予单元格，单独切割
  ，而没有答案。

<a name="7-one-sheet-for-a-set--video-set-sheet"></a>
## 7. 一套一套 — `video-set-sheet`

一套的每个方向都是单独切割的，条带是自己的循环体的结合：
Walk 的牢房比正面宽，耳朵长的方向。 并排铺设，因为它们
是 - 一个 3×3 板，用于游戏引擎的板 - 方向位于不同的高度，板
显示它在玩耍。 `video-set-sheet` 将它们放在一块板上，一块板或发动机可以放置在
is:

```bash
sprite-gen video-set-sheet --loop-dir S/loop --view front --loop-dir W/loop --view side@left \
  --loop-dir N/loop --view back --loop-dir E/loop --view side@right --center base.png --out-dir walk-set --name walk
```

- **ROWS.** 中，按指南针顺序给出 1 个方向 **S, SW, W, NW, N, NE, E, Se** — 顺时针从
  查看器，字符转入的顺序 — 无论循环给出的顺序是什么。 `--view` 将
  行命名为 `video-cycle-align` 行：`front` s，`back` n， `side@right` E、`side@left` W、
  `front_diagonal@right` SE、`front_diagonal@left` SW、`back_diagonal@right` NE、 `back_diagonal@left` 西北
  （`@left` 面向屏幕的左侧）。 与任何
  其他方向相同的方向是一个方向。 给定的方向两次，前视图或后视图（其图像翻转不是
  罗盘方向）和除循环之外的 `--view` 的计数在写入任何内容之前被拒绝。
- **The Centre Picture** (`--center`): 一个透明的静止 — 集合中的图片 A 板在
  中显示 它的中间。 一个没有透明背景的
  被拒绝（首先切断它：`sprite-gen cutout`），
  行没有`body_h`的行。
- **LENGTHS.** 不同长度的帧或帧时间的回路，一帧
  一列和 较短行的最后一个单元格为空； 记录显示 `same_length: false` 和一条警告线
  命名每个方向的长度。 `video-cycle-align` 给出了一个集合一周期长度。

<a name="8-a-walk-or-run-that-stops--video-stop"></a>
## 8. 停下来的步行或跑步 — `video-stop`

停止运行的游戏角色从跑步框架直接跳到其站立图像。 它们之间的框架（介于两者之间）是错误的工具：正如 [loop Repair](loop-repair.md) 所指出的，Rife 涂抹了改变的外观，以及两个图纸的位置 分流远远，腿作为一种填充形状出来； 跑步框架和单独绘制的站立图片都是。 从静止图像（图像到视频）拍摄的每一次步行或跑步剪辑在其开始时都已经包含了一个拍摄的“Stand → Set Off”：身体站立、出发，然后跑进环路被切割的步态。 从剪辑到达环的框架向后播放，开始是静止不动的身体——拍摄的帧，另外两个之间没有制作框架，在剪辑的第一帧上结束，静止的拍摄。 `video-stop` 将此剪辑为环形旁边的单次剪辑：条带、它的侧面（`loop: false`、`hold_last: true`）、GIF、WebP 和报告。 向后播放，运动向后运行（斗篷，种植的脚），这是一个值得关注的成本。 此示例切断运行的停止并以两倍的速度播放：

```bash
sprite-gen video-stop --frames-dir run/frames/keyed --loop run/loop/run.strip.json --out-dir run/stop --speed 2
```

- **SPEED 和帧 CAP.** `--speed 2` 播放其他帧（仍然保持在最后）； `--max-frames N`（至少 2 个）从第一个到静止位置均匀地放置 n 个帧。 每帧显示一个剪辑（`--fps` 默认为循环的 `source_cut` fps，否则为 24）。 比 32,000 PX 宽的条带被拒绝； 通过 `--max-frames` 或 `--speed 2`。
- **HELD cells.** 停滞的剪辑显示一行中的两个或三个单元格上的一张图片。 显示的帧被作为拍摄(`held_fill.same_steps`)和默认情况下(`--fill-held auto`)在运行的第一个单元和下一个姿势之间再次生成，在第一次运行后的每个这样的运行单元 `video-loop` 进行一次切割（[loop repair](loop-repair.md) 第 7 节），在帧上按自己的大小； 一个牢房站在被关押的牢房所在的地方。 停止的打开姿势和它的关闭静止（夹子的第一帧，保持），运行时间长于三个单元格和一个三或三的剪辑。 法官拒绝的框架保持运行，并且没有安装 rife，每个固定的单元都像拍摄一样播放； 每个打印 `video-stop: warning:` 行，第二个命名 INSTALL 命令。 这些是停止在另外两个之间形成的框架。 `--fill-held off` 按照拍摄的方式播放每一帧，每次保持运行时都会有一条警告线。 报告和Sidecar记录`held_fill`作为循环的功能（在交付之前和交付时保持运行，单元格，在单元上姿势），并且Sidecar列出了保持运动的运行意味着它们为`holds` （`from`，`to`，`kind`，`reason`；`held_fill.intended`），其中`inspect-holds`和场景读取 正如持有所指； 没有固定单元格的站点要求没有框架，并且与以前相同的图片。

输出为 `<name>.strip.png`、`<name>.strip.json`、`<name>.gif`（播放一次）、`<name>.webp`（一次播放）和 `<name>.stop.report.json`（或 `--report PATH`）。

<a name="9-pieces-of-clips-played-as-one-move-video-chain"></a>
## 9. 一步一步播放的片段：`video-chain`

一幅画布上的键控剪辑片段作为一个动作播放，在来电者给出的时候。 从多个夹子连接的切割由发动机的用户手工拼凑在一起。 来电者说只有场景知道的事情。 碎片连接的地方：一个姿势都不告诉连接，一个身体在其路径前进的地方被连接起来。 当每一帧显示： 时间从相机和眼睛中读取。 发动机既不挑。 它使帧之间的帧，判断它们，不再显示图片并写下记录。 此示例连接一个 Over Clip 和 Run Clip，其中包含一个单帧桥、一个位置列表和一个保持列表，意思是：

```bash
sprite-gen video-chain --piece over=clips/over:0:45 --piece run=clips/run:12:70 --bridge 1 \
  --places places.json --key green --fps 24 --holds meant.holds.json --refuse ghost,hole,doubled,held --out-dir chain
```

- **The Pieces.** `--piece NAME=DIR:FROM:TO`，按它们播放的顺序给出作品：从..to，两个in，从0计数 DIR 或 DIR/keyed 中的键控 PNG 的名称顺序。 这些作品是一幅画布、一键一键，或者链条被拒绝（2 号出口，没有触摸过）：每一帧尺寸相同； 每件作品都以相同的方式键入； 一价。 每一个都是从`frames.report.json` `video-frames`写在`keyed/`旁边写的（它的报告现在将它命名为它所读取的键，`key_read` `--key` 给出了；报告说只有`auto`，一个较老的，没有关键字，或使用`--key`（绿色，品红色，白色，亮度）和 `--fps` 没有报告代表的文章。 不同意 `--key` 或另一篇文章的报告拒绝了该链。 一篇没有报告和没有旗帜说话的作品被拒绝。 框架不透明的作品被拒绝：链条是关键框架。
- ** 链和桥。** 链是碎片的框架，编号为 0。 `--bridge K` 在 a 之间制作 k 个帧 连接的两个框架，在 K/(K+1)，它们位于链上。 每次连接一次，或每次加入一次。
- **THE TIME.** 时间是三个之一。 默认情况下，链条以自己的速率运行。 `--out-fps F` 将其从第一帧到最后一帧均匀地重新采样（它需要部件的速率）。 `--places FILE` 是每个交付帧的链上的一个位置的 JSON 列表或对象的 `places`； 在任何东西被触摸之前，链条上的一个地方都被拒绝了。
- **frames.** 两个帧之间的位置用 rife 组成，判断为 `video-loop` 判断一个帧 (`held_fill.judge`)，并在 `align.RETIME_T` 的另一部分内再次制造，位于被拒绝的地方的一半空间内。 没有制作框架的地方是更近的帧，以 `warning:` 线和记录中命名。
- **没有再次显示图片。** 读取的帧被读取（`held_fill.same_steps`），每轮帧显示一张图片，该图片表示该列表的意思不是名称，在它旁边的姿势之间再次制作，如 `video-loop` 制作一次剪辑（[循环修复](loop-repair.md) 第 7 节）。 相同的规则使运行时间超过三个框架，链条的开口姿势和关闭姿势。 `--fill-held off` 无。 一块两三张画的一块（`held.measure` 在它自己的框架上）没有填充。 `--holds FILE` 是格式中的保留列表 `inspect-holds` 读取（[资产工具](asset-tools.md#frames-shown-again)），帧数在交付的框架上：按住它并永远不会消失。 然后将帧读取为 `inspect-holds` 读取交货（`qa.holds.inspect`）：一个帧仍然显示在它之前的图片，在没有列表的情况下，链的编号失败，退出 1，它的帧留在 `keyed.refused/` 没有 `keyed/` 交出。 列出保留的意思，或更改位置或碎片。
- **拒绝框架的故障。** 默认情况下，法官可以找到的每个故障都拒绝一个框架： `smear`, `outline`, `ghost`, `torn`, `hole`, `doubled`, `contact`, `held`. `--refuse FAULT,FAULT` 命名那些拒绝的人。 忽略哪些故障是来电者通过查看材料来决定的，就像场景的时间一样； 发动机不选。 一个为什么：没有一条线的艺术被描绘成在 Rife 的每一帧上都造成了轮廓损失，因为黑暗线条独自在那里判断，它可能是材料自己的，没有错。 法官及其酒吧不会改变。 一个不是错误的名字是一个错误，退出2。三件事拒绝 `--refuse` 说： `held` （显示旁边的图片没有帧之间的帧），一个框架的框架必须站在下面（一个框架）`align.RETIME_WINDOW_MAX`）和最终读数。 发现和不拒绝的故障停留在该帧的记录 (`kept_faults`) 和命名帧的 `warning:` 线上。 记录以此运行拒绝的故障打开（`refuse`).
- **no rife.** 不安装 rife 的帧，需要更近的帧，用 `warning:` 线命名 install 命令， 记录是这样说的（`rife`）。 `--gate` 失败，退出 1。没有任何东西的链不需要二进制，什么也没说。 安装和失败的 rife 是一个错误，退出 2。
- **a chain reading.** 一个读取任何内容的链都是错误的，exit 2，从来没有一个链 没有再次显示：没有作品绘制一个图形，没有在框架之前读取的框架（一帧的链），或者它的任何连接都不能被读取。 与其他可以读取的其他连接的连接是 `warning:` 线路。
- **输出和退出代码。** 输出为 `keyed/` (`frame-0001.png` on，一个字节的字节帧 没有任何东西可以复制它的框架），或 `keyed.refused/`和报告。 当读取帧时，较早的运行的 `keyed/` 和 `keyed.refused/` 将被移除，因此失败的运行会移植到没有旧帧的情况下。 重叠的输入和输出被拒绝。 成功时退出代码为 0，1 中再次显示的帧不在列表中（或 `--gate` 没有 rife），2 出现错误。
- **The Record.** 该报告为 `chain.report.json`（或 `--report PATH`）。 它记录`refuse`、`key`、`canvas`、`fill_held`、`gate`和`pieces`。 在 `joins` 下：每个连接的 `from` 和 `into`，它的位距 `steps` 分成两块（它们相邻帧之间的中值步长，ON 姿势读取`video-stop`使用，`gait_fallback.poses`）和`closer`：姿势较近的`--near`帧内的帧对， 最接近的第一个，最多 5 个，`closer_found` 将它们全部计数（这些被告知并且从未被采用；`reads` 为 `why` 错误，无法读取）。 在 `chain` 下：`frames`、每件的位置和 `bridges`。 在 `time` 下：时间设置。 在 `frames` 下：每帧的 `frame`、`place`、`source` (`{piece, frame}`) `{between: [a, b], t}`，带有 `bridge: true` 用于连接、判断值 (`judged`)、拒绝尝试 (`refused`)、`kept_faults` 和 `nearer_frame` 他们在哪里申请。 它还记录`held_fill`、`interpolator`、`drawn_pieces`、`holds`、`read`（最终读数）， `rife`、`status`、`warnings`和`error`。

<a name="what-it-takes-from-sprite-gen"></a>
### 精灵源

`video-chain` 将键控片段作为一个动作播放，使用精灵 gen 的现有规则，他们回答动词提出的问题。 一个属于它自己的部分说明了为什么。

| 零件 | 取自 | 规则所有者 |
|---|---|---|
| 两帧之间的一个位置，并尝试 | `held_fill.at_times`； 分数和条形，`align.RETIME_T`，`align.RETIME_WINDOW_MAX` | [loop-repair.md](loop-repair.md) 部分 7 |
| 法官| `held_fill.judge`，不变的| [loop-repair.md](loop-repair.md) 第 4 节用于故障 |
| 又一次运行和保持 | `loop.fill_cut`, `held_fill.fill`, 其线路 `loop.fill_lines` | [loop-repair.md](loop-repair.md)部分7 |
| 一张图片或两张 | `held_fill.same_steps` | [loop-repair.md](loop-repair.md) 部分 7 |
| 甚至重新采样 | `held_fill.times` | [loop-repair.md](loop-repair.md) 节 7 |
| 最终读数和保持列表 | `qa.holds.inspect`、`alpha_figures`、`read_lists`、`for_scene`、`NothingRead` | [asset-tools.md](asset-tools.md#frames-shown-again) |
| 两人或三人画 | `held.measure` | [loop-repair.md](loop-repair.md) 部分 7 |
| 姿势距离 | `gait_fallback.subject_boxes`, `gait_fallback.poses` | 第 8 节 (`video-stop`) |
| rife 位于一帧被要求的安装线 | `loop._located`， `rife.RifeNotInstalled`, `rife.install_command` | |
| 重叠输入和输出，拒绝 文件夹 | `runio.refuse_overlap`, `frames.refused_dir` | [run-contract.md](run-contract.md) |
| 身份 | `evidence.engine_identity`，`evidence.source_identity`； `loop.write_loop_report` | |

| 零件 | 为什么是新的 |
|---|---|
| 读取一块并拒绝几个不同（`read_piece`，`_one_key`， `_one_rate`, `_canvas_and_box`) | 没有其他动词从多个文件夹中获取帧。 |
| 连接的读数 (`read_join`) | `video-stop` 读取距离 到一个循环，没有任何东西看连接的两侧的框架对。 |
| 无射线的较近帧 (`_nearest`) | `held_fill.at_times` 需要 插值器。 |
| 每个地点的间距 (`_spacing`) | `held_fill.upsample` 有 1 个地点，一个列表有没有。 |
| 故障拒绝（`held_fill.FAULTS`，`refuse` 参数通过`held_fill._made`， `at_times`、`fill` 和 `loop.fill_cut`) | 法官无法听到来电者对材料的了解。 没有人保留所有其他动词。 |
| `video-frames`' `key_read`（`frames.key_kind`，从读取的函数中拆分出来 IT) | 一份报告说只有 `auto` 没有说出这些帧是什么样的。 |

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
