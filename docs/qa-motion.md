<a name="motion-continuity-qa-blocking--sprite-gen-reference"></a>
# 动作连续性验收

路线 A 的每一行动作都要看完整播放效果。帧数正确、背景透明、角色一致只是单帧检查，不能代替动作验收。路线 B 的视频循环先按 [循环修复](loop-repair.md) 与 [循环审查](loop-review.md) 处理。

运行以下命令为每个动作生成逐帧总览和 GIF：

```bash
$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/preview_animation.py \
  --run-dir <target>/assets/generated/sprites/<character-id>
```

`qa/<state>-contact.png` 从左到右展示各帧，使用棋盘格作为检查背景。`qa/<state>.gif` 按该动作的 `fps` 播放，使用专用透明索引和第 2 种帧处置方式保留透明效果。

<a name="판정-기준"></a>
## 判定标准

- **循环位移**：检查走跑节奏、肢体动作、脚底接地以及方向和速度是否符合要求。角色应呈现连续的位移感。
- **实验性动作**：`walk`、`run`、`frontwalk` 和 `45-frontwalk` 在动作连续性通过前，报告仍应标为实验性。
- **首尾衔接**：当 `loop: true` 时，最后一帧应自然回到首帧。可见的跳变判定为失败。
- **单次动作**：攻击、跳跃、受伤和挥手等 `loop: false` 动作应有清晰的开始、过程和结束。
- **人形关节**：逐帧检查膝盖、肘部、髋部和手，尤其留意肢体缺失、多余肢体以及长度突变。
- **独立复核**：人形动作适合将 `qa/<state>.gif` 或总览图交由另一次视觉检查，确认动作连续性、帧间身份一致性、接缝、解剖和抖动。

<a name="실패-시"></a>
## 验收失败时

静止摇晃、抖动、人体结构错误、角色外观漂移或首尾硬接缝，都应通过重新生成相应动作行解决。视频路线先由处理程序修复跳帧、截取区间和周期长度，修复范围之外的问题再考虑重拍。

将每个动作的结论记录在 `qa-notes.md`。

<a name="related"></a>
## 相关文档

- [项目技能](../SKILL.md) 记录自动检查清单和报告格式。
- [动作与帧数](states-and-frames.md) 区分默认支持和实验性动作。
- [走跑筛帧](locomotion-curation.md) 说明如何从已有帧手工选取周期。
