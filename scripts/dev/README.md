<a name="scriptsdev--maintainer-experiments-not-pipeline-stages"></a>
# scripts/dev — 维护者实验，不是管道阶段

这些不是 `sprite-gen` 动词，技能从不需要它们。 每一个都是
测量值或证明现在生活在包裹或其文档中的规则：

| 脚本 | |
|---|---|
| `breathe_mutation_battery.py` | 植物每个呼吸-契约突变并检查测试咬合 （退出 0 = 每咬合） |
| `measure_align_sigma.py` | 每帧水平抖动 σ `fit.align_x` 变体在源运行的原始条带 |
| `check_visible_magenta.py` | 色谱泄漏防护 (`sprite_gen.frames.check_visible_magenta`) |
| `source_restoration_demo.py` | 源头恢复在带有两个熔化单元的绘图行走器上端到端 （[LOOP-COMPARISON](../../docs/loop-comparison.md#restoring-the-active-cut-from-source)）：`video-source-manifest`，然后`video-loop-repair`和`video-loop-compare`两次 （每个 `improved`）和第三个不更改任何内容的请求； 仅在每次检查保持时退出 0。 编写发布展示 GIF 和没有路径或时间的 `summary.json` (`--out-dir <new dir>`) |

使用项目解释器运行它们 （`.venv/bin/python scripts/dev/<name>.py`）。
