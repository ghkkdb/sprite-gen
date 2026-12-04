<a name="recolor--deterministic-palette-swap-bake--colourway-pick--sprite-gen-reference"></a>
# 重新着色 — 确定性调色板烘烤 + 配色选择 — 精灵生成参考

> 拥有：确定性调色板烘焙、配色选择、`variants/` 及其报告 · 索引： [docs/README.md](README.md)

> 从 `SKILL.md` 集线器中分离出来。 当您需要烘烤和颜色时，请遵循此文档
> 调色板图中的一张基图的变体，或者当Curation WebView是
> 比较和采用这些烘焙配色。 实施：
> `sprite_gen/effects/recolor.py`。 查看表面：`sprite_gen/serve/curator/src/recolor.js` +
> `serve_curation._recolor_info`.

<a name="why-bake-not-tint-at-runtime"></a>
## 为什么要在运行时烘烤，而不是色调

Dot Art 通过调色板控制生死。 烤片是可 QA 的像素
像素，渲染器不花费任何东西，并保持每种颜色在相同的范围内
几何体收缩作为基本图集。 运行时 shaders/filters 超出范围 —
他们重新引入了抗锯齿边缘出血，不能作为资产区分。

相同的输入字节 → 相同的输出字节。 烘焙没有浮点
重采样； 它只重写 RGB 并保留 alpha，因此是一个基础
`manifest.json.frame_layout` 描述了每个变体表。

<a name="triggers-agent-routing"></a>
## 触发器（代理路由）

当用户说出以下任何一个时，请使用此路径：

- **KR：** 托盘交换，托盘烘烤，重新着色，颜色变化，颜色变化，颜色变化，调色板图，
  颜色变化，请 重新着色
- **EN：**调色板交换，重新着色，配色/配色，烘焙变体，调色板地图，
  重新着色工作表

不是这条路径：跳过烘焙报告的实时色调过滤器、着色器重新着色、一次性手绘的
重新着色。

## Commands

两个子命令共享模块。 控制台脚本、模块表单和
`scripts/recolor.py` 包装器都到达相同的 `cli.COMMANDS` 条目（标识，
不是复制的标志列表 - 请参阅 `tests/test_recolor_cli_entrypoint.py`）。

<a name="1-draft-a-palette-map-from-a-base-sheet"></a>
### 1. 从基本图纸中绘制调色板图

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen recolor-palette \
  --base <sheet.png> \
  --out <palette.json>
```

- 扫描不透明像素（默认为 `alpha > 8` — 与 COMPOSE-GIF 相同的楼层）。
- 发出不同的颜色，按频率 (desc) 排序，然后十六进制 (asc) — 一个总的
  顺序，因此同一片的两次运行产生相同的草稿。
- `--max-colors N` 只保留顶端n和**reports**
  丢弃了多少像素 (`dropped_colors_pixels`) — 从来没有静音帽。
- 没有`--out`，JSON 去STDOUT。

草稿种类：`"kind": "sprite-gen-palette"`。 这是创作脚手架，而不是
交换。 将十六进制列表编辑为重新着色 **SPEC**（下一节）。

<a name="2-bake-n-variant-sheets-from-a-recolor-spec"></a>
### 2. 烘烤 n 变体片材

```bash
# Against a finished run dir (default atlas = sprite-sheet-alpha.png,
# default out = <run-dir>/variants/, manifest auto-resolved if present):
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen recolor \
  --run-dir <run-dir> \
  --spec <recolor-spec.json>

# Against a free-standing sheet (out-dir required):
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen recolor \
  --base <sheet.png> \
  --spec <recolor-spec.json> \
  --out-dir <out-dir> \
  [--manifest <manifest.json>]
