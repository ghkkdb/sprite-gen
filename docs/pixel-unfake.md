<a name="pixel-unfake-fit-fit--pixel_unfake--sprite-gen-reference"></a>
# 像素非假配合 (`fit` / `pixel_unfake`) — Sprite-Gen 参考

> 拥有：`fit` / `pixel_unfake` 像素艺术目标和无抖动运动路径 · 索引：[docs/README.md](README.md)

<a name="backbone-lattice-from-the-readme-2026-09-09"></a>
## 主干网格（自 Readme，2026-09-09）

AI 生成的“像素艺术”不是像素艺术。 方块摆动，边缘携带抗锯齿，格子在一排内漂移，因此切割均匀网格会将一格涂抹到下一格中。 社区修复是“取消”图像——从运行长度中猜出块大小并重新量化——但它会自行测量每一帧，因此步行周期的单元格大小会呼吸帧到帧。

**BACKBONE LATTICE** 为整个主题测量一个网格并保持每一个切割。 每帧间距检测提供了一种行范围的跨帧共识，该共识超过了谐波误检； 该共识网格是 *BACKBONE* 每次切割的快照。 切割在实际的颜色边界上着陆，与测量的间距成比例的最小单元宽度使两个相邻的切口无法折叠到同一个频段上。 一个主干，因此同一个块在整个动画中保持相同的大小，而不是在帧之间跳跃。

结果经过验证，不是在手工挑选的框架上的发货情况：每个像素非假的运行都是从自己的源条中重新导出的，并逐个像素比较。 您批准的形状保持您获得的形状； 变化的只是轮廓和遮阳的地方，这正是骨干的决定。

> `SKILL.md` 与集线器分离的场景详细信息。 当您需要像素艺术目标、无抖动的运动和游戏就绪的大块像素输出时，请遵循此文档。 实现内部（间距检测、网格快照、逐步代码操作） [`architecture.md`](architecture.md) 见§6。

## `fit` object

可选 `fit` 对象（选择加入；缺失表示传统行为）。 对于像素艺术目标和无抖动运动使用：

```json
"fit": { "resample": "kcentroid", "align_x": "foot-centroid", "align_y": "bottom" }
```

- `resample` — `lanczos`（默认）| `nearest` | `kcentroid`。 `kcentroid`（Astropulse 风格的主体集群降级）在生成的艺术的隐含像素网格与目标单元不匹配时保持 1px 暗轮廓可读； `nearest` 清晰，但会掉落离网轮廓像素； `lanczos` 模糊像素艺术。 `lanczos` 是绘画艺术的光滑收缩：框架的覆盖范围由 lanczos 缩放，其颜色与它的颜色不同（`resize_cell`， [video-pipeline.md](video-pipeline.md)“细胞”），因为在键控RGBA本身上的Lanczos在边缘画了一个较轻的轮辋和一个关键色调 键控框架没有——在 `tests/keyed_figure.py` 的合成轮廓图上，137 到 978 像素，0.2x 到 0.75x，它们下面没有一个像素，现在没有。
- `align_x` — `bbox-center` | `centroid` | `foot-centroid` （默认） | `alpha-centroid`。 bbox 居中改变身体 left/right 每当一个姿势的内容 bbox 宽度发生变化时（扩展 arm/leg)，读数为每帧水平抖动。 `centroid` 对齐整个 alpha 质心； `foot-centroid` 对齐底部 20% alpha（腿），因此尾随 hair/capes 不要将身体从单元轴上拉下来——当运行时镜像单元时使用它 left/right 面向（翻转在腿轴上转动，而不是传送身体）。 `alpha-centroid` （选择加入，PerfectPixel-Studio 端口 — github.com/gykim80/perfectpixel-studio `internal/sprite/extract.go`, Mit) 对齐 alpha 加权质心，忽略软哑光边缘 (α ≤ 10)； 至关重要的是，在 `pixel_unfake` 应用行路径 **每帧** 而不是每行联合一次，因此残差注册抖动来自 `register_row_frames` 被取消（上游测量 σ 27.2px → 0.2px；跳弧保持通过 `ground_frames: false`).
- `align_y` — `center`（默认）| `bottom`。 底部将脚固定到共享基线 (`cell_height - safe_margin_y`)。

