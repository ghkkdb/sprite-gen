<a name="릴리즈--태그를-push-하고-레인이-빌드한-것으로-릴리즈-페이지를-낸다"></a>
# 发版规范

本文说明如何用 `vX.Y.Z` 标签发布、何时运行 Linux 或 GPU 回归、构建哪些制品，以及如何记录发布门禁。参见 [文档索引](README.md)。

推送 `vX.Y.Z` 标签后，由 `scripts/release_publish.py` 从该标签对应树的 `CHANGELOG.md` 读取版本条目，生成发布页面。这样版本标签、说明和制品可以对应到同一提交。

[常规 CI](../.github/workflows/ci.yml) 在推送到 `main` 或提交拉取请求时运行严格仓检与选定回归。正式发布使用下面的验证流程。

- **Linux 发布流程**使用 `scripts/linux_lane.sh`，针对维护者指定的提交运行在 Ubuntu x86-64 托管主机上。 [外部发布工作流](https://github.com/aldegad/sprite-gen-lane) 的 `linux-lane.yml` 通过公开克隆获取源码，每次发布运行完整非 RIFE 测试，并构建 wheel 与 sdist。
- **GPU 发布流程**使用 `scripts/cuda_lane.py`，在维护者的 NVIDIA 主机验证 RIFE，包括 `real_rife`、`torch_rife` 和 `rife_pinned`。根据 `scripts/release_gates.py` 判断当前变更是否涉及 GPU 验证，并将运行或跳过的依据写入发布页的门禁记录。

发布页面附带验证流程产出的制品。

<a name="리눅스-레인--몫-여섯을-나란히"></a>
## Linux Lane - 六个商并排

该工作流的一项执行是六个 `suite` 作业。 每个作业都使用 `scripts/linux_lane.sh --shard K/6` 进行测试的一部分：
由于 `tests/conftest.py` 每次测试都将 ID 的 SHA256 的一份份额添加到每个测试中，六个份额的总和一次。
转（`tests/release/test_fast_bundle.py` 手表）。 在作业中，份额由跑步者的处理器（pytest-xdist，
`pytest -n auto --dist loadfile`）。 因为它是给文件中的一个工作者，所以模块被制作一次并通过几个测试（模块）读取
固定装置）每股制作一次。 如果只是几分钟（face pack），在该模块上放置一个`one_share`标记并将其放在模块的一个配额中：
然后，它是一次运行一次。 如果您为每个工人单独制作，您可以与每个处理器（您的工人，与工人的数量一样多）制作它。
他们每个人都花了超过 5 分钟的时间来获得他们一次所做的分享）。 如果同一运行中的所有六个 `suite` 作业都是绿色的（在 `verdict` 的杂项中为绿色），则提交是 Linux。
它穿过车道。 当您有四份分享时，当您被慢跑者（9 分 56 秒）抓住时，挂钟会在 10 分钟内到达。 所以到六
共享 如果您使用 `-f artifact=true` 运行它，所有六个共享都已通过，`package` 作业打包提交（下图）。
“一捆”4）。

车道在没有任何 Fire 触摸的情况下运行：设置了 `SPRITE_GEN_RIFE` 或将 rife-ncnn-vulkan 设置为路径。
如果您没有启动，请清空引擎正在查找的用户数据目录。 所以，用 `real_rife`·`torch_rife` 进行测试
出于这个原因，使用 `rife_pinned` 的测试不会跳过，而是以二进制调用 0 为固定。 跑步者没有GPU，当从CPU的Vulkan驱动程序（Mesa llvmpipe）运行这些测试时，就是这样
它几乎占用了所有一次运行。

`scripts/linux_lane.sh` 通过为每个 `pytest` 调用传递 `--full` 来转发所有测试（对于 GPU 通道也是如此）。 一般
`pytest` 执行是 `pyproject.toml` 注册在 `slow` 标记测试 `tests/conftest.py` 从执行目标中快速排除
这是一个捆绑。 因此，Quick Bundle Skipping 测试 (`slow`) 在 Linux 通道上运行，而 Rife 的测试仅由 GPU 通道运行 - 仅标记。
没有连接的测试，并且不会在任何门上运行。 `tests/release/test_fast_bundle.py` 通话中 `pytest`
检查是否有 `--full`。

即使是相同的像素，Linux 和 macOS 中的 PNG 文件字节之间的差异也不同，因此在 macOS 中对数据字节的测试失败，而没有改变 Linux 通道中的任何内容。 它不是字节，而是 `tests/picture_digest.py` 的 `picture_digest`，并将所有帧放入解码的图片中（所有帧以 RGBA 解码和每帧大小，以及帧数）。 压缩文件的丢失（jpeg，丢失webp）也可以根据解码器的构建更改像素，因此不要将其值与您在同一运行中创建的对进行比较。

实际的 rife-ncnn-vulkan 测试显示 `real_rife` 标记（由 `pyproject.toml` 注册，
如果 `tests/conftest.py` 找不到 rife，请跳过该标记的测试）。 在 Linux 通道 (`--rife-unmeasured`)
出于这个原因跳过测试，GPU 通道是 `sprite-gen rife install`（该确认帧）和整个套件。
使用 `real_rife`、`torch_rife` 和 `rife_pinned` (`pytest --full -m "real_rife or torch_rife or rife_pinned"`) 进行测试
TURN - 跳过 1，如果没有标记测试，则失败。 所以新的实数检验是靠自己的，如果你只是打个分，GPU 通道就会自发。
walk 测试用 `as_pinned` 修复二进制中的调用次数，放在 `rife_pinned` 上。 如果测试没有找到二进制
由于调用固定为 0 并通过不跳过（Linux 通道），因此对二进制的调用次数仅由 GPU 通道测量。
对于每个达到 `as_pinned` 的测试（无论是在文本中还是通过模块的帮助程序或夹具），都有一个标记，并且
每次考试 `as_pinned` 触摸 `tests/release/test_rife_pinned.py` 我们走吧

切割的基本填充（`--fill-held auto`) 达到足够频繁地运行以超过 CPU 的 Vulkan 驱动程序的默认 120 S 限制的二进制和测试。 `real_rife` 就像一个长的二进制测试，无论是否 `@pytest.mark.timeout(900)` 并注释二进制调用的数量 `tests/conftest.py` 关系 `as_pinned` 模型请求的 rife 执行次数由 model 固定（如果没有找到二进制，则调用数设置为 0，即没有调用，这是以前的调用 `rife_located()` 和假的时候一样）。 `as_pinned` 如果以 int 形式接收到固定值，则正确的数字为 `(floor, top)` 成对接收时，从底层固定到顶端，包括两端，固定值可以给每个模型，也可以作为模型名称的字典作为关键字给所有模型，这种读取方法是 `tests/release/test_rife_pins.py` 是固定的。 rife-v4.6 与以前一样用正确的数字固定，并且 rife-v4.25 它固定在两端之间，如果一对被赋予另一个模型，它会被 ValueError 拒绝。 以前，盛行v4.25 我将其固定在固定值之下，但有一个复习点，即它通过了跳过插值的更改（如果没有调用或太少），因此它现在固定在下限和上限之间。 下限是在另一个分数中没有重新创建帧时，剪切发出的呼叫次数，并且它是两次对切割请求的帧请求一次的调用。 上限是 Apple GPU 和 llvmpipe（CPU 的 Vulkan 驱动程序，Linux 通道用于运行 rife）测量的最大数量。 由 GPU 通道的 NVIDIA Vulkan 测量的数字尚未达到此上限：GPU 通道 `rife_pinned` 当您通过测试时，您测量并超过一个数字，上限将用该数字进行校正。 rife-v4.25 作用域的原因是帧是用float16执行的，没有扩充，所以帧根据GPU的操作而改变，并相应地拒绝帧，在其他分数中重新创建的帧也是不同的。 下限计算切割请求的框架，而不是螺旋保持部分中的所有单元来填充。 一个已被拒绝的框架，没有剩余部分来完成部分填充，因此在四种情况下，剪切调用的二进制文件比每个单元格创建一帧时更少。 修复了 35 个案例在两台机器上运行，其中 24 台达到二进制，在所有情况下，两台机器及时请求相同数量的帧，因此下限是每种情况下的 1 个，在 1 个合成步行中，Apple GPU 中的二进制是 8。 在llvmpipe中，除了被称为10次的机器之外，两台机器的数量是相同的，24个案例中有9个没有重新创建任何帧，因此下限和上限相同，因此正确的数量是固定的，rife-。v4.6 这个数字等于所有被测量的机器。 他们只运行几次二进制文件，并且没有在基本范围内以悠闲结束的方式结束的两个测试。 固定的目的保持不变。 由于 CPU 的 Vulkan 驱动程序需要几秒钟的时间进行一次运行，因此需要更多执行的更改不是超时，而是调用次数。 现在需要更少帧的更改还需要调用数量。

