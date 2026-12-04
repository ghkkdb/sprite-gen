<a name="comparing-delivered-loops"></a>
# 比较传递的循环

`video-loop-compare` 读取 **FINAL 条带和 Metadata**，包括任何
`video-sway` 变化。 循环报告提供出处； 它的 Seam 分数和
传递状态不描述后来的像素，也从未用作比较分数。

```bash
sprite-gen video-loop-compare \
  --baseline-strip current.strip.png --baseline-meta current.strip.json \
  --baseline-report current.loop.json \
  --candidate-strip final.strip.png --candidate-meta final.strip.json \
  --candidate-report candidate.loop.json --report comparison.json
```

所有输入都是只读的。 出口 0 表示产生了比较，包括
`unknown` 判决。 无效的 JSON、image/metadata 几何分歧、空的
帧、无效的数字定时和 I/O 故障是错误的，退出为非零。
输出不能覆盖输入。 写入 `--report` 的 JSON 也是
打印到 STDOUT 的。

<a name="report-contract"></a>
## 合同

报告有 `kind: "sprite-gen-video-loop-comparison"`，`schema_version: 1`
and `metric_version: "same-sample-defects-v1"`.

| 字段 | 含义 |
|---|---|
| `verdict` | `improved`, `non_regressing`, `regressed`, or `unknown` |
| `reasons` | 机器可读代码 判决； 输入特定的原因从 `baseline:` 或 `candidate:` |
| `baseline` 开始， `candidate` | 实际伪影、解码像素、帧数、单元大小、时序、源切割、生产者和跟随存在 |
| `<side>.artifacts.{strip,meta,report}.{sha256,bytes}` | SHA-256 和每个 **ORIGINAL 文件的 BYTES** 的大小； json空白是显着的|
| `<side>.pixels_sha256` | SHA-256 的有序解码 RGBA 小区字节 |
| `measurement_engine.implementation_sha256` | 进行测量的视频、键控、重采样、GIF 和 CLI 代码的指纹 |
| `axes.<axis>` | `baseline`， `candidate`、`comparable`、`reason`、`status` 用于该轴 |
| `limits` | 比较不建立 |

冻结要上传的字节 比较，然后上传
那些精确的字节。 应用程序将其摘要绑定到其主动修订中，
在激活前再次检查该修订，并拥有其接受决定。
自动替换结果的应用程序应接受 **ONLY
`improved`**。 修订 ID、数据库事务和计费在
引擎之外。 比较器错误必须保持错误； 不允许在旧接缝分数上采用
候选人。

<a name="what-v1-can-order"></a>
## 什么V1 可以订购

该订单故意限制在**相同的原始
采样时间、播放时间、作物和 规模**。 `video-loop` 记录
在 `source` 中订购的原始键控 PNG 序列哈希、计数和 FPS 以及
`source_cut` 条带元数据。 在清理、
大小保持和锚定之前读取源标识。 条带建设者记录其实际的 `sample_indices`
和 `source_rect`； 脚锚没有固定的源矩形。

比较器要求双方一致的源证据。 它不会
重新生成基线，从文件系统路径中推断出处，旋转一个循环，
重新采样时间，对齐每个主体以删除其 bob，或分配一个脚的身份
剪影峰。 一个不同的切割，一个没有经过验证的
源映射、遗留证据、missing/inconsistent 定时或未经验证的
坐标的循环对齐的条带返回 `unknown`。 因此，具有不同接缝比
分母的不同切口永远不会按这些比率进行排名。

对于可比输入，每帧的 `dark_excess`、`outline_loss` 和
`partial_excess` 是根据其两个实际的最终邻居测量的
`rife.smear`。 逐帧对正的过剩进行比较，而不会使
得到一个更差的帧。 接缝是预乘
RGBA 与共享本机单元画布的平均绝对差，也每秒报告。 恶化的
分量产生 `regressed`； 没有构造加权总分。

