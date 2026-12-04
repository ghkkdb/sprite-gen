<a name="sprite-gen-capabilities-what-the-engine-can-do-for-a-machine-to-read"></a>
# `sprite-gen capabilities`：引擎可以做什么，让机器读取

> 拥有： `sprite-gen capabilities`：每个动词和参数的机器可读列表，读出 CLI 解析器，每个动词的提供者可能调用和计费，提供者地址和登录变量 · 索引：[docs/README.md](README.md)

```bash
sprite-gen capabilities > capabilities.json
```

它打印一行 JSON 行并且不接受任何参数。 驾驶引擎的代理人读取
一次，而不是为每个动词运行 `--help`。 它大约是顶级帮助的
字节的四分之一，以及每个动词和旧名称的 `--help` （管道，
的默认宽度）。

每个动词和每个参数都从解析器中读取，CLI 运行（`cli.COMMANDS`
和由它构建的解析器）。 添加到 CLI 中的动词或标志与
没有其他任何书面，也没有列出参数 `--help` 隐藏。 解析器不持有的一个
解析器不支持的事实是动词可能调用的提供者。 那是桌子
`PROVIDER_CALLS` 在 `sprite_gen/workflow/capabilities.py`，它唯一的地方
写的地方。 `tests/workflow/test_capabilities.py` 根据解析器和
检查列表对每个动词的打印选项。

<a name="the-document"></a>
## 文档

| 密钥 | 什么它持有 |
|---|---|
| `kind` | `sprite-gen-capabilities` |
| `version` | 已安装的软件包版本（`unknown` 来自裸结） |
| `providers` | 每个提供者（`openai`, `xai`, `anthropic`, `higgsfield`): `base_url_env` （移动其调用的变量）， `base_url` （未设置时使用的文档地址）， `key_env` （它的 API 密钥）和 `key_env_pair` 其中键也可以作为两个变量给出，它的ID和它的秘密（`higgsfield`: `HF_API_KEY_ID`, `HF_API_KEY_SECRET`); docs/gen.md, [提供者地址](gen.md#provider-addresses) |
| `logins_env` | `SPRITE_GEN_LOGINS`，其中`off`关闭订阅登录 （[Subscription登录Off](gen.md#subscription-logins-off)） |
| `codex_driver` | 不带`--model`的模型和努力生成：`model`，`effort`， `model_from`和`effort_from`（`saved`或`built-in`）和`built_in`（`model`， `effort`); [The Codex 驱动器型号](gen.md#the-codex-driver-model) |
| `verbs` | 每个动词，按 `sprite-gen --help` 表的顺序 |

文件说引擎可以做什么，而不是如何 设置此过程：变量
在环境中设置不改变它。 一种例外是 `codex_driver`，从保存的设置中读取
，以便工具可以显示有效的驱动程序；
无法读取的设置文件停止命令。

每个动词：

| 键 | 它拥有什么 |
|---|---|
| `domain` | `sprite-gen --help` (`sprite_gen/_modules.py`) |
| `description` | 线 `sprite-gen --help` 为其打印 |
| `providers` | 它可以通过 HTTP 调用的提供商； 不在调用时不存在 |
| `paid` | 是否可以由提供者进行计费：每个动词都为 true 调用一号，除了 `video-resume`，它要求一个较早的运行购买的 |
| `old_names` | 仍然运行它的早期名称 (`video-follow` for `video-sway`) |
| `args` | 其参数，按 `--help` 的顺序列出 |
| `exclusive` | 最多为一的组：`one_of`（参数名称），`required` 必须为 |
| `commands` | 自己的子动词 (`rife install`) `description`、`args`和`exclusive` |

每个参数只包含适用的内容：

| 密钥 | 其持有什么 |
|---|---|
| `name` | 其长拼写 (`--out`)，或其位置为 1 |
| `aliases` | 其他拼写（`-o`，`--no-loop`） |
| `positional` | true 用于位置参数 |
| `type` | `path`, `int`, `float`、`flag`（无值）或解析器使用的读取函数的名称（`grid` 用于 `COLSxROWS`， `region`，`box`，...）； 缺少文本 |
| `nargs` | 多少个值，正如 argparse 所说 (`*`, `?`) |
| `repeat` | 可能被给予多次 |
| `default` | 默认； 仅当标志未关闭时，它才 |
| `required` | 必须给出时为真 |
| `choices` | 所需值 |

路径是用 `/` 编写的。 动词的参数含义、单位和示例在
中的 `--help` 和它的 doc （[docs/README.md](README.md)）。

<a name="the-providers-each-verb-may-call"></a>
## 提供者每个动词可以调用

| 动词 | 提供者 | 付费 |
|---|---|---|
| `gen`, `gen-set`, `logo` | `openai` (`--provider openai`)、`xai` (`--provider grok`)、`higgsfield` (`--provider higgsfield` on API key)； CODEX、`agy` (`--provider antigravity`) 和 `higgsfield` CLI 在自己的登录中运行 | 是 |
| `pixel-draw` | `anthropic` | yes |
| `curation` | `xai`（GROK上的重写和中间按钮；其上的代码 自己登录）| 是 |
| `video`, `video-set` | `xai`, `higgsfield` (`--provider higgsfield`, `video-set --video-provider higgsfield`) | yes |
| `video-extend`, `video-edit` | `xai` | yes |
| `video-resume` | `xai`, `higgsfield` (`--provider higgsfield`) | no |

每个其他动词都调用 No Provider。
