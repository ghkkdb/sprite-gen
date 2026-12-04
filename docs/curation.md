<a name="curation--webview-standalone-view-finished-sheet-editing-curationjson--sprite-gen-reference"></a>
# 筛帧网页与成品编辑

> 拥有：WebView、独立候选视图、完成表编辑和 每个 `curation.json` 字段 · 索引：[docs/README.md](README.md)

> 执行管理视图和数据合同。 创建完成后，打开和存储的默认值归 [User-Workflow](user-workflow.md) 所有。

<a name="standalone-curation-view-이미지-후보-큐레이션--스프라이트-아님"></a>
## 独立候选图片视图

“Curture（查看）/显示图片候选/并排比较/我会选择” **动画框架
如果不是，任何随机图像候选组，**（图标青，徽标，创建草稿），只有这条路径在没有管道的情况下使用。
代理聊天表面通常无法显示图像 - 此 WebView 是显示它的方式。

```bash
export SPRITE_GEN_ROOT=/path/to/sprite-gen
SG=$SPRITE_GEN_ROOT
STAGE=$(mktemp -d); mkdir -p "$STAGE/pngs"
cp <후보들> "$STAGE/pngs/"   # 의미 있는 이름으로: 1-hub-cube.png, 2-hook-plug.png ... (timestamp/uuid 파일명 금지)
# 성격이 다른 이미지를 한 통에 붓지 마라 — 하위폴더 = 큐레이터 줄(state) 하나.
# 예: pngs/portraits/ (표정 세트 줄) + pngs/idle/ (idle 줄).
# 셀 크기는 전 그룹 공유 최대치이므로, 거대한 레퍼런스는 미리 다른 후보 크기대로 축소해 넣는다.
# 소스 1급 수용(run-contract.md §4): pngs/_base/<img> → 베이스 참조 줄, pngs/<group>/_refs/<role>-<name>.png
#   (role=anchor|basis|guide) → 그 줄의 생성 재료 칩. _base·_refs 는 예약 폴더라 큐레이터 줄이 되지 않는다.
"$SG/.venv/bin/python" "$SG/scripts/unpack_atlas_run.py" --pngs-dir "$STAGE/pngs" --out-dir "$STAGE/run" --force
nohup "$SG/.venv/bin/sprite-gen" curation --run-dir "$STAGE/run" --lang ko > "$STAGE/server.log" 2>&1 &
sleep 2
PORT=$(lsof -nP -a -p $! -iTCP -sTCP:LISTEN | awk 'END{sub(".*:","",$9); print $9}')   # stdout 버퍼링 때문에 log 대신 lsof 로 포트 확보
curl -s -o /dev/null -w "%{http_code}" "http://127.0.0.1:$PORT/"   # 200 = positive proof, 그 후 URL 보고
```

- **캐릭터/스프라이트 设置显示基本指令 = “实际使用切割” **。 状态为 `base`、`anchor-idle-down`、`idle`、`walk` …它是以这样的概念单元制作的，并且每条线
  内容是概念的 **生活**IDA：1 如果只有 1 个像方向锚这样的实物，如果是运行时，则 manifest 是
  按实际再现的帧的播放顺序，** 全部 **。 禁止随机代表性切割摘录（例如，仅1个`frame-0`）
  如果游戏旋转整个行，则仅显示一页将扭曲目标进行检查。 阿特拉斯表
  也禁止倒入多帧行图像和比较复合片材（细胞大小爆炸+选择单位模糊）。
- 选项的数量在 `"$STAGE/run/curation.json"` 的 `selected` 索引中反向映射到文件名。 如果它是空的，请再次询问 - 没有猜测进行。
- 如果您选择打开策展，您可以在此视图中选中，即使只有一张图像。 导出必要的编辑结果后，关闭此操作开始的服务器，并组织临时 `$STAGE`。

<a name="curation-webview"></a>
## 筛帧网页

