<a name="prompt-assembly--the-callers-text-then-the-engines-pieces"></a>
# 提示汇编 — 来电者的文本，然后是引擎的碎片

引擎发送的提示是呼叫者自己的文本，然后是引擎的句子。 每台发动机
句子是一个有话题的**PICEZPICE**
（`sprite_gen/gen/prompt_parts.py`，`Prompt.add`）。 呼叫者的文本永远不会被编辑。

**a 片段仅在其条件成立的地方继续进行。** 仅对 `--handed` 进行 arm 句子
手腕上的物品、手、前臂或肘部（`handedness.limb`，一张桌子）。

<a name="without---handed-2220s-prompts"></a>
## 没有`--handed`，2.22.0的提示

提示一个没有手的字符被绘制和拍摄的是2.22.0的字节字节：
夹子（内置或 `--motion`，每个型号和引脚），`video-prompt`，静止器（查看，面向，
参考、关键线、布局指南、`--facing-fix regen` 再生、`video --direction side`
和中间步骤重绘。 `tests/gen/test_prompt_freeze.py` 比较该表中的每个提示字符串
使用 `tests/fixtures/prompts-v2.22.0.json.gz`，从 2.22.0 标记的源中提取
`tests/gen/prompt_freeze_table.py`。 提示旁打印的注释和警告不是其中的一部分
那个比较。 仅在对这些提示进行前后比较后对这些提示进行更改
应用的默认剪辑模型显示它更好。 测试中列出了这样的变化（`MEASURED`），其中包含
字2.22.0并在其位置测量的单词，以及持有旧
字的每个冻结提示 与测量的相比：它中没有其他东西可以移动，并且测量的词不能在没有新的比较的情况下再次更改
。 到目前为止：两个对角静止的视图句子
（`STILL_VIEW_TEXT["front_diagonal"]`，`["back_diagonal"]`），比较静止型号
（[VIDEO-PIPELINE](video-pipeline.md#2-clip--sprite-gen-video)）。

`--handed` 添加了它的部分，没有其他任何东西：提示是没有它的提示，输入的是
句子 (`tests/gen/test_prompt_assembly.py`)。

<a name="the-pieces"></a>
## 片

**A Still** (`sprite-gen gen`, `gen.still_prompt`)

| 片 | | 句子从 |
|---|---|---|
| 来电者的文本 | 总是 | `--prompt` / `--prompt-file` |
| 查看 | `--direction`（带 `--body-plan`，该身体的句子） | `batch.still_view_text` |
| handed | `--direction --handed` | `handedness.text` |
|面向| `--ref` `--facing` | `facing.prompt_suffix` |
| 关键背景 | `--transparent --ref` `auto` 计划键 | `chroma.KEY_BACKGROUND_TEXT` |
| 布局指南 | `--layout-guide` | `gen.layout_guide_text` |

A 正面校正 (`--facing-fix regen`) 重新生成校正 ("要求更正: …")
在第一个提示后说 （`facing.prepare_correction`）。

**A Clip**（`video-prompt`，`video-set`，`batch.clip_prompt_parts`）：动议段落（ 州的
拥有， `MOTION_TEXT` / `VIEW_MOTION_TEXT`，或来电者的 `--motion` 以 `HOLD_TEXT`, `GAIT_HOLD_TEXT`
和`REPEAT_TEXT`），视图，帧，摄像机，背景，设计和节奏规则（`VIEW_TEXT` in
） `COMMON_TEXT` / `PINNED_LOOP_TEXT` / `ACTION_COMMON_TEXT`) 和一个精简模型的行走句子
(`LITE_WALK_TEXT`, `LITE_HEAD_TEXT`)，正如 2.22.0 将它们放在一起的； 然后手工件
(`handedness.text(clip=True)`)。 `sprite-gen video --direction side` 在
提示符后添加侧视图的保持 (`video.side_view_prompt`)。

夹子的手部是每只手腕（或其他部分）的一句话，不是每件：两件物品在一个
手腕分享它，每个手腕上的一个项目都没有说对方的手腕裸露。 在
侧视图中，手腕上的物品、手、前臂或肘部的行走或跑步中，它说手臂摆动
（`handedness.ARMS_SWING_TEXT`，其中一个地方） 生活）并且远臂的物品显示每次手臂向前摆动时