`prepare_sprite_run.py` 将这些暴露为 `--fit-resample`、`--fit-align-x`、`--fit-align-y` 和 `--fit-ground-frames` / `--no-fit-ground-frames`，加上`pixel_unfake`系列下为`--fit-pixel-unfake`，`--fit-logical-height`，`--fit-palette-size`，`--fit-detail-bias`， `--fit-outline {on,off,STRENGTH}`，`--fit-pitch-hint`。 CLI 标志在 `--request` JSON 中覆盖相同的键，将它们命名为 1 个 STDERR 行 ([RUN Contract](run-contract.md#1-pipeline-stages))； 无论哪种方式，合并的结果都记录在运行的 `sprite-request.json` `fit` 对象 (SSOT) 中。

with `fit.pixel_unfake: false`，在每个状态行中提取的姿势共享一个收缩
比率（`fit_scale`） `align_x` 锚定在
细胞的中心线上，停留在细胞的安全区域内： 触手处
在安全宽度的一半内，高度在安全高度内。
升高或扩展的武器既不收缩姿势的身体也不会收缩
推动摆在其锚上的姿势（一个穿越过去被推回
的细胞的姿势， 身体和所有）。 使用 `bbox-center` 的范围是宽度的一半，因此
的比例适合其宽度最宽的姿势。 这保留了
生成行中已经存在的比例； 它不修复图像模型绘制的尺寸漂移。 一个武器
远在一侧的方形单元中花费大小：给这样的一排更宽的单元格。
独立的状态行可以有不同的收缩率，单帧是一行
的 1 个。 像素非假路径保持自己的位置。

## `pixel_unfake` mode

对于真正的像素非假输出（游戏准备就绪的大块像素艺术与完整的 1px 轮廓），使用 `pixel_unfake` 模式而不是 `resample` — 它删除了所有 非整数重采样：

```json
"fit": { "pixel_unfake": true, "logical_height": 64, "palette_size": 48, "align_x": "foot-centroid", "align_y": "bottom" }
```

**不按压 - 唯一的动作** （Maintainer 确认 2026-07-14，选择加入残余物完全移除 2026-07-17）：保持捕捉的原生逻辑大小 — `logical_height` 合同的缩减是合并可汗并打破细节（眼睛和大纲）。 过去 `"conform": true` 选择加入是 **它已被删除并在声明时大声拒绝** — 已被一面旗帜移除的回归途径（回归 2026-07-17：在高度上重新统一的尝试与此标志一起复发）。 物理极限（保持细胞底部边缘， `(cell_h − margin_y)/scale`仅 ) 用帽子强行，挂在盖上的框架被视为警告。 **物理帽内的空白入侵，但在物理上限内，不受重新卷起。** — 仅保留信息通知（Manifest 警告 + 策展人行标题“Margin invasion of the margin”徽章，维护者确认 2026-07-14）。 没有失败。 这个判断只是一种功能—— `frames/extract.py` 关系 `safe_area_fit`（框架尺寸 → 物理帽 `over` = 警告，只有安全区域溢出 `soft` = info）：像素捕捉调用， [`pixel-draw`](pixel-draw.md#the-safe-area) 每帧的 G8 也调用与不透明框大小相同的函数（canvas = cell，放大倍率 1）。 契约密钥（logical_height) 被创建 목표/경고 这是一个标准，而不是强制性的手段。

`logical_height` ** 与单元高度相同的高度 (1:1) ** 是默认值 - 创建提示 是在当前的配方中指定的“true `<셀>`xz`<셀>` 像素网格”，它遵循原始网格分辨率（推荐）。 仅当您想要更厚实的低季外观时指定小值：Cell 64 + Logical 32 → 2 x 粗质像素。

**只有单元格高度的整数除数有效** （维护者 2026-07-25）。 晶格放大是一个整数（`cell_h // logical_height`) 是一种非成瘾，它被四舍五入并消失——单元格 64 + 逻辑 48 被折叠成 1 的放大倍率 **逻辑高度可追溯到 64**（声明不会更改任何像素）。 不要让这种状态保持安静：提取 `fit.logical_height=<값> is not applied as declared` 留下警告，Curator Header Label 和 Curation Line Fingerprint 不是声明值。 **衍生有效值**(`curation.effective_logical_height` / `pixel_snap_scale`) 是书面的。 回归（英雄 synthetic_fixture_a·v8): `conform` 删除按压后剩余的无效值被错误地标记为“48px”，并且即使帧仅通过删除该值的编辑相同字节，整个 14 行的精心策划也被删除。 放大表达式的所有者是 `pixel_snap_scale` 它是一个地方 - 消费者（提取，WebView，Compose）不会再次手动诱导它（`tests/test_logical_height_contract.py`).