一个改进还需要 **BYTE 相同的 alpha 覆盖在每个
sample**。 这证明了剪影的姿势、鲍勃和尺寸
的保存，而不会做出更少的运动更好的美学假设。 更改了
覆盖率，没有测量回归是 `unknown`：V1 无法证明
脚、毛发或软部件的预期变形。 这是一个限制，而不是
请求以保持每一帧的静止。 相等的像素和时序是
`non_regressing`，从不 `improved`。 非回归仅描述这些轴，
不是图纸的整体质量。

颜色更改必须限制在以前共享的
插值策略（`smear` 或 `outline`）的帧中，并且这些更改的帧现在必须
传递它。 其他图纸保持字节相同。
平整彩色动画获得的较小接缝是不够的：它返回
`changed-unfaulted-drawings-unverified`。 剩余插值故障返回
`interpolation-fault-remains`。 这些是 `unknown`，除非另一个可比较的
轴已经证明了回归。

`body_motion` 重用 `video-sway` 的公共身体跟踪器。
`top_band_motion` 是现有的轮廓顶部观测，它可能遵循
的附件而不是头部。 两者都是描述性的； 减少他们的运动
没有被评为改进。 刚性比例抽水不是从
改变的轮廓边界框推断出来的。

自动和固定步态削减发射 `gait.status: "unverified"` 以
`reason: "own-foot-contacts-not-identified"`、切割本地轮廓信号和
任何现有搜索 屏幕。 这些信号既不识别角色的
自己的脚，也不能证明两个交替的触点。 比较相同的源样本
保留了它们的相对相位； 它不证明源是
正确的步态周期。

常见原因代码包括 `identical-pixels-and-timing`、
`measured-defect-reduced-with-motion-preserved`, `no-measured-defect-improvement`,
`different-source-samples-phase-unverified`, `different-timing`,
`spatial-basis-unverified`, `changed-coverage-pose-preservation-unverified`,
`changed-unfaulted-drawings-unverified`, `interpolation-fault-remains`,
`<axis>:regressed`，以及输入前缀 `source-provenance-missing`，
`source-provenance-invalid`, `source-provenance-inconsistent`,
`source-report-unverified`, `source-samples-unverified`,
`source-geometry-invalid`, `source-geometry-inconsistent`,
`source-timing-inconsistent`, `aligned-source-phase-unverified`,
`loop-playback-unverified`, `timing-missing`, `cycle-duration-missing`,
`timing-inconsistent`, `nonuniform-timing-unsupported`.

看 [循环修复](loop-repair.md) 对于提案拒绝和插值
质量范围，以及 [VIDEO 管道 ](video-pipeline.md) 用于处理阶段。

<a name="restoring-the-active-cut-from-source"></a>
## 从源端恢复活动切割

