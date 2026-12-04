<a name="troubleshooting"></a>
# 故障排除

> 拥有：“静静地错误”的管道症状，原因和修复 · 索引： [docs/README.md](README.md)

“悄悄地”管道、原因和应对它们的代表性症状。 全部来自回归。
（引擎不知道特定的 Orchestrator - 此处的规则适用于任何代理环境。）

<a name="사이드카curationjson를-에이전트가-직접-쓸-때--스테일-가드에-드랍됨"></a>
## 当代理直接使用sidecar(curation.json)时-掉落到陈旧的守卫

- ** 症状 **：代理写的`curation.json`状态项未反映在compose/뷰에中
  但是，创建了 `curation.stale-*.json` 备份，该项目消失。
- ** 原因 **：Sidecar 由一代绘画保护（`run_revision` + `revision` 逐行）。
  如果在通过重新提取更改运行生成后直接使用 raw json 直接使用 raw json ，则加载器将“重新生成”
  确定旧物品”并放下它（按州打捞 - 预期防御）。
- ** 应对 **：代理写入必须是完整路径：
  使用 `sprite_gen.curate.curation.load_curation(run_dir)` 读取和编辑后
  它通过 `stamp_curation(run_dir, payload)` 保存。 WebView API (`/api/curation`)
  当您使用它时，服务器会对它进行标记。

<a name="열린-큐레이션-탭--에이전트-동시-쓰기-두-작성자-충돌"></a>
## 同时打开Curation选项卡+写代理（二写器冲突）

- ** 症状 **：Sidecar上的代理写入的值很快消失。
- ** 导致 **：打开浏览器选项卡保存磁性内存状态 - 代理的
  在不知道如何写它的情况下覆盖光盘。
- ** COPING **：代理触摸Sidecar后，指示他们刷新选项卡。
  （服务器仅防止与 run_revision/HTTP-409 的代际冲突 - 同一代中的两个写入器
  最后一次豁免获胜。）

<a name="생성-provider-cli-무출력-행-auth-정상인데-몇-분째-침묵"></a>
## 创建提供程序 CLI 无输出行（auth 是正常的，但静默几分钟）

- ** 症状 **：`sprite-gen gen` 子（提供者CLI）停止无输出。 认证也是正常的。
- ** 原因（回归）**：在代理会话中生成的子 CLI
  如果您继承了会话状态 env，则 Orchestrator 的钩子会将孩子误认为是成员并结束回合。
  可以被封锁。 该引擎是一个称为 `provider_subprocess_env()` 的 Orchestrator env
  前缀被剥去整个家庭，并使孩子进入一个干净、独立的过程（基础修复是
  拥有相应的 Orchestrator 钩子）。
- **处理**: 提供引擎脚本 **不经过** 自定义生成您自己的
  如果您编写代码，请应用相同的原则。 诊断是一个短文本探头（在 `codex exec` 中）。
  用“pong”一行，60s超时） - env 상속/스크럽 当你比较两种情况时，它会立即分裂。

<a name="행-스트립이-세로로-생성됨--추출이-빈희소-프레임으로-전멸"></a>
## 动作条带生成成竖排，提取结果为空或内容过少

- **症状**。提取报告提示 `empty or too sparse` 或 `could not extract N components`，该行动作不会发布。查看原图可发现姿势被竖排或合成了单张大图。
- ** 原因 **：提供程序忽略布局指南的水平插槽位置（Grok LokoMotion）
  在行中观察）。
- ** 应对 **：仅重新生成这些行 - 将指南替换为强大的提供程序 (CODEX)
  突出显示提示的 슬롯/가로폭 协议。 不要在本地切割或旋转
  （必需门：禁止原始维修）。

<a name="비교-캔버스-webmmp4-저장이-500"></a>
## 比较画布 WebM/MP4 节省了 500

- ** 导致 **：WebM/MP4 程序集使用服务器机器的 `ffmpeg` - 如果不可见
  给出 500 (`ffmpeg not found`)。 GIF 没有 ffmpeg 的工作。
- ** 应对 **：在服务器机器上安装 ffmpeg (`brew install ffmpeg` 等)。

<a name="테스트-스위트가-순서에-따라-깨짐-pytest-testspackaging-testsgen-만-빨강--제거됨"></a>
## 测试套件按顺序中断（仅 `pytest tests/packaging tests/gen` 红色） - 已移除

- ** 状态 **：2026-09-13 原因删除（计划 `gen-generate-image-shim-removal`，v2.3.0）。 下面是记录。
- ** 症状（上一个） **：`pytest tests/gen` 和`pytest tests/packaging` 各自为绿色，各为绿色。
  打包→如果按顺序运行，`tests/gen` 是 `typeError: 'module' object 不是
  Callable` 的数十次故障。 不仅用于测试，而且在运行时
  `import sprite_gen.gen.generate_image` 的一行造成了同样的死亡。
- ** 原因（上一个） **：退役的SHIM模块`sprite_gen/gen/generate_image.py`具有相同的包
  名称与导出函数 `generate_image()` 相同。 Python 导入子模块
  由于该函数绑定到具有相同 name 属性的父包，因此该函数被一个模块覆盖并保留到会话结束时，
  当 `gen.run()` 调用该名称时，所有创作都将在那之后死亡。
- ** 修复 **：shim 模块被删除（未更改，但被删除 - CLI 动词调用其路径，MCP 表面，
  没有名字可以留下，因为代码引用是 0）。 `sprite_gen._modules.MODULE_DOMAIN` 和
  该行也已从包导入表面列表中删除。 现在 `sprite_gen.gen.generate_image` 是
  在任何导入序列中，它只能被解释为一个函数，旧的模块路径是
  `ModuleNotFoundError` 失败。 图像创建入口点是 `sprite_gen.gen`
  / CLI `sprite-gen gen` 一。
- ** 残差装置**: `tests/packaging/test_package_surface.py`, `import_probe` 夹具
  将其作为一般隔离设备（导入子模块的规则涵盖父属性本身仍然存在）。
- 检查**：**：`pytest tests/packaging tests/gen`，`pytest tests/gen tests/packaging`，
  所有 `pytest tests/` 的结果都应相同。
- ** 系列（2026-09-13 修复） **：`tests/curate`：`tests/frames` 的助手名称 裸名
  单独使用 (`from test_takes_heal import …`) 和 `pytest tests/curate`
  `ModuleNotFoundError` 这是不同文件夹中的测试助手 `tests/` 基于根
  (`from frames.test_takes_heal import …`) 导入 - PyProject 的
  `pythonpath = ["tests"]` 保证了root，并且不保证文件夹集合的顺序。

<a name="related"></a>
## 相关文档

- . [docs/README.md](README.md) — 文档索引