管道（unfake.js/pixeldetector-style）：首先分开姿势分量 **每帧** 处理 - 边缘对齐的评分间距检测（颜色边界与网格线的比值 ±W - 意外预期） |剩余|/p argmax; 窗口宽度w对于所有p都相同，盈余计为集合，不加和求和 - 如果w仅在p>=8时打开，则真实间距损失到其因子，k=8,10,12,14 结束 k/2 崩溃成， `tests/test_pitch_ground_truth.py`) → 音高 **十进位**（AI Dot 的块宽度不为整数 - 例如：17.24px；当四舍五入为整数时，误差在整个宽度中累积，单元格边界在块中间传递）。 格线 `_grid_edges` 由于长度由单元格数相等，因此确定为整数像素。 **结果始终是整数网格**全部。 **框架的自检测间距是第一。**IDA（维护者2026-07-20，计划） `sprite-gen/per-frame-pixel-grid`：如果协议被强制进入框架，测量差异 0.5px/셀이 眼睛在整个宽度上积累而眼睛减半的回归） - 然而，采用自己的 **共识“惠誉家族”（比率 1.1, `PITCH_FAMILY_RATIO`) 仅在**是的。 하모닉/붕괴 如果你相信它是自己的，直到误检测（×2/×3，÷2/3），一帧的巨大本机会不断减少（`conform_row_logical`) 绘制整行的放大倍数折叠成一个bean（回归） synthetic_fixture_a up_run 框架 2，2026-07-22：拥有 3.00 → 原生 87×162 → 所有行 0.36 次 → 稀疏验证 灭亡，计划 `sprite-gen/pitch-outlier-guard-heal-isolation`)。 家庭之外 = 按协议快照 + 按帧警告 (`resolve_frame_pitch`, `tests/test_pitch_ground_truth.py`)。 每帧（衰减滤波器）检测值的中值为 **自我检测失败的框架的回退** 此外，在应用时，逐帧警告。 如果所有帧检测失败 `fit.pitch_hint`（通常是基数检测值） → **相位是通过每帧的单元均匀性来测量的（`_best_phase`) 到** grid-snap → 保持本机逻辑大小（只有物理 cellCap 被强制使用 kcentroid， `fit.conform` 大声拒绝 — 维护者 2026-07-14/17：契约的合格性减少与可汗合并以更改详细信息）`palette_size`, 杀死帧到帧的颜色闪烁) → alpha 二值化 → 整数 最近的上档到单元格中。 `detail_bias` （默认为 true）喜欢近乎黑人的少数群体（share ≥ 0.40, 亮度 < 70/255) 因此，眼睛和轮廓在主导投票中幸存下来。 最终显示比例为 `cell_height // logical_height` — 例如 单元格 64 + 逻辑 32 → 清晰的 2 倍厚度像素。 （废除替代方案及其原因 `CHANGELOG.md` v1.10.0.)

<a name="위상은-근사가-아니라-실측으로-고른다"></a>
## 相位是通过测量而不是接近近似来选择的。