测试翻转Rife的火炬后端（`SPRITE_GEN_RIFE_BACKEND=torch`，docs/loop-repair.md 1）
`torch_rife` 被标记（`pyproject.toml` 寄存器）。 `tests/conftest.py` 并不意味着 PyTorch 是导入的
不要，或 `rife.locate_model()` 找不到这个模型 `SPRITE_GEN_RIFE_DEVICE` 去名字
如果它不存在（默认 CUDA，但如果没有 CUDA），请跳过该标记的测试。 Linux 通道不安装 PyTorch，
测试在 GPU 通道上使用 CUDA 运行。 将 `real_rife` 和 `torch_rife` 一起测试（同一机器和火炬板的二进制文件）
判断比较）也由 GPU 通道并排运行。 在Linux Lane中，使用`torch_rife`进行测试也是因为Rife。
这是可以跳过的东西。 `tests/release/test_lane_rife_collection.py` 的显示测试也接收到两个指示。

在没有 rife 时不跳过或收集的测试不会通过任何一条车道测量。 所以Linux通道
将考试转到 `pytest --full --rife-unmeasured`，并在执行时跳过所有内容——无论是跳过标记、夹具还是测试
在主文本或文件导入中 — `tests/conftest.py` 看到 `real_rife`·`torch_rife` 显示。 没有标记，同样
如果文件的 `NOT_RIFE_SKIPS` 没有 rife，并且由于某个原因（通道未给出的输入）未跳过该名称，结果就是结果。
转换为失败并给出测试名称。 既然没有盛行的测试是看不见的，
`tests/release/test_lane_rife_collection.py` 收集一次，带一个假装有 rife 的带，收集一次，
，或跳过指示 每次测试都需要一个指示，如果不是 名字失败了。

