<a name="engine-export"></a>
# 导出到游戏引擎

`sprite-gen export-aseprite` 为已合成的图集导出 Aseprite 兼容 JSON，可交给 Phaser 或 Flame 的加载器。导出会引用原有 PNG，供引擎在运行时读取。

先运行 `compose-atlas`，再运行：

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen export-aseprite --run-dir <run-dir>
```

默认得到 `<run-dir>/exports/aseprite.json`，并与 `manifest.json.game_input` 指向的 `sprite-sheet-alpha.png` 配套。图集中已包含按 `curation.json` 生效的选帧、顺序、变换、像素编辑、副本和呼吸帧。

<a name="mapping"></a>
## 字段对应

| sprite-gen 清单 | Aseprite 兼容 JSON |
| --- | --- |
| `frame_layout.rows.<state>[i]` | `frames[]` 中按播放顺序排列的矩形 |
| `animation.rows.<state>.durations_ms[i]` | 该帧的 `duration`，单位为毫秒 |
| 动作名和全局帧范围 | `meta.frameTags[]` |
| `game_input` | `meta.image` |
| `frame_layout.sheetWidth` / `sheetHeight` | `meta.size` |

重复使用的图格按播放顺序获得不同帧索引，并保留相同的取图矩形。

## Phaser

Phaser 支持数组和映射形式的 Aseprite JSON，并按 `meta.frameTags` 创建动画。默认输出 `json-array`，包含字符串形式的全局帧索引、标签范围及每帧的显示时长。

```javascript
this.load.aseprite('hero', 'sprite-sheet-alpha.png', 'aseprite.json');
this.anims.createFromAseprite('hero');
this.add.sprite(100, 100, 'hero').play('idle');
```

[Phaser AnimationManager](https://docs.phaser.io/api-documentation/4.0.0/class/animations-animationmanager) · [实现源码](https://github.com/phaserjs/phaser/blob/master/src/animations/AnimationManager.js)

<a name="flutter-and-flame"></a>
## Flutter 与 Flame

Flame 的 `SpriteAnimation.fromAsepriteData` 读取 `frames` 映射的全部值，每份 JSON 形成一个动画。请按动作分别导出：

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen export-aseprite --run-dir <run-dir> --format json-hash --split-states
```

例如 `exports/aseprite/idle.json` 和 `walk.json`，均使用从 `0` 开始的动作内索引，共用图集 PNG，并保留每帧的毫秒时长。 [Flame 实现源码](https://github.com/flame-engine/flame/blob/main/packages/flame/lib/src/sprite_animation.dart)

<a name="limits"></a>
## 使用范围

- 当前测试验证输出结构与加载器要求的字段。浏览器中的 Phaser 或 Flutter 运行效果应在目标项目验证。
- 循环选项仍由 `manifest.json` 的 `loop` 字段提供。Aseprite 标签表示帧范围与播放方向，Flame 构建默认循环动画。
- Aseprite 兼容 JSON 由合成后的 CLI 命令导出。输出路径须位于运行目录内，否则命令会拒绝写入。按动作拆分时先准备完整输出目录，再一并发布。

<a name="related"></a>
## 相关文档

[文档索引](README.md)
