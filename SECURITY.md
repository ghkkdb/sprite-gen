# 安全与依赖检查

本仓库使用 `safedeps` 验证依赖变更，并在提交前检查暂存区中的密钥。

## 依赖变更

为 npm、pip、Cargo、Go、RubyGems、Maven 或 NuGet 添加依赖前，先运行：

```bash
safedeps check <ecosystem> <pkg>@<version-or-range> --json
```

检查结果为 `clean` 或 `already_approved` 后，按返回的 `install_hint` 或 `suggested_spec` 安装。查询服务不可用、命中 CISA KEV 或没有修复版本时，暂停安装。

## 密钥扫描

仓库的密钥检测策略位于 [.gitleaks.toml](.gitleaks.toml)。通过 `core.hooksPath=.githooks` 安装本地钩子后，提交时运行：

```bash
safedeps scan secrets --staged --root .
```

真实 `.env` 和含凭据的本地配置应保持忽略。[环境变量示例](.env.example) 只提供空值占位符。

## 运行依赖

[包清单](pyproject.toml) 直接声明 Pillow 和 NumPy。Pillow 负责读写图像和图像运算，NumPy 负责向量化色键提取。发布时应检查每个支持的 Python 环境实际解析出的依赖版本。已安装的虚拟环境需要单独更新依赖。

缺少 NumPy 时，`sprite_gen/_deps.py` 会在导入包时指出当前解释器以及安装命令。色键提取依赖同一套 NumPy 数值实现，以便复现逐字节一致的产物。

仓库当前没有 npm 锁文件。如果后续使用 npm 依赖，提交对应锁文件，让提交钩子能复现 `safedeps audit npm`。

## 发布门禁

常规推送和拉取请求通过 [CI](.github/workflows/ci.yml) 运行严格仓检和选定回归。正式发布仍沿用 [发版规范](docs/release.md)。发布前运行：

```bash
safedeps gates run --root . --strict
```

完整 Linux 回归和制品构建由维护者针对目标提交运行 `scripts/linux_lane.sh`。涉及 RIFE 的发布按规则在 NVIDIA 主机上运行 `scripts/cuda_lane.py`，覆盖 Vulkan 二进制和 CUDA 后端。GPU 流程安装通过 `safedeps check` 检查并按哈希固定的依赖。
