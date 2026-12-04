# sprite-gen 文档索引

从想要的产物出发选择流程。中文网页以路线 A 为入口，命令行还提供视频处理、图像导入、素材处理和场景渲染。

```mermaid
flowchart LR
    subgraph A["A · 动作图集"]
        a1[prepare] --> a2["gen · gen-set"] --> a3[extract] --> a5[compose-atlas]
        a5 -.-> a4["curation（可选）"]
        a4 --> a5
    end
    subgraph B["B · 视频转透明动画"]
        b1[video-canvas] --> b2[video] --> b3[video-frames] --> b4[video-loop]
        b5[video-set] -.批量执行.-> b1
        b4 --> b6[video-cycle-align] --> b7[video-sway]
        b6 --> b8[video-set-sheet]
        b7 --> b8
    end
    subgraph C["C · 导入与切图"]
        c1[cutout] ~~~ c2[slice-sheet] ~~~ c3[unpack-atlas]
    end
    subgraph D["D · 图集后期处理"]
        d1[recolor] ~~~ d2[breathe] ~~~ d3[export-*]
    end
    subgraph E["E · 独立素材工具"]
        e1[background-tile] ~~~ e2[shadow] ~~~ e3[inspect-motion] ~~~ e4[inspect-holds]
    end
    subgraph S["S · 场景合成"]
        s1["现有素材与 scene.json"] --> s2[scene-render]
        s1 --> s3[scene-inspect]
    end
```

| 流程 | 入口 | 命令 |
| --- | --- | --- |
| **A · 动作图集** | [运行目录契约](run-contract.md) | `prepare` → `gen` / `gen-set` → `extract` → `compose-atlas`，可用 `curation` 筛帧后重做图集 |
| **B · 视频转透明动画** | [视频处理流程](video-pipeline.md) | `video-canvas` → `video` 或 `video-prompt` → `video-frames` → `video-loop`。批量处理用 `video-set`，其他工具有 `video-cycle-align`、`video-sway`、`video-sway-inspect`、`video-set-sheet`、`video-stop`、`video-chain` 和 `handed-check` |
| **C · 导入与切图** | [精灵表切分](sheet-slicing.md) | `cutout`、`slice-sheet`、`unpack-atlas` |
| **D · 图集后期处理** | [重新配色](recolor.md) | `recolor`、`recolor-palette`、`breathe`、`export-pngs`、`export-aseprite` |
| **E · 独立素材工具** | [素材处理工具](asset-tools.md) | `background-tile`、`shadow`、`inspect-motion`、`inspect-holds` |
| **S · 场景合成** | [场景](scene.md) | `scene-render`、`scene-inspect` |

`sprite-gen --help` 按 [代码分类](../sprite_gen/_modules.py) 展示各命令。

## 项目与开发

| 文档 | 内容 |
| --- | --- |
| [产品规格](SPEC.md) | 用户、项目范围和三条工作路线的验收标准 |
| [决策记录](DECISIONS.md) | 现有方案的选择理由与复议条件 |
| [当前任务](TASKS.md) | 接下来的工作和验收条件 |
| [操作手册](RUNBOOK.md) | Windows 启动、模型配置、项目测试与发版入口 |
| [变更记录](../CHANGELOG.md) | 根目录的版本历史 |

## 发起生成任务

| 文档 | 内容 |
| --- | --- |
| [用户流程](user-workflow.md) | 图像与精灵生成请求、账户检查、筛帧与默认偏好 |
| [动作图集流程](atlas-workflow.md) | 通过图像模型生成动作条带、提取帧并打包 |
| [特效](effects.md) | `pixel-draw --kind effect`、`video-frames --alpha-mode brightness`、`video-loop --cycle lifetime` |

## 架构与文件约定

| 文档 | 内容 |
| --- | --- |
| [运行目录契约](run-contract.md) | 阶段、参数、文件结构、筛帧网页、原子写入和并发边界 |
| [架构](architecture.md) | 模块分工、参数来源、图格模型、帧提取和引擎清单 |
| [动画循环比较](loop-comparison.md) | 循环产物摘要、可比较的质量指标及无法判断的情形 |

## 动作图集的输入

| 文档 | 内容 |
| --- | --- |
| [动作与帧数](states-and-frames.md) | 选择动作、帧数和时序 |
| [主体类型](subject-profiles.md) | `character` 与 `effect` 的有效像素门槛 |
| [像素对齐](pixel-unfake.md) | `fit` 与 `pixel_unfake` 如何统一像素网格和动作对齐 |
| [色键与 Alpha](chroma-alpha.md) | 选择底色并排查提取后的透明边缘 |

## 模型生成与运动处理

| 文档 | 内容 |
| --- | --- |
| [图像生成](gen.md) | `gen`、`gen-set`，以及提供方、账号、默认选择、透明输出和动作条带 |
| [像素网格直绘](pixel-draw.md) | 实验性的文本模型像素直绘、批量、候选与 G1–G8 质检 |
| [标题字生成](logo.md) | 标题字生成、色键提取、光晕与文字检查 |
| [提示词组装](prompt-assembly.md) | 程序如何合并用户输入、构图信息、角色朝向和动作要求 |
| [视频生成](video.md) | 生成、续写、编辑和恢复视频任务 |
| [视频处理流程](video-pipeline.md) | 安全画布、抽帧抠像、裁剪周期、帧条带和批量输出 |
| [循环审查](loop-review.md) | 自动循环判断、步态歧义、验证图与截取覆盖项 |
| [循环修复](loop-repair.md) | RIFE 模型、部署、补帧、速度调整、接缝与质量门槛 |
| [中间帧生成](frame-interpolation.md) | 在两个已有姿势之间生成候选中间帧 |
| [环境视频无缝循环](seamless-video-loop.md) | 为完整视频制作循环接缝 |
| [脸部组件](face-parts.md) | 脸部素材请求、说话表情、播放器和烘焙 |

## 筛选与后期处理

| 文档 | 内容 |
| --- | --- |
| [筛帧网页](curation.md) | 候选筛选、成品编辑和 `curation.json` |
| [呼吸动画](breathing.md) | 待机呼吸层、参数与静止姿势处理 |
| [走跑筛帧](locomotion-curation.md) | 手工选择动作周期并导出 GIF |
| [重新配色](recolor.md) | 调色板替换、配色候选和 `variants/` 报告 |
| [引擎导出](engine-export.md) | 提供给 Phaser 与 Flame 的 Aseprite 兼容 JSON |

## 素材、场景和特定输入

| 文档 | 内容 |
| --- | --- |
| [素材处理工具](asset-tools.md) | 平铺背景、投影、共有资产格式和接地测量 |
| [场景](scene.md) | 图层、相机、光照、镜头和场景渲染产物 |
| [朝向基准流程](directional-anchor-workflow.md) | 从角色图建立分方向的待机基准，再生成各方向动作 |
| [精灵表切分](sheet-slicing.md) | 网格表分割、立绘提取和透明杂边清理 |

## 验证与发布

| 文档 | 内容 |
| --- | --- |
| [动作质量检查](qa-motion.md) | 判断动作连贯性与角色一致性 |
| [命令能力清单](capabilities.md) | `sprite-gen capabilities`、参数和模型调用方式 |
| [解释器约定](interpreter.md) | 虚拟环境与依赖定位 |
| [改名检查](rename-gate.md) | 重命名命令、配置键或术语时必须联动的接口 |
| [发版规范](release.md) | Git 标签、Linux 和 GPU 发布流程以及产物归档 |
| [故障排查](troubleshooting.md) | 常见失败症状、原因和诊断方法 |
