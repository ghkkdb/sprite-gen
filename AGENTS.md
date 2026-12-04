# sprite-gen 仓库协作指南

## 先读对应文档

| 要了解什么 | 权威入口 |
| --- | --- |
| 产品用途、使用者和范围 | [产品规格](docs/SPEC.md) |
| 包边界、数据和处理流程 | [架构](docs/architecture.md) |
| 已选方案的理由 | [决策记录](docs/DECISIONS.md) |
| 当前任务和验收标准 | [任务](docs/TASKS.md) |
| 版本历史 | [变更记录](CHANGELOG.md) |
| 安装、使用、测试和发布 | [操作手册](docs/RUNBOOK.md) |
| 专题说明 | [文档索引](docs/README.md) |

## 项目约定

- Python CLI、Web 工作台和筛帧网页共用 `sprite_gen` 的处理流程。行为变更应验证用户实际使用的入口。
- `sprite-request.json` 是动作、帧数、帧率和像素处理参数的输入；引擎使用 `manifest.json.frame_layout` 读取图集。
- 小范围变更保留用户已有素材和运行目录。诊断时使用测试夹具或临时输出。
- 模型凭据由受支持的登录方式、环境变量或本地工作台配置提供。仓库只记录占位符和变量契约。
- 提交和发布前查阅现有发布规范。版本由包清单与项目技能入口中的元数据共同定义。

## 按任务加载技能

- 需求与范围：[sprite-gen-spec](.agents/skills/sprite-gen-spec/SKILL.md)
- 验证：[sprite-gen-verify](.agents/skills/sprite-gen-verify/SKILL.md)
- 审查：[sprite-gen-review](.agents/skills/sprite-gen-review/SKILL.md)
- 文档同步：[sprite-gen-doc-sync](.agents/skills/sprite-gen-doc-sync/SKILL.md)
- 发布：[sprite-gen-release](.agents/skills/sprite-gen-release/SKILL.md)

本地严格仓检命令为 `node .agents/scripts/check_repo_health.mjs --root . --strict`。
