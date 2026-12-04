<a name="ai-frame-interpolation-in-betweens"></a>
# AI 帧插值（中间）

> 拥有： 精灵帧的生成间隔，记录为 tak · 索引： [docs/README.md](README.md)

`sprite_gen/effects/interpolate.py` (`scripts/interpolate_frames.py`) **IN-BETWEEN
Frame** 在一国两帧之间 — open/closed 之间的半闭合眼睑
空闲框架，在发条和打击之间的中摆臂。

<a name="doctrine-position"></a>
## 理论位置

“AI 触摸原始生成”也适用于这里：插值是一个原始阶段 AI
步骤。 输出永远不是最后一帧——它被记录为 **TAKE**
(`raw/<state>.takes/<label>.png` + `states.<state>.takes` in `sprite-request.json`),
，并且逻辑帧始终由确定性提取路径烘焙（色度）
移除 → 组件 → 网格捕捉 → 共享调色板）。 策展人像任何其他拍摄帧一样在播放序列中订购新帧
。

<a name="backend-generative-codex--grok--flow-based-vfi-retired"></a>
## 后端：生成（Codex / Grok） — 基于流的 VFI 退役

后端是引擎自己的生成层（`sprite_gen.gen`）：两个对齐
帧作为参考图像进入，模型 **draws** 中间姿势。
默认提供商 `codex` (GPT `image_gen`)； `--provider grok` 选择 Xai Imagine。

基于流的 VFI (RIFE) 已退休 (Maintainer, 2026-07-17)。 原理，在
真实三路对比（HERO down_action 臂摆动，工作表 `tween-3way-compare.png`
在托盘中：VFI 对 *Motion* 进行光度内插，因此外观
变化以模糊的交叉淡入淡出； 生成中间位姿势
清洁离散像素。 法典最好地保留了身份； 格罗克漂流了； 里夫抹去了。

<a name="auth-prerequisites-applies-to-the-curator-tween-button-too"></a>
## 身份验证先决条件（也适用于策展人补间按钮）

生成始终通过 **Server 机器的图像提供程序 ** — browser/webview
永远不会看到或携带任何凭证。 补间按钮发布到本地策展
服务器，它使用共享图像提供程序（Codex 子进程或直接 Grok API）
机器本地凭证。

- 在运行Curation Server / CLI的机器上需要：
  - `codex` CLI 为 `--provider codex` 安装和登录 (CHATGPT OAuth)
  - 有效的 GROK 登录或 `XAI_API_KEY` 为 `--provider grok` （见 [将军](gen.md))
- 设置和提供程序拓扑：[`docs/gen.md`](gen.md)。
- 未经身份验证/必需的 Codex CLI 缺失 → 提供商大声失败，消息
  表面原样（CLI STDERR / 策展人状态栏）。 之间没有无声回退
  providers.

<a name="usage"></a>
## 使用方法

```bash
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/interpolate_frames.py \
  --run-dir <run> --state down_idle --between 1 2 \
  [--provider codex|grok] [--t 0.5] [--label blink_mid] [--extract]
```

- `--between A B` — 状态主条带上的帧索引（组件顺序）。
- `--provider` — 代后端； 默认 `codex`（3 路比较获胜者）。
- `--t` — 内插时间 (0, 1); 默认 0.5。 非中点值是在提示中表示的
  （“接近 A/B”）。
- `--label` — 取标签； 默认 `tween_<A>_<B>_t<t>`。 重新运行相同的标签
  会覆盖相同的 take 文件，并且不会复制 `takes` 条目 (幂等)。
- `--extract` — 之后运行 **FULL-BATCH** 重新提取。 部分提取是
  故意不提供：运行范围内的共享调色板是针对每个提取批次
  （变更日志 v1.56.17 已知限制），因此单状态提取物将遮蔽该行
  来自不同的调色板。

在策展人中，行标题 **tween** 按钮做同样的事情：打开
弹出窗口，单击两张卡片选择一对 （蓝色边框），选择 GPT/Grok，生成。
在后续全批次重新提取运行时，`/api/run` 报告忙碌 (503)
而不是清单一致性错误。

<a name="pipeline-internals"></a>
## 管道内部

1. 色度去除主条，提取组件，拧紧到实心 Bbox。
2. **Registration** (`register_row_frames`) 将两个帧放在一幅画布上，由
   上身 重叠 — 静态像素重合，因此模型将该对读取为
   “相同的绘图，只有移动的部分不同”。
3. 帆布垫在请求色度颜色上为 /32； 提示需要相同的平面
   色度背景，以便稍后提取器将其键出来。
4. `tween_prompt` 从请求真值中确定地组成提示（字符
   描述，色度，t）和 `sprite_gen.gen.generate_image()` 运行提供者
   将两个框架作为参考连接。
5. 生成的中间帧保存为 RAW； 提取重新导出状态
   行（该帧显示为 `<label>#0`），像素非假量化将其
   捕捉到逻辑网格上。

质量说明：判断结果 **After** 像素非假再量化，并用策展人的杂散像素进行修饰
如果需要，像素编辑器。 身份漂移是重新滚动
（再生了），而不是本地修复。

## Testing

`tests/test_frame_interpolation.py` 用注入的存根覆盖管道
插值器（对齐画布契约，提示合成，取写，请求
幂等、大声拒绝，包括未知提供者）。 真正的提供商
是手动行使的，而不是在 CI 中。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
