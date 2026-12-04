<a name="run-contract--pipeline-stages--run-dir-folder-tree--curation-view-display-ssot"></a>
# 运行契约 — 管道阶段 · run-dir 文件夹树 · 管理视图显示 (SSOT)

> 拥有： Atlas 管道的规范性契约：阶段，针对持有该文件的文件的标志 相同的键（每个动词），run-dir 文件夹树，管理视图显示，原子提取，并发范围 · 索引：[docs/README.md](README.md)

> 状态：**contract**（规范性）。 此文档是
> 每个精灵一代运行必须满足的三件事，以便 **任何服务的代理人
> View 获得相同的体验** — 基本参考行，每个状态
> 生成材料芯片、像素网格和原始质量切换。
>
> 优先级（无重叠，无矛盾）：
> - [`user-workflow.md`](user-workflow.md) 对话； [`atlas-workflow.md`](atlas-workflow.md) 拥有行执行。
> - **此DOC**拥有**结构**契约 I/O 表、run-dir
>   文件夹树、curation-view 显示有效负载和导入运行源规则。
>   这些是脚本强制执行的部分。
> - [`architecture.md`](architecture.md)解释**HOW** 代码实现了两者； 它是
>   总是描述，从不收缩。
>
> 如果这三个人有不同意见：行为 → 工作流程文档获胜； structure/display → 此
> 文档获胜； architecture.md 是错误。

<a name="contents"></a>
## 目录