**캐릭터/스프라이트 检查视图 = 此管道查看器直接服务于运行 dir**。
此视图中的四个显示元素（基础参考线、创建材料参考芯片、像素网格、原始图像质量切换）和它
满 `/api/run` 有效载荷是 [`run-contract.md`](run-contract.md) §3 由本协议拥有 - 任何
即使代理设置视图，脚本也会强制代理具有相同的体验。 下面是视图的交互（선택/재배열/
转换）和场景。

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen curation \
  --run-dir <target>/assets/generated/sprites/<character-id>
```

这将启动独立的本地 WebView（无 Orchestrator 依赖项——可从 Claude Code Desktop、Codex 应用程序或任何已安装该技能的主机使用）。 它并排显示每个状态的框架，因此您可以并行比较它们。 每个状态有两行：**Sequence** 行（选定的播放顺序，保存到 `curation.json.selected`，从左到右按撰写）和一个 **Candidate Pool** 行在其下方（未选定的帧，例如额外生成的镜头）。 每帧变换校正 OFF angle/position。 实时预览通过 play/pause、帧步进和 0.25×–4× 速度控制在状态 FPS 处对所选帧进行动画处理。

<a name="colourway-recolor-compare-and-pick"></a>
### 颜色（重新着色） 比较和挑选

当运行下有 `variants/`（`recolor.report.json` 时）下的烘焙时，视图
在状态行（`curator/src/recolor.js`）上方添加一个颜色部分。

首先使用 `sprite-gen recolor` 烘焙配色 — 命令、规范和报告
schema: [`recolor.md`](recolor.md).

WebView UI 是双语（英语/韩语）。 通过 `--lang en|ko` 以匹配用户的语言（它在应用程序中也是可切换的）； 默认为 `en`。 对于使用 `--pngs-dir` 导入的等距集合，同级 `meta.json` tile/anchor 为将家具与剪切手柄对齐添加了地面网格覆盖层。

A 视频循环 `cycle/` 导入 `--pngs-dir` 标签的每个卡片 保存的填充使 `(made)` 和一个单元格仍显示其前面的图片 `(held)` ([LOOP-REPAIR](loop-repair.md#7-held-cells-a-picture-shown-again-and-a-cut-at-a-higher-rate))。

<a name="editing-a-finished-sprite-sheet-no-frames-source"></a>
## 编辑完成的精灵表（无 `frames/` 源）

当只有合并的工作表存活时（已部署的资源，其运行目录已消失），重建 Curator 就绪的运行目录 在策展前的逆步骤：

```bash
# default: auto-detect the grid by reading the atlas alpha
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/unpack_atlas_run.py \
  --atlas <sheet>.png --out-dir <run-dir> --force

# when a manifest carries exact rectangles (position-faithful)
.venv/bin/python .../unpack_atlas_run.py --manifest <manifest>.json [--direction <dir>] --out-dir <run-dir>