`video-loop-repair` 为一个损坏的内部单元提供单独的输出。
它保留了切割、元数据、正常单元格、边界单元和实际的 GIF/WebP
计划。 不调用插值。 此操作有自己的契约：
维修报告 `schema_version: 4`，比较 `schema_version: 6`，
`metric_version: source-restoration-v5`、`policy_version: key-protected-source-copy-one-step-cap-jump-ghost-guard-v1`、`scope: processing-defect-restoration` 和 `operation: restore_active_cut`。上面的第一版比较指标继续适用。较早版本采用各自的契约：
`source-restoration-v4` (2.40.0 – 2.43.0) 在没有 [ 的情况下制作了相同的单元格
GUARZ](#the-ghost-guard)，因此它可以将拍摄的幽灵带回切割
给它的地方； `source-restoration-v3` (2.39.0) 也接受了它没有 [The
跳跃守卫 ](#the-jump-guard)； 和两个未发布的草稿，`source-restoration-v1`
和 `-v2`，复制了整个源单元，并且从未封顶一个像素。 他们的证据
和收据被拒绝，永远不要读作 V5：给
`video-loop-compare` 的 V4 维修报告是一个输入错误，基线带有一个请求
V4 收据在其循环报告中共享 `unknown`、
`restoration-receipt-policy-unsupported`。 原点本身仍然是一个有效的
第一个请求。 恢复单元的像素与 V4 中的一样； 提案 ID 使用版本更改
。

<a name="what-a-restored-cell-is"></a>
### 什么是恢复的单元格在目标单元中的

，与源不同的像素和
相同的源时间成为源的像素， **unless 源的像素
将提高关键色护罩在那里**。 这样的地方是两种之一。

- **a 超一步。** 一个单元是其源帧的重采样，
  混合两种颜色都可以给出 其上的颜色
  ([VIDEO Pipeline](video-pipeline.md), "Cells")。 源的单元格是
  正好比bar上的一步和没有可见的源像素的颜色混合
  ，源的像素与键控通道一起写入一个
  步骤 下部（绿色：`G - 1`；洋红色：`R - 1` 和 `B - 1`）。 它的覆盖率和
  其其他通道是源的。
- **ANYTHING ELSE** 保留交付的像素：
  下的一个过量的源像素 材料，或溢出
  键控），并使多余的部分比一步深。

输出的每个其他像素都是原点的整个 RGBA 或该位置的
源：没有从另一个
帧中混合、移动或借用任何内容，以及 隐藏在零覆盖下的颜色永远不会获得覆盖。

```text
K(p)       = alpha(p) x max(0, key hue excess(p) - 8)        whole numbers
window(p)  = the source pixels the resample mixed the cell's colour at p from
differing  = places where the origin's cell and the source's differ in RGBA
raised     = differing places where K(source) > K(origin)
capped     = raised places where key hue excess(source) = 9
             and K(q) = 0 for every q in window(p)
protected  = raised places that are not capped
copied     = differing places that are not raised
output(p)  = source(p) where copied,
             source(p) with the keyed channels one lower where capped,
             origin(p) everywhere else
```

`K` 是 `axes.key_colour` 的 alpha 加权过量的 255 倍，具有相同的
全溢出条和相同的色调测试（绿色： `G - max(R, B)`；洋红色：
`min(R, B) - G`），所以黄色、青色、红色和蓝色不是关键的色调。
窗口是重新采样器自己的 (`sprite_gen/util/resample.py`, `mix_windows`),
读取清理、斜坡和裁剪的源帧 重新采样
从。 框架大小的单元格是副本，因此其中没有任何东西是多余的。
面罩由引擎从实际文件中制作，没有手动
输入：无扩张、模糊、按键清理或调谐。 当没有升高时
输出是整个源单元。

一个步骤是最小的全数通道可以改变。 它限制了什么帽子
对像素执行； 它没有说更深的帽子看起来是正确的，没有一个是
应用。 明亮的接缝，例如绿色钥匙或红色下的黄色与青色相遇
在洋红色下遇到蓝色，在酒吧上远处混合，是一种真实的颜色
图片：加上它会画一条比任一侧更暗的线。 那个
一般重采样没有改变，没有上限； 只有这个操作，
知道钥匙和两张照片，都知道。

** 输出的覆盖范围必须是每个像素处的源的覆盖范围。** 一个有盖的像素
有源的阿尔法。 受保护的地方在原点中有另一个 alpha
比在源中，保留交付的像素将保持轮廓
source 没有，因此提议以 `status: unknown` 结尾，
`common_failure: false`，原因 `protected-pixel-alpha-conflict` 和空
`outputs`。 什么都没有写。 它使用了该提案的尝试； 下一个
可以尝试独立提案。 没有复制和没有封顶的地方的目标
`no-unprotected-source-pixel` 的结尾方式相同。 没有受保护的像素
放弃通过候选人通过，无论他们很少。

<a name="the-origin"></a>
### 起源

恢复需要三组文件，每次调用都重新读取和散列：

| 输入 | 是什么 |
|---|---|
| 源 | 剪辑、画布、订购键控 PNG、提取报告及其清单 |
| 原产地 | 五个循环文件 **FIRST** 恢复此循环 |
| 基线 | 现已激活的五个循环文件现在激活 |

在第一个请求上 原点是基线：将相同的五个文件传递两次。
在通过候选后，下一个请求传递了五个文件作为
基线和 ** 与之前的 ** 相同的原点。 原点是必需的，并且是
从基线中从未猜出过。 应用程序记录源的对象密钥
并在第一个请求中进行消解，并从那时起提供这些字节；
原点是重新计算的证据，而不是活动结果的第二个副本。

首先保留实际的剪辑、画布、键控 PNG 和提取报告。 新
提取可使用`video-frames --source-manifest source.json --reference canvas.png` 与其正常的提取标志一起。 对现有的
提取进行清点，而无需再次提取：

```bash
sprite-gen video-source-manifest \
  --clip clip.mp4 --canvas canvas.png --frames-report frames.json \
  --frames-dir frames/keyed --out source.json
```

收据绑定输入字节、订购键控 PNG 字节、实际视频 PT、
提取报告配方和测量 implementation/environment。 它是
提供的证据清单，而不是历史
生产者身份的签名或断言。 使用清单保留提取环境日志。
消费者必须保留不可变的源文件。 重新读取和检查源序列和输入
哈希值，不受 `verified` 标志的信任。

```bash
sprite-gen video-loop-repair \
  --baseline-strip B.strip.png --baseline-meta B.strip.json \
  --baseline-report B.loop.json --baseline-gif B.gif --baseline-webp B.webp \
  --origin-strip O.strip.png --origin-meta O.strip.json \
  --origin-report O.loop.json --origin-gif O.gif --origin-webp O.webp \
  --source-frames-dir frames/keyed --source-manifest source.json \
  --source-clip clip.mp4 --source-canvas canvas.png --source-frames-report frames.json \
  --out-dir candidate-1 --name loop --proposal-index 1 --report repair-1.json
```

`--out-dir` 不得存在。 工件是在同级目录中构建的
并一起出版。 `outputs`映射`strip`、`meta`、`report`、`gif`、`webp`
to `loop.strip.png`, `loop.strip.json`, `loop.loop.json`, `loop.gif`, `loop.webp`.
`--name` 设置了它们的共同词干。 维修报告是分开的，不得
替换任何输入或候选工件。

该发动机列举了最多三个独立的单细胞提案，按
源相对损坏排名。 `--proposal-index` 是基于一的，限制为 1–3。 从未提议过已经恢复的小区
、条带或播放边界单元和未播放的
的小区。 稳定的 `proposal_id` 绑定基线的五个
摘要、源的五个摘要、源输入和序列、
投影、策略版本、目标和摘要 它的三个面具。
重复相同的索引是相同的提议，而不是重试策略。
应用程序拥有其截止日期、尝试的 ID 和采用交易。

| 维修现场 | 契约 |
|---|---|
| `status` | `candidate`, `no_change`, `unknown`, or `exhausted` |
| `common_failure` | 共享证据失败； 不要尝试其他提案 |
| `reasons` | 机器可读的解释 |
| `proposals_available`, `proposal_limit`, `proposal_index` | 可用的独立候选人和请求预算 |
| `proposal_id`，`target` | 选定的标识和零基小区； 无操作 |
| `applied_cells` | 小区的null 按顺序恢复 |
| `origin_artifacts`, `baseline_artifacts`, `candidate_artifacts` | 确切的五文件字节收据（`sha256`, `bytes` 每个文件） |
| `source_artifacts`、`projection` | 源输入、固定变换、应用保持的尺寸保持（`size_hold`： `padding_ltrb` 和 `cut_frames`)，采样点和精确对应 |
| `partial.copied`， `partial.capped`、`partial.protected` | 目标的三个掩码：`size`、`count`、行长运行长度 `rle`（第一次运行清除）和封装位的`sha256` |
| `partial.alpha_equals_source` | 输出的覆盖范围是否为源的； `false` 仅带`protected-pixel-alpha-conflict` |
| `partial.capped_pixels` | `count`，以及行顺序的第一个256（`listed`）`x`，`y`， `origin_rgba`、`source_rgba`、`output_rgba`和`source_window`（`[left, top, right, bottom]`，包括在裁剪的源帧中） |
| `partial.protected_pixels` | `count`，`alpha_conflicts` 行次序(`listed`) `x`、`y`、`origin_rgba`、`source_rgba`、`origin_key_weight`、 `source_key_weight`、`source_key_excess`、`source_window_key_weight`（其窗口中最多的`K`）、`alpha_equal`。 `source_key_excess` 不是 9 或 `source_window_key_weight` 不是 0 |
| `comparison` | 写入文件的初始测量； 最终确定 |
| `interpolation_calls` | 在此操作中始终为零 |

对于一个正常输入，`no_change` 复制所有五个文件的字节换字节，并将
与 `non_regressing` 进行比较。 如果传统的配方不能唯一地解释每个
未经修改的源单元，则结果是共享 `unknown` 而没有
候选。 历史修复指数仅提示：目标必须有最终的
和源相关插值故障，其源引用必须通过
通用策略，包括其幽灵读数，而不是一帧 Ghost
屏幕名称（[The Ghost Guard](#the-ghost-guard)）。 请求存在但每个提案都被拒绝的请求 停留
`unknown` 或 `regressed` 并保持活动结果； 它不是
报告为 `no_change`。

支持的投影是 Scrub、小组件清理、可选的整数
车身斜坡、一种共享的整数裁剪和标准的重采样器。 新的循环报告
还在修复前记录哈希值。 预定的固定切割由首次持有投影
每个源帧通过其记录的移动（`size_hold.cut_frames`, `padding_ltrb`).
这需要在修复前进行报告的哈希值，并检查每帧的
他们； 未记录移动的保持切割 (3.1.0) 保持未知
(`source-processing-unsupported`)。 传统作物受记录的
比例配方和画布的限制，搜索限制为 4096 个假设； 多个精确的
匹配仍然未知。 不接受帧特定的对齐、不同的切割、子采样、
运动锚定、循环对齐或未经证实的跟随扭曲。
不要在恢复输出上重新运行跟随。

<a name="the-receipt-and-what-a-later-request-rebuilds"></a>
### 收据和后来的请求重建

候选的元数据是基线的字节字节。 它的循环报告是
Origin 自己的报告，其中添加了一个密钥，`restoration`； 历史的
`jump_repair`、`producer` 和动画记录保留在原产地写下
并且不是新的质量判决。 五个最终摘要在修复和
比较报告中，不在循环报告中，它不能保存自己的摘要。

| `restoration` 场 | 契约 |
|---|---|
| `operation`, `metric_version`, `policy_version` | 本合同 |
| `origin_artifacts` | 原点的五个字节收据 |
| `source_artifacts`、`source` | 源输入接收和有序键控序列标识符 |
| `projection` | 配方、作物、细胞、规模、包裹、尺寸保持在固定切割上应用（`size_hold`： `padding_ltrb` 和 `cut_frames`)，采样，PTS，参考像素哈希 |
| `applied` | 每个恢复的小区按其采用的顺序进行一次条目； |
| `applied[].target`, `source_index` | |
| `applied[].copied`, `capped`, `protected` | 三个口罩，如维修报告 |
| `applied[].origin_rgba_sha256`， `source_rgba_sha256`、`output_rgba_sha256` | 原点中的小区，在源投影中和复原的 |
| `applied[].alpha_equals_source` | 为应用小区始终`true` |
| `applied[].proposal_id`、`baseline_artifacts`、`baseline_pixels_sha256` | 提议、提出的五个文件及其解码单元 |
| `applied[].measurement_engine` | 写入条目的实现； 后来的一个重新计算了所有其他 |