（[handenness](video-pipeline.md#handedness--an-item-on-one-side)）。 其他任何地方的物品——耳朵、
头部、尾巴、身体、腿、肩部——只能在它所在的地方获得，也没有手臂句子。

**A 不是人的身体**（`--body-plan`，`video/body_plan.py`）：没有身体计划，或一种
两足，没有任何变化。 四足，没有腿的身体或几个人物的场景有空闲，
攻击及其保持（`HOLD_TEXT`，在来电者的 `--motion` 之后也是如此），Lite Walk 句子，
中步重绘和still的视图句子（`gen --direction --body-plan`）说没有它
缺少的部分，它在动议段落或在 视图句子的结尾；
从后面看到的步行或跑步，然后说身体保持方形并且不摇摆 (`BACK_GAIT_TEXT_ANY_BODY`)
([body plan](video-pipeline.md#a-body-that-is-not-a-person----body-plan)）。 工作表行 `prepare
--body-plan` 写入采用相同的计划
([Sheet 行](video-pipeline.md#the-sheet-rows--prepare---body-plan))。

**A 正面或背面起点 STILL** (`batch.walk_start_prompt`): 中段重绘句子,
背景行，然后是静止的句子。

<a name="what-already-said-means"></a>
## “已经说过”的意思是

- **A 关键背景** (`prompt_parts.ALREADY_SAID`)：一个静止的提示 关键的
  线路输出。 从十六进制代码（`#FF00FF`，`00ff00`）或
  “背景”、“背景”、“色键”、“键”或“屏幕”之前的键名读取 （`chroma.named_key_background`），如
  in 2.22.0.
- **The Handed Piece**（`prompt_parts.ONCE_ONLY`）：一个句子中已经携带的句子
  字，从中删除。 一个开始静止的提示返回到 `gen --direction --handed` 保留了一个
  的递交句子的副本。

每隔一块都被称为 2.22.0 所说的，即使提示已经说过了。

<a name="the-callers-own-words"></a>
## 来电者自己的话

引擎无法分辨呼叫者的意思是两个语句中的哪一个，因此它报告和不编辑：

| 文本说 | 选项说 | 结果 |
|---|---|---|
| “向左走”，“向左走” | `--facing right`，或前视图或后视图 | A **Conflict**：STDERR 上的警告 |
| “右手腕上的黑色智能手表” | `--handed "the black smartwatch=left wrist"` | A **Conflict**：STDERR |
|“面向右侧”的警告 | `--facing right` | A **REPEAT**: A NOTE |
| “左手腕上的黑色智能手表” | 相同的`--handed` | A **REPEAT**：A 注：|

`gen` 打印为 `[gen] warning: …` / `[gen] note: …` 并在报告的
`extra.prompt_notes`中记录。 `video-prompt --json` 在 `warnings` 中放置冲突，而 `notes` 中的所有冲突。
`video-set` 将它们记录为 `prompt_notes`。 提示本身与
them.

<a name="known-faults-kept-for-now"></a>
## 暂时保留的已知故障相同

2.22.0 的提示有故障 冻结直到前后比较显示更改
他们，最紧急的第一：

1. 一个关键的背景只读如上：“没有绿屏”读作要求绿色（一个
   `--transparent --ref`运行得到 没有关键线，可能会回到光线的地面上）和“A
   纯品红色背景”或“品红彩色背景”未读（关键行第二次为
   ）
2. with `--ref --direction --facing` 对面的部分在视图句子之后再次转动，
   作为完整的轮廓（“主体必须面向左侧（图像的左边缘）”），
   与四分之三的视图的 45 度。
3. A `--motion` 段落引出引擎规则后再跟随规则，
4. A `--facing-fix regen` 再生携带对面的句子两次：第一和
   correction.
5. `video --direction side` 为已有的提示添加了暂停，并以其他方式面对
   .
6. 步行或跑步 说“就地” 和它的视图两次：侧面和对角的步态句结束
   像框架句子一样“不在屏幕上移动”，正面、后部或对角线 1
   在步态句子中表示其视图 查看句子

<a name="the-checks"></a>
## 检查

`tests/gen/test_prompt_freeze.py` 保存没有`--handed` 到2.22.0 的每个提示字符串。
`tests/gen/test_prompt_assembly.py` 将选项表中的每一个提示都绘制为文本，没有
生成：五个视图，两个面向，没有物品/一/两个在一只手腕上/每个手腕上 1 个 / 一个
ear, 来电者的文本，它命名键，转弯或项目的侧面是否，每个状态，
剪辑模型，来电者自己的动作，开始静止和动词之间的交接。 每一个都被检查了
，因为没有`--handed`加上手的提示，一个手的句子说
两次，一个部分叫bare和dressed，一个手臂句子，没有手腕 项目是或没有步骤
摆动它和音符。 新选项是该文件表中的新行。