<a name="gpu-레인--rife-의-시험을-nvidia-호스트에서"></a>
## GPU 通道 — 来自 NVIDIA 主机

`scripts/cuda_lane.py` 的 RIFE 测试 对维护者的 NVIDIA GPU 主机进行 RIFE 测试：二进制是主机的 Vulkan
，火炬版本是CUDA。 仅使用标准库。 `pack` 在一台机器上运行，其余来自主机，并且每个来自主机的
呼叫都在 10 分钟内完成以保存远程设备：

```bash
# safedeps 가 있는 기계에서, 잴 커밋을 체크아웃한 트리(커밋되지 않은 변경이 없는)로
.venv/bin/python scripts/cuda_lane.py pack --requirements <목록> --out <빈 디렉터리> [--host-spec <생태계>:<이름>@<버전> ...]
# 그 디렉터리를 호스트로 옮긴 뒤, 호스트에서 Python 3.14 로
python -I <디렉터리>/cuda_lane.py prepare --pack <디렉터리> [--wheels <PyPI 에 없는 휠의 디렉터리>] [--rife-zip <zip>] [--tools <디렉터리>]
python -I <디렉터리>/cuda_lane.py test --pack <디렉터리> --chunk K/N [--budget <초>] [--leave <시험> ...]   # K = 1..N 마다 한 번
python -I <디렉터리>/cuda_lane.py test --pack <디렉터리> --alone <시험> [--limit <초>]   # 토막이 남긴 시험마다
python -I <디렉터리>/cuda_lane.py verdict --pack <디렉터리> --chunks N
```

GPU 流程由维护者手动启动。常规 CI 使用托管运行器，GPU 主机通过维护者准备的 `pack` 目录接收验证输入。

列表是一行中所有包的列表在 `이름==버전 --hash=sha256:<값>` 中，一一（反斜杠也可以是
可以跟随）。 的树 `[dev]` 和 PyTorch 2.13.0 CUDA的依赖关闭主机的平台和Python 3.14 符合它
如果你是linux主机，pypi的 `torch==2.13.0`（Linux 轮子是 Cuda 13 版本），如果你是 Windows 主机，PyTorch CU130
索引写下 `torch==2.13.0+cu130`（PyPI 的窗口轮是 CPU版本）。 不在 PyPi 中的车轮放置在 `--wheels`
目录中。