收据中没有任何东西是可信的。 每一个请求都读取原点、源和
的基线，证明了 ** 原点的 s** 正常单元，然后
在记录的
顺序中从原点和源再次创建应用单元。 每个都必须是循环的提议，必须
提供记录的掩码和摘要，并且必须通过该
循环的保护。 哪些地方被封顶是从源帧和
重采样器的窗口中再决定的，从不从收据中读取。 从
基线读取的单元必须等于重建的单元：应用单元的部分副本，
每隔一个源的单元。 重建的像素是比较
的期望； 他们从不替换基线的文件。 因此，一个恢复的细胞保持
已验证，尽管它不再是源的整个细胞。

这些是错误，非零退出：已携带收据的原点；
与原点不同的基线，没有收据； 将
命名为另一个来源或来源的收据； 重复的条目，超出范围，而不是
其前缀的提议，或其掩码、消化或保护输入
不重现； 清空或延长的收据； 更改的元数据字节或
在收据之外更改了报告； 和与
在任何单元中重建的。 另一个指标或策略版本的收据是
共享 `unknown` 以 `restoration-receipt-policy-unsupported`.

`applied[].baseline_artifacts`中的较早文件摘要是绑定到
中的标签，该标签是条目的提议ID：第一个必须是源的，以及每个
的像素 代表重新计算 (`baseline_pixels_sha256`)。 摘要不是
签名。 将原点、源及其清单
一起替换的来电者呈现出不同的历史，引擎无法首先从
中分辨出来； 应用程序的存储源摘要及其修订检查
boundary.

