<a name="sheet-slicing--multi-figure-grid-sheets-to-per-cell-standing-cuts-tachi-e"></a>
# 片材切片 — 多位数网格板到每个单元的立式切割 (TACHI-E)

> 拥有： 多位数网格板到每个单元的立式切割； `cutout` 路由 · 索引：[docs/README.md](README.md)

`slice_sheet_cells.py` (= `sprite_gen.cli slice-sheet`) 将生成的
图像中包含具有相同字符的 colsxrows 网格（表达式、姿势、
服装） 按单元格 RGBA 在固定画布上剪切，共享脚
基线和标准化对象高度。 专为对话插入
肖像； 适用于任何“同一主题，一张表中的N个变体”
生成而设计。 对于不同的道具或图标，`--scale sheet` 保持
绘制的尺寸和 `--fit contain` 保持每个切割整个
（[Props 和图标](#props-and-icons-sheet-scale-and-contain-fit)）。

这不是组件行动画管道。 随着时间的推移，行为
设置动画； 一页列举了一个常设主题的变体。 使用
`prepare`/`extract`/`compose-atlas` 进行动画制作，`slice-sheet` 用于
变体表。

<a name="alpha-ownership"></a>
## Alpha 所有权

Alpha 真相是 `sprite_gen.frames.extract.remove_chroma_background` — 相同的
v1.13 4 通链行管道使用（硬密钥） 切割 → 键深度带内
unmix → 软阿尔法解混 → 捕获溢出溢出）。 `slice-sheet` 仅拥有
单元格几何。 在
图像 Gen 的 SKILL.md 中的主色门（pink/purple 材料 → 绿色
键、绿色材料 → 品格键）。 切勿在
cream/white 背景上生成变体工作表并填充它们 — 背景袋 被困的
作为不透明的带子存活下来，而轻便的衣服是其中之一
容差远离被打满孔（2026-07-09 现场
事故，两次）。

<a name="usage"></a>
## 使用方法

```bash
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/slice_sheet_cells.py \
  --sheet raw/hero_expressions.png \
  --out-dir portraits/hero \
  --chroma-key green \
  --grid 3x2 \
  --names default,smile,sad,annoyed,angry,pleased \
  --prefix hero_ \
  --cell-width 512 --cell-height 768 \
  --baseline-y 725 --target-height 645
```

- `--names` 计数必须等于网格单元数（读取顺序，
  从左到右，然后从上到下）。 省略 `cell-N` 名称。
- `--target-height` 是输出
  画布上角色的规范体高。 在每张纸上保持每个字符一个值，这样一个演员就可以保持
  的高度层次结构。
- 提取可调参数（`--key-threshold`、`--fringe-*`、`--spill-max-fraction`）
  穿越到`remove_chroma_background` 与
  `extract` 的默认值相同。 关键距离是从纯密钥 *AND* 测量的，在图纸边框上检测到的
  背景颜色，因此一页生成器
  比询问静止键干净的green/magenta更暗
  ([chroma-alpha.md](chroma-alpha.md)).

<a name="transparent-sheets"></a>
## 透明表

a 提供者使用真实 alpha 返回的工作表 (`gen --transparent` 在本地 - alpha 路由)
没有要删除的键：通过 `--chroma-key none` 并且工作表保留自己的 alpha。

透明纸张通常在绘制的对象周围和之间带有微弱的 alpha 雾霾。 它
连接相邻部件并放大图形的测量高度。 `--alpha-floor N`（1..255；
`64`适合大多数生成的板材）在零件测量之前清除它，使用共享的
[ALPHA Cleanup](#alpha-cleanup)：地板上或上方的像素和微弱像素
`--alpha-edge` 像素（默认2）保持原样，其他微弱像素
完全透明。 运行将清理的报告写入
`<out-dir>/<prefix>alpha-cleanup.json`（Haze Share 之前和之后，像素被清除，以及更改的实体和边缘像素的
计数，这是 `0`）。 没有标志没有任何变化：
默认的 `0` 将 alpha 保留为 extraction 所做的。

```bash
sprite-gen slice-sheet --sheet props.png --out-dir props/ --chroma-key none --alpha-floor 64 \
  --grid 3x2 --names pillar,statue,shrub,lantern,gravestone,fountain --prefix prop_
```

### Alpha Cleanup

来自图像模型的透明纸张通常带有微弱的 Alpha 雾霾：在绘制的对象周围和之间几乎看不到的像素。 `--alpha-floor` 用 `sprite_gen.frames.alpha_floor.clear_haze` 清除它。

* 地板或上方的像素 (`--alpha-floor`) 是实心的。 零以上和地板下方的像素是微弱的。
* 实心像素的 `--alpha-edge` 像素（8 连接，因此对角线计数）中的一个微弱像素是对象的抗混叠边缘的一部分，并且保持不变。
* 其他微弱的像素都是雾霾并变得完全透明（`0, 0, 0, 0`）。 一个已经完全透明的像素被保留下来。

实心像素和边缘像素永远不会改变，因此只要它的一些像素到达地板，一个笔画就会保持完整。 完全在地板下方绘制的笔画与雾霾无法区分，并被清除：降低地板以进行非常微弱的艺术。 报告衡量而不是断言：它计算实际发生的变化。

| 场 | 含义 |
|---|---|
| `floor`, `edge_px` | 设置 |
| `pixels` | 图像中的像素 |
| `faint_fraction_before`， `faint_fraction_after` | 所有像素的 Alpha 从 1 到 `floor - 1` 的份额，在 |
| `haze_fraction_before`、`haze_fraction_after` | 低不透明度且距实心像素超过 `edge_px` 的像素占比 |
| `cleared_pixels` | 像素制作透明 |
| `changed_solid_pixels`，`changed_edge_pixels` | 值变化的固体和保持边缘像素； `0` 除非清理错误 |

<a name="props-and-icons-sheet-scale-and-contain-fit"></a>
## 道具和图标：图纸比例和包含适合

默认适合角色的变体：每个 小区的主要主题自行缩放到`--target-height`，
和画布剪切任何比例超过其边缘的东西。 一张不同的东西需要另外两条规则，
每一个标志：

- **`--scale sheet`** 对整个工作表采取一个因素： 最高主体达到 `--target-height`
  ，其他每个单元都按相同的因子缩放。 绘制的高两倍高的道具在像素内保持两倍高，
  。 默认的 `--scale cell` 为每个单元提供了自己的因子。
- **`--fit contain`** 降低系数，直到整个切割，单元格保留的每个部分，适合画布：主要
  主题 以 `--baseline-y` 为中心，没有任何超出边缘的东西。 方形
  画布上的宽图标缩小到画布宽度，而不是失去其侧面。 使用 `--scale sheet`，该表采用
  最小因子，因此相对大小保持不变。 默认的 `--fit none` 保留因子
  并让画布剪切。 `contain` 需要 `--baseline-y` 在画布内，以及在主
  主体的底座下方绘制的部分基线需要空间； 不适合的单元格将按名称拒绝。

```bash
# props: drawn sizes kept, nothing cut, feet on the canvas floor
sprite-gen slice-sheet --sheet props.png --out-dir props/ --chroma-key none --alpha-floor 64 \
  --grid 3x2 --names pillar,statue,shrub,lantern,gravestone,fountain --prefix prop_ \
  --cell-width 512 --cell-height 256 --baseline-y 256 --target-height 240 --scale sheet --fit contain
# icons: each icon as tall as the target unless it is wide, then as wide as the canvas
sprite-gen slice-sheet --sheet icons.png --out-dir icons/ --chroma-key none --alpha-floor 64 \
  --grid 4x3 --cell-width 256 --cell-height 256 --baseline-y 236 --target-height 216 --fit contain
```

一张纸的每个单元格都在同一个画布上剪切，因此在相同高度绘制每个单元格的消费者会缩放它们
的数量相同，尺寸也保持相对在那里。 Alpha
Cleanup (`--alpha-floor`) 在测量任何东西之前运行，因此该系数在清洁的板材上进行，并适用于
每个单元。

## Report

每次运行写入 `<out-dir>/<prefix>slice-sheet.json`：

```json
{
  "kind": "sprite-gen-slice-sheet",
  "version": 1,
  "sheet": "props.png",
  "grid": [3, 2],
  "canvas": {"w": 512, "h": 256},
  "baseline_y": 256.0,
  "target_height": 240.0,
  "scale": "sheet",
  "fit": "contain",
  "factor": 0.8,
  "factor_from": {"rule": "target_height", "cell": "fountain"},
  "alpha_cleanup": "prop_alpha-cleanup.json",
  "cells": [
    {"name": "pillar", "file": "prop_pillar.png", "factor": 0.8, "factor_from": "target_height",
     "subject": {"sheet": {"w": 120, "h": 260}, "canvas": {"w": 96, "h": 208}},
     "box": {"x": 208, "y": 48, "w": 96, "h": 208}, "anchor": [256.0, 256.0],
     "clipped_px": 0, "parts": 1}
  ]
}
```

- `scale` 和 `fit` 命名运行使用的规则。 `factor` 是 `sheet` 运行的一个因素，`factor_from`
  说它来自哪里：最高电池的 `target_height`，或 `fit` 需要最小的
  缩放系数。使用 `cell` 时各帧格有独立参数，因此这两个汇总字段均为 `null`。
- 每个单元，按读取顺序：`file` 是报告旁边的 PNG； `factor` 和 `factor_from` (`target_height` 或
  `fit`) 是该单元的； `subject` 是主体在工作表上的尺寸并缩放到画布上； `box` 是
  ，整个剪辑（保留的每个部分）都位于画布上； `anchor` 是 `[x, y]` 在画布上，
  主体的中心，它所在的点； `clipped_px` 计算切割的像素，任何落在
  画布边缘的像素数。使用 `contain` 时始终为 `0`。程序也会输出每个被画布截断的帧格。`parts` 表示
  电池保留了多少部分。
- `anchor`是PNG自身的像素，因此引擎可以将其作为图像的原点。

默认运行的 PNG (`--scale cell --fit none`) 是这些标志之前版本的字节的字节。

<a name="geometry-rules-and-the-field-failures-they-encode"></a>
## 几何规则（以及它们编码的字段故障）

以下每条规则都存在，因为在切入检修期间，朴素版本提供了可见的缺陷
(2026-07-09):

1. **Component-to-Cell 指派到小区的分配，而不是网格裁剪。** 网格
   裁剪在单元格边界处将图形自己的 cape/broom 切片并导入邻居溢出的
   。 整张连接组件转到
   包含其质心的单元格，因此一个数字将所有连接
   的东西都保留在它上。
2. **Merged-Figure Split + In-Cell Re-label.** 通过触摸道具将
   融合在一起 下一个人物的头发）形成一个
   片状组件跨越细胞。 像素在单元边界处分裂，然后
   连接重新运行 *inSide* 每个单元 — 没有重新标记，
   邻居的头发与细胞自己的身材融合在一起，并作为
   浮动 clothes/hair 片段发货。
3. **Neighbour-碎片规则.** 分裂后，触及
   细胞边界且远小于细胞的碎片 主图
   （`--debris-fraction`，默认 0.30）是邻居悬垂 — 掉落。
   分离效果（心形、闪光、ZZZ）位于单元内和
   survive.
4. **Per-cell 高度正常化。** 生成器常规绘制网格 不同尺寸的行
   （一张纸的顶部行比
   底行高 40%）。 片状范围的最大高度缩放可保留这种抖动； 每个
   单元的主要图形都是独立缩放的，因此每个变体的身体
   高度等于 `--target-height`。 权衡：一个弯曲的姿势（睡眠）得到一个
   稍大的主体 — 运行时插入渲染器采用一种比例，因此
   资产侧高度一致性获胜。 该数字与其
   覆盖范围和分开的颜色（`resize_cell`，
   ）进行缩放 [video-pipeline.md](video-pipeline.md)“细胞”），因此缩放的图形在其边缘没有边缘或关键色调，因此
   切片没有。
5. **FEET 在基线上。** 主数据的最低像素着陆
   `--baseline-y`； 头顶上的效果永远不会移动脚。 在
   默认`--fit none`下，穿过画布顶部或左边缘的切割是
   移回内部，画布在另一侧切割； 报告的
   `anchor`、`box` 和 `clipped_px` 说明它降落的位置和被切割的内容。
   `--fit contain` 将其缩放到适合为止。
6. **fail 大声在空的细胞上.** 提取后没有受试者的细胞
   加注而不是写空格 — 裁剪或错误网格的工作表必须
   再生，不能默默地吸收。 每个单元都在任何之前测量
   被写入，因此失败的工作表不会写入单元格。

<a name="prompting-the-sheet"></a>
## 提示工作表

要求：正是 Colsxrows 数字，每个细胞一个完整的身体有头部和
脚完全在床单内（发电机喜欢在顶排的脚处裁剪
行边界 — 说“鞋底完全可见”、相同的体型和
脚线穿过单元格，平坦的色度背景，没有网格线，
标签或数字。 Two-arm/anatomy 约束也属于提示：
切片机无法修复三臂一代，只有再生修复
糟糕的绘图（与行管道相同的教义）。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