`pack` 在列表的每个包上（pytorch 是一个本地标记，每个 `--host-spec`（主机）
折叠在列表之外，用于 例如，如果它是 Python 在 Windows 上解压 python.org 的 NuGet 包，则
`nuget:python@3.14.10`) 转动 `safedeps check`。 答案不是 `clean` 或 `already_approved`，而是
未完成的测试（`error`, `check_did_not_finish`)，以及没有打开现场的安全 `pack` 停止， `pack` 银
- 那么主机就没有任何安装了。 所有测试都必须通过头树 (`git archive`),
`SOURCE_SHA`，检查列表（`requirements.txt`），每个测试的答案（`checks.json`）和该提交的`cuda_lane.py`。 写
`prepare` 是 `checks.json` 如果列表中的每一行都没有通过检查，或者列表与测试不同，则不会创建任何内容。
停止两个暂停 `tests/release/test_cuda_lane.py`。 当您没有编写和读取
停止者：`ffmpeg`和libwebp 1.5或更高的`img2webp`（带`-exact`）应该是
如果你给`--tools <디렉터리>`，目录是在`prepared.json`写的，每个piec的目录都是一样的。 然后是主机
它使用放置在 Lane 目录中的工具运行，而无需更改路径。 找到的工具的路径和 `ffmpeg -version` 的第一行
它保留在 `prepared.json` 和 `run.json` `tools` 中。

`prepare` 为 Python 3.14 构建了一个新的虚拟环境，就像 Linux 通道在干净的克隆上传播一样。 哈希列表的轮子
我检查，接收，仅使用接收到的文件安装，使用`pip install -e "src[dev]"`安装树（不接收更多），以及`pip check`
转为`sprite-gen rife install`（二进制和模型，确认帧是主机的Vulkan到二进制）
把它放在执行目录中。 Windows 无法在长路径未打开的地方使用 260 个字符或更多字符，并且 PyTorch
2.13.0+CU130 轮子的名称有 173 个字符。 所以 `prepare` 不适合轮子在虚拟环境下使用的最长路径。
否则，它会在铺设之前停下来告诉你需要缩短多少个字符。 在不更改主机设置的情况下缩短目录的路径。
抓住它（例如，`<드라이브>:\<짧은 이름>\<SHA 앞 7자>`）。 在主机的 GPU 上：

- 使用 `nvidia-smi` 检查 GPU 和驱动程序，并使用 PyTorch 检查 CUDA（如果 PyTorch 未能找到 GPU，则失败）。
- 将安装的确认框放入 CUDA (`sprite-gen rife install --backend torch`, `SPRITE_GEN_RIFE_DEVICE=cuda`)。
- 收集所有使用 `real_rife`、`torch_rife` 和 `rife_pinned` 的测试 (`pytest --collect-only`)。 如果没有标记的测试，则是失败。
  收集到目前为止仍在 `prepared.json` 和 `logs/` 中。

测试变成碎片。 `test --chunk K/N` 是收集的测试（`pytest --shard K/N`，是Linux rain编写的）所使用的一种。
共享）转：二进制由`prepare`（`SPRITE_GEN_RIFE`）制作，火炬版本为CUDA，两项测试一起是两个。
将后端并排放置。 如果连一个失败或跳过，片段就是失败。 切割必须在预算内完成（基数为 540 秒）。
如果你越过，即使是片段浮动的过程也会停止并仍然失败。 它超越了任何下属。 那时，测试被翻转过预算，测试是单独运行的（下面的“单独测试”），从一开始就再次划分相同的N。 每一件
（pytest）它是什么以及如何转动的 `--junitxml` 每次测试的结果和时间 `chunk-K-of-N.json` 要么通过
即使失败，同一个片段也只转动一次。 如果一项测试不能在削减预算中，则测试在名称中。
离开（`--leave`，所有共享的片段中相同）：pytest 减去它，片段的记录写下名字。 切片
留下的测试可以单独运行（`test --alone <시험>`，磁记录`alone-<이름>.json`）。 循环板是极限（`--limit`，
如果你不给它，这取决于预算），如果它结束了，它就会停止并失败。 预算仅为 1（540 秒），并测量极限，直到单独运行的盘子结束。
这是恢复限制，而不是公认的预算。 整个剪辑有意义，所以我不进行不符合预算的测试，我像这样运行它
按原样留出时间。 测试计算二进制调用的数量
如果您离开 PyTest 属性 `rife_calls` (`request.node.user_properties`)，则记录也将被写入。 测试它是一块还是自己
每次转动它时，此板的片段文件夹（`CUDA_LANE_PIECES`，目录的 `pieces/`）和板的标记（`CUDA_LANE_RUN`，COMMIT 和
SHA256 的 `prepared.json`，并在记录上写入开始和结束时间（`began`、`ended`）。 分成几块的测试
将一块放在该文件夹中，并仅读取相同标记的片段（“测试单独转动”）。
`verdict --chunks N` 经过 `prepare` 在所有 1..n 的共享中创建的环境，并且相同
他留下了一个测试，这是他在每次金钱测试中留下的东西，在相同的承诺和环境中通过，以及不断阅读的测试。
我留下了一块 pytest 属性 `joined_from`)，它是在所有碎片自己转动后开始的，然后留下。
仅当我在一次之外进行所有考试时才使用 `run.json`。 预算内有单独的金钱测试和货币测试数量。
单独写下石头候选人，仅由金钱测试（时间、通话次数）和剩余的测试中提到的而不转动。
测试发布的版本以 `--gpu-unmeasured` （“门”下方”）给出，这些测试由
`tests/release/test_cuda_lane.py` 查看。