```

正好是 `--base` 或 `--run-dir` 之一。 一种输入的两个真理被拒绝。

Flags:

| 标志 | 默认 | 角色 |
|---|---|---|
| `--atlas` | `sprite-sheet-alpha.png` | 文件名 `--run-dir` |
| `--out-dir` | `<run-dir>/variants`（带`--run-dir`） | 板材 + 报告土地 |
| `--manifest` | 自动 `<run-dir>/manifest.json` 若当前 | 传播每个变量，重新指向工作表文件名字段 |
| `--alpha-threshold` | `8` | 不透明地板； 子阈值像素保持RGB，不目标|
| `--report` | `recolor.report.json` | 报表文件名内的外号 |

也可提供：

```bash
$SPRITE_GEN_ROOT/.venv/bin/python -m sprite_gen.cli recolor ...
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/recolor.py ...
```

<a name="recolor-spec"></a>
## 重新着色规格

```json
{
  "version": 1,
  "kind": "sprite-gen-recolor",
  "match": "exact",
  "tolerance": 0,
  "variants": [
    {
      "name": "moss",
      "map": {
        "#b42828": "#3a7a3a",
        "#f0c000": "#c8a040"
      }
    },
    {
      "name": "azure",
      "map": {
        "#b42828": "#2850b4",
        "#f0c000": "#80c0e0"
      }
    }
  ]
}
```

- `kind` 必须是 `sprite-gen-recolor` — 其他任何事情都会失败。
- `match`:
  - **`exact`**（默认） — 像素的 RGB 必须等于源颜色才能被替换为
    。 Dot Art 的安全默认值：抗锯齿边缘像素保持不变。
  - **`tolerance`** — 选择加入软边艺术。 源的 Chebyshev
    距离 `tolerance` 中的不透明像素被重新着色到该源的目标；
    最近的源 (L2) 获胜，并按地图顺序打破了联系。 纯整数算术，
    所以仍然是确定性的。
- `match: "exact"` 与非零 `tolerance` 是矛盾和拒绝的 —
  一种行为的两个真理。
- 变体 `name`S 必须是唯一的； 每个变体都需要一个非空的 `map`。
- 映射 keys/values 是 `#RRGGBB`（或 `RRGGBB`）。 两次映射的源大声失败。

<a name="bake-outputs"></a>
## 烘焙输出

`--out-dir`（默认 `<run-dir>/variants/`）：

```text
variants/
  moss.png
  azure.png
  moss.manifest.json          # only with --manifest
  azure.manifest.json
  recolor.report.json         # SSoT for "what the bake did"
```

几何图形从未被触摸 — 仅 RGB 匹配 不透明像素。 alpha 是
字节与基本工作表相同。 清单表文件名字段，是
每个变体重写（设置 `--manifest` 时）：`atlas`，`game_input`，
`sprite_sheet_alpha`，`sprite_sheet`。 未知的模式密钥是逐字复制的。

<a name="report-contract-no-silent-fallback"></a>
### 报告契约（无静音回退）

`recolor.report.json` (`kind: "sprite-gen-recolor-report"`) 是
烘焙做了什么。 每个变体记录：

| 字段 | 含义 |
|---|---|
| `substituted_pixels` | 总不透明像素 重写 |
| `substitutions[]` | 每个源→目标命中数（`pixels: 0` = 源码不匹配） |
| `unused_sources[]` | 用 `pixels == 0` 替换子集（图中的错字） |
| `passthrough_pixels` / `passthrough_color_count` | 不透明的颜色 地图没有覆盖 — 保持不变，但 ** 命名和 counted** |
| `passthrough_colors[]` | 按频率划分的顶级颜色 64; 过盖被宣布为 `passthrough_colors_truncated`，从不沉默） |

地图外的颜色永远不会悄悄地留下，没有名字。
管理视图从报告中打印这些数字 - 它不会重新计算
像素。 读者：`sprite_gen.effects.recolor.load_report(run_dir)`。

- 无报告文件 → `None`（“此运行没有变体”）。
- 具有外来 `kind` 的报表路径中的一个文件 → 大声失败。 将其读取为
  “无变体”会隐藏一个意外写的烘焙。

<a name="curation-webview--colourway-compare-and-pick"></a>
## curation webview — 颜色比较和选择

