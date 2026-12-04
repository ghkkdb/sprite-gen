<a name="directional--45-anchor-workflow--sprite-gen-reference"></a>
# 方向 / 45° 锚定工作流程 — Sprite-Gen 参考

> 拥有：方向/ 45° 行： 基础 → 方向锚 → 行，左右门 · 索引：[docs/README.md](README.md)

> 场景详细信息与 `SKILL.md` 分开。 创建方向性、45 度和行程线时，请遵循此文档。 不需要默认的简单精灵（`idle`/`jump`/`attack`/`wave`）。 内容在`SKILL.md`的正文中顺利转移，没有损失。

<a name="contents"></a>
## 目录

- [ 一目了然全链（图片）](#전체-체인-한눈에-그림)
- [准备脚手架（`--directions`, 2026-07-14)](#prepare-스캐폴딩---directions-2026-07-14)
- [ATCH-PET 运动 模式](#hatch-pet-locomotion-pattern)
- [方向链默认](#directional-chain-default)
- [清单方向锚定工作流](#checklist-direction-anchor-workflow)
- [Advanced GATES](#advanced-gates)

<a name="전체-체인-한눈에-그림"></a>
### 整条链一目了然（图片）

```text
[0] 유저 입력
      ref 이미지 ──(생성)──▶ base          또는     유저가 base 직접 지정
                               │
                               ▼
[1] base — 딱 1장. down(정면) 기본자세. identity 의 최초 truth.
                               │
                               │  base 를 ref 로 붙여 방향별 idle "행" 생성 (stage 1)
        ┌──────────────────────┼──────────────────────┐
        ▼                      ▼                      ▼
[2] down_idle 행           side_idle 행            up_idle 행      ← 4프레임 idle 애니메이션.
    (정면, 숨쉬기)          (우측 프로필)            (뒷모습)          게임의 idle 로도 그대로 쓴다.
        │                      │                      │
        │ frame-0 을 1장 크롭 = 그 방향의 앵커 ("앵커 = 1장" 규칙)
        ▼                      ▼                      ▼
    down 앵커 1장          side 앵커 1장           up 앵커 1장     ← 사실상 "방향별 base".
        │                      │                      │              이 시점부터 원래 base 는 은퇴
        │                      │                      │              (행 생성에 재부착 금지).
        ▼                      ▼                      ▼
[3] down_walk/run/...      side_walk/run/...       up_walk/run/...  ← 각 행 = 자기 방향 앵커(identity)
                                                                       + 레이아웃 가이드(모션 슬롯)로 생성 (stage 2)
[4] left 방향 = side 의 런타임 미러 — 생성하지 않는 것이 기본 (계약으로 기록).
      └ 미러 품질이 부족해 재생성할 때만: side 행을 timing/scale 참조로만 부착하고,
        left 앵커(1장)를 먼저 새로 뽑은 뒤 그 앵커를 identity 로 left 행을 생성.
```

每个楼层的所有权：基础 = 原始身份（直到锚点创建） 1 锚 = 身份+面向其方向 身份+面向 · 空闲行 = 锚点和游戏空闲动画 · 每行 = 仅运动 · 镜像方向 = 省略合同。 这张图片是 `references/generation-plan.json` 的第 1 阶段 → 阶段 2 → mirrored_directions。

<a name="prepare-스캐폴딩---directions-2026-07-14"></a>
### 准备脚手架 (`--directions`, 2026-07-14)

此工作流现在不仅仅是一个文档程序，而且还准备了一个 **结构，将脚手架成结构。**（维护者确认 - 基地 = 正面向下基本姿势，方向锚被从基地拉出，每一排从自己的锚点中拉出）：

```bash
prepare_sprite_run.py ... --directions down,side,up --mirror left=side
```

- `directions` 块（`{set, mirror, anchor_suffix}`）被写入请求，所有状态都被强制命名为`<direction>_<state>`（或失败）。
- 如果请求中没有定向锚状态（`<dir>_idle`），则将 ** 合成 ** - 禁止创建没有锚的方向行。 基于基本+方向锁（规范方向锚短语）的短语“可接受方向的身份”自动输入锚点提示。
- `--mirror left=side` 与镜像方向一样， **创建被省略，以及**是默认的（运行时镜），事实记录为契约，仅参照 timing/scale 附加并选择新的目标锚（右下和右门）
- 生成链 SSOT 是 `references/generation-plan.json` - 步骤 1 方向锚（基于基础），步骤 2 动作行（基于锚），mirrored_directions（省略契约）。 步行者是在此计划中创建的。
- 管理视图呈现 `directions` 在 ** 方向组 ** 中运行（正面前线 +“方向锚”徽章 + 镜像方向条）。

<a name="hatch-pet-locomotion-pattern"></a>
### HATCH-PET 运动模式

对于紧凑的吉祥物或类似宠物的运动，请使用 hatch-pet-proven pattern 而不是将 `run`/`walk` 视为通用人形行：

- 使基本图像首先可读可读。 紧凑的轮廓和清晰的肢体形状比高细节的角色保真度更重要。
- 为 chibi/pet 运动更喜欢矩形 192x208-ish 行单元，然后让清单暴露最终的 Atlas 矩形。 不要仅仅因为游戏引擎稍后使用方形纹理区域而强迫生成行是正方形的。
- 仅当基数足够简单且运动 QA 是输出的一部分时，才使用 8 帧进行定向运行行。
- 先生成 `running-right` 并在生成 `running-left` 之前对其进行检查。
- 生成 `running-left` 时，将 `raw/running-right.png` 作为 GAIT 行输入附加。 将其用作 **GAIT 节奏参考 Only**； 身份仍然归 `base-source.*` 所有。
- 不要将 `running-right` 镜像到 `running-left` 中，除非用户明确批准并且设计足够对称。 镜像是可观察的推导，而不是无声的回退。

这种模式不是骨架。 布局指南仍然仅提供插槽计数、间距、居中和安全填充。 步态行参考为图像模型提供了肢体相位和身体节奏的视觉示例。

<a name="directional-chain-default"></a>
### 方向链默认

方向状态必须默认为链式参考计划，而不是独立的每个方向生成。 这适用于运动（`running`、`walking`）和非运动动作行（`working`、`talking`、 `success`、`idle`等) 每当状态名称编码`*-front-right`、`*-front-left`、`*-back-right`、或 `*-back-left`。 独立生成仅作为显式实验允许，并且必须在 `qa-notes.md` 中以这种方式标记。

<a name="checklist-direction-anchor-workflow"></a>
### 清单 方向-锚定工作流

用于人形或方向敏感的精灵，在
生成任何最后的图纸行。 目标是减少模型在
处的选择，而不是要求它在一张图像中求解标识、方向、状态和运动
。

0. **INPUT Gate** — 收集用户已经拥有的东西。 如果信息缺少
   ，则只要求下一个阻塞选项：
   - 基本字符图像/字符表/样式参考
   - 目标方向集：仅前端，horizontal/vertical 4 路或 45 度
     4-way
   - 请求状态和帧数
   - 样式和单元大小

1. **Base 空闲 gate** — 创建或接受一个规范的基本空闲。 它仅拥有
   第一个身份锁。 如果基地被裁剪、样式错误、
   或 identity-weak ，请不要继续。 接受方向空闲锚点后，此底座必须
   不附加到最终动作行。

2. **Direction Gate** — 动作行前创建方向锚点：
   - 仅前置：一种可接受的前置空闲锚
   - horizontal/vertical 4路：接受`idle-front`，`idle-left`，
     `idle-right`, `idle-back`
   - 45度4-方式： 接受 `idle-front-right`、`idle-front-left`、
     `idle-back-right`, `idle-back-left`

   **一个方向锚点是 正好是一张单姿态图像（anchor = 1 张）。**
   多帧空闲行不是有效的方向 锚：连接一行
   使模型读取帧到帧 作为恒等方差和
   的微运动稀释了面向锁。 如果仅存在空闲行，则裁剪一个姿势
   确定地（默认为帧 0）并将该单个图像锁定为
   锚； 行本身保持 motion/timing 伪影，而不是锚。
   （维护者确认 2026-07-12 - 源自英雄 5 锚事故。）

   ** 锚图像是策划框架，一根命令烘焙它。**
   永远不要手工挑选作物：跑步

   ```bash
   sprite-gen anchor --run-dir <run> --direction <dir>      # writes references/anchors/<dir>-anchor-x8.png
   sprite-gen anchor --run-dir <run> --for-state <state>    # prints the ref path to attach for that row
   ```

   该命令完全按照Curation视图显示的方式烘烤锚框
   （像素编辑 → 变换 → 像素非假重新量化）并对其进行升级 ×8
   最接近可读性（像素数据不变）。 它是 ** 派生的 Cache**：
   在每一代之前立即重新运行它，因为稍后的编辑
   View 静默使该文件失效。 理由：接受的身份是什么
   人在屏幕上批准的； 从未编辑的 RAW 生成变体
   将预批准的外观泄漏到每个下游行。 （维护者确认 2026-07-19，
   决定论命令 2026-07-25。）

   ** 哪个帧是anchor**（`sprite_gen/curate/anchor.py`拥有规则）：

   - 默认值：**CURTED 序列 HEAD** 的 `<dir>_<anchor_suffix>` —
     播放序列的第一帧，*NOT* 索引 0. Deleting/reordering
     Frames 移动它，因此存档的预编辑框架永远不会成为锚点。
   - 覆盖：人在策展视图中固定的框架（在
     相框卡）或通过 `sprite-gen anchor --pick <state>#<index>`。 任何实例
     允许该方向的任何行，包括候选池帧
     — 最好的面部姿势并不总是
     空闲序列。 存储在 `curation.json` 如
     `anchors.<direction> = {state, index}`; `--clear` 将其放回默认值。
   - 指向消失实例（存档）的 PIN 是 **硬错误** 上
     代，不是无声的回落到默认值。
   - 后行为 **regenerated** 的引脚（重新滚动/重新提取）同样是
     硬错误 （`pick-stale-generation`）：引脚带有固定行的
     `state_revision`，因此当该行重新派生时，相同的索引是
     *different image*，并跟随它将使人类从未见过
     的方向的身份。 引脚既没有重新盖章，也没有被掉落——它是
     保存并标记为陈旧，因此视图可以说明原因，并重新选择清除它。

   两个故障类别，故意区分（`AnchorUnavailable.code`）：*pending*
   （`no-frames`，`row-not-extracted`）表示锚行根本没有生成
   — 第 1 阶段的正常状态，因此策展视图保持安静和
   `--pick` 仍然记录 PIN； 其他一切都是 *BROKEN*（人类必须
   重制的引脚）和视图报告它。 主持人运行 **mid-generation** by
   定义，所以它在清单行上门 实际上需要
   (`load_consistent_frames_manifest(allow_pending_states=True)`)，从不在
   完成生成门 — 严格的门需要一个清单行 对于每个
   请求状态，这在动作行即将为
   generated.

3. **国家锚门** — 对于每个请求的非运动状态和
   方向，在生成
   多帧行之前创建一个代表性的状态锚。 例如，`working-front-right-anchor` 可以显示
   批准的 desk/computer 姿势，而 `idle-front-right` 仍然拥有面向。
   （`running`、`walking`、`run`、`walk`和方向
   变体），do **not** 将单个峰位姿态锚馈送到最终的
   行中。 单个接触姿势会导致模型在每一帧中重复相同的腿相
   。 可选的运动参考应包含两个相反的触点，
   ，例如生成的触点或选定的周期。

4. **Asymmetric Identity Gate** — 在
   配对方向生成之前的锁侧特定特征特征。 发夹、耳环、疤痕、标志、手中的道具、
   单面标记、不对称服装和照明线索是身份
   不变式，而不是方向控制。 配对的left/right行可以将
   身体、脚、肩、脸的角度和凝视旋转，但不能默默地将
   这些特征镜像到角色的错误物理一面。 如果一个特征
   在水平翻转下会出现错误，请将其明确写入
   行提示符，如果翻转则失败 qa。

5. **ROW 生成 Gate** — 仅在匹配
   方向空闲锚和状态锚点后生成最后一行。 参考所有权是：
   - 基本映像：仅预留置源，而不是行生成输入
   - 方向空闲锚点：标识、facing/orientation 和可见的
     侧向特定标识的详细信息 — 始终为
     **Single-pose 单一图像**，从来没有多帧行
   - 状态锚：pose/state 词汇加上批准的状态
     身份渲染，仅适用于非运动状态
   - 运动运动 sheet/contact 表：脚接触相位和步态节奏
   - 配对基排：定时、比例和动画强度
   - 布局指南：仅帧数、槽、中心和边距
   行提示符必须将字符细节保留为已批准 空闲锚点输入和
   仅在动画上花费其自由度：肢体接触、ARM
   反向摆动、身体高度、躯干瘦、头波波形、头发弹跳和环接缝。
   不要要求行决定发夹面、服装细节、颜色、面部
   设计或其他身份特征。
   对于行车行，单个 running/walking 姿势锚不是有效行
   接地，除非它是多姿态缩略图总览的一部分
   左前和右前向接触可见。

6. **ATHCH-PET left/right GATE** — 保留 HATCH-PET 验证的 left/right
   模式。 先生成right/basis行，检查它，然后生成
   left/paired 行附有基行。 配对的行必须服从自己的
   目标方向空闲锚面以进行面对； 基行只有步态节奏、
   比例和动画强度。

7. **QA GATE** — 不要默默地前进。 记录 pass/fail 每级：
   - 基本怠速 QA
   - 方向锚 QA
   - 不对称标识 QA
   - 状态锚 QA
   - 提取和图集 QA
   - 运动连续性/环路接缝 / 方向可读性 QA

如果任何门失效，请停止该级或标记输出 `experimental`。

对于 45 度状态包，使方向成为单独的可视 SSOT：

- 首选默认值：创建并接受四个规范空闲方向锚 先：`idle-front-right`， `idle-front-left`、`idle-back-right`和`idle-back-left`。
- 从匹配的空闲方向锚点生成每个后续动作行。 例如，`working-front-left`、`running-front-left` 和 `walking-front-left` 都附加了接受的 `idle-front-left` 锚。
- 基本映像仅拥有预闲置源阶段。 方向空闲锚拥有行标识和 facing/orientation。 动作行拥有 motion/state。 不要将这些真理归为一种及时的负担。
- 如果四个方向空闲锚点尚不存在，请在生成动作行之前创建或重用一个接受的 4 方向方向 sheet/contact 工作表。
- 将该方向表附加到 **every** 45 度行。 仅将其用于 facing/orientation，而不是姿势、状态、身份或时间。
- 还为请求的行方向附加一根 **ingle 目标方向 Anchor** (`front-right`, `front-left`, `back-right`，或 `back-left`）。 更喜欢该方向的接受的空闲锚。 此锚点是该行的最高优先级参考。
- 每行提示必须正确命名：`front-right`、`front-left`、`back-right` 或 `back-left`。
- 如果生成的行平均为直front/back或纯侧视图，将其标记为`direction-failed`； 不要默默地将其重命名为不同的方向。

对于 left/right 边对：

1. 先生成基行：`running-right`。
2. 在继续之前检查基行。
3. 生成 `running-left` 作为步态节奏参考的基行附加。

基准侧行的参考顺序：

```text
idle-right.png -> references/layout-guides/running-right.png
```

配对侧行的参考顺序：

```text
idle-left.png -> raw/running-right.png -> references/layout-guides/running-left.png
```

对于任何四向 45 度状态，使用两行和两行 配对行：

1. 首先生成 `<state>-front-right`。
2. 生成 `<state>-front-left` 并附有 `raw/<state>-front-right.png` 作为配对行参考。
3. 首先生成`<state>-back-right`。
4. 生成 `<state>-back-left` 并附有 `raw/<state>-back-right.png` 作为配对行参考。

对于运动行，成对行引用是一个步态节奏参考。 do
不附加单个 running/walking 状态姿态作为主行参考； 它
将每一帧偏向一腿相位。 使用运动联系表、
选定周期或先前批准的基准行作为计时。 对于
非运动行，配对行引用是一个姿态和比例
参考：保持相同的道具尺度、身体大小、帧占用和动画
强度 同时改变方向。

基准行和成对行仍然需要方向表。 配对的行不允许复制基准面。

45 度基行的参考顺序：

```text
idle-<basis-direction>.png -> references/layout-guides/<basis-state>.png
```

45 度配对行的参考顺序：

```text
idle-<paired-direction>.png -> raw/<basis-state>.png -> references/layout-guides/<paired-state>.png
```

如果目标方向锚和配对 基本行冲突，仅针对定时、缩放和动画强度，服从面向的目标方向锚和成对的基行。

将此状态设置用于 45 度运行请求：

将此状态设置用于 45 度请求：

```json
{
  "states": {
    "running-front-right": { "frames": 8, "fps": 8, "loop": true, "action": "45-degree diagonal run toward camera-right and slightly toward the viewer; alternating foot contacts, arms counter-swing, ponytail bounces, continuous loop" },
    "running-front-left": { "frames": 8, "fps": 8, "loop": true, "action": "45-degree diagonal run toward camera-left and slightly toward the viewer; use the attached front-right row only as gait timing and mirrored phase reference, not identity; alternating foot contacts, arms counter-swing, ponytail bounces, continuous loop" },
    "running-back-right": { "frames": 8, "fps": 8, "loop": true, "action": "45-degree diagonal run away from viewer toward camera-right; three-quarter-back view, alternating foot contacts, arms counter-swing, ponytail bounces, continuous loop" },
    "running-back-left": { "frames": 8, "fps": 8, "loop": true, "action": "45-degree diagonal run away from viewer toward camera-left; use the attached back-right row only as gait timing and mirrored phase reference, not identity; three-quarter-back view, alternating foot contacts, arms counter-swing, ponytail bounces, continuous loop" }
  }
}
```

使用此状态集 45 度工作请求：

```json
{
  "states": {
    "working-front-right": { "frames": 6, "fps": 6, "loop": true, "action": "45-degree three-quarter-front view facing camera-right and slightly toward the viewer; working at a compact laptop or tablet held close and touching both hands; subtle typing, eye, and hair motion" },
    "working-front-left": { "frames": 6, "fps": 6, "loop": true, "action": "45-degree three-quarter-front view facing camera-left and slightly toward the viewer; use the attached front-right row only for scale, prop size, and motion intensity; working at a compact laptop or tablet held close and touching both hands; subtle typing, eye, and hair motion" },
    "working-back-right": { "frames": 6, "fps": 6, "loop": true, "action": "45-degree three-quarter-back view facing away toward camera-right; working at a compact laptop or tablet held close and touching both hands; subtle typing, shoulder, and hair motion" },
    "working-back-left": { "frames": 6, "fps": 6, "loop": true, "action": "45-degree three-quarter-back view facing away toward camera-left; use the attached back-right row only for scale, prop size, and motion intensity; working at a compact laptop or tablet held close and touching both hands; subtle typing, shoulder, and hair motion" }
  }
}
```

将此状态设置用于 45 度步行实验：

```json
{
  "states": {
    "walking-front-right": { "frames": 8, "fps": 6, "loop": true, "action": "45-degree diagonal walk toward camera-right and slightly toward the viewer; smaller stride than running; alternating foot contacts, gentle arm counter-swing, ponytail sway, continuous loop" },
    "walking-front-left": { "frames": 8, "fps": 6, "loop": true, "action": "45-degree diagonal walk toward camera-left and slightly toward the viewer; use the attached front-right row only as timing and mirrored phase reference, not identity; smaller stride than running; alternating foot contacts, gentle arm counter-swing, ponytail sway, continuous loop" },
    "walking-back-right": { "frames": 8, "fps": 6, "loop": true, "action": "45-degree diagonal walk away from viewer toward camera-right; three-quarter-back view; smaller stride than running; alternating foot contacts, gentle arm counter-swing, ponytail sway, continuous loop" },
    "walking-back-left": { "frames": 8, "fps": 6, "loop": true, "action": "45-degree diagonal walk away from viewer toward camera-left; use the attached back-right row only as timing and mirrored phase reference, not identity; three-quarter-back view; smaller stride than running; alternating foot contacts, gentle arm counter-swing, ponytail sway, continuous loop" }
  }
}
```

记录 `qa-notes.md` 中每一行的精确参考堆栈。 生成的基行不是第二个身份真值； 它只是一个成对行输入。 如果配对的行复制了错误的面向，则将该行报告为 `direction-failed`，而不是静默镜像或重命名。

<a name="advanced-gates"></a>
### 高级门

仅将这些门暴露给高级舱口式运行的调用者：

- **pose/state GATE** — 请求的状态行、帧数、fps 和循环标志
- **Cell Gate** — 单元宽度、单元高度和安全边距
- **Style Gate** — 一种明确的样式契约，如 `pixel-art-adjacent`、`2.5D chibi` 或 `3D-to-sprite`
- **Reference Gate** — 用于该行的 base/canonical/original/gait 引用

必须从 `sprite-request.json` 重新生成所有提示文本、指南、提取、Atlas 组合和 QA。 不要将单独的提示叉作为第二个真相表面。 如果高级门失败 QA，则将状态报告为失败或实验性，而不是默默地回退到静态或镜像结果。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
