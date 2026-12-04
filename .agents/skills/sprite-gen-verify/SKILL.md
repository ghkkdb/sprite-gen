---
name: sprite-gen-verify
description: 在修改 sprite-gen 的源码、配置、测试或文档后使用，运行标准构建测试与仓检脚本并以机器退出码作为唯一验收依据。
---

# sprite-gen · 回归验证与仓检（Verify）

## 步骤 1：运行仓库健康门禁

```bash
node .agents/scripts/check_repo_health.mjs --root . --strict
```

脚本位于 [check_repo_health.mjs](../../../.agents/scripts/check_repo_health.mjs)。确保退出码为 `0` 且无断链、绝对路径泄露或密钥契约异常。

## 步骤 2：运行项目测试与构建

```bash
python -m pytest
```

**判定标准**（缺一不可）：
- 进程退出码为 `0`；
- 无静默吞错、超时卡死或未执行跳过关键断言的情况；
- 若本机缺少必要运行环境或外部凭据导致无法运行，**必须明示验证受阻**，严禁声称通过。

## 步骤 3：分层测试提示

- 小步修改优先跑快速单元测试 / 局部用例；
- 涉及持久化迁移、跨模块接口或发版前，必须跑全量集成测试与构建检查。

## 步骤 4：进度收口接力

- 若本次改动推进或完成了 [TASKS.md](../../../docs/TASKS.md) 中的任务，或调整了架构/范围契约，验证通过后顺手执行 `sprite-gen-doc-sync` 更新看板与受影响文档，方便下个会话无缝接续（日常任务仅同步 `TASKS.md`，不向 `CHANGELOG.md` 写流水账）。