<a name="혼자-도는-시험"></a>
### 单独测试

测试超过了预算的三分之一（180 秒，`ALONE_OVER`）。
(`--leave`)，测试单独运行(`--alone`) 如果代码片段中的测试超过180秒，被砸的名字和时间都是自己敲打的
作为候选（一行输出，`chunk-K-of-N.json`的`alone_candidates`，`run.json`集合）
没有人将他们的姓名和原因添加到下表中，然后留下下一个分享。

我现在单独运行的测试是十四个（`tests/video/test_rife_cuts.py`，由 GPU 通道上的主机 RTX 3060 测量）。 到二进制
当全套公共削减被填满时，它超过了预算，或者因为它在下巴下，所以每个剪辑变成了三块，每个剪辑都会进行一次测试。
然后阅读：

- 雕刻`test_a_piece_of_a_public_cut_is_filled_by_the_default_model_from_a_cell_the_filling_starts_again_at[<컷>-<k>of3]`：
  用二进制文件填充切割隔间的一部分，并将框架放置在此版本的“片段”文件夹中。
- IEUM `test_a_public_cut_joined_from_its_pieces_takes_as_many_poses_with_the_default_model_as_measured[<컷>]`：这次
  继续在板上的三块雕刻，并将整个测试视为相同的值（列数、姿势范围和 pip-jump 选择的空间）。 二进制
  别打给我电话

一块的边界是填充重新开始的空间。 落入帧时间或显示相同图片的两帧之间的空间
因为它是框架，前隔间（`held_fill.at_times`）没有要求，所以前框架（`before`）接收下一列。
和填满时一样。 所以整个作品与整个和字节相同（Apple GPU 的三个剪辑，从 Nvidia 到 Knight-Walk）。
好的）。 边界是否是这样的空间，雕刻测试和联合测试断言了，它运行得无与伦比。
`test_each_piece_of_a_public_cut_after_the_first_starts_at_a_cell_the_filling_starts_again_at` 在所有版本上都可以看到。
如果有人移动了边界，测试将失败。 Pip-Jump 有一个大的中间部分，因为在 10 到 62 罐之间没有这样的空间。

如果这个版本中没有一个部分，或者它是另一个版本的标记，那么联合测试将失败。 在车道上，所有三件都完成了。
自己运行联合测试后。 `verdict` 表明关节测试在碎片内循环，或者片段没有单独转动，或者
如果您在雕刻结束之前开始，您将失败。

| 测试 | 可汗 | 原因 | 极限 |
|---|---|---|---|
| 片 `[knight-walk-1of3]` `[knight-walk-2of3]` `[knight-walk-3of3]` | 0–19, 20–39, 40–64 整个 | 超出预算 649.2 秒（致电 464） | 每 540 秒 |
| 片 `[pip-run-1of3]` `[pip-run-2of3]` `[pip-run-3of3]` | 0–19, 20–39, 40–64 整个 | 超出预算 799.6 秒（致电 548） | 每 540 秒 |
| 件 `[pip-jump-1of3]` `[pip-jump-2of3]` `[pip-jump-3of3]` | 0–9, 10–61, 62–71 | 为 521.0 秒（调用 450），19 秒到预算 | 每 540 秒 |
| 接头 `[knight-walk]` `[pip-run]` `[pip-jump]` | 全部三块完成转弯后所有| | 540 秒 |
| `test_the_default_model_s_frame_dragged_off_still_feet_is_caught_wherever_rife_v4_6_s_was[knight-walk-ncnn]` | | 单独 171 秒 195 秒。 该代码段超过预算 | 540 秒 |
| `test_the_default_model_s_frame_dragged_off_still_feet_is_caught_wherever_rife_v4_6_s_was[pip-jump-ncnn]` | | 188 秒 | 540 秒 |

