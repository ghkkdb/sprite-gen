# Effects

`sprite-gen` 使用像素绘图或视频工作流创建非循环的附加视觉效果（突发、闪光、冲击）。

<a name="pixel-effects"></a>
## 像素效果

Claude 使用调色板亮度绘制像素网格 (8–48 px)：

```bash
sprite-gen pixel-draw --kind effect --subject 'a small orange fire burst' \
  --size 16 --frames birth,peak,decay,gone --candidates 1 --out-dir fire
```

- **Frames**：2–8 帧（默认：`birth,peak,decay,gone`；其他种类最多保留四个）。 如果内容发生变化且至少一帧可见，则允许使用空帧。
- **CONSTRAINTS**：没有固定的高度、脚或杂散火花检查。 原点以所有帧为中心。
- **OUTPUTS**：生成`effect.strip.png`，`effect.strip.json` `report.json`、预览和单个帧。
- **DARK SMOKE**：暗遮住烟雾不加光； 使用 `sprite`、`icon` 或色度模式进行正常混合。

<a name="video-pipeline"></a>
## 视频流水线

1. **PREPARE 画布**：
   ```bash
   sprite-gen video-canvas --still effect.png --state effect --out canvas.png
   ```
   接受RGBA 或黑色艺术品。 保留画布的尺寸和中心，黑色的复合材料 Alpha，并写入空的黑色 `canvas.end.png`。 帧覆盖功能被禁用。

2. **生成提示**：
   ```bash
   sprite-gen video-prompt --direction front --state effect --character 'A fiery explosion' > prompt.txt
   ```

3. **生成视频**：
   ```bash
   sprite-gen video --image canvas.png --last-frame canvas.end.png \
     --prompt-file prompt.txt --duration 3 --resolution 480p --out clip.mp4
   ```
   `canvas.end.png` 可单独通过 `--image` 对于文本驱动的内容。 适用标准提供商计费。

4. **EXTRACT帧**：
   ```bash
   sprite-gen video-frames --clip clip.mp4 --out-dir frames --alpha-mode brightness
   ```

5. **EXTRACT 生命周期序列**：
   ```bash
   sprite-gen video-loop --frames-dir frames/keyed --fps 24 --state effect \
     --cycle lifetime --out-dir result --name fire
   ```
   使用`frames/frames.report.json` 的FPS 设置播放。 效果运行时自动选择固定原点的寿命，而不需要粒子清理通过或边缘检查。 结束帧必须达到 alpha 0，因此序列干净地终止。

使用 `video-set` 自动化所有阶段：
```bash
sprite-gen video-set --base front=effect.png --states effect \
  --out-dir result --character 'A fiery explosion'
```
不需要每个方向的变化； 在运行时旋转单个正面效果。

<a name="brightness-alpha--rendering"></a>
## 亮度 alpha 和渲染

通道亮度在 $m = \max(r, g, b)$ 的 8 位通道中进行评估。 每个帧和效果都应用了一个 2 的共享楼层，报告为 `brightness_noise_floor=2`。 如果 $m \le 2$，所有 RGBA 通道都设置为零。 对于 $m > 2$，alpha 计算为 $a = m / 255$，直色被重构为 $u = c / a$，其中 $c$ 是黑色的源。 值 3 及以上不会通过减去地板而变暗。

加法输出计算为 $\min(255, b + a \cdot u)$ 相对于背景 $b$。 纯白色的添加剂输出干净地饱和为白色。 黑烟变得微弱，黑色不能遮挡； 渲染不透明烟雾时使用色键控。 虽然 PNG 和 WebP 保留部分 alpha，但 GIF 无法保留部分 alpha（[Pillow](https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html#gif)：透明度选项选择调色板颜色索引）。 视频终身 GIF 现在是烘焙黑色背景上的不透明预览。 它不是一个透明的覆盖层； 在白页上，它故意有一个纯黑色的矩形。 PNG 条带和 WebP 保持透明效果输出，保留部分 alpha 并以 alpha-zero cell/frame 结尾。 使用普通的 alpha 合成（不是加法）检查他们在白色上的正常阿尔法预览。

## Metadata

共享属性：
- `loop: false`, `hold_last: false`, `blend: add`
- `end_frame`：最终交付条带索引
- `anchor`：画布中心（相对于视频中的裁剪）

管道差异：
- **Pixel**: `events: []`
- **VIDEO**：`kind: lifetime`、`events: [{frame: <int>, name: "motion_peak"}]`、和 `source_cut.samples` 命名源帧。 视频 `<name>.loop.report.json` `gif` 对象包含 `background: "#000000"`、`opaque: true`、`corners_transparent: false`。 条带元数据 `blend: add` 保持不变。

GIF 和 WebP 播放一次。 视频 GIF 以完全不透明的黑色帧结束； 透明输出以空帧结束。 像素 GIF 行为没有改变。 条带可以对两个端点进行二次采样。

<a name="shared-code-reuse"></a>
## 共享代码复用

| 组件 | 复用详情 |
|---|---|
| `effect.on_black` | 黑色合成体提取自 `effect.canvas` 生成画布和视频 GIF 调用一功能 |
| `util.gif_utils.save_clean_gif` | 为预合成帧添加了显式 `opaque=True` 模式； 透明默认值保持不变 |
| `video.loop.verify_animation` | 仅验证每个帧的不透明度和角色 显式背景参数； 其默认的透明角检查和循环检查不变 |
| `write_webp` | 重用未更改 |