<a name="comparing-the-final-artifacts"></a>
### 比较最终的伪影

比较最终的伪影 **same** 源输入和源：

```bash
sprite-gen video-loop-compare \
  --baseline-strip B.strip.png --baseline-meta B.strip.json \
  --baseline-report B.loop.json --baseline-gif B.gif --baseline-webp B.webp \
  --origin-strip O.strip.png --origin-meta O.strip.json \
  --origin-report O.loop.json --origin-gif O.gif --origin-webp O.webp \
  --candidate-strip candidate-1/loop.strip.png --candidate-meta candidate-1/loop.strip.json \
  --candidate-report candidate-1/loop.loop.json \
  --candidate-gif candidate-1/loop.gif --candidate-webp candidate-1/loop.webp \
  --source-frames-dir frames/keyed --source-manifest source.json \
  --source-clip clip.mp4 --source-canvas canvas.png --source-frames-report frames.json \
  --repair-evidence repair-1.json --report comparison-1.json
```

比较器从原点和源重建基线，使
目标的掩码 和部分副本，并读取所有五个最终文物。
更改了 JSON 空白更改其字节接收。 不再受修复证据约束的
文件是输入错误。 所有判决返回 0 出口；
格式错误、丢失或更改 source/origin/evidence 文件和 encoder/decoder
故障返回非零。 不支持的映射是 `unknown`，而不是伪装成正常结果的执行
错误。

