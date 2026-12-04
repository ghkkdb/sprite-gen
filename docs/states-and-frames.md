<a name="states--frame-counts--sprite-gen-reference"></a>
# 状态和帧计数 — sprite-gen 参考

> 拥有：请求哪些状态以及每个帧的数量 · 索引： [docs/README.md](README.md)

> `SKILL.md` 场景详细信息与集线器分离。 在确定要请求的列表和帧数时，请遵循此文档。

<a name="video-path-state-defaults"></a>
## 视频路径状态默认

视频路径默认值 视频路径，独立于分量行的简单状态。 模式 `once` 执行从初始姿势转换为稳定的最终姿势的单个动作，跳过返回运动，没有接缝门或包裹校正。 模式 `one-shot` 执行需要接缝闭合的 `rest -> action -> rest` 循环。

六个州自动选择 `once` 横过 `sprite-gen video-prompt`, `sprite-gen video-set`, 和 `sprite-gen video-loop --cycle auto`。 默认为 `idle`, `walk`, `run`, `jump`, 和 `attack` 保持不变。 循环状态（`idle`, `walk`, `run`, `talk`, `blink`, `breathe`) 拒绝明确 `--cycle once`，但覆盖允许 `jump`, `attack`，或自定义操作。

这些默认值是预设。 `--play loop|once-return|once-hold|lifetime` (`video-set`, `video-prompt`) 以 `--motion` 描述的模式拍摄请求名称 — 命名状态或您自己的单词 在桌子上，一个块） - 端框引脚、提示的结尾、切割和条带的 `loop` 跟随它。 以下六个状态仅使用一次保持、`effect` 寿命和循环状态仅循环。 请参阅 [PLAY 模式 ](video-pipeline.md#play-modes)。

动议提示请求 0.4 持有。 解剖学在身体计划中保留（`quadruped`, `legless`)。 空间需要对称的侧边距 `death` 和 `hurt_hold`, 架空空间 `cast` 和 `transform`，和下降空间 `land`; 边境接触被拒绝。 候选末端姿势几何要求中值端窗口高度 <= 初始高度的 80% `death` 和 `fall`，而其他四个需要改变几何图形（保守几何屏幕；视觉上检查语义姿势）。 您自己玩过的一次性动作，或任何其他状态削减 `--cycle once`，用它的绘图筛选，所以在一个不变的身体轮廓中改变的姿势计数，第一幅画回来的姿势没有（[终端门](video-pipeline.md#video-processing-pipeline-and-terminal-gate))。 根置换元数据被省略。 看 [video-pipeline.md](video-pipeline.md) 用于门和元数据详细信息。

| 状态 | 结束姿势 |
|---|---|
| `death` | 俯卧在地上 |
| `fall` | 接地静止姿势 下跌 |
| `land` | 低 蹲伏后的蹲伏 |
| `cast` | 凸起机身或正体在铸造姿势中无效 |
| `hurt_hold` | HELD RECOIL |
| `transform` | 最终变更表格 |

<a name="simple-mvp-scope"></a>
## 简单 MVP 范围

默认用户 Promise 是故意简单的：

> A Codex 用户安装此技能，提供 character/base 图像和一个或多个简单操作，然后接收精灵表、GIF 预览和 QA 注释。

不将默认路径构图为游戏就绪的人形运动。 当前的 Codex/image-gen 路径擅长短可读的姿态变化、身份保留行、色度清理、图谱组成和 QA。 它还不够可靠，无法为类人生物提供精确的循环运动。

Default/simple states:

- `idle` — 稳定默认。 使用 4 帧，循环 true。
- `jump` — 作为短非循环动作的稳定默认值。 使用 4 帧，循环 false。
- `attack` — 作为短非循环动作的稳定默认值。 使用 4 帧，循环 false。
- `wave` — 简单的手势，但仅作为非循环稳定，除非该行包含返回空闲帧。 使用4帧，默认循环false； 仅当最终帧有意返回第 1 帧时才使用 5 帧。
- `talk`、`blink`、`bounce`、`hurt`、`celebrate`、 `magic_cast` — 允许简单的候选，但在通过之前仍然需要 Motion QA。

实验状态：

- `walk`、`run`、`frontwalk`、`45_frontwalk`等 循环运动。
- 需要精确的足部接触交替或相位对称的方向循环。
- 用户需要游戏就绪运动而不是可读预览动画的任何状态。

对于实验状态，除非运动 Qa 通过，否则将它们报告为 `qa-notes.md` 中的实验。 切勿默默地将弱 walk/run 行提升为与简单 MVP 输出相同的状态。

<a name="quick-path-for-simple-animations"></a>
## 简单动画的快速路径

当用户要求“简单精灵动画”时，更喜欢这个请求形状，除非他们另有指定：

```json
{
  "states": {
    "idle": { "frames": 4, "fps": 4, "loop": true, "action": "subtle breathing and one blink" },
    "attack": { "frames": 4, "fps": 8, "loop": false, "action": "simple windup, strike, recovery attack pose sequence with no detached effects" },
    "jump": { "frames": 4, "fps": 8, "loop": false, "action": "simple jump arc: crouch, takeoff, airborne, landing" }
  }
}
```

add `wave` 默认情况下，仅作为非循环手势：

```json
"wave": { "frames": 4, "fps": 6, "loop": false, "action": "friendly hand wave gesture; arm changes clearly while feet stay planted" }
```

简单 MVP 通行证要求：

- 自动提取和 Atlas 报告通过
- `qa/<state>.gif` 按要求读取 简单动作
- 环路缝通用于循环状态
- 非循环状态有清晰的 start/middle/end 姿势 进展
- `qa-notes.md` 记录 `pass`、`best-effort` 或 `experimental` 每个状态

<a name="frame-count-guidance"></a>
## 帧数指南

保持默认简单操作简短。 更多帧不会在当前分量行图像生成路径中自动创建更流畅的动画：

- `4` 帧是简单动作的默认稳定范围。
- `5` 非循环手势需要返回到空闲姿势时，可以接受帧。
- `6` 框架是简单的人形一击默认值的保守上边缘。
- `8` 框架是孵化宠物式的先进领域，不禁止。 仅当 extraction/motion QA 通过时，将其用于紧凑的吉祥物、运动行或显式实验。
- `9` 和 `12` 帧是 **NOT** 默认简单设置。 在验证运行中，他们在添加有用的中间体之前增加了重复主体、empty/sparse 帧、槽折叠和提取失败。

如果用户要求 9 或 12 帧，则将其作为显式实验运行，并诚实地报告 `duplicate-heavy`、`blur/merge` 或 `extract-fail` 将其视为正常通行证。

<a name="related"></a>
## 相关文档

- [`../SKILL.md`](../SKILL.md) — 规范行为契约
- [`directional-anchor-workflow.md`](directional-anchor-workflow.md) — 방향성/45도/locomotion 状态的锚链
- [`qa-motion.md`](qa-motion.md) - 运动连续性判断标准
