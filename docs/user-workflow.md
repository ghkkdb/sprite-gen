<a name="image-and-sprite-requests"></a>
# 图像和精灵请求

本文档拥有对话流。 `sprite_gen/workflow/catalog.py` 拥有这两个旅程和他们的选择； `workflow` 从中获得问题和引擎步骤。

<a name="start-with-the-users-request"></a>
## 用户请求启动

| 请求 | 选择 |
|---|---|
| 制作精灵 | 基本图像提供程序（GPT 或 GROK），然后运动方法（GROK 视频或 GPT 图像行） |
| 制作图像 | 图像提供商（GPT 或 GROK） |

在询问任何问题之前检查请求。 将用户已命名的选项作为显式参数传递。 现有的 Sprite 基本映像会跳过基本映像生成及其提供程序问题。 图像请求仍然可以附加对 `gen --ref` 的引用以进行编辑。

该命令是只读的：它检查可用的凭据，读取默认值并返回JSON。 `status` 为 `ready`、`needs-input` 或 `blocked`； 退出 0 表示准备就绪，退出 2 表示阅读问题或阻塞器。

1. 检查返回的访问状态并仅说明需要用户注意的内容。
2. 询问缺少的一代选择 `questions`，使用它们的标签而不是 CLI 标识符。 对于精灵，说明第一个提供者创建基本绘图，而运动方法则对其进行动画处理。 直到得到答复， `questions` 也持有 `codex_unavailable` （“停下来询问，grok，或每次通话计费的 OpenAI API）。它被问到一次：一次保存答案 `defaults save --codex-unavailable <answer> --expected-revision <settings_revision>` （问题的 `save: general`，没有 `--kind`)，并且不再询问。
3. 再次运行 `workflow` 并提供答案。 请求选项在不修改它们的情况下覆盖保存的值。 当选择来自保存的默认值时，简要宣布它们，不要再询问。
4. 仅收集缺少的创意输入：主题、样式、请求的动作和输出需求。 在运动生成之前锁定底座。
5. 仅当启动阶段返回 `status: ready` 时，通过现有工具运行返回的管道。 填充的 `pipeline` 是提案，不允许忽略未解决的问题或阻塞器。 始终将其显式提供程序传递给 `gen`/`gen-set`； 不要依赖低级 CLI 的省略提供者分辨率。 此工作流中不允许使用可用性驱动程序交换机。
6. 完成管道的 QA 并交付输出文件。 原始图像是证据，而不是提取的精灵框架的替代品。 跟随 [ATLAS-WORKFLOW](atlas-workflow.md)， [VIDEO-PIPELINE](video-pipeline.md) 或 [GEN](gen.md) 指南。

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen workflow --kind sprite \
  --base-image /absolute/base.png --motion-method gpt-rows --confirmed-access codex
```

<a name="authentication-and-subscriptions"></a>
## 认证和订阅

登录、订阅和配额是单独的事实。 Codex 使用 `codex login status`； Grok 使用共享的 image/video 凭证读取器，而不重写其 auth 文件。 两种探测都不能证明当前的媒体权利或剩余配额：这些字段仍然是 `unknown`。 当未对往期账户和请求建立独立的访问权限时，询问用户一次并通过 `--confirmed-access codex` 或 `--confirmed-access grok`。 对话中已经有明确的 account/access 语句可以回答这个问题； 切勿从保存的供应商偏好制造确认。 已知的 failed/missing 凭据即使在确认后仍被阻止。 成功的生成不是永久授权缓存。

该指南在该路由准备就绪之前从显式用户选择中命名了单独的 API-Credit 计费并要求 `--confirm-api-billing`。

原生令牌解析和共享凭据优先权由 [VIDEO](video.md) 拥有。

<a name="finish-after-delivering-files"></a>
## 完成文件后完成

使用实际生成选择调用完成阶段，包括使用时的现有基数和现有结果路径。 Finish 不会重复认证探测或生成。

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen workflow --kind image --stage finish \
  --image-provider codex --result /absolute/output.png
```

仅当 `curation` 尚未选择或保存时，才会询问是否打开管理视图。 应用 `open` 或 `skip`，然后使用 `--curation open|skip` 再次调用 Finish。 使用 [CURATION](curation.md) 打开正确的结果：精灵运行、视频派生帧或独立图像候选集。 在打开视图之前交付文件； 跳过它是一个有效的完成请求。 如果用户编辑他们的选择，请从更新的管理状态导出。

当配置文件没有保存的默认值时， Finish 然后提供：“我是否应该将此选项用于我的下一个任务作为默认值？” 仅在外遇回答后保存。 一旦配置文件存在，普通的一次性覆盖就不会提示替换它； 更改默认值需要用户的显式请求。 创意内容、提示、路径和一次性操作绝不是默认值的一部分。

<a name="one-settings-owner"></a>
## 一设置所有者

`preferences.json` IN `~/.config/sprite-gen/` 分别拥有 `sprite` 和 `image` 配置文件 `general` 设置 每个配置文件共享：`codex_unavailable`（`ask`、`grok` 或 `openai` ；当 Codex 不能时，没有提供商的呼叫 run — 规则是 [GEN](gen.md#when-codex-cannot-run--ask-or-what-you-chose)，以及 `codex_model` 和 `codex_effort` （模型和努力生成 Codex 生成的模型和努力） — [GEN](gen.md#the-codex-driver-model))。 `defaults show`、`save` 和 `clear` 也打印 `codex_driver`，驱动与这些设置有效。 `SPRITE_GEN_CONFIG_DIR` 显式地重新定位该目录。 当现有的基本跳过图像提供者选择时，简档可以是部分的，例如仅保存运动和策划。 需要时缺少字段提示。 此存储独立于项目或运行； 运行的数字配方和策展编辑保留其现有所有者。

```bash
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults show
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults save --kind sprite \
  --image-provider codex --motion-method grok-video --curation open \
  --expected-revision REVISION_FROM_SHOW
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults clear --kind image \
  --expected-revision REVISION_FROM_SHOW
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults save --codex-unavailable ask \
  --expected-revision REVISION_FROM_SHOW
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults save --codex-model gpt-6.1-terra --codex-effort low \
  --expected-revision REVISION_FROM_SHOW
$SPRITE_GEN_ROOT/.venv/bin/sprite-gen defaults clear --setting codex_model \
  --expected-revision REVISION_FROM_SHOW
```

使用指南中的精确 `settings_revision`，或来自 show 的 `revision` (`missing` 表示无文件)。

两个版本相同的写入者不能互相覆盖：第一个提交的写入胜利； 第二个失败，必须 reread/reconfirm。