整个公共剪辑超出预算，每个二进制文件的准备时间约为 1.2 秒，过程的开始与框架的大小无关。
0.02 秒）因为一切被称为数百次。 将准备工作减少到一切（仅在二进制上）仍然是
这是一个未确定的事情。 限制是把时间花到最后，如果超过它，那就是失败。

引擎仅找到此运行的布局：外部没有 `SPRITE_GEN_*` 和 `CUDA_LANE_*`（仅执行的二进制、模型和设备）
数据目录（Windows 的 `LOCALAPPDATA` 和另一侧的 `XDG_DATA_HOME`）为空（每块更新一次），路径不是 rife-ncnn-vulkan。
由于临时目录、pip 缓存和 cuda 缓存也指向目录，因此执行只做一个目录。
如果删除整个目录，运行中写的所有内容都会被删除。

`run.json` 提交，GPU和驱动程序， `pip freeze`，进行了哪些测试（`gates`, `real_rife or torch_rife or rife_pinned`) 和
写下每件作品的时间。 GPU 通道的传递表明在该提交中，`verdict` 使用了 `run.json`，并且
将 `run.json` 提供给 `scripts/release_publish.py --gpu-lane`（“下方的门空间”）。 两条车道是同一条python和gpu车道开的吗
PyTorch 是 `pyproject.toml` 这一点是下限 `tests/release/test_cuda_lane.py` 我们走吧

<a name="무엇이-바뀌면-gpu-레인이-도나--표-하나"></a>
## 如果有什么变化，GPU 通道是 Donna — 一张桌子

`scripts/release_gates.py` 的 `GPU_LANE` 是表。 每一个变频或要求 RIFE 帧的封装模块
（模块导入`rife`、`rife_torch`、`rife_install`），这三个模块是从顶部导入的，用于每个封装模块
（Life 写入类似 `sprite_gen/video/frames.py` — `tests/release/test_release_gates.py` 将两个列表与其对齐），
Rife 的测试读取磁性文件（`tests/conftest.py`、`tests/picture_digest.py`、
`tests/video/*_inputs.py`, `tests/fixtures/rife-*`), 车道铺设和车削 (`pyproject.toml`, `scripts/cuda_lane.py`,
列出了 `scripts/release_gates.py`)。 测试文件被该标记触摸：在更改的测试文件更改之前或之后
如果你有`real_rife`、`torch_rife`、`rife_pinned`，你已经到达（改变也被触摸了）。

```bash
.venv/bin/python scripts/release_gates.py --since <이전 릴리즈 태그, 또는 GPU 레인이 마지막으로 통과한 커밋> [--to <커밋>]
```

命名触摸它的文件。 如果您不触摸它，则不必在版本中运行 GPU 通道，并且它不会在页面上运行。
写下来

<a name="통과는-트리-하나의-것이다"></a>
## 路过是一棵树

发布通过门，Linux 通道穿过标签树（定义），GPU 通道在那棵树中。
这意味着它通过或没有转动的原因写在页面上（下面的“门”）。 Lane 测量 Kermit 的树：公关头和它
如果合并的提交树是相同的（如果 PR 高于最新的 Main），那么在 PR 头的头上运行钱就是合并提交的接收 - 相同。
不要测量两次。 如果树是不同的，它是一个不同的度量，所以它在合并提交中再次运行。 以前的版本或父提交
不要将通道转移到另一棵树上。 包也属于那棵树：`SOURCE_SHA`的树不是标记树
目录不能在该版本中使用（5 次）。


<a name="한-묶음"></a>
## 一捆

1. **释放提交** — `CHANGELOG.md` 关系 `## Unreleased (vX.Y.Z)` 条款 `## vX.Y.Z - <제목>` 如
   要改变， `pyproject.toml` 关系 `version` 和 `SKILL.md` 关系 `version:` 设置为该版本
   （两者之间的匹配由 `tests/packaging/test_version_ssot.py` 强制）。
