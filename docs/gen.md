<a name="sprite-gen-gen--provider-backed-image-generation-engine-ssot"></a>
# `sprite-gen gen` 图像生成

> 拥有：`sprite-gen gen` / `gen-set`： 提供商，默认分辨率和无法运行的默认代码，运行代码生成的模型（其驱动程序）和模型代码读取图片，每个提供商的透明度策略，计费旋钮（`--quality`， `--resolution`），Higgsfield的两条路由（它的CLI登录，然后是它的API密钥），`agy` CLI登录的反重力以及它运行的条款，每个直接提供者调用 (`SPRITE_GEN_<PROVIDER>_BASE_URL`) 并关闭订阅登录关闭 (`SPRITE_GEN_LOGINS`)，当再次发送拒绝的提供者请求时（每个直接提供者调用），行使用 · 索引： [docs/README.md](README.md)

发电是一流的发动机模块（`sprite_gen/gen/`）。 一调用 = 提示 (+ 可选参考图像) → **Verified** png 在
磁盘上的 PNG，具有可选的透明输出，其策略是根据提供商决定的
（本机 alpha 或确定性色键控）。

提供程序是维护者每天使用的后端。 其他人（Gemini、
OpenRouter、FAL、Byteplus 等）不在，因为这里没有人使用它们，不是因为
设计异议； 当作者将保留
维护它时，欢迎贡献的提供者 ([#37](https://github.com/aldegad/sprite-gen/issues/37))。 后端
的条款禁止从第三方软件访问订阅登录，但不是添加了
，而是调用了它。 地面上的反重力下降
([#36](https://github.com/aldegad/sprite-gen/pull/36)) 并在其条款允许
运行时添加 它自己的CLI来自另一个程序
([Antigravity](#antigravity--the-agy-cli-login)).

|提供商|后端| AUTH |计费 | 输出真值 | 透明度策略 |
|---|---|---|---|---|---|
| `codex` | Codex `image_gen` | CHATGPT OAuth | 您的聊天 GPT 订阅 | 在线 base64 展开 JSONL，确定性地解码 | **`native`** — image_gen 在询问时返回一个真实的 alpha 通道 |
| `grok` | 直接想象 `/images/generations` 或 `/images/edits` | grok 登录（首选）或 `XAI_API_KEY` | 您的超级组想象配额； 仅在关键路由 | 内联字节解码和重新编码为经过验证的 PNG | `chroma` 上的控制台信用 — 想象只返回 JPEG； 生成密钥并使其哑光 |
| `openai` | 直接图像 `/v1/images/generations` 或 `/v1/images/edits` | `OPENAI_API_KEY` | **billed per call** — 用于服务器和 SaaS | 内联 base64 解码并发布为经过验证的 PNG | **`native`** — `background: transparent` 返回实数 alpha 通道 |
| `higgsfield` | `higgsfield` CLI，或不登录 REST API (`POST /<model>`) | `higgsfield auth login`（首选）或 `HF_API_KEY_ID` + `HF_API_KEY_SECRET` / `HF_CREDENTIALS` | 您的希格斯菲尔德订阅积分； Prepaid API 信用，**Billed per Call**，仅在关键路由 | 完成的作业文件，下载并发布为已验证的 PNG | `chroma` — 它运行的每种型号都有一个答案； 生成密钥并使 |
| `antigravity` | 官方 `agy` CLI 的 `image-generator` 子代理 (`generate_image`) | `agy` 登录，无非 | 您的反重力计划的配额 | 文件 子代理的会话记录名称，在呼叫自己的对话文件夹中，作为经过验证的 PNG | `chroma` 发布 — 它保存了一个 JPEG； 生成密钥并使其哑光 |

宣布战略 **曾经**, 在适配器上 (`Provider.transparency`), 并且是
是唯一说明后端可以做什么的地方吗？ 请参阅
[ 透明输出](#transparent-output--strategy-per-provider)。

<a name="subscription-first--openai-runs-only-when-you-chose-it"></a>
## 订阅优先 — `openai` 仅在您选择它时运行

`codex`, `grok`, `antigravity` 和 `higgsfield`（在其 CLI 登录时）在用户已经支付的订阅上运行。 `openai`
在 rest api 上使用
密钥到达相同的 GPT 图像模型系列 - 这就是无头容器（模态工作器，CI，SaaS 后端） 可以
有，并且不能存在交互式 chatgpt 登录 - 并且每个呼叫都是针对该密钥计费的
反对该钥匙。 所以它被注册、记录和运行 **只有当
用户选择了它**:

- `--provider openai`时运行 命名它，或者当它是用户自己的答案
  对于无法运行的默认代码（[below](#when-codex-cannot-run--ask-or-what-you-chose)）；
- 从来都不是默认值：`SPRITE_GEN_DEFAULT_PROVIDER=openai` 是 **refused**，不是
  无问；
- 引导流（`sprite-gen workflow`）从未作为图像提供者提供； 它
  提供了一次，作为“CODEX 不能在这里运行的一个答案——现在是什么？”，计费命名；
- 环境中有`OPENAI_API_KEY` 本身不改变任何路线；
- 每次调用它确实进行打印的一个 stderr 行，命名 *before*
  请求离开。

如果您是一名生成精灵的人，请使用 `codex` 或 `grok`. `higgsfield` 运行
方式 `grok` 做：首先在它的CLI登录和它的密钥上没有一个
（[HIGGSFIELD](#higgsfield--its-cli-login-first-its-api-key-without-one)）。 它不是
硬默认值和引导流不提供它； `--provider higgsfield` 或
`SPRITE_GEN_DEFAULT_PROVIDER=higgsfield` 选择它。 `antigravity` 的选择方式相同，并且
仅在其登录时运行 ([antigravity](#antigravity--the-agy-cli-login))。

<a name="default-provider-selection"></a>
## 默认提供者选择

`--provider` 是 **OPTIONAL**。 省略后，后端由固定的
precedence:

1. **`SPRITE_GEN_DEFAULT_PROVIDER`** ENV VAR（`codex`、`grok`、`higgsfield` 或 `antigravity`) — 用户覆盖。
   未知值大声失败。
2. **`codex`** — 硬默认值 (GPT `image_gen`)。

无法在此处运行的 `codex` 的已解析默认值会变成用户选择的内容
为此（[BELOW](#when-codex-cannot-run--ask-or-what-you-chose)）。 grok 默认值
(`SPRITE_GEN_DEFAULT_PROVIDER=grok`) 没有反向回退 — 下行失败
发电时响亮。

一个**EXPLICIT `--provider`**总是逐字授予的——它永远不会被覆盖
下面的选择。 一个明确命名的提供商失败的声音大声（提供者）
适配器提升； 一个用完的命名法典用自己的词汇失败，
出口 1），保留操作员的陈述意图。

每一代报告实际运行的后端：`provider`（真实
backend), `provider_resolved_from` (`explicit` / `SPRITE_GEN_DEFAULT_PROVIDER` /
`hard-default` / `fallback-from-codex`）和`provider_fallback` 默认时
无法运行的 Codex 被切换到为此选择的提供者。

<a name="when-codex-cannot-run--ask-or-what-you-chose"></a>
## 当 Codex 无法运行时 - 询问或您选择了什么

一个呼叫不提供提供者的呼叫（`gen`、`logo`、`gen-set`、`video-set` 的中间步骤
重绘）在 Codex 上运行。 当 Codex ** 无法运行 HERE** 时，它不会自行切换。 法典不能
运行时

- **it 未签名 in** (`cause: login`): `codex_provider.codex_login` — CLI 是
  不在路径上，`codex login status` 失败或不应答，或退出非零。
  在生成任何东西之前就知道了。
- **its 用法使用 up** (`cause: usage-limit`)：`codex exec` 结束于其中之一
  错误 Codex 本身作为其使用限制的类，从它所说的内容中读取
  （`codex_provider.usage_limit`）。 仅在 `codex exec` 运行后才知道，因此
  同样的选择适用于：呼叫再次在所选提供程序上运行。

然后发生的是用户的选择，三种之一：

| 选项 | 什么叫 not provider 的呼叫 |
|---|---|
| `ask`（默认） | 没有生成任何内容。 一根STDERR线`sprite-gen ask codex-unavailable: {…}`和**EXIT 75**：该线的JSON持有`cause`，`reason` （阅读的自己的话），`question` 和 `choices` — 运行每个答案的标志（`--provider openai`，`--provider grok`；`video-set`： `--still-provider …`），`stop` 空。 代理询问用户（[SKILL](../SKILL.md#when-codex-cannot-run--exit-75)）。 |
| `grok` | 在 GROK 上运行。 一行 stderr 行说 Codex 不能运行，为什么，以及 Grok 的选择是谁； 该报告保留了 `provider_fallback`（`from`、`to`、`cause`、`reason`、`default_source`、 `chosen_by`）。 |
| `openai` | 在 OpenAI API 上运行，按呼叫计费：同一交换机线路和 `provider_fallback` 和充电线每个 `openai` 调用打印。 |

按此顺序读取选择，仅当代码不能运行时：
`SPRITE_GEN_CODEX_UNAVAILABLE` (`ask` / `grok`/`openai`，未知值失败
大声），然后保存的一（`sprite-gen defaults save --codex-unavailable …`, 在
[一种设置文件](user-workflow.md#one-settings-owner); `chosen_by: saved`)，然后
`ask`。 引导流询问它并保存它。

`gen-set` 和 `video-set` 每行运行 `gen`，其输出在日志中。 询问的
孩子不会在静默中失败：该集以相同的
问题停止并退出75行在行驶中的行结束（`gen-set`开始
进一步阶段；A`video-set` 让其其他项目完成，因为它们不需要代码，它的
报告和 `table.md` 保留问题 (`asked`)，该行命名该集合自己的
标志。 使用答案的标志重新运行集合； 完成的行和项目被重复使用。

<a name="the-codex-driver-model"></a>
## Codex 驱动模型

法典生成是 `codex exec` 调用的会话 `image_gen` 一次。 `image_gen`
画图； 会话自己的模型（驱动程序）只进行一次调用。 所以
驱动程序是一个轻型模型，在每次调用
（`--model` 和 `-c model_reasoning_effort=…` ）上都命名为 `config.toml`,
其模型和努力是交互式的代码会话运行的，并且可能是
最重的。 内置驱动程序是 `gpt-6.1-terra` AT `medium` 努力
(`codex_provider.DRIVER_MODEL`, `DRIVER_EFFORT`)，它是写的一处。

哪个驱动程序运行，按此顺序：

1. `--model ID` on call (`gen`, `gen-set`, `logo`，因此通过
   法典提供者）——模型； 努力保持保存或内置之一。
2. 保存的一项：`sprite-gen defaults save --codex-model MODEL` 和
   `--codex-effort low|medium|high|xhigh|max`（在
   [ONE 设置文件](user-workflow.md#one-settings-owner))； `sprite-gen defaults clear --setting codex_model` (or `codex_effort`) 将其删除。
3. 内置一。

报告记录 `model` 和 `extra.driver`，其中包含 `model`、`effort`、`model_from` 与 `effort_from`，注明值来自 `--model`、`saved` 或 `built-in`。`sprite-gen defaults show` 输出 `codex_driver`，帮助确认省略 `--model` 时实际用哪个驱动模型。`sprite-gen capabilities` 也输出内置设置，供其他工具读取。 [能力清单](capabilities.md)

如果登录账号不支持所选驱动模型，Codex 会退出并报告 `The '<model>' model is not supported when using Codex with a ChatGPT account.`。程序同时给出所选模型、来源和可调整的入口。驱动模型未调用 `image_gen` 时会报空会话错误，设置文件无法读取时会在启动 Codex 前停止。

在 Codex 0.169.1 上测量的三个请求（一张普通图像，一个带有 `--ref`，1 个
和 `--transparent`），每个驱动程序绘制 三种：

| 驱动 | `image_gen` 称为 | 秒（纯 / REF / 透明） | 输入令牌，3 次呼叫（未缓存） | 输出 | 推理 |
|---|---|---|---|---|---|
| `gpt-6-astra`, `medium` (A 登录配置) | 3 of 3 | 23.6/29.8/38.3 | 158,111 (46,367) | 416 | 0 |
| `gpt-6.1-terra`, `low` | 3 of 3 | 24.1 / 27.4 / 38.7 | 178,779 (56,795) | 307 | 0 |
| `gpt-6-luna`, `low` | 3 of 3 | 26.3 / 34.3 / 41.3 | 154,348 (63,852) | 529 | 0 |

每个光驱动器称为 `image_gen` 每次请求并制作每个图像。
代币大多是 Codex 自己的指令，在每个型号上几乎相同，所以
的调用成本主要是驱动程序的使用费率，这就是为什么一个轻型模型的原因
命名。 `gpt-6.1-terra` 内置：与较重的模型一样快，而
`gpt-6-luna` 大约慢了十分之一，阅读更多未缓存的输入。

它运行在 `medium` ，而不是 `low` 上：在其他三个请求上（一个字符，一个场景，一个
和 `--ref`） 每次两次，`gpt-6.1-terra` AT `low`通过了`image_gen`
提示，没有6个调用中的2个中的最后一行，`gpt-6.2-astra` `xhigh`
在 4 个中的 4 个中重写了一条线。 `gpt-6.1-terra` 在 `medium` 上，在同一三个
各：`image_gen` 调用 3 个中的 3 个，提示传递为 3 个中的 3 个，34.7 / 35.5 /
36.0 秒，无推理令牌。

驱动程序被告知通过 `image_gen` 调用者的提示，其最后一行
包含：提示位于两个标记之间，它们之间的文本是什么
通行证（`codex_provider._build_prompt`）； sprite-gen 不会更改提示本身。
从会话记录中读取它传递的内容，`prompt` 的`image_gen` 调用
在代码中，驱动程序运行，并且报告保留了`extra.prompt_passed`中的判断：
`verdict` `same`或`differs`（周边空白）与`asked_chars`
和 `passed_chars`，或在无法核对实际传入的提示时输出 `unknown` 和 `reason`。发现提示词改动后，标准错误流会显示 `[gen] codex: the driver passed image_gen other text than the prompt (N characters asked, M passed); the image is kept`。这条提示不影响产物交付。

模型 CODEX 读取图片不是驱动程序。 面对的支票
(`inspect_facing`) 和徽标的文本检查 (`inspect_image`) 在 `gpt-6-sol` 上读取
`high` effort (`facing_vision.CODEX_READ_MODEL`, `CODEX_READ_EFFORT`; docs/logo.md),
在通话中命名。 读是门的作用（一个错误的面镜反映了
精灵）； 驱动程序只调用一个工具。 在已知面的四个侧视图上（两个
绘制，两个镜像）`gpt-6-sol` 在 `high` 和 `gpt-6.1-terra` 在 `low` 读取
四个正确； 四个普通的侧视图不显示轻型模型读取对角线或
后视图也是如此，因此读取停留在读取模型上。

<a name="direct-grok-calls-and-authentication"></a>
## Grok 的直接调用与身份验证

`sprite-gen gen --provider grok` → `GrokProvider` → Xai Imagine API。 一样
路径在任何代理引擎中运行； 没有启动 Grok 构建子流程。
默认为 `grok-imagine-image-2.0`。 `--model` 选择 **Image API 模型**，
不是GROK 构建推理模型。

图像和视频通话共享 `sprite_gen/gen/xai.py` 凭证和 JSON
传输。 参见
[AUTHENTICATION 和 EXPIRY](video.md#setup--pick-one-credential)
的设置。 生成有效凭证时不需要 GROK 可执行文件。
没有代理或凭证回退在故障时启动； 拒绝 xai 文件作为请求不是
拍摄 (429) 再次发送，没有其他内容 ([a 拒绝请求再次发送 ](#a-refused-request-sent-again))。

API合同： [图像生成](https://docs.x.ai/developers/model-capabilities/images/generation),
[Image 编辑](https://docs.x.ai/developers/model-capabilities/images/editing)，
[多图像编辑](https://docs.x.ai/developers/model-capabilities/images/multi-image-editing)。

<a name="direct-openai-calls-and-authentication"></a>
## 直接 OpenAI 调用和身份验证

`sprite-gen gen --provider openai` → `OpenAIProvider` → OpenAI 映像 REST API。
no `codex` cli，无浏览器登录，无子进程：整个凭证是
`OPENAI_API_KEY`
任何地方。 未设置，运行停止命名变量以及在哪里获得密钥； 设置但
为空，它说是这样。 它永远不会回退到 Codex ChatGPT 登录或另一个密钥；
A 拒绝 OpenAI 文件作为未接受请求被再次发送，没有其他内容是
([A 拒绝发送请求 再次](#a-refused-request-sent-again)) — 参见
[ 订阅 first](#subscription-first--openai-runs-only-when-you-chose-it)
没有自己的路线在这里。

默认型号为 `gpt-image-2.5-flare`； `--model` 选择另一个 GPT 图像
型号。 新图像使用 `POST /v1/images/generations` (JSON)； 附加 `--ref` 使用
`POST /v1/images/edits`，它以 **multipart/form-data** 为参考
按给定的顺序重复 `image[]` 零件（最多 16 个）。 不是
可读的 png、jpeg 或 webp 的引用在上传之前失败，部分按位置命名，而不是
的本地文件名。

API 契约：[OPENAI 图像](https://developers.openai.com/api/images/)。

<a name="higgsfield--its-cli-login-first-its-api-key-without-one"></a>
## Higgsfield — 其 CLI 登录，其 API 密钥没有

`sprite-gen gen --provider higgsfield` → `HiggsfieldProvider` → `sprite_gen/gen/higgsfield.py`,
，`video --provider higgsfield` 也运行 （[VIDEO](video.md#higgsfield)）。 两条
路由，按每个供应商保留的顺序：

1. **官方 `higgsfield` 克里** (`npm install -g @higgsfield/cli`), 登录到您的
   自己订阅 `higgsfield auth login`。 二进制符号本身； 精灵一代
   从不读取、存储或转发其令牌。 `higgsfield account status --json` 说
   登录是否在这里：退出 0 已登录，出口 2 未登录，任何其他答案
   被拒绝而不是猜测（CLI） 1.1.20）。 它花费您的订阅积分和
   打印免费行。
2. **CLI 未登录时**，可调用 REST API。请求使用 `Authorization: Key <id>:<secret>`，凭据取自 `HF_API_KEY_ID` 与 `HF_API_KEY_SECRET`，或形如 `<id>:<secret>` 的 `HF_CREDENTIALS`。API 按调用扣除预付额度，程序发出请求前会在标准错误流提示计费。信息不完整、合并值缺少 `:` 或两种方式给出的凭据不一致时，程序会拒绝请求。

在此处但失败（拒绝创建，过期会话）的登录名从未被交易到
密钥，环境中的密钥在登录时不会更改任何路由。
`SPRITE_GEN_LOGINS=off` 不问二进制什么（[below](#subscription-logins-off)）。
Higgsfield 的术语（第 11 节，“开发人员访问”）涵盖了通过其 CLI 和 API 的使用
脚本和代理。 该帐户是您的：将密钥排除在代码之外，不要共享它。

** 在购买任何东西之前读取模型需要什么。** 登录时，`--model` 命名为
CLI 作业类型 (`higgsfield model list --image`)，其声明来自 `higgsfield model get <job type> --json`. The REST API has no model listing, so on the key `--model`
命名其页面为的端点之一 读取（`higgsfield.API_MODELS`）。
`--aspect-ratio`、`--quality` 和 `--resolution` 作为模型自身的
参数，且仅在给出时才发送。 一个不声明一个或不声明该值的模型
通话前拒绝国旗。 `--ref` 在没有参考或
比给的少。 命名为的视频作业类型 `gen` 被拒绝。

| 路由 | 默认型号 | 为什么 |
|---|---|---|
| CLI 登录 | `gpt_image_2_6` | GPT 图像 2.6 成本 0.75 自己的积分 默认值（`low`、`1k`）。 它需要整个共享的`--quality`词汇，`--resolution 1k`和`2k`，并返回PNG（`higgsfield generate cost`， 2026-12-01）。 |
| API密钥| `xai/grok-imagine-image-2.0` | GPT图像无记录 端点。 这项技术采用 `--aspect-ratio`、`--quality low\|medium`、`--resolution 1k\|2k` 和最多十个参考。 `z-image/turbo` 是另一个选择。 |

创建、等待、下载的一项工作。 在 `higgsfield generate create <job type> --<param>=<value> ... --json` (the binary uploads each `--ref` itself), then `higgsfield generate wait <id> --json`. On the API it is `POST /<endpoint>` with an `idempotency-key`，
然后`GET /requests/<id>/status` 每三秒钟。 首先上传一个本地参考，
（`POST /files/generate-upload-url`，然后是`PUT`的字节）。 `nsfw`（一个审核块）、
`failed` 和 `canceled` 结束运行命名作业。 下载的字节是真实的，并且是以验证的 PNG 形式发布的
。 重新发送 429 键上的拒绝
([below](#a-refused-request-sent-again)).

报告的 `extra` 保持 `auth_source` (`higgsfield-login` / `higgsfield-api-key`）、
`transport`（`higgsfield-cli`/`higgsfield-api`）、`job_id` `host` 和
旋钮发送。 它永远不会保留令牌、签名的上传 URL 或结果 URL，其路径名为
您的帐户。

**NO VISION CALL.** Higgsfield 制作图片，没有通话回读。 因此，在调用之前拒绝了
面向检查（`--facing`和`--ref`），并且`logo`标记其
文本检查 `unverified`。 透明度是 `chroma`
([below](#transparent-output--strategy-per-provider)).

<a name="what-the-higgsfield-provider-reuses-and-what-it-adds"></a>
### Higgsfield 提供商重用和添加的内容

| | 用于 |
|---|---|
| `base.logins_on`, `env_api_key`, `provider_binary`、`provider_subprocess_env`、`announce_api_billing` | 登录一阶，关键变量，查找并运行二进制，电荷行 |
| `base.publish_png`，`GEN_TIMEOUT_SECONDS`； `gen`的验证与`chroma.key_transparent` |发布图片，`--transparent` |
| `address.url`, `address.fetched` | 每个 API URL 和结果下载通过 `SPRITE_GEN_HIGGSFIELD_BASE_URL` |
| `retry.ask`, `backoff`, `too_late`, `GET_AGAIN`, `tail` | A POST 仅在 429 上再次发送，轮询和下载，截止日期 |
| `xai.http_json`（现在有一个AUTH方案和额外的报头），`time_left`，`read_whole`，`TransportError`，`no_answer` | JSON 传输 |
| `refusal.redact`, `said`, `identifier`, `provider_code`, `CONTENT_POLICY` | 拒绝行和URL查询的线路被屏蔽的|
| `video._is_mp4`, `_staged`, `_ask_again`, `GenerationUnfinished`, `VideoResult`、`_require_still`、`read_held`（通过 `_publish_report`） | ([VIDEO](video.md#higgsfield)) |
| `video.batch.run_logged` | `video-set`通过`video --provider higgsfield` |

| 新写入的部分 | 用途 |
|---|---|
| `higgsfield.login`， `api_key`、`resolve_credential`、`rejected_fix`、`announce` | 两条路线及其拒绝 |
| `higgsfield.Spec`, `API_MODELS`, `default_model`, `model_spec`, `params_for`, `check_media` | 什么型号，购买前阅读 |
| `higgsfield.run_job`、`wait_job`、`_cli_create`、`_cli_wait`、`_api_create`、`_upload`、 `_api_wait`、`_download`、`JobUnfinished` | 任一路由 |
| `higgsfield_provider.HiggsfieldProvider` | `gen` 适配器 |
| `video._generate_higgsfield`、`_resume_higgsfield`、`_validate_higgsfield`、`_higgsfield_clip`、`_publish_clip`、 `_grok_only` | `video` / `video-resume` 在希格斯菲尔德，扩展和编辑被拒绝 |
| `video.batch` `--video-provider`, `--video-model` | `video-set` 将它们传递给每个剪辑 |

<a name="antigravity--the-agy-cli-login"></a>
## Antigravity 的 `agy` CLI 登录

`sprite-gen gen --provider antigravity` → `AntigravityProvider` → `sprite_gen/gen/antigravity.py`.
通过官方反重力 CLI (`agy`) 制作和编辑图片，登录
二进制文件本身持有（运行 `agy` 在）。 Sprite-Gen 从不读取、存储
或转发其令牌。 没有第二条路由：孩子在没有`GEMINI_API_KEY`、
`GOOGLE_API_KEY`和`AGY_ADC_AUTH`的情况下运行，AGY可以在其中运行，每次使用的账单，
和 `SPRITE_GEN_LOGINS=off` 提供者被拒绝，`agy` 不运行。 下面的所有
都是在 2026-12-01 上用 AGY 1.5.20 测量的，除非它另有说明。

**terms.** 在将其与您的帐户一起使用之前，请先阅读它们。
[antigravity Terms](https://antigravity.google/terms)的第6节（阅读2026-12-01，页面显示没有
日期）允许“通过其支持的
接口运行未修改的反重力线束”，并将“从另一个线束中调用它作为工具或子代理”和“使用
无头模式下的反重力 CLI”。 它禁止在
官方运行时之外使用其 OAuth 令牌，修改或绕过运行时，使线束成为“用于外部代理循环或推理后端的 RAW 模型代理
”，并共享 或转售一个人的
权利。 它说违规行为可能会暂停反重力访问，并提出上诉，而不是
更广泛的谷歌帐户。 谷歌的 [FAQ](https://antigravity.google/docs/faq)，阅读
同一天，不匹配：它仍然说在第三方编码中包装 `agy`
代理或应用程序“不受消费者计划支持”，并且使用第三方
访问反重力的软件是一种违规行为。 此提供程序运行未修改的二进制文件
它的无头模式是在他们自己的机器上登录的人。 它不是为了服务
这为其他人制作照片。

**首先询问登录。** `agy models` 回答退出0与模型登录可能
运行，并以“请登录”而不是退出 1。 任何其他答案都被拒绝而不是
猜到了。 `agy -p` 没有登录就打开浏览器等待，所以从来没有运行过
`agy models` 已回答。

**one picture.** 只有agy的内置`image-generator`子代理有图片工具，
`generate_image`。 驱动，模型`agy -p`运行，只交给它任务，所以它是
列出的最轻的一种：`gemini-4-hydrogen-low`。 `--model` 命名另一个 `agy models`
列出，并且任何其他在运行前都被拒绝。 反重力选择图片型号
本身。 不理会，子代理编写自己的提示并最多尝试三遍，因此
任务只要求使用提示符进行一次调用。 提示符在 stdin
(`--input-format stream-json`) 上。 一张照片拍摄了 22 到 57 秒。

代理在一个新的空文件夹中工作，该文件夹中包含 `--ref` 图像的副本，而没有
其他。 `--dangerously-skip-permissions` 不使用：没有它，打印模式拒绝 shell
命令，图片不需要。 `--sandbox` 已开启。

** 什么是记录和字节。** agy 结束 0 和 `SUCCESS` 即使没有
图片被制作出来，并讲述了散文的失败，所以模型所说的没有任何内容被读取。
`generate_image` 保存会话自己的文件夹中的 JPEG，子代理的会话
记录 (`transcript_full.jsonl`) 保存每个呼叫的 参数、它的状态和它
保存的文件。 `transcript.jsonl`，记录 AGY 的事件名称，削减了长篇论点。 图片
是最后一个记录标记完成的，仅当

- 它的文件位于本呼叫自己的对话文件夹内，并解码为图像；
- 按顺序传递了 `--ref` 图像所要求的图像。
- 通话通过了 `--aspect-ratio` 请求。

否则调用失败，没有任何内容发布。 传递更改的提示是
保留并在 stderr 上说，如在 Codex 上：`extra.prompt_passed` 持有判决。

| 标志 | ON 反重力 |
|---|---|
| `--ref` | 最多三个，`--layout-guide` 计数； 第四次被拒绝 运行 |
| `--aspect-ratio` | `1:1` `2:3` `3:2` `3:4` `4:3` `9:16` `16:9`; 无，该工具自己的默认设置。 `1:1` 回来1024x1024， `16:9` 1376x768, `3:4` 896x1200 |
| `--quality`, `--resolution` | 拒绝：工具没有 |
| `--transparent` | `chroma`：A JPEG 没有 alpha。 提示符命名关键背景，如 grok |
| `--facing` with `--ref` | 在运行前拒绝：此提供商没有视觉呼叫。 `logo` 标记其文本检查 `unverified` |

**failures.** agy 自己的时间限制（exit 3，`print_timeout`）和不结束的运行是
超时和 `gen` 会重试一次。 用完的配额被称为 1 并切换到 no
其他供应商。 它被 `RESOURCE_EXHAUSTED` 状态或 AGY 自己识别
从二进制文件及其变更日志中读取的消息； 没有使用配额来查看
一。 用 Agy 的话来说，任何其他失败都是说的。 密钥、URL 查询、电子邮件地址和
主文件夹的路径在所有这些中都被屏蔽了。

** 图片留下的是什么.** 图片发布后，自己的对话是
移除：`agy conversations clean --yes <id>` 将其从 AGY 的列表中删除，而两者
`brain/` 命令叶子的文件夹在其之后被删除。 `--keep-session` 保留它们，并且
一个失败的电话也是如此，看看出了什么问题。 当它们不能全部被移除时，
图片被保留，Stderr 这么说，`extra.session_cleaned` 是假的。 报告的 `extra`
还持有 `auth_source` (`antigravity-login`) 和 `image_calls`。 `session_id` 是
对话的 ID，报告中没有任何 AGY 路径。

**NO Clips.** 反重力没有视频工具。 `video`、`video-extend`、`video-edit`、
`video-resume` 和 `video-set --video-provider` 垃圾 `antigravity`，命名 GROK 和
higgsfield.

<a name="what-the-antigravity-provider-reuses-and-what-it-adds"></a>
### Antigravity 与现有生成管线的衔接

| 从引擎 | 重用 |
|---|---|
| `base.logins_on`, `LOGINS_OFF`, `provider_binary`, `provider_subprocess_env` | 登录关闭，查找二进制，子的环境 |
| `base.publish_png`、`GEN_TIMEOUT_SECONDS`、`GenTimeoutError`； `gen`的验证，其一重试和`chroma.key_transparent` |发布图片、时限和`--transparent` |
| `codex_provider.passed_prompt`（现已具备工具名称） | `extra.prompt_passed` |
| `refusal.redact` | 密钥和 URL 查询被掩蔽在 AGY 所说的 |
| `gen` 的 `vision` 检查，`logo.route_of` | `--facing` 与 `--ref` 在运行前拒绝； 一个logo的调用算作订阅 |

| 写新的 | 它做什么 |
|---|---|
| `antigravity.models` | 登录和它可能运行的模型，首先询问 |
| `antigravity.draw`（`_task`，`_calls`，`_run_failed`， `_refused`) | 一运行，其记录读取并检查，其故障 |
| `antigravity.clean` | 通话的对话移除 |
| `antigravity.child_env`, `_masked` | 没有按次计费的键； 电子邮件和主路径屏蔽 |
| `antigravity_provider.AntigravityProvider` | 那个 `gen` 适配器：标志被拒绝，引用复制，驱动程序模型被选中 |
| `video.clip_provider`，`ANTIGRAVITY_NO_CLIPS` | 剪辑动词的拒绝 |

未使用：`address`、`retry` 和 `announce_api_billing`，因为 sprite-gen 不发送 HTTP 请求
这里没有钥匙。

<a name="provider-addresses"></a>
## 提供者地址

Sprite-Gen 通过 HTTP 本身调用了四个提供商，没有 SDK。 每个提供商的电话去
到一个基地址，一个环境变量替换它。 读取变量
当每个请求都被发出时，而不是在导入，所以一个设置或更改它的过程之后
遵循导入引擎。 unset, empty 或 blank 是记录的地址，如
之前。 任何其他值必须是 `http://` 或 `https://` 地址，没有查询或
片段，或调用停止命名变量。

| 提供商 | 变量 | 默认 | 调用 |
|---|---|---|---|
| OpenAI | `SPRITE_GEN_OPENAI_BASE_URL` | `https://api.openai.com/v1` | `gen --provider openai` 图像和编辑，其视觉检查（面向，徽标文本） |
| XAI | `SPRITE_GEN_XAI_BASE_URL` | `https://api.x.ai/v1` | `gen --provider grok`图像和编辑，其视力检查，视频面向检查，`video`/`video-extend`/`video-edit`请求和轮询， `video-resume` 轮询，剪辑的下载 |
| 人性 | `SPRITE_GEN_ANTHROPIC_BASE_URL` | `https://api.anthropic.com/v1` | `pixel-draw` 消息、消息批次、一批结果文件 |
| Higgsfield | `SPRITE_GEN_HIGGSFIELD_BASE_URL` | `https://api.higgsfield.ai` | 仅限其 API 密钥： `gen --provider higgsfield`和`video --provider higgsfield`上传、请求和轮询、`video-resume --provider higgsfield` 轮询，结果下载 |

该值是具有其版本路径的API根，因为默认值为（希格斯菲尔德没有）：请求
`/images/generations` 以相同的方法转到 `<value>/images/generations`，
它会发送给提供者的标题和正文。 运行他人的动词
子进程（`gen-set`、`video-set`、管理视图的重写和中间
按钮）传递环境，所以他们的孩子也跟随它。

提供商在提供商自己的主机上获取点的 URL：
完成的剪辑 XAI 名称、人工信息批次的结果文件和图片
或在制作的密钥上剪下希格斯菲尔德作业。 与
提供者的变量集是通过相同的基数获取的，
`GET <value>/sprite-gen/fetch?url=<the URL, percent-encoded>`，带有标头
本来会携带：先没有令牌的剪辑，然后再用承载者
token 401 或 403 后，结果文件带有 API 密钥，Higgsfield 的结果与
无。 转发
的中继 提供商的 API 也转发了这些，因此一个没有网络的沙箱需要
没有别的。 如果没有变量，则像以前一样将 URL 提取到它指向的位置。

变量到达引擎自己的调用。 订阅登录（`codex`、`claude`、
`agy`、`higgsfield` CLI）在其自己的网络上以自己的二进制方式运行，并且 不阅读它们； 使用
`SPRITE_GEN_LOGINS=off` 无使用 ([BELOW](#subscription-logins-off))。 构建这些 URL 的一个
位置是 `sprite_gen/gen/address.py`，没有其他模块
命名提供商的地址 (`tests/gen/test_provider_address.py`)。

设置变量的人将该提供程序的密钥或 GROK 登录令牌发送到其名称的
地址。 除非您运行的继电器在那里，否则让它们未设置。

<a name="subscription-logins-off"></a>
## 订阅登录关闭

`SPRITE_GEN_LOGINS=off` 读取无订阅登录，因此每个提供程序调用都在
上运行，就像在包含 key 和 no 的容器中一样 登录。 unset 或 empty 是 `on`、
的顺序； 任何其他值都会停止命名变量的调用。

| 路由 | `on`（未设置） | `off` |
|---|---|---|
| XAI (`gen --provider grok`, 视频动词, GROK VISION) | GROK 登录文件 （`~/.grok/auth.json`，`GROK_HOME`）； `XAI_API_KEY` 仅限无一台 | `XAI_API_KEY`； 登录文件和`GROK_HOME`未查看|
| 人性（`pixel-draw`) | `claude auth status` 首先； `ANTHROPIC_API_KEY` 仅无需订阅登录，并且 `--batch` | `ANTHROPIC_API_KEY`; `claude` 不运行 |
| Codex (`gen --provider codex`，其视力检查) | `codex login status`，然后`codex exec` |不可用：`codex login status`不运行； 默认的 Codex [ASKS，或运行您选择的 ](#when-codex-cannot-run--ask-or-what-you-chose)，命名 `SPRITE_GEN_LOGINS=off`； `--provider codex` 停止 |
| Higgsfield (`gen` / `video` / `video-resume --provider higgsfield`) | `higgsfield account status` `HF_API_KEY_ID` + `HF_API_KEY_SECRET` 或 `HF_CREDENTIALS` 仅未登录 | 密钥； `higgsfield` 未运行 |
| 反重力 (`gen --provider antigravity`) | `agy models`，然后`agy -p` |不可用：`agy`不运行，调用停止命名`SPRITE_GEN_LOGINS=off` |
| OpenAI (`gen --provider openai`) | 键； 它没有登录 | 相同的|

每一个键都保留自己的规则：设置但空被拒绝命名，并且
缺少密钥停止 调用命名键（以及使用 `off` 变量）。 登录
在登录时从不换取密钥。

<a name="a-refused-request-sent-again"></a>
## 拒绝请求 再次发送

对于每个直接提供者调用的一个规则 — OpenAI 和 GROK 图像调用这里，
面对检查、剪辑请求和视频动词的轮询 （docs/video.md）、
`pixel-draw`的人性运输（docs/pixel-draw.md）和希格斯菲尔德的关键
（429，其记录的“未创建或充电”） — 在 `sprite_gen/gen/retry.py` 中：

- **A 仅在其提供商将答案作为请求记录时才再次发送
  没有拿。** 那个请求什么也没做，所以再次询问什么都不买。

## CLI

```bash
sprite-gen gen \
  [--provider codex|grok|openai|higgsfield|antigravity] # optional; default = SPRITE_GEN_DEFAULT_PROVIDER env → codex; a codex that cannot run asks (exit 75) or runs what you chose for that. openai bills per call; higgsfield on its key does
  --prompt "…"            # or --prompt-file PROMPT.txt
  --out DEST.png \
  [--ref REF.png ...]     # repeatable; Grok accepts up to five references, openai up to sixteen, higgsfield what the model declares, antigravity up to three
  [--transparent [--alpha-mode auto|native|chroma] [--chroma-key magenta|green]] \
  [--white-check CHECK.png] \
  [--aspect-ratio 1:1]    # every provider but codex (ignored), e.g. 1:1 or 16:9; grok single-ref edits inherit the source ratio; openai maps it to a gpt-image size; higgsfield sends it when the model takes it; antigravity takes seven ratios
  [--quality low|medium|high|xhigh|max|auto] # billed effort; openai takes the range, grok takes auto/low/medium, higgsfield what the model declares
  [--resolution 1k|1.5k|2k]  # grok output-size tier, priced with --quality; higgsfield sends it when the model takes it
  [--model ID]            # grok and openai: the image model; higgsfield: a CLI job type on the login, a documented endpoint on the key; codex and antigravity: the driver model for this call
  [--layout-guide [figure]]  # attach the one-slot figure layout guide (bare flag)
  [--direction side|front|back|front_diagonal|back_diagonal [--facing right|left]] # add the engine's view sentence
  [--handed "the black smartwatch=left wrist" ...]  # with --direction: where an item on one side is in that view
  [--body-plan quadruped | --body-plan "the horse=quadruped" ...]  # with --direction: the view for that body
  [--report REPORT.json] \
  [--keep-session]        # codex: keep the rollout jsonl; antigravity: keep the agy conversation
```

向后兼容包装器：`$SPRITE_GEN_ROOT/.venv/bin/python $SPRITE_GEN_ROOT/scripts/generate_sprite_image.py …`（相同的参数）。

- **non-TransParent**：将原始 PNG（包括背景）复制到 `--out`。
- **`--transparent`**：使用提供商的透明度
  策略发布干净的 RGBA PNG。 无论哪种方式，没有透明区域的结果，或任何透明的
  仍然携带非零 RGB 的像素，** 在输出或成功之前大声失败
  报告已发布**（无静音回退）。
- 预处理 RAW 在目标旁边保留为 `<out>.raw.png` 进行审计。
- `--report` 写入 `sprite-gen-image-report` JSON：提供程序、提示符、out/raw 路径、
  `raw_bytes`、`elapsed_seconds`、`session_id`（编码、反重力）、`alpha` 块
  （`strategy` + 测量的统计量）、`chroma` 统计数据时的统计信息，加上提供者 `extra` 块
  （`auth_source`、`transport`、`endpoint`，和旋钮实际请求
  carried).

- **`--direction`** 添加了一个精灵仍然绘制的视图句子 (`still_view_text`;
  对角视图也采用 `--facing`，正面或后视图拒绝它）并记录 `extra.view`。
  **`--body-plan`**（带`--direction`；`quadruped`，`legless`，或 `"<figure>=<plan>"` 每个数字
  场景）说没有脚、胸部、臀部、肩膀和鞋子的视图
  以，结束身体所站立的东西； 看
  [VIDEO-PIPELINE](video-pipeline.md#a-body-that-is-not-a-person----body-plan)。
  **`--handed`** 每件增加角色的哪一侧以及该侧的位置
  视图； 有了它，`--facing-fix mirror` 被拒绝，`regen` 从不镜像。 参见
  [VIDEO-PIPELINE](video-pipeline.md#handedness--an-item-on-one-side)。

<a name="--quality-and---resolution--the-two-billed-knobs"></a>
## `--quality` 和 `--resolution` — 两个计费旋钮

它们是共享词汇； 后端可以荣誉的是在其适配器中声明的每个提供者
功能：

| Provider | `--quality` | `--resolution` |
|---|---|---|
| `codex` | 拒绝 — `image_gen` 无努力拨号 | 拒绝 |
| `grok` | `auto` `low` `medium` | `1k` `1.5k` `2k` |
| `openai` | `auto` `low` `medium` `high` `xhigh` `max` | 拒绝 — GPT 图像 `size` 来自 `--aspect-ratio` |
| `higgsfield` | 型号声明 （`gpt_image_2_6`：全部六个；`xai/grok-imagine-image-2.0`上键：`low` `medium`） | 模型声明的内容 （`gpt_image_2_6`：`1k` `2k`；在关键`1k` `2k`）|
| `antigravity` | 拒绝 — `generate_image` 无 | 拒绝 |

- **OMITTED = 供应商自己的默认值。**
- **A 提供者不能荣誉在调用之前失败。** 它永远不会从您将要支付的身体中丢弃
  并且从未降级到任何
  后端感觉像返回（没有静音） 回退）。 上面的“拒绝”是一个响亮的错误
  命名标志，而不是默默地忽略的参数。
- **grok 价格 对** 上的图片，所以`2k` + `medium` 的价格超过 `1k` +
  `low`。 分辨率名称为 **Tiers，而不是像素计数**：服务决定
  像素。 这里没有任何东西来自名称。
- 花费 API 信用而不是订阅的每个调用都会打印
  在与收费相同的 stderr 行中计费的旋钮。

<a name="transparent-output--strategy-per-provider"></a>
## 透明输出 — 每个提供商的策略

每个适配器声明它可以执行的一个
策略，`--alpha-mode auto`（默认值）遵循它：

| 策略 | 谁 | 怎么了 | 拒绝时 |
|---|---|---|---|
| `native` | `codex` (**第一 Choice**), `openai` (`background: transparent`) | 上的运输提示符要求 image_gen 提供真正透明的背景； 在 OpenAI 上，请求带有 `background: transparent` 和 `output_format: png`，API 用一个真正的 alpha 通道回答。 无论哪种方式，解码的PNG的alpha是**measured**：没有alpha波段或`alpha_zero_pct: 0.0`拒绝发布，rgb在alpha 0下被擦除，部分alpha (1–254) 保留为 `partial_alpha_pct` 生产和报告。 | 该模型绘制了一个棋盘/平面背景（RGB 图像） — 没有任何东西可以从中恢复 alpha，因此运行失败而不是静默键入。 |
| `chroma` | `grok`、`higgsfield` 和 `antigravity`（唯一选项），`codex` 带 `--alpha-mode chroma` | 在 `#FF00FF` 上生成（或 `#00FF00`) 背景 — 按主题颜色（洋红色主题 → 绿色键）选择按键 — 并使其哑光。 支持该色度系列中的渐变和纹理。 | `alpha_zero_pct: 0.0` 键控后，或 Alpha 0 下的陈旧 RGB； 并且，在键入之前，将背景绘制为透明棋盘（下图）。 |

- 对任一支持原生 Alpha 的提供方，附加 `--ref` 时，**`auto` 会选用 `chroma`**。该决定在模型运行前输出到标准错误流，并记录为 `alpha.strategy_source: "refs-attached"`。其他情况使用 `provider-default` 或 `explicit`。显式使用 `--alpha-mode native` 时仍要求原生 Alpha，收到 RGB 结果会报错。
- ** 下台请求其 key.** 计划中的密钥需要
  提示中的关键背景，因此引擎添加了 `--chroma-key` 键的行
  (`chroma.KEY_BACKGROUND_TEXT`，句子的中间步骤重绘也结束了)
  到一个提示没有键的提示， 并留下一个提示 - 没有第二个
  线。 一个提示命名另一个键的提示：哑光读取
  的键边界。 将键写为“洋红色背景”或“#FF00FF”：“无绿屏”
  读作命名为绿色，“纯品红背景”不读
  （[PROMPT-ASEMBLY](prompt-assembly.md#known-faults-kept-for-now)）。
  `alpha.key_background` records `{"injected": true|false, "key": …}`,
  stderr 说明哪个，报表的 `prompt` 是发送的提示。 只有 `auto` 的步骤
  down 添加行： `--alpha-mode chroma` 是来电者自己的密钥和提示符，而
  原生运行请求 alpha。
- **a ref ref ref with a transparent background.** 密钥
  是在模型运行之前计划的，但是在它之前读取raw 应用
  (`chroma.classify_raw_alpha`)：带有 alpha 波段的 RAW，其至少 5% 的像素
  在 alpha 0 处，至少一半的 alpha 0 处的一像素边框是 `real-alpha`和
  通过`native`检查
  (`alpha.strategy: "native"`, `alpha.strategy_source: "refs-attached-raw-alpha"`).
  无 alpha 波段或 alpha-0 像素的 raw — 绘制的
  棋盘、关键背景、不透明的 rgba — 是 `no-alpha` 和键控
  (`strategy_source: "refs-attached"`)，但在
  键控（下图）之前拒绝了彩绘棋盘。 缺少任一栏的 Alpha 0 是 `ambiguous`：
  键控，报告和 STDERR 中有 `warning`。 每次计划密钥的 ref 运行时，判决及其
  编号都在 `alpha.raw_alpha` 中。 检查
  仅属于 `auto` 的降级 - `--alpha-mode chroma` 密钥无论返回。
  alpha 波段的判断是一种函数，
  `chroma.alpha_verdict`： [`pixel-draw`](pixel-draw.md#gates) 的g3 询问它所绘制的每一帧
  （精灵或图标帧必须是 `real-alpha`，瓷砖 `no-alpha`)。
- **a 彩绘透明棋盘在keying之前被拒绝。**要求一个关键
  背景，模型有时会画灰白棋盘 编辑器显示在透明像素后面的
  。 哑光从边框上读取钥匙，因此它读取了
  棋盘和几乎整个图像的键：以这种方式键入的工作表中有
  没有任何东西可以剪切。 调用者再次生成。
- `--alpha-mode chroma` on codex 用于提示已携带关键背景的提示：本机请求为 **not** 添加到提示中
  和 raw 像 grok 运行一样被键入。
- `--alpha-mode native` ON `chroma`-only 提供商 **FAILS 大声在任何型号
  call** — 后端无法执行的策略不是备用候选，
  原生 → Chroma 也不会静默地发生（提示形状不同）。

<a name="sprite-row-usage"></a>
## 动作条带的用法

在 atlas 管道中 准备运行的行由
`sprite-gen gen-set --run-dir <run>` 生成：每个非镜像状态， `--concurrency` 6 在
时间，运行声明的每行 ref （`base-source.*`，或接受的
方向锚用于方向合同动作 ROW — `sprite_gen.curate.anchor` 拥有
选择）加上其布局指南，进入 `raw/<state>.png`。 每行得到
`reports/gen-set/<state>.json`，批处理写 `reports/gen-set/table.md` 和
`set.report.json`，现有的行被重复使用 `--force`，方向运行在其行之前生成
其锚，并在锚失败时停止，当任何行失败时，退出代码为
非零。 `--provider`（`codex`、`grok` 或 `openai`）按逐字授予；
未指定，它与 `gen` 一样解析（上图）：切换到为
无法运行的代码与行的 `auth_source` 以及询问停止
的行的行 （[ABOVE](#when-codex-cannot-run--ask-or-what-you-chose)）。 每行的
输出进入其日志，但一行的计费行和提供者开关也会在
终端上打印，因此计量行永远不会仅在文件中公布。

一行手工与 `gen-set` 相同的调用：`--provider codex`（或 `grok`）与
`prompts/<state>.txt`, writing `raw/<state>.png`.
行提示是 `prepare`。 对于一个不是 Biped 的物体，
`prepare --body-plan quadruped`（或 `legless`，或 `"<figure>=<plan>"` 每个数字）写入每一行
没有部分，身体缺少并说明它在
上的内容（[Sheet rows](video-pipeline.md#the-sheet-rows--prepare---body-plan)）。
行提示仍然在后台携带请求色键，帧
提取将其移除下游 — 行生成 **Without** `--transparent`，所以
原生策略不适用于它们。
校正回路（`sprite-gen correction-loop --provider-command …`）可驱动此
`gen` 命令作为其再生步骤，因此检查 → 分数 → 提示 → regenerate 关闭
以针对真实提供商。

<a name="speed"></a>
## 生成速度

每件选择：grok for speed，codex
用于更紧密的及时遵守。

<a name="--layout-guide--room-above-the-head-and-under-the-feet"></a>
## `--layout-guide` — 头顶和脚下的房间

从单词中抽取的单个静止器倾向于从上到下填充其框架。 动画原地
（步行，跳跃上升），然后头部接触到框架的顶部。 `--layout-guide`
绘制行指南的一插槽形式 `prepare` 为每一行写入并附加
`--ref`：

- 框架、行引导边缘和中心线的内部安全盒；
- 橙色 **CROWN LINE** 和 Teal **FLOOR LINE**，每个边距 *INSIDE* 安全
  盒。 在盒子自己的边缘上，一条冠线
  留出头发和帽子以填充其上方的房间，地板线显示为框架
  边缘漂浮在上面。

提示获得一个段落，说明每一行的含义：
头骨在橙线上的解剖顶部（头发、帽子、凸起的四肢和道具被忽略，但被保留在里面
盒子上的支撑鞋底，两条线作为比例尺和高度
而不是艺术品，输出中没有指南本身。 指南绘制
为 `--aspect-ratio` （没有一的正方形），报告记录了它使用的单元格
`extra.layout_guide` 中使用的单元格（大小、安全边距、 `crown_y`，`floor_y`）； 报告的 `refs` 是
仍然是来电者自己的。

该指南是附加的图像，因此它更改了调用：OpenAI 将其发送到
`/images/edits` 并将其计费为图像输入，grok 将其作为参考发送，并且
`--transparent` 与任何 `--ref` 一样，会进入 Chroma 键控。
模型遵循的程度有多紧密 随模型不同，因此在依赖它之前测量您使用的
(`--model`) 的模型。

<a name="--trim-alpha--the-bottom-edge-is-the-foot-line"></a>
## `--trim-alpha` — 底部边缘是脚线

A 生成的透明仍然在
脚下和两侧带有一条不可预测的空 alpha 带； 放置在同一层地线上的两个蒸馏器，然后站在不同高度的
，并且仍然换成一个带状单元（其脚位于电池
底部）跳跃。 `--trim-alpha`（仅与`--transparent`）在透明度步骤后将已发布的PNG裁剪到其不透明像素（alpha ≥ 8）的
bbox 图像的底部
边缘 *IS* 地面接触线。 主题永远不会被切割 — 只有完全透明的
边距进行 - 报告记录了 `extra.trim_alpha` 与 `bbox`、`before` /
`after` 尺寸和 `margin_px` 每一边都移除。 那个 `.raw.png` 在输出旁边
未触及。