测量以匹配音高 **如果相位错误，网格将块切成两半。** 相位源是
`_best_phase` - 对每个候选阶段的实际单元格均匀性 (`_grid_score_edges`) 进行评分，每个轴分 8 步
选择具有音高检测的最佳直方图相位作为副产品（`_axis_refine`的最佳窗口）
未使用加权重量）。

原因是近似值 **从顶部到顶部 pitch/2 因为它被推回**是（回归维护器
2026-07-25, synthetic_fixture_b `down_jump` Frame-0: 相位直方图 13.00 Y=2.02 VS
最优测量值 Y=8.12，差值 6.1 ≈ pitch/2)。 `refine_edges_to_boundaries` 使用切割线
由于 **±pitch/3 窗口仅在 ** 窗口中被拉动，因此这种尺寸的相位误差没有在结构上恢复。
角色眼睛的4行合并成3行，8个kans变成7个kans（计划）
`sprite-gen/frame-pitch-consensus-eats-a-row`).

因为只有相位与音高是固定的，所以均匀性指数的“粗晶格偏好”偏差
（隔间越大，隔间内部就越均匀的不言而喻的偏见）不干预这个决定。

**此策略的范围是提取快照路径。** 策展人的基础网格（`/api/base-grid`,
`sprite_gen/serve/serve_curation.py`) 仍然是 `detect_pixel_grid` 返回的直方图相位。
做一条切割线。 切割线是 **它不会停止绘制覆盖线进行显示** — 基础编辑器
通过对 RAW 中每个块的中心像素进行采样创建逻辑编辑画布 (`sprite_gen/serve/curator/src/base-editor.js`),
还原逻辑坐标编辑时，用同一剪切线填充整个原始块，并将其刻录到 `base-source` 文件中。
（`space: "logical"` 操作）。 换句话说，如果相位被推回，中心样本移动到相邻块，
涂漆的隔间在真实的块边界硬化 - ** 是一个失败的系列 **，与提取快照中捕获的相同。

但是，在该路径中不执行此策略有两个原因： (a) 目标称为 `base-source`。
单独的图像（它是行的身份，而不是提取产品），（b）在屏幕上查看结果的人
这是一个编辑路径，所以如果你弄错了，你会立即注意到它。 路径的相位精度会提高吗？ **无论何事**是吗——
它应该被解读为“没有风险”，而是“不同的图像和其他途径，不在本计划中。”

** 相位源改变时的输出变化 ** (计划 `sprite-gen/frame-pitch-consensus-eats-a-row`)：
直方图相位 → 实际测量相变的总回归与 68 帧中的 53 个相同/15 个变化（全部 ± 1 平方）。
这是本节中准确度提高的实际大小。

** 成本 **：每轴 8 步 = 64 个组合，最多 64 个组合在完整图像像素中进行评分。 准确性的明确
这是一个权衡-实际测量阶段比直方图的近似值还要昂贵，并且由于等效优化而只有多个
减少（计划 `sprite-gen/best-phase-hotspot`：评分核心，按整数精度算术精炼
**7.91×**, `synthetic_fixture_b` 14 状态全提取 **4:20 → 1:57 = 2.22×**)。 优化是 **完全没有输出
切勿更改 ** — 帧 PNG 204 SHA-256 都是相同的。 不要与上面的“更改 15”混淆：
也就是说，相位源变化所作的改变，优化所作的改变是0。

<a name="stage-ownership-불변"></a>
## 阶段所有权

像素不假 **仅在行提取步骤中** 应用 베이스/앵커 创建阶段是目标样式（像素外观与二维插图与 . 3D/실사풍) 是作为一个提示符锁定的，但不会后期处理像素不假 - 底座是在原文中写的而不进行处理，因为它是行的身份真相。 即使创建提示指定“真NXN像素网格”，模型也不会绘制完美的均匀网格，因此对齐力仍处于提取阶段。

<a name="스타일의-ssot-는-첨부된-베이스앵커-이미지다"></a>
## 样式 SSOT 是附加的 베이스/앵커 图像