2. 由于 **PR `main` Merge** — `main` 是一个保护性分支，因此直接推送被拒绝。 将 PR 放在最新的 `main` 上（这就是为什么
   合并提交的树与PR Head相同），PR Head的SHA到Linux rain工作流（6个`suite`作业）
   使用 `-f artifact=true` 转动。 此执行的包成为标签的包（4）。

   ```bash
   gh workflow run linux-lane.yml --repo aldegad/sprite-gen-lane -f sha=<PR 머리 SHA> -f ref=<브랜치나 PR> -f artifact=true
   .venv/bin/python scripts/release_gates.py --since <이전 릴리즈 태그> --to <PR 머리 SHA>
   ```

   如果 `release_gates.py` 面对一个触摸 GPU 通道的文件，那么 `pack` 一台 `scripts/cuda_lane.py` 来自 GPU 主机
   `prepare`，转到`test`，`verdict`，接收`run.json`（“GPU 通道”）。 它不会在没有触摸任何东西的情况下转动。
3. ** 标记 push** — 提交时带有 `vX.Y.Z` 不带代码名前缀。

   ```bash
   git tag vX.Y.Z && git push origin vX.Y.Z
   ```

4. **获取包裹** — 从 2 次运行。 `package` 只有在同一运行的所有六个股份都过去之后，
   `scripts/linux_lane.sh --package` 在第二个未被触摸的克隆中构建轮子 SDist `SHA256SUMS`·
   我用 `SOURCE_SHA` （jan commit）编写您的文件。 工作流程将作为 `package-<SHA>` 输出保留 14 天。

   ```bash
   gh run download <실행 id> --repo aldegad/sprite-gen-lane -n package-<PR 머리 SHA> -D <빈 디렉터리>
   ```

   如果标记提交树与 PR 头的不同（如果 `main` 在一段时间内移动），则 2 的执行不是标记的：
   通过使用带有标记 SHA 的 `-f artifact=true` 反转工作流来接收包。
5. ** 页面 ** — 在标记的结帐处。

   ```bash
   .venv/bin/python scripts/release_publish.py --tag vX.Y.Z --prebuilt <받은 디렉터리> \
       [--gpu-lane <run.json> | --gpu-unmeasured "<돌지 않은 까닭>"]
   ```

   `SOURCE_SHA` 树是标签的树，只有当 `SHA256SUMS` 适合两个档案时才粘贴。 那个版本
   ChangeLog 子句用作主文本，Gates 列被添加（下图），名为 GIF 的子句作为资产添加到一起以创建释放。
   创建
6. ** 检查 `gh release view`** - 标记不是标签的末尾。 这必须成功完成发布。

   ```bash
   gh release view vX.Y.Z --repo aldegad/sprite-gen
   ```

<a name="gates-칸--무엇이-돌았고-무엇이-돌지-않았나"></a>
## 盖茨汗——什么正在流通，什么没有转动

`release_publish.py` 在更改日志子句之后 `### Gates` 附加一个空格（`scripts/release_gates.py` 关系 `record()`)。 每一扇门
一行。

- Linux Lane：用 `--prebuilt` 粘贴的包的执行是一个度量，树是标签的树。 `--prebuilt`
  如果它是在没有它的情况下构建的，则没有附加 Linux Lane 包。
- GPU 车道：四个之一。
  - `--gpu-lane <run.json>` 的执行在标签树中传递 - 提交和 GPU 传递。 运行是名称中的测试
    如果你已经离开了，写下几个已经被翻转的测试中，测试留下的测试没有与 `--gpu-unmeasured` 的原因一起运行。
    如果有手工过预算测试，预算中的钱数和金钱数量是分开写的，每次测试都通过了
    写出二进制调用的时间和次数以及 `--gpu-over-budget` 的原因。 无论哪种方式，除非有原因，否则脚本将停止。
  - 它没有转动，回到上一个版本（`--gpu-lane` 如果此标记和其他树木通过该通道，则触及 GPU 通道的文件为
    它没有改变——“没有运行”以及首先是什么措施。
  - 可以触摸的文件已更改，但不转 - `--gpu-unmeasured` 给出的原因是相同的，它是用它触摸的文件编写的
    （“不运行（<까닭>）”）。
  - `run.json` 没有理由，但没有理由 - 脚本停止并且不支付页面。

如果未通过 `run.json`，或者仅部分 RIFE 测试流通（除非 `gates` 是 `real_rife or torch_rife or rife_pinned`），则它通过。
不读就停下来。 没有门被悄悄地跳过：未转动的门没有转动，它仍然以某种原因留在页面上。 这个判断是
`tests/release/test_release_publish.py` 看到了。

<a name="이미-있는-릴리즈는-건드리지-않는다"></a>
## 不要触摸任何已经存在的版本

