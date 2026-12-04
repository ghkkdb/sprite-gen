<a name="optional-scene-creation"></a>
# 可选场景创建

> 拥有：场景规格、平面、摄像机、照明、测量步幅应用、render/inspection 和输出契约 · 索引： [docs/README.md](README.md)

`scene-render` 在不生成或修改它们的情况下放置已完成的资产。 `scene-inspect` 在不导出视频的情况下测量相同的组成。 两者都接受版本化的 JSON 规范。 精灵生成可以以地图集或环路结束； 此工作流程是可选的，其他工具的艺术品可以直接在这里输入。

<a name="a-complete-static-scene"></a>
## 一个完整的静态场景

将此保存为 `scene.json` 在任何静态旁边 `actor.png`。 默认资产锚是底部中心； `at` 锚定在世界像素中的位置。

```json
{
  "kind": "sprite-gen-scene",
  "version": 1,
  "canvas": {"width": 640, "height": 360, "background": [235, 235, 240, 255]},
  "fps": 20,
  "duration": 2,
  "assets": {"actor": {"source": "actor.png"}},
  "planes": {"ground": {"velocity": [0, 0]}},
  "camera": {"at": [0, 0], "velocity": [0, 0]},
  "light": {"squash": 0.25, "shear": 0.8, "opacity": 0.4, "blur": 3, "color": [20, 15, 30]},
  "layers": [
    {"id": "actor", "asset": "actor", "at": [320, 310], "plane": "ground", "shadow": true}
  ]
}
```

```bash
sprite-gen scene-render --spec scene.json --out-dir render/ --formats png,mp4 --export-layers
sprite-gen scene-inspect --spec scene.json --out scene-check.json
```