烘烤到 `<run-dir>/variants/` 后，打开普通管理视图：

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen curation --run-dir <run-dir>
```

服务器将 `recolor` 块附加到 `/api/run` (`serve_curation._recolor_info`)。
视图 (`curator/src/recolor.js`) 显示：

1. **one 堆叠的 Stage** — 所有变体表 地点； 悬停
   列表行会将可见工作表交换到位（闪烁比较）。 并排
   Eye Travel 失去了小的调色板变化； 眨眼没有。
2. **Frame-Cell Thumbnails** — 从工作表中裁剪的一个单元格，而不是整个
   地图集。 作物盒来自 `manifest.frame_layout`（
   第一个状态的第一帧）。 禁止起源假设； 没有布局 → 没有裁剪样式。
3. **ADOPT BUTT** — 将选定的变体写入 **NAME**
   sidecar.

<a name="adopted-pick-ssot"></a>
### 采用选择 SSOT

```json
{
  "version": 1,
  "kind": "sprite-gen-curation",
  "recolor": { "picked": "moss" }
}
```

- 由 **变体名称**，不是帧索引。 颜色是一种颜色
  的颜色决定，而不是框架生成——重新烘焙并没有像
  锚点所做的那样过时。 读者：`curation.recolor_pick(curation)`。
- 当前烘焙不再产生的名称是 **KEPT** 并报告为
  `pickedKnown: false` 视图）。 它永远不会被默默地清除。
- 没有重新着色部分的运行的保存不会编写该字段；
  服务器承载现有的选择（与 `anchors` 相同的契约）。
  无关编辑无法删除采用的配色。
- 文件树显示一个 `variants/` 文件夹，在所选的名称上有一个采用徽章。

模式细节和 Sidecar 的其余部分直播 [`curation.md`](curation.md)。

<a name="typical-workflow"></a>
## 典型工作流程

```bash
# 1. Compose the base atlas first (or start from any finished sheet).
$SPRITE_GEN_ROOT/.venv/bin/python \
  $SPRITE_GEN_ROOT/scripts/compose_sprite_atlas.py --run-dir <run>

# 2. Draft the palette from the base sheet.
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen recolor-palette \
  --base <run>/sprite-sheet-alpha.png \
  --out <run>/palette.draft.json

# 3. Author the recolor spec (edit the draft hex list into source→target maps).
#    Save as e.g. <run>/recolor.spec.json with kind "sprite-gen-recolor".

# 4. Bake every colourway in one command.
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen recolor \
  --run-dir <run> \
  --spec <run>/recolor.spec.json

# 5. Compare and adopt in the curation view.
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen curation --run-dir <run>
```

从`<run>/variants/<picked>.png`（及其同级
清单，如果传播的）。 基础图集保持几何体 SSOT。

<a name="what-this-is-not"></a>
## 这不是

- 不是运行时过滤器。 游戏加载了一个烘烤的PNG。
- 不是第二个 Atlas 作曲家。 几何形状、单元尺寸和 `frame_layout` 来自底座
  ； 重新着色只重写颜色。
- 不是静音修复工具。 未使用的来源和直通颜色在报告中始终是
  — 修复地图，不要纸上写。

<a name="related"></a>
## 相关文档

- [`../SKILL.md`](../SKILL.md) — 集线器、触发路由、脚本映射
- [`curation.md`](curation.md) — webview + `curation.json` 架构 (`recolor.picked`)
- [`run-contract.md`](run-contract.md) — run-dir 文件夹树 (`variants/`)
- `tests/test_recolor_bake.py` — 确定性、exact/tolerance、报告契约
- `tests/test_recolor_curation_view.py` — 查看有效载荷、往返行程、 失败的外国报告
- `tests/test_recolor_cli_entrypoint.py` — 跨入口表单的 CLI 标识
- `tests/test_recolor_docs.py` — 文档表面锁定（集线器 + 叶子教相同的命令）