提示文本重新解释身体形状、头部、脸颊、轮廓厚度和细节密度-文本与反向身份的引用竞争。 在行提示符中，“准确地遵循所附的参考（密度、比率、轮廓、调色板）+ 运动描述 + 레이아웃/크로마 规则。`STYLE_DEFAULT` 也在这个原则中修复 - 如果你需要一个强有力的风格指令，它只是 关于重新挑选底座并确认，

<a name="픽셀-밀도는-프롬프트가-아니라-레퍼런스가-지배한다"></a>
## 像素密度不是提示，而是参考

image_gen 由于输出大小为~1024px，因此不可能“创建小”，而“真正的NXN Grid”短语无法锁定密度。 模型实际遵循的是什么 **附加样式参考中的像素块厚度**C：如果你放一个真正的低分辨率点（例如，一个 24~64px 的精灵放大，一个演示截图），它会绘制厚度，如果你放一个高分辨率假点（1024px+ 产品），它会 遵循高密度并在逻辑还原中被粉碎。 **规则：像素目标运行的样式引用始终以实际低分辨率点的目标逻辑分辨率准备。** 如果只有一个假点，则取消关注一次像素的结果将被重复用作参考。 只有 **如果 Base RAW 已经是网格识别的产品，那么 RAW 是最好的锚。** - 当被像素取消关注的板重新注入到锚中时，由于变质，它会加倍。 얼굴/디테일이 它被粉碎了

<a name="역할-계약"></a>
## 角色契约

人工智能干预 **只创建了一种生**是（`SKILL.md` 必填门）。 像素非假（间距检测 → 网格捕捉 → KCentroid → 托盘 → 轮廓）不是调用模型。 **完整的确定性代码**如果是相同的输入，它总是相同的输出。 资产创建的基本过程 = 转换后 **管理视图自动启动**, **是否应用了像素非假值由人通过复选框确定。**。 仅当用户声明“省略视图并自动使用像素图像”时，它才被无人看管。

<a name="큐레이터-표시-규칙"></a>
## 策展人 显示规则

放大显示器始终是最接近的（`image-rendering: pixelated`，被动） - 抗混叠放大了破坏真实像素质量的视错觉。 标头的 ** “Pixel Unfake Grid”复选框 ** 覆盖卡片上的逻辑像素网格（仅显示，无关）。 `fit.pixel_unfake` 以请求的比例（刻度 = `cell_height // logical_height`）运行，임포트/plain 运行时块间距（标签 `auto`）运行。 Draw - 当网格已知或可测量时，会出现切换。 它不会绘制一个只有不能测量音高的线的网格（没有假网格）。 指示契约 SSOT 是 `docs/run-contract.md` §3（像素网格线）。

<a name="전후-쌍둥이--큐레이터-선택"></a>
## 전/후 双胞胎 + 策展人选择

`fit.pixel_unfake` 从运行中提取是像素不假结果的结果（`frame-N.png`, 规范) **申请前的两个双胞胎**保存： **细胞大小 `frame-N.plain.png`**（用于烘焙 - 因为 Atlas 插槽是单元格大小，因此 Compose 会读取此内容）和 **高分辨率 `orig/frame-N.png`**（仅显示 - S× 单元，PP 释放显示是原始图像质量不阻塞。 crop/최종 内容 Bbox 比率最大值，上限 `2048//cell` — 重新采样略微高档，因此禁止降级团块。 球形固定 ×4 盖以高音高的 RAW 压，“原始”视图不是原装的，维护者 2026-07-23）。 两个双胞胎 **足迹**坐（`fit_component_to_bbox`) — 切换仅比较像素处理质量而不更改大小，普通刻录与 PP 字符串相同的字符大小。 （以前，传统的拟合填充了可用区域，比 PP 结果高约 8%，并且切换的大小在切换时弹跳。）通过警告观察空框，只有双胞胎被移除。

