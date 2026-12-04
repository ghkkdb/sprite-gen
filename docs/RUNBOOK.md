# 安装、验证与发布操作手册

## Windows 启动

安装满足 [项目清单](../pyproject.toml) 要求的 Python，然后在仓库根目录运行：

```powershell
.\start-studio.bat
```

脚本首次创建虚拟环境并安装项目，随后打开中文工作台。已有虚拟环境也可直接启动：

```powershell
.\.venv\Scripts\python.exe -m sprite_gen.cli compose --studio --lang zh-CN
```

默认输出目录为 `outputs/`。在工作台设置模型和登录方式，选现有角色图或输入描述，配置动作后开始生成。采用外部模式时，依页面指引下载提示词和布局参考，再上传当步成品。模型环境变量占位符在 [环境变量示例](../.env.example) 中，按所选提供方配置。

## 常规开发验证

仓检使用 Node.js 18 或更高版本。安装之后，从仓库根目录运行：

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
node .agents/scripts/check_repo_health.mjs --root . --strict
.\.venv\Scripts\python.exe -m pytest -q tests/serve/test_studio.py tests/serve/test_studio_routes.py tests/gen/test_gemini.py tests/workflow/test_capabilities.py tests/docs tests/packaging/test_cli_taxonomy.py tests/packaging/test_entrypoint_interpreter.py tests/packaging/test_project_metadata.py tests/release/test_release_notes.py
```

常规 CI 使用同一组选定测试。完整项目回归用 `python -m pytest`；发版按 [发版规范](release.md) 使用完整 Linux 流程和按需的 GPU 流程。浏览器或真实模型的验收应单独记录。

## 按症状排查

- 网页无法打开时，查看启动窗口打印的本地地址和退出信息。
- 提示 Codex 找不到时，从能访问桌面版或已安装 CLI 的用户终端启动。用 `codex login status` 核对活动登录方式。
- 角色图已生成但没有图集时，检查工作台阶段日志与项目目录中的 `reports/`，先定位生成、抠图或合成的失败步骤。

涉及标签、构建、校验和、制品发布与回滚时，沿用 [发版规范](release.md)。现有历史版本保存在 [变更记录](../CHANGELOG.md)。