报告载有 `origin`、`baseline` 和 `candidate`（各自带五个
`artifacts`), `source.artifacts` and `source.sequence`, `provenance.applied`
（重建的较早的单元），`restoration`（更改的单元的 `target`，
`proposal_id`，掩码和受保护 像素，如修复报告中），
`preservation`, `playback`, `axes`, `cleared_faults` and `gait`.

`improved` 要求一个更改的单元格是字节精确的部分副本
由原点和来源制成，其覆盖源的， 候选的
收据 重新计算的1个，至少1个清除的实际故障，正常的
单元和元数据字节，并且没有恶化的受保护轴，跳转到
更改了单元格，包括每个单元格的幽灵。
不是该副本的更改单元格（掩码外的像素，未封顶或
进一步封顶）返回 `regressed` 并使用
`changed-cell-is-not-the-verified-source-copy`; 退货的收据
`unknown` 和 `candidate-report-differs-from-verified-receipt`； 更改了
元数据字节 `candidate-metadata-bytes-changed`； 与任何其他
更改文件 `unchanged-pixels-with-changed-artifacts` 的像素相等。

常见的 outline/smear 阈值适用于每个最终帧，包括恢复的
邻居。 报告原始部分覆盖率； 受保护的
数量超过了公共源
邻居的固定源参考。 恢复自然抗锯齿可能会增加原始部分覆盖率。
边界像素和实际播放间隔保持一致。 GIF 量化
和 WebP 解码是根据条带导出映射检查的，其
实际整数延迟与分数条带定时分开记录。 一个小区
映射在一个相同的之后再次显示（拍摄的幽灵
让位于它旁边的框架）是两个文件的一帧，为总和
它的延迟——在 GIF 中的百分之一秒内，它存储了总和——
并被检查为一； `strip_indices` 仍然列出每个计划单元。

