<a name="sprite-gen--implemented-architecture"></a>
# sprite-gen 架构

本文说明代码分层、工作阶段、帧格模型、提取流程和运行时图集清单。操作约定见 [项目技能](../SKILL.md)，其他专题见 [文档索引](README.md)。

## 工作台与处理模块

- [启动与 HTTP 服务](../sprite_gen/serve/serve_compose.py) 提供中文工作台入口，并将请求交由 [工作台后端](../sprite_gen/serve/studio.py) 处理。
- [工作台前端](../sprite_gen/serve/composer/studio.html) 展示角色图、提示词与布局、动作条带、透明帧、预览和导出。模型配置与项目产物分别由 [studio_config.py](../sprite_gen/serve/studio_config.py) 和 [studio_inspect.py](../sprite_gen/serve/studio_inspect.py) 管理。
- 工作台复用 [CLI](../sprite_gen/cli.py) 下的图集、视频和像素处理入口。动作图集流程由 [运行目录契约](run-contract.md) 定义。对成品图集逐帧编辑时，可打开独立的 [筛帧网页](curation.md)。

<a name="contents"></a>
## 目录

- [0. 模块分类](#0-domains--the-taxonomy)
- [1. 流水线、工具与场景](#1-pipelines-tools-and-scenes)
- [2. 各阶段的职责](#2-stage-ownership-each-script-does-one-job)
- [3。 数值配置的单一来源：`sprite-request.json`](#3-the-numeric-ssot-sprite-requestjson)
- [4。 帧格模型](#4-the-cell-model-read-this--it-is-the-most-misunderstood-part)
- [5. 待机基准帧与角色一致性](#5-idle-anchor-architecture-identity-ownership)
- [6. 帧提取实现](#6-extraction-internals-extract_sprite_row_framespy)
- [7。 筛帧配置文件 (`curation.json`)](#7-curation-sidecar-curationjson)
- [8。 运行时契约 (`manifest.json`)](#8-runtime-contract-manifestjson)
- [9。 输出目录](#9-output-directory-one-worker-owns-one-character-folder)
- [10。 逆路径](#10-inverse-paths-editing-finished-assets)
- [11. 与 hatch-pet 的关系](#11-relationship-to-hatch-pet)

<a name="0-domains--the-taxonomy"></a>
## 0. 模块分类

`sprite_gen/_modules.py` 的关系之一 模块属于哪个域。
`sprite-gen --help`、`scripts/` 包装器和 DOCS 索引从中枚举； 不在表中的
模块不能是动词（CLI 提升而不是发明
组）。 每个域包都是 `sprite_gen/` 下的一个文件夹。

```mermaid
flowchart TB
    subgraph pkg["sprite_gen/  (_modules.py owns the mapping)"]
        direction LR
        spec["spec<br/>read-only asset adapters · sprite-request schema · layout resolver · runio · migrations"]
        gen["gen<br/>prepare · gen (codex / grok / openai) · gen-set · video (Grok Imagine)"]
        video["video<br/>canvas · frames · loop · batch (video-set)"]
        frames["frames<br/>extract · cutout · slice-sheet · unpack-atlas · segment"]
        curate["curate<br/>curation sidecar · direction anchors"]
        compose["compose<br/>atlas · cycle · gif · layers · export-pngs · export-aseprite"]
        background["background<br/>repeating RGBA tiles · join inspection"]
        effects["effects<br/>breathe · anatomy · recolor · interpolate · projected shadows"]
        qa["qa<br/>inspect-motion · inspect-holds · inspect · score · preview · correction-loop"]
        scene["scene<br/>placement · planes · camera · light · render · inspect"]
        serve["serve<br/>curation webview · composition canvas"]
    end
    cli["cli.py — one entrypoint, verbs grouped by domain"] --> pkg
    spec -.read by every stage.-> gen & frames & compose & qa
```

<a name="1-pipelines-tools-and-scenes"></a>
## 1. 管道、工具和场景

字符图像加上数字请求变成透明精灵图集 (管道 A)
或透明运动循环 （管道 B）。 C/D/E 是独立的工具组：导入的
图像处理、成品表精炼和 background/shadow/motion 工具。
场景创建（S）是一个可选的工作流，消耗现有资产。 `_modules.py`
拥有独立的 `PIPELINES`、`TOOL_GROUPS` 和 `WORKFLOWS` 目录。 域名快递代码
所有权； 工作流表达结果； 管道表示执行命令。

```mermaid
flowchart TD
    subgraph A["A · atlas rows  (docs/run-contract.md)"]
        REQ["sprite-request.json<br/>(numeric SSoT)"] --> PREP["prepare"]
        PREP --> GUIDES["references/layout-guides/&lt;state&gt;.png<br/>prompts/&lt;state&gt;.txt"]
        GUIDES --> GEN["gen · gen-set<br/>(codex or grok; one strip per state — the only AI step)"]
        GEN --> RAW["raw/&lt;state&gt;.png"]
        RAW --> EXTRACT["extract<br/>chroma removal → connected components<br/>→ fit_to_cell or pixel-unfake"]
        EXTRACT --> FRAMES["frames/&lt;state&gt;/frame-N.png<br/>frames/frames-manifest.json"]
        FRAMES --> CURATE["curation (webview)<br/>curation.json sidecar"]
        FRAMES --> COMPOSE["compose-atlas"]
        CURATE -. "selected / transforms / breathe" .-> COMPOSE
        COMPOSE --> ATLAS["sprite-sheet-alpha.png + manifest.json<br/>(frame_layout = runtime SSoT)"]
        FRAMES --> QA["preview · inspect · score"]
    end
    subgraph B["B · video → loop  (docs/video-pipeline.md)"]
        STILL["one still on a flat key"] --> CANVAS["video-canvas<br/>state canvas (tall / wide / square)"]
        CANVAS --> VID["video<br/>Grok Imagine, in-place motion"]
        VID --> VFR["video-frames<br/>ffmpeg + cutout keying"]
        VFR --> LOOP["video-loop<br/>true period or one-shot → strip · GIF · WebP"]
        SET["video-set"] -. "directions × states" .-> CANVAS
    end
    subgraph C["C · utilities"]
        CUT["cutout<br/>white matte / chroma engine"] ~~~ SLICE["slice-sheet"] ~~~ UNPACK["unpack-atlas"]
    end
    subgraph D["D · post-processing"]
        RECOLOR["recolor · recolor-palette"] ~~~ EXPORT["export-pngs · export-aseprite"]
    end
    ATLAS --> D
    UNPACK --> CURATE
    subgraph E["E · independent asset tools"]
        TILE[background-tile] ~~~ SHADOW[shadow] ~~~ MOTION[inspect-motion] ~~~ HOLDS[inspect-holds]
    end
    subgraph S["S · optional scene workflow"]
        INPUT["existing assets + scene.json"] --> RENDER[scene-render]
        INPUT --> CHECK[scene-inspect]
    end
```

`spec.assets` 将外部描述符、本机循环条和运行时图集调整为
一号 `FrameSequence`。 资产元数据拥有帧顺序、本机定时和锚点；
`scene.model` 拥有参考、放置、缩放、播放率、平面、摄像机和灯光。
场景从不重写源资产。 `qa.motion` 测量接触证据； 场景仅在明确选择的方向上应用
匹配资产的经过验证的测量。
`effects.shadow.project_shadow` 由独立的阴影导出和场景渲染共享。
后台生成仍然是现有 `gen` 和 `cutout` 命令的秘诀。
完整契约在 [asset-tools](asset-tools.md) 和 [SCENE](scene.md)。

<a name="2-stage-ownership-each-script-does-one-job"></a>
## 2. 阶段所有权（每个脚本完成一项工作）

规范阶段 → 脚本 → 输入 → 输出表归
所有 [`run-contract.md`](run-contract.md) §1。 本节介绍共享导入
和锁定行为 *BEHIND* 该表。

脚本是显式的管道命令，而不是隐藏的导入。 共享的
导入为 `curation.py`（模式 + 变换数学 + `frame_variant`/
`frame_filename` 解析器，保留 单一源的 WebView 服务器和
编写脚本不能漂移）和 `runio.py`（安全运行目录 IO：单写器
锁文件） `.sprite-gen.lock` 由 extract/compose/export/unpack
写入器，加上原子 TEMP+`os.replace` 写入帧、图集、清单和
inspect/score/loop 报告）。 锁在运行时强制执行“一个工人拥有一个
字符文件夹”规则——在同一运行目录中的第二个写入器将
与持有者的 PID 大声失败； 死者的锁被自动回收。
`curation.json` 留在管道写锁之外：webview 以原子方式写入
并编写一个一致的快照，因此人工编辑会话永远不会
块上正在运行的组合。 但是，Curation 写入是针对
`--force` 重新导入发布的，通过单独的发布 RWLOCK (`read_guard`/
`publish_guard`），以及回声运行生成 (`runRevision`)
不再匹配的策展帖子 - 陈旧的自动保存不能应用旧 对
重新导入运行帧的选择，即使它保留相同的状态名称（run-contract.md §4）。

自动校正循环有意分为三个所有者：
`inspect.py` 测量确定性信号（帧数、RGB 直方图、DHASH、
运动存在、质心抖动、现有提取警告）、`score.py`
仅将该报告转换为分数和修正提示，以及
`correction_loop.py` 保留最佳候选者，同时可选择调用
显式提供程序命令。 在干运行模式下，它永远不会产生新的像素；
仅证明缺陷 → 分数 → 提示路径。

<a name="3-the-numeric-ssot-sprite-requestjson"></a>
## 3. 数值配置的单一来源：`sprite-request.json`

每次运行都从这里开始。 它拥有提示和脚本消耗的配方：

```json
{
  "version": 1,
  "kind": "sprite-gen-request",
  "engine": "component-row",
  "character": { "id": "demo-hero", "description": "...", "base_image": "base-source.png" },
  "cell": { "shape": "square", "size": 256, "safe_margin": 24 },
  "chroma_key": { "name": "magenta", "hex": "#FF00FF", "rgb": [255, 0, 255] },
  "chroma": { "mode": "rgb" },
  "states": { "idle": { "frames": 4, "fps": 4, "loop": true, "action": "..." } },
  "fit": { "pixel_unfake": true, "logical_height": 64, "palette_size": 24, "align_x": "foot-centroid", "align_y": "bottom", "segmentation": "components" },
  "style": "..."
}
```

- `character.base_image` 是 *PRE-IDLE* 的规范身份源 仅
  相位（参见 §5）。
- `chroma_key` 是通过对基本图像（`--chroma-key auto`）进行采样来选择的，除非
  强迫。 钥匙被选中 **远离主体的主色调** 因为
  提取吃了色度相邻的色调（行为契约：
  [`chroma-alpha.md`](chroma-alpha.md)).
- `states` 是免费地图； `frames`/`fps`/`loop`/`action` 每个状态。
- `fit` 是可选的（不存在 = 传统行为）：`resample`/`align_x`/`align_y`
  调谐，或完整的确定性 `pixel_unfake` 模式 (§6.1)。 行为
  契约：[`pixel-unfake.md`](pixel-unfake.md)。
- `fit.segmentation`默认为`components`； 可选的 `projection` 是
  融合姿态恢复路径（§6）。 extract CLI 可以明确地覆盖它。
- `chroma.mode`默认为`rgb`； 选购 `ycbcr` 归
  [`chroma-alpha.md`](chroma-alpha.md)。 提取和检查 CLI 可以
  显式覆盖它。

<a name="4-the-cell-model-read-this--it-is-the-most-misunderstood-part"></a>
## 4. 单元模型（读到这个 - 它是最被误解的部分）

正是 **ONE** `cell`对象，并驱动**all three**几何
阶段：

1. **生成** — `draw_guide()`提供`frames * cell_width`
   宽×`cell_height`的指南 tall 和 `row_prompt()` 告诉模型将
   条视为“隐形 `cell_width`×`cell_height` 帧槽”。
2. **EXTRACTION** — `fit_to_cell()` 将每个提取的姿势重新置入
   `cell_width`×`cell_height` 透明单元。
3. **ATLAS** — `compose_sprite_atlas.py` 将每一帧放入
   `cell_width`×`cell_height`插槽； 工作表是
   `max_frames*cell_width` × `num_states*cell_height`.

<a name="41-square-vs-rect--variabilized-but-a-single-shape"></a>
### 4.1 方形与矩形 - 可变的，但单个形状

`size` 是一个变量，而不是一个隐藏的常数。 小区可以是正方形或矩形：

```json
"cell": { "shape": "square", "size": 256, "safe_margin": 24 }
"cell": { "shape": "rect", "width": 192, "height": 208, "safe_margin_x": 18, "safe_margin_y": 16 }
```

`normalize_cell()` 派生 `shape` 从 `width == height`. **默认为正方形
256.** 拣选 `rect` 使单元更高（hatch-pet-style）
形状然后被端到端地使用，代 *AND* 输出。

<a name="42-design-note-one-cell-not-a-two-stage-tallsquare-transform"></a>
### 4.2 设计注：一格，非两级高→方形变换

一个常见的心理模型是“在 tall/portrait 单元中生成以保存图像区域，
然后 cut/place 进入一个方形单元以进行最终图集。” ** 代码不做
this.** 没有单独的 `gen_cell` vs `atlas_cell`； 生成的条带和
最终图集共享相同的 `cell`。 如果您生成 rect，则 atlas 为 rect；
如果生成正方形，则图集是正方形的。

*IS* 真，是什么使两阶段模型仅需一小步：
提取是 基于 **Content 的，而不是基于槽的 **。 `connected_components()` 查找
每个姿势 blob，按 x-center 分组 blob，以及 `fit_to_cell()` 裁剪内容
bbox 保留纵横比 (`scale = min(...) ≤ 1.0`) 和
将其置于目标单元中。 因此，重置已经将一个姿势与
条的像素尺寸分离——未来的变化可能会将一个高大的 `gen_cell` 提供给
guide/prompt 和 A 方形 `atlas_cell` 到 `fit_to_cell`/compose 不触摸
提取核心。 今天，这种分离没有连接。

<a name="5-idle-anchor-architecture-identity-ownership"></a>
## 5. 待机基准帧架构（身份所有权）

阶段 0 是一个阻塞门（门问题和五个锁定条件 Live
[`../SKILL.md`](../SKILL.md))。 所有权规则：

```text
identity truth = accepted idle anchor
motion truth   = layout guide + paired/basis row when needed
base truth     = used only to create idle anchors, then dropped from row inputs
```

基本字符图像、原始字符表和广泛的样式参考
被允许 **只有** 在接受空闲锚点之前。 一旦空闲锚
，则以后的状态行不得将基本
字符图像附加为保险。 重新连接基础使行模型再次解决
身份，削弱了待机基准帧工作流的目的。

参考所有权流：

```mermaid
flowchart TD
    REFS["USER REFS / CHARACTER SHEET"] --> BASE["0. BASE IDLE 생성<br/>원본/캐릭터시트는 여기서만 사용<br/>비율/스타일/색/소품 고정"]
    BASE --> ANCHORS["1. 방향별 IDLE ANCHOR 생성<br/>idle-front-right · idle-front-left<br/>idle-back-right · idle-back-left"]
    ANCHORS --> DROP["BASE CHARACTER 폐기<br/>original refs 폐기 · character sheet 폐기<br/>이후 row 입력 금지"]
    DROP --> BASIS["2. BASIS ROW 생성<br/>input: target-direction idle<br/>+ target-state layout only<br/>output: basis row"]
    BASIS --> PAIRED["3. PAIRED ROW 생성<br/>input: paired-direction idle<br/>+ paired-state layout only + basis row<br/>output: paired row"]
    PAIRED --> ASSEMBLE["4. GIF / SHEET 조립<br/>row crop · gif preview · frame-index QA"]
```

- `row_prompt()` 中的提示文本强制执行此（“锚点锁定”块）：
  身份来自锚点，行只有运动。
- ** 哪个图像是“接受的锚”，不是判断**（`sprite_gen/curate/anchor.py`，
  `sprite-gen anchor`）：解析人的PIN（`curation.json` `anchors.<direction>`）
  ，或者，缺少1，锚行的策划序列头； 使用
  相同的原语 compose/export 使用该实例（克隆 → 像素编辑 → 变换 → 像素非假
  重新量化）； 并写入行生成附加的派生缓存
  `references/anchors/<dir>-anchor-x8.png`。 重新滚动，
  生成计划，以及Curation View的锚芯片全部通过它，因此在屏幕上批准的人体的图片
  是下一行继承的图片。
- Default/simple 状态（`idle`/`jump`/`attack`/`wave`） 多锚
  链。 定向 / 45° / 运动 使用
  [`directional-anchor-workflow.md`](directional-anchor-workflow.md).

<a name="6-extraction-internals-extract_sprite_row_framespy"></a>
## 6 中记录的链。 提取内部 (`extract_sprite_row_frames.py`)

1. `remove_chroma_background()` — 像素（色距球，
   `--key-threshold` 默认 96），清除完全透明的 RGB，然后将
   色度分色边界混合分解为 despilled RGB + 软阿尔法。 带内
   共混物仅限于键距离 `<= 2`； 带外混合使用
   `--fringe-unmix-reach`（默认 4）。 小被捕获的溢出集群是
   被泄漏到位，而更深的关键着色主题材料幸存下来。
   带请求 `chroma.mode: "ycbcr"` 或 CLI `--chroma-mode ycbcr`，
   提取器使用 `remove_chroma_background_ycbcr()` 代替：边界模式键
   检测和色度平面泛洪容许阴影键和 JPEG
   色度噪声。 RGB 仍然是默认值。
2. `connected_components()` — 洪水填充的阿尔法斑点，记录 Bbox + 区域 +
   x-center.
3. `separate_fused_poses()` — 仅当 `fit.segmentation: "projection"` 或
   `--segmentation projection` 被选中，投影轮廓加动态
   编程查找通过薄
   桥连接的姿势的最小成本垂直切割。 当声明的姿态计数无法恢复时，默认的 `components` 路径保持字节标识并大声失败
   。
4. `extract_component_frames()` — 按面积选择 `frame_count` 种子斑点，按
   x-center 排序，将较小的噪声斑点附加到最近的种子上； 一组 = 一个
   姿势。 如果找不到 `frame_count` 姿势，则行是 **Blocked**（无
   静默回退）。 `--allow-slot-fallback` 仅用于调试，
   报告为 `method: slots-explicit`。
5. `fit_to_cell()` — 作物、纵横向下的缩减 (`resample`:
   lanczos | 最近 | kCentroid），`align_x`/`align_y` 放置，放入
   小区。 `lanczos` 是平滑收缩：Lanczos 覆盖，颜色混合
   （`sprite_gen.util.resample.resize_cell`，位置的重采样
   与 lanczos 缩放），因此拟合框架在其边缘没有边缘或关键色调
   键控框架没有。 在 `fit.pixel_unfake` 上运行此遗留路径仍然每个
   帧生产 `.plain.png` 双胞胎 (§6.1)； 规范帧通过像素非假路径进行
   。
6. `inspect_frames()` — 每帧 QA：empty/sparse、边缘出血、色度相邻
   像素、尺寸异常值 → `frames-manifest.json`。

这故意更接近于 hatch-pet 的清理，而不是普通的
`magick -transparent`.

<a name="61-pixel-unfake-path-fitpixel_unfake-deterministic"></a>
### 6.1 像素非假路径 (`fit.pixel_unfake`, 确定性）

行为契约是 [`pixel-unfake.md`](pixel-unfake.md)； 这就是
代码实现它的方式。 路径为 unfake.js/pixeldetector-style 并包含
**NO 模型调用和无非整数重采样 ** — 相同的输入，相同的输出：

1. **PITCH 检测** — `detect_pixel_pitch()` 按
   边到网格线对齐的每个候选音高对每个候选音高进行评分（分数） 在
   ±w 网格线内的颜色边界，减去 `(2w+1)/p` 的机会预期并取
   argmax。 检测运行 **PER Frame** 和 **EACH 帧与其
   自己检测到的 PITCH**（维护器） 2026-07-20，计划 `sprite-gen/per-frame-pixel-grid`：
   将带宽的间距强制到框架上，将测量间隙
   穿过宽度并切割块中心）。 那个 **中位数** 横过
   自信帧（折叠过滤）仅作为帧的后备保留
   它自己的检测是不确定的——应用它会发出每帧警告，
   和一个自己的音调偏离共识的框架被警告，从不
   覆盖。 如果每一帧都失败，`fit.pitch_hint`（通常是基
   使用图像的检测到的间距）。 `estimate_pixel_grid_runlen()` 然后
   导出独立的模态运行长度估计； `crosscheck_pitch_runlen()`
   将 divisor/harmonic 或轴比分歧记录为可观察的警告。
   运行长度估计只是一个交叉检查，从不默默地替换
   规范网格分数。
2. **Grid 相 Snap** — 相位是 ** 测量的，不是从音高推断的
   检测器**：`_best_phase()` 对每帧和选取的实数单元均匀性进行评分
   最好的偏移，`refine_edges_to_boundaries()` 拉动每个内部切割
   到一个真实的颜色边界（±pitch/3），`snap_by_edges()` 折叠起来
   通过 `_dominant_block_color()` 投票阻止到 1 个输出像素。 那个
   `_axis_refine()` 沿音高返回的直方图相位为 **NOT**
   在这里使用 — 它可以在真实相位的 pitch/2 之外坐下
   ±pitch/3 恢复窗口，将角色的眼睛从 4 行合并为 3
   （计划 `sprite-gen/frame-pitch-consensus-eats-a-row`；见
   [`pixel-unfake.md`](pixel-unfake.md) “相近，不关闭的相位”）。
   `detail_bias`（默认为 true）偏爱近乎黑人的少数集群
   (SHARE ≥ 0.40, LUMA < 70/255) 所以眼睛和 1px 轮廓在主导投票中幸存下来。
3. **Physical Cap — 无一致性 Squash** — `conform_row_logical()` 保持
   的原生逻辑大小 强制物理单元 CAP
   （KCentroid，`_kcentroid_downscale()`），当帧击中
   时可观察到警告。 压缩到已声明的 `logical_height` （维护器
   2026-07-14/17：它合并细胞并吃掉细节）； 如果请求中存在，`fit.conform` 现在是
   大声拒绝的。
4. **ALPHA二值化** — `binarize_alpha()`，应用于步进输出
   2-3 （快照，然后上限）因此每个逻辑像素都是完全不透明的或完全不透明的或完全不透明的或完全
   transparent.
5. **INTER-FRAME REGIGNERZ** — `register_row_frames()` 对齐上的帧
   稳定的上身（Alpha 重叠，小松弛），因此运动行不会在每帧内容上发生
   抖动。
6. **Shared Palette** — `build_shared_palette()` + `apply_palette()`: 1
   运行宽的中值切割调色板 (`palette_size`) 杀死帧到帧的颜色
   flicker.
7. **OUTLINE** — `enforce_outline()` 绘制均匀的 1px 轮廓轮廓。
8. **INTEGER 位置** — `fit_pixel_unfake()` / `row_placement()` 由
   的高档 因子 `cell_height // logical_height`（最接近）和
   偏移量，以纪念 `align_x`/`align_y`。 `align_x: "alpha-centroid"` 计算
   不敏感的 alpha 加权质心每帧（alpha ≤ 10 是
   ），消除残差的水平配准抖动
   扁平垂直运动弧。

与每个规范的 `frame-N.png` 一起，提取器写入两个 pre-pixel-
完美双胞胎（通过传统的拟合路径相同的条带；如果双胞胎生产失败
这是一个警告，只是双胞胎被丢弃：小区大小的 `frame-N.plain.png`
和高分辨率 `orig/frame-N.png`（传统拟合 S×Cell、`S = min(4, 1024//cell)`、
仅显示）。 Curation WebView 将显示切换到 `orig/` 当在场时
（酥脆“关=原”），否则 `.plain.png`), 而 `curation.json.pixel_unfake:
false` makes compose/GIF/PNG export bake the cell-sized `.plain.png` 变体 —
文件是一个硬错误，而不是静默的后备。 高分辨率双胞胎
生活在一个子目录中，因此非递归 `frame-*.png` globs（检查，测量）永远不会
捡起来。 选择的变体记录为 `frame_variant` 在报告和
清单。 显示契约 SSOT： [`run-contract.md`](run-contract.md) §3.

<a name="7-curation-sidecar-curationjson"></a>
## 7. 策展 Sidecar (`curation.json`)

可选，**non-Destructive**。 由 WebView (`serve_curation.py`)、
编写，由 `compose_sprite_atlas.py` 和 `compose_selected_cycle.py` 消耗。
原始 `frames/<state>/frame-N.png` 文件永远不会被重写。

```json
{ "version": 1, "kind": "sprite-gen-curation", "run_revision": "9f3c1a0b7e2d4c58",
  "pixel_unfake": true,
  "states": { "idle": { "selected": [0,2,3], "order": [0,2,3,1],
    "transforms": { "0": { "rotate": 15, "scale": 1.2, "dx": 10, "dy": -8, "flipX": 0 } } } } }
```

- `run_revision` — **Required** 帧生成邮票。 `load_curation` 仅在匹配当前运行时才应用
  sidecar； 一个不匹配的 **OR 缺少 ** 邮票是
  过时和忽略（全帧默认，stderr-warned） — re-import/re-extract 或 a
  legacy/hand-written Sidecar 永远不适用于它未被证明属于的帧。
- `pixel_unfake` — 顶级烘焙决策：`false` → compose/export 烘焙
  `.plain.png` 双胞胎（§6.1）； 缺席/`true` → 规范 `frame-N.png`。
- `selected` — 基于 0 的播放顺序中的索引； 缺席 → 按顺序排列所有帧。
- `order` — WebView 拥有的全显示顺序（序列行然后候选池
  行），因此重新打开 Curator 恢复了两行； compose 忽略它和
  键关闭 `selected`。
- `transforms` — 每个索引仿射（`rotate`、`scale`、`dx`/`dy`、 `shx`/`shy`
  剪切，`flipX`），在合成时间应用 **inside** 细胞 so atlas
  几何永不改变。
- sidecar 中缺少的状态使用全帧标识默认值 —
  显式默认，不是静默的后备。
- `curation.py` 拥有模式 + 变换数学（服务器的单一来源和
  组成）。 全场语义：[`curation.md`](curation.md)。

<a name="8-runtime-contract-manifestjson"></a>
## 8. 运行时契约 (`manifest.json`)

`manifest.json.frame_layout` 是运行时 SSOT。 游戏代码消耗绝对
矩形，不得在运行时从 alpha 恢复帧矩形。

必填字段：

- `game_input: "sprite-sheet-alpha.png"`
- `degraded_static_fallback: false`
- `animation.rows.<state>` → `{ row, frames, fps, loop }`
- `frame_layout.rows.<state>[i]` → `{ x, y, w, h }` 绝对图集
- `frame_layout` 还携带`sheetWidth/sheetHeight/cellWidth/cellHeight`
- `curation_applied` 记录边车是否被烘烤； `frame_variant`
  记录烘焙了哪个帧变体（规范/普通）

仅允许静态回退作为生成的显式生存输出
封锁； 它不能创建 `sprite-sheet-alpha.png` 并且不是通行证。

<a name="9-output-directory-one-worker-owns-one-character-folder"></a>
## 9. 输出目录（一位工作者拥有一个字符文件夹）

规范的 run-dir 文件夹树（每个 input/output 文件，以及哪些文件驱动器
管理视图）归 [`run-contract.md`](run-contract.md) §2 拥有。 在运行时强制执行“一个工作者拥有一个字符文件夹”的
单写器锁是
`runio.py`'s `.sprite-gen.lock` (§2 above).

<a name="10-inverse-paths-editing-finished-assets"></a>
## 10。逆路径（编辑完成的资产）

- `unpack_atlas_run.py` 从完成的图集
  （布局源优先级： `--grid` > `--manifest` > 自动检测），或导入
  单独的png文件夹 `--pngs-dir` （携带一个兄弟姐妹 `meta.json` 为
  ISO tile/anchor 网格覆盖）。
- `export_curated_pngs.py` 将策展变换回命名为 PNGS
  （进口静止装置如家具的可交付成果）； 单个图集是
  动画帧/运行时性能的可交付成果。

<a name="11-relationship-to-hatch-pet"></a>
## 11. 与 HATCH-PET 的关系

`sprite-gen` 的灵感来自 Apache-2.0 `hatch-pet` 技能 不提供宠物
资产。 共享 DNA：一幅图像生成作业 **PER row/state**，布局指南接地，
色度清理，确定性装配脚本， contact-sheet/video QA。

主要区别：

| | HATCH-PET | Sprite-Gen |
|---|---|---|
| Atlas | 固定 8×9，固定 192×208 电池，9 个固定 PET 状态 | 可变状态列表，可变单元（正方形默认256） |
| 单元形状 | 固定 RECT 192×208 | 正方形或正方形，一配置端到端 (§4) |
| 帧切割 | 基于槽的几何 | 基于内容的连接组件 + 反式 路径）|
| 标识 | 规范的基准在每行上重用 | 空闲锚 所有权； 锚点在锚点 |
| 策展 | n/a | 无损 `curation.json` + WebView |
| 反相 | n/a | 解压图 / 进口 PNG 包装/出口 Stills |
| 包装 | `pet.json` + `spritesheet.webp` `~/.codex/pets/` | 运行时间 `manifest.json` `frame_layout` |

**row-by-row，每个图像发电 call** 的一个状态——在单代中都不会产生
整个图集。

<a name="related"></a>
## 相关文档

- [`../SKILL.md`](../SKILL.md) — 规范行为契约
- [`pixel-unfake.md`](pixel-unfake.md) — `fit`/`pixel_unfake` 行为契约
- [`curation.md`](curation.md) — webview 使用 + `curation.json` 字段语义
- [`chroma-alpha.md`](chroma-alpha.md) — 色键选择 + Alpha 清理契约
- [`gen.md`](gen.md) — 提供商 CLI、验证 PNG/report 契约和 `image-gen` 穿梭边界
- [`directional-anchor-workflow.md`](directional-anchor-workflow.md) — 방향성/45도 锚链
- [`locomotion-curation.md`](locomotion-curation.md) — 选定循环 + 清洁 GIF 出口