- [1。 管道阶段 ](#1-pipeline-stages)
- [2。 run-dir 文件夹 Contract](#2-run-dir-folder-contract)
- [2-B-2。 读取运行永远不会写入 IT](#2-b-2-reading-a-run-never-writes-to-it)
- [2-B-3。 运行永远不会写入、移动或删除其输入](#2-b-3-a-run-never-writes-over-moves-or-deletes-its-inputs)
- [2-C。 外部使用者从 `curated/` 安装，从不从 `frames/`](#2-c-external-consumers-install-from-curated-never-from-frames)
- [3。 策展-视图显示契约](#3-curation-view-display-contract)
- [4。 导入运行源规则 (`--pngs-dir`)](#4-import-run-source-rule---pngs-dir)
- [5。 一致性状态](#5-conformance-status)
- [6。 失败的提取是原子的——`frames/`](#6-failed-extract-is-atomic-no-partial-generation-in-frames)
- [7 中没有部分生成。 保证边界 — 原子性和并发性（诚实范围）](#7-guarantee-boundary-atomicity-concurrency-honest-scope)
- [相关](#related)

<a name="1-pipeline-stages"></a>
## 1. 流水线阶段

一图一类调用 **PER 状态 ROW** 是唯一的 AI 步骤； 之后的每个阶段都是
确定性（相同的输入 → 相同的输出）。 每个脚本执行一项工作和 reads/writes
规范文件，而不是隐藏导入。

| 级 | 脚本 | 输入 | 输出 |
|---|---|---|---|
| 准备 | `prepare_sprite_run.py` | 基本映像 + 请求 flags/JSON | `sprite-request.json`，每个状态布局指南，每个状态提示，空 `raw/`+`frames/` |
| 生成 | `sprite-gen gen` (`generate_sprite_image.py`) | `prompts/<state>.txt` + REFS | 验证 `raw/<state>.png` 条带 + 审计 raw/report |
| 提取 | `extract_sprite_row_frames.py` | `raw/<state>.png` | 成功： `frames/<state>/frame-N.png`（+ `.plain.png` 双胞胎非假运行），`frames/frames-manifest.json`； 故障时：`frames/` 中没有任何内容，`extract-failure.json` 代替 (§6) |
| curate (OPT) | `sprite-gen curation` (`serve_curation.py`) + `curation.py` | `frames/` | `curation.json` Sidecar |
| Compose | `compose_sprite_atlas.py` | `frames/` + `curation.json` | `sprite-sheet-alpha.png`, `manifest.json`, `*.report.json` |
| 发动机出口 (OPT) | `sprite-gen export-aseprite` (`sprite_gen/compose/export_aseprite.py`) | 组成 `manifest.json` + 现有图集 | `exports/aseprite.json`，或 `exports/aseprite/<state>.json` 用于火焰 |
| 重新着色 (OPT) | `sprite-gen recolor` / `recolor-palette` (`sprite_gen/effects/recolor.py`) | 底板 (默认 `sprite-sheet-alpha.png`) + 重新着色规格 | `variants/<name>.png`，可选 `variants/<name>.manifest.json`，`variants/recolor.report.json` |
| QA | `preview_animation.py` | `frames/` | `qa/<state>-contact.png`, `qa/<state>.gif` |
| 检查| `inspect_sprite_run.py` | `sprite-request.json`， `raw/`或`frames/` | `sprite-inspect.report.json` |
| 分数 | `score_sprite_run.py` | `sprite-inspect.report.json` | `sprite-score.report.json`，更正提示 |
| 校正环 | `run_correction_loop.py` | 运行目录 + 可选提供商命令 | `correction-loop.report.json`，每次尝试 inspect/score/hints |
| GIF 出口 | `compose_sprite_gif.py`, `gif_utils.py` | 选定帧 | 透明 GIF 进入 `exports/` |
| 选定周期 | `compose_selected_cycle.py` | `curation.json` / `--frames` | 选定循环清单 + QA |
| 反相/进口 | `unpack_atlas_run.py` | 成品 Atlas **OR** `--pngs-dir` | 策展人就绪运行目录 (§4) |
| 出口剧照 | `export_curated_pngs.py` | 策划的 `frames/` | 命名为PNG `curated/` |
| Chroma Guard | `scripts/dev/check_visible_magenta.py` |截图| 泄漏警告 |

**a 标志和保存相同key的文件。** 作为标志和文件中的键
动词用它的标志读取 — `prepare --request` / `--request-json`, `pixel-draw --spec` — 取
标志和一个 stderr 行命名文件也设置的每个标志：
`[prepare] --style, --cell-size given both as a flag and in --request-json: the flag wins`. A
文件的价值永远不会在沉默中被替换，没有动词回答这个问题
方式（`gen.base.flags_over_spec`）。 对于 `prepare`，一个标志替换了一个单元测量，但是
请求拼写（`--cell-size`、`--cell-width` 和 `--cell-height` 的宽度和高度
无论是请求是否为`size`、`width`或`cell_width`； `--safe-margin` 两个边距）。

快乐的路径是 `prepare -> gen -> extract -> compose`，其次是交付和可选的策展视图。 仅当以保存的默认设置请求或启用时才打开管理； 再次编写编辑以进行导出。 阶段内部（色度去除，连接
组件、像素非伪路径、`.sprite-gen.lock`单写器规则、
inspect/score/loop 拆分）描述于
[`architecture.md`](architecture.md) §2, §6 — 此表是契约，该文档
是解释。

<a name="2-run-dir-folder-contract"></a>
## 2. run-dir 文件夹契约

**one worker 正好拥有一个字符文件夹。** 这是规范的树 — 做
不要在其他地方重述； 指向这里。

```text
<target>/assets/generated/sprites/<character-id>/
  sprite-request.json                # numeric SSoT (cell, chroma, states, fit) — every stage reads this
  base-source.<ext>                  # identity truth; drives the view's base reference row (§3)
  references/layout-guides/<state>.png   # per-state layout guide (motion only)
  references/anchors/<dir>-anchor-x8.png # DERIVED CACHE: the curated direction-anchor frame, baked
                                         #   ×8 NEAREST for row generation. `sprite-gen anchor`
                                         #   (SSoT sprite_gen/curate/anchor.py) rewrites it on demand —
                                         #   never hand-edit it and never treat it as truth.
  references/imported/<group>/           # imported-run generation material → chips (§4); real runs use raw/ anchors instead
  prompts/<state>.txt                # generated row prompt (frame count, safe margin, anchor lock)
  raw/<state>.png                    # one horizontal image-gen strip per state (the only AI output)
  frames/<state>/frame-N.png         # extracted transparent cells — PRE-CURATION.
                                     #   **Not the deliverable.** These are the extractor's own
                                     #   output; the human's picks, pixel edits, transforms,
                                     #   deletions and clones live in `curation.json` and are
                                     #   applied downstream. An app that copies from here
                                     #   silently ships the un-edited image (see §2-c).
  # ── 파일 택소노미 (layout: taxonomy/v1 — 신규 런 기본, maintainer 확정 2026-07-14) ──
  # 방향 계약(directions) 런은 위 두 경로가 방향/자세 폴더로 나뉜다. 상태 ID 는 그대로
  # <direction>_<pose>, 파일 경로만 분리. 리졸버 SSoT = sprite_gen/spec/layout.py.
  # 이미 추출된 프레임을 읽는 소비자는 frames-manifest 의 row.files 경로를 따른다
  # (row_frame_rel) — 패턴 조립 금지. layout 필드 없는 legacy 런은 flat 유지.
  # 프로젝트별 정비 방식이 지침으로 오면 지침이 우선한다.
  raw/<direction>/<pose>.png                 # 택소노미: 생성 스트립
  raw/<direction>/<pose>.takes/<label>.png   # 테이크: 같은 상태의 추가 후보/보강 스트립 (아래 참조)
  frames/<direction>/<pose>/frame-N.png      # 택소노미: 추출 프레임 (+ .plain / orig/)
  references/layout-guides/<direction>/<pose>.png
  prompts/<direction>/<pose>.txt
  # ── 테이크 (takes 1급 계약, 2026-07-15) ── request `states.<s>.takes: [{label, frames}]`
  # 가 선언하면 추출이 primary 스트립 뒤에 각 테이크 스트립을 이어붙여 한 행의 프레임
  # 풀을 만든다 (스트립별로 따로 스냅 — 프레임 자체 검출 격자 1순위, 스트립 합의는
  # 검출 실패 프레임 fallback 전용. 행 정합·팔레트·배치는 함께).
  # manifest row 에 labels("blink#0"…)/takes(start·frames·raw)가 남고, 소비자가 행
  # 크기를 request 에서 셀 때는 layout.state_frame_total(primary+takes 합)을 쓴다.
  # 어느 스트립 하나라도 실패하면 행 전체가 이전 세대로 남는다 (부분 풀 게시 금지).
  frames/<state>/frame-N.plain.png   # pixel-unfake runs only: cell-sized pre-pixel-unfake twin, baked by compose on pixel_unfake:false (§3)
  frames/<state>/orig/frame-N.png    # pixel-unfake runs only: hi-res original twin (display-only), drives the pp-off toggle at original quality (§3)
  frames/frames-manifest.json        # per-row extract report (files, labels, ok) — only ever a COMPLETE ok generation (§6)
  # frames/ 는 (raw + request + 엔진)의 파생 캐시다 (실시간 계약, maintainer 확정 2026-07-14):
  # 행별 engine_revision(엔진 소스 해시) 스탬프가 캐시 키. 소비자(큐레이션 뷰 /api/run·
  # /api/progress, compose_atlas, /download/*)는 진입 시 extract.heal_run 으로 stale 행을
  # raw 에서 자동 재유도한다 — 뷰에 '재추출' 개념이 없다. raw 가 없는 행은 보존 + 관측
  # 노트(kept_stale). manifest 의 extract_args 가 재유도 플래그 재현을 보장한다.
  extract-failure.json               # while any state's extract is unresolved: per-state ok:false diagnostics, OUTSIDE frames/ (§6); merged per state, removed once all resolved
  curation.json                      # optional, non-destructive sidecar (selected/order/transforms/pixel_unfake)
  unpack-source.json                 # import runs only (unpack_atlas_run.py): provenance — atlas/pngs source, base_source, imported_refs
  sprite-sheet-alpha.png             # composed runtime atlas
  sprite-sheet-alpha.report.json     # compose report
  manifest.json                      # runtime SSoT: frame_layout absolute rects
  variants/                          # only when sprite-gen recolor runs — baked colourway sheets
                                     #   (<name>.png + optional <name>.manifest.json) +
                                     #   recolor.report.json (SSoT for substituted / unused /
                                     #   passthrough pixels). Adopted pick lives in
                                     #   curation.json.recolor.picked (name-keyed). See
                                     #   docs/recolor.md.
  sprite-inspect.report.json         # inspect_sprite_run.py output (per-state health rows)
  sprite-score.report.json           # score_sprite_run.py output (overall score + correction hints)
  correction-loop/                   # run_correction_loop.py: attempt-N/ (inspect/score/hints) + candidate-N/ regenerated run dirs
  qa/<state>-contact.png             # QA contact sheet
  qa/<state>.gif                     # QA state GIF
  qa/<name>.gif, qa/<name>-contact.png, qa/<name>.json   # compose_selected_cycle.py: named selected-frame cycle + its manifest
  qa-notes.md                        # per-state motion verdict + reference-plan notes
  curated/                           # only when export_curated_pngs.py runs — CURATION APPLIED.
                                     #   This is what an external consumer installs (§2-c).
  exports/                           # only when compose_sprite_gif.py --run-dir runs (per-state GIF + gif-manifest.json)
  .sprite-gen.lock                   # single-writer lock (runio.py); a live holder blocks a second writer (§7 guarantee boundary)
  .frames.sg-staging/                # transient: extract builds the new generation here, swapped into frames/ under publish_guard
```
瞬态发布 sidecar 仅在 extract/import 提交期间存在：`.frames.sg-backup`
和 `.extract-failure.sg-backup`（提取的就地回滚副本），导入自己的
`.<name>.<pid>-<random>.sg-staging`（在运行目录旁边）和`.sg-backup.<pid>-<random>`（在其中，
§4）和 `.<name>.sg-rwlock`（在父目录中 — 发布 reader/writer 锁）。 其
durability/concurrency 边界为 §7。

显示的规则取决于：

- **`base-source.*` 是身份真值**，必须独立于烘焙而存活 —
  该视图显示它作为顶部参考行（§3）是否附加到任何
  行。 真正的跑步写它； 导入的运行从 `pngs/_base/` (§4) 写入。
- **`raw/<direction>_idle.png`和`raw/down_<state>.png`**是视图将
  解析为每个状态 实际（定向锚）运行的生成材料芯片——
  芯片是“哪个锚/基行/指南生成了此状态”。 参见
  [`directional-anchor-workflow.md`](directional-anchor-workflow.md) 的命名。
- **`references/imported/<group>/`** 是那些原始
  锚点的导入运行：导入的行在这里携带其生成材料，因此 该视图产生
  相同的芯片 (§4)。
- **`frames/<state>/frame-N.plain.png`**（仅像素非假运行）是 *cell-sized*
  `compose` 预拟合双胞胎当侧车关闭像素不假的
  状态（`states.<state>.pixel_unfake:false`，或运行范围内的 `pixel_unfake:false`
  默认 — 解析器：`curation.frame_variant(curation, state)`） —
  Atlas 插槽是小区大小的，所以这个双胞胎也必须是。 **`frames/<state>/orig/frame-N.png`**
  是*HI-RES*（S×Cell） 预拟合 twin 当用户关闭
  像素非假时显示视图，因此“Off = Original”清晰而不是升级的单元格模糊。
  S 是 **PER-ROW Native**：最大分量作物/最终内容-Bbox
  比 行的帧（以 `2048 // cell` 为界），因此双重采样是
  温和的高档 - 绝不是降档（并且，与其他使用 lanczos 缩放的地方一样，通过 `resize_cell`：
  覆盖范围和颜色缩放，边缘没有添加边缘或关键色调）。 老固定×4盖挤压高间距RAWS
  （synthetic_fixture_b下行，~14px 间距）~3.5× 和“原始”视图停止 作为
  原件（维护者，2026-07-23）。
  视图更喜欢 `orig/`，当不存在高分辨率双胞胎时，回退到 `.plain.png`。 两个
  双胞胎都安装在像素非假帧的内容bbox中（相同的占地面积），因此
  切换比较相同大小的像素处理，普通烘烤保持不变
  字符大小作为像素行。
  Sidecar-baking 语义由 [`pixel-unfake.md`](pixel-unfake.md) 拥有； 切换的
  显示合同为 §3。

运行时 `manifest.json.frame_layout` 契约（绝对的矩形，没有运行时
alpha-recovery，`degraded_static_fallback: false`) 由所有
[`../SKILL.md`](../SKILL.md) “运行时契约”，在这里超出范围。

<a name="2-b-2-reading-a-run-never-writes-to-it"></a>
## 2-B-2。 阅读跑步永远不会写信给它

`sprite-request.json` 正好有 1 个读取门 (`runio.load_request`) 和正好 1 个
模式编写器（`runio.migrate_request_file`，作为`sprite-gen migrate-request <run-dir> --apply`)。 他们是故意分开的。

- **reads 是 byte-stable.** `load_request`，以及通过它的所有内容
  （`state_revision`、`run_revision`、`load_curation`、视图的快照端点），
  将运行目录字节保留为字节相同。 退役密钥归一化 **IN
  内存 only**，因此旧的批准运行在不触摸其文件的情况下继续工作：
  重命名的密钥 (`fit.pixel_perfect`) 被读取为当前密钥 (`fit.pixel_unfake`)，并且
  钥匙退役时没有任何地方（`rig`、`layers`和`states.<state>.track`，读取
  没有代码，因为在 3.0.0) 中删除了层轨道。 第一次读到这样的
  在一个进程中运行一次在stderr上命名这些键。 重命名的密钥及其当前密钥都
  现在仍然是一个艰难的失败——代码无法选择两个真理中的哪一个是真实的。
  sidecar 以同样的方式读取： a 代错配的 `curation.json` 是
  按行 **in 抢救的行 Memory** 和文件本身是单独的 — 加载门
  不写任何备份副本（请参阅下面的项目符号）。
- **SCHEMA 迁移是一个显式命令。** 除非通过 `--apply`，否则它是一个试运行。
  写入需要 **publish rwlock** (`runio.publish_guard`) — 与请求编辑器采用的排他锁
  相同 重新读取文档 *AFTER* 并以原子方式替换
  文件。 它故意不占用管道 `.sprite-gen.lock`：那个锁
  保护阶段输出（frames，atlas），extraction/compose从不写请求，所以
  持有它看起来像是保护，而实际的竞争对手（重新滚动，插值，
  视图的 FPS 编辑）直接走过它。 一种资源，一种隔离域。
- **every request read-modify-write 共享该域一.** 迁移，取录音
  （`reroll.record_take`，`interpolate.write_take`）和视图的FPS post
  *ACQUIRE → 新鲜重读 → 原子置换* `publish_guard`，所以没有一对
  失去对方的写作。 通过命名种族测试加上结构断言
  生产请求写在警卫之外
  (`tests/test_request_write_isolation.py`).
- **A 过时备份是由作者编写的，从不由 read.** `curation.stale-<hash>.json`
  仅由 `curation.write_curation_atomic` 创建，此时覆盖会
  实际上失去行。 仅 *JUDGING* A 的负载门
  Generation-Mismatched Sidecar — 在运行目录中创建文件的读取，同一类
  有缺陷，如下事件。 在丢弃时没有丢失任何东西：`curation.json` 仍然存在
  在磁盘上，未触及。
- **不相关的编辑保留磁盘密钥表单。** 进行录制（重新滚动/插值）
  并且视图的fps编辑通过门重新加载整个文档并将其写回，因此
  他们通过 `runio.write_request` 输出，将归一化的密钥折叠回任何东西
  文件实际上携带并写回了一个带有文件自己值的遗漏键。 否则更改一个 FPS 值将迁移模式作为
  的副作用，“只有显式命令更改模式”将在
  任何人编辑任何内容时为假。

综合回归修复了故障模式：在
`state_revision()` 查询期间对退休的密钥进行归一化，不能重写 `sprite-request.json`，移动 `run_revision`，或
敲击筛帧配置文件陈旧。 查询没有业务更改其报告的内容。

迁移确实会更改文件字节，因此它确实移动了 `run_revision`。 策展 Sidecar
通过每排 `revision` 打捞 (§ `curation.load_curation_report`) 中幸存下来； 无印章的行
被删除，`migrate-request`打印哪些行是
*before* it 写。

<a name="2-b-3-a-run-never-writes-over-moves-or-deletes-its-inputs"></a>
## 2-B-3。 运行从不写入、移动或删除其输入

在其读取的内容之前写的每个动词，无论有没有
`--force`，没有输入 是运行替换或删除的东西。
这个， `runio.refuse_overlap`，每个这样的动词都称之为； 第 4 节涵盖 `unpack-atlas` 在
细节。 算作输入的是每个给定的路径，以及每个文件或文件夹
文件夹给出然后读取（例如，`--frames-dir` 中的一个帧，或每个文件、文件夹和链接
最佳候选副本在 `--run-dir` 中读取）。 每个输入都遵循系统打开它的方式
(`runio.follow_path`)：每个链接和文件夹的路径查找都很重要。 什么算作一个输出
是运行的每个文件，它替换或清空的每个文件夹以及它的报告。
run 仅将文件添加到不是输出。 这就是为什么 `--out-dir` 的 `video-loop` 和
`video-stop` 不是本身比较：那些动词通常位于它里面的键控框架
（`video-frames` 将它们写入 `<out>/keyed/`）。 在运行写入的路径上比较每个输出，
打开了系统打开的方式：已经在该位置的链接是它导致
（例如 `attempt-1` 在里面 `--out-dir` 的 `correction-loop`，指向运行目录的链接，是
运行目录；在此更改之前只有`--out-dir`本身进行比较，并且循环写了它的尝试
进入运行它读取）。 运行写入的文件中的链接也会被拒绝，当它导致
输入，即使运行会替换链接而不是通过它写入。 输入
与输出相同的文件或文件夹位于输出中，或其路径通过任何内容
输出内部被拒绝，同时命名输入和输出。 比较是通过真实路径和
文件标识（`runio.same_folder`，`runio.inside_folder`），因此链接或其他拼写
忽略大小写的卷，是同一个条目。 带有链接循环的输入路径按名称拒绝。 一种
仅通过输出并使用 `..` 再次从中流出的路径（例如
`out/cycle.source/../keyed`) 不被拒绝。

| 动词 | 输入 | 运行替换或删除 |
| --- | --- | --- |
| `unpack-atlas` | 参见第 4 节 | 运行目录，其先前的内容 `--force` 取代； 输入中的一个`--out-dir`也被拒绝了|
| `video-loop` | `--frames-dir` 和其中的每个PNG | `cycle/`， `cycle.source/`、`cycle.refused/`、`follow.source.png`、`<name>.strip.png`、`<name>.strip.json`、`<name>.gif`、 `<name>.webp`，报告|
| `video-stop` | `--frames-dir` 和其中的每一个 PNG； `--loop` 和旁边的 PNG | `<name>.strip.png`, `<name>.strip.json`, `<name>.gif`, `<name>.webp`，报告 |
| `video-chain` | `--piece` 的文件夹； `--places`; `--holds` | `keyed/`, `keyed.refused/`, 报告 |
| `video-frames` | `--clip`, `--reference` | `raw/` （其帧被替换），`keyed/`，`keyed.refused/`，报告，`--source-manifest` |
| `correction-loop` | `--run-dir`，以及每个文件、文件夹和链接 最佳候选副本读取 | `--out-dir` 以及循环写入的所有内容：每次尝试的文件夹和其中的文件，提供者制作的每个候选人，`best-candidate/`，报告 |
| `logo` | `--mood`, `--lettering` | `lettering.png`、`logo.png`、`logo.rejected.png`、`logo.preview.png`、`mood.png`（当运行写入时） |
| `video-extend`, `video-edit` | `--video` | `--out`，在它旁边的下载（`<out>.part`），报告|
| `video-loop-compare` | 给定的每个伪影（`--baseline-*`，`--candidate-*`， `--origin-*`，源输入（`--source-*`）和`--source-frames-dir`中的每个PNG，`--repair-evidence` |报告 |
| `video-loop-repair` | `--baseline-*`， `--origin-*`，源输入（`--source-*`）和`--source-frames-dir` |中的每个PNG（候选者的`--out-dir`必须没有） 存在）|
| `video-source-manifest` | `--clip`， `--canvas`、`--frames-report`、`--frames-dir` 和每个PNG | `--out` |
| `shadow` | `--source`和资产加载器读取的每个文件 | 帧 pngs、`shadow.png`、`shadow.asset.json` |

两个动词有一个异常。 在 `logo` 中，`--mood` 可能是文件夹自己的 `mood.png` 和
`--lettering` 可能是该文件夹自己的 `lettering.png`。 那是一张早期运行的图片，
回馈从它重新开始； 运行读取它并写回自己的像素。 任何其他
输出文件为 `--mood` 或 `--lettering` 被拒绝。 在 `correction-loop`，一个 `--out-dir`
内的run dir（默认为`<run-dir>/correction-loop`，是）仅添加到最好
候选人的运行目录副本将其排除在外。 在此之前，副本复制到
本身，直到路径太长。 一个已经包含先前循环尝试的输出目录，
最佳候选和报告是循环的，并且没有拒绝进入其中的第二个循环。

一个运行的文件夹写入，然后删除是它自己的一个新的，由`runio.new_stage`
（命名为`.<name>.<pid>-<random><suffix>`）。 这些是： `video-loop` 帧缩减为
大小保持或步态后备（`.gait-fallback-frames.<pid>-<random>`，但删除了运行
结束）； 每个动画 webp 的 PNG 帧都是从（`.<name>.webp.<pid>-<random>.frames`
WebP 旁边的，用于 `video-loop`、`video-stop`、 `video-cycle-align`、`video-sway` 和
`video-loop-repair`）； 工作文件夹 `video-frames` 键入
(`.keyed.<pid>-<random>.work`)； 和 `logo` (`.logo-work.<pid>-<random>`) 的工作文件夹。
旧固定名称之一的文件夹（`.gait-fallback-frames`、`.webp-frames`、`.keyed.work`、
`.logo-work`），无论它是否包含输入或属于任何人，都不会写入或
removed.

对照其输入的单个输出检查单个输出的动词调用相同的两个函数，
`runio.same_folder`和`runio.inside_folder`，没有自己的比较：
`background-tile`、`inspect-motion`、`scene-inspect`、`scene-render` 和 `video-sway-inspect`。 `video-sway-inspect` 现在拒绝一个 `--out-dir`，它是循环目录
在一个大写字母上拼写的一个忽略大小写的卷； 之前，它将其板子写入循环
目录中。 `video-loop-compare`、`video-loop-repair`、`video-source-manifest` 和 `shadow`
将他们的报告或输出与他们通过解析拼写的输入进行比较； 他们现在调用
`runio.refuse_overlap`，因此，在
忽略的卷上的输入的大写字母中拼写了一个报告或输出（之前，它是在输入上写的）。

<a name="2-c-external-consumers-install-from-curated-never-from-frames"></a>
## 2-C。 外部使用者从 `curated/` 安装，从不从 `frames/`

`frames/` 是提取器自己的输出。 一个人在策展视图中所做的一切 —
帧选择、播放顺序、**Pixel 编辑**、变换、删除、克隆
`curation.json` 并应用*DownStream*，不写回`frames/`。

所以一个将`frames/<state>/frame-N.png`复制到其资产中的应用程序**silent 将
未经编辑的image**发货。 没有失败：提取成功，文件存在，复制成功。
唯一的信号是一个人注意到他们的工作已经消失了。

综合回归修复了此故障模式：从 `frames/` 复制像素编辑后
不得将其视为精心策划的导出，因为它会默默地丢弃编辑。

此存储库之外的任何内容的规则：

- **STILLS/单帧** →运行`export_curated_pngs.py`，从`curated/`安装。
- **Animation** → 消费 `sprite-sheet-alpha.png` + `manifest.json`
  `compose_sprite_atlas.py` （组成已经读取 `curation.json`）。
- **never** 将其扩展到 `frames/` 除非您正在重新派生缓存本身。
- 如果一个工具必须同时接受这两个，它**prefers `curated/`并说它是哪一个它read** - 一种静音
  在两个来源之间的选择是编辑消失的方式。

在这个仓库中，compose/GIF/atlas路径已经读取`frames/` *一起使用*
`curation.json`，正确； 危险是外部复制。

<a name="3-curation-view-display-contract"></a>
## 3. 策展-视图显示契约

`serve_curation.py` 提供一台运行目录，并在 `GET /api/run` 返回运行快照。
WebView (`sprite_gen/serve/curator/*`) 正好呈现出四个契约元素
有效载荷。 **a 视图中省略其数据的任何元素是损坏的 view** —
重点是体验不会因谁推出而有所不同。

| 元素 | | 有效负载源 | 规则 |
|---|---|---|---|
| **Base 参考行** | `base-source.*` | `baseUrl`（如果不存在则为空） | 顶行，纯图像 — 没有 preview/select ui。 身份真相，总是可见的。 |
| **生成-材料芯片** | 可分辨的材料 | `states[].refs[]` — 每个 `{role, name, url}` | 每状态标头显示 * 生成的内容 ROW*。 `role ∈ {anchor, basis, guide}`，标记为 `방향 앵커`/`basis row`/`레이아웃 가이드`（I18N 密钥 `ref_<role>`）。 只有实际存在的run-dir文件出现- **EXCEPT The Anchor chip** (`anchorFrame: true`)，它是一个实时烘焙(`/api/anchor?direction=<dir>`) `<state>#<index>`，因为磁盘上的 `references/anchors/*.png` 是一个派生的缓存，在用户编辑锚帧的那一刻就过时了。 |
| **ANCHOR Frame** | 请求有`directions` 块 | `directionGroups[].anchorFrame` `{state, index, source}` + `anchorError`/`anchorErrorCode`/`anchorPending`/`anchorUrl` · `curation.anchors` | 一个被策划的实例，它是这个方向的标识，用于生成它的其他行。 `source: "picked"` = 由人工固定（帧卡 PIN 按钮 → `curation.anchors.<dir>`），`"default"` = 锚行的序列头。 锚卡带有 `앵커` 徽章（固定时着色）； 无法解析的引脚在状态栏中显示 `anchorError` 而不是静默还原 — 归档帧 (`pick-missing`) 或 ** 重新生成的 ROW** （`pick-stale-generation`：引脚带有固定行的 `state_revision`，因此重新派生的行使 PIN 变坏，而不是将其静默地指向不同的图像）。 **`anchorPending: true` 不是错误** — 尚未生成锚行（正常的中部工作状态），因此视图不能将其染色为失败。 分辨率 SSOT = `sprite_gen/curate/anchor.py`。 |
| **Pixel Grid** | **ALWAYS** 失败 | `states[].pixelScale`（≥1，从不为空） + `pixelUnfake{label,scale}` + `states[].frames[].contentBox` | **per-state** 每行refs条上的复选框； 顶部复选框是 **TOGGLE-ALL**（混合时不确定）。 仅显示，从未持久。 `pixelScale` 是一个精确的测试（最大的 k，其中帧只是均匀的 k×k 块；k=1 是微不足道的真实 - 恒等式），因此“未知网格”不存在，并且没有门户。 在像素非伪视图上：输出栅格（`fit.pixel_unfake` 上的请求比例运行，测量的 K 标记为 `auto`）。 在原始（普通）视图上：**Final 对应 Grid** — 绿色，一格 = 一个结果像素。 （`frames-manifest input_grids` 中的第 1 阶段切割晶格仅保持诊断功能。）身份网格 (k=1) 是一个真正的网格，而不是缺失的网格——密度是事实的属性，而不是隐藏控件的原因。 |
| **方向组** | 请求有`directions` 区块| `directionGroups[]` — `{direction, anchor, states, anchorFrame, anchorError}` + 镜像条目 `{direction, mirrorOf}` | 状态渲染每个方向的分组，首先使用方向锚（标识 `방향 앵커`）； 镜像方向呈现为信息条（`<src> 런타임 미러 — 생성 없음`），从不默默地缺少行。 在没有块的情况下运行保持平面请求顺序。 |
| **ORIGINAL-QUALITY TOGGLE** | **ALWAYS** — 每一行都有控制 | `states[].frames[].plainUrl` + `fitPixelUnfake` | **per-state** 每行refs条上的复选框+缩放模式（相同的契约，没有每个表面门控）。 双行：ON = 规范 `frame-N.png`，OFF = `plainUrl`（高分辨率 `orig/` 否则 `.plain.png`） — A **SOURCE** 交换机，每个状态持续存在。 无双行： on = 显示渲染器通过测量网格 `pixelScale` 重新量化（与网格叠加绘制的相同 k ——基于网格的像素非假；k=1 是身份），一个 **Display lens**，从未持久（持久化会使烘焙解析器需要一个不存在的`.plain`变体）。 右上方的复选框是一个 toggle-all（混合时是不确定的）。 |

`GET /api/run` payload — 下面的显示相关子集（完整快照，
包括非显示字段，如 `states[].action`，由
`build_run_state`):

```jsonc
{
  "characterId": "demo-hero",
  "runDir": "<abs path>",
  "baseUrl": "/run/base-source.png",        // base reference row; null when no base-source.*
  "cell": { "width": 256, "height": 256 },
  "pixelUnfake": { "logicalHeight": 48, "scale": 5, "source": "request", "label": "48px" },
                                            // or { "source": "auto", "label": "auto", "scale": <min measured k, ≥1> } — never null
  "fitPixelUnfake": true,                   // request opted into the deterministic pixel-unfake path
  "runRevision": "9f3c1a0b7e2d4c58",         // frame-content fingerprint of this generation; POST /api/curation echoes it (stale ⇒ 409)
  "hasAtlas": true,
  "iso": null,                               // sibling meta.json iso tile/anchor → ground-grid overlay
  "lang": "ko",
  "schemaVersion": 1,
  "states": [
    {
      "name": "down_walk",
      "pixelScale": 5,                       // request scale, or exact measured k — always ≥1, never null (k=1 = identity)
      "refs": [                              // generation-material chips
        { "role": "anchor", "name": "down_idle#2 · picked",  // live bake of the curated anchor frame
          "url": "/api/anchor?direction=down&v=9f3c1a0b7e2d4c58", "anchorFrame": true },
        { "role": "guide",  "name": "down_walk.png", "url": "/run/references/layout-guides/down_walk.png" }
      ],
      "fps": 8, "loop": true, "requestFrames": 6, "extractOk": true,
      "frames": [
        { "index": 0, "url": "/frames/down_walk/frame-0.png",
          "plainUrl": "/frames/down_walk/orig/frame-0.png",    // hi-res orig/ twin (else cell-sized .plain.png); present ⇒ toggle available
          "present": true, "label": "step-1",
          "size": [256, 256], "contentSize": [120, 210] }      // contentSize = alpha bbox, for size-parity review
      ]
    }
  ],
  "contract": { "base": true, "refs": true, "refsStates": 1, "grid": true, "sourceless": false },
                                            // self-report (§3): grid is always true (measurement cannot fail); sourceless=true when base+refs are both absent → server warns at startup
  "curation": { /* current sidecar snapshot, or empty */ }
}
```

`pixelUnfake.scale`组装成`cell.height // fit.logical_height`（整数），所以
示例的 `256 // 48 = 5`（不是5.33 - 楼层）；`label`是`"<logical_height>px"`和
`logicalHeight` 回声 `fit.logical_height`。 `states[].pixelScale` 镜像
在 `fit.pixel_unfake` 运行上进行缩放，或在
运行没有像素非假契约（import/plain)，或 `null` 当一排的音高不能
被衡量。 实际运行通常比这个合成 256 示例更小——
合成夹具锚是 `cell 56 / logical 48 → 56 // 48 = 1`。

显示不变式（由服务器强制，而不是由启动代理强制）：

- 基本行、芯片、网格和切换都是 ** 派生自 run-dir Files** —
  代理无法“忘记”设置它们。 如果源文件缺失，则元素是
  根本不存在； 没有每个代理的造型步骤出错。
- `contentSize` (alpha bbox) 被暴露，因此审阅者可以在一行中发现尺寸奇偶校验漂移
  而无需打开每一帧。
- 独立图片候选策划（图标/徽标/草稿 — 不是精灵）和
  WebView 交互模型 (select/reorder/transform, `curation.json` 模式，
  多代理启动规则）直播 [`curation.md`](curation.md)； 本节仅拥有上面的四个显示契约元素
  。

<a name="4-import-run-source-rule---pngs-dir"></a>
## 4. 导入运行源规则 (`--pngs-dir`)

导入的运行（单独的 pngs 的文件夹，没有生成管道）必须到达
**SAME** 显示契约为实运行：基准参考行和每个状态
世代材料芯片。 进口商将源材料视为一流的，而不是
只是框架。

`unpack_atlas_run.py --pngs-dir <dir>` 接受的导入文件夹布局：

```text
pngs/
  _base/<any>.png            # optional — identity/base image for the whole set
  <group-a>/                 # one subfolder = one curator row (state)
    1-name.png               # frames; numeric prefix sets play order
    2-name.png
    _refs/                   # optional — this row's generation material
      anchor-<name>.png      #   role = direction anchor
      basis-<name>.png       #   role = basis row
      guide-<name>.png       #   role = layout guide
  <group-b>/ ...
  meta.json                  # optional — human labels + iso tile/anchor (§3 grid overlay)
```

映射到运行目录（因此两个视图代码路径解析相同）：

- `pngs/_base/<img>` → `base-source.png` → 驱动基本参考行 (`baseUrl`)。
- `pngs/<group>/<frames>.png` → `frames/<group>/frame-N.png` → 行的帧。
- `pngs/<group>/_refs/<role>-<name>.png` → `references/imported/<group>/<role>-<name>.png`
  → 行的世代材料芯片。 角色是文件名前缀和 **must** be
  `anchor` / `basis` / `guide`（与`curation.IMPORTED_REF_ROLES`拥有的词汇量同§3相同）。
  带有任何其他前缀的 `_refs` 文件 输入错误 输入：导入器 **FAILS Loud**
  （列出有问题的文件） — 它从未默默地将未知角色重新标记为 `guide`。

`serve_curation.py` 的 `_state_refs` 解析 `raw/` 锚的芯片，进行实际运行
和 `references/imported/<group>/` 用于进口运行 — 一芯片词汇表
来源，相同的渲染。 `_base`/`_refs` 导入仍有效（仅限帧，
没有基本行，没有芯片），但随后视图诚实地显示“没有源材料”
而不是不同的体验。

**`--force` 重新导入是一个写入器隔离的、回滚安全的读写器原子重建.** IT
验证所有输入，将新运行构建到一个暂存目录中，然后通过
运行目录发布它。 A **successful** 重新导入反映 **ONLY** 当前输入 — 删除
`_base`/`_refs` 源和重新导入无陈旧 `base-source.png` /
`references/imported/*` (`unpack-source.json`) 和所服务的视图
从不不同意 (Idempotency/SSoT: 结果永远不会取决于之前的退出状态)。
A **Failed 或 Invalid** 重新导入（例如，一个错误的 `_refs` 角色）离开了先前的运行
**BYTE-INTACT** — 它永远不会被清除，然后失败（写入侧原子性：重建完全
成功或回滚）。 该发布将运行目录单写入器锁定在
位置，因此并发 **Writer** 不能抢占（写入器隔离）。

**AN 导入从不触及其输入。** 输入 — `--pngs-dir`、`--atlas`、 `--manifest`，
atlas a 清单名称，以及 `--pngs-dir` 中读取的内容（每个帧，`_base` 图像，
`_refs` png 和 `meta.json`，以及它读取的每个文件夹），其中任何一个可能是一个链接 —
是运行目录 它，通过它里面的任何东西，或者在
之前拒绝它被拒绝任何东西，无论有没有`--force`：一个发布取代了运行目录的整个先前内容
条目 链接作为一个链接，所以一条通过一次的路径中断 - 运行将
否则会被写入其输入。 系统打开的方式遵循输入
(`runio.follow_path`)：其路径为绝对但从未解析或折叠，
一次的条目 - 每个链接（一个 Windows 目录连接 算一）和它查找的每个文件夹，
包括一个后来的 `..` 再次离开的文件夹。 refusal 命名了它在运行目录中通过
的第一个条目，并且链接循环被名称拒绝。 仅通过
运行目录本身 (`run/../incoming`) 的路径不会被拒绝：运行目录保持在其内容
被替换时。 一旦找到所有内容，就会检查在 `--pngs-dir` 中找到的内容，并且是
在拒绝中找到的名称。 文件夹按真实路径和文件
身份（`runio.same_folder`，`runio.inside_folder`）进行比较，因此
不敏感卷上的链接或第二个拼写是相同的 文件夹。 运行是在自己的
旁边的一个暂存文件夹中构建的，先前的内容被移到它自己的备份文件夹中
(`runio.new_stage`: `.<name>.<pid>-<random>.sg-staging`, `.sg-backup.<pid>-<random>`). A folder
中，该文件夹中已经有一个暂存或备份名称、一个输入或任何人 else 的，永远不会被重用或删除：
除了这两个文件夹之外，运行只删除它替换的先前内容，失败的发布
将每个先前的文件放回去。 run dir 的单写入锁是条目 `.sprite-gen.lock` 本身
（`runio.acquire_run_dir_lock`，每个写入者）：链接或该名称的文件夹按名称拒绝，并且
从未跟踪、读取或删除，因此回收旧锁只会删除过时的锁文件。 运行
携带运行目录的名称 (`character.id`) 和路径 (`frames-manifest.json` `run_dir`)，从不
暂存文件夹的。

> **Reader 隔离（命名策略：reader/writer 锁定）。** 每次操作
> 重新发布帧 — `--force` 重新导入 **AND** A 重新提取（`extract` 构建为
> 暂存dir，然后交换`frames/`到位） — 持有运行目录的*exclusive*发布
> 在交换周围锁定（一个边车`.<name>.sg-rwlock` `flock`，`runio.publish_guard`），同时
> `serve_curation` 读取（`/api/run` **AND** run-dir 文件请求）匹配下的匹配
> *Shared* 读锁 (`runio.read_guard`)。 所以一个服务于同一运行目录的网络视图
> 同时始终看到 **Complete 旧或新 Snapshot** —
> 从来没有半发布的（old/new-mixed 或丢失文件）状态，也永远不会是瞬态的
> `HTTP 500`。 阅读器仅用于简短交换。 rwlock 是一个侧车（旁边
> 运行目录），因此它在内容交换中幸存下来，并且永远不会发布。 其中 `fcntl`
> 不可用或无法创建 Sidecar，保护 **FAILS Loud** (raises)
> `runio.RWLockUnavailable`) 而不是降级到 no-op: no-op 将是故障转移
> 这让读取交易中的规范真理发生了变化（读者可以观察到
> 半发布的运行），隔离契约仅允许使用故障转移
> 当它保持可观察时 **并且不会改变规范的真理**。 管道运行
> 平台与 `fcntl` 咨询锁(macOS/Linux); 没有他们的平台拒绝
> publish/read 而不是默默地服务部分运行。
>
> 策展 **write** (`POST /api/curation`) 采用相同的独占发布锁，所以
> a `select`/`reorder`/`transform` 自动保存通过并行重新导入进行串行化； 和
> 后必须回显 `runRevision`（帧内容指纹）它加载的 -
> 来自不同运行生成的帖子是 **REJECTED** (`HTTP 409`)。 因此，仍处于预重新导入（或预重新提取）运行的 WebView 中的陈旧自动保存
> 永远无法将旧的
> selections/transforms 应用到新帧， **even 当重新导入保持相同状态
> names** 但交换候选图像（一致性 - 运行身份，而不仅仅是状态
> membership).
>
> **加载** 侧面是行单位： `run_revision` 即使这种错位，每一行 `revision`（原材料段
> 指纹，`curation.state_revision`）是当前前缀，则保持其行管理 - 甚至选择相同的原始
> 即使新发动机被治愈，选择也将继续存在。 如果有一行要丢弃 `/api/run` 关系
> `curationDropped` 的 WebView 横幅中报告（没有安静的倦怠）。 加载不写任何东西
> - 原始文本保持完整，并且在实际覆盖的那一刻，作者将其保留为
> `curation.stale-<hash>.json`。
> 스키마/규칙 详情： [`curation.md`](curation.md).

<a name="5-conformance-status"></a>
## 5. 一致性状态

今天所有的四个契约都由发货脚本强制执行：

- 舞台表 (§1)、文件夹树 (§2) 和基行/芯片/网格元素 §3.
- “关=原始质量”切换（§3）：提取物写出高分辨率`orig/`双胞胎
  View 偏爱，所以 PP-OFF 是清晰的； 小区大小的 `.plain.png` 用于 `compose`
  烘焙。 规范 `frame-N.png` 字节不变（确定性 — 已验证
  字节相同的英雄 v6/v7 的再提取）。
- `--pngs-dir` `_base`/`_refs` 嵌入（§4）：导入的运行达到相同的基数
  行 + 筹码作为真实运行。
- 视图合同自我报告 (§3)：serve_curation 记录 base/refs/grid 覆盖范围
  启动和警告无源视图。

在三个视图上验证端到端 — HERO V6 (`base=yes refs=12/12 grid=yes`)，
合成夹具（`refs=36/36`、anchor/basis/guide 芯片跨 down/side/up）和
全面的 `_base`+`_refs` 导入 - 以及发出警告的无源运行。

<a name="6-failed-extract-is-atomic--no-partial-generation-in-frames"></a>
## 6.失败的提取是原子的——`frames/`中没有部分生成

规范的 `frames/` 只持有 **COMPLETE** 的生成。 失败的提取物——
**first** 提取上的 *or* 重新提取 — 发布 **Nothing** 到 `frames/`
（严格的全代原子性：操作完全成功或离开规范状态
未触及）。 失败的重新提取还保留了先前完整的
字节完整，并且帧发布在 `publish_guard` (§4) 下保持阅读器原子。

每状态故障信号为 **NOT** 丢弃 — 写 **OUTSIDE** `frames/` 作为
`extract-failure.json` 在 run-dir 根中，因此它保持可观察（没有静默回退），而
仍然驱动自动校正循环：

- `extract-failure.json` 持有运行当前未解析的每个状态的 **UNION
  故障** — `ok:false`，每个状态 `errors`/`warnings` — CLI 退出 `1`。
- **A自动校正Loop**消耗它：`inspect._manifest_state_notes`读取
  `errors` 来自 `extract-failure.json` （与已发布的
  `frames/frames-manifest.json` 行）驱动检查 → 分数 → 校正-提示 →
  再生。 因此，错误驱动的再生保持其 * 状态失败，而 WHY* 信号
  尽管 `frames/` 只有完整的几代人。
- 证据保持 **PER State**，因为子集 `--states` 提取（正式
  单行/自动校正路径）仅确定其目标状态的结果：
  删除成功的目标状态，失败的目标状态被（重新）记录，并且状态
  尝试没有触及保持他们之前的失败。 所以 `walk` 的成功永远不会抹去
  未解析的 `idle` 故障和 `idle` 故障不会覆盖 `walk` 之一。 文件是
  仅在 **NO** 的每个状态故障仍然存在时才删除（一致性 - 永远不要重新标记一个现在良好的状态
  状态，永远不要默默地放弃一个仍然破碎的人）。
- 推进两个规范曲面是 **one Transaction**: `extract` 掉期 `frames/`
  和 (RE)writes/removes `extract-failure.json` 在单个 `publish_guard` 下，滚动
  **BOTHZ** 在任何 **IN-PROCESS ** I/O 故障（引发异常）
  永远不会在陈旧的失败记录旁边看到新一代。 将它们结合起来的读者
  （`inspect` / 校正环路，通过 `inspect_run`） 保存匹配的 `read_guard`
  全读。 （此回滚涵盖了引发的异常；硬 **PROCESS KILL** 是
  已知的耐用性差距 - 请参阅第 7 节中的保证边界。）
- A **Complete ** 超出 JSON 模式：A 成品消费者
  (`compose_*` / `export_pngs`/`preview`) 调用 `extract.require_frames_manifest`，
  `serve_curation`/`inspect` 调用 `extract.load_consistent_frames_manifest`，验证
  清单与物理帧树和请求一致 - 每个请求状态都具有
  一行，没有物理帧 dir 是孤立的 manifest 和 磁盘上存在每一行的规范
  帧。 `{"ok":true,"rows":[]}` 在实帧、删除的帧或带有
  **no** 清单的帧（一个孤立的，与新鲜的脚手架不同） 大声失败； `compose_gif` /
  `export_pngs` 在缺少的选定帧上同样失败，而不是静默跳过它。 一个完全没有生成（没有清单，没有帧）的运行
  仍然服务于 request/state 支架。
- A **CORRUPT** 规范记录在 **EVERY** 路径上响亮 *AND* 每个读者。
  提取子集的子集种子+commit、`inspect._manifest_state_notes` 和每个
  成品消费者（`compose_atlas` / `compose_cycle` / `compose_gif` /
  `export_pngs`/`preview`通过`extract.require_frames_manifest`和`serve_curation`通过
  `extract.load_frames_manifest`）通过共享类型化加载器
  (`extract.load_frames_manifest` / `load_failure_evidence`) 拒绝不可读的 /
  不可解析/破碎的模式记录（必须是 `dict`；`errors`/`warnings`/`rows` 列表
  条目为非空字符串/`state` 对象；帧清单必须为 `ok:true`、
  失败证据 `ok:false` 与非空的 `state` 范围 `errors`）而不是将其视为
  空。 缺席仍然返回空（尚未生成的运行）； 只有现有但破碎的
  记录失败。 静默地将损坏的 `extract-failure.json` 读取为“无故障”，或损坏的
  `frames/frames-manifest.json` 为“无前行”（然后发布
  的不完整清单 不同意携带的框架树），这正是
  禁止的无沉默后备冲突。 损坏的先前清单失败 子集重新提取大声 **BEFORE** 它对
  进行任何操作，因此上一代保持字节完整。
- `compose_atlas` 需要一个完整的代：如果
  `frames/frames-manifest.json` 不存在（未发布的提取失败）并拒绝
  非 `ok` 清单，因此部分永远不会成为 Atlas。

管理视图允许使用 **NO Generation**（无 `frames/`，无清单）：
`serve_curation` 回落到空行集，`curation.run_revision` 处理缺失的
清单为空指纹，因此该视图显示 request/state 支架而不是
错误。 物理帧 *without* 清单是孤儿，而不是支架 — 声音失败
（参见上面的完整一代子弹）。

<a name="7-guarantee-boundary--atomicity--concurrency-honest-scope"></a>
## 7. 保证边界 — 原子性和并发性（诚实范围）

为了避免声称保证代码没有提供（没有静默回退），这就是
run-dir 的原子性和并发保证的边界。 什么是 **IN 力量今天 **：

- **in-process 事务回滚.** `frames/` + `extract-failure.json` 提交 (§6) 和
  `--force` 重新导入发布（§4）在任何引发的异常上回滚，留下先前的异常
  生成字节完整。 `atomic_write_text` / `os.replace` 使每个文件写入无撕裂。
  `atomic_write_set` 将相同的机制扩展到 **SET**
  一起 — 层烘焙的工作表、清单和命名它们的报告：一切都是
  在任何东西被重命名之前分阶段进行，因此在 Publishing 中的任何内容都没有发布错误
  （重命名之间的 `SIGKILL` 不在范围内）。
- **读者隔离。** 出版物拥有独家 `publish_guard` 为其交换； 读者
  看到一个完整的旧或新快照，从不混合（§4）。 在不可用的情况下，
  GUARD **FAILS Loud** (`RWLockUnavailable`) 的无声无操作。 每一代成品
  消费者对并发 extract/import 的命名隔离策略恰好 发布：
  - **Shared `read_guard`** 包裹整个清单 + 策展 + 帧读取 —
    `serve_curation` (`/api/run` + 静态), `inspect`、`preview`、RUN-DIR `compose_gif`、
    `compose_cycle`。 它们仅用于简短交换，然后读取完整的一代。
  - **Writer Exclusion** 通过 RUN-DIR 单写入锁 (`acquire_run_dir_lock`) —
    `compose_atlas`，`export_pngs`。 它们与提取器编写器序列化，因此它们根本不会与
    重叠发布。
  仅调用清单门但随后读取帧树的消费者无防护的消费者将
  留下一个 toctou 窗口； 完整的读取必须在策略中。
- **Cross-Process 单写器.** `.sprite-gen.lock` 一秒钟 **PROCESS** 写
  相同的运行目录（拒绝该名称的链接或文件夹，从未遵循：§4）。 一个进程
  只删除它所做的非常锁定条目，或者判断陈旧以回收，并且只有在它仍然持有
  的情况下 - 相同的设备、inode 和内容，并且 `release_run_dir_lock` 撤回 lock的退出
  清理——在运行、恢复和删除运行目录中的内核锁上的条目
  本身，因此在一台主机上的 sprite-gen 进程中，在锁定文件夹的文件系统中，
  既没有释放作家的退出，也没有移除另一位作家同时取下的锁。 只有当该进程在该主机上结束时才会回收
  命名其持有人的 pid 的锁，在没有
  的情况下询问：信号 0 在 posix 上； 在Windows上，`os.kill(pid, 0)`是`CTRL_C_EVENT` — 到
  控制台的Ctrl+C — 打开该进程仅查看是否已结束，以及无法打开的进程（a
  系统或其他用户的进程）算作活着，从不死。 删除
  和 hold 属于进入的过程：一个 hold 绑定到 pid 上，因此
  分叉的子项永远不会重新进入、释放或移除其父锁并被它拒绝 任何
  其他作家。 在 `os.register_at_fork` 存在的地方，一个孩子忘记了它的父级的持有并退出了
  清理，并关闭了在 fork 和父级的运行目录的内核锁描述符的副本
  从不锁定描述符 Python fork 在录制之前可能已经复制了：在读取分叉计数和记录描述符之间运行
  钩子的分叉（在任何线程上，一个信号处理程序
  包含同一线程）使父打开另一个，而父节点打开，而另一个
  线程的 fork 已经运行了钩子尚未返回 - 它等待该 fork，并且大声失败
  十秒后仍在进行标记时。 以这种方式失败的版本保持了它的
  锁：该进程可以再次释放它，并且它的退出清理仍在尝试（当它
  结束时留下的条目是死角持有者，由下一个作者回收）。 父级在将其从记录中取出之前解锁
  描述符，即使有异常跳过了第一个解锁。 所以一个
  holder 在该内核锁中被杀死，或者被异常抛出，让
  python 的 fork hooks 运行并且不会返回到代码中的 fork 中断。 除三个边界外，本段中的每个保证
  都成立。 一个由 C 代码分叉的子，跳过 Python 的 fork
  钩子：pid 检查仍然阻止它删除或重新输入父锁，但它保留了任何
  内核锁 描述它继承到结束或执行，作家等待它。 一个子分叉
  在一个信号处理程序中，从处理程序返回并继续信号中断：它
  是父流的副本，因此锁无法从父级中分辨出它 - 总是有 一个字节码
  辅助者的最后一次检查和系统之间的边界称之为 Guards。 在锁助手内它可以
  删除任何锁名的东西，同时包括另一个写入的锁，并且在使用锁
  之后，它继续写运行目录作为父级； 这样的孩子不能返回使用
  锁（来电者的契约）的代码。 一个信号处理程序在 Runio 的 fork hooks 中引发的异常：
  cpython 报告它并继续进行分叉，因此 fork 可能会被打开其
  内核锁的父级看不见，或者留下一个标记，使进程的其他线程如上失败。 管道的
  **one 工作人员拥有一个字符 folder** 规则（§2，SKILL.md）
  是什么 首先排除同一运行目录上的并发写入器。 故意允许同一个进程
  重新输入，因此一位解释器可以运行准备→提取→在
  sequence.

中撰写什么是**intentional 适用于此本地单用户可重新运行的工具的 scope** ，因此
未在此声明（一个决定，而不是延迟：维护者 2026-07-12）：

- **工艺杀灭的耐久性。** a hard `SIGKILL` ** 提交的重命名步骤可以将
  新一代留在陈旧的 `extract-failure.json` plus 孤儿 `.sg-backup`。 这是 **不是
  静默腐败 **：一致性门 (§6) 捕获混合状态并大声失败，以及
  重新运行修复 它（下一个提取物的清理核对剩下的 `.sg-backup` / `.sg-staging`）。
  a journal / self-heal replay 协议会自动修复它，但那是数据库级的
  本地精灵管理工具不需要的耐用性 — observable-fail-loud + re-run 是
  刻意的设计。 in-process rollback（上图）仍然涵盖了每个引发的异常情况。
- **线程级写隔离。** `.sprite-gen.lock` 重新输入每个进程，而不是每个
  线程。 这是一条 **non-scenario** 在管道的单一工人拥有一文件夹规则下（§2，
  SKILL.md）：同一运行目录上的并发写入器已被排除，且进程相同
  重新输入是 *Intended* 路径，供一名解释器运行 → 提取 → 以
  序列组合。 线程感知的每次运行互斥锁对于多线程服务器主机很重要，
  不是这个工具。

都是故意的边界，而不是 todos； §4/§6 的原子性权利要求适用于上述过程中的
案例，并不与此相矛盾。 如果 sprite-gen 作为多用户或服务器
服务重新归属，请在此处重新访问。

<a name="related"></a>
## 相关文档

- [`../SKILL.md`](../SKILL.md) — 行为契约（工作流程、基锁门、运行时契约）
- [`architecture.md`](architecture.md) — 代码如何实现这些契约（阶段内部、锁、提取、像素不假 路径）
- [`curation.md`](curation.md) — WebView交互模型，`curation.json`模式，独立 图像候选路径、多代理启动规则
- [`recolor.md`](recolor.md) — 调色板-交换烘焙 (`variants/`), 报告模式, 配色采用
- [`pixel-unfake.md`](pixel-unfake.md) — `fit`/`pixel_unfake` 行为 + 纯双烘焙决策
- [`directional-anchor-workflow.md`](directional-anchor-workflow.md) — directional/45° 命名`raw/` 锚点的锚链 §3 分解为芯片
