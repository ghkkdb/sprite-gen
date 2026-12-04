<h1 align="center">sprite-gen</h1>

<p align="center"><b>从一张角色图生成游戏用精灵图集、透明动画和帧数据。</b></p>

<p align="center">

**简体中文** · [快速开始](#快速开始) · [文档索引](docs/README.md) · [上游原项目](https://github.com/aldegad/sprite-gen)

</p>

## 项目来源

本仓库 [ghkkdb/sprite-gen](https://github.com/ghkkdb/sprite-gen) 基于 Alex Kim（`aldegad`）维护的 [aldegad/sprite-gen](https://github.com/aldegad/sprite-gen) 二次开发。改造从上游提交 [`18e8d74`](https://github.com/aldegad/sprite-gen/commit/18e8d74fb9635bfa928109838d539728e4325929) 开始，保留了原项目的 Git 历史、Python CLI、精灵图生成与导出流程、手动组帧画布和动作筛帧页。

`ghkkdb` 版本增加了中文生成工作台、Windows 一键启动脚本，以及网页里的模型选择、候选重抽、动作预览和下载操作。可查看 [相对上游基线的改动](https://github.com/ghkkdb/sprite-gen/compare/18e8d74...main)，或阅读 [改造前的上游中文说明](https://github.com/aldegad/sprite-gen/blob/18e8d74fb9635bfa928109838d539728e4325929/README.zh-Hans.md)。

## 快速开始

### Windows 中文生成工作台

安装 Python 3.11 或更高版本，然后在 PowerShell 执行：

```powershell
git clone https://github.com/ghkkdb/sprite-gen.git
cd sprite-gen
.\start-studio.bat
```

已有本仓库时，直接在项目目录运行 [start-studio.bat](start-studio.bat)。脚本首次启动会创建 `.venv` 并安装依赖，随后自动打开本地网页。如果浏览器未弹出，打开终端显示的地址。按 `Ctrl+C` 停止服务。

在网页中新建项目，上传角色基准图或输入描述，然后设置动作、帧数、帧率和循环。调用模型时按所选提供方配置登录或密钥。选择外部生图时，从页面获取提示词与布局参考，生成后把图像传回工作台。默认输出在 `outputs/`，图集 PNG、帧数据和 GIF 可从成品区下载。 [操作手册](docs/RUNBOOK.md) · [环境变量示例](.env.example)

### 上游原版保留的网页入口

在当前仓库的 PowerShell 中使用已安装依赖的 `.venv`。下面两个命令分别启动独立页面：

```powershell
# 手动组帧画布，可在网页里选择素材目录
.\.venv\Scripts\python.exe -m sprite_gen.cli compose --lang zh-CN

# 动作筛帧、排序、预览与导出。将路径替换成自己的生成目录
.\.venv\Scripts\python.exe -m sprite_gen.cli curation --run-dir '<生成目录>' --lang zh-CN
```

筛帧页的生成目录必须包含 `sprite-request.json`。这两个入口可以直接处理现有素材。 [上游原版命令与用法](https://github.com/aldegad/sprite-gen/tree/18e8d74fb9635bfa928109838d539728e4325929) · [筛帧说明](docs/curation.md)

## 上游原版演示

<p align="center">
  <a href="https://youtu.be/zVu9YlbPtog"><img src="docs/assets/hero-v2-party.gif" width="960" alt="sprite-gen v2 动画展示：圣骑士、狼与史莱姆" /></a>
</p>

上游作者从单张静态图生成角色动画，由 sprite-gen 提取透明循环并合成演示。部分使用该工具制作的美术也出现在上游作者开发的 [Dungeon Sookuma](https://store.steampowered.com/app/5045950/) 中。

## 开始使用

你也可以从命令行或通过 Codex、Claude 等智能体运行生成流程。精灵图集和单张图像的默认设置可分别保存，一次性请求只影响当次运行。 [用户工作流与默认值](docs/user-workflow.md)

## 流水线、独立工具与场景

两条精灵图流水线是有序的生成流程。工具组包含彼此独立的命令；场景创建是一个消费成品素材的可选工作流。`sprite-gen --help` 会打印这张地图，并按拥有各命令的代码域进行分组。

```mermaid
flowchart LR
    subgraph A["A · 图集行"]
        direction LR
        a1[prepare] --> a2["gen · gen-set"] --> a3[extract] --> a5[compose-atlas]
        a5 -.-> a4["curation（可选）"]
        a4 --> a5
    end
    subgraph B["B · 视频 → 循环"]
        direction LR
        b1[video-canvas] --> b2[video] --> b3[video-frames] --> b4[video-loop]
    end
    subgraph C["C · 实用工具"]
        direction LR
        c1[cutout] ~~~ c2[slice-sheet] ~~~ c3[unpack-atlas]
    end
    subgraph D["D · 后期处理"]
        direction LR
        d1[recolor] ~~~ d2[export-*]
    end
    subgraph E["E · 素材工具（独立）"]
        e1[background-tile] ~~~ e2[shadow] ~~~ e3[inspect-motion]
    end
    subgraph S["S · 场景（可选）"]
        s1["现有素材 + scene.json"] --> s2[scene-render]
        s1 --> s3[scene-inspect]
    end
```

| 流水线 / 工具组 / 工作流 | 输入什么 → 输出什么 | 文档 |
|---|---|---|
| **A · 图集行** | 一张静态图 + 一组状态列表 → `sprite-sheet-alpha.png` + `manifest.json.frame_layout`，并在待机姿势上烘焙 **Breathe** | [run-contract](docs/run-contract.md) · [breathing](docs/breathing.md) |
| **B · 视频 → 循环** | 一张静态图 → 每个状态一份无缝透明 GIF / WebP / 条带，由 Grok Imagine 驱动动画并按其真实周期裁切 | [video-pipeline](docs/video-pipeline.md) · [video](docs/video.md) |
| **C · 实用工具** | 一张导入图像或网格表 → 干净的透明切片；一份成品图集 → 可供策展的运行目录 | [sheet-slicing](docs/sheet-slicing.md) · [curation](docs/curation.md) |
| **D · 后期处理** | 一份成品表 → 确定性配色方案、Aseprite / Phaser / Flame 导出 | [recolor](docs/recolor.md) · [engine-export](docs/engine-export.md) |
| **E · 素材工具** | 独立的 PNG 或动画 → 可重复平铺图、投影阴影、运动/接地测量 | [asset-tools](docs/asset-tools.md) |
| **S · 场景** | 现有素材 + 摆放、相机与灯光 → PNG 帧、MP4/GIF、检查与摆放元数据 | [scene](docs/scene.md) |

完整索引：[`docs/README.md`](docs/README.md)。含域与流水线示意图的架构说明：[`docs/architecture.md`](docs/architecture.md)。

## 你实际得到什么

- **一张透明精灵图集**（`sprite-sheet-alpha.png`）—— 真正的 alpha，没有残留的色键边缘，并对照白色背景做过验证（[为什么提取器采用解混而非剥离](docs/chroma-alpha.md)）。
- **一份运行时清单**（`manifest.json.frame_layout`）—— 绝对帧矩形、每状态 fps 与循环标志。你的引擎按矩形取样，绝不去猜网格。
- **Breathe** —— 静止的待机变成有生命的循环，基于一个 sidecar 字段在你策展过的帧上烘焙确定性的挤压与拉伸，尊重解剖结构且像素精准（[详情](docs/breathing.md)）。
- **始终贴合网格的像素画** —— Backbone Lattice 为整个主体测量出一套网格，并让每一次切割都严格遵守它（[详情](docs/pixel-unfake.md)）。
- **来自视频的运动循环** —— 跳跃使用高画布，攻击使用宽画布，循环点取自片段自身的周期，而一次性动作按 静止 → 动作 → 静止 裁切。行走循环通过计算双脚交错裁切为完整的两步一轮，并平滑修复跳帧（[详情](docs/video-pipeline.md)）。
- **确定性配色方案** —— `recolor` 依据调色板映射烘焙出 N 份变体表；相同输入，相同输出字节。（[详情](docs/recolor.md)）。
- **可以亲眼检验的 QA** —— 每状态 GIF 与contact sheet，让运动在交付前先以运动的方式被评判。除非运动 QA 真正通过，循环式位移（走/跑）始终视为实验性。
- **独立的素材工具** —— 构建可重复的背景、从脚部锚点投射阴影，并检查时序、重复姿势与接地证据。脚部含糊不清时将产出一份未经验证的测量结果（[详情](docs/asset-tools.md)）。
- **可选的场景创建** —— 把现有 PNG、外部帧序列、循环条带或运行时图集摆放到命名平面上，配合相机运动与共享阴影投射。精灵图生成可以在这一步之前就完成（[详情](docs/scene.md)）。

## 命令行

```bash
# 安装（Pillow、NumPy）到全新虚拟环境 —— venv 是唯一受支持的解释器
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
sprite-gen --help
```

**A · 图集行** —— 从一张静态图到运行时图集。

```bash
sprite-gen prepare --out-dir <run> --character-id <id> --base-image base.png   # 请求、指南、提示词
sprite-gen gen-set --run-dir <run> --provider codex                            # 每个状态行，一次 4 个
sprite-gen extract --run-dir <run>                                             # 色键 → 透明帧
sprite-gen compose-atlas --run-dir <run>                                       # sprite-sheet-alpha.png + manifest.json
sprite-gen curation --run-dir <run>                                            # （可选）挑选、微调、呼吸
```

**B · 视频 → 循环** —— 从一张静态图到透明循环（需要 `ffmpeg`、`img2webp`，以及你自己的 `grok` 登录或 `XAI_API_KEY`）。行走和奔跑循环的跳帧修复、方向组的周期对齐都用 RIFE：用 `sprite-gen rife install` 安装一次。没有它时，这些循环按拍摄原样裁切，并留下警告（[loop-repair](docs/loop-repair.md)）。

```bash
sprite-gen video-set --base side=still.png --states idle,walk,run,jump,attack --out-dir set/
# 每项依次：video-canvas → video → video-frames → video-loop；set/table.md 列出每个结果的名称
```

通过连接到智能体的视频 MCP 生成片段？使用 ZCRE（지크）的 MCP 时，智能体用你自己的 ZCRE 账户生成片段，sprite-gen 负责切割：`sprite-gen video-prompt --direction side --state walk --no-last-frame` 输出提示词，`video-frames` 和 `video-loop` 接收 mp4，多个方向的行走循环再由 `video-cycle-align` 对齐为同一周期长度。ZCRE 的 Grok Imagine 1.5 没有结束帧，因此仅支持行走、奔跑和跳跃（[方法](docs/video-pipeline.md#a-clip-from-a-video-mcp-on-your-agent--zcre)）。

一只手腕上的手表、头一侧的发夹这类左右不同的角色：把朝右的画面翻转，物件就到了另一侧，所以朝左的方向要单独画。`sprite-gen gen --direction side --facing left --handed "the black smartwatch=left wrist"` 会在提示词里写明该方向下物件的位置，`video-set --facing right,left --handed …` 用各自画好的静帧把侧面和斜向方向两边都拍，`sprite-gen handed-check` 逐帧检查用颜色标记的物件是否在正确一侧。单独画朝左方向要多花同样的费用，所以默认仍是翻转（[方法](docs/video-pipeline.md#handedness--an-item-on-one-side)）。

**C · 实用工具** —— 每个都可独立使用。

```bash
sprite-gen cutout icon.png --white-check              # 白/象牙 → 哑光, 洋红/绿 → 色键引擎
sprite-gen slice-sheet --sheet sheet.png --chroma-key magenta --grid 3x2   # 多角色表 → 逐格切片
sprite-gen unpack-atlas --atlas sheet.png             # 成品图集 → 可供策展的运行目录（或 --pngs-dir folder/）
```

**D · 后期处理** —— 不重新生成即可精修成品表。

```bash
sprite-gen recolor-palette --base <run>/sprite-sheet-alpha.png --out palette.draft.json
sprite-gen recolor --run-dir <run> --spec recolor.spec.json      # → <run>/variants/
sprite-gen export-aseprite --run-dir <run>                       # 供 Phaser / Flame 使用的 Aseprite JSON
```

**E · 素材工具** —— 每个都接受现有素材，包括来自其他工具的美术资源。

```bash
sprite-gen background-tile --source background.png --period 512 --overlap 32 --out tile.png
sprite-gen shadow --source walk.strip.json --out-dir shadows/
sprite-gen inspect-motion --source walk.strip.json --out motion.json
# 仅在已知同一只脚接地且脚部 ROI 已隔离时使用：
sprite-gen inspect-motion --source walk.strip.json --contacts 0:4 --foot-box 20,70,32,10 --out stance.json
```

**S · 场景** —— 一个可选的合成工作流。[场景契约](docs/scene.md)包含完整规格。

```bash
sprite-gen scene-render --spec scene.json --out-dir render/ --formats png,mp4 --export-layers
sprite-gen scene-inspect --spec scene.json --out scene-check.json
```

面向代理的工作流、门禁与契约位于 [`SKILL.md`](SKILL.md)。

## 模型登录与费用

`gen --provider codex` 使用 Codex CLI 的登录方式。ChatGPT 登录沿用该账号的用量，使用 API 密钥登录时则按对应密钥计费。直接选择 `--provider openai` 会使用 `OPENAI_API_KEY`，按 API 调用计费。Grok 图像和视频使用 Grok CLI 登录或 `XAI_API_KEY`，其他提供方按 [图像生成说明](docs/gen.md) 配置。

未指定提供方时默认使用 Codex。默认 Codex 无法运行时，程序会返回退出码 `75` 并请求选择。已经通过 `sprite-gen defaults save --codex-unavailable grok|openai` 设置回退偏好时，程序按该选择处理。详见 [默认提供方与回退](docs/gen.md#when-codex-cannot-run--ask-or-what-you-chose)。

侧面角色可通过 `video-set --facing right|left` 指定朝向。朝向检测默认仅记录判断。需要自动修正时可显式指定 `--facing-fix mirror` 或 `gen --facing-fix regen`，操作前先检查角色的道具与身体左右是否允许翻转。

## 作为技能安装

```bash
python3 ~/.codex/skills/.system/skill-installer/scripts/install-skill-from-github.py \
  --repo ghkkdb/sprite-gen --path . --name sprite-gen
```

`sprite-gen` 支持 CPython 3.11+。CI 仅使用 Python 3.14。安装环境需支持 `venv`/`ensurepip`。

## 致谢

组件行工作流受 Apache-2.0 许可的 `hatch-pet` 技能启发，但面向通用的游戏精灵图集，不包含任何宠物包或宠物视觉素材。

社区贡献、实验及其来源的 pull request 记录在 [`CONTRIBUTORS.md`](CONTRIBUTORS.md)。
原作者维护的项目见 [aldegad/sprite-gen](https://github.com/aldegad/sprite-gen)，也可通过 [GitHub Sponsors](https://github.com/sponsors/aldegad) 支持上游开发。

## 许可证

[Apache-2.0 原文](LICENSE) · [归属声明](NOTICE)
