<a name="sprite-gen-video--image-to-video-with-your-own-grok-or-higgsfield-login-engine-ssot"></a>
# `sprite-gen video` — 图像到您自己的 grok 或 higgsfield 登录 (Engine SSOT)

> 拥有：`sprite-gen video`/`video-extend`/`video-edit`/`video-resume`：通过 Grok Imagine 或 Higgsfield 的静止图像和剪辑到 MP4 `--provider higgsfield`，带用户自己的凭证·索引：[docs/README.md](README.md)

`sprite-gen video`通过**GROK Imagine**
（Xai `POST /v1/videos/generations`）。 它是视频对应的
[`sprite-gen gen`](gen.md)：一呼一声=一静（+提示）→一 ** 验证** MP4
在磁盘上加上机器可读的报告。

同一引擎还引出 **Last Frame**，用 **Reference 引导剪辑
图像**, **EXTENDS** 现有剪辑 (`video-extend`), **Edits** 一带一
提示 (`video-edit`) 和 **asks 再次** 对于未完成的运行的一代，
通过其 `request_id` (`video-resume`)。

`--provider higgsfield` 在希格斯菲尔德制作 `video` 和 `video-resume` 剪辑
([HIGGSFIELD](#higgsfield))； 此页面上的其他所有内容都是 Grok 的。 `--provider antigravity`
被拒绝：反重力仅制作图片（[GEN](gen.md#antigravity--the-agy-cli-login)）。

此存储库不提供凭据。 您将自己的两种
表格之一以及它使用的每次运行报告。

<a name="modes--which-flags-call-what"></a>
## 模式 — 其中标志称为

| 动词/标志 | 端点 · 模型 | 体字段 | 选项允许 | 本地预检查（在任何呼叫之前） | `mode` |
|---|---|---|---|---|---|
| `video --image A` | `POST /v1/videos/generations` · `grok-imagine-video-1.5` (`--model` 免费） | `image{url}` | 持续时间 1-15，分辨率，方面，音频 | 仍然存在 | `image-to-video` |
| `video --image A --last-frame B` | · 1.5 仅| `image{url}`，`last_frame{url}` | 相同| 两个静止点存在； 经典`grok-imagine-video`拒绝| `first-last` |
| `video --last-frame B` | 相同 · 1.5 仅限 | `last_frame{url}` | | Classic 拒绝 | `last-frame` |
| `video --reference X [--reference Y …]` （+ 可选 `--image`) | 一样 · 1.5 （Classic 单独接受引用，但不接受 `--image` + 参考） | `reference_images:[{url}…]` (+ `image{url}`) | 持续时间、方面、音频； 决议 **480p/720p 只有** | 1-7 参考文献； 提示标签 `<IMAGE_n>` 以 `0 ≤ n < count` （基于 0）； `--resolution 1080p` 拒绝； 经典+ `--image` + 引用被拒绝 | `reference` |
| `video-extend --video in.mp4 --duration N` | `POST /v1/videos/extensions`·**`grok-imagine-video`强制** | `video{url}`，`duration` | 持续时间 2–10（仅限延长；默认为 6）。 无分辨率/方面/模型标志：输出继承输入的，上限为 720p | `.mp4`，带 `ftyp` 盒； FF探针持续时间2–15 s | `extend` |
| `video-edit --video in.mp4` | `POST /v1/videos/edits`·**`grok-imagine-video`强制** | `video{url}` | 无持续时间/分辨率/方面/型号：输出继承输入的，上限为 720p | `.mp4` 带 `ftyp` 盒； FF探头持续时间 ≤ 8.7 S | `edit` |
| `video-resume --request-id <id>` | **NO Post** — 仅限 `GET /v1/videos/{id}`； 该模型是使用 | 提出的任何请求 — | 无：请求是一个较早运行提交的 | ID 是字母、数字、`.`、 `_`, `-` | `resume` |

Invariants:

- `<IMAGE_n>` 是**0-based**：`<IMAGE_0>`是第一个`--reference`。

<a name="setup--pick-one-credential"></a>
## 设置 — 选择一种凭证

| `auth_source` | 您需要什么 | 计费 | 如何设置 |
|---|---|---|---|
| `grok-login`（默认） | `grok` CLI 登录 | 您的 Supergrok **imagine Quota**（无控制台花费） | 安装 Grok CLI，运行 `grok login`（用于浏览器的 `--oauth`，用于无头盒的 `--device-auth`）。 它写`~/.grok/auth.json`； 这个工具只读它。 |
| `XAI_API_KEY` | 安XAI控制台API密钥|主机信用 | `export XAI_API_KEY=xai-…` |

分辨率顺序为图片和视频：**The Grok 订阅
登录 WINS**，即使设置了 `XAI_API_KEY`。 `GROK_HOME` 重新定位 `~/.grok`。
仅当配置的 API 密钥不存在登录文件时，才能使用控制台积分。
过期、不可读、损坏或拒绝 API 的登录会停止请求； 它从不
切换到 API 信用。
`SPRITE_GEN_LOGINS=off` 读取无登录并仅在 `XAI_API_KEY` 上运行。
`SPRITE_GEN_XAI_BASE_URL` 通过
发送请求、轮询和剪辑的下载（[PROVIDER） 地址](gen.md#provider-addresses)和
[订阅登录OFF](gen.md#subscription-logins-off) docs/gen.md）。

<a name="the-login-token-expires--and-this-tool-does-not-refresh-it"></a>
### 登录令牌过期 - 此工具不刷新

`sprite-gen video` 读取 `expires_at` **BEFORE
上传任何东西**； 如果它通过了，运行会失败，刷新
处方而不是在 403 中上传中赌博：

```
xai: the grok login token expired at 2026-09-08T10:56:34Z (now …); nothing was uploaded.
  refresh it with `grok models` run from an empty directory (e.g. `cd "$(mktemp -d)"`) — a non-agent round-trip; never a bare prompt like `grok -p …`, which starts the coding agent in your cwd — or sign in again with `grok login`. This tool never rewrites ~/.grok/auth.json itself.
```

## Higgsfield

`--provider higgsfield` 在希格斯菲尔德而不是 grok 上制作剪辑 想象一下。
`--provider grok` 是默认的，没有提供商要求它的运行
总是要求：6 s, 720p, `grok-imagine-video-1.5`。 凭证是希格斯菲尔德的
自己的，与图片的顺序相同：`higgsfield` CLI 用
`higgsfield auth login` 登录 API 密钥
（`HF_API_KEY_ID` + `HF_API_KEY_SECRET` 或 `HF_CREDENTIALS`），在请求离开前用
充电线计费。 参见
[HIGGSFIELD 在 docs/gen.md](gen.md#higgsfield--its-cli-login-first-its-api-key-without-one),
重用发动机及其添加的内容。

| 标志 | 在希格斯菲尔德 |
|---|---|
| `--model` | 登录时的CLI 视频作业类型(`higgsfield model list --video`)，一个记录在键上的端点。 无：登录时：`seedance_2_0_mini`（480p、2026-12-01、4秒、结束帧和最多9个参考） `bytedance/seedance-2.0/image-to-video` 或 `bytedance/seedance-2.0/reference-to-video` 带 `--reference` |
| `--image` | 起始帧 (`start_image`/`image_url`) |
| `--last-frame` | 端帧（`end_image`/`end_image_url`；Kling's `last_image_url`）； 关键，只有`--image` |
| `--reference` | 图像 (`image_references` / `image_urls`) |
| `--duration`, `--resolution`、`--aspect-ratio`、`--audio`/`--no-audio` |作为模型的自身参数发送，且仅在给出时； 遗漏，模型自己的默认值（Seedance Mini：5 秒，720p，音频开启） |

在购买任何东西之前从其声明中读取模型所需要的内容：
不声明，其声明的列表或范围之外的值，或它不接受的框架或引用
不接受命名标志。 声明的界限是
higgsfield 在创建作业时自己的检查，这什么都不做：Seedance Mini
回答 `duration: Input should be greater than or equal to 4` 3 s 和 4 到 15.
GROK 视频 1.5 Lite on Higgsfield 仅采用起始帧，因此 `--last-frame` 和
`--reference` 在那里被拒绝。

- `video-extend` 和`video-edit` STOP GROK's: `--provider higgsfield` 被拒绝命名
  `video --provider higgsfield` 对于新剪辑。
- `--direction side` 被拒绝：在购买夹子
  之前，它的正对检查读取了 grok 上的静止值。 先检查静止（`sprite-gen gen --direction side`），或者让
  `video-set` 来做。
- 剪辑是作业的文件，下载，检查 `ftyp` 框并发布为
  GROK 剪辑是，所以 `video-frames`, `video-loop` 和其他人以同样的方式读取它。
  4 S 480P Seedance Mini Clip 在 24 FPS、97 帧 (2026-12-01) 时测量了 864 × 496。
- 报表的 `provider` 是 `higgsfield`，其 `request_id` 是 Higgsfield 作业
  ID。 `extra` 持有 `transport` 和发送的 `params`。 结果的 `host` 保留，但
  从来没有它的 URL，它为您的帐户命名。
- 在轮询超时或未下载的情况下仍在运行的作业是
  [未了](#an-unfinished-generation) 同样的方式：行名
  `sprite-gen video-resume --provider higgsfield --request-id <job id> --out ...`.
  `video-resume --provider higgsfield` 再次要求
  (`higgsfield generate get` / `GET /requests/<id>/status`) 并且什么都不买。
- `nsfw`（Higgsfield 的适度块）、`failed` 和 `canceled` 结束运行命名
  作业，没有写任何内容。

`video-set --video-provider higgsfield [--video-model ID]` 以这种方式制作设置的
的每个剪辑。 Grok 上仍然检查侧视图的正面，并且中步重绘
仍然使用 `--still-provider`。 集合的剪辑默认为 3 秒（攻击 2 秒），
Seedance Mini 在购买任何东西之前拒绝，因此给 `--duration 4` 或
模型 剪辑。

## CLI

<a name="sprite-gen-video--generations-image-to-video-firstlast-frame-references"></a>
### `sprite-gen video` — 世代（图片到视频、first/last 帧、参考资料）

```bash
sprite-gen video \
  [--image still.png] \                # first frame / the still to animate (PNG / JPEG / WebP, inline data URL)
  [--last-frame end.png] \             # pin the closing frame (grok-imagine-video-1.5 only); alone or with --image
  [--reference a.png --reference b.png …] \   # 1..7 references; name them in the prompt as <IMAGE_0>, <IMAGE_1>, …
  --prompt "Camera locked. Gentle idle sway, tail flick." \   # or --prompt-file
  --out clip.mp4 \
  [--provider grok|higgsfield]       # default grok ([Higgsfield](#higgsfield))
  [--duration 6]                     # 1..15 seconds (default 6; higgsfield: the model's own)
  [--resolution 720p]                # 480p | 720p | 1080p (default 720p; 1080p is refused with --reference; higgsfield: the model's own)
  [--aspect-ratio 1:1]               # 1:1 16:9 9:16 4:3 3:4 3:2 2:3 (default: the still's ratio)
  [--audio | --no-audio]             # default: the API's default (audio on)
  [--model grok-imagine-video-1.5]   # higgsfield: a CLI job type or a documented endpoint
  [--report clip.report.json]
```

至少一种 需要`--image`、`--last-frame`、`--reference`。 该模式是从标志中派生的
（见上表），并写入报告中为 `mode`。

对视频的引用倾向于将打开的构图锁定到引用的场景
图像，因此将
字符引用放在最后，或者将场景引用放在最后，否则将场景排除在外。

<a name="sprite-gen-video-extend--continue-a-clip"></a>
### `sprite-gen video-extend` — 继续剪辑

```bash
sprite-gen video-extend \
  --video clip.mp4 \                   # 2..15 s mp4 (a 15-second clip's 15.04 s container is accepted)
  --prompt "she presses the attack, camera tracks low" \
  --out longer.mp4 \
  [--duration 6]                     # seconds ADDED, 2..10 (default 6)
  [--report longer.report.json]
```

API 将 **input + 扩展作为 clip** 返回。

<a name="sprite-gen-video-edit--change-a-clip-with-a-prompt"></a>
### `sprite-gen video-edit` — 用提示更改一个

```bash
sprite-gen video-edit \
  --video clip.mp4 \                   # at most 8.7 s
  --prompt "change her hakama to solid black, keep everything else" \
  --out edited.mp4 \
  [--report edited.report.json]
```

<a name="sprite-gen-video-resume--ask-again-for-an-unfinished-generation"></a>
### `sprite-gen video-resume` — 再次请求未完成的

```bash
sprite-gen video-resume \
  --request-id <id> \                  # the request_id an unfinished run named
  [--provider grok|higgsfield] \       # the provider it was made on (the unfinished line names it)
  --out clip.mp4 \
  [--report clip.report.json]
```

在凭证上运行它 提交了
的请求——未完成的报告的 `auth_source`； 首先刷新过期的登录名。

- 再次缩短 — 超时、被拒绝的凭据或失败的下载 —
  在同一 ID 上未完成，`verb: "video-resume"`（下），可以恢复
  再次。 每个恢复重新轮询，因此从中获取下载失败的剪辑
  url 新的投票名称。

<a name="a-picture-shown-again"></a>
### 再次显示的图片

提供者有时会重复一帧：连续两帧显示一张图片，
运动停在那里。 `video`、`video-extend`、`video-edit`和`video-resume`
他们为此发布的剪辑，逐帧使用ffmpeg，视频循环读取其单元格
（docs/loop-repair.md 第 7 节）：拍摄对象周围的平面画布（最常见的
4 px 边框的颜色，如果它是半边框或更多）不被读取，所以主体的
像素决定； 在每个像素上读取整个拍摄的场景。 剪辑发布为
提供者做到了； 没有什么被填满。 一个重复的帧在 stderr 上命名，

```
video: warning: clip.mp4 shows one picture on frames 40-41 (143/144 poses/frames): the clip repeats a frame there, kept as the provider made it; video-loop makes such cells again between the poses beside them (docs/loop-repair.md section 7)
```

报告的读数为`held`：`read`、`frames`、`poses`、`cells`、
`background`（画布颜色，或 `null`），读数的阈值（`pixel_same`，
`changed_max`、`hold_max`）和`held_runs`（`start`、`length`）。 剪辑的开口和
录制姿势和比绘图更长的运行时间 (`hold_max`, 3) 与
一个 `why` ，没有警告过——任一端的静止装置，或保持运动意味着。 没有
ffmpeg，或者文件 ffmpeg 无法读取，`held` 是 `{"read": false, "why": …}` 和运行
说它的帧没有被读取； 该剪辑仍在发布。
一个剪辑，每帧都是画布（画布颜色为
后没有剩余像素）也没有被读取：`held` 是 `read` false，与 `frames`、`background` 和
`why` （对于 8 帧剪辑： `8 帧中没有帧显示一个主题：每个像素都在 0.12
它在 (...)`) 上拍摄的颜色，警告行显示其帧未被读取
再次显示的图片； 该剪辑仍在发布。

<a name="an-unfinished-generation"></a>
### 未完成的一代

Xai 接受了请求，并且运行在它之前就结束了——投票超时来自
其民意调查仍未决、拒绝或未得到答复（或在任何民意调查之前），Xai 拒绝了
民意调查中的凭据，或投票说完成并且无法下载剪辑
时间或根本，或投票没有命名的 URL 来下载它。 有可能
完成并收费 - 完成了一个剪辑 - 所以运行结束命名
请求和 `video-resume` 命令再次请求它，从不拒绝
再次发送：

```
video: generation <id> was accepted, but its polls were refused (last answer 429) until the poll timeout (600s, 14 polls); it may still finish and be billed — ask for request_id=<id> again with `sprite-gen video-resume --request-id <id> --out /abs/clip.mp4` instead of submitting a new request; nothing was written
video: generation <id> was accepted, but its polls got no answer (last: timed out) until the poll timeout (600s, 14 polls); it may still finish and be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> still 'pending' after 150 polls — poll timeout; it may still finish and be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> was accepted after the poll timeout (600s) had run out, before any poll; it may still finish and be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> was accepted, but xAI rejected the credential (grok-login) on poll 30 (answer 401); it may still finish and be billed — refresh the login with `grok models` run from an empty directory (e.g. `cd "$(mktemp -d)"`) or `grok login`, then ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its download got no answer (last: IncompleteRead(1048576 bytes read, 3195904 more expected)) after 3 attempts; the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its download was refused (last answer 503) after 3 attempts; the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its download was refused (answer 404); the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its download got no answer (last: timed out) until the poll timeout (210s, 1 attempt); the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its poll named no video url to download; the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
video: generation <id> is done, but its download brought 34 bytes that are not an mp4 (no ftyp box); the clip is made and may be billed — ask for request_id=<id> again with `…` instead of submitting a new request; nothing was written
```

提交后若读取不到 `request_id`，程序会结束请求。网络错误对应 `xai: request failed or timed out; no automatic retry (the server may have accepted it)`，响应无法解析时会报告 JSON 格式错误。

<a name="quotas-and-limits"></a>
## 配额和限制

- 想象一下配额是每周的 Supergrok 津贴； 当它用尽API时
  拒绝发布，并且运行失败并显示该消息。
- 拒绝请求或失败的轮询在状态下命名提供者的代码，
  `(HTTP 400) code=invalid_argument`，从顶级 `code` 或 `error`
  对象。 `invalid_argument` 涵盖了适度和不良参数，因此
  不称为内容政策拒绝； 回来的剪辑 `done` 以
  `video.respect_moderation: false` is:
  `<verb>: generation <id> refused by the provider's content policy (HTTP 200) respect_moderation=false; nothing was written`.
- 输出是模型返回的任何内容（通常是带有音频的H.264 MP4，除非
  `--no-audio`）。 它被阅读为再次显示的图片（上图）并在
  发布时发布； 下游帧提取是一个单独的步骤，而不是此命令的一部分。

<a name="related"></a>
## 相关文档

- [video-pipeline.md](video-pipeline.md#a-clip-from-a-video-mcp-on-your-agent--zcre) — 您的代理使用视频 MCP (ZCRE) 创建的剪辑而不是此命令
