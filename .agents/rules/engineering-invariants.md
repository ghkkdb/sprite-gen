---
trigger: glob
globs: "sprite_gen/**/*, scripts/**/*, tests/**/*, pyproject.toml"
description: "修改 sprite-gen 的命令、运行目录、素材处理或网页入口时使用。"
---

# sprite-gen 工程约定

- 通过 CLI 或工作台的实际入口复用同一套图集、视频和像素处理逻辑。
- 修改 `sprite-request.json`、`curation.json` 或运行时清单时，验证已有目录仍能读入，并保留失败重试时的一致性。文件契约见 [运行目录约定](../../docs/run-contract.md)。
- 图集位置由 `manifest.json.frame_layout` 提供。导出和引擎读取应遵守其中的帧矩形与播放信息。
- 检查可重复的本地处理时使用夹具或临时目录。真实模型调用与登录验收单独记录。
- 修改既有数据保护或恢复逻辑前，核对 [架构](../../docs/architecture.md) 与 [决策记录](../../docs/DECISIONS.md)。
