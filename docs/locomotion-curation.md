<a name="locomotion-curation--clean-gif-export--sprite-gen-reference"></a>
# 运动策划和清洁 GIF 导出 — 精灵生成参考

> 拥有：手动选定循环，清洁 GIF 导出 · 索引： [docs/README.md](README.md)

<a name="manual-selected-cycle"></a>
### 手动选定周期

生成的运动行包含可用 帧但整行失败运动 QA，不要假装整行通过并且不要求图像生成重新绘制锁定的峰值帧。 保留生成的帧真值并制作一个单独的选定循环工件：

```bash
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/compose_selected_cycle.py \
  --run-dir <target>/assets/generated/sprites/<character-id> \
  --state running-right \
  --frames 2,3,4,5 \
  --name running-right-selected-2-3-4-5 \
  --delay-ticks 19 \
  --note "human QA selected current best right-run loop"
```

这写道：

```text
qa/<name>.gif
qa/<name>-contact.png
qa/<name>.json
```

`qa/<name>.json` 是选定的循环 SSOT：它记录源状态，精确 每个源帧的基于 1 个的选定帧号、运行时基于零的帧索引、delay/duration 和 SHA-256。 运行时集成可以使用选定的基于零的帧顺序来使用原始 Atlas，或者从该清单中显式导出派生的 Atlas。

使用此路径进行用户批准的手动运动策划。 它不是静默回退：报告全行运动失败并且选定的子集是可接受的可用循环。

对于今天精确的人形运行，最可靠的途径是候选生成加人帧选择。 生成几行候选行，保留最佳提取的帧，并让用户为 `compose_selected_cycle.py` 选择或重新排序基于 1 的帧序列。 暂时不承诺自动帧顺序选择； 如果该行仅在手动拾取后工作，则将其记录为 `qa-notes.md` 中的当前限制。

<a name="clean-gif-export"></a>
### 清洁 gif 导出

每当您需要从提取的帧或人工选取的帧顺序中获得可共享的透明 GIF 时，请使用 `compose_sprite_gif.py`。 除非您正在调试，否则不要使用 ad-hoc `magick` 命令手动滚动 GIF。

```bash
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/compose_sprite_gif.py \
  --frame-dir <target>/assets/generated/sprites/<character-id>/frames/running-right \
  --frame-order 2,1,5,3 \
  --delay-ticks 14 \
  --output <target>/assets/generated/sprites/<character-id>/qa/running-right-picked.gif \
  --contact-output <target>/assets/generated/sprites/<character-id>/qa/running-right-picked-contact.png \
  --manifest-output <target>/assets/generated/sprites/<character-id>/qa/running-right-picked-gif.json
```

延迟刻度为 GIF/ImageMagick 刻度：`14` 表示每帧约 140 ms，`20` 表示约 200 ms， `30` 意味着大约 300 毫秒。 允许特定于状态的时序，但必须在输出清单或最终交付说明中明确。 典型的预览配置文件可以是：

```text
base/idle/rest/working/talking/success = 20 ticks
running = 14 ticks
sleep = 30 ticks
```

清洁 GIF 不变式：

- 源 PNG 帧仍然是真实的。 GIF 只有帧顺序和时间。
- 另存为透明 GIF，具有专用的透明调色板索引。
- 使用处置方法 2，因此每帧在下一帧绘制之前清除。 这可以防止浏览器预览中的“通过”重影显示。
- 对循环状态使用无限循环 (`loop-count 0`)。
- 将联系表与 GIF 分开。 联系表可以使用检查器背景进行检查； runtime/shareable GIF 应保持透明度。
- 如果一个循环仅在丢弃或重新排序帧后起作用，则记录选定的基于 1 的帧顺序。 不要将其隐藏为自动通行证。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