如果您使用已有页面的标记再次运行脚本，则 ** 不会创建任何内容，并且什么都不做 修复 **
通行证（`… already has a release page …; body and assets left untouched.`）。 再次失败的运行
这意味着即使在翻转后，已发布的页面也不会被覆盖，相反，** 包含已经发布的页面的文本和资源。
无法使用脚本 ** 修复它 - 如果需要修复某些内容，请直接使用 `gh release edit` / `gh release upload` 进行修复。

<a name="쇼케이스-gif-는-레포에-커밋된-것만-붙는다"></a>
## Showcase GIF 仅附加对 repo 的承诺

脚本作为资产附加的 GIF 仅是满足这两个条件的 **： **：

- 该版本的 changelog 子句命名为 `docs/assets/<이름>.gif`（该人的 `<이름>.gif` 也是
  如果文件在 `docs/assets/` 中，则将被视为相同），以及 ** 和 **
- 该文件已提交到 repo。

换句话说 **大门不允许在回购外制作的 GIF。** v2.5.4 不要将展示剪辑提交给回购
如果您仅将其作为发布资产上传，则在创建发布后将手动上传 GIF：

```bash
gh release upload vX.Y.Z <clip>.gif --repo aldegad/sprite-gen
```

要在文本中显示该剪辑，请发布下载 URL
嵌入 (`https://github.com/aldegad/sprite-gen/releases/download/vX.Y.Z/<clip>.gif`)，
披露后，检查 URL 是否为 200。相反，ChangeLog 子句 `docs/assets/…` 我命名了路径，但是
如果文件不在结帐中，而不是导出带有死图像的页面 **脚本停止。**

<a name="태그-없이-미리-돌려보기"></a>
## 无标签预览

`--dry-run` 推翻了相同的判断。 没有标记、版本或上传，仅获取标题、文本和附件列表。
当您阅读 `--checkout` 的 `CHANGELOG.md` 时，您可以在准备发布提交的分支中预先阅读文本。
有。 `--prebuilt` 如果你没有它运行它，它将在现场构建，所以在没有构建的机器中 `--skip-build`（GIF
只有列表仅附在判决中）。

<a name="스크립트가-멈추는-경우"></a>
## 如果脚本停止

所有这些都是失败的点，而不是“悄悄地奇怪的页面”。

- 与该标记对应的 `## vX.Y.Z` 子句不在 `CHANGELOG.md` 中（在其中创建子句列表）。
- 寺庙是空的。
- `docs/assets/…gif` 以寺庙名称不在结账时。
- `--prebuilt` 目录仅包含一轮、一台SDIST、`SHA256SUMS`、`SOURCE_SHA`等
  如果存档版本与标记不同，则`SOURCE_SHA`的树不是标记的树，或者`SHA256SUMS`是
  它与存档不匹配 - 防止其他提交的构建或旧档案与此 release 属性混合。
- 在现场构建时，构建目录不为空 - 出于同样的原因。
- 触摸 GPU 通道的文件发生了变化，`--gpu-lane` 已通过，没有 `--gpu-unmeasured` 或
  的理由 `--gpu-lane` 的 `run.json` 未通过，或者只有部分 rife 的测试正在流通（上面的“门”）
- `gh` 失败 要回答“释放 있다/없다”（无令牌，网络卡顿，5xx），** 不读为
  'None' ** - 停止 按原样.

<a name="release-not-found-는-레포-없음-이기도-하다"></a>
## `release not found` 也是"no repo"

`gh release view` 是一个没有** 的回购，甚至是未经许可。 如果你问repo **，答案与`release not found`相同，
“还没有释放”和“我写的repo的名字不对”是相同的句子。 script的默认`--repo`是
`aldegad/sprite-gen`，所以它通常不会达到这种模糊性，到到达的时候，生产的是大的
。 手动给`--repo`时要小心 - 错字读作“尚未发布”。 `gh`的
粒子也受到限制，不是脚本可以修复的东西。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
- `scripts/linux_lane.sh` — 每个测试，但在共享中，以及发布版本，由
  [aldegad/sprite-gen-lane](https://github.com/aldegad/sprite-gen-lane) 的工作流 GitHub 托管的跑步者
- `scripts/cuda_lane.py` — GPU 通道：Rife 的测试（Vulkan 上的二进制，Cuda 上的火炬后端），在
  上 维护者的 NVIDIA 主机
- `scripts/release_gates.py` — 文件到达 GPU 通道和发布页面