无论面罩如何，从最终条形中再次读取密钥颜色保护
承诺。 `axes.key_colour.introduced_excess` 仅对每个像素的正数求和
固定画布上的 alpha 加权过量的增加，每个单元格，以及
`introduced_pixels` 计算增加的像素。 总和不是像素
数。 其他地方的减少不能抵消新引入的泄漏，即使
细胞的总色调减少。 条形、每像素规则和覆盖范围
有封顶单元的规则是相同的：上限是让源的像素
遇见他们，而不是他们的例外。 一个已经携带 Made 的普通细胞
过剩不是目标，永远不会重写； `axes.key_colour.baseline`
将其报告为交付。

<a name="the-jump-guard"></a>
### 跳跃卫士

目标是跳跃修复更换的单元格，并且修复替换了它，因为
此时的源帧留下了循环流（[LOOP）
修复](loop-repair.md)，第2节）。 它所采用的中间可能已经融化，
这就是恢复所清除的地方； 它更换的源帧仍然是
跳跃。 它的像素可以清除熔体并使跳跃恢复。 `axes.jump` 读取
两个循环最终单元格上的大小读数分数：

```text
score[k]   = repair.jump_scores(cells, facing, box)["score"][k]    step k: cell k to cell k+1, the last to the first
facing     = jump_repair.facing in the origin's loop report
box        = the union box of the source's own cells (repair.union_box)
jump(c)    = max(score[c - 1], score[c])                           the step into cell c and the step out of it
regressed  where jump(candidate) > jump(baseline) at a changed cell
```

分数是大小读数：每步，整个
框和后面头发的覆盖范围的变化 机身，每一个都在它自己的循环中值中，
两者中较大。 跳跃修理由它挑选帧，直到它被
选取它们的流读数（[LOOP REPAIR](loop-repair.md)，第 2 节）； 守卫仍
读取大小，其记录不变。 两个循环都在一个盒子上评分，
源单元的'（跳跃修复读取回路的盒子，拍摄时），
面向记录的修复。 比基线更差。 没有界限是
读取：基线是度量。 上升是测得的
恶化，与其他轴一样，因此判定为`regressed` 与
`jump:regressed` `unknown`，下一个独立的提议可能是
试过。 仅跌倒并不能使候选 `improved`：仍然需要
清除故障。

| `axes.jump` 字段 | 含义 |
|---|---|
| `baseline`, `candidate` | 循环上的每一步分数 |
| `whole`, `hair` | 分数的两个部分，各有 `baseline` 和 `candidate` |
| `facing`, `hair_box`, `box` | 记录面 `box` 和 `box` 小区像素中的分数 (`[left, top, right, bottom]`) |
| `cells` | 每更换单元：`cell`、`steps`（`[c - 1, c]`、循环） `baseline`和`candidate`读取|
| `status` | `regressed` 当一个改变的单元格读数上升时，`improved` 一落时，没有上升，否则 `non_regressing` |

跳跃修复记录面向它读取头发的（`video-loop
--facing`)。 一个循环报告，其修复名称替换了单元格但没有面向，或
面对以外的 `right` 或 `left`，不能说读了哪些步骤：
请求是共享的 `unknown` 以 `jump-repair-facing-unverified`。 一个循环，其
修复替换的循环 没有单元格没有目标并且读取没有饰面； 其无操作报告
`axes.jump` 为 `{"facing": null, "cells": [], "status": "non_regressing", "reason": "no-jump-repaired-cell"}`。

在使用中，跳跃修复的单元仅在
跳跃的地方恢复到比源帧更多的跳跃，就像它失去覆盖时一样（肢体留下了
苍白的幽灵）。 在中间是更平滑的步骤，只有其拉丝
熔化的情况下，恢复的电池是 `regressed` 和交付的中间部分。