对于动画，将 PNG 引用替换为 [EXTERNAL 帧描述符、循环条带或运行时 ATLAS](asset-tools.md#shared-asset-input)。 当它有多个状态时，将 `"state": "walk"` 添加到 Atlas 参考。 路径相对于场景规范解析； 资产描述符中的 frame/image 路径相对于这些描述符进行解析。 资产计时和锚留在资产元数据中。

一个环条的细胞以条带自身的速率播放：它的 `fps`（`video-loop` 写它，未四舍五入到六个位置），或者，在它之前写的条带上，它的 `delay_ms`。 `delay_ms` 的分数在 0.01 ms 内的 1000 比整数（41.67 ms 是 24 fps） 16.67 MS 为 60 fps）； 整数毫秒和任何其他值，按原样读取。 相同的读数适用于方向表的行和网格表的 `delay_ms`。 解读为 41.67 MS，一个 24 fps 的带在一个单元格中漂移了一个场景：在一个 24 fps 的场景中，它的第一个单元格显示了两次，每个单元在一帧后显示； 在一个 20 fps 的场景中，每第五帧显示一个单元，然后它的时间到了。 在圆形时间上测量的步幅报告仍然命名相同的单元格。

<a name="cells-at-the-scenes-times"></a>
## 现场时代的细胞

资产是剪辑剪辑的一层 — `video-loop` 或 `video-stop` 条带，其侧车将其命名为 `source_cut` — 场景框架显示。 场景框架将显示单元格之前显示的帧（场景的帧比单元格快，就像在60 fps场景中截取的24 fps，或者`playback_rate` 1以下的速度播放速度较慢） 目的，该图层是在场景的时间给出的：它的每一帧都是它的时间落在的单元格上，或者框架在两个单元之间在它自己的时间之间形成。 每帧被判定为`video-loop`判断为一个保持单元的一帧（[loop-repair.md](loop-repair.md)第7节）： 拖动已种植的部分，交叉淡化两个姿势，打开一个孔，绘制一个双重轮廓或在其旁边再次显示一个姿势，以在其时间的半个场景框架内的另一个部分再次制作，一个没有剩分的一个部分再次显示更近的单元格，命名。 不显示单元格的层在其时间选择时保留其单元，字节为字节； `--fill-held off` 的每一层也是如此。

故意举办，从未制造过：

| held | where |
|---|---|
| 不是视频剪辑 | 静止图，图集行，像素绘图，帧描述符，一个没有命名 `source_cut` 的条带 是图纸，每个都以绘制的 |
| 开始 | 与 `loop: false` 和负 `offset` 保持其第一个小区，直到它的时间到达它 |
| 一个单发端 | 一个层 `loop: false` 从该单元开始的时间（`hold_last` 上的 `once` 切割）上保存其最后一个单元格 |
| a 保留其条带列表 | 条带的运行 `holds` 姓名（`from` 于 `to`，两者都被计数）：在一内，它的细胞原样； 从最后一个单元到下一个姿势，帧 |

一个显示单元的框架，一个帧显示（第一个单元，在它的开头）继续保持它。 Rife 是第一次制作帧时，因此不需要二进制的渲染，并且两个单元之间的每个帧在一个分数处进行一次渲染。 在没有安装 rife 的情况下，该层保留了它的单元格，`scene-render: warning:` 行命名了图层、再次显示单元格的场景帧和安装命令，并记录了它； 它从来都不是失败。 任何其他 rife 故障都会停止渲染，命名 `--fill-held off`。

每一层的一排 `repeats`, 在检查中 (`scene-inspect`, 和 `inspection.repeats` 在 `scene.report.json`)，列出每个场景框架按哪个单元格显示的场景，显示单元格显示之前的单元格： as runs (`from`, `to`，两者都计算， `cell` — 或 `{"between": [a, b], "t": t}` 对于一个框架—— `intended` 和 `why`), 与 `repeated_frames` 和 `unintended_frames`。 视频剪辑行携带 `fill_held`: `mode`，场景的时间是否是 `applied`, 有多少帧 `made`，框架 `shown_again`, `interpolator`, 和 `why` 以 `unmade` (`frames`, `rife`, `install`) 什么都没有。 带框架的图层未故意保持，为检查添加一条线 `warnings`和它的 `status` 是 `needs-review`.

<a name="spec-ownership-and-units"></a>
## 规格所有权和单位

| 字段 | 契约 |
|---|---|
| `kind`，`version` | `sprite-gen-scene`，`1`； 未知字段被拒绝 |
| `canvas` | 整数 `width`， `height`，RGB/RGBA字节`background`； 每个轴最多 8192 个和 16 兆像素 |
| `fps`，`duration` | 输出采样率和秒数； `duration * fps` 必须是 1 到 10000 的整数； fps <= 120 |
| `assets` | 命名为 `{source, state?}` 引用或源字符串； 元数据通过共享适配器 |
| `planes` | 命名为 `{velocity: [x,y]}` pixels/second; 一层自身的速度相对于其平面|
| `camera` | `at`、`velocity`、世界像素和pixels/second |
| `light` | `squash`, `shear`, `opacity`, `blur`, `color`，通过[共享阴影投影](asset-tools.md#projected-shadows) |
| `layers` | 非空有序列表，按 `z` 合成前稳定排序 |

画布原点在左上角； 正 x 是对的，正 y 是下降的。 每层都有一个唯一的 `id` (letters/digits/dash/underscore) 并命名为 `asset`。 可选字段：

| 层字段 | 默认和含义 |
|---|---|
| `at` | `[0,0]`，场景时资产锚的世界位置 |
| `velocity` | `[0,0]`，相对于选定平面的运动，或世界 |
| `plane` | 无平面； 否则声明的平面名称 |
| `scale`, `opacity`, `z` | `1`，`1`，`0`； 正光栅尺度，阿尔法乘数 0..1，堆叠顺序 |
| `parallax` | `1`，相机位移上的乘数； 0 保持一层不受摄像机影响 |
| `repeat_x`, `period` | `false`，源宽度； 源像素中的整数水平重复周期 |
| `shadow` | `false`； 用场景光线投影源轮廓 |
| `playback_rate`, `offset` | `1`，`0`； 资产时间为 `scene_time * playback_rate + offset`，以秒为单位偏移 |
| `loop` | 源环路 标志，否则为真； false 在其结束 |
| `stride` | 可选验证运动报告加显式方向后保留最终帧； 与 `velocity` |

屏幕锚等于 `at + (plane_velocity + layer_velocity) * time - (camera.at + camera.velocity * time) * parallax`。 栅格维度从源维度和比例四舍五入； 锚遵循实际调整尺寸的尺寸。 一层的覆盖范围和颜色被分开（`resize_cell`，重新采样循环单元使用： [video-pipeline.md](video-pipeline.md) “细胞”），因此键控精灵不会因缩放而获得更轻的边缘，也没有边缘色调； 比例为 1 的层是其帧，字节表示字节。 颜色没有锐化，因此没有透明度（彩绘背景）的缩放图层比 lanczos 绘制的更柔和一些。 对于重复的条带，使用磁贴的测量周期并检查两个或多个副本以获得可识别的连接。

<a name="applying-measured-stride"></a>
## 应用测量步长

第一次运行 [`inspect-motion`](asset-tools.md#motion-and-contact-evidence) 具有真正的同脚接触跨度和孤立的投资回报率。 然后替换层的 `velocity` 与：

```json
"stride": {"report": "stance.json", "direction": "right"}
```

场景仅接受 `stride_verified: true` 正 `stride_px_per_second` 并匹配 source/sequence 标识。 它拒绝陈旧的来源、另一个状态或不同的测量时间。 保持本机资产持续时间一致； 独立的 `--fps` 覆盖不是自动更改场景资产时序的指令。 在资产元数据中描述可重用的时序。

步幅幅度从源 pixels/second 转换为渲染的水平尺度，并乘以 `playback_rate`。 显式 `direction` 提供符号； 然后添加命名平面速度。 QA 报表中的 `facing` 从不选择场景方向。 左移动的姿势脚可以支撑向右行驶，但场景并没有猜测这种关系。 未验证或机载剪辑需要场景作者选择的明确放置速度。

<a name="outputs-and-failure-behaviour"></a>
## 输出和故障行为

`--formats` 选择 `png,mp4,gif` 的逗号分隔的子集。 MP4 需要 `ffmpeg`，甚至画布尺寸和不透明的背景。 GIF 还需要不透明的背景； 将透明内容导出为 PNG 框架或图层板。

输出目录专用于一种渲染，必须为空。 发布前的渲染和编码阶段，由共享的运行目录写入器锁保护。 无效的规格、更改的源、编码器错误或发布失败会以非零结果停止。 保留源和预先存在的输出； CLI 不会自动重新生成资产或自动重试失败的编码器。

`--fill-held auto` （默认值）在场景的时间中从拍摄的剪辑中提供一个切割的图层，它将再次显示一个单元格（[场景中的细胞](#cells-at-the-scenes-times)); `--fill-held off` 给每个层的时间选择它们。 `scene-inspect` 采用相同的标志并测量渲染将显示的内容。 没有制造的东西——没有隆起，一个框架被拒绝， `--fill-held off` — 打印为 `scene-render: warning:` 渲染发布后的行。

`--between-cache DIR` 保留跨渲染的单元格之间的帧，在 `DIR` 中，并在下一次渲染时从那里获取它们。 一个帧被保存在它的两个单元的字节下，时间，以及它的流行（它的身份：模型、二进制或后端、引擎代码和机器）。 另一个单元、时间、节奏或机器是另一个关键，因此永远不会采用为其他输入保留的帧。 它与 `video-cycle-align --between-cache` 使用的缓存相同（`rife.Cache`）。 报告的 `between_cache` 给出了目录和四个计数：`hits`（取帧）、`misses`（帧）、`unreadable` 和 `not_kept`。 仅在给出标志时写入密钥。 没有标志，没有保留任何东西，两个单元之间的每一帧在一个分数处进行一次渲染。 从 Python 提交的插值器，没有使用 `--between-cache` 拒绝任何身份。 `DIR` 属于调用者：没有任何东西可以删除它。

GIF 默认值 保留场景帧率，使用 256 种颜色而不使用抖动（对于平面像素艺术颜色），并在 640 像素处使用 CAP 宽度。 `--gif-width`、`--gif-fps`、`--gif-colors` 和 `--gif-dither` 明确这些选择； `sierra2_4a` 可以在彩绘风景中保留渐变色调。 GIF FPS 不能超过场景 FPS； 更多的样本需要以更高的速度渲染场景本身。 `--gif-max-bytes` 默认为 8,000,000：过大的结果失败并要求明确的预算或质量更改。 编码器从不默默地降低帧速率、分辨率或颜色。

```bash
sprite-gen scene-render --spec scene.json --out-dir gif-render/ --formats gif \
  --gif-width 600 --gif-fps 20 --gif-colors 256 --gif-dither sierra2_4a --gif-max-bytes 40000000
```

| 输出 | 含义 |
|---|---|
| `frames/frame-NNNNN.png` | 选择 `png` 时所有渲染帧 |
| `scene.mp4`, `scene.gif` | 选定编码格式 |
| `check-NNNNN.png` | 代表性渲染帧 用于视觉审核 |
| `scene.report.json` | 源指纹、输出列表、`fill_held`、编码细节和场景检查（用每层的 `repeats`） |
| `placement.json` | 解析的位置和源参考、摄像、光、fps 和持续时间 |
| `layers/<id>.png` | 零时可选的帆布尺寸板，带 `--export-layers` |

层板是静态的； 动画层仍然是 `placement.json` 中的引用。 此输出不是独立的项目存档：移动时复制所有引用的资源。

## Inspection

`scene-inspect` 报告视口剪辑，包括完全离屏层、重复连接、定时和环路测量以及再次显示单元的每个图层的场景帧 (`repeats`)。 它将实际的最后渲染输出帧与第一个以及普通的相邻转换进行比较； 相位闭合与视觉接缝质量是分开的。 一个干净的数值结果仍然需要视觉回顾，特别是对于运动和重复架构。

`--require-loop` 使循环检查返回非零。 没有 `--out`，打印 JSON。 输出报表不能覆盖源、源别名或预留写入器锁。 检查不会修复、反向、翻转或重新采样源帧。

Python API： `load_scene(path)` 在 `sprite_gen.scene.model`, `render_scene(spec, out_dir, **options)` 和 `Renderer(scene, fill_held=, interpolate=)` 在 `sprite_gen.scene.render`, 和 `inspect_scene(scene, **options)` 在 `sprite_gen.scene.inspect_scene`; `interpolate` 代表 Rife。 每个命令还支持 `python -m` 带有它的模块名称。