# when a human states the grid, e.g. "8x9"
.venv/bin/python .../unpack_atlas_run.py --atlas <sheet>.png --grid 8x9 --out-dir <run-dir>
```

始终报告所选布局源（`manifest`/`grid-explicit`/`auto-detect`）并存储在 `unpack-source.json` 用于以后的写回。 然后将 `sprite-gen curation` 指向新的运行目录。 自动检测是无指令默认值； `--grid` 和 `--manifest` 是定位忠实的（它们裁剪完整的单元格），而自动检测每个 Blob 的内容 bbox 并将其居中。

<a name="multi-agent-rules-for-the-auto-launch"></a>
## 自动启动多代理规则

- 服务器每次启动都会选择一个自由端口（`--port 0` 默认）并提供一个运行目录，因此管理不同字符的几个代理可以使 WebView 保持打开状态，没有端口或状态冲突。
- 每运行一个curator webview。 同一运行目录上的两个 WebView 是 `curation.json` 上的最后写入胜利； 如果已经在运行该运行目录，请重复使用其 URL 而不是启动另一个。
- 管道写入由 run-dir 锁保护 (`.sprite-gen.lock`)：当另一个 sprite-gen 进程写入相同的运行目录时，extract/compose/export/unpack 大声失败。 将该错误视为“等待或选择另一个运行目录”，而不是重试成功循环。
- 在一个headless/remote会话中添加`--no-open`并给用户URL； 在用户自己的机器上，默认自动打开他们的浏览器。

## 筛帧配置文件（`curation.json`）

`curation.json` 是一个可选的、非破坏性的 Sidecar，由 Curation WebView 编写 (`sprite_gen/serve/serve_curation.py`) 并由 `compose_sprite_atlas.py` 和 `compose_selected_cycle.py` 消耗。 它记录了人的选择和每帧的仿射变换； 原始帧 PNG 永远不会被修改。

```json
{
  "version": 1,
  "kind": "sprite-gen-curation",
  "run_revision": "9f3c1a0b7e2d4c58",
  "pixel_unfake": true,
  "anchors": { "down": { "state": "down_idle", "index": 2 } },
  "recolor": { "picked": "moss" },
  "states": {
    "idle": {
      "revision": ["a1b2c3d4e5f6"],
      "pixel_unfake": false,
      "selected": [0, 2, 3, 7],
      "order": [0, 2, 3, 7, 1],
      "clones": { "7": 0 },
      "transforms": {
        "0": { "rotate": 15, "scale": 1.2, "dx": 10, "dy": -8, "flipX": 0 }
      }
    }
  }
}
```

- `run_revision` — 顶级，**Required**； 在写入：帧生成（请求 +
  frames-manifest + 每帧的 name/size/mtime) 这个策展是为的。 当它与
  匹配当前运行时，整个 sidecar 应用（快速路径）。 `POST /api/curation` 自动保存
  将其作为 `runRevision` 回波，服务器拒绝不匹配的写入 (`HTTP 409`)。 请参阅
  [`run-contract.md`](run-contract.md) §4.
- `states.<state>.revision` - 逐页印章 (`curation.state_revision`)：该行的帧
  ** 原料 ** 段（主要原料+申报单取生；进口无原料；进口无原料）
  行是帧文件的顺序列表。 框架/缓存的mtime和引擎版本
  它不是输入。
- `clones` — 帧复制实例映射 `{복제 인덱스: 원본 프레임 인덱스}` （⧉在网络视图卡上
  按钮）。 复制索引是物理范围（0..n-1）和 `selected`/`order`/`transforms`/ 之外的整数
  这是一个有自己的索引参与`pixels`的官方实例 - 拥有自己的변형/픽셀편집/순서를，
  compose/export/GIF 只读取原始帧中的文件 (`source_frame_index`)。 `frames/` 是
  因为它是一个派生缓存，所以它不创建复制文件（复制归 Sidecar 所有）。 从 WebView 复制
  卡片的存档按钮是一个实例删除，而不是一个存储盒。
- `pixel_unfake` — **在两个层次上**。 top-level = full default （切换 WebView 右上角的所有行 - 一次设置所有行；如果值混合，则 Web 视图将省略此字段）。 `states.<state>.pixel_unfake` = 按行覆盖（在每行标题上切换）。 解释顺序是 `curation.frame_variant(curation, state)` ASOT：按行值 > 顶级 > 基本值 `true`. `false` 这条线是 compose/export/GIF 申请前双胞胎`frame-N.plain.png`) 烘烤、缺席或 `true` 这条线是规范的 `frame-N.png`。 在没有普通双胞胎的跑步中 **烘烤** 毫无意义（没有旗帜的燃烧规范）。 清单是逐行的 `animation.rows.<state>.frame_variant` 和顶级总结（`pixel`/`plain`/`mixed`) 被记录。 细节 [`pixel-unfake.md`](pixel-unfake.md).
- `anchors` — 方向锚 ** 帧名称 ** `{<direction>: {state, index}}`。 那
  当在方向上创建另一行时，它是一个附加到身份的实例——锚（pin）按钮（或
  `sprite-gen anchor --pick <state>#<index>`) 写入，没有指定的方向是** anchor row。
  (`<dir>_<anchor_suffix>`) ** 的第一个实例是一个锚点（不是索引 0 - 삭제/재정렬을）
  尊重）。 在同一方向上，您可以为不在序列中的候选指定不同行的帧或全帧。
  每个名称都是 **固定行 `state_revision`** 保持在一起（书写时的印章，结转时重新盖章）
  禁止）如果行重新滚动或重新提取，则门放置 `stale` 标记 - 相同的索引具有不同的图片。
  所以，它不安静地跟随，并且名称被删除而不返回到默认值。 该状态的创建是
  使用 `pick-stale-generation` 进行故障声响，并显示视图（重新指定一次）。
  即使上一行被删除，指定仍然存在 - 只有在离开时才能出现错误。
  解释/烘焙 SSOT 是 `sprite_gen/curate/anchor.py`。
