<a name="seamless-video-loop-ambient-clip--infinite-loop"></a>
# 无缝视频循环（环境剪辑→无限循环）

> 拥有：永久制作非循环环境剪辑环路（Rife Seam Bridge） — 与管道 B · 索引不同的工作： [docs/README.md](README.md)

转A **non-looping AI生成的环境视频 clip**（一个`sprite-gen gen`视频，一个
Seedance/Veo/Kling i2v剪辑，一个title/hero背景） **forever with
no 可见的 seam** — 用于标题屏幕背景、英雄循环、商店页面环境拍摄。

不要与 [`frame-interpolation.md`](frame-interpolation.md) 混淆：这是一个
**Generative** 用于 **SPRITE** 帧（身份保留，故意发作）
在那里退休）。 此文档是 **RIFE 光流插值 ** 用于桥接 **VIDEO
环路 Seam** — 另一项工作，其中 Rife 的流体变形完全正确。

<a name="why-ai-clips-dont-just-loop"></a>
## 为什么AI剪辑不只是循环

图像到视频模型绘制连续的非重复运动。 最后一帧从不
第一帧，通常在任何地方都有**NO**对的几乎相同的帧。 因此，
RAW 循环从结束状态大力切割回到起始状态，眼睛捕捉到“pop”。

本合同失败的常见方法：

- **crossfade seam** — 溶解是 *visible 作为淡入淡出 in/out*。 拒绝。
- **PING-PONG/REVERSE** (`forward + reverse`) — 数学上无缝，但运动
  播放 **BACKWARDS** 用于一半的循环（余烬落下，蜂蜜未滴水）。 拒绝。
- **A 模型原生 first/last-frame Loop** — 可用性和端点保证因
  提供商和相等的端点图像而异 不保证平等运动。 将其视为输入
  剪辑，不证明接缝是连续的。
- **trim 到最好的单帧匹配** — 将pop但仍然弹出，因为匹配
  两帧 *POSITION* 忽略其 *MOTION*（见下一节）。

<a name="the-pipeline"></a>
## 管道

两个阶段：以数值求出最佳的 **Forward** 环段，然后 **BRIDGE seam**
带 rife 的包裹是连续运动的，而不是切割或褪色。

<a name="1-find-the-loop-segment--match-flow-not-two-frames"></a>
### 1. 查找环段 — 匹配流，而不是两帧

提取帧（缩小速度），然后在候选剪切中 `(i, j)` 最小化成本
与 **both 位置和接缝处的运动 flow** 相匹配。 仅位置是不够的：
这些剪辑闪烁，因此 `velocity[t] = |frame[t+1] - frame[t]|` **alternates 每个 Frame**；
与位置相匹配但落在相反闪烁阶段的切割速度会跳跃。

```
cost(i, j) = Σ_k w_k · D(frame[i+k], frame[j+k])          # windowed position match (flow shape)
           + β · Σ_k w_k · |vel[i+k] - vel[j+k]|          # windowed velocity match (phase/speed)
```

- `w_k` = 小高斯窗口（半径~3帧），所以 *周围的轨迹*
  匹配，不仅仅是边界框架。
- `β ≈ 5`。 没有它，切割在速度不匹配上（在 T06 上测量：`|Δvel|` 0.28）；
  与它的速度对齐 (`|Δvel|` 0.04) 的位置质量相同。
- 约束 `j - i ≥ minlen` (~2.5 s) 以使循环不会太短。

选择的段是 `frames[i .. j]`，从完整剪辑中硬修剪（ `ffmpeg -ss i/fps
-t (j-i)/fps`). Play it forward; the only remaining discontinuity is the wrap `j → i`.

<a name="2-bridge-the-seam-with-rife"></a>
### 2. 用 rife 桥接缝

将包裹 `frame_j → frame_i` 与 **RIFE-NCNN-VULKAN** （神经光流
帧插值）并在段之后附加那些中间帧。 然后循环
向前播放，**morphs** `j → i` 作为连续运动，并包裹到 `i`。
不褪色，没有反向。

RIFE-NCNN-VULKAN 插值 **ONE** 每次调用中点，因此对 n 帧进行递归
（深度） 3 → 7 帧 ≈ 0.29 S 24 FPS:

```bash
R="rife-ncnn-vulkan"; J=frame_j.png; I=frame_i.png
"$R" -0 "$J" -1 "$I"  -o m.png                       # 50%
"$R" -0 "$J" -1 m.png -o q1.png ;  "$R" -0 m.png -1 "$I" -o q3.png    # 25% / 75%
"$R" -0 "$J" -1 q1.png -o e1.png ; "$R" -0 q1.png -1 m.png -o e2.png
"$R" -0 m.png -1 q3.png -o e3.png ; "$R" -0 q3.png -1 "$I" -o e4.png
# append after the segment frames, in order: e1 q1 e2 m e3 q3 e4, then re-encode at the clip fps
```

`frame_i` 本身是环路的第一帧，因此桥接在 `e4`（就在 `i` 之前）—
包裹 `e4 → i` 是又一小步。

<a name="verify-with-numbers-not-one-screenshot"></a>
## 用数字验证，没有一个截图

单一的仍然无法从暂停的第一帧中分辨出播放循环。 数字判断：

- **LOOP SEAM**：输出 `first-vs-last` 帧均值-abs-diff 应下降（T06：硬切割） 1.65
  → 射频桥 **0.87**)。 单独的帧差是必要的，不够——
  阶段 1 中的流匹配是消除 *VELOCITY* 实际读取的内容。
- **MOTION PRESENT**：`first-vs-mid` diff 应保持高位（暂停的剪辑显示 ~0）。
- 确认 **built** 播放器实际上是 *playing*（不显示静态回退
  相同场景），捕获两帧~1.5 s 分开并分解它们 — 运动 ⇒ 视频播放。

## Tools

- **RIFE-NCNN-VULKAN**（Nihui，预构建的macOS版本） — 通过
  Vulkan/MoltenVK（在M4 Max上验证）。 船舶型号集（`rife-v4`、`rife-anime`、…）；
  流体环境运动的默认值为 FINED。
- **FFMPEG** — 帧提取、修剪和重新编码。 `minterpolate`（它的内置
  运动补偿插值）是一个回退，但在隔离的
  2 帧对上是基于块的，并且失败； 更喜欢盛行。

<a name="runtime-note"></a>
## 运行时说明

对于 game/app，将循环剪辑作为玩家的本机编解码器运送，让玩家循环
（统一） `VideoPlayer.isLooping = true`，HTML `<video loop>`）。 因为接缝已经在文件中
无缝，引擎的普通循环不需要交叉淡化。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