**变形烘烤也保护网格**：燃烧像素变体的行的管理变体（이동/확대/회전/기울이기/반전) 不是双向的 **最近的样本 + 单元固定逻辑网格重新限定**(`apply_transform(snap_scale=…)`, 缩放 SSOT = `curation.pixel_snap_scale`) - 没有任何变化可以粉碎像素晶格。 Curation WebView 将相同的量化镜像到画布中（`drawFrameInto`) **拖动时，精灵会在固定网格上实时出现** （网格固定到单元格，图形以格子单位移动）。 普通的烘焙线不是格子艺术，所以它们可以平滑地烘烤——它们在覆盖率和颜色之间进行映射（`transform_cell`, [video-pipeline.md](video-pipeline.md) “细胞”）。 当我用 Bicubic 烧烤时，有一个明亮的边框和关键的颜色，它不在键盘图片的源头上。

切换是 **国家单位**C：在双胞胎存在的每行“材料”线的右侧（正好在帧图像上方）。 **“像素不假”复选框按行**打开，右上方复选框 **全切换**（一次设置所有行；当值混合时显示不确定）。 像素网格叠加看起来相同 - “像素网格”复选框 + 顶部“像素网格满”切换（仅显示，不保存）对于您知道网格的每一行。 在那条线上的每个切换 **确定标志和烘烤**（单独的视图切换，没有切换；策展人） `src/display.js`·`src/row-controls.js`, run-contract §3 与原始质量切换线相匹配）。 开启的线是规范的 `frame-N.png`（像素不假）显示，烘烤，显示字符串的线。 `orig/` 首先，公海是第一个（如果没有） `.plain.png`)，用于烘焙的细胞大小 `.plain.png` 转换为变体（字符串线不是一个捕捉格子，因此它还隐藏了像素网格叠加层） `curation.json` 关系 `states.<state>.pixel_unfake`（按行）+顶级 `pixel_unfake`它存储在仅当整行均匀时记录的运行的默认值。 按解释顺序（按行 > 顶级 > 基本开启）的 SSOT 是 `curation.frame_variant(curation, state)` 撰写、GIF 和 PNG 导出都使用这些解析器。 如果字符串行没有普通文件，则是没有安静回退的错误。 report/manifest 每条线有线路 `animation.rows.<state>.frame_variant` 和顶级总结（`pixel`/`plain`/`mixed`) 被记录。 指示契约 SSOT 为 [`run-contract.md`](run-contract.md) §3.

<a name="은퇴-키-fitpixel_perfect-와-이관"></a>
## 退休钥匙 (`fit.pixel_perfect`) 和转移

`fit.pixel_perfect` 于 2026-07-25 被 `fit.pixel_unfake` 取代。 现有的运行继续无损运行：

- 读取 ** ** — 加载器 (`runio.load_request`) 使用当前密钥 ** 仅在内存中归一化 **。 运行文件保留为字节。 如果两个密钥同时存在（代码无法选择哪一个是 true），则失败失败。
- ** 光盘传输 ** - 只有用户明确调用的单个写入器：

  ```bash
  $SPRITE_GEN_ROOT/.venv/bin/sprite-gen migrate-request <run-dir>          # dry run
  $SPRITE_GEN_ROOT/.venv/bin/sprite-gen migrate-request <run-dir> --apply  # 실제 쓰기
  ```

  请求编辑写入器（重写、双取、编辑视图 FPS）和 **，如 **（`runio.publish_guard`）和锁获取后的文档重新读取和替换原子 - 所以传输和编辑不能 失去彼此的写作。 值和含义相同，仅传输密钥的名称。

转移是 **甄拔**IDA - 即使您不这样做，管道也可以正常工作。 查询不更改事故文件和记录的原因 [`run-contract.md`](run-contract.md) 它归 §2-B-2 所有。

<a name="related"></a>
## 相关文档

- [`../SKILL.md`](../SKILL.md) - 规范行为契约（必需的门，SSOT 请求模式）
- [`architecture.md`](architecture.md) - 提取内部实现（间距检测、网格 SNAP、托盘代码操作）
- [`curation.md`](curation.md) - 如何使用策展视图，`curation.json.pixel_unfake` 标志