- `recolor` — 可选采用的配色 `{ "picked": "<variant-name>" }`。 由
  策展视图的配色采用按钮 `sprite-gen recolor` 将表单烘烤到
  `<run-dir>/variants/` 后。 读者：`curation.recolor_pick()`。 全烘烤 + 查看契约：
  [`recolor.md`](recolor.md).
- `selected` — 基于 0 的帧索引。 Absent/empty → 按顺序提取的所有帧。
- `order` — 可选的，WebView 拥有：完整的显示顺序（序列行然后是候选池行），因此重新打开 Curator 恢复了两行的确切排列。 `compose` / `state_plan` 忽略它并键关闭`selected`。
- `transforms` — 以基于 0 的帧索引为关键。 `rotate` 度（逆时针正面，PIL 约定），`scale` 乘数 中心，`dx`/`dy` 像素中的像素偏移（+x 右，+y 向下），`shx`/`shy` 剪切，`flipX` (0|1) 水平镜。 缺席 → 身份。
- sidecar 缺少的状态使用全帧标识默认值。
- 变换在请求大小的单元格内的撰写时间应用，因此阿特拉斯几何图形永远不会改变。 `manifest.json.animation.rows.<state>.frames` 反映了策划的帧数，`manifest.json.curation_applied` 记录是否使用了 Sidecar。

`curation.py` 拥有此模式和变换数学，因此服务器和撰写脚本不会漂移。 如果从上次运行中存在文件夹，请创建一个时间戳的同级，除非用户明确表示要替换它。

<a name="related"></a>
## 相关文档

- [`user-workflow.md`](user-workflow.md) - 请求选择、可选管理和保存的默认值
- [`atlas-workflow.md`](atlas-workflow.md) - 行执行和交付
- [`architecture.md`](architecture.md) - 管线中消耗的 curation sidecar
- [`recolor.md`](recolor.md) — 调色板-交换烘烤 CLI、报表模式、色调采用
- [`locomotion-curation.md`](locomotion-curation.md) — 手动选择循环，清洁 GIF 导出
- [`pixel-unfake.md`](pixel-unfake.md) - 전/후 双切换 `pixel_unfake` 燃烧晶体


<a name="base-editing-same-component-as-frames"></a>
## 基础编辑 帧)

基本参考行的编辑按钮打开 **相同的缩放模式** 用于框架
编辑。 不同的只是目标：

- Edits/transforms 积累客户端并烘烤 `base-source` 仅通过
  显式 **SAVE-TO-BASE** 按钮。
  原件备份一次为`.orig`。 基地的任何内容都没有进入
  `curation.json`（`__base__` 虚拟状态被排除在有效负载之外）。
- 基础编辑影响下一代 (anchors/rerolls) — 已提取的帧
  源自原始条带且不更改。
