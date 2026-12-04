<a name="execute-the-existing-row-sprite-pipeline"></a>
# 动作图集生成流程

本页说明如何将各行动作生成、提取并合成图集。请求与交付时的选择见 [用户流程](user-workflow.md)。阶段参数和产物目录以 [运行目录契约](run-contract.md) 为准。

<a name="lock-the-base-before-preparing-a-run"></a>
## 准备角色基准图

使用一张比例、风格和朝向都已确认的全身待机图，确保角色完整入画。像素画流程需要基准图具备可以测量的像素网格。没有现成基准图时，先用选定的提供方生成并确认角色外观。处理多方向动画时，后续动作使用对应的朝向基准帧，参见 [朝向基准流程](directional-anchor-workflow.md)。

<a name="execute"></a>
## 执行步骤

1. **准备请求**。在 `sprite-request.json` 中记录帧格尺寸、边距、色键、动作、帧数、帧率以及图像对齐策略。根据角色实际颜色 [选择色键](chroma-alpha.md)。程序会从请求生成提示词和布局参考图。
2. **生成动作条带**。Codex 图像路线使用 `gen-set --provider codex`。角色基准图可以来自另一提供方。每行带上已确认的角色参考图和对应布局参考图，额外的运动参考记入 `qa-notes.md`。参见 [图像生成](gen.md)。
3. **提取透明帧**。用项目提取器移除色键、分开姿势、执行像素处理并将角色放入透明帧格。可分离的姿势即使越过参考格线也能提取，但遮挡、裁切造成的缺失像素需要重新生成。
4. **合成并验收**。生成图集、运行时清单和动画预览。检查空帧、残留底色、边缘和角色一致性，再按 [动作连续性验收](qa-motion.md) 看完整播放。降低预览速度可以帮助检查疑点，实际质量仍按动作本身判断。
5. **交付**。按 [用户流程](user-workflow.md) 提供已检查的产物。

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen prepare --out-dir /absolute/run \
  --character-id example --base-image /absolute/base.png --request /absolute/request.json
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen gen-set --run-dir /absolute/run --provider codex
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen extract --run-dir /absolute/run
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen compose-atlas --run-dir /absolute/run
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen compose-gif --run-dir /absolute/run --out-dir /absolute/run/previews
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen inspect --run-dir /absolute/run
```

引擎按 `manifest.json.frame_layout` 读取帧位置。AI 用于生成条带，清理帧和打包由程序完成。参见 [架构](architecture.md)、[主体类型](subject-profiles.md)、[呼吸动画](breathing.md) 与 [重新配色](recolor.md)。