保护读取覆盖范围，而不是颜色。 源帧中的错误颜色是
仅通过它随附的跳跃看到：中间跳跃的地方更多，
源帧以其颜色进行了恢复，无论是对还是错。 比较中显示
没有超出关键颜色的颜色。

<a name="the-ghost-guard"></a>
### 幽灵守卫

`video-loop` 在跳跃修复阶段提供了一个拍摄的幽灵方式 ([loop
repair](loop-repair.md)，第 2 节）：然后单元格显示
之间的 rife 帧之间的两个干净帧，或其中之一，并列在
`jump_repair.replaced` 就像一个用于跳跃的框架。 它的源帧在那个
时间是鬼。 源的像素清除小区携带的任何故障，以及
在此之前没有读取鬼读鬼：涂抹和轮廓故障测量
对邻居的一帧，并且部分覆盖仅被读取超出
源自参考，这是鬼。 所以 `source-restoration-v4` 可以
提出这样的单元并接受幽灵回来。

```text
filmed     = interpolation_quality.ghost_screen(the cut's source frames, cropped, at their own size)
ghost(f)   = rife.ghost(f)                        part coverage at least 5 px thick, over the solid pixels
target     never a cell whose source frame `filmed` names
faults     smear and outline as before, and `ghost` over 0.003 where `filmed` reads the loop
regressed  where max(0, ghost(candidate) - 0.003) > max(0, ghost(baseline) - 0.003) at any cell
```

屏幕是一个 `video-loop` 读取的切割，在每个单元格上重新采样
，因此一个单元是没有目标的 cut 命名为其源
帧幽灵。 故障每一个最终单元都由自己的Ghost
读取，`axes.ghost`在最终像素上读取它作为`outline_loss`和
读取 `dark_excess`：超出限值，任何上升 `regressed` 与
`ghost:regressed`。 屏幕未读取的循环（绘制部分覆盖，发光，
A 半透明斗篷）不被判断：故障中没有 `ghost`，以及 `axes.ghost`
是 `non_regressing` 和 `reason: "loop-drawn-part-covered"`。

| `axes.ghost` 字段 | 含义 |
|---|---|
| `filmed` | 切割源帧的屏幕：`limit`、`thick_px`、 `level`、`reads`、`ghosts`（每个`frame`及其读数）、`why` |
| `baseline`, `candidate`, `reference` | 每个小区自己的读数 循环的最终单元和源参考单元 |
| `threshold` | 0.003 (`interpolation_quality.GHOST_WARN`) |
| `status` | `regressed` 当一个小区的过量上升时，`improved` 一落下而无上升时，否则 `non_regressing` |

读数变薄：带几 源帧中的像素厚
可以在一个单元格下的限制下读取，因此目标规则读取
源帧，其中 cut 读取它们。

对于一个特定于大纲的 UI 成功消息，需要 `verdict == improved` 和
AN `outline` 条目 `cleared_faults[].faults`。 `axes` 包含原始基线、
参考值和 outline/smear 的候选值，源-相对部分
覆盖范围和关键颜色。 `gait.source_order == preserved` 证明源运动
仅订购； `gait.absolute == unverified` 仍然明确。 一个恢复的细胞是，
在每个位置，源的像素，源的像素覆盖一步，或
交付了一份； 这些测量不要求来源的整个图纸，也没有
修复已经存在的错误。

候选人特定的未知或回归可能会跟随下一个未使用的
预算范围内的提案。 共享未知会停止请求。 上传和激活
相比之下，只有最后五个摘要返回； 文件的存在或
初始维修报告无权更换主动修订。

一个请求中的每个提案都从同一个不可变的基线开始。 提案
2 不包括提案 1. 采用后，必须提供后续请求
采用了五个文件作为其新的基线，原点不变，因此其
提案 ID 和基线摘要会发生变化。 一旦所有支持的损坏
恢复后，下一个请求是字节精确的 no-op。 客户绝不能申请
旧提案或将收据与新的基线修订进行比较。
