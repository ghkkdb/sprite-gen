<a name="loop-repair--rife-in-betweens-for-jump-frames-the-jolt-index-one-cycle-per-set"></a>
# 循环修复与质量检查

> 本页说明 RIFE 的部署、补帧、循环接缝、抖动评分和多方向步态对齐。也涵盖同一画面的重复显示、帧率调整与重绘接缝。参见 [文档索引](README.md)。

模型生成的步行动画即使每张静帧看起来正常，也可能在连续播放时抖动。例如，偶尔有一帧把头发或配饰画到了偏离轨迹的位置。`video-loop` 与 `video-set` 使用同一套基于光流的插值方法来修复这类问题。

不要与 [frame-interpolation.md](frame-interpolation.md) 混淆 *GENERATIVE*
由图像模型绘制，Rife 因涂抹更改而退休，因为它涂抹了
*APPEARANCE*) 或 [seamless-video-loop.md](seamless-video-loop.md)（RIFE 桥接环境
夹子的接缝）。 在这里，Rife 只在 *SAME* 行走、
的两个邻居之间形成一个帧，外观不会改变，只有运动会发生——这种情况是光流的情况。

<a name="1-rife--what-runs-where-and-what-it-costs"></a>
## 1. Rife — 运行什么、在哪里以及花费了多少

### What

[RIFE-NCNN-VULKAN](https://github.com/TNTwise/rife-ncnn-vulkan)，NTNWISE的分叉，发布
**20250112**，型号**`rife-v4.25`** 4.25，在发布压缩包内发货），没有
测试时间增强。 引擎将二进制文件作为外部工具调用，如 `ffmpeg` 和 `img2webp`；
没有在包中供应任何东西。 每张图像进入左上角的二进制填充，到
一个 128 的倍数，返回的帧被切割成对的大小 (`rife.MODELS`)：
实用 rife pads 4.25 到 128 比例为 1，二进制仅将其焊接到 64 本身，这需要更少的
帧上测量的切割之一（[WHERM](#which-model--measured-2026-11-01)）。

`rife-v4.6`，3.14.0 和之前的型号，在同一个邮编中发货，运行在它的名称：
`SPRITE_GEN_RIFE_MODEL_NAME=rife-v4.6`， 或 `SPRITE_GEN_RIFE_MODEL` 命名 `rife-v4.6` 目录。 它
在运行时运行：每个调用都要求二进制的增强、空间和时间（`-x -z`；[which
设置](#which-setting--measured-2026-10-15)，每个图像都按原样递交，其帧是
3.14.0的到字节（此版本的二进制文件与 `-x -z` 制造 20221029的三个公开剪辑的框架
`tests/fixtures/rife-cuts`，每一帧）。 `SPRITE_GEN_RIFE_TTA` 命名它的另一个增强 - `-x`,
`-z`，两者都为空，其他任何东西都被拒绝。 `rife-v4.25` 运行时：TNTWISE 的自述
标记 `-x` 和 `-z` rife-v4.25，没有被测量的，所以命名是
拒绝，而不是运行。 引擎不运行的模型名称，一个不命名为其包含
的模型目录（二进制文件从目录的名称中读取模型的版本）以及不同意
的名称和目录。

| 释放拉链， [tntwise 20250112](https://github.com/TNTwise/rife-ncnn-vulkan/releases/tag/20250112) | 尺寸 | SHA-256（2026-11-01测量） |
|---|---|---|
| `macos.zip` | 830.6 MB | `543bf845a6160d8ad29a10c2b7a0713e78781dc2505c62185f7d14c3265bb4c0` |
| `ubuntu.zip` | 825.9 MB | `a4166da15a9839350a3695c35d9e19288c5c48c0fc9afc5aacb766d3d7f8ab62` |
| `windows.zip` | 826.9 MB | `42ed35e115b026f222386648920218cb8a9c7ae1e23698a7363bdd2e1455aba3` |

| 模型文件（测量 2026-11-01） | macOS，Ubuntu | 窗口（其 `flownet.param` CRLF 线路结束） |
|---|---|---|
| `rife-v4.25/flownet.param` | `6ba231fb00e4ae82b120f938d9b2df91db32fbf322bd110f29450efaf61848d6` | `99d0f49866ff06f170c08e570e3e1b67b89019e3d11a87c8f0e7908fa50ab4c1` |
| `rife-v4.25/flownet.bin` | `10de487a095e61cb2971c39e3b5e17005a70fba6201c77fb96e063f4423b583f` | 相同的 |
| `rife-v4.6/flownet.param` | `724569596bcd1e7b9fa50455c604777ebed99746d2ef40aa86e31b5725f1053c` | `28df14d57a225725ee5386f52eba422488450d37c9f40800ed4f62e8ba846692` |
| `rife-v4.6/flownet.bin` | `f334ed2260149ce0188a6dcf049844e8b0cdd912e01cbcfb63553157d2508958` | 相同的|

`rife-v4.6`在macOS和ubuntu上的两个文件是 20221029，相同的字节。 该版本的其他 40 个
型号（`rife` 到 `rife-v4.26-large`）没有保留。

<a name="the-torch-backend-sprite_gen_rife_backendtorch"></a>
#### 火炬后端：`SPRITE_GEN_RIFE_BACKEND=torch`

二进制是默认值。 `SPRITE_GEN_RIFE_BACKEND=torch` 在 PyTorch 中运行相同的模型，而不是
(`sprite_gen/video/rife_torch.py`)，对于二进制无法运行的 GPU：rife-ncnn-vulkan 需要 Vulkan，
和单独提供计算的 GPU（没有 Vulkan 驱动程序的 CUDA）没有。 它是一样的流行：

- 网络是模型的 IFNet (Practical-rife `IFNet_HDv3`)，用其参数
  重新编写，用于 `rife-v4.25` 一个编码器运行的编码器 每个图像和五个块在 16 到 1 的比例，每张图像
  用零填充到 128 的倍数，因为引擎递给二进制它； 对于 `rife-v4.6` 四个块，
  填充为 32 作为二进制填充它；
- 其权重从上面的二进制文件自己的模型文件中读出，与那些 SHA-256 的第一个
  （二进制的 float16 权重随着二进制扩展它们而加宽，没有其他下载）。 对于 `rife-v4.25`
  ，它们是实用的 `flownet.pkl`（SHA-256
  `6615790efd627772917205db291f51cd392528a157ecbb2ecaeec3bff8eb6de2`） 4.25 ZIP 2024-09-19)
  切割成浮点数16； 在 CPU 上，网络从这些权重中制作出实用的框架，用于
  字节的字节（针对其未经供应商的 `train_log/IFNet_HDv3.py` 测量）；
- `rife-v4.25` 每帧运行一次，没有增强功能，并且被拒绝的增强功能被拒绝； 对于
  `rife-v4.6` 执行二进制的一个调用对 `-x -z` 的作用：该对改变了它的八种方式
  并按时间双向运行 在网络的四个
  级别中的每个级别中，流量都转回并平均，这些帧在二进制四舍五入时平均和舍入； `SPRITE_GEN_RIFE_TTA` 的意思相同；
- 一帧是相同的两个运行（颜色，覆盖）和一个读取相同的十六遍（第 4 节），
  引擎的一部分由相同的代码完成 （`rife.frame_runs`，`rife.pass_runs`）。

没有保留 pkl 的镜像：后端从 GitHub 中读取发布的 zip 模型，因此
它不需要 Practical-Rife 的 Google 驱动器中的文件，以及 PKL 的 SHA-256（以及 `NOTICE`）表示
发布的权重。

| 变量 | 值 | 默认 |
|---|---|---|
| `SPRITE_GEN_RIFE_BACKEND` | `ncnn`（二进制），`torch` | `ncnn` |
| `SPRITE_GEN_RIFE_DEVICE` | `cuda`， `cpu`（火炬后端设备） | `cuda` |
| `SPRITE_GEN_RIFE_MODEL_NAME` | `rife-v4.25`, `rife-v4.6` | `rife-v4.25` |
| `SPRITE_GEN_RIFE_MODEL` | 一个模型目录，命名为它的模型 | 在二进制文件旁边命名的模型（`ncnn`）； 安装根 (`torch`) |
| `SPRITE_GEN_RIFE_TTA` | `-x`、`-z` 或空（`rife-v4.6`；`rife-v4.25` 仅为空） | 无 `rife-v4.25`、`-x -z` 用于 `rife-v4.6`，两个后端 |
| `SPRITE_GEN_RIFE_EXECUTOR` | `module:attr`，主机发送到其他地方的GPU（火炬后端；下）| 未设置：在此过程中 |

没有什么可以回落。 在火炬选择的情况下，引擎既不寻找二进制也不运行它。 一个设备是
没有为您选择也不交易：`cuda`，PyTorch 发现没有 CUDA 被拒绝，命名
为什么（仅为 CPU 构建的 PyTorch，或没有找到 GPU 的 CUDA），并且不在 CPU 上运行。
苹果的 GPU (`mps`) 被拒绝：没有发布通道测量它，而在 Mac 上，二进制文件已经运行
GPU。 PyTorch 未安装，或未安装模型，未安装 Rife （“没有 rife”
下面）； 名为错误的后端或设备，其文件不是固定的模型或设备
当网络放置或在帧运行时失败（内存、驱动程序或 CUDA 的内存不足
用 Pytorch 自己的话来说，失败）是一种失败的普遍现象。

在 CUDA 上，每一帧都以 cuDNN 确定性运行，其基准关闭和 IEEE 中的卷积
float32（`torch.backends.cudnn.conv.fp32_precision = "ieee"`：PyTorch默认打开TF32），所以
同一帧两次在一个 GPU、驱动程序和 PyTorch 上是相同的字节。 在CPU上是相同的字节
无论线程数如何。 PyTorch 不会在 GPU 或版本中承诺相同的字节，因此
创建了一个帧（后端，它运行的模型和它加载的字节，它的网络代码，pytorch，在 GPU 上，
驱动程序、CUDA、CUDNN 以及它们在 CPU 上的指令集上读回的那些设置）是 Rife 的
标识，并且永远不会为另一个保留帧（第 4 节， `--between-cache`）。
引擎的报表名称是什么构成了他们的帧：`interpolator.kind` 是 `rife-ncnn-vulkan` 或
`rife-torch`， `interpolator.model` 模型，重叠的包装计算二进制的调用 (`binary_calls`) 或火炬后端的
runs (`runs`).

<a name="a-gpu-elsewhere-sprite_gen_rife_executor"></a>
#### a gpu 其他位置：`SPRITE_GEN_RIFE_EXECUTOR`

没有 GPU（比如说作业容器）的主机可以在
拥有的机器上制作火炬后端的框架。 发动机对携带它们的东西一无所知。 主机将其自己的函数命名为
`SPRITE_GEN_RIFE_EXECUTOR=module:attr`，从请求的字节到其答案，该函数
到达 `sprite_gen.video.rife_torch.serve` GPU的机器：同样的精灵代，与PyTorch
和那里安装的型号（`sprite-gen rife install --backend torch`）。 主持人也不需要。
它设置了 `SPRITE_GEN_RIFE_BACKEND=torch` 和 NO `SPRITE_GEN_RIFE_DEVICE`：该设备是
执行者的，这里的命名也被拒绝了。 执行器也是用二进制的
backend.

|请求的|运行的执行器| |
|---|---|---|
| A RIFE（探针） | 无：执行者说它是什么，加载后端（冷启动） | 1 |
| A 帧 | 2（颜色和覆盖率） | 1 |
| A 读取（重叠包装） | 2，以及 16 次传球中的 32 次运行，减少到他们不同意 | 的距离 1 |

帧不批量：一次修理和判断一帧。 `video-loop` 在
最多 53 次调用：探头、三个流量修复、九个缓和帧和重叠的
包裹的 40 帧。 `video-cycle-align` 对它发出的每一帧和探测器进行一次调用。

A RIFE 询问执行者它是什么，因为它是制造出来的，并为其生命提供了答案。
答案是 Torch 后端的身份（上图：模型字节、网络代码、PyTorch、CUDA 上的
、其驱动程序、CUDA、CUDNN 和 确定性设置），与协议。
的身份，`--between-cache` 键的帧（第 4 节），是那个答案，
执行者的名字和这个主机自己的部分。 每一帧和读取都带有所持有的身份。 一个不再是它的
执行器（另一个GPU、驱动程序或图像）什么都不做，而Rife失败，
命名有什么不同（`gpu: Tesla T4 -> NVIDIA L4`）。 来自另一个身份的答案没有交给
。 因此，一个 rife 从来没有交待两个 GPU 的帧，它从缓存中获取的帧是
它会使。 下一个循环或对齐产生新的 rife，它再次询问并键入其帧
重新。 一幅图像、GPU 和驱动程序的容器是一种执行者：它们的主机的 CPU 和名称为 NO
身份的一部分，因此缓存目录服务于它们中的每一个。

主持人有四件事：

- 为执行者命名一种 GPU 类型，没有可回头的列表。 请求另一种类型的 GPU
  takes 失败了。
- 在两侧运行相同的sprite-gen电机。 请求通过SHA-256命名此主机的`rife.py`，并且
  其他代码的执行者在进行 RIFE 时被拒绝。
- 在两侧运行一个模型。 执行器运行模型自己的环境名称
  （`SPRITE_GEN_RIFE_MODEL_NAME`，其他`rife-v4.25`），与此主机的另一个回答是
  被拒绝时被拒绝。
- 在循环或对齐运行时不要重新部署执行程序：运行失败，原因。

发送的发送，一个不读的答案（不是格式，损坏或缩短
方式，或者不是框架的大小），或者执行者自己的故障（它的模型未安装，它的 GPU 输出
用它的话来说，记忆）是一种失败的普遍现象。 没有再问任何东西，这里或上面没有任何东西运行
另一个设备在它的位置。

一个请求和一个答案是每个压缩numpy 存档（`np.savez_compressed`，用
`allow_pickle=False`读取）。 其`header`是JSON：`protocol`（1）和`code`（`rife.py` SHA-256），
`probe`，或 `expect`、`t`、`modes` 和 `read`。 它的图像是 rife 的输入，因为 `rife.inputs`
使它：两个帧的颜色 (h × w × 3) 和覆盖率 (h × w) uint8。 答案
包含身份，以及制作的颜色和覆盖率 (uint8)，对于阅读，分歧
(float32)； 或错误（`protocol`、`code`、`identity` 或 `failed` 及其名称）。 存档中的每个
成员都是读取完整的，因此在读取数组之前对其CRC-32进行检查：在路上损坏的答案
未读取，并且没有其他像素。 报告执行者的名称：
`interpolator` 读取 `kind` `rife-torch`、`executor` 和执行者的 `device`和`gpu`；
重叠包裹计数 `runs` 和 `executor_calls`。

### Install — `sprite-gen rife install`

```bash
sprite-gen rife install            # once per machine
```

它下载了这个平台的zip（macOS，Universal；Linux和Windows，x86-64），在解压任何东西之前检查
SHA-256，并只保留引擎运行的内容 -
二进制，`rife-v4.25/`，`rife-v4.6/`，`LICENSE`和`README.md`（以及Windows上的DLL），约45 MB
830 MB zip（拉链中的每个型号都转换了叉子转换的型号；20221029 为 430 MB）。 登陆用户数据目录：

| | 安装根 |
|---|---|
| 任何平台，当设置 | `$SPRITE_GEN_DATA_DIR/rife` |
| macOS，Linux | `$XDG_DATA_HOME/sprite-gen/rife`, else `~/.local/share/sprite-gen/rife` |
| Windows | `%LOCALAPPDATA%\sprite-gen\rife` |

解压到暂存目录并将其重命名到位，因此中断安装
在发动机外观上没有留下任何半书写的东西。 将相同的 zip 的完成安装仅保留
（`--force` 再次解包）。 它以检查帧结束：通过安装的二进制文件在两个
光盘之间的一帧中，因此在安装时发现有文件但没有vulkan驱动的linux机器
（`--no-check` 跳过它）。 `--zip FILE` 从一个
下载的zip安装（在映像构建中的代理后面），以同样的方式检查； `--dir DIR` 在其他地方安装
并打印发动机所需的 `SPRITE_GEN_RIFE=…` 线路。 其他平台（ARM 上的 Linux
）没有发布版本：从存储库构建它并设置 `SPRITE_GEN_RIFE`。
后端的安装检查两个模型的文件，一旦
解压，就不会在它们不同的地方安装任何内容。 检查帧运行模型 引擎运行
（`SPRITE_GEN_RIFE_MODEL_NAME`，ELSE `rife-v4.25`），报表命名它（`model`）。 将安装
20221029 的位置； 引擎查找 20250112 的目录。

引擎查找二进制文件，按顺序：`SPRITE_GEN_RIFE`（二进制路径），然后
`rife-ncnn-vulkan` on `PATH`， 然后在上面安装根。 该模型是二进制文件旁边的 `SPRITE_GEN_RIFE_MODEL` 或
命名的模型目录（默认为 `rife-v4.25/`）。 nihui的20221029二进制`PATH`
没有`rife-v4.25/`，所以直到上面的安装运行才安装，或者 `SPRITE_GEN_RIFE`
将此命名为 1，或 `SPRITE_GEN_RIFE_MODEL_NAME=rife-v4.6` 为其所拥有的模型命名。 当较早的位置有另一个 rife 时，安装说明发动机运行的是哪一个
。 用于火炬后端的

：

```bash
pip install "sprite-gen[torch]"           # PyTorch 2.13 or later
sprite-gen rife install --backend torch    # the model, and a check frame through PyTorch
```

`--backend torch`（默认位置为 `SPRITE_GEN_RIFE_BACKEND=torch`）安装相同的 zip 并使
通过 PyTorch 打开的检查框 `SPRITE_GEN_RIFE_DEVICE` （姓名 `cpu` 对于没有构建的图像
GPU）。 它只读取模型，因此二进制文件不运行（ARM）的Linux机器不会被拒绝。 那个
后端从`SPRITE_GEN_RIFE_MODEL`读取模型，否则将命名的安装根目录命名
模型（默认为 `rife-v4.25/`）
在 `PATH` 上的二进制文件旁边。 PyPi的Linux之轮PyTorch是它的CUDA构建（527 MB，它的CUDA）
图书馆）； 在 CPU 上运行后端的主机仅安装 PyTorch 的 CPU 构建（192 MB）：
`pip install torch==2.13.0 --index-url https://download.pytorch.org/whl/cpu`.

<a name="without-rife"></a>
### 没有普遍

Rife 仅在要制作框架时才位于，因此光滑的步行永远不需要它。 当一是
在这三个地方没有发现，没有什么会失败的，默认情况下没有任何失败 - 一个步行
在 Rife 存在之前切割仍然削减 - 没有任何内容是不言而喻的：

| 其中 | 默认没有 rife | 请求的名称 |
|---|---|---|
| `video-loop` 跳跃修复（第 2 节） | `--repair auto`：跳跃按成像拍摄，并拍摄 Ghost 让位于它旁边的干净框架（它自己的 `warning:` 线）。 剩余跳跃时，`jump_repair` 读取 `why`、`rife`（未找到）、`install` 和 `unmade`（帧、 流搜索停止的组的邻居和`off`），Stderr上的一根`video-loop: warning:`线表示跳帧没有修复。 `applied` 仅在没有被替换的地方为假。 对于接缝桥，包裹按成像方式切割：`jump_repair` 读取 `why`、`rife`、`install` 和 `unmade` （它停止的运行的 `frames`、`anchors` 和 `line`）。 一条 `video-loop: warning:` 线表示包裹周围没有制作任何框架，并命名为 `sprite-gen rife install`。 | `--repair on`：安装线路失败 |
| `video-set` 循环对齐（第 4 节） | `--align-cycles auto`：跳过状态，每个循环保持自己的长度； `cycle_align.<state>` 阅读 `applied: false` 以 `why`, `rife`, `install`; 设置报告将其列在 `warnings`; 一 `video-set: warning:` 线 | `video-cycle-align`：安装线路失败 |

with `SPRITE_GEN_RIFE_BACKEND=torch`，pytorch未安装或没有后端的模型是rife
没有以同样的方式安装：记录的`rife`名称 缺失和 `install` 给出了 Torch
后端的线路 (`pip install "sprite-gen[torch]" && sprite-gen rife install --backend torch`)；
二进制文件不在其位置运行。

找到然后失败的 rife（例如无法到达 vulkan 的二进制）是每个
模式中的错误：安装在那里并损坏，警告将隐藏。 一个跳转门通过一个回路
，它的修复无法运行（第3节）将循环读取为拍摄，它的故障表明
修复没有运行。

RIFE 读取三个颜色通道，没有 Alpha。 因此，一个帧被插值为两个
图像——它的颜色和作为灰色图像的覆盖范围——并将
(`sprite_gen/video/rife.py`) 放在一起。 低于2/255的覆盖范围，因此在身体周围没有发明
的微弱光环。

两个图像是两个流的流，图片很难跟随 - 两条腿
互相传递 - 他们不同意：覆盖物说主体在哪里运行
携带什么 躺在身体周围。 直到 2.24 颜色被预先乘以黑色，因此
的分歧以黑色涂抹的方式出现在两腿之间。 彩色图像现在持有
身体周围的身体颜色（`rife.bleed`）：来自0.8的身体高度百分比的颜色
在其坚实的边缘——经过一个绘制的轮廓——在透明区域上方推出，粗到
好。 然后，分歧读作身体的填充物。 框架有覆盖的地方，它的颜色是
它自己的，包括轮廓，它取自它出来时的颜色运行（没有划分
覆盖率）。 一个四肢流淌的肢体根本无法跟随，仍然是苍白柔软的，从不黑色；
两幅画的距离太远而无法流动——腿越过很长的路，就像一个夹子
画成二人之间的图纸之间 - 腿作为一种填充形状的填充物
在它们之间或它们周围概述。 `rife.smear` 测量所有三个，并且设置对齐
更近的源框架，使制造的框架熔化（第 4 节）。

<a name="runs-started-together"></a>
### 一起跑步

`rife-ncnn-vulkan` 是每次运行一次调用的外部二进制文件。 一个制作的框架是两次运行（它的颜色和它的颜色
覆盖率），读取是 2 + 32 运行。 在 GPU 上，进程启动占大部分运行的大部分：在 Apple 上
M4 Max A 运行在 640 x 896 左右 0.3 s 启动二进制文件，同时在二进制的每个进一步帧中
文件夹模式成本约为 0.03 S，在 Apple M1 Max 上测量 0.33 128 x 128 和 0.37 s
at 640 x 896.

`rife.Binary` 现在开始运行一个帧或一个读取请求 `rife.RUNS_AT_ONCE = 2` 一次
(`rife.runs`, `rife.runs_at_once`），由进程可能使用的CPU封顶。 每次运行都使用自己的临时
文件夹，并执行其单独运行时执行的确切命令，因此其输出字节不变。 两个是
盖，因为两个运行覆盖了单帧； 开始更多只会更快地启动读取的通行证，并且在
无 GPU 机器（Mesa 的 LLVMipe 软件 Vulkan）上，每次运行都已经占用了所有核心。

不使用二进制的文件夹模式。 它将文件夹中的每个图像与下一个图像配对，并将它们的
分数沿文件夹均匀地隔开，因此第一个之后的任何一对都不会将请求的分数发送到
的最后一位，并且它们之间的对也被生成。 每次切割的 rife 运行次数不变，加载一次并在此过程中运行的
火炬后端（`SPRITE_GEN_RIFE_BACKEND=torch`)，加载一次并在过程中运行，保持不变。

`tests/video/test_rife_runs_at_once.py` 用两个运行的帧 `Rife` 进行检查
是字节 for byte 帧 `rife.between` 在 `t = 0.25` 和
`0.6`。 在 Apple M1 Max 上，Wall 花费的 233 帧（466 次运行）的公众 `knight-walk`
切割速度从 210 秒下降到 121 S。

<a name="layers-left-out"></a>
### 层遗漏

A Vulkan 加载器将机器上安装的每个隐式层加载到它启动的每个 Vulkan 过程中：覆盖（重影，蒸汽覆盖），捕获钩子 （OBS 的 Vulkan 捕捉钩）和着色器记录器（Steam 的化石）。 没有一个是 rife 框架的一部分，但它们的成本是每次运行都支付的，因为 `rife-ncnn-vulkan` 每次运行都会启动一个新进程。 在带有 NVIDIA GeForce RTX 3060 的 Windows 桌面上（驱动程序 617.14、Vulkan 装载机 1.4.341、高架流程、这四层注册），一台以 640 x 896 运行 （同样在 128 x 128）采取了 2.35 S：0.013 S 进程启动，0.24 S Vulkan 实例，关于 0.87 S 器件、型号和管道（在 1.15 上写入的帧；计算 1、4 和 16 帧的文件夹运行中的每帧 0.024 的大小）和 1.2 从写入到退出的帧。 仅设置 reshade 的 disable 变量将运行与相同的 GPU 线和帧 SHA256 放到 1.16 中； 只省略 OBS 的钩子没有改变任何可衡量的东西。

`rife.binary_env()` 为每次 `rife-ncnn-vulkan` 运行构建环境（所有运行都经过 `rife._call`）。 现在：

- 设置 `VK_LOADER_LAYERS_DISABLE=~implicit~` 和 `VK_LOADER_LAYERS_ALLOW=*device_select*,*optimus*,*switchable_graphics*`，因此加载器在保留 GPU 选择层的同时保留了隐式层（Mesa 的设备选择，Nvidia 的 Optimus， AMD 的可切换图形；`rife.GPU_CHOOSING_LAYERS`）在同一 GPU 上；
- 在 Windows 上，读取（不修改）的 `SOFTWARE\Khronos\Vulkan\ImplicitLayers` 下的隐式层为机器和用户（`rife.registered_implicit_layers`），设置每个非 GPU 选择层的 `disable_environment` 仅在子环境中的变量（`rife.implicit_layers_left_out`，`rife.layers_left_out`），保持调用者已经设置的任何值（大约每次运行0.8 ms）。

需要 Windows 步骤，因为 Windows 加载器会忽略 `VK_LOADER_LAYERS_*` 在提升的进程中（管理员 shell 或 SSH 会话），而每个加载程序版本都读取层的 `disable_environment` 每个过程中的变量。 驱动程序注册的层（`VK_LAYER_NV_optimus`, `VK_LAYER_NV_present`) 不在该键下并留在。 1.3.234 (1.3.262 对于允许列表）忽略 `VK_LOADER_LAYERS_*` 像以前一样运行； 在 macOS 上，二进制文件直接链接 moltenvk 与没有加载器。 呼叫者设置 `VK_LOADER_LAYERS_DISABLE` 本身保留其选择（空值保留每个层），并且没有设置层自己的变量； 没有其他选项可以关闭它。 在其第一帧或读取中， `rife.Binary` 打印一个 STDERR 行，命名由它们自己的变量遗漏的层（加上任何不可读的清单），而在没有设置时没有任何内容。

在该桌面上，加载器日志从 `VK_LAYER_NV_optimus`、`VK_LAYER_NV_present`、`VK_LAYER_OBS_HOOK` 和 `VK_LAYER_reshade` 到仅两个 NVIDIA 层次。 在640 x 896的负载下，在640 x 896下的6个交替运行中，在所有12个运行中，具有相同GPU线和帧SHA256的2.47 S 的中值时间下降到1.31 S。 在公共 `knight-walk` 上从 24 到 60 fps（232 帧，464 次运行，一次两次），每帧的 rife 帧制作墙时间从 3.33 下降到 2.03 S（减少约 39%）。 在 Apple M1 Max 上，切割不变（178.9 S 之前，181.5 S 后；104.2 S 和 105.7 S 帧制作）。 `tests/video/test_rife_loader_layers.py` 在 `t = 0.25` 和 `0.6` 中检查环境、清单读取、STDERR 线以及与真实的二进制、字节对字节对字节的相同帧。

每次运行仍会重新启动二进制文件（关于 0.24 s vulkan 实例和 0.87 s 设备、模型和管道，针对大约 0.024 每帧计算）； 只有持久的进程会删除它，而这种变化不会这样做。

<a name="where--measured-2026-10-03"></a>
### 其中 — 测量 2026-10-03

一对：一对一对：两帧单人行走 二分开（545 x 544，预乘），框架
作为他们之间的真相。 包括每个 rife 呼叫、挂钟、过程启动的时间。

| 其中 | 每次调用 | 时间 | 平均 ABS 误差与真实中帧 |
|---|---|---|---|
| 本地MAC，M4 MAX | Apple GPU 通过MoltenVK（`-g`自动） | 0.33–0.41 S | 3.32（两侧帧：7.77） |
| 本地 mac, m4 max | ncnn CPU 路径 (`-g -1`) | 0.28–0.39 s | **39.3 — 输出错误** |
| 模态，Linux，默认预留（AS `run_job`） | Mesa LLVMPipe 软件 Vulkan (`-g` 自动) | 2.8–3.0 6.9 S) | 3.32 |
| 模态，Linux， `cpu=2` | llvmpipe | 1.6–3.0 两次运行（首次 4.3–7.4 S) | 3.32 |
| 模态、Linux、`cpu=8` | LLVMPIPE | 2.7 6.6 S) | 3.32 |
| 模态, linux, `cpu=2` | NCNN CPU 路径 (`-g -1`) | 0.72–0.85 s | **39.3 — 输出错误** |
| 模态，T4 GPU | — | NOT 运行：工作区没有 GPU 功能的支付方式 | — |

Read:

- **LLVMPipe 提供与 Apple 相同的框架 GPU**，到第三个小数的误差。 它是 Linux 上的 CPU 路由
  Linux 上的 CPU 路由。 二进制自己的CPU路径（`-g -1`) 两者都快速和错误
  具有此模型的平台； 发动机永远不会通过它。
- 新鲜容器中的第一个调用编译 llvmpipe 的着色器（4-7 秒）； 稍后在
  中调用相同的容器没有。
- 更多内核几乎没有帮助（8 个内核：2.7 s 对 2.8–3.0 s），所以默认的保留是
  尺寸合适。

<a name="which-setting--measured-2026-10-15"></a>
### 设置 — 测量 2026-10-15

可选择的内容（阅读 2026-10-15）：

| 源 | 最新 | 提供什么 |
|---|---|---|
| [nihui/rife-ncnn-vulkan](https://github.com/nihui/rife-ncnn-vulkan/releases) | 发布 20221029, 3.14.0 在 | 型号之前，高达 `rife-v4.6`； `-x`，空间测试时间增强（该对在其八次翻转和转置时运行，结果平均）； `-z`，时间（该对也按时间双向运行）； `-u`，4K 帧的模式 |
| [TNTwise/rife-ncnn-vulkan](https://github.com/TNTwise/rife-ncnn-vulkan/releases)（A叉） | 发布 20250112（830 MB） zip），自2026-11-01以来，| 上一增加`rife-v4.25`、`rife-v4.25-lite`和`rife-v4.26`（和 `-v4.25-heavy`，`-v4.26-large`，实用性不列出）； 其自述标记为`-x`和`-z`“已弃用-v4.25” |
| [hzwer/Practical-RIFE](https://github.com/hzwer/Practical-RIFE)（权重） | 4.26 (2024-09-21) 和 4.25.lite (2024-10-20)； | 没有模型“建议对大多数场景默认选择4.25” |

然后选择`rife-v4.6`如何运行：**`rife-v4.6`与`-x -z`**：该对作为其八个运行
翻转和转置以及时间上的两种方式，结果是平均的，因此从 A 到 B 的帧是
一是从B到A。 直到 `rife-v4.25` 测量实际切割时才使用叉子的模型
（[ 哪个型号](#which-model--measured-2026-11-01)）。

每个设置对 `tests/video/test_rife.py` 的合成对的构成：每一个设置
引擎自己的 `rife.between`，由 命名 `SPRITE_GEN_RIFE_TTA`，以自己的措施阅读
（`rife.smear`，`rife.ghost`，`interpolation_quality.faults`），在 Radeon Pro 570（苹果 M4 MAX）上
在三个百分点内给出相同的值）：

| `rife-v4.6` 带| 腿交叉（`_walker` 20/−20 和−5/5，T 0.5）：大纲丢失 A→B，B→A； Ghost | 一小步（10/−10 和 4/−4，T 0.5）：轮廓丢失，更糟糕的方式 | 双腿相互行走 (`_legs`)：在 T 0.25 / 0.5 / 0.75 |
|---|---|---|---|
| 无 | 29 %, 24 %; 0.0096 A→B (A 鬼) | 3.6 % | −1.0 / −2.0 / −0.9 % |
| `-x` | 28 %, 25 %; 无 | **5.3 %**（超过 5% 条） | −2.6 / −2.3 / +1.4 % |
| `-z` | 29 %，双向相同； 0.021 (A Ghost) | 4.0 % | −1.4 / −2.6 / +0.4 % |
| **`-x -z`** | **26 %，双向相同； 非E** | **1.7 %** | +1.3 / −2.2 / +2.1 % |

只有 `-x -z` 两条腿之间的框架，两条路交叉，没有幽灵
，它失去了短步轮廓中的最小值：单独的 `-x` 不是对称的，失去了 5.3 %
短步轮廓的一个方式，超过 5% bar，而 `-z` 仅在腿
交叉的地方留下了一条幽灵带。 其中双腿交叉 (t 0.5) 无添加暗。 两侧，翻转保持近腿的
轮廓在远处的整个轮廓 - 每个邻居在另一个地方绘制的一条线，而不是黑色填充
2.24 左侧（身体的 6% 在 t 0.5 处，`test_real_rife_between_crossing_legs_adds_no_black`）。

每帧的时间（包括两个通话、挂钟、进程启动；CPU 秒数，所有内核，
），在这些对的步行者上 — 腿交叉和短步，t 0.5 — 绘制
280 × 520，在 960 × 960 帧上绘制 520 × 900（720p 夹子的大小 帧）：

| `rife-v4.6`带| MAC M4 Max, GPU, 280 × 520 / 960 × 960 | 模态 `cpu=2` (`run_job`), 280 × 520 | 模态 `cpu=2`, 960 × 960 | 模态默认请求 (`run_align`), 960 × 960 |
|---|---|---|---|---|
| 无 | 0.64 / 1.06 S | 2.2–3.7 S (8–24 CPU) | 4.3–6.2 S (32–46) | 4.6–4.8 S (33–35) |
| `-x` | 0.70 / 1.29 s | 7.1–15.8 s (59–184) | 22.7–31.4 s (296–436) | 26.3–26.5 s (327–328) |
| `-z` | 0.65 / 1.08 s | 2.7–5.4 s (17–47) | 7.3–10.3 s (76–111) | 8.0–8.5 s (80–84) |
| **`-x -z`** | **0.76 / 1.59 s** | **11.7–29.8 s (120–366)** | **44.0–60.5 s (596–874)** | **49.2–50.6 s (635–650)** |

Mac 的 GPU 增强功能在
960 × 960 处增加了 280 × 520 和半秒的每帧的十分之一秒：过程开始是大部分的呼叫。 在 Modal 的 CPU 上，它是普通调用的
CPU 的 15 到 19 倍。 每个模态范围是两次运行，主机不同：相同的 280 × 520 帧采用 11.7 S 和
29.8 S。 llvmpipe 像以前一样给mac的帧（0.006到
0.76 255 A 字节，每个设置； 大纲读数在两个百分点内）。 容器中的第一个
帧需要更长的时间（LLVMPipe 编译其着色器）。 在 600 S
(`rife.CALL_TIMEOUT_SECONDS`) 中停止一个呼叫，并报告为失败的 RIFE。

<a name="which-model--measured-2026-11-01"></a>
### 哪个型号 — 测量 2026-11-01

选择：**`rife-v4.25`，填充到 128，没有 增强型**，通过TNTWISE的20250112二进制，
模型实用型“默认情况下大多数场景”推荐。 它是在五个环形切割填充的
24 → 60 fps by `held_fill.upsample`（第 7 节），每个读出的姿势都读取
(`held_fill.reading`)： 三个用粗线绘制的公共切割，保留为 `tests/fixtures/rife-cuts`
(`tests/video/test_rife_cuts.py`)，两个用细线绘制，它们是私有的，在
之外测量。 对公众三，通过一个苹果M4 Max GPU上的二进制文件，并通过
实用化的4.25在PyTorch中自己的代码（在同一个GPU上发布的float32权重，在同一个gpu上）
to 128:

| 切割（帧填充，24 → 60 fps） | `rife-v4.6`，`-x -z`： 姿势，拍摄帧 | `rife-v4.25`，二进制：姿势，采取 | `rife-v4.25`，PyTorch：姿势，采取 |
|---|---|---|---|
| 骑士步行（26 帧，65 个单元） | 42, 17 | **40**, 15 | 41, 16 |
| PIP 的运行（26 帧，65 个单元） | 40, 20 | **39**, 19 | 39, 19 |
| PIP的跳跃（29帧，72个单元） | 67, 52 | **67**, 53 | 67, 53 |

- ** 二进制和 pytorch 在 pip 的运行和 pip 的跳转上采用相同的帧**。 在骑士步行
  pytorch 再需要一个，单元格 6 在 t 0.2，一个帧上的一个帧（下方，“已知的限制”）。 测试持有
  二进制数：骑士的行走至少 40 次，Pip 的跑步和跳跃范围在 39 和 67 之一内，以及 Pip 的
  跳转非常帧 PyTorch 拿了。
- **padded to 128，不是 64.** 二进制键盘 `rife-v4.25` 本身只有 64 个； 递给Pip的跳跃，从48帧中花费了
  64个姿势。 由发动机填充到 128，因为实用性很高的 1 级垫圈，它需要 67
  来自 53, Pytorch's。 `rife-v4.6` 像以前一样递交每张图像，其帧不变。
- **the feet hold.** 一对种植的双脚静止，它们之间的框架被拖动
  2 px 和 2 px 在脚带上，并由 `held_fill.still_kept` 的窗口读取：在
  Knight's Walk（88 帧）和 Pip 的跳跃（91）中，每一个窗口捕获的窗口 `rife-v4.6` 他们
  捕获 `rife-v4.25`（Knight's Walk 43 侧向和 77 向上，Pip's Jump 86 和 42，两种型号都一样）；
  PIP 的跑动没有静止的脚要拖动。
- **`rife-v4.6` 是 3.14.0 到 byte.** 用 `-x -z` 制作的二进制文件 20221029 在所有三个
  切割，每个单元； 无保留单元的切割不分裂和字节是相同的字节，无论哪个型号命名为
  (`test_a_cut_with_no_held_cell_runs_no_rife_and_is_the_same_bytes_whichever_model`).

时间：使用 `rife-v4.25` 的 Apple GPU 上的二进制切割需要 5 到 7 分钟的二进制文件（300 到 400） s of rife,
225 到 275 帧尝试）。 在 `tests/video/test_rife.py` 的合成对上，腿穿过
(`_legs`)，`rife-v4.25` 增加了 +0.4 的暗度， +0.4 和 +1.8 % 在 T 0.25、0.5 和 0.75 时，针对
`rife-v4.6` 的 +1.3, −2.2 和 +2.1 %: 在 3% 下限的情况下，尽管腿交叉 (T 0.5)
它在 `rife-v4.6` 添加 NONE 的地方增加了一点。

<a name="known-limits"></a>
#### 已知限制

- **骑士的步行比与 `rife-v4.6`** （40 对 42）。 2、34和36单元格，
  哪 `rife-v4.6` 填满，被拒绝 `rife-v4.25` 由二进制和实用性的 PyTorch
  同样。 单元格 6，在 t 0.4 询问，被二进制拒绝：它的帧在 t 0.25 到 0.55 的大纲和
  幽灵读数（带有联系人或 双肢）和它的帧在 t 0.2，它没有故障拒绝，因为
  取消了它的时间，它的幽灵带在最糟糕的窗口中读取了 0.00602 `align.RETIME_WINDOW_MAX`
  (0.006)。 Practical-Rife 自己的 PyTorch 在酒吧下阅读并拿走了它； 火炬后端在
  二进制的 float16 权重上，也读取 0.00602。 一条粗线位于酒吧上，以一种方式或其他
  与构成框架的权重和算术进行：一个摆动的阈值，留给下一个
  调谐法官的计划。
- 小合成精灵 `rife-v4.25` 有时使固定单元之间的帧再次显示邻居的
  图片； 它被拒绝（`held`），在另一个时间尝试，细胞保持成膜，使用
  警告（`tests/video/test_play.py` 的一次回归冲击力，
  `tests/video/test_ghost_given_way.py`).
- 的应用程序行走，其中尾部摆动（`tests/video/test_loop_overlap.py` 的第三个） walker), `rife-v4.25` 的
  框架重量 0.7 保持手完整但在腿上淡化尾巴，没有读数拒绝
  （部分） 2、“A部分撕裂”）.
- `rife-v4.25` 不需要增强，因此A 到B 的帧不是从B 到A 的帧。

### Decision

**rife 在引擎运行的地方运行。** 在作为 Apple GPU 的 Mac 上. 在应用程序中，它是
模态作业容器本身，通过 llvmpipe 在 CPU 上 — 否 GPU 功能和无第二服务：

```
apt_install("libvulkan1", "mesa-vulkan-drivers")    # the Vulkan loader + llvmpipe
curl -fsSL -o /tmp/rife.zip https://github.com/TNTwise/rife-ncnn-vulkan/releases/download/20250112/ubuntu.zip
echo 'a4166da15a9839350a3695c35d9e19288c5c48c0fc9afc5aacb766d3d7f8ab62  /tmp/rife.zip' | sha256sum -c -
unzip -q /tmp/rife.zip 'ubuntu/rife-ncnn-vulkan' 'ubuntu/rife-v4.25/*' 'ubuntu/rife-v4.6/*' 'ubuntu/LICENSE' -d /opt/rife
chmod +x /opt/rife/ubuntu/rife-ncnn-vulkan && ln -s /opt/rife/ubuntu/rife-ncnn-vulkan /usr/local/bin/
```

`sprite-gen rife install`（包后，作为图像的用户）做同样的下载，
散列和解包，检查模型的文件，以及 添加检查框；CI以这种方式安装rife，
830 MB下载，45 MB保存

以下成本是`rife-v4.6`的测量 2026-10-03 和 2026-10-15. `rife-v4.25` 在没有
增强的情况下运行，每个图像填充到 128； 当它成为默认值时（
更改未进行付费运行），它没有计时模式。 在 Apple M4 Max GPU 上，大约需要 1.4 一个框架，在公共剪辑
上运行了一帧（两次以 640 × 896 运行，包括过程开始）。

模式成本（从 modal.com/pricing 上读取的价格在 2026-10-03 上：CPU $0.0000131 每个内核每个
秒，内存 $0.00000222 每 GiB 每秒），`rife-v4.6` 带增强功能（“哪个设置”）：一台 280 × 520 的
修复帧为 12 到 30 秒和 120 到 370 CPU 秒，五分之一美分到一半
美分； 一个循环最多可以产生三个，因此最多大约一分半钟的一个容器——在两个
美分之下。 对齐集合的周期（第 4 节）会产生更多的帧，并且更大：44 到 61 秒和 600 到 870
CPU 秒 960 × 960 帧，大约 1 美分，所以 需要 20 帧的视图需要 15 到 20
分钟。 在 CPU 上对齐的部署为该作业命名更轻的增强功能：
`SPRITE_GEN_RIFE_TTA=`（无）为 4 到 6 秒 960 × 960 帧， `-z` 7 到 10 秒。 在 Mac 上，无论哪种方式，它都在
下两秒钟。 这就是第 4 节保留落在源帧上的每一帧的原因。

**The Torch 后端是二进制无法使用的 GPU； 二进制文件保持默认值。** 提供的
仅用于计算的 GPU 无法运行二进制文件，并且那里的火炬后端运行相同的模型（对于
`rife-v4.6` 相同的增强）。 在其他地方，它为同一模型添加了数百兆字节的 PyTorch：在 Mac 上，二进制
已经在 GPU 上运行。 在 CPU 主机上，Torch 后端比 LLVMPIPE 上的二进制文件（下面的
表）快，但它的帧不是二进制的字节； 一个想要它的部署命名它，而
默认不会移动。 用`rife-v4.6`、2026-10-21、`rife-v4.25`、2026-11-01、选秀
再次运行的合成步行者测量 相同规则的十个候选者：

- **同样的判决。** 七对 `tests/fixtures/rife-walkers` 为 `rife-v4.6` （干净
  步骤，丢失腿交叉的轮廓，鬼带，撕裂的部分，交叉淡入淡出）获取
  相同的故障和从苹果GPU上的二进制看，二进制 llvmpipe 和
  上的火炬后端，每个 cpu 的读数至少为十分之一（十个候选对，另外两个满足
  规则并且没有添加，并且 next50 被排除在
  llvmpipe 上的 8% 时被撕裂）； 再次为 `rife-v4.6` 运行，选秀权给出了相同的七个。 与 `rife-v4.25` 十个
  符合规则，并记录了六个：NEAR25、FAR50、MID50、CROSS50、BNEAR50 和 BFAR33（NEAR50、
  FAR25 和 SWAP50 MET 规则并未添加；Near50 和 Far25 是
  的 near25 和 far50 对，另一个 t 具有相同的判决）。 BFAR50 不符合它：它对 llvmpipe 的判决不同，其中
  二进制文件读取其边界上的交叉淡入淡出（0.01645 针对 0.015）和
  CPU 没有（0.01198），故障相同，并且其最小边距有0.097的界限； 在
  Apple GPU 上，二进制文件读取它（0.0113）。 使用 `rife-v4.25` 没有候选读取交叉淡入淡出的
  的界限，因此没有 `rife-v4.25` 对检查外观； `rife-v4.6` 的 BFAR50 仍然如此。 测试
  保持它：火炬后端判断 `rife-v4.6` 的七个二进制文件，来自二进制记录的
  `rife-v4.6` 帧 一台没有二进制的机器，同时运行二进制和火炬后端
  判断每个模型的对，列在 `tests/fixtures/rife-walkers/walkers.json` 下 `alike`
  （`rife-v4.6`，按名称运行，在其七个；`rife-v4.25` 上的六个）。
- **frames 接近两个 gpu.** 对抗 Apple GPU 上的二进制帧，火炬后端的
  位于 0.005 到 0.052 平均相隔 255，最多 11 个（盒子中的预乘 RGBA 是
  封面），以及二进制的自己的帧 llvmpipe 0.007 到 0.25 和最多 76 分：更接近
  的 7 对，第七对更接近 7%。
- **TIME**（A 960 × 960 车架绘制 512 × 768，双腿交叉和短步，t
  0.5，经过暖通电话）：

| | `-x -z` 帧 | 普通帧 | 读取 （`-x -z` 帧和十六遍） |
|---|---|---|---|
| 二进制，Apple M4 Max GPU | 1.27 至 1.37 S | 0.77 至 0.82 S | 12.6 to 13.2 S |
| 火炬后端，苹果 M4 Max CPU（12 线程） | 3.3 to 3.6 S | 0.38 to 0.40 S | 8.8 to 9.0 S |
| 二进制 `cpu=2`（LLVMPIPE），每次一次冷呼 | 127.7 to 131.5 S | 9.3 to 9.5 s | 不运行 |
| 火炬后端， 相同的模态容器，2个线程| 22.6到28.5 S | 1.5 1.7 S | 45.1 to 46.1 S |
| 火炬后端，模态 NVIDIA T4 (CUDA)，在其工艺 | 1.36 到 1.41 S | 0.32 to 0.36 S | 3.9 to 4.1 S |
| t4 上的火炬后端，从 `cpu=2` 主机不带 pytorch （`SPRITE_GEN_RIFE_EXECUTOR`，每个模态调用） | 1.49 to 1.52 S | 0.46 to 0.49 S | 4.0 to 4.1 S |

X86 CPU上的火炬后端帧不是 与 Apple CPU 上的字节相同（其撕裂的读数是），CPU 的指令集在其身份中保持分开的
。 PyTorch 按主机的
内核而不是容器的份额来调整线程的大小（上面的容器 saw 18）：一个容器在 t4 上命名其共享
(`OMP_NUM_THREADS`).

（驱动程序） 610.57.04，PyTorch 2.13.0 for CUDA 13.0，CUDNN 9.20，2026-10-22）
通过执行器，来自另一个相同图像的容器，是在 T4 自己的
过程中制作的字节：两个步行者的框架、普通帧和阅读中的分歧。 执行器将 0.1 添加到
0.2 S 到一个帧，一个读取需要的时间与探针，一个 T4 容器的冷启动，
采用 8.4 s。 对于在 GPU 通道中的 CUDA 上运行的 Torch 测试，在维护者的 Nvidia 主机上运行，
版本的更改达到了 RIFE (docs/release.md)。

### Licences

| 零件 | 许可证 | 源（读取 2026-10-03；TNTWISE 和 4.25 阅读 2026-11-01) |
|---|---|---|
| rife-ncnn-vulkan, tntwise 的分叉（代码，版本） 20250112 二进制，它转换的模型） | MIT，© 2020 Nihui（分叉保留Nihui的许可证） | `LICENSE` 在 github.com/TNTwise/rife-ncnn-vulkan 和每个版本中 |
| rife-ncnn-vulkan（代码，发布） 二进制文件），最高可达 3.14.0 | MIT，© 2020 Nihui | `LICENSE` |
| RIFE（网络） | MIT | github.com/hzwer/ECCV2022-RIFE； 作者补充说，他们“尊重其他开发人员的商业行为” |
| rife v4.x 权重（实用性）， 4.25 和 4.6 其中 | MIT — “这些链接的内容与该项目的 MIT 许可证相同。” | github.com/hzwer/Practical-RIFE（README，bbfd2ea读取） |
| NCNN | BSD 3 语句 | github.com/Tencent/ncnn |

| Sprite-Gen 的火炬后端 (`sprite_gen/video/rife_torch.py`) | MIT 在 `NOTICE` 中的通知： IFNet 由实用的 `IFNet_HDv3.py` 和 `warplayer.py` 再次编写，© 2021 Hzwer； RIFE-NCNN-VULKAN的`RIFE::process_v4`的增强，©2020 Nihui | 实用型f6b5132 (2022-09-26) 对于 4.6，其 4.25 型号 ZIP (2024-09-19, `train_log/IFNet_HDv3.py`) 4.25; RIFE-NCNN-VULKAN 20221029 |
| PYTORCH（`torch` 额外） | BSD 3 语句 | github.com/pytorch/pytorch |

Sprite-Gen 船舶 二进制文件、权重或PyTorch：它的火炬后端是从
的MIT源代码中重新编写的代码，它们在`NOTICE`中的通知，并从发布的zip中读取权重
型号。 将发布压缩到映像的部署会随附 `LICENSE`。

<a name="2-jump-frames--video-loop---repair-auto"></a>
## 2. 跳帧 — `video-loop --repair auto`

步行或跑步循环（`--state walk|run`) 被读取，在它被剪切和锚定后，它将播放：
循环，最后一帧后面是第一帧，在身体的联合盒子上循环
（条带细胞自己的作物）。 离开循环流的框架-一行中的一两幅图纸
，按方向和速度，而不是
([The Flow Reading](#the-flow-reading--a-frame-off-the-walks-way-not-a-large-step)
) — 取出并在两侧帧之间的帧之间再次进行。 一个零件保持它的方式
和冲刺 - 一条与循环相差的尾巴，在包裹处冲上去 -
两侧的框架然后在将其扩展的时候再次进行，并仅在其余部分播放 的身体
保持自己的节拍（[The Easyed retime](#the-eased-retime--a-part-that-rushes-on-its-way)
下方； 一次整个画面，所以腿占据了部分给定的时间，
和每个步行者都测量了循环保持流量修复）。 在此之前，一个切割两步
长，其包裹在自己的节拍上打开，将框架在
剪辑的帧分开一个周期和它自己的（[ 重叠的
wrap](#the-overlapped-wrap--a-part-on-its-own-beat-that-no-cut-of-two-steps-closes)）。 在步行的包裹处读取的手或脚的大小的一部分在部分本身上被读取：发动机读取并命名弹出并将环记录为再次拍摄，并且切割保持原样（[The Part） POP](#the-part-pop-a-hand-or-a-foot-that-jumps-at-the-wrap))。 任何其他状态的循环都不会被读取； 在它的包裹跳跃的地方，再次制作圆形的框架（[the seam bridge](#the-seam-bridge-a-loop-that-is-not-a-walk-whose-wrap-jumps)）。

| 规则 | 值 | 为什么 |
|---|---|---|
| a frame off flow | an `off` 至少**3.0** (`FLOW_LIMIT`)：该地区的许多通常的步伐在其邻居 | 之间脱离了普通步行读取最多的 1.65，一部分将身体高度的 5% 与其相邻 摇摆 2.8 至 4.1（下） |
| 取出 | 连续一组一两张图纸（`FLOW_SPAN`），最差的第一个（`repair.flow_targets`， 下面的“哪些帧”）； 两张或三张图上的每帧都显示 | 绘图脱离流程，而不是仅因为邻居是 |
| 补帧来源 | 取该组两侧的帧，即前后两个姿势各自的第一帧（`neighbours`） | 只读取视频原始帧 |
| 当每个制作帧都站在 | 两者之间的每个绘图时：t = （它的第一帧 - 之前的帧）/（之前的帧 - 之前的帧），按播放顺序计数（`repair.between_time`） - 一帧的一半，三分之一和三分之二的连续两组，以及对两张的绘图的一半 邻居显示它之前的两个帧，在 | 之后两个帧显示循环保持其长度和每一帧的时间； 绘制的每帧上都显示了一张图纸，因此固定在两个支架上的环 |
| | 一对图怎么称呼； 仅当其制造的帧没有任何内插故障（下） | 一个被拒绝的组保留它将拍摄的每一帧时，该组才被采用，如拍摄的那样； 其他帧保留视频自己的 |
| 调用数量 | 最多 **3 次**（`MAX_REPAIRS`），包括失败的分组。优先处理最差分组，如果剩余次数不足以处理该组，就结束当前阶段（`left`） | 需要更多调用通常表示循环整体不稳 |
| 绝不 | 由已经制造或拒绝的框架制成，给定或拒绝 | 两个制作的框架并排制作并融化腿部； 一个被拒绝组旁边的帧只读了因为它会，中间的帧会向它平滑|

不提供每一帧（半帧的偏移）：它软化的帧
很好，并且被判定为“未纠正”（2026-10-03）。

**A拍摄的鬼是同一阶段的目标，首先.**在一个方向拍摄的步行是
以切割形式交付 — 它永远不会满足循环对齐，这需要一个干净的框架在鬼魂旁边
（第 4 节）——因此剪辑本身就给了它拍摄的幽灵。 幽灵屏幕将切割读取为
拍摄的，修复前（`ghost_screen` 中）； 每帧它命名的是其
的一轮（`why: "ghost"`），按帧顺序，在跳转之前读取：

| 帧中的一个拍摄的幽灵 | 在那里 | `taken` |
|---|---|---|
| 两个帧 RIFE的帧中途无故障（包括`ghost`，如上）| RIFE 帧 | `"rife"` |
| Rife的框架有故障，旁边的框架也是拍摄的鬼，或者没有安装Rife | 干净的框架 旁边： 一个之后，其他的一个（`interpolation_quality.clean_beside`，对齐的一次对齐的鬼魂） | `{"source": k}` |
| 旁边的两个相框都被拍了 | 没什么：鬼被保留，命名，方向是要再次拍摄 | `null` |

幽灵回合在三个通话预算之外，即流量组的。 给定的单元格在
`replaced` 中，就像为流制作的框架一样，因此规则“从不在帧中或在帧旁边
made"也围绕着它，然后在ghosts离开时在循环上读取流.一个单元格在它旁边的
帧是连续显示两次的帧-一行无一的步骤和两个步骤 — 并且
JOLT 索引（第 3 节）测量它在播放时测量它；GIF 和 WebP 将其作为
延迟的两倍的一帧，并在相同的单元格中检查一帧。 门将其读取为拍摄的
（下）。 屏幕不读的循环（绘制部分覆盖，`reads: false`）没有幽灵圆。

该报告的 `jump_repair` 承载 `reading` (`flow`)、`limit`、`span` 和 `max_frames`； `facing`,
记录了 `video-loop-compare` 的跳跃防护装置，它读取尺寸（下图；修复读数为
的流量）； `hold` 和 `drawings`，
幽灵离开时循环的流读数； `replaced`（循环帧索引、鬼和流轮等）、`refused`（组中的
被拒绝）、`attempts`（流轮的） 呼叫）、`unfixed` 和 `left`； 以及每轮的
`why`（`ghost` 或 `flow`）和 `outcome`。 一轮流将其组作为 `flow_targets` 命名的组 -
`frames`, `drawings`, `neighbours`, `t`, `off`, `turn`, `into`, `out`, `window`, `move` and `off_after`
（在中间的直线读数）和 `made` `frames`、`t`、
`original`和`proposal`测量 `ghost`，以及提案的`crossfade`），
`faults`和`look`。 本轮自有 `faults` 和 `look` 是其图纸，其 `outcome`
`accepted` 或 `rejected`。 一个幽灵弹携带其目标，`original`和`proposal`，`faults`，
`look`、`neighbours`、`taken`和`outcome`（Rife帧中的`accepted`， `given-way` 用于框架
旁边，`kept`）和 `no_proposal` 没有制作帧的地方（“它旁边是一个拍摄的幽灵
，“无插值器”）； 其`original.ghost`是屏幕的读数。 该报告及其摘要还带有 `ghost_given_way`（`frame`、`ghost`、
`taken`）和 `ghost_kept`（`frame`，`ghost`），条带元数据在不为
空的地方携带：`cycle/`是什么 `video-cycle-align` 读作 `cycle.source/`，它的屏幕不再
看到一个鬼魂，所以条带在切割的帧中说出了切割让位的内容。 一个
`warning:`线分别命名：“切口的第10帧带有一个部分覆盖的带……一个拍摄的幽灵；
让位于第9帧之间的Rife的帧和 11、“给定方式在它旁边的第 11 帧，连续显示两次
”，或“保持……再次拍摄这个方向”。 给定的单元格是为源投影和恢复而制作的跳跃修复
的单元，它永远不会恢复它（[The Ghost
守卫](loop-comparison.md#the-ghost-guard))。 `--repair off` 没有提供任何方法：切割的幽灵是
以拍摄方式交付的，命名（第 4 节）。

下 `--repair auto` （默认）或 `on`, 跳跃修复取出一组一两张躺着的图纸 3.0 或更多邻居之间的线路（`repair.FLOW_LIMIT`) 并让 Rife 再次制作它们。 一个组，其制作的帧有故障，并保持其帧的拍摄 `refused`。 当它播放的循环仍在或超出限制时读取被拒绝组的图纸时，该绘图在 `jump_repair.unfixed` 也： `frames`, `off`, `turn`, `into`, `out`, `window` （在播放循环中阅读）和 `refused`。 每幅画 `unfixed` 打印警告行 `video-loop: warning: frame <frame> of the loop lies <off>x its window's usual step off the walk's flow after the jump repair: the group that would bring it back was refused (<faults>), so it plays as filmed — a jump played as filmed; --unfixed refuse refuses such a loop (docs/loop-repair.md section 2)`。 旗 `--unfixed warn|refuse` （默认 `warn`) 可以拒绝这样的循环 `video-loop: loop frames left off the flow — ` 紧随其后的是那些词，剪辑和 `; the motion does not play smoothly — regenerate the clip`。 那个 `--unfixed` 标志是呼叫者选择，并没有被提升 `--seam-max`。 旗帜还覆盖了记录的循环 `retake` 原因 `part-pop`: 下 `refuse`，循环失败，随便 `--repair` 说（[部分流行音乐](#the-part-pop-a-hand-or-a-foot-that-jumps-at-the-wrap)).

每组后重新读取流，在循环的联合盒上拍摄； 一个被拒绝的组是
在那次运行中再也没有尝试过，也没有任何东西是由它制成的，或者在它旁边。 圆形 last/first
邻接规则和通话预算在整个包装中保持。 共享的 `interpolation_quality` 策略
与循环对齐使用的方式相同：`dark_excess > 0.001`，或 `outline_loss` 和
`outline_shift` 都在 0.05 上（由黑线丢失的轮廓，比邻居的
边沿排名更轻，在概述的邻居之间阅读；在相邻之间； 无线涂漆，
`outline_loss`，第4节，拒绝提议，一个建议的提案是自己的
覆盖范围（`ghost`） 在 0.003 上，读取循环的 Ghost 屏幕读取它的位置，第 4 节）。 空的
提案也被拒绝。 一架有过错的框架拒绝了整个组。 将
交叉在其轮廓内（`crossfade` over 0.015，第4节）中交叉淡化所有
的图纸的建议，并命名为： Round 的 `look` 是这样说的，`warning:` 线命名了这些帧。
一个被拒绝的组将其帧保留为拍摄，而不是邻居的复制品。

`jump_repair` 还记录`off_max_before`（拍摄时的切割流读数）/
`off_max_after` 播放），为什么它停止（`stopped`：“无帧流”，
剩余的帧 `unfixed`，使用的呼叫或没有插值器），以及哪个插值器
提案。 拒绝不是整体质量失败
或成功：原始绘图更改和正常步态运动可以保留。
制作帧时 — rife 用于跳跃或拍摄的幽灵 — 缝门测量
渲染单元 (`seam_measurement: rendered-cells`)，因为源帧不再说明什么
播放。 将位于其旁边帧的单元读取为拍摄（`seam_as_filmed`，
帧的帧）。 大门询问切割是否关闭，连续两次显示的帧是
的一步，以及幽灵所在的两个步骤：在包裹处 - 一个幽灵在切割的第一帧给出
到它的 其次，或最后一步——两个的步骤读作不
关闭的切割（一个普通的步长读它的平均步数的步长，被拒绝），并且
的步骤没有任何一个 关闭任何切割。 在源帧上，单元是
拍摄的帧； 在渲染的单元格上，切割带的单元格与拍摄时的框架形成。 一个循环
只为其旁边的帧提供幽灵的方式，在其源帧上被选通，如拍摄的那样。
`--anchor body` 以同样的方式读取其 `seam_ratio_after_anchor`。
源帧拒绝包裹，身体锚移动单元格（`wrap_dx_px` 不是 0），
没有制作帧，门读取再次播放的单元格。 修理成帧的地方，门
单独读取包裹，但在这里切割传递它们（`seam_measurement: rendered-cells`) 当
环绕和最大的循环步骤，每个针对平均步，都在 `--seam-max`
内（默认 2.0）； 否则拒绝是源帧自己的。 见
[LOOP 评论 ](loop-review.md#the-body-anchor-and-the-seam-gate)。

要将活动结果与最终候选结果进行比较，请使用
[`video-loop-compare`](loop-comparison.md)； 单独的接缝通行证不是改进。
A 替换从其源帧恢复的电池与其周围的
大小读数（`repair.jump_scores`，整个盒子的覆盖范围和头发
的覆盖范围的变化 身后，用`facing`录制的：带来
的恢复不是一个改进（[The Jump） 守卫](loop-comparison.md#the-jump-guard))。

rife 仅在要制作框架时位于。 一个带跳跃且没有 rife 的循环被切割为
，并在 `--repair auto` 下发出警告，并在 `--repair on` 下失败（第 1 节，“没有 rife”）；
在 `--repair on` 下的两个干净帧之间拍摄的幽灵也是如此。 在 `--repair auto` 下每个
拍摄的幽灵随后让位于它旁边的干净框架（`no_proposal: "no interpolator"`），
只剩下一个跳跃（`unmade`： `frames`、`neighbours`和`off`组的搜索停止在
设置`why`， `rife` 和 `install`。
`--repair off` 在拍摄时切割环路并记录 `jump_repair: {"applied": false, "why": "--repair off"}`。 另一个状态的循环读取了它的包装（接缝桥，下面）； 未触摸一次播放的剪辑 (`"why": "not a gait state (...)"`)。

直到流读数选择帧，大小读数做了：覆盖范围的变化，
整个盒子或身体后面的头发，至少是 1.4 乘以循环的 Median 将
改造成其后的框架，在其邻居之间。 在2026-10-03中检查了
（实验文件夹中的`retime.py`是参考），引擎在每次尝试时都替换了与实验相同的框架 — Lite Side E1
[0, 16, 8]（分数 1.75 → 1.42），Lite 后斜 NE2 [13, 0]（1.60 → 1.43），Pro 侧面 E1
[3, 15, 19]，专业后对角NE2 [9], 精简版 S2 [0, 11, 14]，没有什么平滑的
精简版 E2。 关于 0.7 S 更换了 Mac 的 GPU 上的帧。
的流读数尚未读取这些镜头。

<a name="the-flow-reading--a-frame-off-the-walks-way-not-a-large-step"></a>
### 流读 — 走路的框架，不大步

上面的跳跃分数会计算一步的变化。 步行自己的步数因非常不同的
数量而变化 - 一条腿在一帧中移动很远，一只种植的脚根本没有 - 所以在普通的
上行走 大小读取名称快速摆动 下面的合成行走，五到十八个
环的步骤，没有一个部分，与零件的移动方式相映成趣，没有比秋千更大的
。 `repair.flow_scores`和`repair.flow_targets`按方向
和速度读取相同的循环，`--repair auto`取出帧`flow_targets`名称 （上）。

**What is read.** 每帧都是循环路径的一个点：它的覆盖范围和它的阴影（Luma
时间覆盖） 盒子，平均到一个网格的三分之一的模糊大小，
模糊了体高的 3% (`FLOW_BLUR`) 的 sigma — 一个形状移动了一个普通的台阶
与它所在的位置重叠，因此一步是沿着路径的短移动，而不是跳到不相关的
图片的跳转。 盒子在九个窗口中读取，每个窗口的一半宽度和一半的高度，在
四分之一的步幅（`FLOW_GRID` 4）中，因此一条尾巴、一只手或一只脚在至少一个窗口中是完整的。

| 每帧 t, 每窗口 | 什么 |
|---|---|
| 关闭路径 | \|X(t+1) − 2 x(t) + x(t−1)\| / 2：框架与两个邻居之间的直线相距多远——第二个差异，即视频中的姿势的加速，以及相邻之间的直接误差将造成 有|
| 通常步骤| 窗口的中值步长，不小于窗口上的中间步长，不小于窗口中的中值（窗口少 移动不读其噪声）|
| `off` | 在通常的步骤中关闭路径； 一帧的`off`是它最差的窗口的|
| `turn` | 在那里，进入框架的步进和走出的步骤之间的余弦值：低于0的部分回到它的方式（1个步骤仍然是） |
| `into`, `out` |在那里，步入框架和走出它的步伐，在窗口的常用步骤中：一个比另一个大得多的斜坡 |

一次是方向和速度：|OUT − IN|² = |IN|² + |OUT|² − 2 |IN| |OUT| cos θ。
一个在前进的方式上移动的部分，无论是慢还是快，都保持小； 回头的一种，或
摇摇欲坠，使它变大。 一个减速到停止并向后摆动的部分（在秋千结束时的一条腿）
在小台阶上转回，并保持小。

**on 其图纸。** 两或三的剪辑显示两帧或三帧的每幅图
（`sprite_gen/video/held.py`；第 4 节，“举行图纸——再次拍摄”）：一步一步，然后在每幅图纸上一步一步——在
中的一个低谷，逐帧阅读，中位数 落在两种类型之间的步骤。 路径是
读取图纸上的代替（`flow_drawings`）：保持为 `held.measure`，在路径上读取自己的
步骤作为环，一个帧 在其边界下的框架中的步骤重复了
绘图，并且显示绘图的每个框架都读取了绘图的值。 每帧绘制的一个循环是
绘制一个框架。 一个唯一的大步是进出几步的循环可以读取
以保持在 `held.measure` 的范围内——它的普通步骤重复，它跳转图纸； 在这些图纸上
它的跳跃将被读作普通的步数，而重新绘制的图纸将代表
五次运行。 它的运行不是它的保留，因此仅在四次运行中至少有三个
(`HELD_RUNS`) 显示它们的绘图时，仅在四次运行中至少有三个显示它们的绘图，或多或少的框架（滑动）； 否则循环是
读取绘图 A 帧。 一个保持循环的运行是它的结构。

**哪些框架。** `flow_targets` 在或超过最糟糕的抽签 `FLOW_LIMIT` (3.0) 首先。 一种
组是一排（`FLOW_SPAN`）中的一两幅图纸，可以将其放置在其旁边； 它的中间是
的直线从组之前的绘图到绘图之后，每个绘图都在
自己的时间（上面的时间规则）。 其中，在其中一幅图中，每幅画从一块
到下限后的一组，其中的一幅是每幅绘制
的最远移动的一组。 （`move`：在该组的图纸中，
在最糟糕的窗口中移动它，在该窗口的通常步骤中）。 这些是流失的图纸；
旁边的图纸只是因为邻居这样做而被删除，而在
之间的绘图几乎没有移动。 领带的结果是较小的结果，然后是较少的图纸。 路径
然后用中间读数和读取下一个最差的图纸。 一个组从不接受或制作
，一个组之前绘制一个组（两个制作的框架并排是相互制作的），或者
一个显示帧 `fixed` 的名称（ 维修通过了已经制造的框架，或者
拒绝）。 不超过两个的图纸限制为 `unfixed`。

| OFF FLOW | 组采取 | NOT |
|---|---|---|
| 一帧flang | 那个帧（两帧上显示它） | 两帧：中间几乎不移动第二个帧 |
| 一行两帧串联 | 两个 | 对边的帧： in-between 可以通过平滑对边的边缘来使读数低于极限，并使该对站立 - 它的移动距离是对的 |
| 一个包裹在一个包裹上不关闭 | 包裹的一侧的框架 | 两帧，将按键扩展到 帧之间移动三分之二的距离 |
| 两帧在它们之间进行一帧抛掷 | 每个自己的组，其中 第一次制作后的框架之间的读数低于限制（合成步行者上的身体高度的 8%） | 飞得更远（12 %），最多两张图纸都没有拉直，而其他的则是：周围的框架： 它们是 `unfixed`，保存并命名为 |

直线是 Rife 所做的帧的替身：它说要取出哪些帧，
不是制作的框架的外观。

每个组按播放顺序记录其 `frames`，`drawings` 所占用的帧（显示每个的帧），
的 `neighbours` 和 每幅图的时间 `t`，最差图的 `off`、`turn`、`into`、`out` 和
`window`（盒子的分数，X0，Y0，X1，Y1），`move`和`off_after`； 一个 `unfixed` 入口它的帧，
相同的读数和一组达到的最佳 `off_after`。 记录有 `limit`、`span`、`blur`、
`grid`, `hold`, `drawings`, `off_max_before` and `off_max_after`.

**The Limit.** 在 `tests/video/test_loop_flow.py` 的合成行走及其变体上
2026-10-15），一个普通的循环最多读取 1.65 — 快速摆动的每一帧都画得更快，或者
甚至，在 24 帧处，尾部每周期摆动两次，或两张。 尾部被甩的框架 5%
身体高度相对于其摇摆，将 2.8 读到 4.1，在摇摆位置上； 8 % 将 3.7 读取到 6.4； 3%
读取 2.2，限值； 在 5.3 的包裹处运行四分之一的周期短时间的尾部，
4.8 短半周期。 在身体上翻转的部分读数较少（1.8 至 2.2 为 5%，2.6 至 3.0
8 %，尾巴穿过躯干的地方：覆盖范围没有变化，只有阴影。 二
一排中的帧是一个高原，它的每个边缘都离路径的一半远（2.2 5 %，
3.4 为 8%。 `FLOW_LIMIT` 3.0 位于每个
有空间的普通环路：仅在它明显离开的地方取一个框架。

** 方法权重。** 问题——序列中的哪个框架留下了它的运动——有答案
已经； 除非另有说明，否则它们是在上面的合成环路上并排测量的，每个都在相同的模糊路径的相同窗口中读取
。

| 方法 | 源 | 合成环 | 采取？ |
|---|---|---|---|
| 一步的大小（跳跃得分上方） | 第2节，上方|普通步行名称 超过 1.4 的 8 到 18 步； 一帧FLUNG 3%读取2.61，在普通步行的2.67 | NO：它计算大小，而不是方向|
| **第二个差异——图纸上的加速度** | Kanazawa等人，“从视频中学习3D人体动力学”，CVPR 2019，部分 6.1: 加速度误差，在没有基本事实的地方“我们简单地报告加速度” | 普通≤ 1.65; 抛出 5 % 2.8 于 4.1; 抛出 3 % 2.2 | **对**：是正中间的错误，修复自己的问题； 枕头和麻木 |
| 插值误差，Rife 为内插器（光流翘曲族） | Baker 等，“光流的数据库和评估方法”， IJCV 2011（插值错误）； Lai 等人，“学习盲视频时间一致性”，ECCV 2018（时间翘曲错误）| 相同等级； 普通到 2.11，在最快的挥杆上 | 否：每帧的 RIFE 调用（云中每个 CPU 约 3 秒，第 1 节），并且流量最不确定大、闭塞和 2D 动画中的平面彩色运动 — Animerun (Siyao et al., Neurips 2022, 表 2) 测量 58 px 上超过 50 px 和 35 px 的 58 px 的筏端点误差 遮挡像素，其中一个POP是|
|光流本身（Farnebäck；Raft） | 法尔内贝克，SCIA 2003； TEED 和 DEENG, ECCV 2020 | 不运行 | 否：发动机的 OpenCV 或 PyTorch （出于同样的原因，PyTorch rife 被调低，第 1 节），以及上述弱点 |
| 为各区域的轨迹拟合周期性傅里叶曲线 | 将步态表示为傅里叶级数，Cunado、Nixon 和 Carter，CVIU 2003 | 普通动作最多 2.94，突甩 3% 时为 2.23 | 快速摆动与缓慢落脚需要较多谐波，单周期的帧数不足以拟合 |
| 恒速预测（卡尔曼预测器） | 卡尔曼，基础工程杂志，1960 | 普通至 3.29； 将帧命名为 | 后的帧：单侧 — 抛出帧后的帧错过最多 |
| Savitzky–Golay 平滑残差 | Savitzky 和 Golay，分析化学，1964 | 在一半尺度上的相同等级 | NO：相同的第二次差的更广泛的平滑 |
| 加速 | Hampel 的 Hampel 测试（中位数和 MAD），Jasa 1974； Leys 等人，JESP 2013 | 普通步行到 10； FLUNG 3 % 20 | 编号：偶数行走的加速度变化太小，以至于其 Z 没有固定界限。 中位数保持不变，作为通常的步骤 |
| 按光流一致性删除和插入 | Chao, iWDW 2012 | 未运行 | 编号：编辑视频的相同问题，在流上回答（上图） |
| 最外层点（每一行最外层） 安装在周期性曲线上 | — | 不在这些环上运行 | 否：一行的最外点从一个部分切换到另一个（一英尺离开行），在普通步骤上跳跃 |

<a name="the-eased-retime--a-part-that-rushes-on-its-way"></a>
### 缓和重计时的部分 - 一个匆匆忙忙的部分

流读取指的是离开零件去路的框架。 一个零件可以保持它的方式，
仍然跳跃：一条与周期相差的尾巴——挥动它自己的节拍，就像生成的
夹子的尾部一样——在包裹时冲上去，一步一步地覆盖它 在其他地方的八个封面。
每一帧都位于其邻居之间的足够的线路，以至于流读数让它通过
或在包装处取出帧并离开 hush 两步，一半快且静止
远远快于周围的步骤。 `repair.surges` 读取速度本身，并且
流组后的一个阶段再次使帧的帧的两侧再次传播，有时会传播它。

**the rush.** 在流读取自己的路径、窗口和通常的步骤中，在循环中作为幽灵和
流向左流：一步或两步（`SURGE_SPAN`）的运行，其平均步长为
最少 **3.0** 常用步骤 (`SURGE_LIMIT`) 和 **3.0**乘以三步的平均值
其中（`SURGE_RATIO`，`SURGE_AROUND`），以及通过它的方式进行的部分——不
从运行的第一个到最后一个回转（流读数的 `turn` 至少为 0；一个步骤
转身是一个框架，是流量修复的）。 按这个比例，匆忙首先被认为是最糟糕的，
没有共享一个步骤。 关于测试的合成步行者（测量 2026-10-17）：

| 环 | 最大步数，常用步骤 | 相对于两侧的步长运行 2 个 | 读取 |
|---|---|---|---|
| 普通 — 每帧绘制 24 帧 | 2.1 至 2.4 | 1.9 至 2.2 | 无冲击 |
| A 框架 FRUGG 5 % 的身高对抗摇摆 | 5.0 | 3.9 | 不急：它转身（流量修复） |
| 尾部 5% A 循环短 | 3.8 包裹 | 3.2 | a rush |
| 8 % 短 | 4.9 | 4.4 | A Rush |
| 第十个短路 — 流量读数的 2.6，在其极限下 | 5.8 | 5.8 | A Rush |
| 四分之一 - 流修复在包裹处形成一个框架，剩下的两个步骤 5.8 | 10.6 (7.2 流量修复后) | 13.2 (6.6) | A Rush |

**The Stretch.** 两侧的三或四张图纸（`EASE_WIDTHS`），在两个
图纸之间 它的末端是保留的：一步冲刺的三个 A 侧是六帧，四个 A 侧
用于两步一九。 它由拍摄时的框架制成：A 绘图 流动修复使
再次制造（`supersedes`），从未制成，拉伸永不结束。 拉伸
从来没有给定的框架，拒绝或读取回流。 仅在将部分超过 2% 的情况下放入
的四个 A 侧 (`EASE_SLACK`)； 一个拉伸循环，
最糟糕的高峰有一个。 换帧后，在
中，一个拉伸使回路的大部分部分（`MADE_SHARE`）：`video-loop-compare` 读取的内容不超过
修复（其源恢复，[LOOP 比较](loop-comparison.md)）。

**The Times.** 每个窗口内的覆盖中心的路径
通过拍摄的帧：一个中心移动到零件的最远处，
，两个模糊状态之间的距离在不再重叠时停止增长，而
的冲击会在中间比 搜索计算。
拉伸的每一帧在二十分之一的网格上给出一个时间（`EASE_GRID`）； 在
前进和保持的时间中，在每一步中，

- 每个身体测量——脚线的中心（`loop.foot_centre`）和躯干（下）、X 和
  最低实线 Y，它所在的地面 (`repair.drift_points`) — 播放时最大的
  步长和半个像素 (`DRIFT_PIXEL`) − `EASE_MARGIN`），以
  拍摄的帧之间绘制，以及
- 的每个窗口中的其他窗口——身体的其余部分——在其自身最大的步骤中
  拉伸，在拍摄时的帧状态之间的线上读取：没有腿或手臂
  超过它在那里所做的事情（在制作的帧上再读一遍，下面），

`repair.ease_times` 将零件的最大变化从一步到下一步，
从步入拉伸到走出的步长，是最少的（`accel`）：
逐渐减速，从它进入的速度到它在
上的速度——一个轻松进出，它的末端是它自己的末端。 在 2% 以内的时间中，最近的一个
帧的时间，因此不需要移动的一帧保持其时间。

**The Torso.** 漂移是身体滑动或抬离其线。 一个自拍的部分
- 一条尾巴，头发的末端 - 拉动身体的质量，移动这样的部分是修复
是为了：那不是漂移。 身体的点是躯干、头部和躯干运动锚
轨道（`repair.Torso`）：循环上的`auto_motion.discover`
将轨道——一个自行节拍的部分无法保持静止，无法选择——每一帧
与锚点自己的精细搜索（`motion_anchor.SEARCH_RADIUS`：
14 px 横跨，28 次下降 — 一个步行的 bob 将头部抬起比它摆动的更远）环路的第一个位置
框架有它们，两个加权作为锚的权重（0.7 和 0.3），x 到像素的一部分
在抛物线上通过成本的任何一方最好。 锚找不到这样的区域的地方，
或者其中之一到达循环框架上的搜索边缘，即身体的质量
(`loop.body_centre`) 代表 (`torso`: `regions`, 或
`stand_in` 和 `why`)，并在漂移旁边报告人体的质量，作为信息
（`drift.body_mass`：它在播放时的最大一步，`bound`，以及在制作的帧上，
`moved`）。 下面的重叠包裹读取相同的躯干。

**made，然后再读一遍。** 每幅图都不是在自己的时间通过两个帧之间的 rife 制作的
作为其两侧的拍摄 时间，在它们之间（以帧为单位）的那部分，并在绘图的每一帧上显示
； 拍摄的帧上的时间就是那个框架。 一幅图画，
最多九个，在三个流组之外（`ease_calls`）。 拉伸仅在所作的帧上的
上进行：

| 读取的帧上读取 | (`rejected_for`) |
|---|---|
| NO MADE 帧承载插值故障 (第 4 节) | `fault` |
| 无人体测量 — 脚线、躯干、地面 — 移动的步长超过了拉伸最大的像素 一步一步 — 对整个像素进行测量，在一排的地面上（`drift`：`bound`，`moved`，`over`；身体的质量旁边 它，`body_mass`）| `drift` |
| 零件的最大步长 拉伸跌落 (`part`) | `no gain` |
| 读出比之前和其限值更高的流量 (`off_max`) | `off the flow` |
| 在窗口的拉伸中不读到 部分不冲进去：身体的其余部分都匆忙 | `a new rush` |
| 无窗口 部分不会在播放时的最大步长上匆匆忙忙（`rest`： `windows`、`step_max_before`、`step_max_after`，在循环流中的流群组的常规步骤中，以及 `faster`) | `the rest faster` |
| 每一个窗口部分不急于步进，在拉伸的每一步中，只要它在该步骤中进行循环播放，即可 在其通常步骤的四分之一内（`EASE_BEAT`；`beat`：`bound`，`off` 按播放顺序，最大的窗口，以及 `off_max`) | `the body off its beat` |

a refected stretch 保持循环流体离开循环； 环保持其长度，并且在拉伸之外的每个
框架都保持原样。

** 身体的节拍。** 一帧 rife 是一个画面，是一个时候的整个画面，腿、手臂和
的头部。 给零件的冲刺更多步骤的时间赋予身体相同的时间：
给定部分时间，腿部缓慢停止，然后它们匆忙继续前进。 在这样的框架中，
部分的步骤和身体的比例是在他们当时的比例，因此在下方和上面（搜索边界仅限它）的范围内，将身体的步数界定为
不超过
身体可能会失去的一步的份额：一具身体的四分之三的步伐使
部分的四分之三的部分匆忙。 拉伸是
，因此，逐步阅读所制作的帧，与流体分组的循环相抵：车身其余步的每个
窗口，直到其通常步骤的四分之一内，
步行的节拍 `tests/video/test_loop_ease.py` 在步行者的腿上读取它（他们的
颜色的中心，是他们普通步骤的四分之一）。 身体其余部分的窗户也可以容纳一些
部分； 一个单独移动部件的拉伸可以在那里被拒绝，而发动机没有任何东西 —
它的框架是完整的。
IT （下图）拒绝了合成步行者的替身。 匆忙被记录下来，`surge_after` 将其命名，循环播放时，循环修复离开
，每个帧在自己的时间制作，腿上的腿在拍摄时播放。 将
与身体分开的部分展开必须与它分开，而这个阶段则没有。

** 身体的其余部分，再读一遍。** 搜索读取
线路上的其他身体的每个窗口 如拍摄的那样。 这些框架在
之间行走，并且在两个框架之间移动的部分 - 一条腿通过它的秋千，两条腿交叉 -
它的窗口比那条线更远 在
拍摄时，在框架上拉伸。 因此，在制作的帧、流读数自己的步骤上再次读取绑定，并且在任何窗口中经过它的
拉伸都被拒绝：不允许任何事情结束。 单独拍摄的帧中的更好读数
被称重，没有任何东西。 每次在 36 帧行走器上搜索时，在
上的替身帧上，通过搜索步骤可以采取的步骤，每个
读数允许与 1.48 倍线上的界限，1.39 次沿窗口的
路径通过帧， 1.35 沿着它的平稳变化的速度和 1.31 的时间，每个
台阶都被圆的弯曲延长； 而替身的速度集成了，天花板
的每一次读数，都无法缓解那些每一帧绘制的步行者。 再次搜索
帧时添加到帧中的拍摄也不会解决：经过五次尝试后，这些步行者
仍然被拒绝。

| 在合成步行者上（中间的替身 `tests/video/test_loop_ease.py`) | 部分最大的步骤，在制作的框架上 | 制作的框架 | 身体的其余部分最多（`beat`） |
|---|---|---|---|
| 24帧一个周期，尾部短一四分之一，在包裹上流修复后，| 5.3 → 3.4，不急左| 8，在四个a侧，8个调用| 1.52·2.70：拒绝 |
| 16 帧，15 % 短（在流量读数的限制下） | 3.6 → 1.7，无急左| 6，在三个a侧，5个调用| 1.35·2.00：拒绝 |
| 16 帧，第五个短 | 3.1 → 1.5，不急左| 6，6个调用| 2.42·2.63：拒绝 |
| 14 帧，15 % 短 | 3.1 → 1.5，不急左| 6，6个调用| 1.60·1.50：拒绝 |
| 48 帧两张，短四分之一，流量修复 | 5.3 → 3.4（在其图纸上），不急于左 | 8 幅图纸，16 帧，8 次通话 | 1.52 · 2.70：拒绝 |
| 36 帧，每帧 5% 到 30% 短绘制，10% 30 % on twos | 拒绝：身体的其余部分 1.5 % to 19 % 超过其自己在帧上的最大步骤 | 6 到 9 调用 | 拒绝 |
| 单独的流量修复，每一帧都在自己的时间制作 | | | 腿 0 关 |

每一个站立都被拒绝：循环保持流量修复，`surge_after`命名
匆忙，拉伸的呼叫就花掉了。 前五个是2.45.0，他们的
腿停在尾巴的位置。 在 Mac 的 GPU 上，呼叫是
秒左右； 在Modal的CPU上，`rife-v4.6`带`-x -z`，十二到三十秒A
280 × 520帧（第1节） 还有半分钟，还有一个没有，什么都没有的
循环。

`jump_repair` 承载 `surge`（循环流中最差的流量组：`from`，`to`，
`steps`、`frames`、`windows`、`ratio`、`speed`、 `around`），`surge_after`（循环上循环
播放，或`null`）和`ease_skipped` 拉伸（`no
interpolator`, ` 拉伸将留下超过一半的循环 made`, ` 周围的帧是
给定的，拒绝， 或对 way`, `no 定时保持身体在 bound`). The round `why: easy` 携带
`surge` 的方式， `width`、`anchors`（保持在其末端的帧）、`frames` 和 `drawings`（
的播放顺序）， `sources`（拍摄时的帧），`supersedes`，`span`
（从锚到锚的帧），`made` （每幅图：`frames`、`time` 和 `own` 帧中的
第一锚，`from`，`t`，`proposal`，`faults`，`look`） `accel`（`before`，`chosen`），`part`
(`windows`, `step_max_before`, `step_max_after`), `rest` (`windows`, `step_max_before`,
`step_max_after`， `faster`）、`beat`（`bound`、`off`、`off_max`）、`drift`、 `off_max`、`calls`、`faults`、`look`和`outcome`和
`replaced` 或 `rejected_for`。 记录的 `replaced` 保存其更改的帧，
接缝门读取渲染的单元格，摘要将它们命名为 (`eased`)。 没有激情的是，
切割成了警告线（`why`：“Rife not installed — the rush cut in the filmed”）和
`--repair on` refuses.

<a name="the-overlapped-wrap--a-part-on-its-own-beat-that-no-cut-of-two-steps-closes"></a>
### 重叠包裹——一个单独的部分 击败两步不切断

A WALK 由夹子的交叉处剪断两步长 ([The Step
COUNT](#the-step-count--two-steps-read-off-the-clips-crossings)，第 3 节）为腿部关闭。
零件在自己的节拍上每 41 帧摆动一个尾部，在 26 个行程中关闭 - 关闭
两个步骤：切割的最后一帧和第一次显示 将夹子放在
一侧从未拍摄过，接缝门拒绝每一个。 再次切割无济于事，而简化的重新计时没有
到达它：零件在包裹处转回，那里的帧读出逆向的流动，
，重计时永远不会缓解。

剪辑经过切割。 它的框架在其中一个切口显示腿位于步行的同一
点以及夹子携带它的部分之后的框架。 `video-loop --anchor motion-auto` 使
帧在两人之间再次包裹（`repair.overlap_wrap`），跳转前修复：包裹
然后播放片段， 并且该部分从剪辑到切割的方式超过那些
frames.

| 规则 | 值 | 为什么 |
|---|---|---|
| | `--repair auto` 或`on`，`--overlap-wrap on`（默认值）； 剪辑交叉显示的两个步骤（`cycle.steps.by: crossings`）和其包裹在其帧上读取`--seam-max`的切割（`loop.wrap_on_cells`） | 双腿闭合； 没有的是自己节拍的一部分。 不计数的切割保持门的字 |
| 帧间隔 | 剪辑的帧 在每个切割的第一帧（`after`）之后或在其最后一个帧之前一个周期 （`before`），超过最广泛的运行，就其导入后的剪辑而言； 每一个都被两个人之间的分析转换移动——剪辑在一个循环中行走——并按照它的切割框架（`loop.cycle_apart`） | 放置在切割框架所在的位置进行校正，而不是移动部分，而不是 车身 |
| 多少个 | 四帧，然后是六、八、十和十二（`OVERLAP_WIDTHS`），从未超过一半 循环 (`MADE_SHARE`)，在其帧分开的一侧与切割不同的一侧 | 越少，循环越多是剪辑自己的； 较短的部分冲过零件或使身体没有空间的更长的运行时间，其重量以较小的步长进行 |
| 每帧 | 由 RIFE 在其两帧之间形成 - 后期（剪辑的帧后一个周期，或循环之前的循环）和早期（循环的自己，或 剪辑的框架之前） — 在搜索选择的早期权重（`repair.overlap_weights`，下图），并使用 Rife 的 16 次单次传球来读取零件撕裂（`rife.Rife.read`， `repair.overlap_frame`，下）； 重量为 0 或 1 表示整个帧，没有调用，一个重量的框架一次，无论运行 | 在其自身的时间，它们都在两个位置； 紧接着在其上延续夹子的框架的包裹旁边 |
| 权重 | 在播放顺序中，从运行前的帧中的 0 到在它之后的帧中的 1，从不回去，在 20 分之一的网格上： 将身体其他部分的每个窗口保持在其自身最大的步骤中，因为循环播放它，并且每个身体测量伸展的最大步长和半个像素（下图），读取两个帧状态之间的线，最接近的一个是最接近的进出 x²(3 - 2x), x = p/(width + 1) 在运行的 p-th 帧 (`repair.overlap_weight`) | 零件在轻松进出时进行，仅在身体没有没有的步骤中阻止它 房间：关闭除一步以外的所有物体的窗户仍会移动，并移动到那里的重量将其推过自己的步长 |

拉伸从框架运行到帧后 它，里面的包裹，身体是
，当循环播放它时，它被固定在它的同一躯干上（[the
torso](#the-eased-retime--a-part-that-rushes-on-its-way) 以上），切勿在剪辑的帧上分开一个周期
。 包裹旁边的一个制作框架在夹子框架附近站立：部分经过
拉动身体的质量，这是跑步的目的，报告和不保持
(`drift.body_mass`)； A Torso Clip 的框架 A Cycle on 在其他地方显示 - 夹子在
循环上行走 - 将滑动，绑定将这样一个框架朝向切割，包裹然后仅关闭
它。 仅在所作帧上进行运行：

| 读取的帧 | 被拒绝 (`rejected_for`) |
|---|---|
| NO MADE Frame 带有插值故障（第 4 节），其中一部分被撕裂（`torn`，以下）； 框架的权重最接近一半，第一个有故障结束运行，其余的未制作 (`unmade`) | `fault` |
| 接缝门读数 | `seam` |
| 循环，玩了三圈，还覆盖了两个步骤：交叉读取它，它的中间回合判断`two`（`loop.ring_steps`） | `steps` |
| 无人体测量（`repair.drift_points`：脚线， 躯干，地面）在循环播放时超过一个像素的步长超过一个像素，因为循环播放它 | `drift` |
| 部分 - 流读数的窗口，其中一个周期分开的一个通常的步骤或更多的位置在运行中的某处（`OVERLAP_APART`） - 步数不比在 循环播放了 | `no gain` |
| 没有 rush 循环没有被读取 (`repair.surges`) | `a new rush` |
| 没有其他车身步进的窗口 超出其自身最大的一步，因为循环播放它 | `the rest faster` |
| 读取比之前和其限制的流量更远的流量 | `off the flow` |

第一次运行结束搜索； 如果没有，切割是像以前一样保存的，而大门则像以前一样拒绝它
。 跳跃修复后，它在框架旁或再在一个框架上做
(`jump_repair.overlapped`)； 旁边的一个拍摄的幽灵让位于另一侧的拍摄框架。
两个或三张的循环不重叠：在包裹旁边制作的框架将分割绘图。

**A Part Torn.** 两帧之间的框架 A Cycle Apart 将零件的整个移动合二为一。
零件在一个较小的部分上摆动——一条尾巴上的尾巴——Rife 的流动将小部分与它拖在一起
，在没有线条的艺术画中没有其他读数看到它（第 4 节， “被撕裂的部分”）。 因此，运行的每个
帧也被读取了 rife 的 16 个单次传递，并且他们在
上不同意的帧被拒绝（`torn`）。 最接近一半的框架是首先制作的，其中零件的移动是桥接
最远； 第一帧拒绝结束运行。 每次跑步时部分与另一个相交的夹子是
拒绝重叠的包裹并保持在拍摄中，以便大门拒绝：一只手被撕裂的手没有交付。
在文件的第三个步行者上 — 画无线，从后面看，480 × 640，它的大尾巴在两帧之间的手之间从 48 度向 -8 度摆动
一个周期分开 — `rife-v4.6` 在
的帧中权重 0.5 和 0.7 读取 0.44 和 0.26，在 0.21 上，将部分撕裂，没有其他故障；
摆动了 10 度，其帧在 0.3、0.5 和 0.7 中最多读取 0.04。 `rife-v4.25` 的帧
在 0.5 上也将手拖动并读取 1.0； 在 0.7 它保持手的完整，手指自己的
颜色，并阅读 0.12 （2026-11-01 测量）。 它的尾巴在腿上褪色，没有读数
refuses.

对步行者 `tests/video/test_loop_overlap.py` —从正面看，一个周期26帧，它的
尾随摆动 41 帧，73 帧，带中间位（测量
2026-10-18):

| 切割 29/26 | 接缝门(2.0) | JOLT 索引 | 循环播放 |
|---|---|---|---|
| 拍摄； 每切两步 门被问 将 6.0 读为 6.2 | 6.23 | 0.71 | 两步 |
| 包边的边框，尾部转回去（转 −0.91），因此重定时没有任何 | 3.17 | 0.44 | 两步 |
| 重叠：包装后四帧 （`a new rush`），六个轻松取（权重0.05，0.2，0.4，0.6， 0.8, 0.95) | 1.04 | 0.30 | 两步 |

文件的第二个行走者从躯干告诉部分：一簇 30 像素的短尾部
在环上，行者在它的位置，并在包裹处掉落（3.41 在门口）； 循环开启时，
夹将簇生在其鲍勃和 8 像素旁边。

| 第二个步行者 | 运行 | 接缝门 (2.0) | 躯干，最大步（拉伸→制造） | 车身质量（拉伸→制造）|
|---|---|---|---|---|
| 仅簇绒一串带过| 四帧轻松（0.1、0.35、0.65、0.9） | 3.41 → 1.53 | 0.03 → 0.05 | 0.71 → 3.95，报告|
| 整个步行者还可以 3 px 开启循环（它的躯干滑动） | 每次四到十二次举行 0.85 在包裹旁边的剪裁自己的框架中，都拒绝了（`seam`), 15 通话 | 3.41 → 3.04 于 3.15 | 0.03 → 0.05 最多 | 0.71 → 1.96 到 3.91 |

报告的 `wrap_overlap` 携带 `seam`（读数 对于它），`seam_max`，`widths`，
`calls`（制作的帧），以及每次尝试 `tries` — `side`、`width`、`frames`、`stretch`、`part`
（`windows`、`apart`）、`eased`和`off_ease`（权重的易用性和多远），`weights`（那些
搜索选择），`made`（每帧，播放顺序：`frame`，其重量 `t`，`proposal`
`torn`、`faults`、`look`）和`made_order`（按顺序排列的帧）； 故障结束运行时，
`unmade`（其未制作的帧）、`faults`、`look`、`outcome` 和 `rejected_for`（`fault`）； 其中
运行的整体，`shown`（除切除外的帧），`seam`，`steps`，零件的
`step_max_before` and `step_max_after`, `rest` (`windows`, `step_max_bound`, `step_max_after`, `faster`),
`drift`、`off_max`、`rushes`、`faults`、`look`、`outcome`和 `rejected_for` （`无权重保留
bound` where the search found none and nothing was made); where a run was taken, `side 中的身体，
`width`、`frames`（以切除的方式显示）和 `seam_after`； `interpolator`，带有二进制
呼叫 (`binary_calls`) 为它所在的位置； 和 `skipped` 没有尝试过的地方（两张，一个循环太短
对于将一半拍摄下来的跑步，剪辑在包裹旁边的剪裁上没有任何帧，
没有插值器，由 `--overlap-wrap off` 关闭）。 摘要命名它； `warning:` 行命名结束每次运行的帧
故障（“故障（在第 3 帧撕裂，其余未完成）”）。 一个制作的框架
交叉淡化其轮廓内的两幅图纸，并以 `warning:` 线命名，至于
跳跃修复。 没有 rife，包裹被切割成一条警告线（`why`：“Rife not installed —
包裹切割时”），`--repair on`拒绝，每一帧都花费了二进制34次调用（帧
每一次呼唤，以及它的十六种颜色和覆盖范围），一个重量一次的框架，
无论运行如何； 运行在它的第一个故障时结束，经过它的框架没有制作，所以一个包裹，它的每一次运行
被拒绝的部分被撕裂的成本 每次运行构成的框架构成了它的第一个撕裂的帧，并且每个
运行都是完整的，并且在跳跃维修之外最多 40 帧的情况下被拒绝
第一个步行者在上面的第一个步行者需要十帧，第二个行走器被占用，十五帧和它的躯干滑动的十五帧。

**turned.** 在 CPU 上运行的 rife 上，这些调用需要几分钟一帧：在
增强的两个 CPU 内核上 （`rife-v4.6`，`SPRITE_GEN_RIFE_TTA=`），一个960×960合成行走的框架，用了160到174秒，它的
几乎全部通过了16次传球 ——因此，在第一帧中撕裂的部分需要几分钟的时间，
和一个包裹起来，最多只有 40 帧。 在截止日期前停止循环的呼叫者将在那里停止它，并且
循环不会在其自己的接缝上失败。 `video-loop --overlap-wrap off` 单独关闭
：没有任何东西被读取或制造， `wrap_overlap` 这么说（`skipped`：“关闭（--overlap-wrap
OFF), 无 `tries`, `calls` 0) 每个跳过的包裹都有 `warning:` 线 像拍摄一样拒绝切割
，环路在接缝处失效，因为每次运行都被拒绝。 跳跃维修，简化的重新计时和
门与它一样； `--repair off` 将其与其余部分关闭。

<a name="the-part-pop-a-hand-or-a-foot-that-jumps-at-the-wrap"></a>
### 部分 pop: 跳跃的手或脚

流读数在九个窗口中读取一个行走循环，每个车身的一半是横跨和向下的 (`FLOW_GRID` 4)， 在身体的覆盖和阴影上模糊了体高的 3% (`FLOW_BLUR`)。 浪涌读数 ([THEEDED RETIME](#the-eased-retime--a-part-that-rushes-on-its-way)) 读取相同的窗口。

一个手的大小，在包裹处跳动身体高度的几％（从循环的最后一帧到第一个框架的步骤）并保持在那里的部分，原因是两个：首先，窗口远大于手，以及通常的步骤 由尾巴和穿过它的腿设置； 其次，流的 `off` 是一步的变化的一半，所以跳一次和继续的部分读到一半； 第三，两个模糊状态之间的距离在零件比模糊的地方更远时停止增长，因此即使是手大小的窗口，也可以在 3.0 的浪涌读数的速度限制下读取这样的跳跃。

小到足以看到手的窗口（8 或 12 的网格，或手大小的窗口）确实会读取跳转，但他们也读取了许多循环的普通步骤，超过了相同的限制。

`tests/video/test_loop_part_pop.py` 中的合成证据显示了失败：从侧面看到的步行者，一个周期 36 帧，前臂在拳头的前端伸出。 它的拳头在环上滑过 2.5、3.5 或其高度的 5% 以上，并在环绕处跳回。 流读数没有命名帧（1.46 最多与极限 3.0 下流），而浪涌读数表示没有匆忙。 下面阅读的部分命名了拳头。

零件读数 (`part_pop.read`) 在每次行走和跑步时运行（跳跃修复读取的状态），在切割时，在拍摄时，在锚和包裹混合物之后，在任何维修之前，无论 `--repair` 说。 它在循环的图纸 (`repair.flow_drawings`) 上读取，作为流读数：一个循环是一次读取一个图纸。

零件是正方形的一侧的身体高度的 8% (`PART_PATCH`)，在环的第一次图纸上每 8% 播种身体上方，正方形被覆盖（覆盖率至少 0.15， `PART_SEEN`）和阴影（至少0.02，`PART_TEXTURE`的亮度标准差）。 它们的身高为 400 px (`PART_READ`)。 每个正方形都可以通过其亮度（在中间灰度上覆盖）的 8% 范围内的标准化互相关（`PART_SEARCH`）绘制到抛物线上的一小部分像素，通过相关性。

零件仅计算其每个步骤的每个步骤：它降落的广场，在图纸中查找，在 1.5 PX（400 px）内着陆（`PART_FOLLOW`），以及 没有搜索到达它的边缘。 一个部分在它不读回的第一步被丢弃，并且没有任何内容被读取。 不跟随图案重复的毛皮、绘图更改的部分以及在一张图中（跑步的腿）中移动的部分。 双向仍然可以跟随闪烁的眼睛； 然后它像任何其他部分一样被读取，并且下面的边界会留下它，因此读回检查本身不会在每个眨眼中丢弃。

部分通常的步骤是其中值步骤，不小于跟随部件的中值的中位数（流量读数的 `_flow_scale` 规则，因此几乎无法移动的部分不会根据其噪声读取） 0.5 PX (`PART_NOISE`)。

a 部分不均匀移动：尾巴再次摆动缓慢、快速、慢速。 因此，一行一到两步（`SURGE_SPAN`）与曲线相对于曲线的两侧绘制，而不是它们的平均值：运行前的三个步骤和之后的三个步骤（`SURGE_AROUND`），每个步骤向量，拟合X 和 y 分开二次多项式时间（最小平方：Savitzky-Golay 滤波器的局部拟合），以及该曲线上预测的运行步长。 跑步的步数离他们的预测有多远，作为平均长度，是它的 `jerk`。 一个可以简化其曲线运行的步骤的部分，无论多么快； 跳跃的框架不会。

a 部分弹出运行所在的位置：

| 绑定 | 值 | | 为什么|
|---|---|---|---|
| `PART_POP_FLOOR` | 身高的2% | 运行的最大步 | 震颤停留在其下 |
| `SURGE_LIMIT`（浪涌读数） | 3.0 | 在零件的通常步骤 | 作为浪涌读数限制窗口的速度 |
| `PART_POP_CURVE` | 5.0 | 较大的跳跃：曲线预测的步进，曲线在其拟合的六个步骤上的散射 0.5 PX | 一个能缓解曲线的快速步长的部分 |
| `PART_POP_LEAD` | 2.0 | 在没有此运行步骤的情况下，任何其他运行中的部分最大的抽搐 | 一个在循环内移动的部分（尾部的轻弹，脚抓起来）也将其曲线留在那里 |

的方式没有被读取。 记录它的种类：`flung` 其中，跑步后的步骤至少占其移动的一半，或运行收回之前步骤的份额（`PART_FLUNG` 0.5）； 否则 `stays`。

在包裹中读取的是那些触及从最后一个绘图到第一个绘图的步骤的那些。 未读取 8 个图纸下的循环 (`skipped`)：运行，两侧的三个步骤都需要 8 个。 一个太短的循环，无法容纳另一条曲线，它的曲线将这个曲线排除在外，没有什么可引导的，也不会弹出。

曲线的选择是在合成路径上测量的 2026-10-26：50 条普通路径（在体高为 400 像素的情况下，步长约 1 px 的缓慢部分，在轻微的摇摆上 36 步，其速度在正弦钟上以 3、4、5、6 或 8 步的速度上升和下降，达到 6、12、20、30 或 40 像素，最高可达 1 步。 身体的十分之一，放在环绕和环内）和 24 条破碎的路径（缓慢的部分一步跳 8、12、16 或 20 像素并留在那里，或回到下一步，或跳入轻松的七步 在 8 px 处；在包装和内部）。

| 基线 | 名为 | 断开路径的普通路径 错过 |
|---|---|---|
| 三步两侧的平均值，6 倍，1.5 乘以其他地方的最大步长（读数先测量） | 15 of 50：从 12 px 的 3 步和 4 步的钟声在包裹处的一步； 内部，从20像素和12像素| 3步的3步中的24的6步：轻松的8到16像素的跳跃 |
| 曲线，预测步长的 4 倍，引线 2.0 | 3 of 50：4 级 30 和 4 级的钟声 包裹中的40像素和|内的40像素点24：每一次跳跃 |
| 曲线， 5 次，铅 2.0 (Taken) | 无 | 8 of 24: 每一次跳跃 |
| 曲线，6 次，引线 2.0 | 无 | 24 |

5.0 是预测的步进的最小倍数，它不命名任何钟声。 一个跳跃的跳跃，小于其曲线给出的步长的五倍，没有命名（20 px 内的跳跃，8 px 的缓动范围约为 2.2 乘以它）。 平均基线命名了其中最大的（20 px），因为它也命名了快速缓解。

读数有四个命名的差距。 首先，不读的部分不读：在快速运行中，最快的部分会在图纸之间进行搜索（以 16 帧的速度绘制的测试步行者，一次跑步，它的腿摆动 12% 的身体一帧，有许多不跟随的正方形和无 那些跟随的流行音乐）； 如果零件的绘图在包裹处发生变化，则它没有被跟踪，它的跳跃没有命名。 其次，用小于 8% 的身体（手指）的细节用它周围的东西读出。 第三，不读 8 幅图纸下的循环。 第四，跳跃的快速运动，低于其曲线的五倍。

保持切割：发动机不对零件弹出进行其他切割，无论是哪个切割（搜索的或给定的）。 两个在包裹之间的框架不会修补它（部分的跳跃仍在剪辑中，分布在一两个步骤中），因此一个循环部分弹出的循环与未读取的循环相同的字节（`cycle/`，条带， gif，网页）。 没有进行另一个切割是因为部分读数读出的部分大小为手，而不是整个身体在包裹处的变化：单独选择的切口并没有固定在整个身体上。 它在一个门上等待，它在包裹之间读取整个身体的变化。

再次读取剪切时的循环（帧上的部分读取为锚定）； `part_pop` 记录 `outcome`：`none` 没有部分弹出，`closed` 跳跃修复的跳转帧改变了剪辑的帧，循环播放时没有部分弹出 （`after`，再次阅读），`named` 播放的地方； 和 `left`，播放的流行音乐。

再次拍摄：在循环播放时，报告的顶级 `retake` 是 `{reason: "part-pop", reasons: ["part-pop"], part_pop: {pops, cut, searched}, limits: {floor, speed, curve, lead}, remedy}`，否则 `null`。 `pops`各：`seed`、`from`、`to`、`at`、`body_pct`、 `jerk_pct`、`speed`、`curve`、`lead`、`kind`、`margin`。 `remedy` 是 `retake` 引擎的搜索选择切割的地方，`recut-or-retake` 在哪里进行切割（`--cycle fixed`，或 `pinned`）； `searched` 说哪个。 形状为`video-cycle-align`的每环`retake`（第4节）：`reason`在kebab-case中，原因下的snake_case密钥， `limits` 和 `remedy` (`retake`, `recut`, `recut-or-retake`) ，所以调用者同时读取两者。

`--unfixed refuse` 拒绝使用 `retake` 的循环，无论 `--repair` 所说的（维修不会使零件弹出和切割保持的框架，所以无论如何 `--repair` 说流行音乐是拍摄的）。 `--unfixed warn` （默认值）将其与警告行保持一致。

在步行开始或停止的地方拍摄再次拍摄：剪辑显示其步骤，它静止在某处（`stands`），并且保留的切割不计入两步（其 `verdict` 是 不是 `two`），在看台之间没有切断两步：`loop.stand_retake` 将报告的 `retake` 设置为 `{reason: "start-stop", reasons: ["start-stop"], start_stop: {stands, run_limit, crossings, cut, verdict, code, why}, remedy: "retake"}`。 其中一部分也弹出，一个`retake`将两者命名：第一个原因的记录，`reasons`列出了这两个（`["part-pop", "start-stop"]`），每个原因的数字都位于自己的密钥下 （`part_pop`，`start_stop`）（`loop.retakes`）。 切割保持为切割（循环中没有其他变化）。 `--unfixed refuse` 不拒绝 `start-stop` 循环（它只拒绝跳转修复剩余物和 `part-pop`，就像以前一样）； 循环被保留和命名。

一个循环被切割成相同的字节，无论一部分是否弹出（`cycle/`、条带、gif、webp）； 每次步行和跑步报告都获得 `part_pop` 和 `retake`（`retake` 是 `null`，其中没有部分弹出）。

成本：CPU 上的读数为 numpy，大约一秒钟的 a 循环； 没有其他内容被阅读。

再次命名为电影拍摄间隙：没有其他剪辑被读取或拍摄（在剪辑的另一个剪辑中可能没有搜索的剪辑；发现它在整个身体的大门上等待）； POP 也以给定的剪辑命名（`remedy` `recut-or-retake`）。

合成结果（以 `tests/video/test_loop_part_pop.py` 为单位进行测试，在 Alex-MacBook-M1 上测量的 2026-10-26，除了第三个，测试旁边的探头）：

在 `tests/video/test_loop_overlap.py` 的前行走者上，尾巴上有尾巴，握着拳头（73 帧，一个周期 26，`--anchor motion-auto`），拳头保持不动：没有部分弹出， `retake` 是 `null`，循环是它的字节，根本没有读取任何部分。

在同一个步行者上，其拳头漂移 0.18 PX A 帧：每 26 帧切割在包裹处（身体的 3%）将其向后跳转到 4.7 PX 左右。 搜索的切割（交叉点的两个步骤）被保留并命名（Margin 1.39）； `retake` `remedy` `retake`，`searched` 真； 循环是它没有部分读取的字节。

在 Walker 上，它的拳头仅在剪辑的前 12 到 24 帧（探针）上漂移：搜索经过漂移（33/26），它的重复错误是最少的； 没有部分弹出。

侧行者切割整体 (`--cycle fixed`)，其拳头滑落 3.5 % 回到包裹：拳头上的五个方格一起弹出（最糟糕的是 3.43 % 身体，10.2 常步，14.6 乘以其曲线的步长，铅 7.4，保持）； 一根警告线说出最差的，旁边的四个； `retake` `remedy` `recut-or-retake`，`searched` 假； `--unfixed refuse` 拒绝循环； 在 `warn` 下，循环是没有部分读取的字节。

尾部摆动，尾部抬起 16 像素，眼睛在包裹中闭上，并画出与跑动相同的步行者（一个循环 16 帧）：没有任何部分在任何地方弹出； 步行被切割成字节。

`part_pop` 在报告中承载着边界（`read_px`、`patch`、`search`、 `follow_px`、`floor`、`speed`、`curve`、`lead`）、`drawings`、 `hold`、`body_px`、`parts`（种子）、`followed`、`usual_floor_px`、`pops` （各：`seed`、`from`、`to`、`steps`、`at`、`body_pct`、 `jerk_pct`、`usual_px`、`speed`、`curve`、`lead`、`kind`、 `back`, `margin`; 最差的第一，最多一个A部分; `margin`是四项中最少的四项，1个或更多个POPs)，`nearest` （最接近弹出的运行，是否弹出），`skipped` 未读取的地方，`outcome`（`none`，`closed`， `named`）、`left`（播放时播放的POP）和`after`（播放时的循环的读取，帧被更改的位置）。

摘要行的 JSON 携带 `part_pop` (`pops` 以 `from`, `to`, `at`, `body_pct`, `kind`, `margin`; `outcome`; `left`) 和 `retake` (`reason`, `remedy`).

引擎在 stderr 上打印这些警告行，用它自己的话说，因为拍摄时留下的弹出：

```
video-loop: warning: film this direction again (part-pop) — the part at (<x>, <y>) px of frame <from> moves <body> % of the body's height into frame <to>, <jerk> % off the curve its steps either side draw (<speed>x its usual step, <curve>x the step that curve gives, <lead>x its largest such jump elsewhere; it stays (or: comes back); <n> parts beside it pop with it): <why>; --unfixed refuse refuses such a loop (docs/loop-repair.md section 2, "The part pop")
```

```
<why>:
the search's cut is kept as cut, and no other cut is taken for a part: film it again
the cut was given (--cycle fixed or pinned): cut it where no part pops, or film it again
```

`--unfixed refuse` 失败的循环与此错误行：

```
video-loop: a part pops at the loop's wrap — film this direction again (part-pop) — <the warning line's words from `the part at` to the why> (<kind> length <L> frames from <start>); the motion does not play smoothly
```

**BEYOND 步行：罢工。** 跳跃修复和零件阅读仅在步行和跑步时运行。 攻击有打击：预定冲击，冲击框架处循环的最大加速，更大的仍然是一把剑。 作为部分pop读取，它将被命名。 以后扩大它的方法，而不是建造的：国家宣布它的罢工框架（或围绕它们的窗口），读数将它们排除在外； 与循环中其他位置的相同部分一样读取铅，因此循环重复是它自己的运动； 一枪切割 (`--cycle once`) 没有包裹可读。

**身体的浪涌读数。** 身体的浪涌读数（`repair.surges`, `SURGE_LIMIT`, `SURGE_RATIO` 3.0 超过平均值 `SURGE_AROUND` 两边的步骤）读取一个窗口的运行，它的邻居的平均值，上面的合成路径显示命名快速缓解的基线。 曲线是否可以在那里服务是不测量的； 流量和浪涌读数不变。

<a name="the-seam-bridge-a-loop-that-is-not-a-walk-whose-wrap-jumps"></a>
### 缝桥：不是行走的环路，其包裹跳跃

用户希望在其包装中像步行一样平滑空闲循环、跳跃、攻击或通用就地操作。 A Walk's Flow Repair 读取邻居之间的每一帧。 一个空闲的自己的动作（眨眼，一个半闭的眼睛，一张张开的嘴）也离开了那条线，所以流量修复会重新制作这些框架并取出运动。 因此，不是行走的循环不会因其流动而被读取； 单独读取它的包裹，使步行路径保持不变。

接缝桥（`repair.seam_bridge`，从 `loop.run_loop`) 在 下运行 `--repair auto` （默认）或 `on` 对于任何不是步态的状态（不是步行或跑步）。 它运行在一个循环的切割上，跳过一次的切割（`--cycle once`, `once-return`，或效果的生命周期），保留 `"why": "not a gait state (...)"`。 固定夹 (`--cycle pinned`）跳过了大门拒绝的别针（`skipped`：“引脚没有关闭：在其上拒绝夹子”），因为无论其包装显示什么，夹子都被拒绝了。 它在锚之后运行（`--anchor`）和包裹混合（第 6 节），将包装读取为 Blended，并在之前运行 `cycle/`、条带、GIF 和 WebP 是书写的。

| 规则 | 值 | 为什么 |
|---|---|---|
| | `--repair auto` 或 `on` 时； 步行或跑步以外的状态； 一个作为循环播放的剪辑； 不是一个固定的剪辑，其大门拒绝 | 一次播放的剪辑（`--cycle once`，`once-return`，效果的生命周期）不需要换行； 一个被拒绝的夹子被拒绝它的包装显示 |
| 读取 | 在它们播放的帧上，裁剪到它们的联合盒上，在接缝门的分析缩略图上（`loop.cell_features`， 阅读 `loop.wrap_on_cells` 用途）； 将包裹步骤与其任一侧的三个步骤的平均值进行比较（`repair.SURGE_AROUND`，3） | 步数不均匀的循环（仅在整个像素中移动的主体，有许多零步长的帧）将读取一个普通的 换行 |
| 不是跳转 | 包裹率最多为 `--seam-max`（默认值） 2.0），或包裹步骤最多为`loop.PIN_NOISE_MAX`（0.005） | `skipped`： 循环”； 最多 0.005 的一个包装步骤是在一个近乎静止的回路上重新渲染噪声，其中大比率没有显示； 什么都没有，没有内插器被查找，循环是 `--repair off` 提供 |
| 两人或三人的字节 | 切割是两两三位的（`cycle_drawings.hold` 超过 1，在切割上读） | `skipped`：“三分或三分： 围绕包裹的框架会分割出一幅画”； 什么都没有，没有内插器被查找，循环是 `--repair off` 提供 |
| 太短 | A 环路 12 帧 (`repair.BRIDGE_MIN_FRAMES`) | `skipped`：“n个帧的环路，12以下：最宽的伸展两侧没有台阶”； 12 帧以下不能在不共享的情况下适合最宽的拉伸和三步； 什么都没有，没有内插器被查找，循环是 `--repair off` 给 |
| 的字节数和哪些帧 | 一帧，然后是两帧，然后是四（`repair.BRIDGE_WIDTHS`，最少的第一），CEIL（m/2）帧之前的包裹和楼层（m/2） (`repair.bridge_run`)：对于 48 帧环路，第 47 帧； 第 47 和 0 帧； 帧 46、47、0 和 1 | 测试最少的帧首先保持尽可能多的拍摄动作，同时将整封的修复居中 |
| 直线 | 两个锚点之间的直线（它们的缩略图以相等的步骤混合）； 如果沿该行的任何步骤超过，则拒绝 `--seam-max` 两侧三步平均值的乘以（`rejected_for: "line"`) | 如果在锚点上均匀混合跳跃，则在制作帧之前停止 |
| 如何制作每帧 | 由 rife 在运行的两侧的锚点之间，在它们之间的自身时间内制成 (`repair.between_time`) | 循环保持其长度和每帧时间 |
| 故障 | 检查涂抹、轮廓、幽灵（拉伸上的幽灵屏幕和两侧的三帧，空）； `rejected_for: "fault"`。 框架与 `crossfade` 过度 0.015 与一个 `warning:` 线 | 避免使用插值伪影，与第 4 节的共享策略相匹配，同时在轮廓内保持轻微的交叉淡入淡出 |
| | 第一次运行时没有帧内插故障，拉伸的每一步都在 `--seam-max` 乘以三步的平均值（`rejected_for: "seam"` 除外） | 在最小的有效桥上结束搜索； 如果没有拍摄，则将拍摄的回路保留为接缝门，以判断 |
| 多少次调用 | 最多 1 + 2 + 4 = 每个环路中的 7 个普通 rife 调用 | 在候选宽度上每帧最多一个调用 |
| | 下方的`--repair auto`，包裹被切割，`jump_repair`记录 `why`、`rife`、`install`和`unmade`，以及一条名为`sprite-gen rife install`的警告行； 在 `--repair on` 下，安装命令失败 | 仅在要制作帧时查找 |

| 案例 | 包裹读数 | 桥动作 | 门结果 |
|---|---|---|---|
| J = 2.6 | 2.65 对着一帧的台阶 | 桥接一帧（帧 47，在第 46 帧和 0 帧之间的一半；拉伸读数 1.65) | 在 1.55 上通过渲染单元（在 2.41 处拒绝使用 `--repair off`） |
| J = 5 | 4.63 反对它旁边的台阶 | 一帧：直线读取 2.77，没有制作。 两帧：制作，拉伸读数 2.35，拒绝。 四帧（46、47、0、1 时） 0.2, 0.4, 0.6, 0.8 在第 45 帧和第 2 帧之间）：拉伸读取 1.85，拍摄 | 通过 1.84 （拒绝在 4.30 拍摄） |
| J = 12 | 10.68 反对它旁边的台阶 | 直线读 5.43, 3.76, 2.57; 什么都没有 | 拒绝在 10.22 和以前一样 |
| j = 1（闭环） | 1.10 针对其旁边的台阶 | 未桥接； 没有插值器查找 | 与 `--repair off` |
| 整个像素相同的字节 sin), 闭环) | 2.06 针对环路平均步长, 1.51 针对其旁边的步进 | 未桥接 | 单独桥 |
| 近静环（遮光补丁） | 57 次 0.00035（0.005下）| 未桥接 | 单独读取 |
| 两边绘制 (j = 2.6) | 4.47 相对于它旁边的台阶 | 跳过：两张或 三人|在3.00中拒绝为|
| REAL RIFE （Rife-v4.6 增强，J = 2.6） | 2.65 针对其旁边的步进 | 无故障帧 | 通过门 |

成本：每个回路最多七个普通的 rife 调用，每帧 1 个。 从第 1 节的 RIFE 表（`rife-v4.6`，模态 `cpu=2` 上的 960 x 960 帧）中，一帧将 4.3 转换为 6.2 S 没有增强，44.0 到 60.5 的 `-x -z`。 七帧需要 30 到 43 秒的时间，而 `-x -z` 需要 5 到 7 分钟。 `rife-v4.25`，默认运行无； 以 `rife-v4.6` 命名，CPU 主机设置 `SPRITE_GEN_RIFE_TTA=`（空：无扩充）。 读数只需很少的时间，评估一些缩略图并在拉伸处运行幽灵屏幕以及两侧的三帧，而不是整个循环。

限制：
- 最多分开五帧，可能会撕裂一个大零件横摆的小部分，上面没有检测到故障检查（在 `tests/video/test_loop_overlap.py` 的第三个行走器上，a 大尾巴，读取 `rife.torn` 将其命名；它需要 34 次二进制 A 帧的调用，而网桥不运行它）。 步行流修复，超过两到三帧，承担同样的风险； 这就是桥梁停在四帧的原因。
- 一个包裹，只有一小部分（例如单独的嘴）被读作全身缩略图上的一个步骤，而不是桥接。
- 在制作的框架内没有保持眨眼或嘴巴移动：制作的框架显示锚点之间的移动（最多四帧，或在 24 fps 时的六分之一秒）。
- 需要四帧以上关闭的包装没有桥接：回路像以前一样被门拒绝； 重新生成剪辑。

报告记录保持 `jump_repair`（因此源投影和恢复，读取 `jump_repair.replaced` 和 `jump_repair.facing`，在读取步行时读取它），使用 `reading: "seam"`， `limit`, `floor`, `around` (3), `widths` ([1, 2, 4]）、`facing`、`replaced`（按播放顺序制作的帧）、`calls` 和 `applied`。 在读取包裹的地方，它记录了 `seam`（在它旁边的步骤的平均值）、`wrap`（包装步骤本身）和 `hold`。 在未尝试的地方，它记录了 `skipped`。 在 `tries` 中的每次尝试记录 `width`、`frames`、`anchors`、`line`，以及在哪里制作帧， `made`（每帧：`frame`、`t`、`proposal`、`faults`、`look`） `faults`、`look` 和 `after`（在其旁边的台阶上的伸展最大步长，再读一次），以及 `outcome` （`accepted` 或 `rejected`）和 `rejected_for`（`line`、`fault`、`seam`）。 在运行的地方，它记录 `width` 和 `seam_after`。 在制作帧的情况下，`interpolator` 记录 `{"kind": "rife-ncnn-vulkan", binary, model, tta, binary_calls}` 或 `{"kind": "injected"}`。

CLI 摘要带有 `jump_repair` 与 `reading`、`seam`、`replaced`、`seam_after`（和 `why`) 将包裹读为跳跃的地方。 `video-set` 的一个环路未修理的物品记录因缺乏 rife 携带 `seam`，其中步行的携带 `off_max_before`。

警告线：在框架的制作位置，一行命名它们，锚点，并说在循环中查看它们或用 `--repair off` 切割它。 包裹跳跃的地方，一行说明尝试了哪些宽度以及为什么每个宽度都被拒绝，像拍摄一样被切割。 在 `--repair auto` 下没有找到 RIFE 的地方，一行表示在包裹周围没有制作框架，并命名为 `sprite-gen rife install`。 在一个框架在其轮廓内交叉淡化两个图纸的情况下（`crossfade` over 0.015），它被保留并命名为 `warning:` 线。

<a name="3-the-jolt-index--reported-on-every-walk-a-gate-only-when-asked"></a>
## 3. jolt index — 报告每次行走时，只有当被问到

一个循环时，它的步伐变化不均匀地震动，即使没有一个步骤是跳跃。 每次步行或跑步
循环的报告都带有 `jolt`，在循环中测量（第 2 节修复后）：

| 字段 | 什么 |
|---|---|
| `index` | **JOLT INDEX**：对于每一步，多远 它的覆盖范围偏离了两个邻居的变化的平均值； 中值步骤的平均值。 均匀步长为 0； 交替大步和小步读取高 |
| `hair_index` | |
| `step_max_over_median` | 中位数最大的一步（第 2 节维修） |
| `head.x`, `head.y` | 身体上方身高的百分比：X（侧身）顶部五分之一的覆盖质心，Y（上下）身体的顶线。 每个：`step_max_pct`（一帧内最大移动）、`step_median_pct`、`max_over_median`、`range_pct`、`worst_into_frame` |
| `reference`, `warnings` | 参考边界（JOT INDEX） **0.43**，头部侧身步 **0.75** 身体高度的百分比 超越它们，用字 |
| `seam_pop` | 跳入环路的第一帧 循环的中值步骤（“接缝弹出”）； 在 `--seam-pop-max` 上的一个弹出窗口拒绝了环路，这是 `seam_pop_gate` 中的 GATE 字（下方的“缝合流行门”）。 |
| `gate`, `gated`, `over`, `passed` | 调用方通过的范围，是否强制执行，超出它们的范围 |
| `measured` | `after the jump repair` or `as filmed` |

**by 默认值 在jolt.**上失败的一个循环被保留，它的报告
列出了`warnings`下的原因，`video-loop`打印a
`video-loop: warning: … (reference bound; the loop is kept …)` 线路上的线路。 目标是更少的
翻膜——第 2 节在没有新剪辑的情况下修复了它所能做的事情——并且参考范围取决于
的参考范围，因为很少有判断需要重新拍摄（下图）。 Seam pop 是例外：它默认是一个门
（下面的“缝合流行门”）。

**显式设置阈值时才启用检查。** `--jolt-max` 和 `--head-step-max` 可以单独或同时设置。修复后的循环一旦超过所设阈值，命令就会报错 `video-loop: loop jolts — … regenerate the clip`。调用方可据此识别需要重新生成片段的情况。
使用 `--repair off` 时，程序直接裁切原始片段，按原始画面生成报告，并跳过阈值检查。报告会标明无法跟踪头部的帧，以免将缺失数据误读为平滑运动。

<a name="where-the-reference-bounds-come-from--46-takes-2026-10-03"></a>
### 参考边界来自哪里 — 46 拍摄，2026-10-03

八向 SD 设置，五个生成视图，专业和精简，四轮拍摄（46 个环路切割） 由
`video-loop --anchor motion-auto`，在第 2 节的
修复之前和之后在条带单元上测量。 其中11个由维护者评判：最后一组保留了9个，两个
拒绝了它们的移动方式——一个精简的侧面步行，每个步骤交替进行（它的兄弟姐妹是
“完全自然”），以及 Lite 后对角行走，其头部“跳跃”。

| 修复后 | MIN | P25 | 中值 | P75 | P90 | 最大 | 9 保持到达 | 2 拒绝 |
|---|---|---|---|---|---|---|---|---|
| JOLT 索引 | 0.055 | 0.178 | 0.212 | 0.243 | 0.260 | 0.414 | 0.414（PRO反向对角线） | 0.237（侧），0.196 （后对角线）|
| 头部横向步进，% | 0.18 | 0.43 | 0.68 | 0.83 | 1.07 | 1.71 | 0.68 | 0.27 （侧），**0.82**（后对角）|
|头顶线 步骤，% | 0.49 | 0.98 | 1.24 | 1.71 | 2.47 | 3.17 | 2.42(Lite Back View) | 0.75, 1.71 |

JOLT 指数的中位数为 0.258 (max 0.456) 和 HEAD 侧向 STEP 的
0.70 % (max) 2.88 %)：修复降低了两者。

Read:

- ** 头部侧向是分隔被判定的 take** 的唯一措施：每个保持
  保持在或低于 0.68 %，后对角线拒绝因其头部移动 0.82 %。
  参考 0.75 位于它们之间。
- **The Jolt index 不将它们分开。** 拒绝侧行走 (0.237) 位于保存的
  内 范围，以及保持专业后对角行走在此处读取0.414 — 0.4225 全尺寸剪切帧
  `video-loop` 本身读取（部分） 5)。 任何绑定在其下的任何绑定都将标记一个保持的拍摄，因此
  引用 (0.43) 位于保持的 take' 边缘，并且在该集合中没有标记任何内容。 像 The Side Walk 一样的交替 Jolt
  是该索引的一个已知缺失。
- ** 顶线报告，不边界**：从bobs后面看到的步行更多（保留的lite
  后视图到达 2.42 % %，因此一绑定会保留视图或仅通过
  步骤进入第一帧，与循环自己的步骤（下图）进行权衡。
- **why not gate by gate **：在参考范围内，46 次中有 18 次超过 1 — 30 个
  精简版，16 位中的 2 名，没有一个人保留。 lite的头像Pro的三倍左右摇晃，
  ，因此作为默认的门，它将重新拍摄关于每一个其他精简行走：与目标的对立面，在
  两次拒绝的强度。 界限一直是参考，直到判断更多的镜头。

<a name="the-seam-pop--a-part-held-above-the-head-swinging-on-its-own-beat"></a>
### seam pop — 一个部分在头顶上摆动，在自己的节拍上摆动

a 杖、旗帜或升起的长矛可以自行摆动，比台阶慢。 一个切割一个
台阶，然后在其他地方结束：身体在包裹处闭合，保持的部分跳跃。
接缝比例看不到它——它是一个区域测量，一根细杆移动了它通常的
步长的几个像素 - 并且头部的侧面被绑在上面，只有在跳跃大的时候才能看到它
绝对值。 看到它的是 `head.x`/`head.y` 的顶级带：在一个身体上握着比它的头高的东西
，那个带是它所拥有的尖端。

每次行走和运行循环的 `jolt` 携带 `seam_pop` (`repair.seam_pop`)，在环路上测量
plays:

| 场 | |
|---|---|
| `x`, `y` | 每轴上行：`wrap_pct`（其从最后一帧到第一个体高的百分比），`step_median_pct`（环路的 中值步长），`wrap_over_median`（中值上的包裹，中值一个像素的中值：像素下的一步是跟踪器的舍入）和`wrap_is_largest` |
| `pop` | 较大的 `wrap_over_median` 轴的最大步长是包裹； 0 未为 |
| `reference` 时，`pops` | 绑定 （**10**，`repair.SEAM_POP_REFERENCE`）以及`pop`是否超过|

- **only wrap，而且只有当它是最大的步骤时才是。** 问题是切割是否关闭，
  不是顶部是否移动：从 bobs 后面看到的步行和头发 重绘每一帧在循环内的
  和包装一样跳跃-因为要么包裹是普通的，`pop`保持0。
- **`--anchor motion-auto` 再次选择。** 搜索在其
  选择的帧上测量相同的东西（由分析翻译移动， `loop.wrap_pop_on`），仅限其首选。
  如果弹出，则测量每个候选者，在那些不弹出的那些中，它需要
  在通常的 15% 的最佳和最小 pop 内的分数 (`cycle.seam_pop`: `first_choice`、
  `applied`、`measured`、`unread`、`chosen`）。 保留一个不弹出的第一个选择，并且没有测量过它
  ，因此没有像以前那样切割一个没有这样的部分的环。 如果每个候选人读出 POP ，
  保留第一个选择（`why`），然后在
  切割之前读取每个 motion-auto 切割（“接缝弹出门”）。 一旦第一个选择弹出，持有的
  部分也会在其顶部下方读取，并且切割可能会长出两步长（“下面的“保持侧”）。
- **a cut top not readed 不是一个关闭的.** 顶带中没有任何内容的帧
  （一个尖端远高于其他部分 一帧）离开剪辑，无需跳转即可读取：
  记录的 `skipped`（为什么）代替 `pop` — `first_choice.skipped`，或在候选行上
  `seam_pop: null` 以 `seam_pop_skipped` ——并计入 `unread`, 除 `measured`.
  它从未被选中； 无法读取的第一个选择是保留的，没有任何超出它的测量值，
  和 `jolt.warnings` 表示无法跟踪头部。
- **a pop over the loop failure:** 一个pop超越边界的walk或run循环被拒绝
  （“缝合流行门” 下面）。 当大门拒绝时，POP 也不会打印为警告行
  ，并且不在 `jolt.warnings` 中：拒绝说明。 关闭大门，超过 10 的弹出是警告
  线路 `video-loop: 警告：剪影的顶部向上或向下跳入循环的第一个帧中……
  （超过 10 倍）：在头部上方摆动的部分在自己的节拍上摆动，并且在这个剪辑中没有关闭`in
  `jolt.warnings`，和以前一样。 a 侧身跳入第 0 帧，头部已经命名不是
  说了两次。 不再选择固定或 `--cycle periodic` 切割，门拒绝它。
- **THE BOUND** 坐落在步行之间
  一，在切割时和在源帧上选择切割。 合成
  `tests/video/test_loop_prop_seam.py` 的行者 — 每 24 帧的步数，每 61 帧的工作人员在其头顶上摇摆 — 在切割区域时读数为 12 到 18
  单独选择，在削减再次选择时为 0。
- ** 不看什么 see**: 一个永远不会到达顶带的保持部分（长矛持有的水平，一个
  剑在臀部）。 工作人员的下端，其顶部关闭，而竖井仍在摆动
  手在下面的手中被握住，在这个流行音乐后面。

<a name="the-seam-pop-gate"></a>
### 接缝流行门

接缝弹出门拒绝接缝弹出超过 `--seam-pop-max BOUND|off` 的任何行走或运行环路（默认为 10，现有常数 `repair.SEAM_POP_REFERENCE`）。 公制 `jolt.seam_pop` 测量轮廓的顶部带（头部或其上方的部分，例如手杖、旗帜或升高的长矛）从循环的最后一帧跳到它的第一帧，超过循环的中值步长。 （`pop`），跳跃修复后，在循环播放时读取循环。 正好在绑定的通道上弹出。 大门适用于切割按其缝隙比例控制的每一个行走或运行环路，无论选择何种切割（`--cycle fixed`，周期性搜索，`--anchor motion-auto`）以及是否修复运行（`--repair off`） 包括在内）。 当门拒绝时，故障线为 `video-loop: loop seam pop <pop> exceeds <bound> (<kind> length <L> frames from <start>): the top of the silhouette jumps into the loop's first frame up or down <percent> % of the body height, <ratio>x its median step — the loop does not close at its top; cut it where it does, or regenerate the clip`。 它将pop、bound、cut（种类、长度、第一帧）以及它的中值阶跃的距离和次数的次数命名为pop，上下跳跃，向上或向下and/or：每个轴的最大步骤是包裹和包裹在 绑定。 POP 也不是作为警告行打印的，并且从 `jolt.warnings` 中省略。

报告在每次行走或运行循环中获得 `seam_pop_gate`，在 CLI 摘要中打印并保留在失败报告中：

| 字段 | 什么 |
|---|---|
| `verdict` | `passed`, `refused`, `unreadable`, `off`, or `not-applicable` |
| `max` | 关闭时 `null` |
| `pop` | 流行阅读，或 `null` 不可读的时候 |
| `why` | 解释了为什么无法读取 `unreadable` 的顶部频带，或 `a pinned cut is gated by its pin` 用于 `not-applicable` |

- **检查订单：** 在接缝门和步进门之后检查接缝弹出门。 切割那些垃圾被他们拒绝，与以前相同的路线。
- **Unreadable 顶带：** 无法读取顶部频段的循环（顶带中没有任何内容的帧，例如 `a loop frame has no head to track`）： `seam_pop_gate.verdict` 是`unreadable` 和`why`，目前仍打印出无法追踪的磁头的警告行。 它永远不会安静地过去。
- **PINNED Clips:** 固定夹 (`--cycle pinned`) 未被其选通：其栅极是其引脚，如接缝比。 它的判决是 `not-applicable`，`why` 设置为 `a pinned cut is gated by its pin`。
- **禁用和 `--seam-max`:** `--seam-pop-max off` 关闭门：报告弹出，弹出超过 10 是警告行 `video-loop: warning: the top of the silhouette jumps into the loop's first frame up or down … (over 10x): a part held above the head swings on its own beat and does not close at this cut` 和以前一样。 旗帜 `--seam-max` 不抬起这个门。 一种 `--seam-max` 过去 2.5 提起步进门和固定切割的步数拒绝，因为那些读数与接缝比例读取的距离相同； Seam Pop 读取顶级带的位置，这是该系列中的一个度量 `--jolt-max` 和 `--head-step-max`.
- **PRE-CUT 检查在 `--anchor motion-auto`:** 切割之前，读取候选切割在门读取循环时读取，它们的帧将被校正 （`loop.corrected_cut`，一道修正接缝和POP：`loop.CutOnCells`）和检查包裹跳跃（`repair.seam_pop_of`），没有跳跃修复。 首先，在顶部波段再次选择弹出的位置后，搜索剪辑被读取； 在门将拒绝的地方，搜索顺序中的下一个候选（等效先切最早，然后其余最好的先）被读取，取出最多四个切割中的第一个（`local_cycle.SEAM_TRIES`）门没有拒绝。 门会拒绝所有四个的地方，第一个选择停留，门在环路上拒绝它。 这记录在 `cycle.seam_pop_gate`（`max`、`tried`、`applied`、`why`）中。 其次，在脚线选择的两个台阶的切割中，通过缝合门的切口被读取为流行音乐； 通过两个门的四个切割中的第一个，将 `pop`、`pop_gate` 和 `pop_skipped` 添加到 `step_count.seam_gate.tried` 和 `step_count.search`。 每次运动自动运行在切割之前都会校正搜索切割一次。
- **BYTE 用于字节标识和合成结果：** 带门关闭或门通过的任何地方，门变无剪切和无文件：循环文件是字节字节 以前的引擎给出，除了一个 `--anchor motion-auto` 切割，代替了大门会在切割之前拒绝的第一选择。 在立杆行走的合成测试中，尖端下降 11 像素的固定切割读取 11.0 的弹出并被拒绝，而 9 像素的下降读数为 9.0 并通过。 在`--anchor motion-auto`下，切割前的POP读数等于循环自身的读数（6.0每画一帧，5.0上两张） 弹出 0.0。

<a name="the-held-side--a-staff-that-closes-at-the-top-and-swings-below-the-hand"></a>
### 手持侧——在顶部关闭并在手下摆动

的工作人员在握住它的手臂上转动手臂，手臂摆动：一次循环，两步。 在
上的一步，它回到了顶部波段的同一个地方，以另一种方式移动。 在画腿的位置相似
搜索显示该步骤（腿部回到原位，近距离和远端交换），
切割一步长，关闭顶部 - `seam_pop` 无读数 — 而
手在包裹处摆动。 不切断一步长关闭这样的工作人员； 切割两步长——
循环——确实如此。

没有任何读取整个轮廓的东西自己都能看到它。 在没有固定部分的行走中
轮廓的外缘是毛发、手臂或脚，以及包裹处的局部跳跃 — 每排读数、
每行边缘、仅在薄部分上或作为重复一个周期 对抗两个——在一些
上读起来很高，没有工作人员的步行就像没有关闭的工作人员。 因此，保持的一侧被读取 **only 后面的
接缝 pop**：在搜索中的第一个选择在顶部弹出，顶级带发现
有什么东西被拿着，身体的哪一侧。

`repair.held_edge`，在搜索选择的帧上（由分析翻译移动，
`loop.HeldEdge`):

| 步骤 | 什么 |
|---|---|
| 侧 | 车身中心的一侧 顶带坐着，为弹出首选 (`repair.held_side`) |
| EDGE | 每排轮廓，其最外侧列在那一侧 (`repair.side_edges`) |
| 每行 | A 循环关闭，其中最后一帧是剪辑的帧，在其最后一帧是剪辑的帧，它的第一个剪辑框架在最后一个：这两个位置，以及进入和 在每个环中的每个步骤中（一个部分在它的位置，但在另一个方向上移动，它们的平均值在循环内的行中步幅中 - 0.5 的底板的身体高度百分比，至少一个像素 |
| `seam` | 行的第 80 个百分位数； 保持的一面 `closes` 下 **1.2** (`repair.HELD_EDGE_REFERENCE`) |

两边少于两个剪辑帧的剪辑没有任何内容可读：它是
`skipped`（为什么），计数在 `unread` 下，并且从不 选择。

`--anchor motion-auto`，一旦首选弹出（`cycle.seam_pop.held_edge`：`side`，`reference`，
`measured`、`unread`、`doubled`、`chosen`和`two_step`：

1. 在顶部没有弹出的候选人中，那些被占据的人：
   通常最好的 15%，然后是最小的保持接缝 (`doubled: false`)。 候选行携带
   `held_edge`（`null` 与 `held_edge_skipped` 无法读取的地方）。
2. 如果没有候选者关闭它：**WINDOWS 一个候选长度的长度**（每长度2L - 1到2L + 1
   对于候选长度 L，在每次开始时，剪辑都保持）。 候选人是一步； 这样的一个
   窗口是两个 — **one Cycle** — 的重复搜索确认，本身未见重复：
   三秒钟的剪辑不能显示两倍长的窗口。 一方关闭，其顶部
   不弹出（无法读取的顶部）被切割，首先保持最小的接缝
   （`doubled: true`）。 报告说它是什么：`cycle.steps` 是 `{"count": 2, "by": "held-edge",
   "step_lengths": [...]}` — the candidate lengths it is two of, each one step — `cycle.period_local`
   是它自己的长度（它被筛选为一个周期），`cycle.coverage` 说有多少
   第二个周期 剪辑超越它（下方“步进屏幕”），`cycle.seam_pop.chosen.steps` 为 2
   和 `strip.json` 说 `steps: 2`，设置对齐读取（第 4 节）。 `two_step` 记录
   尝试的长度和 `measured`、`unread`、`top_pops` 和 `closing` 的数量。 显式
   `--max-len` 是来电者在切割上的天花板并保持 1：一个窗口长两个长度是
   未读取 (`two_step_capped`: `max_len`、`lengths_over`），如果每个这样的长度都在它之上，
   根本没有读出两个长度。 该状态的默认窗口在这里没有天花板：没有
   `--max-len` 每个长度都被读取。
3. 如果没有窗口一或两个长度长关闭它，顶带的选择支架（如上），
   `held_edge.chosen` 记录其接缝，以及 `jolt.warnings` 和 STDERR GAIN
   `VIDEO-LOOP：警告：在
   轮廓右侧的包裹处，保持的部分没有闭合，其顶部下方：5.50 倍其行的中值步长 （超过 1.2）； 没有窗口一或两个长度
   long 关闭它 - 它在自己的 own`. Where `--max-len 的节拍上摆动，使窗口长度
   阅读，行结束`没有窗口长度长关闭它，和两个长度的长
   (47-49帧)超过--max-len 25，所以它们没有被读取`； 在计算步骤
   （`--steps`，下文）的情况下，`no window of the counted length closes it`。
   也说，无法读取的一面。

首选的首选这里没有弹出的内容：没有任何部分的步行
与以前完全一样被切割、编写和警告。

绑定位于关闭被固定工作人员的切口之间，并在其处向后摆动。 那个
的合成步行者 `tests/video/test_loop_prop_seam_held.py` — 每 24 帧向后退一次腿，一个工作人员
每48转动手 — 读取2.0 5.2 在每一个切割处，顶部关闭，
0 在窗口两步长； 随着员工的每一步都在摆动，它的读数为 0 到 0.5，
和切割保持一步长。 一个节拍下的一个工作人员没有一步或两个关闭（每 37 个
帧）每个剪切一步长，其顶部关闭读数为 4.25 或更多，没有窗口两步长
关闭：顶级乐队的剪辑支架，并被警告。

- ** 不见的东西**：顶部带的主体另一侧的保持部分（顶部
  带命名侧面），并保持 切割部分需要超过两步。 两步长的窗口
  需要夹子将其固定在两侧两帧：一个 30 帧步长的 3 秒剪辑中，
  很少启动。 头顶上方没有固定部分的一步切割是步进屏幕的
  （下）。 `--cycle fixed` 切割任何窗口（[LOOP 评论](loop-review.md)）； 两步切割使
  方式没有 `steps`，并且设置的对齐要求其计数。

<a name="the-step-count--two-steps-read-off-the-clips-crossings"></a>
### 步数 — 两步，读出剪辑的交叉点

步行周期是两步：左脚向前一次，右脚一次。 从侧面或
对角线看，左脚前方和右脚向前几乎是相同的轮廓，因此由
选择的切割在包裹处的形状如何匹配可以是一步（半步循环：一脚向前）或 三个
（包裹将更近的脚向后：一个踩到位）和一个行走，其搜索窗口不能
保持，或者其尾巴在自己的节拍上重复，被切断一步长或根本没有。 像素无法计算
步骤。 脚可以：每一步他们互相经过一次，**CROSSING**，以及覆盖两个
交叉口的切口，在行走本身的包裹处连接，是 一周期（`crossings.py`）。

`--anchor motion-auto` 读取所搜索的帧的交叉点并将其记录在报告
(`cycle.step_count`) 中，无论其剪切：

| 场 | WHAT |
|---|---|
| `mode` | `gap`：双脚分开（脚带最宽的间隙， `legs.FEET_APART`，至少有五分之一的框架：侧视图和对角视图）； `sign`：不是，脚带绕身体轴线说哪个脚更近（正面和背面） |
| `crossings` | 脚在搜索的帧中经过的地方（`read_from`：导入后）； 一对是中间片段的交叉点，但不显示 |
| `unconfirmed` | 帧 确认：由剪辑的第一帧或最后一帧切割的双脚并未确认，在第一面看到之前的帧，更改剪辑在|
| `step_range` | 视频本身的步长（交叉点间隔中位数），以及围绕该值乘除 √2 得到的范围 |
| `readable`, `why`, `alternation` | 无论剪辑显示其步骤：三个交叉点或更多，在符号模式下，一个倾斜的倾斜度（最多一步相连） **−0.7**, `crossings.ALTERNATION_MAX`) |
| `cut`, `search` | 被切割和像素搜索自己的切割（或为什么它没有找到），每个都带有 其`verdict`、`code`、`k`（涵盖的步骤）、`phase`和`ring` |
| `cycles` | 是否交叉标记周期：`asked`、`interval`、 `overlap`、`half`、`one`、`two`、`slack`、`cue` （`range`、`floor`、`swapped`、`one`、`says`、`why`； 视图；`one` 缺失，其中 `"alike"`；`says` 为 `"steps"`，`"alike"` 或 NULL），`bob` （`swing`、`rows`、`floor`、`twice`、`half`、`quarter`、 `says`，`why`；`says`为`"cycles"`或NULL），`cycles`（`true`或 `false`）、`unwitnessed`（仅在没有见证的情况下`true`）和`why`； 缺席的地方不问 |
| `stands`，`run_limit` | 间隙模式， 双脚在一起的时间比任何传球都长（超过 `run_limit`，√2 倍的中值运行 剪辑显示整个：整个或由第一帧或最后一帧切割），记录为成对的帧； 只有在有一个 |
| `chosen_by` | `search`（KEPT），`two steps` 计数），并在计数反驳其切割时再次搜索 (`searched_again`) |
| `declined` | 最好的两步切割，没有关闭和搜索的切割：它的 `cut`，`phase`，它是否通过门（`gated`）和它的 `seam` |

**COUNTING.** 每次交叉计数都是一 个剪辑显示的整体。 切割 s/L 播放帧 S 到
S+L-1，然后再次帧 S，其中剪辑本身播放帧 S+L； 包裹连接两个帧 剪辑
从未并排拍摄，因此环上显示的任何内容都不算作一步。 每一步，切割的
在包裹的两侧都在步进范围内（一个摊位，一个脚的站立，一个
STOMP失败它：`step-long`， `step-short`、`stand`、`head-stall`、`tail-stall`）； 步行阶段
（到目前为止的交叉点，加上步进的距离）以 k 步的距离超过切口，包裹连接了距离相距很远的阶梯的两个
点 [1/√2 − 1, √2 − 1] 步进 (`seam`)。 什么
剪辑不显示 - 一个有界的十字路口的中间，一个开放的步骤的另一端 - 在它的边界上尝试，
并且判断是每个值给出的一个值 (`bounds`, `open-count`）。 **two** 是 k = 2 的，
与循环播放的正好显示了两个交叉点 (`ring`)； **REFUTED** 是 k 步，每个
看到（`one step`，`three steps`）； 其他任何东西都是 **UNCERTAIN** 并且从不作为两个。 `phase` 是
的包裹方式是如何将行走的同一点连接起来的，帧中最差的。

**crossings 标记循环。** 在间隙模式（侧视图和对角视图）中，步数读取交叉
双脚在屏幕上相遇，采取一步的交叉间隔成为一步。 这是错误的，每次通过时，
脚都没有在屏幕上相遇：远处隐藏在近处的后面（从对角线后面的
看到），或者朝向或远离相机的一英尺步进或远离相机 （正面
对角线，正面视图）。 那里的脚每循环一次，发动机称为循环一步，和两个
步数是两个周期：一个循环是步行周期的两倍，然后在行走的
速度的一半旁边播放。 在判断任何切割之前，
`local_cycle.read_cycles(reading, distances, view=None, cue=None, cue_step=None, signals=None)` asks
是否交叉标记循环而不是步骤。 仅在间隙模式下询问它，在可读读取中，
并且仅在通道可以隐藏的地方（`reading.overlap` over `crossings.HIDE_SHARE`，0.5：看到的脚
在一次间隔的一半间隔）或给定剪辑视图的地方是
（`--view front|back|side|front_diagonal|back_diagonal`，默认为 none），不是 `side`。 从侧面
一步的腿上是一个轮廓，近似于一个循环，图片无法分辨； 因此，没有询问带有简短通行证的侧夹
或没有视图和简短通行证的剪辑（计数与
之前完全一样）。 `repeat_at(distances, span)` 测量夹子离自身的距离 `span` 帧：
每帧到一帧的平均距离，超过剪辑从一帧到下一帧的平均步长，
两个整个滞后的整个大约 `span` （没有一个 clip 在
之后的半个帧滞后下）。 它以交叉间隔的一半（`half`）、一区间（`one`）和两个间隔（`two`）读取。
图片通过了 `one < half` （一个 on 间隔 on 比 pose 半个间隔更近）和
`one <= two + CYCLE_SLACK` 的图片 （`CYCLE_SLACK` = 0.5 的平均步长：1 个区间 ON 接近于 2 ON）。
但图片与腿部绘制的任何地方的循环相同，因此图片
无法目睹间隔包含两个步骤。 脚踏线也不能半个间隔开启：一个
光线在屏幕上的距离上划分了两条腿的距离，因此步行
的脚步是它的步长，它的腿被拉了 同样，就像
行走一样，将其提示超过半个间隔开启，其另一条腿引脚； 一个只移动的提示（无视图阴影）对哪条腿的引线没有任何
的影响。 那样读，一个行走是它的台阶的步行道长被切割了一步，
计算了两个步骤：一个半周期循环，没有警告。 交叉点标记仅在见证人
显示无腿的情况下循环显示该间隔包含两步：主体的一行，其顶线
(`legs.strike_signals`) `top`，每帧一排）或其第一排（`legs.body_signals` `first_row`），
在屏幕上和脚上的间隔上下两倍，同一行 两个地方。
身体上升和下降一次，无论哪个腿，所以两个上升一个间隔是两步间隔。
`local_cycle.bob_word(signals, interval)` 读取车身的顶线减去其流量
(`off_flow(top, interval)`)，而不是原始线。 `local_cycle.off_flow(values, interval)` 返回 `values`
（每帧） 减少它们的流量：每帧减去其间隔的平均值（移动平均 1
间隔长，其两端 按帧的部分加权的帧 间隔覆盖），仅在
范围内保持间隔适合的帧（第一个和最后一个 `ceil(interval/2 - 0.5)` 帧丢失），以及
剩下的内容 减去它的最小二乘直线。 一个间隔的上升和下降一次或两次平均到
一个时间间隔没有任何东西，并且保持完整。 取出比间隔慢的流量：整个
它弯曲不超过一个立方（一个常数，一个直流，一个弧，一个立方），部分是缓慢的
摇摆 间隔时间长。 其记录：`swing` 是在身体中值
高度上剩余的线的范围； `rows` 是像素行的范围。 如果剪辑在一个间隔下方，因此没有留下任何内容：
`says` NULL，`why` 表示其顶行较少其流未被读取。 `swing` 位于 `BOB_FLOOR`
(`0.005`) 或 `rows` 在 `BOB_ROWS` (`2`) 下：`says` NULL， `why` 表示线的范围较小，它的流量是
在身体高度或 2 行的 0.5 % 下，因此它不会上升和下降； `half` 和 `quarter` 不是
读取。 以整个像素行读取顶行，因此向上或向下漂移的图片使行在
上下行时上下行，并且在间隔内舍入，较少其自身的平均值，保持在 2 行以下。
否则它会读取左行的相关半个区间（`half`）和一个区间的四分之一
on (`quarter`)，两者都具有 `crossings.correlation_on` （每个在
跨度上的两个整体滞后）。 它说`"cycles"`仅在`half`为`BOB_TWICE`（`0.28`）或更多而`quarter`为`-BOB_TWICE`时
(`-0.28`) 或更少：该线是因为它是半个间隔并打开四分之一，这是一个
上升和下降的间隔两次。 否则 NULL，`why` 给出两个值。
间隔的上升和下降两次是因为它是半个间隔并打开四分之一； 一步的鲍勃（一次间隔）
打开半个间隔； 任何剩余的流量（比间隔慢）都是在
的一半和四分之一的时间间隔上，因此它无法通过四分之一测试。 整个画面的摇摆是
大于鲍勃或更大，大约一到三个间隔，可以隐藏一个真正的鲍勃，然后
交叉路口停留在带有警告的步数（两个间隔，命名）， 不是一个周期。 它接下来读取 `edge`，
最低实行是帧的最后一行的帧数 (`legs.body_signals` `edge`)。 其中
任意帧是：`says` null，`why`：“它的最低行是{n}帧的{n}中的帧的最后一行：
脚可能会从框架上跑掉，而移动的画面不会被读出”。 最低的行是
框架，而不是脚的。 `local_cycle.twice_an_interval(values, interval)`：`values`（每帧）
其流量（`off_flow`），然后是平均次谐波的最小二乘拟合（COS） 和 sin
4 pi k / `interval`）和谐波一次区间（2 PI k / `interval` 的 cos 和 sin），k
从第一个开始剩下的帧数； 它以复数振幅
（其 cos 系数 i 乘以其 sin 系数）返回两次间隔谐波，在值的单位中：一条线上升和下降
a 行 两次间隔读取 a in in in 幅度。 在相同的帧上读取的行和
间隔在移动时减去。 没有少于 `BEAT_FRAMES` (`8`) 帧的地方。 无：
`says` null，`why`：“{name}的上升和下降两次，不对它的最低行和
上体读取 8帧少了流量”。 `{name}` 在每个 `why` 是线路的名称，来自
`local_cycle.TOP_LINES` = `{'top': 'its top line', 'first_row': 'its first solid row'}`, the `line`
`bob_word(signals, interval, feet=False, line='top')` reads. `local_cycle.own_beat(signals, interval)`
读取行（`top` 或 `first_row`）、最低实行（`reach`）和最低不透明行 (`sole`)
与 `twice_an_interval`。 线路的上升和下降对最低行的剩余部分（`less_lowest`，
线的最小实线行或更少是最低的不透明行，以较少的叶子为准）
变焦：中值帧放大 1 + `less_lowest` / 主体中值
(`legs.zoomed`)。 每个频段的 `zoom` 是指在
主体上测量带宽的宽度（以像素为单位）移动的距离，而不是假设其轮廓： 带侧向下直线向下移动的带
整个部分，一条带在顶部的带子，随着它向下而变宽（一个尖头，耳尖，帽子点）
少，一个带下没有一个点。 在其 `zoom` 为 `BAND_FLOOR` 或更多的位置可以看到一个频段。 每个
频段的 `beat` 是其宽度的上升和下降的间隔 (`twice_an_interval`)，以像素为像素向上和
向下。 `reads`，对于带的频段，是乐队的 `beat` 超过其 `zoom`（它的宽度的上升和下降与
间隔的两倍，以像素为单位和 向下，缩放移动其宽度的距离。 无论轮到它，它都被读取：
A 变焦与其提升的线同步移动带宽，但带子自己的部件在其上摆动
（手臂，斗篷）也移动它，与线相抵， 或四分之一的节拍，
Zoom 的部分没有从他们的角度讲述。 无论其轮到什么样的变焦都被取出，
的宽度与线相移动的带不会为剩下的内容增加任何内容。 `less`，对于带的带，是
线路的上升和下降的间隔是频段的两倍，缩放的间隔少于频带的数量：
`less_lowest` 次数 (1 - `reads`)，`reads` 为 1 或更多。 返回`beat`、`lowest`、
`sole`、`less_lowest`、`bands` （`{rows, width, zoom, beat, reads, less}`，每个频段：其行在
第一行，其宽度为中值帧和 `zoom`，像素中的 `beat`，`reads` 和
`less` null 没有看到带的地方），`less_bands`（最少的`less`，null，没有看到带），
`still_bands`（`reads`最多为1 - `BOB_SCALE`，0.4：它们仍然保持
节拍），`depth`和`whole`，身体中间的行的读数，以及`own`，
`less_lowest` `whole` 为真或未见波段，否则 `less_lowest` 和
`less_bands` 中较小。 没有一行没有读取的地方。 `depth` 是 `local_cycle.body_depth(signals, interval)`,
读取主体中间的行 (`legs.body_signals` `strips`) 上升
对底的上升和下降两倍的线段
(`over_feet`) 的帧数的两倍或更多的距离 它位于通往底部的
的一半或更多处，每组的条带在一个中间。 底部的条带，由
`need` 放大，适合顶部的一根，每个配合都以最适合的方式移动，以 12 分之一的步长
和至少半排，最多 `STRIP_SHIFT` (0.03) 的身体高度和至少
`STRIP_SHIFT_MIN` (3) 行。 它返回 `need`（这些帧的上升将是身体的
高度）、`risen`（以行为单位）、`rigid`（条带在多远） 顶部位于
立场）， `zoom` （离那一缩放了多远 `need`), `ratio` (`zoom` 的 `rigid`), `moved` （多远
变焦将条带在底部移动到多远，`zoom`可以移动到多远 tell) 和 `frames`（每组有多少个
帧）。 没有任何条带被读取，上升和下降是无，两个
框架下方的集合或顶部的框架不是更高。 `whole` 为 true，其中 `ratio` 为 `BOB_RIGID` (1.0)
或者更多，在它下为假，没有它被读到： 否 `depth`，或 `moved` 下 `STRIP_FLOOR`.
`STRIP_FLOOR` = `CUE_FLOOR` * `legs.TONE`，绘制颜色的一半步骤，约 0.00196，因为
`CUE_FLOOR` 读出一个提示：它在它的下方与那个缩放一样好，这两个中哪一个更适合
它的颜色四舍五入，它没有被阅读。 一个上升的身体整体携带这些行作为
他们是； 放大到上升的时间会更长。 他们阅读了车身自己的位置，其中该变焦适合
他们站立时的效果并不好。 手臂在带子上摆动，几乎没有碰到它们。 楼层
是 `BOB_ROWS` 和 `BOB_FLOOR` 中较大的人体中位数。 `less_lowest` 处于
的地方 `BOB_OWN` (`0.3`) 乘以 `beat` 和底板： `says` NULL，`why`：“它的最低行上升
并随之下降：最小行的上升和下降两次，间隔为 {x} 行 {beat}
({percent}; 至少 30% 和 {floor} 行)：图片随身体移动，身体本身不是
告诉它的。” 那么`beat`在`BOB_OWN`（0.3）乘以`less_lowest`的位置：`says` NULL，`why`： “它的
上升和下降的最低行：{name}在屏幕上执行两次间隔{beat}行，
{百分比}less_lowest} 左对着它的最低行（至少 30%），而身体自己的不是
的”：每四帧读取一次，一行在十二次的节拍中没有留下两次，间隔
为24，并且仍然相关 在那里，剩下的是所有最低行的。
没有看到频段的地方（`less_bands` null）：`says` null，`why`：“没有它的上身的带会显示
图片缩放：放大到 {name} 到其最低行
的间隔两次（{less_lowest} 行 {HEIGHT}），没有带宽移动 1 像素（最多 {最大缩放}：
与身体的缩放不是从身体自己的角度讲述的。” 然后`whole`是假的：`says` null，`why`：
“它的身体中间的行适合放大和它们适合站立：在顶部 在它的上升
中，它们位于 {zoom} 的底部缩放 {need}，{risen} 行的上升，以及 {rigid} 将它们作为
站立（{ratio}） 至少1）：图片可能随身体缩放，身体自己不是
告诉它”。然后，只有在 `whole` 为无的地方，`less_bands` 是 `BOB_OWN`
的最大值 (0.3) 次 `beat`、底板和 `BOB_SCALE` (0.6) 乘 `less_lowest` 次数： `says` NULL，`why`：“它的上部
主体的宽度随它而变化：缩放的幅度不如其波段 {a}% 到其低于其高度的 {b}%
top reads，{name}的上升和下降两次是 {x} 行 {beat} ({percent}), {ratio} 的
{less_lowest} 左对着最低行（至少 30%，{floor}行和 0.6），
身体中部的行不分辨（与移动它们 {MOVED} 的缩放程度 {STRIP_FLOOR}，或：他们
不读）：图片可能会随着身体的缩放，身体自己也没有被告知。”在哪里
`whole` 为真，记录并省略了 `beat` 在 `BEAT_STILL`（`1e-9` 行）下，
与顶线保持在屏幕上的主体保持一致 只有它的最低行上升和下降（一个身体
没有上升和下降，每步拉得更近，`{percent}` 现在读取
“{NAME} 保持静止” （`local_cycle._share`）。 测试是针对 `BEAT_STILL` 而不是零，因为
不上升和下降的顶线适合舍入，它在一台机器的 numpy 下为 0，在另一台机器的
非零值下是 0。 证人所说的不变； 之前，`video-loop` 在
A 分区上停在那里。 由于每个乐队的 `less` 是 `less_lowest` 次（1 - `reads`），因此这种保持捕获
每一个看到的在节拍上移动的乐队（其 `reads` over 0.4) 身体中间的行
不说：只有在每个乐队看到的节拍中仍然保持着的情况下，身体自己才被看到
剩下的仍然是 `beat` 的至少 30% 和超过地板。 否则 `says` `"cycles"`。 身体
在它的腿上起起落落，它的足部，最低的实行，在地上，将其
上身的带整个带，留下它们的宽度，并在它们的身体中间携带行
是。 图片上下移动的行与同一行中的最低行行，因此该行的左侧上升没有
。 放大和缩小的图片在提升线时加宽了每个波段，
到带轮廓允许的范围内，并将行沿身体的中间拉到更长的位置。 没有
带会显示变焦，没有任何东西告诉人体自己的缩放，没有任何东西是
目睹的。 在节拍上移动的带子（手臂在它上摆动，斗篷或图片
缩放），身体中间的行告诉两人分开的位置：放大到
上升适合整个上升的身体，比它所适合的要好，并且更适合与
主体缩放的图像。 在它们没有被读取的地方，没有任何东西可以从身体自己的缩放中看到图像，也没有目睹任何
。 一个带保持仍然只说该带中没有变焦显示：在
中绘制的头部更窄，图像放大仍然如此。 一个身体的上升和下降如此之少，以至于没有任何频段会移动像素
也不会从变焦中告知。 这两种情况不分开来： (a) 一张图片放大了节拍
，每个频段都与变焦拉在一起，因此每个波段都保持不动，并且行沿其中间
与普通变焦一样好（变焦） 至于上升在`STRIP_FLOOR`下移动它们：它的带宽
是在没有变焦的情况下整个腿部上升的上半身（在一张这样的图纸上测量，每个
在0.78 PX中的这样一个身体的带内），它被解读为身体自己的； (b) 上升和下降的身体
两次踩自己的腿：见证人躺在身体上，每步起起落落一次，这样一个
Body 读作两步，间隔为 1。 一个步行，它的手臂在节拍上摆动着
目睹了中间行的行列，一个身体上升了整个上升的身体，而不是在一个乐队的地方见证
看到在节拍上移动（它的 `reads` 在 0.4 上）并且这些行不知道； 一身平坦颜色的身体
它的中间没有可读的条带，乐队决定。 在没有步行的地方，它的过境点会停留
在台阶上，或者它的切割被保留，无论哪种方式，它都没有被作为一个未命名的循环分发。
`legs.body_signals(frames)`：`bands`（每帧，每个波段的平均宽度，以像素为单位，以像素为单位，在同一
行中读取的行数， 剪辑的中位身高），`band_rows`，`median_frame`（体高最接近夹子中值的
框架的alpha），`edge`，1 其中最低的实行是帧的
最后一行，否则为0，`sole`，具有完全不透明像素的最低行（alpha `legs.OPAQUE` = 255），或
最低实线行，框架没有，因为在脚下绘制的半透明阴影对
腿的读数（alpha 128 或更多）进行实心，绘制在屏幕上，停留在图片中 移动，因此每隔两次摇动一次的
图片将被解读为身体自身的上升对抗它； 脚是
绘制的不透明并随图片移动。 它还返回 `first_row`（每帧，第一行）和
`strips`（每帧，身体中间的行数：`legs.DEEP` = 0.7 的中值高度从
第一个实线行，`legs.STRIP` = 0.12 的该高度的实体像素的平均列的两侧
他们，每行的平均预乘颜色和平均覆盖，按行的形状逐行 4，值 0..1)。 也没有
记录在任何报告中。 `signals` 是框架' `legs.strike_signals` 与 合并
`legs.body_signals`; 人体的中值高度是中值 `signals["height"]`。 只有步数
见证读取它们：`loop.read_steps` 将它们合并为它传递给 `local_cycle.read_cycles` 的信号。
`legs.strike_signals` 不变，因此循环报表的 `gait.silhouette.signals` 不变。
的脚提示只能拒绝循环（`local_cycle.cue_word(cue, interval, step=None)`）：
`legs.shade_cue` 从侧面或对角线， `legs.depth_cue` 从正面或背面，每帧。 一个线索
，其范围在剪辑的范围在 `CUE_FLOOR` (0.5) 中绘制的步骤 (`legs.TONE` of luma, 或
人体中值的一行像素行不动：它说`"alike"`，它的相关性不读取
（`one`缺失），并且 `why` 给出了它的范围和步骤。 否则，它的相关性一区间（`one`）
用 `crossings.correlation_on` 读取（移除趋势）：提示表示 `"steps"`
interval on（相关在`CUE_SWAPPED`，`-0.2`，或下：另一条边导线，所以区间
是一个步骤）； 否则为 null （`why`：它不会打开 1 个间隔）。 它不再读取其
相关半个间隔开启，从不说`"cycles"`。 在没有视图的情况下，根本没有读取任何提示：不再读取脚两半的
阴影。 在图片经过的地方，视图的提示首先被检查
：哪里说 `"steps"`，`cycles` 是假的，计数是（两个步骤）， `why` 表示 View 的
脚线在那边翻转：另一条腿引出一步，没有发出任何警告。 在其他地方，Bob 说
`"cycles"`，`cycles` 为 true，`why` 表示所在的线（其顶线或第一行实行）较少
其流量在屏幕和脚上的间隔上升和下降两次（其 `half`，至少
`BOB_TWICE`； `quarter`，最多在屏幕上`-BOB_TWICE`），身体自己（{own}行{beat}行离开
，对着它的最低行和上身{share}；至少 30%)：每隔两步，双脚相遇一次
循环。 否则 `cycles` 为假，`unwitnessed` 为真：十字路口停留在台阶上，从侧面看；
`why` 没有任何读出腿的时间间隔的两步（鲍勃的
拥有 `why` 在括号中，或“无顶行读数”）：一个步骤绘制为一个循环，就像从侧面一样，和
过境点标志着台阶； 和环路的警告（`jolt.warnings`，来自 `local_cycle.step_verdict`）的增益
这条线（`s/L` 是剪辑）：
一旦一个循环绘制它，但没有任何内容可以看到它（<the bob's why>）：它的交叉点是
算作步长，如从侧面”
`s/L` 是一个循环（`cycle-unwitnessed`）。 在图片失败的地方，`cycles` 是假的，`why` 说
交叉标记步长，`cue` 和 `bob` 都没有记录。 它们标记循环的位置
两步间隔（`Reading.mark_cycles`：`per` 2，`step` 一半间隔，`step_range` 减半）：
切割一区间长为两步（一周期），并采取这样的方式（`steps: {count: 2, by: crossings}`）
书面）。 在 `cycle.step_count.cycles` 中记录：
`{asked, interval, overlap, half, one, two, slack, cue, bob, cycles, unwitnessed, why}`;
`cue: {range, floor, swapped, one, says, why}` （仅有视图；`one` 不存在，其中 `says` 为 `"alike"`；
`says` 为 `"steps"`、`"alike"` 或 NULL）； `Bob：{摇摆，行，地板，两次，半，四分之一，边缘，身体，说，
top_line，脚，为什么}` (`half`, `quarter`, `edge` (frames whose lowest row is their last) and `body`
在地板下； 在剩余 8 帧以下的情况下，`body` 也没有； `body` 为 `{beat, 最低, 鞋底,
less_lowest, less_bands, still_bands, 自己, 频段: {行, 宽度, 缩放, 节拍, 读取, 读数, 少}, 深度, 共享, 缩放,
最少， scale_least, band_floor}`: `分享` = `拥有` / `击败`, `规模` = `less_bands` / `less_lowest` (`分享`
和 `scale` 读取 0.0，其中它们被分割的值在 `BEAT_STILL` 下，NULL 没有看到带），
`depth` NULL或`{need, risen, rigid, zoom, moved, ratio, frames}`（`local_cycle.body_depth`；`need`，
`rigid`、`zoom` 和`moved` 四舍五入，`risen` 至 2，`ratio` 至 3：A 措施，记录 作为另一个
测量值为），`least` = `BOB_OWN`，`scale_least` = `BOB_SCALE`，`band_floor` = `BAND_FLOOR`； 其他
值四舍五入到 0.01； `top_line`，这样说的线路，只有在它说`"cycles"`的地方； `feet`，相同的
记录读取它的脚（使用`over`，它被读取的行，`reach`或`sole`），它的 `says` 和
`top_line` 与屏幕相同； `why` 缺席，它说 `"cycles"`； `says` 为
`"cycles"` 或 NULL； 没有钥匙告诉假的权利）； `unwitnessed` 仅在
目睹的情况下才为真； 不问的地方不在。 `cue` 和
`bob` 仅在图片经过的地方记录。 同样的读数用于搜索的切割
(`--anchor motion-auto`)、固定切割
(`--cycle fixed`、`fixed_count`) 和 循环播放时循环（`ring_steps`，告诉剪辑的 `cycles`
，因为单独的循环太短而无法读取两个间隔）。 `video-set` 传递每个项目的视图。 在
合成步行者`tests/video/test_walk_steps.py`上的合成步行者（一旦
踩到脚底，除非保持不动或拉到整个地面，否则身体会以3 px上升和下降的方式上升和下降；
被切割的步行者在身体两侧摆动手臂：每只手臂 8 像素 任意一种方式的身体中部
（`ARMS_IN` 在测试中），身体的两侧分开 28 px，因此上半身的每个带都会移动
仍然保持在节拍上； 通道的其他步行者以 16 像素的速度摆动他们，经过身体的
侧面），从后面看到的步行者的远脚隐藏在近一处（两英尺以上的
间隔）有一个步行者 20 帧的周期为 20 帧，三张 24 帧，17.5 和 18.5 帧的周期：其顶部
线每隔上升和下降两次； 切割一个周期（在一帧内），`cycles` True，`steps` 2；
没有视图 没有读取任何提示。 同一个步行者的远腿与近一（腿相同），没有
视图和 `--view back_diagonal`，仍然被切割一个周期（视图的提示表示 `"alike"`，其中 没有
更拒绝，鲍勃目击者）。 前对角行走者，其近脚向
摄像头迈出，将远一的距离（脚下的两分之二连结），循环16和18帧：使用
`--view front_diagonal` 切割一周期（16、18 帧）； 它的脚线在地板上移动，不会
翻转 1 个区间（`says` null），其顶线每间隔上升和下降两次； 没有
视图 没有像以前一样被切割（32、36 帧：两个循环）。 从后面看到的行者（17.5
on Ones；无视图和`--view back_diagonal`）和前对角行走器（16，`--view front_diagonal`）
被抱住身体的顶线仍然没有上升和下降（线左（少它的流量）
范围在身体高度和以下的 `BOB_FLOOR` 范围内 `BOB_ROWS` 行）：两个间隔（两个周期），
`cycles` 假，`unwitnessed` 真，并警告命名切割。 从远处看到的步行者
脚隐藏（17.5 上，看不到）和近脚走出的前对角步行者（16，
`--view front_diagonal`），腿上起落3像素，双臂摆动16 px
身体中部，越过其两侧（上半身变宽并缩小两次间隔）
手臂摆动的带子，被切割一个周期：Bob 说 `"cycles"`，它的 `body.scale` 在
下 `0.6`，其最大频段 `reads` 超过 `0.4`，其 `body.depth.ratio` 至少为 `BOB_RIGID`
`body.depth.moved` 至少 `STRIP_FLOOR`。 行走者测试见证，或切割的目击者
读取一步，它们的手臂在身体中间摆动 16 像素，超过其
侧面（十九个表格， `PAST_ITS_SIDES`），读作双臂伸入双臂的步行者： 无
是一个无声的半周期。 一个人的脚每一个循环相遇一次的步行（步行者的远处隐藏的步行者，18.5 框架在
上，20 对，两人两人，24 对； 17.5 和 20，无视图和
`--view back_diagonal`； 近脚走出的前对角步行者，18，`--view front_diagonal`；
步行者的远脚隐藏，腿都一样，沿着弧线和立方体携带； 同一个步行者在夹子上方的脚上转了 15
度）被切割了一个周期。 Wide Walker 与
（`--view side` 和 `--view front_diagonal`）相距 46 帧，有目击者，没有任何名字。 按选定，
命名（`cut_witness.held`，警告）：23 帧上的滑动脚 `one step`，30 帧
`one step` 用于跛行，23 没有字表示步行者在图片上的阴影上静止不动
每步摇晃两次，以及一个没有字的循环在图片上摇摆一次或 慢一点。
侧行者，其两步是一侧的轮廓（46 帧周期，近距离和远端音色或四个相隔），通过
简介，不要求无视或使用 `--view side`，并且是 切两步（46 帧） 像以前一样，
见证，没有任何名字。 同一个46帧的步行者拍摄的前对角线，它的远腿四声离
近一个，用`--view front_diagonal`询问：图片通过，但脚提示翻过1
间隔开启（`says: "steps"`）：两步，46帧，见证，无名。
相同的 46 帧步行者的双腿拉动（手臂仍然有四个音调），用 `--view` 设置为
`front`， `front_diagonal`、`back`和`back_diagonal`：图片通过，提示说`"alike"`，
的顶线上升和下降 一次间隔（一步），因此其 `half` 相关性为负：无
见证、两步、46 帧、`unwitnessed` 和警告。 同样，它的腿同样被绘制，
每条腿的宽度是两倍（线的两侧为 10 px），因此双脚在
的间隔中可以看到在一起，每次传球的间隔都可以隐藏起来： 查看和`--view`设置为`side`，
`front_diagonal`和`back`：两步，46帧， `unwitnessed`，警告； 在视图中，提示说
`"alike"`，没有视图没有读取任何提示。 屏幕上固定的灯光照亮的宽阔的行走器，右侧较轻的
（脚部最多 12 个音调），无视的询问，`--view` 设置为 `side`，
`front_diagonal` 和 `back_diagonal`：脚的阴影随着它们的距离而移动，
转动超过半个间隔； 没有目击者：两个步骤，46 帧，警告。 同样的步行者（腿
5 px) 腿向前摆动时提起 6 像素，并在屏幕上固定的灯 不同顶部
到底部（12 音），用 `--view` 询问 设置为 `front`、`front_diagonal`、`back` 和 `back_diagonal`：
提示随摆动移动 并打开半个间隔； 没有目击者：
46 帧，警告。 宽行走者远远地四音（一个通行证可以隐藏）：使用
`--view side` 或 `front_diagonal` 提示超过 1 个间隔 (`"steps"`)：两步，46帧，
无警告； 没有视图 没有读取任何提示，没有任何目击者：46 帧，`unwitnessed`，警告。
宽阔的腿部（46 帧循环，每 23 帧交叉，一个传球可以隐藏），抬起和
整个画面沿着一个平滑的圆弧 24 像素深，并且它的身体保持不动，沿着
无论哪种方式，沿摇摆 12 像素、长 4 个间隔（92 帧）和在夹子上的斜坡 24 像素下弧，
每三帧一行：每帧切割两步，46帧，带有`unwitnessed`和警告。 为了
Bobbbing Walker 它的 `half` 是 `-0.28` 或更少（少它的流量，它的线路每隔一段时间就会起伏）；
对于它的 `rows` 仍然是 `BOB_ROWS` 下的一款。 在此更改之前，四种中的每一种都被剪掉了
一步，数了两个，没有任何警告这么说。 从后面看到的步行者的远处隐藏在
近一（循环17.5框架，双腿绘制），沿着弧线和立方体携带：切一个
周期； Bob 说 `"cycles"` 的 `quarter` 为 `-0.28` 或更低。 从后面看到的沃克
远脚隐藏在近一后面（一个循环 20 帧，两张两张，24 张，17.5 和 18.5
帧上的帧）也有`body.share`至少`0.3`，`body.scale`至少`0.6`，`edge` 0，每个频段
see still on the being on the beating （`body.still_bands` 等于看到的带数），它的 `why` 将
命名为身体自己的。 步行者从远处的脚背后看到的步行者（循环 17.5 框架，看不到）和
近脚走出的前对角步行者（循环 16， `--view front_diagonal`)，他们的身体
上升和下降两次间隔 整个脚，脚和所有：切两个区间，`unwitnessed`，
警告； BOB的`half`是`0.28`或更多，`quarter` `-0.28`或更少（仅顶线上升
并下降 两次间隔），其 `body.share` 在 `0.3` 下，其 `why` 表示其最低行上升
并随之下降。 宽腿的侧行者（46帧循环，每23个
帧穿越台阶，通过可以隐藏），保持静止或在腿上一步一步地上升和落下，图片摇晃
上下 3 px 上下两次 (dy = round(3 sin(4 pi k / 23))): 两步, 46 帧, `unwitnessed`,
警告； 保持不变，它的 Bob 的 `half` 是 `0.28` 或更多 `quarter` `-0.28` 或更小，其 `why`
说它的最低行随之上升和下降。 从后面看的行者（17.5，上升和下降两次
在其腿上有一个间隔），它的框架在鞋底行切割，因此最低行是每帧的最后一行：两个
间隔， `unwitnessed`，警告， `edge` 超过 0 和 a `why` 命名框架的最后一行。 读完
绘制的框架 `legs.strike_signals` 和 `legs.body_signals`, 五个不起起落落的步行者
腿上的间隔两次（宽腿一样的一面） Walker, interval 23, 保持静止, 携带整个
一步一步，或者在它的腿上起伏一次；从后面看的步行者，腿
同样，间隔 17.5，保持静止或携带整个上升和下降间隔两次），每个间隔向上移动
并按整个图片 3、6 或 12 像素，无论哪种方式 d/4, d/2、D 或 2D 帧（D 其间隔）
在四个阶段：没有见证。 其中三个（侧行者保持静止并在其腿上，步行者
从后面保持静止）放大和缩小 0.5，1、2 或 4% d/4、d/2 或 D 帧关于
的脚、中部或头部，在两个阶段：没有见证。 Walker 头部平坦，
圆形，尖或有耳朵（静止或在腿上一步一步地站立或起倒），放大和缩小
4 % 无论哪种方式，每季度或整个循环的脚、中间或头部的图片（11.5、
23 或 46 帧）：没有见证两个步骤 一步间隔(23帧)，或一步的切割，表示
为一或两个周期，也不是两个循环(92)的切割。 宽阔的行走器保持在其
腿上，无论哪种方式都放大和缩小4％的脚每步（每个11.5框架），
的头部画得更窄 随着图片的放大（因此，屏幕上的带子在屏幕上保持不动）
和它下方的身体在节拍上摆动：要么是它的躯干，其半宽度可以摆动 4 像素，
四分之一的节拍关闭变焦，与它或对抗它； 或 13 行深绘制的更窄
随着图片的放大，在
缩放之前，无论哪种方式，在变宽和缩小 4 px 的斗篷上缩小了 4 个像素。 通过循环，没有任何东西见证它（`unwitnessed`，警告），它永远不会被切割成 23 个
帧（半个周期），未命名为两个步骤； 以 23 帧的间隔读取其帧，其顶行
间隔上升和下降两次（`half` `0.28` 或更多，`quarter` `-0.28` 或更少），至少一根
仍然保持在节拍上，没有目睹，`why` 命名上半身的宽度。 以 16 帧的间隔读取
绘制的框架（128 帧）：在第 140 行种植的脚上的一列 20 px 宽，
的顶部上升和下降 3 行 两次间隔，它的表冠（11 行）和
下方的列保持不动，它的肩膀（表冠下方的 41 行）变宽和缩小 2 px
的四分之一 节拍：看到五个乐队，一支保持在节拍上，四次在
上移动； 没有目睹，`why` 将上身的宽度命名为。 侧行者在
上起伏一次（它穿过它的台阶），运行：两个鞋底从
在身体高的情况下接地； 无论哪种方式，仍然或在图片上移动 6 像素，每个 d/2（两个阶段）或
每个 D 帧：从未见证过。 侧行者从后面绘制的视线或对角线画脚，
每个鞋底最多可达 6、12 或 24 像素，脚向后，脚向前抬起 8 像素
（最低的行是种植的脚，通过它的台阶滑下屏幕）； 仍然，或在图片上
每个 d/2 帧移动了 3、6 个（四个阶段）或 12 px，或每个 d：从未见证过的 6 个像素。

** 双脚的绘制顺序。** `legs.feet_order(frame)` 读取顺序 a 帧绘制它的两个脚。
`ground` 记录了 `legs.CONTACT` 内的每一行实心像素的第一列和最后一列（0.005 身体的
框架的最低行的高度，至少一行），以及 `height` 记录身高。 看到脚
`apart` 当脚带（最低 `legs.FOOT_BAND`, 0.08，在其最宽的空运行处的高度）部分，以及
至少跨越高度的 `legs.FEET_APART` (0.02)。 分开的地方，`depth` 测量的是多少
行，右脚的最低实行比左侧绘制，`left` 和 `right` 分别记录 脚的
联系列在 `CONTACT` 内的自己的最低行，`sway` 记录该
中部的右侧有多远，运行上半部分的平均列 身体撒谎。 从前面、后面或对角线，靠近观察者的脚
被绘制得更低，较近的脚每步向两侧移动一次，一次循环两次。 计算
交叉间隔或切割时，这些变化说明了它容纳了多少步。 视图的标签不是它的，
，因为生成的步行标签可能是错误的：剪辑必须显示其两侧的脚是它的两条腿，或者
没有目睹任何东西。 在其门之前，`local_cycle.order_word(order, span)` 排除了
(`local_cycle._off_ground(order)`) 的每一个其脚被读取但其两侧的任何一帧（其 `left` 或
`right` 联系列） 任何帧中的最低行（`ground`，在
上运行）的任何列都没有任何列 剪辑，将这些框架视为分开看待。 一只脚在地面上画
步行站立； 尾巴的尖端伸入脚带的尾部带，将带分在与
双脚的最宽缝隙处，将脚拉到侧面的下方，并再次返回，侧面的变化
没有脚制造，这可以算作一个整体的半个周期，以前只有随后的大门偶然抓住了它。
将脚抬高到没有任何东西的立柱上，这些框架都被遗漏了； 然后，该订单读取的
帧更少，再也没有了。
`local_cycle.order_word(order, span)` 通过一系列
门测试跨跨度的帧：至少 `legs.FEET_APART_SHARE` (20 %) 框架； 深度的
摆动（第 10 到 90 个百分位数）必须至少达到 `ORDER_ROWS`（2）行和 `legs.REACH_MIN`（0.015）
高度，或脚绘制水平； 读取每帧的下侧，其中一只脚至少是
秋千（至少一排）较低； 侧面没有变化的侧面可能有下脚的接触，而另一侧的
侧的触点在共享或触摸柱子后，将一只脚从一侧滑到
从侧面看的其他； 站在最低排的任何东西都不能沿着它滑动 `ORDER_TRAVEL` (0.8) 的
英尺的中位距离或更多（`_travel` 跟随每个运行帧到帧，而它正好触及一次运行
，从重新开始运行或部分开始； 和上身的摇摆（第 10 到第 90 个百分位）
必须保持在 `ORDER_SWAY` (0.5) 下方的倾斜度才能拉出那么多的脚 下部（
摆动时间 `ORDER_REACH`，0.75，高度，超过脚的距离），因为在其
脚上摇摆的画面画了一个 脚低，然后另一个。 然后至少需要进行三个更改，并且它们在
跨度上的速率（跨越平均距离的跨度）必须落在 `ORDER_SLACK` (0.2) 内的二、四或一的范围内，
没有两个变化的平均值（`ORDER_WORDS`），给出 `"two steps"`、`"four steps"` 或
`"one step"`，或`why` 为空。 该记录保留了`apart`（将这些帧保留后看到的帧份额
），`swing`，`floor`， `changes`、`slides`、`spacing`、`travel`、`sway`、`tilt`、 `per`、`says`、`why`和
`off_ground`（保留的帧列表，仅在剩余任何帧的地方存在 出）。
不从侧面读取（`--view side`，
`local_cycle.SIDE_VIEW`），其中双脚的前脚和后脚而不是两个
腿。 在 `local_cycle.read_cycles(..., order=None)` 中，`video-loop` 传递 `order=[legs.feet_order(f) for
帧]`。 在脚提示被拒绝和身体的话之后，身体没有见证两步间隔
，并且命令说 `"two steps"` 在交叉区间内，交叉点标记循环： `cycles` 为真，
`why` 记录到较近的脚改变侧面 `<per>` 乘以间隔，夹子的两侧
两条腿（无一根滑到另一条，上身摇摆`<sway>` PX的`<tilt>` 倾斜将
需要）： 步一隔，双脚每周期相遇一次。 记录保存为 `cycle.step_count.cycles.order`。
在没有见证的情况下，`why` 添加了命令自己的原因（“脚的顺序不是从侧面读取的”
从侧面）。 一只脚在屏幕上相互通过的对角步道，一只脚总是拉得更低，
其他在两侧经过它的其他人，显示出与侧行道相同的变化（在身体下方滑动的种植脚
经过另一个），命令没有见证它：它的十字路口停留在台阶上，或者它的切割被保持，命名。 一面
走路永远不会在顺序上阅读，并且阅读哪个脚在屏幕上的前面没有在这里完成。
作为一个指定的限制，一条挂在柱子上的尾巴仍然被解读为脚； 之后的大门
阅读（滑动检查，地面行驶，上身的摇摆）是它的固定方式。

** 选择切割。**

- 夹子没有显示它的脚步（没有看到脚，没有腿的身体，一个不翻身的瘦肉，在下面
  三个交叉点：搜索的切割被保留在搜索切割它，然后像身体的词一样
  每隔一个剪辑（见下面的“切割证人”）； 记录 `cycle.step_count` 和 `cycle.cut_witness`。
- 搜索的切割是 **1.5** 相位中的两个帧 (`crossings.PHASE_TOLERANCE`)：保持，每个
  图像和框架，因为搜索仅将其剪切。
- 否则切割是涵盖两个步骤的切割之一 - 任何开始，计数允许的任何长度，
  在明确的 `--min-len`/`--max-len` 中 状态的窗口、夹子的一半或步态
  后备的天花板（步行比窗户慢两步长）。 那些同相的，如果有的话，是
  在包装中读取的：切割的最后一帧和第一帧的流出（第2节“流读”，在
  上，它的帧移动了 在切割时，请阅读一次：
  `repair.clip_flow_states`，`repair.ring_scores`），顶带的跳跃（`repair.seam_pop`，“接缝”
  弹出“下面）和包裹切割的步骤（`ratio`，接缝门保持一个环）。
  其顶部不弹出的相位，其`ratio`最多为接缝门的**2.0** (`--seam-max`)
  两个接缝帧均在 **3.0** (`repair.FLOW_LIMIT`) **0.5**最平滑
  此类剪辑 (`local_cycle.SEAM_FLOW_BAND`) 是在包裹中最接近剪辑自己的方式
  （`closure`，作为计数切割）； 没有经过的地方，先是同相，然后是平静的顶部，然后是流动
  限制，然后是接缝门，然后是最平滑的接缝（`method: observed-two-steps-v1`，`cycle.candidates`
  排名，`review_recommended` 没有通过时）。 前四个 (`local_cycle.SEAM_TRIES`) 中的第一个
  门将通过其接缝，在门读取之前阅读它
  （`loop.seam_on_cells`：切割按原样校正，其包裹在分析步骤上
  缩略图； `step_count.seam_gate.tried`）：修正一次切割可以在其包裹中留下跳跃
  没有阅读剪辑显示。 对于脚交叉选择的两个步骤的切割，一个切口
  Seam Pass the Seam Gate 现在也被读取为它的流行音乐：在前四个剪辑中，第一个两者都
  Gates Pass，Search自己的Cut仅在通过它的地方，
  `step_count.seam_gate.tried`行和`step_count.search`增益 `pop`、`pop_gate`，以及
  不可读的地方，`pop_skipped`（上面的“缝合点”）。 每个读数都是一个完整的修正，对
  锚点的六次精细搜索，并再次校正了切割，因此尝试所有四个的门都可以纠正五个切割；
  搜索一次读取一行位移，一次补丁的值（[loop
  评论](loop-review.md#explicit-xy-motion-correction))。 一个自己节拍的部分——一条尾巴，一个法杖——关闭了
  两步，每一个都带有跳跃的包裹：第一个是切割的，还有两步； 在门
  将拒绝其包装的情况下，其旁边的帧由剪辑的帧重新组成一个周期（[The
  重叠） wrap](#the-overlapped-wrap--a-part-on-its-own-beat-that-no-cut-of-two-steps-closes),
  第 2 节），接缝门说明是否关闭，就像任何切割一样。
  像素搜索的重复规则不问：腿上的一个部分——一个单独的节拍的尾巴——
  自己重复，它的接缝是流动修复的（第 2 节）。 `step_count.repeat` 记录了
  搜索的单词，它会拒绝或通过没有门的切口是一条警告线。
- 一个搜索的切割不会反驳——两个异相或不确定的——它自己的接缝
  门通过（`step_count.search.seam`）仅让位于两步削减 关闭：
  经过上述大门的切口之一（相位，其顶部平静，其在台阶的接缝门中，其接缝在
  下的流量限制），其接缝通过门。 无效的地方，保留搜索的剪切，每张图像仅作为
  搜索来剪掉它（`steps`写在两个位置），`step_count.declined`命名为最好的
  两步切割，其相位，无论是通过大门和接缝，都带有一条警告线。 播放
  的切割 a 剪辑显示的步骤不均匀，或其自身节拍的部分没有关闭两个步骤，否则
  交易一个循环，以换取一个接缝门拒绝的环路。 搜索的切割也拒绝了
  ——两步切割的包裹可能被重叠的包裹（第2节）封闭——
  也是一个计数反驳的，一个 步骤或第三步，每个都看到； 接缝门说明环路是否通过。
- 片段显示了它的步骤，但没有两个：搜索的剪辑，除非计数反驳它 - 然后
  搜索再次运行拒绝交叉点反驳的内容，并且没有找到每个的搜索
  拒绝了窗口的计数 (`cycle.candidates[].step_count`)，那些交叉口反驳的。

两步切割记录 `cycle.steps` (`{"count": 2, "by": "crossings"}`) 和 `strip.json`
说 `steps: 2`：`video-cycle-align` 将其返回的半路读取为步骤（第 4 节）。 步骤
屏幕仅在计数不存在的情况下有其单词：其像素怀疑保留为
`pixel_suspect`、`suspect` 假。 给定的计数 (`--steps`) 是搜索切割的单词，并且不要求
交叉点。

** 切割的见证。** IN `video-loop --anchor motion-auto`（搜索周期的步行或跑步：`--cycle auto`
或 `periodic`），在步进计数（`loop._by_steps`）选择切割和切割之前，
`loop._witnessed(cycle, frames=...)` 选择的切割 s/L 到身体的单词，无论选择哪种方式：
像素搜索的切割，剪辑的交叉点的两步，读或不读的交叉点； 它不适用于给定的
计数 (`--steps`)、固定切割、`--anchor none` 或任何不是行走或跑步的状态 (motion-auto 拒绝)
那些）。 需要这种见证，因为腿在一步和两步上一样循环； 交叉点读出
脚，通过他们的台阶向下滑动屏幕（作为从后面的视图或对角线绘制一只种植的脚），
或在移动的图片上从脚下的阴影中移开，数半步或四分之一 步骤； 而
脚下的阴影可以让步数没有脚来阅读，在没有任何名字的情况下分发搜索的一步。
`local_cycle.cut_word(signals, length)` 读取身体的字，`local_cycle.body_word`，
两个地方的一行 `local_cycle.CUT_LINES` = `{'screen': 'on the screen', 'feet': 'over its feet'}`：
屏幕上的线，减去其流量（`bob_word(signals, L)`）和脚上的线（`bob_word(..., feet=True)`，
） `local_cycle.over_feet`，取线最少的实线，`reach`，或更小的不透明行，
`sole`，以较少的上升和下降两次 一个区间；每个 `why` 将其命名为“{name} over
其最低 {solid|opaque} 行”）。 仅在屏幕上，一个头部在一步中升起两次的头部
读作两步，脚不会在它们上面留下这种上升和下降； 仅在脚上，两只脚的
高度，轮流摄入，读作身体的高度，屏幕线就没有。 价格是
设计的：一个只在一个地方出现的起伏的步行道没有见证。 一幅上下摇摆的图片
一次切割或减慢的流出，流出的流出整个，隐藏在
上的上升和下降，而脚上的线则显示它，诸如此类 举行步行剪辑，命名； 一个靠着
的步行走在它的脚上，它可以在它的脚上做同样的事情，在一个切割的框架上比它被切割的框架更长。
人体的字在切割 L 上读出 (`local_cycle._cut_lines`) 的一半 (L/2) 和两倍 (2L)、
和 Cut 的字是第一个上升和下降两次，在两个地方的相同线：`"two steps"` on
L（切割是一个循环）； `"four steps"` 在 L/2 上（两个循环）； `"one step"` ON 2L（切割一次）； null 其中
无。 它返回`{says, by, lines, on, why, mark}`：`by`，`["screen", "feet"]`，其中人体说
字和`["order"]`在哪里订购，从来没有一个地方，只有 哪里说一； `lines`，每个地方的
记录，`{screen: {...}, feet: {...}}`，每个`{says, bob, on, why}`（`says`两个地方的字体，
在两个都一样，剪切的字体在哪里说，身体的读数是它所在的位置，
`bob` 那个地方的读数， `on` 在 L/2 或 2L 的读数上表示四步或一步，使用
其 `interval`，仅进行四步或一步， `why` 仅在 `says` 为 NULL 的情况下；脚踏
`bob` 和 `on` 记录的记录 `over`，读取的行，`reach` 或 `sole`）； `on`，对于四步或一步，
显示的屏幕读数，其`line`（`"screen"`），`interval` 和 `top_line`； `why`，只有
没有一个字：每个地方的原因，重复一次，通过“;”加入。 `mark`，仅在标记处。
切割支架（两步或四步）和其最低行（脚上的线被读出
OVER： `sole` `sole`，否则是最低的实心行）上升和下降
切割次数的两倍多于屏幕上的线（`top_line`）（`local_cycle.own_beat`'s `sole`
或 `lowest` 大于其 `beat`，均为两个位置，记录携带 `mark: {over, feet,
beat}` (`local_cycle._feet_mark`），在行中和向下行进到两个位置。 脚上的线是
脚和身体一样多：隐藏在另一只脚后面的脚摇晃一次，两个
循环的切口可以作为一个。 一个标记没有任何东西：切割代表它的话，没有任何东西被警告或被排除在
中。 两步或四步：切割支架，`cycle.cut_witness`记录
`{cut: [s, L], ...cut_word's record}`.
`local_cycle.cut_word(signals, length, order=None, declined=None)`读取切割顺序：`loop._witnessed`
将其传递给顺序（没有从侧面进行，没有帧给出顶线）和步数的 `declined`
记录。 在车身不说两步或四步的情况下，在切割时读取顺序：如果说两个
步骤或
四个步骤，则切割支架，`by` 记录 `["order"]`，记录在`order`下。 否则
线的字为字，订单的记录保存在 `order` 之下，其原因与切割的原因相连。 切割的
四个步骤与身体读取的四个步骤完全一样：`local_cycle.four_steps` 为真，
`video-set` 将其排除在外 （`cycle-four-steps`），`video-set` 警告显示“它的身体起伏，或
拉近侧面的四倍（循环四步）。 因为订单计算
在切割中变化，而不是切割的长度是否关闭，因此切割第六个短路 一个循环仍然读取两个
步骤. 其中剪切是搜索的，因为剪辑的两步切割都没有关闭（`declined`，步骤
计数的记录 其中最好的），订单的长度不符合关闭的长度 关闭拒绝：`order.says` 为空，
`order.read` 保留其读取的单词，它的为什么说订单“计算其步数，而不是其是否 长度关闭，
不支持长度关闭，并保持切割（`cut_witness.held`“未见识”，
`cycle-unwitnessed`）。 身体对这种切割的字不变
四步（两个循环）的切割仍然有其带数的条数（`steps: 2`），其中 `video-cycle-align`
读作一周期；因此 `local_cycle.four_steps(cycle)` 为真，`video-set` 将该项目排除在其状态的
循环对齐之外 （`left_out` `["cycle-four-steps"]`，`local_cycle.FOUR_STEPS`），其环路切割。
`video-cycle-align` 通过 `align.held_cut(loop_dir,
) 读取每个循环旁边的剪切报告 meta_path、META)`. Where nothing witnessed the cut whole cycles (`CYCLE-Unitnessed`)或切割跨度四步
(`cycle-four-steps`)，循环在 `held` 下命名，对准器在 `--multi-cycle fail` 之前停止
重写任何文件，添加“没有见证整个周期的削减”。 在 `--multi-cycle warn` 下它
将循环与警告对齐，匹配 `video-set`，而不是将保持循环对齐为没有字的一个循环。
其他任何东西： 保持切割：完全按照选择的方式保存（剪辑的两个交叉间隔，其中
步数计数它们，否则搜索的切割），`cut_witness.held`是`"unwitnessed"`，一个警告行名称
`cycle-unwitnessed`（`local_cycle.held_verdict(cycle)`，通过`local_cycle.step_verdict`表示）和
`local_cycle.unwitnessed(cycle)` 为真，因此 `video-set` 将该项目排除在其状态的循环对齐之外
（`left_out` `["cycle-unwitnessed"]`）； 它的警告说没有任何东西可以看到它的整个周期，所以它可能会保持
半个或两个周期，并且，如果它的步进屏幕怀疑切割是一步，则添加了解决方案
（`video-loop --steps 1`）； 步数已经保持的削减（在台阶上留下的十字架，
`step_count.cycles.unwitnessed`) 记录 `{cut, held: "step count"}` 并与以前一样命名。
切割两条长度的切割长度仅来自此步骤之前读取的图片（`loop._two_lengths`，
docs/video-pipeline.md），这里的cut是一步一步的，所以`"one step"`被持有，
永远不要再剪两个长度：一个在切割中上升和下降一次的物体可能是
的一步，它的腿被拉成相似（它的一半周期），或者是一个上升的身体的整个循环 并且一旦
周期下降：跛行或无腿身体弹跳（行走窗已经承认无腿身体的快速
弹跳）； 没有任何读出腿的东西都不能告诉两者分开，再切两个长会循环两个
的循环。
一级切割的警告命名了一次上升和下降的线（“它的顶线”或“它的第一个
实心行”）、“屏幕上和脚上”； 这个词在两个地方都是一行，没有其他
行可不说。 `local_cycle.held_verdict` 拒绝按名称，使用
`ValueError` 的切割记录，其记录命名为没有读取的行（没有 `by` 或 `lines`) 和
`step_verdict` 与它； 没有引擎路径递给它，它的一位来电者说同一运行记录只是
编写的。 循环报告的 `cycle.cut_witness` 记录 `{cut, says, by, lines, on, why, held, mark}`（`by`
仅在它说一个字的地方，`on` 仅用于四步或一步 步骤，`why` 仅在`says` 为null的情况下，`held`
仅在保存的地方，`mark` 仅在标记处）； 打印摘要的 `cycle.cut_witness` 记录
`{cut, says, by, held, mark}`（每个都存在）。 `by` 是 `["screen", "feet"]` 或 `["order"]`，从来没有
的地方； `lines.screen.says` 和 `lines.feet.says` 是身体的字，在两个方面都是一样的，其中
`by` 是 `["screen", "feet"]`， 身体的读数，它所在的位置是 `["order"]`； `lines.*.bob`，
`lines.*.on` 和`on` 携带`top_line` 的线。 记录脚的 `bob` 和 `on`
记录 `over` 的行（`reach` 或 `sole`）。 记录中没有键告诉
错误的右键。

**横穿看不到的东西**：a 保持步进范围吸收（13 帧步长保持 17），静止运行
双脚在夹子内合在一起，只要一遍就能到达读数侧面的摆动，
步拍的节拍显示为步数； 一个狭窄的步骤，只在刚过读数阈值的情况下打开脚，在该阈值处读取
。 如果一个通道隐藏在另一只脚后面，或者在视图被给出而不是
`side` 的情况下，循环读数 (`local_cycle.read_cycles`) 查看交叉点是否循环：
夹子在近两点上重复一个间隔，交叉标记仅在人体的顶线
上升和下降的情况下循环两次（相对于其最低行和上方） 身体）除非
视图的脚提示 `"steps"`； 在它们标记循环的地方，读数将一个周期削减为两个步骤。 什么它
仍然无法分辨：没有要求两步是剪影的小道的人行道，因为
从腿一侧的腿上一步是一个轮廓，就像一个循环一样，图片无法分辨； 没有要求看不到和简短通行证的
夹子，因此前对角线的近距离分开是
切割两个周期，因此给出 `--view`； 一个行走的脚在一个循环中，但没有身体的线，它的顶部
线或它的第一行，在屏幕上和屏幕上的间隔上升和下降两次，在屏幕上和
脚上（一个身体 尽管如此，一个数字上下移动，一幅画面随身体移动，因此小于
`BOB_OWN` 的上升与其最低行相对，在最低行上的一条线上的一个线条
上升和下降（`beat` 下 `BOB_OWN` 次 `less_lowest`)，一张用身体缩放的图片
那些行 身体中部下方适合站立的变焦（`ratio`，
`BOB_RIGID`），或者用它缩放，以至于这些行不分辨，取出，逐个带， 由于
的变焦与每个波段的宽度显示的缩放，无论其轮流，都太少了（`less_bands` 在
下是 `BOB_OWN` 的最大时间 `beat`、楼层和`BOB_SCALE` 次 `less_lowest`），无带
放大到上升会移动像素或更多的上半身（`BAND_FLOOR`），至于身体
上升和下降如此之少，或从其顶部的点处缩小一个点 向下（锥形），一个步行
，任何这样的乐队在其身体中间的行移动的位置上没有分辨，因为它的
手臂摆动过它的两侧并且这些行没有被读取或变焦 至于上升使他们在
`STRIP_FLOOR`（一个这样的带就够了；他们读到一个身体上升，乐队什么都没有），一个
线，只在一个地方说，就像一个头在一个步骤上上升了两次 屏幕而不是在
脚上，或者将顶部线从头部上取下的尾部，而第一排仅在屏幕上显示，
一个跑步，它的脚离地面的身体太少了
上升是它自己的，脚在框架的最后一排，或者一个顶线，它自己在一个节拍上移动的顶线
）有它的交叉点在台阶上留下：切两个周期长，与 警告，`video-set` 将
排除在循环对齐之外（`video-cycle-align` 在其上运行自行停止）； 一张图片放大了节拍
，每个带都与变焦相映成趣，因此每个波段都保持在屏幕上，并且在
的中间行与变焦一样好，被读作身体自己的： 带宽是上部
身体的腿部整体上升的宽度（在这样的图纸上测量，0.78 PX 内的每个带都在这样的图纸上）； 和
一个步行是它的台阶，它的腿被绘制，所以它的画面重复了一步，它的
线在屏幕上上升和下降两次（身体在自己的腿上上升和下降两次
）仍将被解读为循环（见证人靠在一个身体上上升和下降一次 步骤，
和没有任何内容不显示腿的内容将两者分开）； 一个节拍上的一个部分在一个节拍上说，所以
单独在屏幕上，一个头部的形状一步一步地上升，并被保持。 保持和命名的东西：
一个行走，它的中间行适合变焦和适合站立； 一个行走，其顶线
占据，其第一行仅在屏幕上显示，头部的形状在一步中上升了两次； 一个
步行，它的身体在切口中起伏一次； 脚上的线没有读出
切割的两倍； 搜索的削减保持在没有两步切割关闭的地方。 一个人的身体在一个周期中起伏一次（
跛行）和一个无腿的身体在剪辑中弹跳的步行，即使在整个周期的切割中，也被命名为
和一个上下行走 整个，脚和所有，没有它自己的上升，被持有。
`video-cycle-align --cycles <loop>=1` 解决一个循环的保持回路。 证人从不延长或
缩短切口。
四足步态像以前一样被读作一英尺带（`legs.strike_signals`）。

<a name="the-step-gate-every-step-between-drawings-and-a-fixed-cuts-count"></a>
### 步进门：图纸和固定切割计数之间的每一步

在每个行走或跑动循环（不是单次切割）之后，在接缝门通过后，在它们的图纸之间读取条带单元格：一个三张或三张的循环显示了两到三帧的每幅图（`repair.flow_drawings` 找到它们），因此阅读帧 框架它什么都没有，然后在每幅画上有两到三步，即使在均匀的情况下，它最大的步数也达到了两到三倍的平均值。 每个绘图的第一个单元格被读取分析特征 缝门读取的特征 (`loop._small_features`)，从每个图纸到下一个图纸的步骤，从最后一个绘图到第一个跨包裹的步骤。 这些步骤中最大的一个，超过其他的平均值必须是最多 `STEP_RATIO_MAX` (2.5) (`loop.drawing_steps`)。 因为抖动的像素可以在一个小的平均步长的情况下看起来很大，所以当它是一个像素的抖动时，超过 2.5 的一步可以免于界限（`loop.step_jitter`）：在生成图像时将绘图与上图对齐的移动 最小覆盖差异（`stop.register`，读取alpha，因此颜色没有效果）最多是`STEP_JITTER_PX`（1.5）的帧像素。 每个这样的像素是条带的 `scale` 单元像素，允许的移动永远不会小于一个单元像素。 随着这一举动，该步骤也必须在 2.5 的平均值范围内。 门持有最大的阶梯，不是像素的抖动到边界。 在合成框架上，从相机走开的步行有一个台阶，脚抬起一整排，测量 2.5 到 3.6 乘以平均绘制的、黑色或灰色的。 它的移动是一个像素，退回的步骤最多是 1.3 乘以平均值，并且循环通过。 一帧行走切割 400 像素高移动 2 像素，后移动 6 个单元像素，或拍摄时的帧中的 2.0 像素，并且在每种颜色中都失败了。 取而代之的是平均 RGBA 差值，该跳跃的颜色为 0.057，0.025 以灰色为背景，0.021 为黑色。 超出绑定，循环失败，`video-loop: loop step ratio <ratio> exceeds 2.5 (<kind> length <L> frames from <start>, into frame <frame>, read between its <n> drawings); the loop jumps inside — regenerate the clip`。 跳跃修复说明为什么跳跃的地方跳跃，线路在` — regenerate the clip`之前说：`: frame <frame> lies off the walk's flow, and the jump repair's frame there was refused (<faults>), so it plays as filmed`，或`: frame <frame> lies off the walk's flow, and no group of up to 2 drawings brings it back`。 该报告在每次行走或运行循环上记录 `step_gate`：`read` (`drawings`)、`drawings`、`hold`、 `mean_step`、`largest_ratio`、`largest_from`和`largest_into`（非像素抖动的最大步进的切割帧，每个第一帧 其绘图），`wrap_ratio`，`max`（使用的绑定），`jitter` 用于作为像素抖动的 2.5 的步长 `from` 和 `into` 帧，其 `ratio`，其单元像素中的 `move` 和 `ratio_moved_back`，具有较大的第一）， `lifted` 和 `kept` 升降闸门保持环上 2.5 的环路； 少于三张图纸的循环记录了 `skipped`。

`--cycle fixed --start S --length L` 的步行或跑步现在读取夹脚交叉点 (`crossings.read`) 并判断切割 (`Reading.judge`)，就像 `--anchor motion-auto` 已经完成的切割一样。 该报告将其记录为 `cycle.step_count`（读取记录，`chosen_by: caller` 和 `cut` 与 `verdict`，`code`， `k`、`phase`、`ring`）。 步行循环两步； 一个切口，其交叉点数奇数的步骤（一，三个）在包裹看起来更近的框架下交换腿，失败了 `video-loop: loop step count refutes the fixed cut <start>/<L> — the clip's crossings count one step, each seen where a walk loops on two, and an odd count swaps the legs at the wrap; cut it again two steps long (about <2 steps> frames)`。 不拒绝一个偶数计数的四步。 固定切割的计数读取相同的循环读数（`fixed_count`，与视图），因此一个切割的间隔长，交叉标记周期计数两步而不被拒绝。 固定的切割没有 `steps` 字段，并保持其条带不变。

步进门站在接缝门所在的位置。 它的边界是 2.5 和 `--seam-max` 中较大的一个。 设置 `--seam-max` 经过 2.5 将其提升为接缝：然后每步绑定 `--seam-max`，最大步长超过 2.5 的环路与警告线保持一致 `video-loop: warning: the loop's largest step between drawings is <ratio>x their mean (into frame <frame>), over 2.5: it jumps inside — kept, as --seam-max <seam-max> lifts the step gate`（和`step_gate.kept`，`step_gate.lifted: true`）和固定切割计数的奇数步保持与`video-loop: warning: the clip's crossings count the fixed cut <start>/<L> one step, each seen: a walk loops on two steps, and an odd count swaps the legs at the wrap — kept, as --seam-max <seam-max> lifts the step gate`（以及`cycle.step_count.lifted`， 记录 `seam_max`)。 因此，使用 `--seam-max 1000` 的强制传递与这些线路一样通过。

缝栅失效线将其首字保持在 `the cycle does not close — `。 警告线在自己的节拍上命名一个部分（一个`--anchor motion-auto`通过夹子在要求重叠包裹时拒绝的夹子交叉切割两步，或者一个步数警告，没有两步切割连接其相位内的行走。 因此，代替 `regenerate with a complete return to the starting pose`，例如：`video-loop: loop seam ratio <ratio> exceeds 2.0 (periodic length <L> frames from <start>); the cycle does not close — the cut covers two steps by the clip's crossings, and a part on a beat of its own (a tail, a held prop) closes on no cut of two steps: the overlapped wrap was not made (turned off (--overlap-wrap off)) — regenerate with that part moving on the walk's beat`。 中间部分命名了重叠包装的内容：未制造（以及为什么，正如 `wrap_overlap.skipped` 所说），Rife 未安装、拒绝（每个运行原因，如警告线给出的原因），或者仍然没有关闭。 在其他地方，这条线和以前一样。 这三个读数之一的拒绝记录了报告中的 `seam_refusal`：`{"reading": "wrap", "ratio", "max", "reason": "own-beat" or null, "overlap_wrap": "made" | "skipped" | "rife not installed" | "refused" | null}`、`{"reading": "steps", "ratio", "max", "into", "reason": "repair-refused" | "unfixed" | null, "frames", "refused"}`（最后两个发现原因）和 `{"reading": "count", "cut", "verdict", "k", "why", "two_steps"}`。

<a name="the-step-screen--a-slow-walk-cut-one-step-long"></a>
### 步进屏幕 — 慢步切割一步长

步行窗口是 0.5 到 1.6 S，最多有一半的剪辑：一个周期必须是 看到重复。
慢步可能需要比一个循环更长的时间，然后它的循环就在窗外。 腿部相同的地方，一步就回到原位与近和远的
交换了，因此搜索找到重复的步骤并将其剪切。 环行在一条腿上行走：它的手臂
- 以及它们所持有的任何东西 - 跳到包裹处，与它对齐的套装在另一个
方向播放两个步骤中发挥了作用，但没有任何说明：两个周期的屏幕看起来 仅低于切割（“
基本周期”，[VIDEO Pipeline](video-pipeline.md) 节 4），以及步态后备的较长
窗口仅在第一次搜索找不到时才会运行。

其中剪辑显示其步数 上面的计数使它安定下来，并且比窗户慢的步行速度被切割了两个
步长。 哪里没有（隐藏的脚，不翻身的瘦子），
`--anchor motion-auto` 屏蔽它采取的另一个方式，在整个剪辑而不是
window (`cycle.step_screen`, `period.step_screen`):

| 场 | |
|---|---|
| `lag` | 在剪辑的 3 帧内 (`searched`)，在剪辑上的平均距离最小（至少 4 帧对）的滞后（至少 4 帧对） |
| `pairs`, `ratio` | 在剪辑中有两个滞后的每一帧上，距离 `lag` ON 远距离切入 |
| `depth` | 多远 `lag` 下滑到夹子的滞后曲线下的一半 |
| `coverage` | (n − `lag`) / `lag`: 剪辑在该长度中的长度超过一个长度 |
| `leg_peaks` | 切割时的阶跃信号峰值（`legs.step_signal`，读作环） — 仅记录，从未决定 |
| `suspect`, `why` | A 重复 `lag`（`depth` 至少 0.15，`periodicity_min`） 比切割更好（`ratio` 最多） **0.85**, `period.STEP_RATIO_MAX`) |

真实循环重复 与其自身的长度一样（它的漂移使
的较长滞后稍微差一点：`ratio` 1.0 及以上）； 一个步骤重复更好地重复两个切割长度，手臂来了
也回来了。 **NOTHING 被切割。** 像素无法从一个帧数上分出一个步骤，即
不是完整的——23.5 帧的周期 在47处剪切24时重复效果更好-因此屏幕
仅命名切割，并且计数来自查看循环的人（每只脚着陆的频率：
打电话）。 它的图像，`strip.json`，警告和 stderr 是没有
的它们； 报告的 `cycle` 和 `video-loop` 打印的摘要，增益 `step_screen`。 不读剪辑的两倍切割的
滞后（少于 4 对）的内容：`lag` null，不是可疑的。 步态
地板下的切口是例外：它是一步的长度，并询问夹子是否容纳两个关于
双层剪裁的包裹，在拍摄的框架上——而不是在整个夹子上—— 并在它所在的地方切割两条长的
它在哪里（[视频管道](video-pipeline.md) 第 4 节，“步态地板下的切割”）。 合成步行者
的 `tests/video/test_one_step_cut.py` — 42 帧周期，双腿绘制，手臂分开，73
框架，其脚读为看不见 — 21（`ratio` 0.48，嫌疑人）；
25 帧周期在 25 （`ratio` 1.53），并在 23.5 24帧（`ratio` 0.66：嫌疑人是
循环），每个都完全写成没有屏幕。 读完它的脚，42帧的步行者被切割
两步长，42帧，计数。

**`video-loop --steps 1|2`** 是返回的计数，`--anchor motion-auto`：多少步
在没有 `--steps` 的情况下进行的切割。

- **`--steps 1`**：切割是一级，所以行走又被剪断了两个长度。 那个
  窗口是 [2l − 1, 2l + 1] 对于剪切的长度 l — 不以剪辑的一半为界限，而是保持在
  显式 `--min-len`/`--max-len` （下图） - 并搜索为任何窗口（剪辑中的重复，顶部带和保持的边再次读取，但是
  没有窗口两次）； 在等效的剪裁中，剪辑本身播放的包裹被取出
  （`choice: "closure"`：它在第一帧之前的最后一帧对剪辑的框架，以及进入
  它，在它的播放步骤中），不是最早的。 一个太短的剪辑，看不到长重复的窗口
  切割所有相同的-计数代表重复-在其包裹播放的窗口中
  （`method: "counted-window-v1"`，`unseen` 说明为什么搜索未找到）。 `cycle.steps` 是
  `{"count": 2, "by": "given", "given": 1, "first_cut": {start, length}, "window": [lo, hi]}`, with
  `counted_window` 在 `window` 旁边，其中一个明确的窗口只剩下 [2L 的一部分 - 1, 2L + 1]。 剪辑本身给出的两个步骤的步态地板下的一个切割
  ，一次长度，
  和记录的`"by": "two-lengths"`没有`given`。
- **`--steps 2`**：切割已经是一个循环； 它被保存并记录在 `{"count": 2, "by":
  "给定", "given": 2}`。

任意一种方式 `strip.json` 表示 `steps: 2` 和报告记录 `cycle.coverage`, (n − l) / l. 一个切割
两步 其剪辑在 **0.25** 下方的一个循环的循环 (`loop.COVERAGE_MIN`) 被切割并
警告，不拒绝：`切割长两步(42帧，一周期)，剪辑保持0.19
0.25）：它的重复几乎看不到——接缝说它是否关闭；
较长的拍摄表明它重复。 是否关闭是接缝门的话，就像任何切口一样。 在
合成行走 `--steps 1` 切割 15/42 上，臂的包裹 0 其中一步切割是 7.6 次
环路内最大的一步； 在 50 帧处，计数的窗口 8/42 (coverage 0.19) 被切割并警告
。

显式 `--min-len`/`--max-len` 窗口也是给定的：半剪辑绑定仅针对状态的默认窗口保存
。 v2.35.0 将其削减，因此`--min-len 41 --max-len 43` 在
73 帧剪辑上要求窗口[41， 36] 没有发现循环。 设置切割长度的是每条路径上的窗口
— 第一个搜索，一个窗口两步长（保持的一侧），计数
(`--steps 1`)，步态后备， 一次性故障转移 — 每个都从一个
位置 (`loop.CutWindow`) 中读取其窗口，并且没有一个设置自己的界限； 无论选择哪个切割，甚至
`--cycle fixed` 或 `pinned` ，在明确绑定之外的切割都会失败（`CutWindow.hold`，`切割是…
帧长 (…)，在 --max-len n` 之外。 一个计数和一个没有长度的窗口是两个
的指令，它们不同意，并且没有遵循： `--steps 1` 在一个21帧的步长中使用
`--max-len 25` 18. 18 的 21 帧的切割失败是一步，所以循环是 41-43 帧
长，和 --max-len 25 没有留下任何这些：计数和窗口不同意 - 放弃一个，或者给一个
保存循环的窗口` (the failed report's `循环步骤`: `counted_window`, `窗口：空
`refused`)。 在它们共享一部分的地方，该部分被读取（`--max-len 42`：[41，42]）。

- ** 什么它不见 **: 一个手臂也一样的行走 - 那么一步是
  的每个像素和 `ratio` 读取 1； 两次超出剪辑的剪辑； 以及除
  `--anchor motion-auto` (`--steps` 需要它) 之外的任何路径上的切割。 切割报告不在旁边的设置环路不是
  在设置阶段筛选的（第 4 节）。

<a name="4-one-cycle-for-a-direction-set--video-cycle-align-video-set---align-cycles-auto"></a>
## 4. 一个方向集的一个循环 — `video-cycle-align`, `video-set --align-cycles auto`

步行的每个方向都是自行拍摄的，并出来自己的长度（一 精简版：
16、19、21、25 和 27 帧）。 游戏中转一个角色的游戏希望每个方向都将
帧数相同，从同一步开始。

```bash
sprite-gen video-cycle-align --loop-dir set/front-walk/loop --loop-dir set/side-walk/loop \
  --loop-dir set/back-walk/loop [--view front --view side@right --view back] [--start-foot right] \
  [--between auto|rife|nearest] [--length N] [--cycles back-walk=2] [--multi-cycle fail|warn] \
  [--foot side-walk=left] [--state walk] [--between-cache DIR] [--same-foot warn|refuse] \
  [--report set/walk.cycle-align.json]
```

- **a 回路的步数为一周期。** 两步多长 — 采取两步长 — 采取
  关闭（第 3 节，“ 保持侧") 或再次切割 (`video-loop --steps`, "The STEP
  屏幕") — 表示 `steps: 2` 在 `strip.json` 中。 它返回到一半，在其第二步，并且
  返回不是第二个周期：它的怀疑是用`status: "steps"`记录的（它的`steps`，
  `candidates`) 并没有停止集合，并且将循环重新采样到像
  一样的集合长度。 给出的`--cycles`计数仍然是最后一个字：`--cycles <loop>=2`从中取出一个
  一半（一步-其`steps`从中删除 `strip.json`), `=1` 将其对齐。
- **a 循环可能一步也停止了。** 循环中没有显示它——它的下一步不是
  - 所以屏幕是一步 `video-loop --anchor motion-auto` 运行整个剪辑
  （第 3 节，“步进屏幕”）。 对齐从循环
  （`align.cut_report`：一个`sprite-gen-video-loop-report`，在循环目录或上面的一个
  在它上面——一个 `video-set` 项目将其保留在那里 - 其条带是环的，其切割是一
  `strip.json` 记录在 `cycle_drawings`)。 怀疑有切割的环，其步骤没有人
  计数，是一个嫌疑人（`one_step`: `length`, `lag`, `seconds`, `ratio`, `depth`,
  `pairs`、`coverage`、`leg_peaks`、 `why`, `report`)：在 `--multi-cycle fail` 下停止，对齐和
  在 `warn` 下的警告中命名 （`plays one step where the rest play two, if it is one`）。
  对齐无法解决它 - 下一步不在循环中：计算其步骤，如果它是一个，则
  用 `video-loop … --steps 1` 再次切割它（参数在其报告中）并对齐 重新设置
  ； 如果是两个，`--cycles <loop>=1` 会将其对齐。 一个没有报告的循环不是
  以这种方式筛选的。
  在 `video-set` 中，在筛选前将其切割的见证人保留在对齐中
  (`cycle-unwitnessed`) 的行走，以及其步进屏幕怀疑的地方 一步，它的
  警告给出了相同的建议（如果它是 1，则用 `video-loop --steps 1` 再次切割它）。
  `video-cycle-align` 自行运行通过
  `align.held_cut(loop_dir, meta_path, meta)` （使用 `align.cut_report` 在循环的目录中或
  上面的目录，与条带元数据相匹配）。 当没有见证整个周期的切割整个周期
  （`local_cycle.unwitnessed`，原因 `cycle-unwitnessed`）或带两个带阶的环路被切割两个
  周期长 （`local_cycle.four_steps`，原因 `cycle-four-steps`），`held` 记录 `{原因，
  report}`. Under `--multi-cycle fail`（默认），命令在重写之前停止，
  添加“没有任何东西见证整个周期的削减”。 一个循环计算了两个切割的步骤
  Holding 没有 `steps` 状态，其返回的中途不被读取为第二步； `settle`
  提供 `--cycles <loop>=1` 将其对齐为一周期和 `--cycles <loop>=2` 取出一周期
  两个，并且可能是一步的保持循环被 `video-loop ... --steps 1` 再次切割。 下
  `--multi-cycle warn`，对齐并警告说“在集合长度上它的播放量是一半或两倍
  快，如果不是一个循环”，没有找到任何回报，带来独立对齐
  与 `video-set` 达成一致，而不是将 HELP 循环对齐，没有一个字。
- ** 一循环中的两个循环停止，并由任何人计算**：集合长度为
  仅当每个循环都保持一个循环时才一拍。 一个包含两个步幅的循环，重新采样到
  设置的长度，行走速度是其余部分的两倍，手臂和腿都无法分辨
  从两步相似的步幅循环（[Video Pipeline](video-pipeline.md)）
  第 4 节，“基本周期”）。 因此，在重新采样之前，每个循环都被筛选为
  环（`align.cycle_screen`，规则 `video-loop` 记录，`period.verdict`）：半或 A
  三分之一的重复和不短于状态的步态使循环 a
  **suspect** — 无论其姿势如何， 记录为证据。 运行集几乎停止每个
  时间。 国家是一 `video-loop` 写入
  `strip.json` (`state`); `--state` 之前给它for循环剪切。
  - 带嫌疑的一组是 **stopped 任何东西之前是重写的 ** (`--multi-cycle fail`,
    default）：消息和报表名称每个循环，它返回（帧和秒），
    证据（`pose`，`steps`），解决它的参数，以及运行一次的命令
    对它们进行计数（`command`：与 `--cycles <loop>=<1|2>` 的对齐方式相同，与
    填充相同）。 在没有视觉要求的情况下，代理会查看循环的帧并给出计数。 该报告是用
    `applied: false`、`refused: "cycle-suspects"` 和 `suspects` 编写的（每个环路：`dir`， `name`、
    `length`、`status`、`candidates`、`settle`）； `align.CycleSuspects` 携带相同的列表。
  - **`--cycles <loop>=k`** 是返回的计数（可重复；`<loop>` 是
    `--loop-dir`，其条的名称，目录的名称，或用于 `video-set` 项目的 `loop`
    目录 项目名称）。 `1`：它保持一个周期，按原样对齐。 `2` 或 `3`：一周期为
    拍摄时取出回路 (`cycle.source/`) — 圆形 (L/k) 帧，从一开始的
    帧最像它，读为环（`align.take_cycle`） - 这就是
    被重采样的； 循环行记录`cycles_given`和`cycle_taken`（`from`、`start`、
    `length`、 `exact`、`repeat_over_step`、`seam_ratio`）。 `video-loop` 不再运行，
    稍后对齐读取相同的拍摄帧。 在
    1/k 的屏幕上没有找到任何内容的情况下，仍然显示有警告。
  - 没有其他改变一个循环的周期：没有 `--cycles` 每个循环都从其所有拍摄帧中重新采样
    。
  - `--multi-cycle warn` 将可疑的对齐，每个嫌疑人发出警告。
  - 谁数：看循环的人，或视觉呼叫询问每只脚着陆的频率。
    一次计数的循环不被记住——下一个对齐需要相同的 `--cycles`。

- **LENGTH**：集合自身长度的中位数（`--length` 覆盖）。 中位数是
  长度，它需要整个集合中最少的帧； 一个已经很长的循环不是
  重新采样的——每一帧都是自己的，只有幽灵屏幕（下面）可能会给出一种方式。
- **RESAMPLE，偏移0**：重采样到L*的L帧的回路的帧K
  K·L/L*，循环。 源帧的 0.03 内的时间采用该帧拍摄； 仅在该分数处通过 RIFE 制作了两帧之间的
  时间（第 1 节）。 不提供半帧的偏移量
  将重构每一帧，不提供（第 2 节）。
- **BETWEEN 两个源帧** (`--between`)：`auto`（默认）使帧与RIFE，
  测量它（下图）并保留它，除非它有故障，取而代之的是
  并命名（它旁边的另一个是拍摄的幽灵，下面是一个拍摄的幽灵）； 在 `auto`
  下，给定的帧保持在循环的节拍（下一个项目符号），因此较近的源帧没有
  更长的时间； `rife` 保留每个制作的帧并命名有故障的帧； `nearest` 采用
  每次更近的源帧（另一个较近的地方是拍摄的幽灵），所以什么都没有
  不需要 rife ，运动使拍摄的帧最多半帧时间
  （一个被拉长的循环显示了一个帧两次，GIF和WebP保持为一帧的两倍
  延迟）。 在 `nearest` 下，节拍被记录下来而不是警告。 `video-set` 通过 `--align-between`。
  `auto` 为两个源帧之间的每一帧运行 rife，就像 `rife` 一样，需要安装
  同样的方式。
- ** 节拍，读取每个对齐的loop**：循环源帧（`cycle.source/`，对齐）
  读取脚所在位置：最低 `LEG_PATH_BAND` = 0.10 每帧的数字适合
  在（实体像素的联合，alpha 128 及以上）中。 每个 8 x 8 px 块 (`BLOCK`) 持有一部分
  那里的图形（此框架中的四分之一像素为实心或下一个）在下一个中查找
  帧在 12 像素（`SEARCH`）内，偏向无偏移，因此扁平块不会徘徊；
  从框架 i 到 i + 1 的步骤是块的平均偏移长度，以盒子高度的百分比为单位。 一个街区
  不匹配的地方（平均 |rgba| 与 `MATCH_BAD` = 40 中的差异）
  转动，并计算其残差（缩放为 px）。 以第一帧的
  图形最多结束 410 px (`READ_HEIGHT`)：一个切割的框架被绘制了大约两倍的条带的
  大小，因此一个块和搜索到达的相同部分 像在地带上的数字。 保持在表带上的 Cape 或 Tail
  不会添加任何偏移，亮度差异会增加其整个变化。
  从帧 0 求和 步骤为每个源帧在路径上给出一个位置 m(i)，循环将其
  长度 p = m(n)。 在源帧 i 和 i + 1 之间以分数 t 制作的帧位于
  M(i) + T (M(i + 1) - M(i))。 将 n 个源帧重采样到 L 帧的周期要求为
  时间 k n / L 的帧 K（偏移量 0）； 站在那里它将位于 e_k = M(k n / l)。 beat = p / l. 对于每个
  间隙 k 到 k + 1（最后一个到第一个）：jolt_k = ((p_(k+1)) - p_k) MOD P - (E_(K+1) - e_k) MOD P) /
  节拍 p_k 是框架 K 的实际位置。 它衡量的是
  腿从框架 K 移动到 K + 1 的比偶数重采样移动的多（或更少）。 `BEAT_JOLT` = 0.25 节拍：
  0.25 或更多（绝对）的跳动是一个中断的节拍，跳入帧和停止 它（或
  其他方式）。 为什么 0.25：然后一个对齐的框架可能会将腿移入其中或将其移出多达
  的四分之一的节拍，因此它旁边的两个甚至两个间隙都保持在 5 到 3 之间。
  例如，在三分之一上绘制的切割重新采样，使框架落在两幅图之间的一半处，使
  更近的源帧作为下图，三分之二的节拍提前，一个震动 0.67。 在
  每个对齐的循环 `cycle_align.beat` 在 `strip.json` 并在报告行中 `beat`，作为框架
  的帧 转环：`jolt`（最大，小数3 ），`gap`（[K，K + 1]）， `over`（
  `BEAT_JOLT` 或以上的每个间隙）、`jolts`（每个间隙）、`limit` (0.25)、`band` (0.1) 和 `path`。 `path` 是
  `read`； 或 `on-time`，每个帧都在自己的时间（Jolt 0，腿根本不读，没有
  成本）； 或 `unread`（带 `why`），其中腿不在带上移动（没有长度的路径没有
  节拍；然后将给定的帧留出）。 只有对齐方式偏离了它的时间
  计算：切割自己的节奏不重要，因此图纸比
  每帧都在其自己的时间，给每个 Jolt 0。 在 `--between nearest` 下，节拍是
  记录的，没有警告，并且在 `rife` 下，每个制作的帧都是在自己的时间。
- **A帧，保持在beat**（`--between auto`）：一个循环，其帧给定方式保持
  节拍， 和一个没有帧给定方式的循环，像以前一样为字节传递字节（strip、gif、webp、
  每个周期帧；只有它的`beat`记录和它的`--view`在哪里返回 或 back_diagonal，其
  `same_foot` 记录是新的）。 否则，循环按此顺序保持在节拍上：
  - 1. 回路如前（每个帧都有故障给更近的源帧，或者到
    旁边的其他帧 拍摄的幽灵）是为了节拍而被阅读的。 在没有
    间隙 JOLTS `BEAT_JOLT` = 0.25 节拍或更多的情况下，它按以前的字节交付，字节表示字节（strip，gif，
    WebP，每个周期帧；获得 `beat` 记录，其中 `--view` 返回或
    back_diagonal，`same_foot` 记录）。
  - 2. 否则，给定的帧是以相邻帧的运行方式进行的（在最后一个
    帧上运行，第一个是一次运行）。 运行的每一帧都有这些选择： 更近的源帧作为
    之前； 或者在 `align.RETIME_T` = 0.15,
    0.20, ... 0.85 的另一个分数处再次制作的两个源帧 0.05；帧本身的分数没有再次制作），首先尝试它自己的
    分数优先，仅在帧没有故障的地方保持（相同的读数和 `faults()` 如
    每一个制造的帧）和站在 `BEAT_JOLT` = 0.25 自己的时间在腿路径上的节拍
    （根本不做分数）。 在运行过程中，发动机选择了保持
    在 `BEAT_JOLT` 下运行之前的帧到帧之后的每个间隙：最少的
    帧，然后是最接近它们自己的分数的帧。 为什么运行而不是每帧：两个
    并排的框架每个再次制作最接近自己的分数可以每个 `BEAT_JOLT` 的
    它的时间，仍然在他们之间的差距中摇摆不定。 例如，一帧再次制作了八分之一
    的节拍 (+0.125) 和下一个第五个提前 (-0.2) 的差距 -0.325，超过
    极限； 第一个在另一个干净的部分（-0.175）中制作，将其下方的每一个间隙都保留下来。
    所以对差距的判断是用相同的定义来判断的，整个循环的节拍是
    在它之后再次读取。
  - 3. 运行 没有这样的选择保持在它旁边的帧上（`align._widen`，
    宽度 `align.WIDEN` = 2，然后 3、两边的框架）。 它旁边的框架必须全部站在
    自己的时间，而不是让路。 运行需要相同的选择（更接近的源帧
    无论如何远离时间，或再次做出的分数），最大震动最少的一种：在
    内部运行，以及从帧宽度 + 1 的震动 在宽度上均匀共享的两侧
    帧之间。 跑步旁边的每一帧都按其份额（三分之一和
    第六个宽度偏移的宽度 2）移动到其自身的时间，到其自身的时间最接近其自身的位置，并将
    放置在那里 由 rife（或在时间落在源帧的 0.03 内的地方获取）。 它
    被拒绝，其中最少的震动是 `BEAT_JOLT` = 0.25 节拍或更多，旁边的框架将是
    拍摄的幽灵或 故障，或者它留下的环路仍然会在两个帧之间的任何位置之间的任何位置干扰 `BEAT_JOLT` 或更多
    。 为什么是两到三帧而不是一帧：每移动一帧
    最好将震动面移向硬对，而 Rife 经常失去
    的轮廓； 两个或三个以较小的步骤共享它。 例如，一个对在
    中的每一个分数在 `BEAT_JOLT` 中断开的帧，较近的源帧半拍延迟：每边两帧
    移动了三分之一和六分之一的节拍：每一个节拍 差距使六分之一的节拍震动。 记录为
    `beat.widened`：每个 `run`、其 `width` 和帧 `moved` （`at`、`off` 中的节拍，以及
    源帧或它现在来自的对和分数）。 移动帧的 `smear` 行是
    `method: "moved"` 带 `moved`（其新源或对分数，其关闭，新帧的
    措施）； 制作时计数为 `made_at`。
  - 4. 运行 没有选择保留在较近的源帧上，并命名为：`beat.named` 列出它
    （转环的帧）。 在 `--between auto` 下，在对齐保持的情况下，循环的节拍在
    `BEAT_JOLT` 或更多后仍有间隙，`retake`
    `broken-beat`（详细资料 `broken_beat`：`jolt`、`gap`、`over`、 `named` 用于保持
    较近的源帧的帧，`remedy` “recut-or-retake”；限制 `beat_jolt`）； 在 `--between nearest`
    下，`beat` 中记录了一个中断的节拍，但没有理由（该选择在
    上使用更近的帧）。 每个原因都有一条警告线，它取代了早期的单独节拍和同脚
    线：“<loop>：再次剪断或再次拍摄这个方向（破碎节拍）：它的节拍断裂，腿部
    jolt ..."，给出最大的震动，在哪个帧之间，每个间隙上方，将
    取出更近的源帧的帧和补救措施（另一个切割可能会将其时间降落在 rife 可以制作的帧上；
    可能不需要制作新的镜头）。 该报告的 `retake` 列表与其他循环一样携带这些循环；
    所以一个循环绘制的每一帧其替换的帧中断节拍现在命名为 (`broken-beat`),
    之前只保持循环并保留拍摄的鬼魂。
  报表字段：再做的一帧有`smear` `method: "retimed"`（在`rife`保存和
  旁边 `nearest` 给定方式），保持其第一帧的测量值和 `faults`（为什么要让路），
  获得 `retimed`： `t`（它是制造的部分），`from_t`（它自己的），`off`（它的距离它的
  时间，节拍），新框架的每个小节， `faults: []`，`look`。 循环中的每一帧
  ，其节拍增益 `retime`：`between`（它的一对源帧），`tried`（每个分数
  再一次，它的 `off`，它的 `faults`), `off_nearest` （较近的源帧已关闭时间）。 它很重要
  在 `made_at` 和 `made_by_rife`，不是 `nearest_at` 或 `replaced`; 报告的新内容 `retimed` 计数
  进行计数。 `beat.retimed` 按循环列出它们。 它的一条警告线说，Rife的
  帧本身有这些故障，“所以在<t>，
  的腿上再次制作了相同的两个源帧。 <off>的时间，更近的源帧打破击败
  (--between auto)".
- **same脚两次：命名，拒绝时被要求** （`--same-foot warn|refuse`）：只读脚
  并排，步进脚被拉得更高：`STEP_VIEWS` = Back，back_diagonal（任何
  面向）。 从后面看，画面的左脚是角色自己的左脚。 其他视图是一个名为gap的
  （`read: false`和`why`）：正面不被读取，因为朝向查看器的脚踏着
  ，所以上半部分没有 抬起的脚（与发动机的 `strike_foot`
  使用相同的规则），当
  交替时，双脚交叉一行的前行走线读取相同的半提升； 侧面和front_diagonal因为双脚重叠一根，
  所以半不是脚。 它也不会在只有半步或两者都没有的地方被读取。 读数
  考虑和未使用：在每个框架的中间逐帧分割脚
  带（尾部或裙带上的裙带算作脚），向环路的最低行（一个体
  将其种植的脚读取为抬起），并计算步幅或达到峰值（计数不是
  从一种视图到另一种视图稳定）。 脚分裂在盒子的
  的实心立柱的中间 `FOOT_ROWS` = 0.03 的循环。 对于每一帧和一半，它的升力是一半的
  最低实线结束在框架自己的最低行上方，作为盒子高度的一部分。 一个步骤是
  运行 `LIFT_CELLS` = 2 个或更多帧（圆环）提升 `LIFT_MIN` = 0.010 (1 %) 或更多。 两个
  运行的两步是两个步骤，只有在其升力下降到 `DOWN_MAX` = 0.006 (0.6 %) 或
  下 在它们之间（只下垂的脚是一个步骤）。 只读两半的地方； 环
  中的步骤按其最高帧顺序排列； 同一个脚两次，其中两个邻居（其中最后一个和
  ）是一半。 `video-cycle-align` 读取 `--view` 为
  back 或 back_diagonal 的每个对齐循环：报告行和 `cycle_align.same_foot` 记录 `read`、`order`（例如
  “RRL”、图片一半L和R）、`steps`（各：`half`、 `frames`、`peak`、`lift`）、`twice`（
  相邻步长的对数，按其最高帧数）， 和 `clip`。 `video-loop` 读取
  剪辑的长度（在任何引线后）的切割长度（在任何引线后），每个行走或运行它都会在键控
  每次行走或跑步的框架都会切割，并将其记录为 `clip_feet` 在 `strip.json` 及其报告：
  `length`，`cuts`， `same_foot`（同脚两次步数）、`alternate`、`unread`、
  `seam_in_step` `same_foot_at`（每个剪辑帧的第一个剪辑帧）。 缝隙落下的切割
  在一个台阶内，一半在其最后一帧和它的第一帧被抬起，被分开，既不是
  交替的，也不是两次踩着同一个脚，并且不在 `same_foot_at` 中； 环形，它将两个
  升降机连接到一个接缝处，因此将一脚举升为两次，将
  接缝中的第二个升降机隐藏在中，该升降机在中段跳跃并读作交替； `same_foot`、`alternate` 和 `unread` 计数
  其他切割。 记录任何视图； 对齐方式读取它的视图读取脚的位置。 在
  下默认的`--same-foot warn`，警告说：“<loop>：再次拍摄这个方向（相同的脚）：
  连续两次步进同一个脚： 自己的右脚举在框架A和B处，其他
  脚之间没有一步（RL环绕循环...）；对齐不会改变步骤显示的步数”（使用
  “再次切割” （同脚）” 重新切割的地方，并“再次剪切或拍摄此方向
  （相同的脚）”，其中重新切割或重新获取），然后从 `clip` 开始： 它的每一个剪辑 n 框架
  long 的长度是 so （c; s of c; j more with seam in a step, the seam in a step, the the seam lift
  ）：每个循环的步骤两次，所以切割 又无济于事，再次拍摄此
  方向（仅当J不是0时分号后的部分）； 或：m 的 n 个切割交替，剪辑中其他地方的切割
  可能交替； 或：未读取剪辑的剪辑（在视频循环记录的
  clip_feet），因此不知道另一个剪辑是否交替。 下 `--same-foot refuse`，这样的循环
  在重写任何内容之前停止集合； 消息命名每个
  loop 如上加上“在重写任何内容之前停止--same-foot 拒绝）”，报告是
  写的 `applied: false`, `refused: "same-foot"`, 和 `same_foot` （每个循环的目录、名称和
  读取）。 默认值不会拒绝，因为该应用程序还不知道此拒绝，并且会将其重新设置为
  。 报告的 `same_foot` 键为模式命名。
- **a 跳转：named**（`cadence.screen_steps`，`cadence.screen_record`）：对于每个步骤
  自己的帧（`cycle.source/`，步骤 `i` 从帧 `i` 到 `i + 1`，最后一个步骤
  帧到第一个，即切缝的接缝），`cadence.screen_steps(frames)` 读取盒子的平均绝对
  亮度差异（0 到 255） 适合 (`whole`) 及其
  最低 `cadence.SCREEN_ROWS` = 0.30 (`legs`; 带状单元的最低 其 406 px 中的 125 个），在
  `READ_HEIGHT` 410 像素中读取。 原因：节拍只读取脚走的腿路径（
  盒子的最低 10%）； 两幅画分别拍摄了一个姿势（双腿分开，下一步交叉，尾巴向上）移动
  的脚小而改变图片，因此节拍通过了它们，而屏幕看到它们。 跳转
  规则（`cadence.screen_record`）：一个步骤是跳跃时，越过盒子或其腿上，它至少是
  `cadence.SCREEN_JUMP` = 2.0 乘以循环的典型步骤，至少 `cadence.SCREEN_ALONE` = 1.3
  每隔一步的时间。 典型的步骤是循环步骤的上四分位数：在
  上，每个步骤都是图纸变化，在二或三步上，大多数步骤都没有改变，上四分位数
  是图纸的变化。 绘图更改都相同的循环名称无； 具有两个
  步骤的循环也是如此，但也不是 1.3 倍于另一个）。 阅读地点：在切割自己的框架上，而不是在
  上的对齐框架：对齐的框架跨越两个或三个切割的框架，它在
  旁边展开了一个跳跃 隐藏它。 读取每个对齐的循环，无论其视图和任何
  `--between`。 记录：每个循环行和 `strip.json` `cycle_align` 增益 `screen`：`whole` 和 `legs`
  （每一步），`typical`（每个区域），`jumps`（每个：`step` [I，i + 1] 作为帧 `cycle.source/`,
  `seam` 为最后一步，`whole` 和 `legs` 每个 [CHANGE， 乘以典型步骤，乘以下一个
  最大步长]，`at` 对齐（转动）环路的间隙 [K，K + 1] 显示它）和 `limits`
  （`jump`、`alone`、`rows`）。 `retake`中的原因：在切割中的跳跃给出了`filmed-jump`
  的原因（详细说明`filmed_jump`：`steps`， `at`、`whole`、`legs`、`remedy`“recut-or-retake”）：跳跃
  在那里摆姿势，对齐不会改变姿势显示； 剪辑放映
  另一个没有跳跃的循环，同一剪辑的剪辑将其移除，在没有的地方，
  新拍摄做。 接缝处的跳跃给出了 `seam-jump`（详细信息 `seam_jump`，相同的键，`remedy`
  “recut-or-retake”）：另一个剪辑的剪辑 可以关闭它保持的姿势； 新的拍摄可能不需要
  切割来关闭那里。 限制 `screen_jump`、`screen_alone`、`screen_rows`。 现在的原因顺序：
  `held-drawings`、`filmed-ghost`、`filmed-jump`、`seam-jump`、`broken-beat`、 `same-foot`。 警告线：
  “<loop>：再次剪切或再拍摄此方向（Filmed-Jump）：在两个
  帧之间跳跃，从第30帧到31帧之间的跳跃 cycle.source/ 图片在 255 中的 22 个中的 22 个比图框上的 36 个
  在它的腿上， 2.10 和 2.50 次切割的典型步骤和 1.50 和 1.80 乘以任何其他步骤（
  循环的第 13 至 14 帧）；对齐不会改变姿势 a Take 显示。
  另一个没有跳转的循环，那里有一个切割修复它；它没有，一个新的 take 。 接缝：
  “<loop>：再剪一次或再次拍摄这个方向（接缝跳跃）：切口的接缝跳跃，从框架...；
  剪辑的另一个剪辑可能会关闭 它保持的姿势，新的拍摄可能不需要剪辑来关闭那里”。
  Python调用者：`cadence.screen_steps`、`cadence.screen_record`、`cadence.SCREEN_ROWS`（0.30）、
  `cadence.SCREEN_JUMP`（2.0）、`cadence.SCREEN_ALONE`（1.3）、`align.RETAKE_JUMP_REASON` （“电影跳跃”）、
  `align.RETAKE_SEAM_REASON`（“SEAM-JUMP”）、`align.retake(..., beat=None, feet=None, screen=None)`。
- **smear和熔体，每个制造的Frame**：`cycle_align.smear`列出了每帧Rife，其
  `method` — `rife` (KEPT) 或 `nearest`（取而代之的是源帧） — 其 `faults`，其
  自己 鬼读（`ghost`，下方；`null`，屏幕没有读取循环），其交叉淡入淡出
  读数和`look` （`crossfade`，下文 — 命名，从未评判），它打开的
  在其轮廓中没有源帧的孔（`hole`，下图），线一源
  框架绘制的部分强度在自己的制造框架中作为双轮廓
  （`doubled`，下方），以及它的两侧没有源框架 (`rife.smear`):
  - `dark_excess`: 暗区内的暗像素（70/255下的亮度）
    计数，作为其固体像素的一部分——黑色涂抹将其提升，只有
    移动（帽子，手表）不会移动的黑暗部分。 超过 0.1 % 是故障 `smear`。
  - `outline_loss`：帧的覆盖边缘（来自0.1的ALPHA，所以一个苍白的鬼肢边缘
    计数），在 2 px 内没有深色实心像素的共享，超出概述的
    邻居的一部分，作为其边缘的一部分。 交叉太远而无法流动的腿融化成一个
    形状的填充物，并在它们与空气相遇的地方失去了轮廓； 留下作为幽灵的肢体没有。
    超过 5% 是故障 `outline` — 读取 `outline_shift` 的位置也超过 5%（下图）。 步骤
    流程保持其轮廓； 没有轮廓绘制的图形对没有没有轮廓的邻居
    没有任何损失，也没有被它判断。
  - `outline_shift` (`rife.outline_shift`)：对邻居的等级进行读取的相同边等级 —
    帧覆盖范围的每个像素的深度，最暗的实心像素有多暗 在它的 2 px 内，
    按顺序，对抗同一等级的较轻邻居的边缘，在更轻的地方计数
    比更轻的地方 **50/255** (`rife.OUTLINE_SHIFT`)，作为其边缘的一部分。 在读取的地方，
    故障 `outline` 需要超过 5% 的读数。 光是暗线就读出了一种中调描绘的艺术——棕色或
    画线，其色调位于 70/255 上——就像流失的地方一样，流失了任何地方：一条线
    音调打火机沿图中的 70/255 的另一侧落下，以及两个
    这样的图纸读作融化，但流畅地跟随他们。 排名软化的线条比 50/255
    更轻，无论艺术轮廓如何，都保持不变；
    线的整个对比度和丢失。 概述的艺术在两者上的读数相同，断层
    和以前一样是黑线； 比 70/255 更轻的艺术品仍然没有被大纲
    评判（下面的交叉淡入淡出说明了它隐藏的内容）。 在
    `tests/video/test_outline_shift.py` 的合成行走器上，70/255 两侧的两种色调（亮度 57 和 77），
    其线绘制 20 至 45 色调较轻，读取 `outline_loss` 57 % 和
    `outline_shift` 0； 将其腿线转为填充的相同图表为 24% 和 48%。
    50/255 是一个参考，就像 5% 一样，不是测量的最佳值：它位于
    软化线的电梯和去填充的线的电梯之间，一个 附近的框架值得一看。
    看不到的东西：比50/255小于它融化的填充物的线（中蓝色的深灰色
    鞋）与邻居相距不远 而不是一条软化的线，并且没有被解读为
    丢失——在其他地方概述的艺术中； 大部分边缘没有更暗线的艺术根本没有阅读此
    方式（下图）。
    只读**OUTLINED**邻居（`rife.outlined`；`null`）
    线评分：在每个线路上，至少 **75 %** (`rife.OUTLINED`) 的覆盖范围
    Edge — 2 px 内最暗的实心像素 — 比其填充的 50/255 更暗，
    其颜色来自 `rife.LINE_DEPTH` 内部 当身体周围的颜色
    被推出时（第 1 节），在边缘上方推出。 没有线条的艺术画没有线条不输：它的边缘是
    它的填充物，流动融化的部分——一辆被靴子洗过的苍白，一个小腿留下了一个鬼魂——出来了更轻的
    50/255 在其音调靠近的每个等级中，因此按等级读取排名
    将被保留。 黑线单独判断，就像它在这次阅读之前所做的那样：它
    拒绝的框架被更近的拍摄的一帧所取代，稍微不那么光滑，熔化的框架保持了
    的交付。 在
    `tests/video/test_outline_shift.py` 的合成步行器上，黑色 READ
    中概述的两色行者和步行者； 没有线条的步行者（皮肤腿、深色靴子、
    的主体）读数为 4%，其绘图与近靴水洗的 40 色调较轻 读取
    `outline_loss` 7.8 % 和等级，0 — 在暗线上拒绝，其中排名读数
    仅保留它。 75% 是一个参考，设置在绘制步行之间并由
    判断的框架上：有了它，没有被认为是被保留的框架被保留。
    `rife.LINE_DEPTH` 是出血深度的两倍（`rife.BLEED_DEPTH`）：测试行走者，
    在图 153 上概述了 2 个像素 px 高，在出血深度上读出大约一半的边缘，
    ，它的核心仍然占据线的内部像素，所有这些都在两倍处。
    跳跃修复（第 2 节）和对齐方式在它们制作的每一帧上读取它； 版本化的
    的措施 `video-loop-compare` 和 `video-loop-repair` 不要，并判断大纲
    黑线上判断轮廓。
  - `partial_excess`：部分覆盖的像素超出了更粗糙的邻居，作为
    的一部分的固体像素。 报告，未评判：一块融化的框架和一个干净的框架，上面写着一个
    框架，在拍摄的鬼魂旁边携带鬼魂而不加它——鬼屏
    单独读取框架上的部分覆盖。

  每个故障都是报表的 `warnings`（和 STDERR 和 `video-set` 的
  中的一条线） `warnings`），以`--between`为准：在`auto`下，它说更接近的源帧是
  那里（或其他，越近的是拍摄的幽灵）； 在 `rife` 下的帧被保留，以
  看看 `cycle/`。 报告计算
  远离 rife 的框架（`made_by_rife`）和那些被替换（`replaced`); 循环行列出了两者
  (`made_at`, `nearest_at`).

  为什么 `outline_loss` 而不是黑暗计数的另一面：两个图纸之间的一个框架
  的暗像素比黑暗的像素少 手表半隐藏，重叠腿之间的
  轮廓——因此一个干净的框架也读数低于零。 在两个轮廓的腿上
  (`tests/video/test_rife.py`) 的短步步读取 `dark_excess` -1.3 %，
  低于其长交叉的熔化框架 (−1.1 %)； `outline_loss` 在每个分数处的
  短步骤的读数低于 3%，熔化框架的读数为 32%。 5% 的线是一帧停止
  读数为一英尺的柔软，并开始读数为熔化； 它是一个参考，而不是
  测量的最佳值，无论哪种方式都值得一看。
- ** 鬼屏，每帧交付**（`interpolation_quality.ghost_screen`，`rife.ghost`）：
  A 视频模型 拍摄两人或三人行走的视频模型有时会在两张
  绘图之间留下一个框架——一条腿部所在和正在前进的部分覆盖范围。
  是在它自己的时间交付的，它是作为拍摄的，从未测量过的； 在它旁边制作的一个框架 rife
  携带了频段，并在该邻居中测量它没有添加任何东西。 因此，
  对齐所提供的每一帧都在其自己的覆盖范围内读取，而不是针对其邻居：
  - `ghost`：部分覆盖的像素（alpha） 0.1 至 0.9) 至少 **5 PX** 厚
    （`rife.GHOST_THICK`；一根抗锯齿的边缘或一根钥匙头发是一两根宽度的像素，而
    会侵蚀掉），作为帧的一部分实心像素。 超过 **0.3 %**
    (`interpolation_quality.GHOST_WARN`) `ghost`。
  - `ghost_window`：现在还在车身的窗户中读取了一个制造的框架的幽灵带（新的
    `rife.ghost_window`，常数`rife.GHOST_BAND` = 0.10）：
    至少`rife.GHOST_THICK`（5 px）的相同部分覆盖的像素，`rife.ghost`计数，但在windows中计数 第十个
    身体高，一次向下滑动四分之一窗，每个窗口都作为该窗口中固体
    像素的份额； 读数是最大的窗口份额，该窗口位于其顶部的
    分数中。 超过 **1.4 %**
    (`interpolation_quality.GHOST_WINDOW_WARN` = 0.014, 1.4 一个窗口的实心像素的百分比) 制作的帧
    有故障`ghost`，与全身读数相同的故障名称，虽然它的全身
    `ghost` 保持在 0.3 % 之下。 原因：一个源框架在肢体旁边有一个间隙，另一个有四肢
    在那里，Rife 可以混合两个覆盖范围，将肢体部分覆盖在间隙上，因此
    背景显示通过它（一个“看穿的肢体”，读作一条条带上腿上的一个洞
    大小）； 在整个数字上，该带是一个小的份额并通过了0.3 %的限制，以及孔
    阅读原谅它作为第一个源框架自己的差距； 在行中，它是一个很大的份额。
    一个微弱的带可以在 1.4 % 以下读取，因此它附近的一个帧值得一看。 它仅在
    帧 对齐的循环对齐（测量携带它），而不是在 `video-loop` 的跳跃修复框架上
    而不是拍摄帧的幽灵屏幕。 每个 `smear` 行（以及在 `retimed` 下再次制作的帧）
    记录 `ghost_window` 和 `ghost_window_at`（[FROM，TO] 分数）； 两者都是 `null`
    幽灵屏幕不读取循环。 一个框架被它的窗户评判为鬼，有一条警告线，上面写着
    “在 2.40 的带子上带一个部分覆盖的带子，在其身体的 10% 高处（60 到 70） %
    至少 5 px 厚，尽管 0.18 占其整个身体的百分比，一个看穿的肢体，一个幽灵”（以这种形式的
    为例），或者是 以另一个分数再次制作，就像任何有故障的帧一样
    Python 调用者：新的 `align.measure_made(frame, a, b, t, reads=...)` 返回每个测量 A 制作的
    帧由判断的帧。 再次，或移动的帧
    仅在其窗口读数下方为 `align.RETIME_WINDOW_MAX` = 0.006，
    1.4 %，除了没有故障原因：这样的帧是可选的，更近的
    源帧（带有断拍原因及其警告线）始终存在，而一个帧
    看穿比跳动的节拍更糟糕；因为
    看到的肢体被拒绝的部分通常带有相同的补丁，更多的是完全清晰的（alpha 下的 0.1， 所以没有部分覆盖），
    读数在 1.4 % 下，并且都可以看到。 每个分数都尝试记录 `ghost_window` 和
    `window_over`（条形），其中它没有故障，而是读取了条形。
  - 画面按照拍摄的方式读取循环（`cycle.source/`): `ghost_screen` 每个循环行和 in
    `cycle_align` — `limit`, `thick_px`，环路自身的`level`（其中值帧的读数）， `reads`、
    和 `ghosts` （每个 `frame` 的 `cycle.source/` 超过极限，及其读数）。 一个循环，其
    电平本身超出极限的环路被绘制部分覆盖 — 一个光辉、一个半透明的斗篷 — 不是
    判断的 (`reads: false`, with) `why`）：每个制作帧的`ghost`是`null`，没有让路，
    在`warnings`中的一条线 STDERR，以及在 `video-loop` 自己的切割输出中）说屏幕
    不读取它，因此交付它的人会看 `cycle/`。
  - 拍摄的鬼魂在它之后的源帧，或者在它之前的那个
    也是一个幽灵，在 `auto` 和 `nearest` 下； 像任何
    故障的帧一样，一个制造的框架让位于更近的源帧，或者在更接近的时间旁边的另一个是
    拍摄的幽灵。 `rife` 保留两个，命名。 在它旁边的两个帧是幽灵的幽灵是
    保存的，命名的，循环再次拍摄（`retake`，原因 `filmed-ghost`，下）。
    循环已经以相同的方式筛选了集合的长度。
  - 在 `ghost_at` (`at`,
    Ghost `source` 作为 `cycle.source/` 的帧、`ghost` 读数和帧 `taken` 的帧
    ghost 本身保存的地方，以及原因：`kept` 是 `no-clean-frame` 其中没有源帧
    除了它的时间是干净的，在任何 `--between` 和 `between-rife` 下，`rife` 都将它保存在旁边
    一个干净的），在 `warnings` 中有一条线（“源帧 5 是一个拍摄的幽灵（…），所以源帧
    6 旁边是“）。 `cells_from` 说每个单元相同。
    这样的牢房说： 另一个框架除了它所花费的时间，“拍摄的越近
    鬼”，或者更近的，“它旁边的画面也被拍到了鬼魂”。
  - 0.3 % 的位置：设置在绘制的行走中，在半绘制的框架（和框架之间）之间
    在它们旁边）一个人将其视为鬼魂，阅读在其上方，并且看到的框架
    干净，在它下面读得很好； 同类的一条，太小了，看不到地带
    大小，也在它下面阅读。 在 `tests/video/test_ghost_screen.py` A 的合成腿上
    边缘在两个或三个像素上软化读取 0.04 % 和 0.3 之间的带宽
    脚 2 %。 它是一个参考，而不是一个测量的最优值，它附近的一个框架值得一看。
  - 看不到的东西：一个框架 rife 将两幅图纸混合在一个轮廓中——
    近而远的靴子交叉褪色，同时轮廓保持完整 — 没有部分覆盖可读
    在这里不是鬼； 下面的交叉淡入淡出命名它。
  - `video-loop` 读取切割时与拍摄的相同屏幕，步行或跑步（`ghost_screen` 在
    的报告），并在其跳跃修复之前提供每个幽灵 它将其命名为方式（第 2 节）：作为切割传递的
    循环 - 一个方向，从不对齐，就像一个方向的运行一样 - 将
    显示为其他方式。 在它旁边的两个干净的帧之间的框架，否则它旁边的干净帧
    ，否则鬼保存和命名（`ghost_given_way`，`ghost_kept`，A `warning:` 线
    每个）。 它写入的切割是对齐的 `cycle.source/`，因此一组对齐后读取的切割
    已经给出； 条带元数据说明了什么。 在 `--repair off` 下，切割被交付
    ，每个幽灵都是 `warning:` 线命名 `cycle/frame-NNN.png`； 对齐
    再次筛选 `cycle.source/`，并在其旁边取一个干净的框架。 跳跃维修也拒绝了
    一个幽灵的提议。 `video-loop-compare`保持其版本化度量（`rife.smear`，
    [LOOP比较](loop-comparison.md)） 并且不读它； `video-loop-repair`自
    `source-restoration-v5`（[The Ghost Guard](loop-comparison.md#the-ghost-guard)）读取 切
    给鬼的方式是永远不会恢复的。 `source-restoration-v4`
    被拒绝，从不读为 V5，因为 V3 是 V4。
- **a 交叉渐变的轮廓 — 命名，不评判** (`rife.crossfade`,
  `interpolation_quality.looks`）：两个图纸的区别大于流量所能跟随的地方——腿
  跨过两到三帧宽的间隙交易位置 — Rife 可以移动覆盖范围和交叉淡化
  颜色：两幅图纸的靴子在一个整体轮廓内的部分强度。 没有部分乐队
  覆盖范围，身体内部没有更暗的东西，大纲 大纲规则只读到艺术的地方
  以近黑色的轮廓（它将 70/255 下的像素计为大纲）：轮廓比 70/255 更轻
  （灰色，浅棕色），相同的框架传递每个故障。
  - `crossfade`：在Windows中，两个源帧的车身高度的8%
    不同的是，一个窗口中有两件事——在普通混合的情况下，制作框架的实心像素
    两者在它自己的分数处，并且远离每个（在 5 px 厚的补丁中，超过边缘的柔软
    边缘），以及将源帧的强边缘保持在 60% 以下的框架（本地范围
    超过 7 像素，比 Rife 的模糊更宽，高于源的 95% 的一半：混合显示
    在零件高度处的每个边缘，移动零件的流动显示它整体，只是更柔和。 强边缘的
    像素丢失在这样的窗口中，在框架的实心像素上——窗户的大小是其大小的一半，
    使一个丢失的像素最多计入其中的四个（窗口是一个奇怪的窗口中的九个
    像素宽的数量）； 0 显示没有混合。 相对于源帧自身的边缘，因此
    调色板的亮度并不能决定它。
  - over **0.015** (`interpolation_quality.CROSSFADE_LOOK`) 该帧命名为：它的
    `smear` 行的 `look` 是 `["crossfade"]`，一个保持帧 (`method: rife`) 在
    中获取一行 `warnings`（“框架 14（由 Rife 制作）可以在其轮廓内交叉淡化两幅图纸……；保留”）。
    不是故障：`auto` 保留它，它没有给出任何方法，retake 规则不计算它。 一个
    交叉渐变，在
    中留下两幅图纸的线条强度，现在是一个双重轮廓（`doubled`，下面的子弹），它自己的错误， 和
    让位于； 交叉淡入淡出仍然只命名它。 双重轮廓之前是
    读取的，因为交叉渐变读数没有故障，所以对齐保持了这样的帧，原因是
    在下一个子弹中，它是关于那个阅读并且仍然成立；
    保持双线帧的帧从来都不是一个选择。
    交叉渐变读数在其线条上读取的远距离图纸之间的干净图纸，没有双重轮廓（0 灰色和黑色
    轮廓）并被保留； 另外，在 `tests/video/test_crossfade.py` 的合成腿上，
    在腿长的步长中形成了一个普遍的立式交叉渐变（它的彩色运行混合，其
    覆盖运行是 union) 现在让路在 `auto` 下，每个仍然命名要看； 在 `rife`
    下，它们被保存和命名。
  - 为什么读数而不是故障：与眼睛标记的帧进行检查，它不会分开它们。
    在绘制的行走中看到的框架交叉褪色阅读了很好的线，并且看到它下面干净的框架
    ； 在合成腿上（`tests/video/test_crossfade.py` 的行走者，其调色板不同
    32 种方式 — 轮廓黑色、棕色、灰色或无，靴子深色、中色、浅色或无，两条腿
    填充 — 四个步骤，三个分数，1,536 帧） 颜色混合的覆盖整个帧在
    209 of 384 中读取它 — 96 中的 74 个 灰色，故障规则捕获 2，但 96 中有 11 个绘制
    没有轮廓的干净的绘图，绘制，在 384 的 29 个中读取它，每 1 个
    在相距甚远的图纸之间 13 度或更多的步骤 灰色。 故障将
    让位于干净的框架并且仍然通过混合； 一条看成本的线路。 0.015 是在交叉褪色的框架和干净的框架之间设置
    ，一个参考，而不是测量的最佳值。
- **A Part Torn — 重叠包裹的 Frames** (`rife.passes`, `rife.torn`)：在两帧之间
  将自己的节拍分开的部分一次性移动（第 2 节，“重叠包裹”）、
  以及它在较小的部分上摆动的地方 — 尾巴上的尾巴 — Rife 的流动 将
  的小部分与它分开：手将其分成块，其大部分覆盖范围已消失，部分被覆盖。 在
  艺术画的没有线的艺术上没有任何内容可以读到它：没有线路可以丢失（并且大纲
  读数判断那些不太轮廓的邻居，尾巴与空气相遇的邻居），报道
  而不是在乐队中保持部分覆盖，没有什么会变得更暗。 Rife 的增强功能
  对 8 种方式（每次翻转和转置），并在时间上两种方式，结合了
  二进制并回馈一帧； 一次运行一个没有增强的时间，每个转弯，
  通过不同的猜测，准确地找到了流无法通过的方式。
  - `torn`：每像素，八个正向传球的平均值和八个
    的平均值将预乘的颜色和覆盖率分开 （`rife.passes`）； 其中
    大于 **0.05** (`rife.TORN_LEVEL`) 的像素 **3 PX** 厚
    (`rife.TORN_THICK`: 一个边缘的通道将一两个像素分开开出一两个像素打开，头发也一样
    按链重绘链）； 其中，**A TENTH**的最大份额为
    框架的身高（`rife.TORN_WINDOW`，约在 步行；至少 8 像素，
    窗口步进四分之一）。 在窗户而不是在车身上阅读，因此在大体上撕裂的一小部分
    不会丢失在其中。
  - over **0.21** (`interpolation_quality.TORN_WARN`) 帧被撕裂：故障 `torn`。 由眼睛
    设置在绘制的步行道之间，在看到的框架之间 — 一只手被拖到远处摆动的尾巴上，腿
    融化成一个形状，一个部分被加倍 — 读取它，以及框架 被视为干净，其中
    在其下读取； 参考，而不是测量的最佳值。 在
    `tests/video/test_loop_overlap.py` 的彩绘行走（第 2 节）上，手工上的框架读取 0.44 和
    0.26 和 swing 最多的 0.04 最多。
  - 只读重叠包装的帧：每个调用都按照其
    进行读取，在其他任何地方对二进制进行 34 次调用。 跳跃修复、简化的
    重定时和循环对齐使它们在步行邻居之间进行框架，移动 rife 携带，
    并且不阅读它。
  - 交付的帧是二进制的，而不是传递的意思：如果传递不一致，则平均
    混合了他们的猜测部分覆盖，将它们组合在二进制中的增强功能
    不是。 也不能为它读取二进制自己的增强调用：使用 `-x` 从 A 到 B 和一个
    从 B 到 A 的 AREGY 的呼叫没有。
- **A孔穿过一个四肢，每个制造的Frame**（`rife.hole`）：Rife运行一个帧的颜色和它的
  分开（第 1 节），如果一个步骤打开了一个源帧中的腿之间的腿和
  的间隙，则覆盖运行可以将该间隙带入颜色运行保持整个的腿中：
  透明带通过 腿，两边都充满。 没有添加任何零件覆盖是
  留下来阅读，腿自己的填充是带子周围的所有线； 比 70/255 更暗的填充
  （深色紧身衣，一双靴子）是暗线的轮廓，比这更轻的一排是按等级丢失的等级
  仅在 50/255 比同等级的源帧线更轻的地方，哪个光线
  艺术的其他地方（毛皮，没有黑线的头发）隐藏； 故障 `outline` 需要两者。
  阅读都不是一个洞。
  - `hole`：在图片外部实心（0.5下的alpha）下制作的帧像素
    不穿过它的实体（封闭的孔）无法到达，像素是源帧自己的
    在两个读数之一中，其中任一源帧在 **4 PX** 中具有实体
    （`rife.HOLE_REACH`，一个方形的邻域）该像素在该帧的时间所在的位置：
    放置（背景，静止，和间隙，或按步骤打开，显示它的框架
    打开有）； 或与整个图形一起携带两个源帧显示的运动
    整个人物。 从源帧 A 到源帧的分数 `t` 的位置
    B，它的一个像素位于运动后退的`t`中，位于其上的`1 - t`中的B处（四舍五入）
    所以两者是整个运动分开的）。 整个人物的运动仅从两者测量
    源帧，绝不是来自制造框架或 rife 的流程：在所有三个框架上的盒子上方
    实体，盒子中的每个像素都被读入它所在的 A 位置和 B 所在的位置，以及
    采用预乘颜色和覆盖率最小的平均绝对差的运动
    （领带走向较小的运动）。 单程跟随身体高度的 20%
    （`rife.HOLE_TRAVEL`，0.2），从粗到精细搜索：在两个幂的方块中汇集
    单程最多24像素（`rife.HOLE_COARSE`，24）
    在每个更细的水平面上更粗的运动到像素。 第三，无论携带它，一个洞
    这两个读数离开是源帧自己的所有像素，它是每个孔的一个孔
    源帧：配对。 它读取孔，而不是运动。 这里的一个孔是一个 8 连接的部分
    帧的封闭像素：在打开 5 px 时，它们保留像素的位置
    方形 (`rife.HOLE_THICK`)； 一个源帧，它们由一个 3 px 方形
    (`rife.HOLE_SOURCE_THICK`, 3) 打开，因为在源帧的时间间隙可能会更薄一些。
    每个孔都被读取为其面积（像素）、质心、形状（其
    像素的两个主要的第二个时刻，每个矩阵加上 1/12，因此转动和生长
    保持原样）和周围的颜色（平均预乘颜色 该帧的实心
    像素从 5 到 8 像素输出）。 制作框架的孔与A孔和B
    孔配对，其中两个源框架孔的面积在彼此之间的4倍范围内
    （`rife.HOLE_PAIR_AREA`， 4.0），每分钟2次内的形状（`rife.HOLE_PAIR_SHAPE`，2.0）
    和周围的0.12内的颜色 (`rife.HOLE_COLOUR`, 0.12, 0 到 1), 和
    他们的质心在最平方 (2) 倍的到达处所遵循的运动 (20 %)
    机身的高度，如此对角）加上 4 像素相距； 并且在制造框架的孔中的
    区域范围在其范围的25％以内（`rife.HOLE_AREA`，0.25：至少0.75乘以较小的区域
    最1.25 倍数大），其形状在1.3 每时刻的次数
    (`rife.HOLE_SHAPE`, 1.3），在每个0.12内的颜色，以及它的距离内的4px
    加0.1内的质心 （`rife.HOLE_PATH`，0.1）在`t`上的点上的
    A 孔的质心到 B 的孔。 配对只读取制作的框架的孔，
    前两个读数（到位，并与整个图形一起携带）离开，即保持一个孔
    像素这两个读数不会给出源帧。 一个洞，这两个像素
    读数给出源帧不需要一对：它已经是他们的，无论是它们的孔中，它的任何一个
    谎言。 对一对一：A 或 B 的框架中没有孔是两对
    拍摄，因此每个源框架的孔都解释了成对的孔之一。 在所有对的组中
    可以一起拿，套装是对最多的洞； 其中，最少的那一位
    总成本。 相同的帧总是给出相同的集合。 一对的成本是：
    制作框架孔的面积在两个源框架的范围之外的对数
    孔的区域，它与 `t` 点的距离，它可能是什么，它的形状有多远，
    制作框架孔和两个源框架孔的颜色差异
    0.12，以及两个源的孔的距离可能超过它可能是什么。 如此相似的孔移动
    各自保留两个孔，但它们的接近运行。 共享一个洞的对，
    直接或通过其他对，形成一个群组，分开搜索。 首先一个精确的深度首先搜索
    询问一组是否配对组中的每个孔：从最少对的孔中仍然
    免费，它尝试每个孔的免费对，最便宜的第一个，并且不留任何孔 未配对； 它
    切割一个分支，其中一个洞没有自由对，或者剩下的洞不能每个孔保持一个
    孔，或 b 的一个洞，它们自己的空对中的孔（二分之一）
    匹配，检查每个源帧）。 在它找到这样一个集合的地方，组中的每个孔都是
    配对的。 在没有这样一套的情况下搜索结束的地方，第二个精确深度首次搜索找到最少对的
    集合：从最少对的孔中仍然可用，它尝试每个免费的对
    最便宜的第一次，然后离开洞 未配对； 它切割出无法将更多孔与
    配对的分支，而不是找到的最佳套装，或以同样多的成本，并在每个孔的一组配对上停下来。 每个
    搜索最多需要每组 5000 步（`rife.HOLE_PAIR_STEPS`，5000）。 第一个运行
    经过他们，第二次运行； 第二个搜索经过它们的组没有配对它的一个孔，
    并且帧让位于更接近的源帧。 在一行或类似
    孔的每个孔中的每个孔都成对的情况下，第一次搜索需要每个孔一个步长和一个（196 个孔的网格，197
    步骤）。 在合成框架上，没有组超过 5000 步； 最常用的是258，由
    第二次搜索，在一个由 36 个孔组成的网格上相隔 24 px，一个源帧关闭了一个空穴（
    帧在任何情况下都会让位）。 在随机的 8 到 96 个相似孔组中，每个孔都有自己的两个
    孔，在自己的三个位置内最多有 5 对，以随机的代价，第二次
    搜索仅运行 5000 在 4000
    组的 651 组上找到一组配对之前的步骤，尽管每个孔都有自己的两个孔，但这样的框架会让位； 在它之前的第一个搜索
    上，在 17. 剩下的情况下是一个命名的读数边界。 制作的框架从不
    用于测量运动，并且永远不会读取 RIFE 的流量。 运动和配对仅在帧上读取
    在就地读取后保持一个孔，并且仅在第二次读取后保持一个
    的帧上配对。 区域至少 **5 PX** 厚（`rife.HOLE_THICK`，宽广的
    打开：针孔或抗锯齿缝隙 A 像素 或在
    之后取出两个大开口）作为其实体像素的一部分。
  - over **0** (`interpolation_quality.HOLE_WARN`) 框架有一个穿过肢体的孔：故障
    `hole`和`auto`在`warnings`中获取较近的源帧，其中表示
    框架在其身体的给定份额上方打开了一个透明的孔，至少 5
    px 厚，其中两侧的源框架都没有一个，一条穿过肢体的间隙，并且
    更接近的源帧在那里； `rife` 保留它，命名。 两个源帧都有一个间隙，
    由身体的运动携带，位于从一个源帧的途中的框架中
    有它到另一个拥有它的地方； 移动得足够远，它来自 5 px 以上
    源框架有它，单独的读数会把它当作一个洞并给出一个
    正确的框架方式。 一个源框架有一个间隙，在框架之间的一半打开，而图形
    移动，位于该框架以相同的方式所在的位置。 两个源帧都有一个孔
    一个部分携带，而人物的运动没有，由配对保持：部分移动
    保持、平坦或有图案的身体，部分转动、生长、剪切或摆动。 没有动议
    整个人物承载着它：停留在小部分的身体，一个转动或成长的身体
    间隙在于整个画面没有运动的地方。 它是每个源框架的一个孔，
    在面积、形状和周围的颜色上都一样，它位于他们之间的路上，所以无论
    携带它，它都是他们的。 配对通过它是什么来告诉洞穴，而不是一个运动将
    带到哪里。 跟随整个图形的运动并将孔配对，将这些间隙保持为源
    框架自己的； 流经一束头发打开的间隙 与通过
    leg.
  - 的方式读出的方式相同：穿过腿的边缘而不是内部的带子到达外部
    并且没有孔（大纲读数） 像以前一样阅读它的优势）； 孔内4 px内的一个孔
    源框架在任何位置或整个图形的运动携带它的位置被读作该孔，
    无论它是什么：在一排类似的孔中沿着行移动 就它们分开而言，
    孔位于源框架孔的 4 个像素内，并被解读为它们（一排
    四个孔 8 像素正方形，相隔 24 像素， 在沿着行移动 32 像素的盘子上）； 而在
    的柱子中，三个孔间隔8个像素，24像素，在一块板上向下移动32像素，中间的孔关闭在
    的第二个源框架中，在中间孔之间的框架中， 两个源的孔
    帧，所以就地读取将其读作它们的，尽管它比第二个
    源帧多一个孔（最后一个孔与它自己的两个孔对；保持帧之间的帧：图 10）。 一个
    孔 配对的边界是源帧自己的：没有
    超过 4 像素和 0.1 两个源帧的孔之间的距离（6 个 px 和 6 个
    PX）的距离 48 像素 是 8.5 PX，其中 8.8 PX 被允许通过），或 1 个较大的
    或比它们的两个更小，长达四分之一。 配对的边界是一个孔停止
    是他们的，框架让位于更接近的源框架：一个孔与
    源框架的孔（其面积超过其范围的四分之一，或其形状更多
    比 1.3 时间超出他们的时间）； 在他们之间的一个洞里（离点更远 `t`
    超过 4 像素和 0.1 他们的距离，就像一个盘子在它的路上拉了 12 像素，或者在它所在的地方画的
    在 t 0.8 在 t 制作的框架中 0.5); 两个源帧的孔相距比平方（2）倍
    到达和 4 个 PX (77.5 PX 上的主体 260 px: 一个中心移动 80 的板 px，或从其上方 100 px 处旋转 60 度的
    ，其中心移动 100 px）； 和两个源帧的
    孔，其面积相差超过 4 倍（板生长的 2.2 次数）。 一个差距只有一个
    源帧有，即就地读取和整个图形的运动都没有
    没有可配对和让路：一个间隙只有一个源帧打开（在另一个半处关闭）
    在框架之间打开）在一个部分移动到一个停留的身体上，平坦或有图案（通过测试固定
    ）。 读数不能告诉从一个带中的一个带子中的一个
    源帧间隙中的覆盖范围：两者都显示出一个源帧的间隙，而在另一个中没有显示出一个源帧的间隙。
    配对仅读取前两个读数留下的孔。 其中，每个源框架的孔
    解释了一个：比源框架中的一个多于源框架的孔让位于，因为
    的孔中的一个孔更多地与它们的板一起移动，在它们两个之间或经过 行的末端，或一排的
    移动到中途（图 8）。
    前两个读数留下的一个比源帧多的孔被读作它们的一个，它与一个源帧的孔和
    的其他孔相匹配，其自身的孔在框架之间 前两个读数已经给出了
    源帧（这些孔不带一对，因此它们的源孔是免费的）。 再一中途
    一排静止的两个孔之间，或整个图形所携带的行之间，位于一个
    源帧的孔和另一个的下一个放置的位置，并与它们配对（图 12；和图 1）
    8 行静止不动，绘制一个更高的像素，中间有一个孔。 一个间隙的双胞胎
    整个人物与 Gap 自己的两个位于 Gap 的路中配对； 距离间隙为 5 px
    或更多（或第二次读数会将其取为间隙），它需要间隙的宽度
    和 5 px 以在 4 px 范围内，并且 0.1 间隙移动的距离，因此只有一个狭窄的间隙移动到
    一：间隙5 px宽移动67.9 px（48 px 和48 down），其 旁边有双 10 像素； 11 px
    旁边，它让位，一个 8 px 宽的间隙，旁边有双 13 px 让位（图 12）。
    在该框架上，大纲读数给出了框架的方式，读数自己。 半开口间隙
    整个数字（图 3）由第二次读数保持。
  - 只在对齐的帧上读取（`hole` 在每个 `smear` 行中）。
    `video-loop`的跳跃修复，其重新计时和重叠包裹（第2节）没有读取它，
    版本的测量也没有 `video-loop-compare` 和 `video-loop-repair`。
  - 在 `tests/video/test_inbetween_hole.py` 的合成样例中，图 1（带轮廓的矩形
    ，腿填充比70/255更暗，一根带腿侧的源框架 并排与其他
    之间的间隙），通过其
    远端读取`outline_loss` 0，具有8px宽和40 px之间的帧之间的框架。 `outline_shift` 11.3 %、`ghost` 0 和 `hole` 2.69 % (它自己的 320
    像素作为身体的份额）； 整个图形的运动为 0，因此前两个
    读数都没有显示带所在的间隙； 两个源帧的唯一封闭孔是手臂和身体之间的
    间隙（320像素），制造的框架保持在原位，因此
    就地读取了使框架的臂间隙 到源帧，它不需要一对；
    波段由前两个读数留下，它唯一可能的一对，两个源帧的臂
    间隙不适合：该频段位于距离 T 点的距离上的 25 倍 0.5 在这些间隙之间
    比它的方式让它通过，它的颜色与他们的颜色相差 6 倍，是让
    穿过的 6 倍，所以乐队没有对并且被读取 整体。 绘制的框架，臂间隙移动了 3 像素，
    针孔宽 3 像素，空框读 `hole` 0。在图 2 中（A 120 x 180 px 主体） 8
    40 px 间隙，移动 0 到 32 px，从 24 px 上的间隙位于 5 px 和更多
    源帧的位置 （仅在 1.50 % 到位），但整个数字运动
    携带它：`hole` 0。在图 3 中（在靴子中的腿上有一个 90 像素宽的腿，在靴子中的腿上的腿部宽度缩小了下面的间隙），
    移动 30 px 时半开间隙位于分开框架的位置（300 px
    到位），但整个图形运动承载它： `hole` 0； 通过
    移动体切割 8 x 40 px 频段，它读取 `hole` 2.88 %（320 像素）和 `faults: ["outline", "hole"]`。 在图4
    （A 200 x 180 px静止体，40 px方形零件和14 px方孔移动32 px）中，
    整个图形的运动是 0，所以前两个读数离开孔； 它是每个
    源帧的一个孔，它们在它们之间以 32 像素的速度行驶，因此它是配对的：`hole` 0。在图 5 中
    （一个主体 保持，图案，上面有一个零件，一个孔穿过零件的中间，部分
    从一个源帧移动到另一个源帧，每个帧之间的位置正好在它的位置绘制）： (i)
    检查点验证器的 框架：200 x 180 px 的车身，每 6 px 宽 3 px（较浅的
    颜色 40 级），在 260 x 220 px 画布上，部分 24 px 带孔10像素的正方形，
    移动32像素：整个图形的运动为0，就地读数离开孔
    整体，100像素或 0.28 身体百分比（在洞口周围的盒子上读取的运动将需要
    一种将条纹铺在自己身上的）； 该孔是每个源帧的一个孔，与
    相配，因此它是配对的：`hole` 0，并且两个单元都保持为 made，字节换字节。 (ii)
    a 240 x 260 px 在 300 x 300 px 画布上 5 种图案（条形 3、2 和 6 像素宽
    6、4 和 12 px 上下运行；条纹 3 px 宽，每 6 px 穿过；检查 4 个
    px 正方形）在 15、40 和 120 对比中，第 24 部分， 40 和 60 px 方形带孔 10、17 和 25
    PX Square：移动 32 和 48 像素 `t` 0.5，并移动 16、32 和 48 像素
    对角线和对角线 `t` 0.25 和 0.75 在对比度 40 的 3 像素条纹上，每一个
    中的每一帧读取 `hole` 0（测试中列出的动作是运动读取的运动
    圆形孔的盒子在一些
    图案上占据了身体的静止或自己放置的条纹）。 重新采样到八帧（`t` 0.25、0.5 和 0.75），24、40 和 60 像素的零件
    对角线移动了 32 px，24 px 部分在条纹上移动了 48 px，对比度 120 保持每个
    制作的帧，字节为字节。 在图 6 中（一个 260 px 的躯干 120，在块 4
    px 每个打火机的整数，最多可达 200 级，右侧有一个手臂
    边缘：上臂和前臂位于该边缘，并与手臂的外侧相连，
    所以手臂和躯干之间的间隙，16 x 12 px，在其左侧有躯干边缘，将手臂放在
    的其他三个侧面； 手臂在间隙上方达到 48 像素和下方 52 像素，并向下移动 40 像素
    从一个源帧到下一个源帧），间隙位于另一个源中的手臂覆盖
    帧的位置，因此就地读取离开它，整个图形的运动为 0（运动读取的运动
    圆形的盒子会占据躯干的静止）； 它是每个源帧的一个间隙，类似于
    和ARM的方式，因此配对：`hole` 0 AT `t` 0.25， 0.5 和 0.75 ，并重新采样到
    每一个帧都被保留，字节换字节。 边界，通过测试固定：一个部分 30 px
    方形移动 32 px 穿过一个物体，一个 14 px 正方形的孔在一个源中打开，一个 14 px 正方形通过它在一个源中打开
    框架并在另一个框架中关闭， 框架中的 8 px 正方形（半开度）：在普通车身
    和 3 个 PX 条带上，它读取 `hole` 0.10 %（其 64 像素）和两个单元都是
    提供给更近的源帧，使用 `faults: ["hole"]`； 第二个源帧的零件上没有
    孔来与之配对。 在图 7 中（一个主体 240 x 260 px 在 300 x 300 px 帆布
    上保持，条纹为 3 px 宽，每 6 像素宽 3 像素（40 级较浅的颜色）或 平原，带
    板上（|u| < 24 和 |v| < 28 px 轴）和间隙（|U| < 6，|V|
    < 16， 所以 11 x 31 像素在整个像素上）； 在一个
    中的每一帧之间，从一个源帧到下一个源帧的位置之间的每一帧：板的中心移动，板转动，
    在它周围生长或被剪切，或者盘子从一个 在其中心上方的点 100 px 上，(i)
    第三检查点验证器的框架：当它在
    条带上移动 48 像素时，板材旋转 60 度。 整个图形没有运动的间隙，就地读数离开
    整体，0.55%身体； 它是每个源帧的一个孔，同样在路上，所以它
    配对：`hole` 0，并重新采样到四个，到八个（`t`） 0.25、0.5 和 0.75 各路），
    每一个帧都被保留，字节换字节。 盘转90度，长2倍，
    移动48px时，由0.6移动45度（其中心移动76.5） px，在 sqrt(2) 倍内
    52 加 4 或 77.5 PX，在这个主体上，在条纹上保持不变； 在平原
    主体每个读 `hole` 0（平板，盘子摆动 45 度是为 `smear` 提供的，它自己的读数
    ）。 (ii) 板转 0 到 90 度，生长 1.1 至 2 次，或由 0.15 剪切至
    0.6 当它在条纹上方和平原上方移动 0、24 或 48 像素或摆动 10 到 45 度时
    身体在 `t` 0.5，并在它移动到条纹处时转动 `t` 0.25: 读取所有 125 帧 `hole`
    0. (III) 边界，在任一体上：板移动 48 px，其间隙为 16 x 40
    px （1.9 乘以其面积，其中四分之一允许通过） 读取 `hole` 1.04 %； 其
    间隙18乘18（其较大的力矩2.8比其面积小，1.3时间让
    通过）， 0.52 %; 盘子上画了12像素的盘子， 0.55 %; 绘制的板在它所在的位置
    `t` 0.8 在一个框架中 `t` 0.5 (14.4 PX 沿途，在哪里 8.8 px 被允许通过）， 0.30 %;
    生长的板块 2.2 移动 48 px 的次数（源帧的间隙相距超过 4 倍的区域
    ，其中 4 次通过）， 0.55 %； 移动 80 像素的板（其中心 80 像素从
    一源帧到下一帧，其中77.5 px在本体上通过，0.55 %； 和板
    摆动60度，其中心移动100像素，0.55 %。 每一帧都让位于更近的源
    帧，其中 `hole` 的故障中。 在图8中（同一个机体，其上有一个板120 x 40 px
    和一排四个孔8 px正方形穿过板，相隔24 px，盘子向下移动32 px
    从一个源帧到下一帧），绘制的帧精确地读取 `hole` 0 并保持
    的制作； 与行绘制的帧之间的帧也是如此，其中一个源
    框架的孔和下一个但另一个的中点接近于每个制作帧的
    孔作为自己的两个：配对采用了对最多孔的一组，因此每个孔都保留了
    自己的两个。 再用一个孔绘制，中间的两个孔之间，或在
    的最后两个之间，或经过行的末端，或其中一个孔以 12 像素移动到中途，
    中间帧测得 `hole` 为 0.10%（一个空洞的 64 像素），随后采用更近的源帧
    帧：每个源 框架的孔解释了制作框架的一个孔。 静止不动，
    行在帧之间绘制了一个更高的像素，就地读数为
    源帧提供了行的孔，并且读取了`hole` 0 并保持原样； 带一个孔的框架
    更多的中途描述了图 12。在图 9 中（同一体上有一个盘子，一排
    的两个、三个或四个孔 8 px 正方形穿过板， 相隔 12 像素，以弯曲的方式移动
    从一个源帧 (t 0) 到下一个 (t 1)： int(40 t + 20 t (1 - t)) px 和 int(32 t)
    px 在时刻t，与孔一起移动的板，或在孔穿过它时停留；
    有两个孔它是第四个检查点验证器的框架），帧之间绘制
    准确地说，在 t 0.5：它的每个孔位于两个源
    帧具有该孔的中点旁边 5 px； 4个PX和0.1的距离（51像素）、9.1 PX全部通过。
    第一个孔位于第一个源帧中第二个孔的中点和第二个源框架中的
    第一个孔：那对源孔对它来说更便宜，并且
    采取，它将留下第二个没有任何配对的洞。 对组的一组对
    的孔最多，因此每个孔都保留自己的两个：读取 `hole` 0 之间的帧，并将
    重新采样到四帧 制作的单元格被保留，字节为字节。 这适用于两个、三个和四个
    孔，板移动或保持（有三个和四个孔，每个孔但最后一个是
    ，与第一个源框架中的下一个孔同样便宜）。 边界，由
    测试固定，有两个和四个孔，板移动或停留：在行之前有一个孔，
    在第一个孔的方式上（它可以采取第一个孔的两个，但是 第一个和第二个
    不能同时保留它们：每个源帧的孔与
    他们的数量，没有更多），读取 `hole` 0.10 %（一孔的 64 像素）和
    之间的帧 更近的源框架； 随着行的最后一个孔在第二个源帧
    中关闭（它没有任何配对），它读取 0.10 % 并让位。 两个搜索都将
    限制为一步（`rife.HOLE_PAIR_STEPS`设置为1），既不在其中找到一个集合，因此
    图9的两孔框架中的孔都没有配对： 读取 `hole` 0.21 %（两个孔，128 像素）并给出
    方式。 在图10中（同一体，其上有一块40 x 90 px的板和一列3个孔8 px
    正方形穿过板，相隔24 px，盘子从一个源帧向下移动32 px
    下一个；中间的孔在第二个源帧中关闭），帧之间的框架正好在 T
    0.5 处绘制，其孔为 16 px 向下。 它的每个孔位于第一个源
    框架中的下一个孔，第二个孔位于第二个孔中：就地读数给出了帧之间的第一个
    和中间孔到源帧（第一个它 只留下一条 4 px 高、更薄的
    比 5 px 的条带，这不算；中间的 1 个位于第一个源帧的最后一个孔
    和第二个源帧的第一个孔），并留下最后一个孔，它位于
    在第二个源框架中没有任何东西，中间的孔是关闭的。 这两个人不采取一对；
    最后一个孔与自己的两个孔（每个源帧的最后一个孔）配对，帧
    读取`hole` 0之间并保持原样。 中间孔比第二个
    源帧有，就地读取为他们的，因为它位于
    的 4 px 内：读数不知道的内容（参见图 12 和它没有的子项目
    读取），通过测试固定。 在图11中（同一个机身，上面有一个105 px正方形的板；通过
    的板a孔8 px的正方形，第一个源帧和框架之间的框架与
    第二个源帧 关闭，并在其旁边有一个孔 8 px 正方形，从 (100, 100) 移动到 (152,
    148), 52 px 和 48 px; 它是第五个检查点验证器的 框架), 框架
    在 T 0.5 处绘制，其精确中点的移动孔，距孔内 10 px 的位置：移动孔内的
    在移动孔的方式（4 px 和 0.1 其 70.8 PX， 11.1 总数）。 就地阅读
    为源帧提供了适当的孔，因此它不需要对，移动孔将
    与其自己的两个对齐； 读取`hole` 0之间的帧，并重新采样到四个帧中都使
    保持，字节为字节； 它们也是由第二个源帧
    保留的孔到位的（在框架中和第二个源帧之间打开，在第一个源框架中关闭）。 图 12（A
    200 x 260 px 在 400 x 400 px 画布上以黑色勾勒出来，将整个从一个源移动到另一个源
    框架到下一个，有孔） 读数不告诉：与一排
    4个孔8px正方形，相隔24 px，身体向下移动32 px，中间两个中的两个
    在框架之间， 二次读数将行的孔带到
    源帧中，没有对，该孔与一个源帧的孔和
    的下一个，它的中点是 `hole` 0 并保持原样（图 8 的行
    静止不动，绘制一个更高的像素，中间有一个孔，其中一个孔更中间，就地读取
    将行提供给 源帧和孔多对相同的方式，图10的
    列）； 间隙 5 x 30 px，移动 48 像素，向下移动 48 像素（67.9 像素），并在帧之间移动 48 像素和一个类似的间隙
    10 像素 在它们之间的身体中），第二个读数带有
    的间隙，而间隙更多地位于源间隙之间的点处，距离T 0.5点，4个
    PX和 0.1的67.9 px (10.8 px)，配对读取`hole` 0，但轮廓
    读数为更近的源帧提供了这种帧方式；
    的差距为 11 像素，读取 `hole` 0.29 % 并在其故障中使用 `hole` 让路。 8 px 宽间隙
    ，其旁边有双 13 像素（再次将身体之间的身体 5 px），在 0.45 % 处。 在对
    的测试中单独（无帧）、二十个相似的孔，每个孔和多达五个
    的孔，以种子随机成本在其自己的三个位置内对源帧的孔进行测试，
    每一个孔都有一组配对：首先搜索一组共享一个孔的对
    将每个孔配对，然后，没有，对于集合最多的集合，每个搜索最多
    5000 步（`rife.HOLE_PAIR_STEPS`）；
    搜索最便宜的集合，经过 5000 步的搜索，并且不会配对，而搜索一组配对每个孔的集合中，
    一共 29 步，配对全部 20 步； 该搜索也超出了步骤，其他
    回答，这里没有配对。
- **a 双重轮廓，每个制造的frame** (`rife.doubled`)：其中rife流不遵循一条线
  绘制的艺术，一个源框架倾斜的靴子的顶部，显示其打开的椭圆形，以及
  其他植物平坦，显示出一条直带），它可以将线淡出到位，而不是
  移动它。 制作的框架然后显示源帧的线条，更轻，在源帧自己的
  位置，旁边的线上绘制的帧：双轮廓。 它的覆盖范围是完整的，所以 Ghost
  屏幕（部分覆盖率，Alpha 0.1 到 0.9，在 **5 PX** 厚） 褪色线
  比 70/255 轻，因此暗计数 (`dark_excess`) 不添加任何内容； 该线在
  主体内，不在覆盖边缘，因此两个轮廓读数（`outline_loss`，`outline_shift`，
  读取覆盖边缘）通过它； 它没有封闭的透明像素，因此 `hole` 读数为 0。
  交叉渐变读取名称 整个图纸混合在一起，使框架保持在 60% 以下
  源帧在窗口中的强边缘； 一个移动部分大部分并离开一行的框架
  保持其边缘，交叉淡入淡出是一种读数，无论如何都不是故障。
  - `doubled`：`rife.doubled(made, a, b)` 采用源帧 A 和源
    帧 B 之间的帧，无需分数。 一帧的线是其实心像素（alpha 0.5 及以上） 较暗的
    多于 50/255（`rife.OUTLINE_SHIFT`，与等级轮廓的对比度相同 用）比
    自己的亮度由正方形2.5 百分比制造的框架的车身高度（`rife.DOUBLED_WIDE`，
    ） 0.025; 固体，亮度为白色）。 比那个窗口更窄的黑暗笔画
    进入结束并且是一条线； 一个比它停留的更宽的深色填充物，没有线。 的像素
    当所有这些都保持时，一根源框架的线在制造的框架中以部分强度保留：
    那里有三帧坚固； 另一个源帧在它的 **4 PX** 中不画线
    (`rife.DOUBLED_SHARED`, 4, 一个方形的邻里)：一条线在任何强度上都是他们的；
    另一个源帧比这条线更轻，比 50/255 多； 制作的框架是
    比其他源帧更暗，比 50/255 多（线仍然看到）； 和
    制造的框架比另一个更暗的线对比的 0.8（线的对比）
    对比度是另一个源帧比那里的线轻多少； `rife.DOUBLED_PART`，
    0.8），无论是在像素还是在 **2 PX** (`rife.OUTLINE_REACH`, 2) 中最暗的像素
    在它旁边的全强度线，因为在一条线的软边缘旁边，流动移动。 这样
    像素计数他们构成区域 **3 PX** 厚的地方（由 3 px 正方形打开，
    `rife.DOUBLED_THICK`，3）。 由 **3 PX** 拓宽，触摸的人一跑。 跑步的长度是
    sqrt(12) 是较大第二矩像素的平方根，它是一个直的
    运行自身的长度。 读数是最长的运行长度，作为制作框架的主体
    高度： 0 其中制作的框架没有实心，或者两个源帧没有任何地方与
    相差 50/255 在所有三个体内。 它在源
    帧不同的框内读取，填充以使那里的每个像素都像整个帧一样读取。
  - over **0.03** (`interpolation_quality.DOUBLED_WARN`, 0.03的身体高度)
    双重轮廓：故障 `doubled`. `auto` 获取更近的源帧并写入一个
    线路中 `warnings`; 这条线说，制作的框架在它旁边留下了一条线源框架
    零件强度，超过了其身体的给定份额，一个双
    轮廓，并且更接近的源框架 （`--between auto`）。 `rife` 保留它，
    命名。 报告的 `smear` 行在每个制作的帧上携带 `doubled`。
  - 什么是源帧自己的，保留（每个指定的边界）：一条线两个源帧在
    **4 px** 是他们的，在任何强度的框架中（静态线 流
    软化，下摆都用两条线画）； 制作框架所携带的一条线超过 0.8 其
    对比度下携带的线路上携带的一条线是源框架自己的绘图（一个光源框架绘制的光线折痕，
    以自己的强度携带）； 流移动的线的软边位于 **2
    px** 全强度线，所以不读； 一条小于 50/255 的线比
    更暗，其他源帧显示没有看到和未读取的内容； 比
    关闭窗口宽的黑暗补丁是没有线的； 高或短的 3% 的跑步不是故障； 并且只读取所有三个帧都是实心的像素
    ，因为部分覆盖是幽灵屏幕的。
  - 一条线只有一个源帧绘制，其他线条在 **4 px** 中没有其他线（
    来或去的折痕，一个 眼睑线，一条通过腿覆盖或发现的线），留在
    部分的强度，以相同的方式读取，并且是双重轮廓：流动没有跟随它并褪色。
    这是一个故障定义，而不是例外。 读数不知道的部分：
    制作的框架沿其方向绘制的部分绘制，其中涂抹在一根线上回到一根源
    框架以部分强度绘制到那里，显示为左侧。 和剩下的线条
    框架不是实心（在轮廓边缘）的线条没有被读取，因此双线
    主要位于轮廓边缘的交叉淡入淡出可以在线下读取。
  - 其中 **0.03** 坐落：在画线之间的画面上，用双倍的线条看到的画面之间设置
    靴子的顶部逐渐消失在一个源框架倾斜的位置，在框架顶部绘制的画面旁边），上面写着
    ，以及被认为是干净或只有软的框架，读到它下面。 它是一个参考，而不是
    一个测量的最佳值，它附近的一个框架值得一看。
  - 只在对齐的帧上读取（`doubled` 在每个 `smear` 行中）。
    `video-loop`的跳跃修复，其缓和重定时和重叠包裹（第2节）不读它，
    的版本化措施也没有读取。 `video-loop-compare` 和 `video-loop-repair`。
  - 合成数字 (`tests/video/test_inbetween_doubled.py`)：200 x 260 px 帆布上的一个数字，
    两条腿的外套，轮廓 **3 PX** 近黑色，一只手在外套旁边； 近
    行李箱在第一个源框架中提升了 18 像素，并在第二个源框架中种植。 靴子的行是 0.69
    比引导的填充更暗。 绘制的帧之间，第一个源帧的近引导
    线在其强度的 0.45 上铺设：`outline_loss` 0，`outline_shift` 0， `ghost` 0、
    `hole` 0、`crossfade` 0、无故障； `doubled` 0.102（运行自身的长度是引导的
    宽度）。 在 `auto` 下从两帧重新采样到四帧，使单元（1 和 3）采用
    更近的源帧； 在 `rife` 下，它们被保留，命名。 两个源帧的线条
    的一半是相同的，其颜色是图纸覆盖范围内的两者的普通混合的帧，
    也读取了该线。 a 折痕 第一源帧横跨 still 附近的静止位置，而
    第二不：留在 0.3, 0.45 或 0.6 它读到它的对比 `doubled` 让位； 左
    在 0.25 它比 50/255 在引导下，读数为 0； 绘制它的框架，以及
    帧。 读取 0 并作为制作的框架交付：
    绘图之间； 相同的模糊（半径 1.5 PX）或沿台阶涂抹； 一只手在外套上移动
    60 px，沿其方向绘制、模糊或涂抹（t 0.35 到 0.65）； 引导两个源
    帧用第二条线绘制； 下摆都用两条线画，在框架
    中软化到 60%； 一个光源框架绘制出一个轻微的折痕，以它自己的强度携带。
    每转的边界：左边的 0.28 的对比 made frame 有 0.1960 比引导更暗，
    就在 50/255 下，即 0.1961，读数为 0； 在 0.30 中，0.2076 更暗，被读取； 在
    0.80 读取，在 0.82 是源帧自己的行，读数为 0； 引导移动8 px，
    读数保留的旧线的像素太薄，无法容纳 3 px 的正方形，因此
    开口 3 px 将其移除，读数为 0； 移动了 9 像素，它们持有 1 个并读取 (0.092)； a
    黑暗补丁 10 px 方形一源帧绘制是无线的，一个笔划 **3 px** 宽是； 剩下的
    6列运行的是0.0294的主体，线下，超过7列0.0343，在它上面。 它的
    没有说出什么：手上的手涂抹在从 t 0.3 到 0.7 的 60 px 移动中，到达返回
    的线路 第一个源帧绘制并读取 0.063。
    `tests/video/test_crossfade.py`的行走者，从16度到3度的双腿闭合：它的绘图之间，
    交叉渐变读数在其线上读取的是灰色的线（原因是读数为NO 故障），以灰色和黑色轮廓读取
    `doubled` 0 并保留其字节； 它的颜色混合在
    绘图的覆盖范围是 0.098 在灰色和 0.37 在黑色和让位。 腿从 10 到
    5度，所有三个轮廓内的交叉淡化线条运行身体的0.0195（
    其余的双边边缘位于 轮廓，其中一个源帧不是实心的：在
    线下，保存。
- **WHAT `auto` 成本**：被替换的帧显示较近的源帧，因此有
  拍摄的步骤，最多半帧的时间，循环显示更少的不同图纸
  第二比 `rife` （但没有融化的之一）。 绘制在两张之间的剪辑在图纸之间有很长的一步
  ，所以它被替换最多； 落在小步上的框架保持活力。 腿是
  读取的，仅在帧与自己的时间对立时读取，当每一帧
  准时站立时，不花费任何成本。 对于节拍中断的循环中的每个帧，引擎会尝试所有其他
  `align.RETIME_T` 分数（0.15 到 0.85 0.05，十五分数；帧本身是
  ，其位置位于`BEAT_JOLT` = 0.25 时间，最近的
  自己的分数首先，并使每个人都很普遍。 有多少取决于
  腿在两个源帧之间在一拍之间移动的距离：大约十个，这对的步长大约是
  一拍长，其他十四个比节拍短得多。 不制造更远的部分
  OFF。 在进行点播的地方，跑步旁边的帧被移出自己的时间和由 Rife 制作的
  。 `--between-cache` 像任何制造的框架一样保留和重复使用它们。 结果：
  节拍中断，对齐的每一帧对齐数次，需要更长的时间；
  在其他地方，它的成本不高。
- **HELD 图纸 — 拍下 ** (`retake`, 原因 `held-drawings`)：
  剪辑 显示两张或三帧之间的图纸之间有一个间隙的两帧或三帧
  宽。 以其自身的速度播放，即有限的动画，每秒 12 或 8 幅图纸。 做得更长，
  或只是重新采样，每个间隙中的框架的长度是每帧夹子的两到三倍长的
  ，并且腿在其中交换位置 - 近腿在后面经过
  — 没有插值器绘制它们：流模型将两幅图纸混合成一个鬼魂或熔化的
  形状，`auto` 将其替换为更近的源帧和该图纸 保持帧
  更长：环路停在那里。 更好的插值器不是解决方案。 每帧都画一个。
  - ** 是切割的S**：`video-loop` 将其按键控的步进测量
    anchor 将一个帧移动两次，并写入 `strip.json` ([VIDEO
    管道](video-pipeline.md) 第4节：过切（`cycle_drawings`：`start`，`length`，
    `steps`、`hold`、`drawings_per_second`、`contrast`和`why` 读取）并在
    整个剪辑（`drawings`: `hold`, `drawings_per_second`, `contrast`, `frames`)。 对齐
    读取切割（`source: "span"`，循环的绘图以切割速率显示，
    剪辑在其下方的读数 `clip`）：一个夹子固定在它的部分长度和每个
    框架被剪切的地方被保留在它被切割的地方，所以从它的每个框架部分切割的循环不是
    ，因为剪辑读取 保持，并且从其保持部分的切割中没有通过，因为
    剪辑读取为每帧绘制的内容。 切割的步骤从它的第一个帧进入到
    的最后一个帧，循环返回到它的最后一个帧，因此从中间对开始的切割会显示为它所持有的对。
    少于 12 步的切割（`held.SPAN_MIN_STEPS`，剪辑读取的一窗口）不是
    自己读取的：剪辑的阅读架 (`source: "clip"`)，以及该行的 `span_why` 表示
    WHY — 就像在切割记录之前的循环切割一样。 两者都是通过重建来保存的。
    切割帧本身不被读取，而记录存在：`--anchor motion-auto` 每一个，
    使一对的重复可能不再是 1； 仅在任一记录之前测量
    的回路切割，读作环 (`source: "cycle"`)。
  - **The rule**: 保持切割时的循环命名（`hold` 2 或 3），集合的长度离开
    它在 **13 下绘制 A 秒 ** (`align.RETAKE_DRAWINGS_MIN`) 和 **ONE 或 More** 帧
    其图纸之间没有制作 (`align.RETAKE_UNMADE_MIN`) — 取自较近的来源
    框架（`auto` 的替代品，其中包括一个 Made Ghost，每次都在 `nearest` 下进行）或
    有故障并保持（`rife`）； 一个拍摄的幽灵一直是没有框架的
    在未制作的图纸之间，并在 `ghost_at` 中命名。 每个循环行都携带 `drawings` 和 `retake`（记录，或 `null`）：`reason`，
    `hold`、`source`、`drawings`（循环中）、`drawings_per_second_filmed`、
    `drawings_per_second`（在集合长度处），`frames_per_drawing`（间隙，以帧为单位
    对齐的环路、`unmade` 和 `limits`。 报告的 `retake` 列出了每个这样的循环 (`dir`,
    `name` 和相同的数字），一条警告线命名它（“再次拍摄这个方向
    （HELD-DRAWINGS） — …”，按两个循环共享条带名称的目录）和 `video-set`
    将两者纳入其记录。
  - **A拍摄的幽灵在IT**（原因`filmed-ghost`）旁边没有干净的框架：一个鬼屏幕
    两边的源帧也是鬼的时候的名字（一个整体的连续三个
    时间，在它们之间一次两个）作为拍摄交付 - 没有拍摄的框架显示
    在那里画画，只有一个新的东西才能解决它。 具有 **one 或 More** 此类单元的循环
    (`ghost_at` `kept: "no-clean-frame"`, `align.RETAKE_GHOST_KEPT_MIN`)
    持有； 一个幽灵 `--between rife` 放在一个干净的框架旁边 (`between-rife`) 是选择
    谁对齐它，不计算在内。 它的数量在 `ghost` 下：单元 `kept`，他们的
    `cycle.source/` (`sources`)、最高读数 (`ghost_max`) 和屏幕的帧数
    `limit`，带`limits.ghost_kept_min`。 它的线：“再次拍摄这个方向（电影幽灵）——
    框架 5 显示 Cycle.Source/Source/Source/Source Frames (S) 的源帧 10 和 Source Frames
    旁边还有拍摄的鬼魂……”。
  - **ONE 每个 Loop** 记录：`retake` 是一个对象（或 `null`）。 `reason`是第一个原因
    适用（原因顺序：`held-drawings`、`filmed-ghost`、`filmed-jump`、`seam-jump`、
    `broken-beat`、`same-foot`）和`reasons`每一个列出； 持有图数（`hold`，
    `source`, `drawings`, `drawings_per_second_filmed`, `drawings_per_second`, `frames_per_drawing`,
    `unmade`) 站在`retake`记录的顶层，如以前（仅限`held-drawings`
    适用），详细信息位于每个原因的 snake_case 密钥下（仅 `ghost` 仅在 `filmed-ghost` 所在的地方；
    `filmed_jump`带`steps`，`at`，`whole`，`legs`， `remedy`； `seam_jump`与`steps`、`at`、`whole`、
    `legs`、 `remedy`； `broken_beat`与`jolt`、`gap`、`over`、`named`、`remedy`； `same_foot` 带
    `order`、`twice`、`clip`、`remedy`）和 `limits` 携带每个人的（`screen_jump`、`screen_alone`、
    `screen_rows` 用于 `filmed-jump` 和 `seam-jump`；`beat_jolt`用于`broken-beat`；`lift_min`，
    `lift_cells`， `down_max` 用于 `same-foot`)。 `remedy` 说出可能修复它的内容：“重新拍摄”（再次拍摄
    方向），其中读取的夹子的每个剪辑都踩到同一个脚两次； “重新切割”（从同一个剪辑中再次剪下
    循环），其中一些切割交替； `seam-jump`的“recut-or-retake”（另一个
    剪辑的剪辑可能会关闭它所持有的姿势；新的剪辑可能不需要剪切到那里），用于
    `filmed-jump`（剪辑在没有跳跃的情况下拍摄另一个循环，从那里的相同剪辑的剪辑
    将其移除；如果没有，则新的拍摄结果）
    框架可以制造；新的拍摄可能不需要它们），并且对于夹子的切割的同一脚
    未读取。 在 `--between nearest` 下，`beat` 中记录了一个中断的节拍，但没有理由（
    选择故意占用更近的帧）。 每个原因都有一条警告线，它取代了
    早期的单独节拍和同脚线，报告的 `retake` 列表带有
    的这些循环。 一个保持幽灵的保持循环在其 `reason: "held-drawings"` 中使用 `filmed-ghost`
    读取 `reasons`，并且由于每个原因，一个新的 Take 修复两者。 Python 调用者：
    `align.retake(..., beat=None, feet=None, screen=None)`, `align.RETAKE_JUMP_REASON`,
    `align.RETAKE_SEAM_REASON`, `align.RETAKE_BEAT_REASON`, `align.RETAKE_FEET_REASON`, `align.REMEDIES`.
  - **NOT 命名**：一个保持自身长度的循环（没有做：两个在两个A上播放
    第二，拍摄时），一个固定的环，其制作的框架都保持了轮廓，一个保持环将
    挤压到 13 幅图纸（它的图纸比两张更接近），一个循环绘制 每个
    帧的节拍不中断（一个软的步骤，不是一个间隙，不能
    填充；如果替换的帧在`--between auto`下打破节拍，现在命名 `broken-beat`)、
    和 `--between nearest` 下的一个破损的节拍（记录在 `beat` 中，但没有理由）。
  - **exit 代码和 words** （两个原因）：该集仍然对齐和写入（`applied: true`，退出 0）
    循环是最好的，来电者决定： 一条带有重拍预算的管道
    电影再次定向并重新对齐； 一种没有发出警告的情况下交付它。
    没有任何东西悄悄地通过：该线路在 stderr 和 `warnings` 中，而 `retake` 是
    机器可读的原因。
  - **WHY 13**：两张剪辑每秒显示 12 幅图纸。 在这个速度或速度下，每帧不是
    是在腿交叉的那一刻保持一帧更长的画面，读作停机； 略高于 12 的
    线可保持不是所有对的切割，或者在同一侧使一帧或两个
    的周期更长。 这些线是参考，而不是测量的 Optima，它们附近的一个环
    值得一看。
- **FOOT Strike**：然后将每个回路转为脚跟着地（`align.foot_strike`），读取
  信号平滑 1-2-1 — 切勿离开框架的顶部边缘，长耳朵、帽子的
  点或天线拥有，并根据自己的节奏翻转：
  - `stride` — 侧面或对角行走：脚带的宽度（框架的最低 8%）
    在前跟着地时最宽。
  - `reach` — 前方或后行，其脚从另一侧经过：脚靠近
    查看器的绘制最低，当脚距离最远时最低，因此最低的实线是。
  - `body_low` — 没有腿的身体：它的顶线是第一个
    行的最长实心运行至少是框架最宽的一半，因此窄耳或天线是
    过去了。

  使用视图（`--view`，下图）视图选择信号，波动仅说明是否存在
  是否需要阅读腿：侧面或对角线打开 `stride`，脚带摆动 15%
  1.5 % 的身体高度或最低行； 前视图或后视图打开 `reach`，其中
  1.5 % 的最低行摆幅。 无论哪种方式，一个短腿人物的摆动误导门槛：
  前脚带宽度超过 15%，因为后面的脚从带中抬起，中步和
  从侧面看，一小步将脚打开不到 15%。 没有视图的图片
  说：`stride` 脚带摆动 15% 或更多，否则 `reach` 最低行
  1.5 %，否则 `body_low` 的波动（报告说没有给出意见）。 一个带视图的循环和
  没有腿可以阅读具有两个摆动的 `foot_why`。

  一个几乎没有跳动的身体仍然在转动它的腿； 身体的鲍勃在有的地方只读
  没有腿。 循环行表示哪个（`turned_on`）和两个摆动（`stride_swing`，
  `reach_swing`).
- ** 在每个 view** 中相同的脚（`--view`，每个 `--loop-dir` 按顺序 1 个顺序：`front`， `back`，或
  `side|front_diagonal|back_diagonal@right|left` 面向的方式； `video-set` 每一次都通过
  项目自己的）：一次步行着陆两次，相隔半个周期。 每个循环以相同的方式开始
  脚踏地（`--start-foot`，默认右侧），通过视图如何绘制脚来分辨
  （`align.strike_foot`；哪一边是`handedness.placement`）：
  - 正面或背面（`depth`）：双脚并排在图片中，更靠近查看器的一只脚
    绘制较低。 从前面起落脚是一步朝向观众的步伐，
    降低； 从后面是一步，越高。
  - 侧面或对角线（`shade`）：双脚是一根，所以图片不能
    放置它们，但远处的腿是在阴凉处绘制的。 在前脚是
    背部较轻，近腿在前面。

  提示必须跟随步骤——它的每循环一次（一阶谐波）至少四分之一
  它在整个周期中的分布，或者它是绘图自己的闪烁 - 并且，在每次罢工中平均
  框架及其两个邻居，两次打击必须在亮度中以 0.025 的不同而不同
  `align.SHADE_MARGIN`) 或身体高度的 1%（深度，`align.FOOT_MARGIN`）； 否则
  脚没有命名，`foot_why` 启动 **`low-margin`**（带边距和条形）。 从对角线后面看到的
  的视图可能会使它的腿太均匀地遮住它，然后将其留给未命名而不是
  猜测。 阴影的酒吧是从用眼睛检查脚的绘制步行道设置的：它位于
  边缘上方，在该边缘上，阴影被命名为错误的脚，在它命名为一个右侧的那些下方。 一只名为 Wrong 的脚
  将循环关闭半个周期，没有人问； 一只脚未命名的成本一看
  （一个人或一个愿景电话，下方 `unnamed_feet`），因此在酒吧附近留出一个边距以供查看。
  a 循环行携带 `view`、`start_foot` 和 `foot`（提示、罢工、它们的值、
  边距， 脚）； 一个没有命名的循环开始于其较大的打击时使用
  `start_foot: null` 和 `foot_why`，并且报告的 `warnings` 是这样说的——一个循环
  并非所有名称他们的脚都不能以一只脚开始。 没有 `--view` 没有命名脚，
  报告说一次。 远腿上没有阴影的字符离开它的一侧和
  对角线视图未命名； 之后镜像一个循环（由右侧的左视图）交换
  自己的脚。 每个循环行都说谁命名了它的脚：`start_foot_source` `"engine"`（视图的
  提示），`"given"`（`--foot`，下面） 或 `null`（无人）和 `strikes` — 作为
  的框架，重建的 `cycle/` 的两个罢工，较大的第一个。
- **a foot 引擎无法命名，一个循环在 time**：每个循环的脚没有命名为
  — 其视图的提示不遵循 步骤，将击中的次数小于 margin
  (`low-margin`)，或者没有腿可读 - 列在报告的 **`unnamed_feet`**：
  每个环 `dir`，`name`， `view`、`foot_why`、
  `candidates`（两次罢工：`strike` 0 和 1） `frame` 在 `cycle/` 中，`path` 到该帧；
  首先是循环开始的帧，后半段循环开启）和 `settle`（两个
  `--foot` 参数）。 无论谁看——一个人、代理人或视觉电话显示这两个框架——
  说哪个自己的脚落在第一个候选人身上，然后作为
  回来 **`--foot <loop>=left|right`**（可重复；`<loop>`为`--cycles`：`--loop-dir`，
  其条的名称、目录的名称或 `video-set` 项目的名称）。 仅该循环作为
  `--start-foot` 登陆——如果是那个脚，半个周期，如果是
  其他，则在第一个候选者上——并且每个其他循环都像它一样出出字节。 该行记录
  `start_foot_source: "given"`、`foot_given`（两次罢工中的脚），并且发动机有
  的地方， `foot_unnamed_why`； 该报告记录了 `feet_given`。 为循环提供的脚
  视图 DID 仍然被取名，并且它不同意行携带 `foot_disagrees`（提示的
  阅读）和警告是这样说的。 一种 `--foot` 没有命名循环、两个循环或其他东西
  `left`/`right` 在重写任何内容之前被拒绝。 答案是关于拍摄的循环——
  从`cycle.source/` 重新采样读数 — 因此，它适用于相同长度的每次对齐
  `--cycles` 不记得了：下一个对齐需要相同的
  `--foot`。 命名feet的算法不会被它改变。
- **REBULT**：`cycle/`，`<name>.strip.png`/`.strip.json`， `.gif`, `.webp` 在循环的帧处重写在
  循环的单元格规则（`cell_height_cap`，身体高度目标，锚点） 速率，所以
  对齐周期持续 L*/fps 秒。 `strip.json` 增益 `cycle_align` (`from`, `to`, `between`, `taken`,
  `made_by_rife`, `made_at`, `smear` and/or `nearest_at`, `ghost_screen`, `ghost_at`, `drawings`, `beat`,
  `same_foot`（后退和back_diagonal视图），`screen`，`retake`，`turned_by`， `turned_on`、`view`、
  `start_foot`、`start_foot_source`、`strikes` 重建单元、`cells_from`、`origin`、
  和重新验证的 GIF/WebP）。
- ** 每个单元格都来自**：`cycle_align.cells_from` 持有，每个单元的重建地带，
  `{"source": i}` — `cycle.source/` 的框架 I 拍摄（转弯、捕捉或更近的
  帧），与拍摄次数一样多 `{"between": [i, j], "t": t}`，在
  之间制作的框架。 报告的循环行也携带它。
- **拍摄时保留切割** 在 `cycle.source/` 通过 `video-loop` 当以夹子的速率再次制作一个环路的单元时（将其切割为 `--fill-held off`) 和以其他方式在第一次对齐时，因此第一个对齐的填充环（没有夹子的框架）和从那里读取的每个后对齐：对齐一个填充的循环，再次运行对齐，或者以另一个长度运行它永远不会对填充或重新采样的循环进行重采样。 在重写之前，集合中的每个循环都被重新采样，因此一个循环
  不能按原样离开。 第一个对齐还记录了切割条带，
  在任何内容被重写之前（`cycle_align.origin`：其文件的sha256 — `follow.source.png`的
  跟进移动的地方——单元格大小、比例、作物原点、`sample_indices`、SHA256 的每个单元的
  像素，以及身体的运动作为 `video-sway` 读取它 在那里，`reading`），并且每个
  后来的对齐都保持原样。 在此记录存在之前对齐的循环没有，并且得到
  无：它的剪切不再存在可读取。 使用 `cells_from` 它允许
  区域在切割处被读取到对齐的环路（`video-sway --read-on`，
  docs/video-pipeline.md 第 6 节）。 两个记录都不会更改条带、GIF 或 WebP 的像素。
- **frames 之间保留以备后用 ** (`--between-cache DIR`)：
  之间的每一帧 存储在 `DIR` 中。 给定相同的 `DIR` 的后期对齐需要一个保持帧而不是
  再次使它，例如在再次与 `--foot` 对齐时或在重新开始一个循环后。 一帧是
  ，仅用于相同的输入：它由格式的SHA256（SHA256）键入，两个源帧（
  必须是RGBA：模式、大小和像素字节；其他模式是 拒绝），确切的分数 `t` 和
  插值器标识。 要求的每一帧都再次读取身份，并且没有记住
  ：模型目录中的 rife 二进制文件和模型目录中的每个文件，由 sha256； 模型目录的
  路径（二进制文件从目录名中读取模型的版本）；
  增强功能 每次调用都要求（`rife.tta()`：`SPRITE_GEN_RIFE_TTA`，或模型自己的
  未设置时 `rife-v4.25`，`-x -z`用于`rife-v4.6`；第1节，“哪个设置”），
  另一个增强功能使另一个框架； 因此，`rife-v4.25` 和 `rife-v4.6` 通过其
  文件及其目录名称将其帧分开，并且永远不会将一个人制作的帧作为另一个帧；
  加载的引擎代码，它是`sprite_gen/video/rife.py`的sha256导入时读取一次
  （运行期间写在磁盘上的`rife.py`在磁盘上写入没有更改任何代码 运行时，由
  加载的代码制作的帧保留在该代码下，加载其他代码的后续进程将获得另一个密钥，
  再次制作帧）； Numpy 和 Pillow 版本； 并且主机 AS `os.uname()` 在 OS 平台上报告了
  时刻（主机名、操作系统版本、构建和架构）。 随着火炬后端
  （第 1 节），二进制文件和模型的文件让位于后端加载和运行的内容，在加载并保留其生命周期时读取
  一次： 它读取的模型字节的SHA256，其网络代码
  （`rife_torch.py`，在导入时读取），PyTorch的版本，设备和CUDA的GPU名称和
  功能、驱动程序、CUDA 和 CUDNN 的版本以及它们在
  上读取的确定性设置以及它们的指令集； 无论哪种方式，键都命名后端，因此一个后端的框架是
  为对方的。 在执行者（第 1 节，“GPU 其他地方”）上，执行者
  在 RIFE 被制造时回答的内容，以及执行者的姓名：执行者的更改
  在 rife 下失败了，而不是创建另一个身份的框架。 无法读取的二进制文件或模型文件使对齐失败，因为
  失败的情况会发生这种情况。 周期长度、`--cycles`、源像素、二进制、模型、增强、引擎
  代码或主机的任何变化都会使帧再次发生。 密钥不读取 GPU 驱动程序或其环境； 一个调用者
  可以在遍历之间进行更改，从而为每个 pass 提供自己的目录。 在苹果 M1 上以大约 17 毫秒的时间在大约 17 毫秒的时间内读取身份哈希值 36.5
  MB 的二进制文件和模型文件：取一帧，一帧
  Rife 的顺序是一秒钟）。 创建帧后，其键再次读取
  ； 如果有的话，它是在制作过程中由更改制成的，则将框架移交但不保留
  ，并计为 `not_kept`。 每个保留帧都是一个由其键命名的PNG文件，其像素SHA256
  在文本块中，写入临时文件并重命名到位。 保存的文件不读取
  返回该帧，重新写入，并计为 `unreadable`。 取帧是一个新的
  图像，它的像素正好保持的像素，所以对齐的循环是字节的字节，作为对齐的
  没有目录。 没有`--between-cache` （没有默认目录）。
  调用者为每个对齐提供了自己的目录，并在对齐完成时将其删除。 引擎
  创建 `DIR` 模式 0700 和文件模式 0600，从不删除 `DIR`，并记录 `dir`， `hits`，`misses`，
  `unreadable` 和 `not_kept` 在 `between_cache` 下的摘要和报告中。
- 不同帧速率的循环被拒绝（帧中的一个长度意味着不同
  持续时间），在记录 `cell_height_cap` 之前的循环切割（再次剪切）。 也是
  循环从不对齐，因为切割缺失，其 `<name>.strip.png` 或 `follow.source.png`
  跟进移动的地方：第一个对齐读取`cycle_align.origin`，没有
  后来一可以。 它在集合的任何循环被触摸之前命名，包括`cycle.source/`； 放
  条带回或再次切割环。 之前对齐的循环保持其记录的原点和
  不需要条带。

`video-set` 在其循环被切割后运行此功能，每次步行或跑步状态在两个或多个中拍摄
方向（`--align-cycles auto`，默认；`off` 保持每个循环的长度）。 它的报告
携带 `cycle_align` 每个州和 `<state>.cycle-align.json`; 失败的对齐列为
`cycle-align:<state>` 和循环保持为切割。 没有 rife 的对齐被跳过，而不是
失败（第 1 节，“没有普遍性”）； 安装它并在集合的循环上运行 `video-cycle-align`。
以同样的方式跳过对嫌疑人停止的集合（`reason: "cycle-suspects"`，循环下的循环
`suspects`，一个警告命名它们的警告：计算它们的周期并运行 `video-cycle-align --cycles`。
一个循环使脚不命名的状态将它们携带在 `cycle_align.<state>.unnamed_feet` 下； 那个
答案返回 `video-set --align-foot <item>=left|right`（项目名称，例如 `side-walk`；
仅拍摄了两个或多个方向拍摄的步行或跑步项目，任何其他项目之前都被拒绝
拍摄），或作为套装循环上的 `video-cycle-align --foot`。 为失败的物品提供的脚，
或其状态未对齐，在该状态的 `feet_unused` 和警告中命名。
用 `video-loop` 再次切割循环会移除其 `cycle.source/`，因此下一次对齐读取
新剪。 对齐还清除跟进（`video-sway`，它移动了旧的
单元格：`follow.source.png` 和条带的 `follow` 记录被删除，循环的行表示
`follow_cleared`； 之后再运行 `video-sway`，用 `--read-on` 将条带命名为区域
被阅读。

在 2026-10-03 集（实验的 `finalize.py`）上有多少盛行：重新采样到
中值为 21 帧中的 18 个，用于 27、20 of 21 的 lite 侧循环，用于后对角线
19，没有循环已经 21 长； Pro，24 中的 22 用于 34 的前对角线环路。
最后一盘展示了一个跳跃的轻微后对角行走； 在三个阶段看到（如拍摄，跳跃
修复，对齐），它在所有三个方面都跳跃，因此
的原因（而不是重采样）是原因（维护者的判断，2026-10-03）。

<a name="5-regression--the-2026-10-03-eight-direction-set-through-this-engine"></a>
## 5. 回归 — 2026-10-03 8 方向设置通过此引擎

两组（Pro 和 Lite，每个视图的选取）和被拒绝的 Lite 侧取的 2026-10-03
通过 `video-loop --state 行走 --anchor 运动-AUTO --body-height 400
--strip-height 640` and then `VIDEO-CYCLE-ALIGN` 每套 M4 Max 与 Apple GPU。
实验自己的脚本（`retime.py`，`finalize.py`）是参考。 这是 2.17 引擎，
，其跳跃修复按尺寸读数（第 2 节，其规则的结尾）选择了帧：
“帧修复”和“跳跃分数” 列是阅读的。 流读数尚未在
上运行。

| | 切割（开始、长度） | 帧修复 | 跳跃分数 → 之后 | JOLT 索引 | 头部横向步进，% | 警告 |
|---|---|---|---|---|---|---|
| Pro 正面 | 26, 23 （相同） | [9] （相同） | 1.42 → 1.37 | 0.221 | 0.51 | — |
| Pro 前斜面 | 1, 34 （相同） | [0, 10] （实验：[0, 11]） | 2.00 → 1.66 | 0.079 | 0.18 | — |
| Pro 侧面 | 23, 24 （相同） | [3, 15, 19] （相同） | 1.81 → 1.64 | 0.244 | 0.44 | — |
| Pro 后斜面 | 17, 24 （相同） | [9] （相同） | 2.53 → 2.08 | 0.4225 | 0.19 | — |
| Pro 背面 | 7, 20 （相同） | [6, 12] （相同） | 1.72 → 1.44 | 0.245 | 0.42 | — |
| Lite 正面 | 4, 25 （相同） | [0, 11] （实验：[0, 11, 14]） | 1.69 → 1.38 | 0.230 | 0.50 | — |
| Lite 前斜面 | 19, 21 （相同） | [8, 18] （相同） | 1.42 → 1.33 | 0.175 | 0.69 | — |
| Lite 侧 | 25, 27 (相同) | 无 (相同) | 1.35 | 0.055 | 0.33 | — |
| Lite 后斜面 （拒绝：有跳帧） | 30, 19 （相同） | [13, 0] （相同） | 1.60 → 1.42 | 0.192 | **0.82** | head 侧面ways 0.82 % |
| Lite 背面 | 50, 16 （相同） | [15, 3] （相同） | 1.82 → 1.50 | 0.163 | 0.57 | — |
| Lite 侧面, 被拒绝的候选 | 39, 23 （相同） | [0, 16, 8] （相同） | 1.72 → 1.42 | 0.238 | 0.28 | — |

| 将 | 长度设置为切割 | 一周期 | 帧 由 RIFE 制作（每个视图） | 实验 |
|---|---|---|---|---|
| Pro | 23, 34, 24, 24, 20 | 24 | 65 (23, 22, 0, 0, 20) | 24; 23, 22, 0, 0, 20 |
| Lite | 25, 21, 27, 19, 16 | 21 | 78 (20, 0, 18, 20, 20) | 21; 20, 0, 18, 20, 20 |

- 每次切割是 2.17 发动机制造的一款； 设置的长度和帧数与
  实验视图匹配。
- 修复在 10 个视图中的 8 个中替换了与实验相同的框架。 两个不同的是
  在这里和缩小的带上的全尺寸读取； 两种差异都是一帧。
- 在参考范围内 唯一的警告是 lite 后对角带维护者拒绝 —
  为其头部，0.82 % 在一帧中横向。
- 大约 12-17 秒（主要是运动分析），每帧大约 1 秒。

拍摄时拍摄的并排视频，当该引擎离开时，数字和制作它们的
脚本与维护人员的说明中的实验材料一起保存。

<a name="6-the-redrawn-wrap-a-pinned-clip-whose-last-frame-the-model-drew-again"></a>
## 6. 重绘包装：一个固定的夹子，其最后一帧再次绘制

当 `video-loop --cycle pinned` 切割一个以其第一帧作为最后一帧的视频模型生成的剪辑时，剪切保留了除最后一帧之外的每一帧。 引脚门检查最后一帧在小缩略图上的第一帧是否落地并通过，因为固定的最后一帧保持第一帧的姿势。 视频模型再次绘制了该帧：更柔和或更清晰，以另一种色调，或将头发束在一个像素上方。 因为重绘仍然存在，从最后一个单元格到第一个单元的包裹显示此重绘为清晰度的单个跳跃，而循环中的每一个步骤都显示出运动。

包裹混合物（`video-loop --wrap-blend auto`，默认）将第一帧的绘图取回切割的最后半秒，仅在两端相差重绘的情况下应用。 通过 `--wrap-blend off` 切割时，但缝桥（第 2 节）仍然可以在环绕的环绕处制作框架，而不是步行或跑步； 对于这样的循环，通过 `--repair off --wrap-blend off` 对于早期的字节。 该步骤在 `sprite_gen/video/wrap_blend.py` (`measure`, `gate`, `blend`, `apply`) 并从 `loop.run_loop`。 它在锚点之后和之后拍摄的框架上运行 `source_projection`，在任何维修之前读取包装，以及之前 `cycle/`、条带、GIF 和 WebP 是书写的。

| 规则 | 值 | 为什么 |
|---|---|---|
| | `--cycle pinned`、`--anchor none`时，引脚门通过，`--wrap-blend auto` |空闲和 `video-set` 胶片固定的攻击剪辑以这种方式切割。 移动单元的锚（`--anchor body`）将它们放在固定框架所在的位置，因此它们没有被混合，报告说明了原因。 门的一个引脚拒绝它的包裹显示的剪辑失败，因此它没有被尝试（剪辑被写成电影，失败消息不变）。 其他切割（自动、定期、固定、一击、一次、一次返回、生命周期）不被读取，他们的报告没有 `wrap_blend`。 |
| 标尺 (`measure`) | 第一个单元格对被固定的最后一帧（作为切割帧清洁的固定帧是： alpha 0 下的 rgb 擦洗，分离的斑点，全尺寸，在第一个细胞的不透明内部（alpha 250 及以上，侵蚀 3 px），在黑暗的地面上合成（RGB 20, 16, 28）， 最大信道差的平均值； 除以切割的中值步骤以相同的方式读取（省略包装）。 这是残差比率。 | 一种姿势的两幅图纸的区别在于重绘本身； 像拉普拉斯的方差这样的清晰度度量不会将这种跳跃与剪辑自身的框架与帧的清晰度变化分开。 尺子一次读取一帧，因此全尺寸的长切口永远不会完整地保持。 |
| 不是重绘 | 剩余比率最多 `--seam-max`（默认 2.0) | 没有做任何事情，字节与 `off` 相同，`wrap_blend.why` 是这么说的，因为 PIN 会根据需要绘制第一帧 什么都没有。 |
| 斜坡 | 最后 k 个单元，k = min(round(0.5 s x fps), floor(l / 4))) l 细胞（12 时 24 fps）； k 下 2：没有 | 半秒的跳跃超过十几个普通步骤； 一条捷径可以保持四分之三的自身拍摄。 |
| 形状 (`blend`) | 残差斜坡：差值 E = 第一单元减去固定帧， 将预乘的 RGBA 添加到斜坡单元上的 j/(k+1) 的 e 上的 j-th 斜坡单元 (j = 1..k)。 每像素斜坡从像素站在其上的第一个斜坡单元开始，并在左侧的单元格上斜坡。 | 每个姿势都保持在单元自己的位置； 它的绘图通过包装变成第一个单元格。 将斜坡单元混合到第一个单元格会移动姿势和绘图，生成移动部件的幽灵副本。 |
| 两端相隔（`gate`，两端） | 从未斜坡：一个像素被保持在一个像素的位置（a）在剪辑的一次软性匹配后，一端持有的值是谎言 超过 12 级超出 1 px 内的另一端，在 7x7 平均值或沿 7 px 运行（横向、向下或沿任一对角线）、黑色或白色； 或 (b) 存在：一端持有的值超过另一端的 1 px 范围之外的 12 以上，而另一端自己的 1 px 范围低于此端的一半 (kappa 0.5)，在七个通道中的任何一个 （预乘的 RGBA 和 RGB over White），原始值，没有窗口。 软性匹配（`equalize`）将更清晰的端点模糊，0.35，0.5 或 0.7 PX，以使两端最接近的端点超过 数字。 | 差值的斜坡 将两端在不同的位置再次绘制。 重绘（一条线画得更柔和或半个像素）在另一帧中保留了其范围的份额； 一条线、一个点或一个移动了 2 px 或更多的部分，无论其方向、长度、间距或宽度如何。 存在测试没有窗口和方向列表，因为较早的门只有 (a) 让 1 px 线在斜率 1/3 穿过，在 7x7 平均值和四次跑步中的每一次中都变薄 12 倍。 |
| 在黑色和白色上空的 | 门评估了黑白地面 | 一个精灵降落在任何地面上。 仅在黑色上，剪影的透明邻居（0、0、0、0）就将每个深色值放在范围内：在透明地面上移出的轮廓上的黑色线将被绘制两次。 |
| 斜坡单元位于引脚站的位置（`gate`，每个斜坡单元） | 单元 7x7 平均差 固定框架在 1.5 x 内重绘的 + 2，并且测试 (a) 没有软性匹配和 (b) 固定在固定框架上； 一个不在斜坡单元上的像素没有斜坡在它 | 上半秒内仍在移动的部分（手臂下降，眨眼）是拍摄的部分。 |
| 加宽和羽毛 | 保持的宽度为 3 像素，重量为 7x7 的平均值； 权重为0的像素是拍摄的像素，字节|的字节3px的宽度正好是羽毛的范围（7x7的平均值达到3 px），因此门保持的一个像素的权重0 羽毛，没有坡道渗入其中； 然后，羽毛让坡道在所持有的东西的边缘淡出，而不是停在坚硬的边缘。 |
| 检查 | 仅在进入和穿过斜坡的每一步都在切口自身最大的较大步骤内 `--seam-max` x 中值步骤，包裹收缩。 否则切割写成电影，`wrap_blend.after_check` 是“拒绝”，`video-loop: warning:` 线说包裹混合物没有被使用，为什么，用数字。 | 一种混合的混合，比切割更多的步伐将包裹的跳跃换成循环内的跳跃。 |
| 在混合 `--seam-max` 后仍包裹 |，`warning:` 线表示，持有的数字份额为 拍摄的| 混合通过后检查（没有经过切割的自己，包裹较小），所以它被保留； 两端保持分开的是拍摄的，并且仍然在包裹处跳跃，线条命名使一个人看着包裹。 |
| 订购 `video-loop` | 在锚之后和之后 `source_projection` （记录混合前的切割），在拍摄时，在任何维修之前和之前在框架上 `cycle/`、条带、GIF 和 WebP 被写入 | 混合显示每个单元与固定框架相对的位置，因此在锚放置它们后，它在拍摄的帧上运行； `source_projection` 保留之前的切割记录； 任何读取包装的维修然后读取混合物的包裹，而不是重绘的跳跃； `cycle/`，条带、GIF 和 WebP 都携带相同的混合单元。 |

将斜坡单元与第一个单元（传统的包裹混合）混合，将姿势和绘图移动，因此在坡道内移动的部分接收半透明的第二个副本。 在一个合成攻击中，它的手臂被抬高到引脚前四帧，向第一个单元格混合，在凸起的手臂上放置一个静止臂鬼魂（距离理想框架的 128 级），在末端附近的合成眼睛眨眼会产生眼睛幽灵（133 级）。 仅将剩余差 E（第一个单元减去固定框架）添加为 J/(K+1) 确保每个姿势保持单元格自己的位置，而其绘图通过包装变成第一个框架的绘图。

`tests/video/test_wrap_blend.py`中的测试字符是73帧的合成固定空闲（72个单元和引脚，24 fps时的k = 12），160 x 224 第一个是模型的绘图（另一种布纹理，发丝直达0.6 PX，0.5 PX较软，另一种色调），所以PIN，尺子和After Check Pass和门 位于其上的结构和坡道之间。 一个扁平的数字没有重绘，因此它的箱子在大门和坡道上单独读取。

| 案例 | 读取 |
|---|---|
| 音调和 0.5 px 软性重绘，字符呼吸 6 px | 残差中值 7.24x； 将 7.31x 包裹到 0.57x； 最大的斜坡步长 1.56x 对比 2.0x； 只有 12 个斜坡单元、条带、GIF 和 WebP 不同于 `off` |
| 整个重绘，一个 1 斜坡上的 PX 对比度 24 线 1/3 在躯干 | 包裹 19.90X 到 4.26X 的平坦地块上移动了 8 像素； 线路的像素是拍摄的字节 |
| 将臂升起到引脚 | 之前的四帧 或者更多来自针的它是拍摄的手臂； 在最后一个单元（关闭 20 度）上，它的边缘变化最多 1 级 |
| A 14x14 部分在平面上移动了 2 到 64 像素 图，或仅在第一帧中，或仅在第 6 帧中 | 字节字节 |
| A 10x10 部分移动 2 到重绘字符上的 32 px，或者仅在一端 | 字节字节，其余的混合 |
| 14x14 部分（对比度 120）在平面数字上移动了 16 像素，没有其他重绘 | 残差 2.34x； 闸门装着零件，斜坡不收缩：切割成膜，警告线 |
| A 1 px 线的对比度 24、48、96 移动 2, 8, 32 px 平面图 | 字节字节 |
| 条带每 5 像素重绘一次 0.8 px 在斜坡内翻转 3 px | 摆动被拍摄 |
| A 暗线对着轮廓在透明地面 | 字节上移动了 7 像素； 仅在黑色上，它将被斜坡 |
| 1 到 3 px 的点，虚线，一个环，一个波，一个十字，一个 抗混叠，光线和单通道线在平面补丁上移动了 8 像素，仅在第一帧或仅从第 6 帧 | 2 级（大多数为 0；环和波 1；2 抗混叠线) |
| 斜率 1/3 线对每帧 4 个电平的解码噪声，一个 4 level/px 梯度，最宽的软性匹配 (0.7 PX)，静态晶粒 3，正负 4 | 3 个水平的 1 px 检查器（0 或 1 个测量值）； 随着噪音，中值阶跃上升，标尺仅将该夹子保持在拍摄时（残差 1.44x） |
| 在透明地面上的一股 Silhouette 移动了 3 和 8 像素 | 字节字节 |
| 字符滑入模型绘图上的整个剪辑（每个步骤 a 第72条重绘）| 最大斜坡步长6.66X 针对绑定的3.37X：未使用，切割，警告线 |
| 空闲静止装置，其引脚绘制第一帧 | 残差 0.0x：无完成，每次输出相同字节 |

成本：在 800 x 1120（测试字符缩放 5x）的 145 帧的合成切割上，在 1 分钟的 1 分钟负载下，在 Apple M4 Max 上：整个步骤需要 6.3 到 7.1 S，其中标尺（全尺寸切割的每一步）都需要 2.9 s。 固定框架的接地和 1 个像素范围在一个剪辑中一次计算； K 斜坡单元保持为浮动 RGBA（在该尺寸下每个 15 MB）、1 个 7 通道接地和 1 px 范围，每帧采用三个 26 MB 阵列。 没有调用插值器。

限制（大门读作重绘，以及斜坡）：
1. 一种对比度为 12 或更少的结构，或一个不超过其地面 1 px 范围 12 的结构：对比度 8 的微弱部分 8 变化 7，11 乘 10； 对比 12 行 11； 在正负 6 的 1 px 检查器上，对比 24 行 9 和虚线 22。
2. 在 X 和 Y 中的 1 px 下移动：移动 14x14 部分移动 1 px 将其边缘列更改 111； 一条45度线移动了（1，-1）22。
3. 屏蔽：另一端在至少一半的范围内绘制了自己的绘图（纹理，边缘，交叉结构）：在纹理布上移动的 1 px 线保持多达 36 个级别 (Contrast 24), 7 (48), 3 (96), 大部分隐藏在纹理中。
4. 陡坡：8 levels/px A 对比度 24 线变化 5 到 9，在 12 levels/px 上 22 变化。
5. 噪声 仅在干净的第一帧（6 级）之后的帧上：一行上的 8 到 10。 管道不构成这种情况：切割的第一帧是剪辑自己解码的第一帧。
6. 软性匹配模糊 0.7 PX 最多：在重绘 1.0 PX 上移动的线保持 8.6 （对比 24）、1.9 (48)、0.6 (96)。
7. 重绘发线由存在测试收缩，因此包裹收缩的时间不超过所有内容：在合成怠速时，缠绕在 7.35x 处，除窗户测试的保持点将在 7.35x 处结束 2.2x。

循环报告记录每个固定切割上的 `wrap_blend`：`applied`、`why`、`K`、`cells`（细胞更改）， `residual_ratio`、`wrap_ratio_before`、`wrap_ratio_after`、`ramp_step_max_ratio`、`bound_ratio`（全程中值）、 `pose_share`（图中两端的份额分开），`presence_share`（图中，存在测试的状态），`never_settled`（从不站在引脚所在位置的数字的份额 斜坡）、`equalize`（`sigma`、`blurred`：“静止”、“引脚”或“无”）、`after_check`（“通过”或“拒绝”），以及 `seconds`。 未尝试的地方，`applied`为假，`why`记录原因（“--wrap-blend关闭”，“--anchor身体将单元移离固定帧所持有的位置”， 或“PIN 未关闭：该夹子被拒绝”）。 其他切割（自动、定期、固定、一击、一次、一次返回、生命周期）不被读取，他们的报告没有 `wrap_blend`。 条带元数据（`<name>.strip.json`）在应用时携带`wrap_blend: {cells, K}`，CLI摘要携带`wrap_blend`（`applied`，`why`， `residual_ratio`，`wrap_ratio_before`，`wrap_ratio_after`）。 因为 `source_projection` 记录了混合前的切割，因此将细胞被混合改变的条带报告为无法再现的处理 (`source-processing-unsupported`)。

在两种条件下发射 `video-loop: warning:` 线。 当 After Check 拒绝混合时，因为进入或通过斜坡的步骤超过了绑定或包裹不收缩，切割写成成膜时，`wrap_blend.after_check` 设置为“拒绝”，并且警告指出未使用包裹混合物、原因和测量值 数字。 当包裹在混合后保持在 `--seam-max` 上时，因为两端将一个部分分开，但无论如何都应用了混合物，并且一条警告线报告了该条件以及拍摄的图形份额的份额。

<a name="7-held-cells-a-picture-shown-again-and-a-cut-at-a-higher-rate"></a>
## 7. 保持单元格：再次显示的图片，以及更高速率的切割

一个剪辑可以连续显示一帧两到三次：一个视频模型停滞，通过重复帧（24 帧以 24 倍重复一帧重复一帧）携带的速率，或者通过取近帧来映射到更高速率的切割。 播放，动作在那张照片上停止并跳上去。 默认情况下，发动机提供帧的每一种方式都不会再次显示图片。 `video-loop` 读取它为固定单元（周期性、固定或固定的环路；一击、一次和一次退回切割的循环）；因此每次切割 `video-set` 都会进行和每个剪辑的剪辑。 `video` 切断 `video-frames` 和 `video-loop`），并再次将这些单元作为它们之前的姿势和之后的姿势之间的帧（`sprite_gen/video/held_fill.py`）。 循环被读取为环：在其最后一个单元格上结束的运行，以及显示其第一个单元格图片的最后一个单元格（剪切一个单元格太长），也再次创建，第一个单元格从未改变。 一旦切割的维修运行，它会再次读取并以同样的方式再次进行一次运行修复。 `video-cycle-align`（和 `video-set --align-cycles auto`）将环路对齐，并在末端对齐每个环。 `video-set` 切割行走并运行它以拍摄方式对齐并让对齐填充它们。 `video-stop` 再次使停滞的停留单元成为停滞的单元。 `scene-render` 在场景的时间段内，从拍摄的剪辑中剪下一层，其单元格将再次显示。

效果的生命周期，grok 剪辑（`video`、`video-extend`、`video-edit`、`video-resume`）和 `face-bake` 被读取和警告，而不是填充。 a 保持运动方式（运行时间长于 `HOLD_MAX` 3 个单元格，两三位或三分制的切割，切割的开闭姿势，`hold_last`，阿特拉斯克隆）保持拍摄并列出 在地带的 `holds` 中。 管道的默认步骤是：找到保留的单元格，填充它们，修复切割，再次阅读； 切割对人的线是它在细胞上的姿势。 `--fill-held off` 切割成拍摄。

<a name="the-reading"></a>
### 读数

| 规则 | 值 | 为什么 |
|---|---|---|
| 相同图片 | 最多 `CHANGED_MAX` 0.5 的百分比变化超过 % `PIXEL_SAME` 0.1（预乘RGBA）。 读取两次：用于选择切割的分析缩略图（较长的一侧为 96 像素）和在框架上作为剪切。 只有在两个读数都这么说的情况下，它才是相同的图片。 | 一个纹理合成图，每个姿势显示三遍，由 libx264 在 CRF 18、23 和 28 处编码，并由 `video-frames` 键入。 再次显示的帧将不超过 0.008、0.020 和 0.051 的缩略图像素，并更改 0.012 %、0.049 % 和 0.11 帧的主体像素的百分比超过 0.1。 120 x 140 的 ARM 8 px 厚度由 1.2 生成的 120 x 140 数字在 0.1 和 0.38 % 框架的：缩略图将其分开。 |
| 不超过质量 | `nonloop.STABLE_MAX` (0.025) 切割的结尾，不是规则|的手臂的像素读取0.003的主体的质量：在它下面，所以规则称它为保持。 |
| 读取 | 时，在已加载的切割帧上，在每个帧分开前移动，然后在单元格上再次移动 | 一个锚点移位 一对的每一帧都按自己的数量：再次显示的图片将不再读作一个。 |
| 读取为环 | 一个循环的最后一个单元及其第一个单元在显示图片时被读取为运行，并且运行结束 在最后一个单元格上的第一个单元格中的下一个姿势，跨包装。 第一个单元格永远不会改变。 一次切割播放（一次，一次，一次返回）显示没有包装。 | 包装是循环播放的步骤：从图片到同一图片，它又是一张图片。 一个切割一个单元格太长（它的最后一个单元格显示了它的第一个单元格的图像，`held_fill.wrap_same`）仅在该对处看到，因此在切割的帧上读取了包装。 |
| A 在缩略图像素下移动 | 移动小于缩略图像素的整个图形将在帧上读取。 这不是同一张照片。 一小部分移动了一个像素左右，在两者上都显示为相同的图片。 | 一个合成的步行者在一个帧中移动 280 px 宽度变化 4.9 帧的主体像素的百分比 0.1 中的百分比 缩略图。 大画面上的手上的两到三个像素可作为保持。 在它的邻居之间再次制作，它的播放方式相同。 |

记录中，循环报告中的 `held_fill` 和条带元数据（条带没有每次尝试）：`cells`，`poses`（单元格较少显示在它们之前的图像；循环的最后一个单元格 这表明它的第一个小区的图片不被算作一个姿势）和 `held_runs`（每个运行的第一个单元格和多少个）被传递的单元格； `before`，与每次运行 `filled` 或 `why` 拍摄的切割相同 not（以及 `faults` 的帧之间被拒绝），每次运行都保持为运动 意思是它携带`keep`（它的种类；`held_fill.KEEPS`命名为：`motion-hold`，`drawn`，`opening`， `closing`）和`before.wrap`，跨全包运行（`start`，`length`，`joined`， `filled`，`made`）； `wrap_held`，它说拍摄时的剪辑在其包装中显示了一张照片； `made`，细胞制造； `unmade`，因安装线而缺少充足的电池； `again`，修理后再读一次（`before`，`made`，`frames`，`cells`， `poses`，`held_runs`）； `out_fps`，问的速率（下）。 循环报告还记录了 `cut_args`，每个参数都被要求使用，`loop.cut_again` 用哪些参数再次切割相同的帧。 条带元数据（`<name>.strip.json`）还记录了`holds`，`{from, to, kind, reason}`的列表，每次运行一个，作为条带的单元格（`from`和 包括 `to`；`held_fill.intended(record)` 给出运行，`held_fill.strip_holds` 将它们映射到条带的单元上；`inspect-holds` 和 `scene-render` 将其读取为 持有意味着），以及 `fps`，条带的精确速率（循环秒内的单元格，四舍五入到 6 个位置），位于 `delay_ms` 旁边，它保持四舍五入到百分之一。 `video-loop` 在其摘要中打印 `held_fill.poses_cells` (`27/27`) 和 `before`； `video-set` 将 `loop.poses` 放在每个项目上，交付的循环中的项目。 在Curation视图中（一个循环的`cycle/`导入`unpack-atlas --pngs-dir`），每个单元的卡片上写着`(made)`，每个单元格仍然显示之前的图片 `(held)`。 一个stop (`video-stop`) 以相同的方式读取，默认情况下(`--fill-held auto`) 使每个保持运行的单元再次在运行的第一个单元和下一个姿势之间进行 `video-loop` 进行一次剪辑； 打开的姿势，关闭的静止，运行时间超过三个单元格和一个三或三的夹子被保留，`--fill-held off` 播放每帧，每帧都播放一条警告线，其边车记录 `held_fill` 和 `holds`。

<a name="the-fill---fill-held-auto-default-off"></a>
### 填充：`--fill-held auto`（默认），`off`

| 规则 | 值 | 为什么|
|---|---|---|
| A 运行单元使 | 单元格的运行从单元 A 到下一个姿势 b,在t = (c - a)/(b - a)之间的a和b之间的两个半径的运行，三分之一和三分之二的运行 | 切割保持其长度，节拍和第一个单元：一个被固定的单元所在的位置， 在自己的时间。 |
| 保持：A 保持运动意味着 | A 运行时间长于 `HOLD_MAX` 3 个单元 | 三帧的图是三帧（[held.py](../sprite_gen/video/held.py)）； 更长的是动作的停顿。 一个更短的暂停意味着填充：`--fill-held off` 保留它。 |
| 保持：两或三的切割 (`drawn`) | 每次运行，切割的保持图读数 （`cycle_drawings`，否则剪辑的`drawings`：[held.py](../sprite_gen/video/held.py)，其中 `video-cycle-align` reads) 提供 2 或 3 的 2 或 3，但在切割的第一个或最后一个单元格中缩短了一个 | 有限动画：每幅图画只要下一个显示的长图，以自己的速度播放，则以其自己的速率播放 拍摄（第 4 节）。 通过重复帧进行的剪辑也读出一个保持（24fps的合成步行速度，每次读取2次保持2），但是它的运行是两个和三个单元格：它被填充（60个姿势超过60 细胞）。 一个片段现在停止，然后显示为 NO HOLD（按住 1）。 |
| 保持：一次切割的结束 | 打开或关闭一次或一次返回切割的运行 | 动作和结束前的姿势是切割的。 |
| 包裹 | 一个环被读为环。 在循环的最后一个单元上结束的运行在运行的第一个单元和循环的第一个单元之间再次进行（它的下一个姿势是第一个单元，跨包装）； 第一个单元格永远不会改变。 一个切割一个细胞太长了，最后一个细胞（或最后一个细胞）显示了第一个细胞的图像：最后一个细胞在细胞之前的细胞和第一个细胞之间重新制作，第一个细胞停留； 这在拍摄时在切割的框架上读取（`held_fill.wrap_same`）。 跨包装连接的跑步（结束时加上单元格，所有一张图片）总共比 `HOLD_MAX` 3 个单元长是一个 HOLD 运动手段：两个部分都保持为拍摄。 在包裹处制作的框架被判断为填充物的每一帧； 被拒绝，电池被保留为拍摄，`warning:` 线命名它们和故障。 | 播放，包装与其他任何步骤一样，从图片到同一图片的一步停止了动作。 再次跑向第一个单元格，从不超过它。 |
| A 帧，判断 | `align.measure_made` 和 `interpolation_quality.faults`（涂抹、轮廓、幽灵、孔、倍数）， 对齐自己的 | 对每一帧 RIFE 制定的一项接受政策（第 4 节）。 |
| 静止不动的部分（`still_kept`） | 轮廓像素两帧绘制在一处 一种颜色（在 alpha 128 内，在 24 级以内）必须绘制在一个像素内的框架中，对于至少 `STILL_KEPT_MIN` 0.8 在每个窗口中，每个窗口的十分之一高 12 或更多； 否则故障 `contact` | 一脚种植或一只手停留在它所在的位置。 将一只种植的脚拖到地板上的合成中间物将 0.50 保持在窗户； 一像素一像素，1.00。 |
| 自己的图片 (`same_picture`) | 所制作的帧不得读作与其之间或在其之前交付的单元格之间的图像（上面的读数）相同的图片（上面的读数） 三、在 `--out-fps` 或使用 `--air-retime` 重新定时的空气中，也可以制作框架）； 否则故障 `held` | 一个插值器，它回馈了一个帧，或者一张图片两次，在两者之间没有帧。 拍摄时，单元格将被计数为制作，并且仍然显示旁边的图片。 在内插器回馈框架的合成停滞行走（两个和三个单元的运行）上，两个运行都保持为拍摄（24/27 poses/cells）。 每个单元在自己的时间进行尝试，然后仅在半个单元内（0.5 到 0.7 和 0.3333 到 0.45）。 `warning:` 线路命名单元格 5-6 和 14-16。 在 0.5 和 0.55 处，合成的下沉小于一个像素的半帧会再次显示其之前的帧，并在 0.6 制造。 |
| 一帧被拒绝 | 在 `RETIME_T` 的分数处再次制作，在它的半个单元内，它的幽灵带 `RETIME_WINDOW_MAX` （第 4 节的条形图表示其时间）。 一个拒绝，因为 `held` 仅在远离其显示的图片的一侧再次制作（后来它显示了之前的帧或之前的单元格，在它之后显示了框架的位置），而不是再次显示两者的位置。 否则，运行时将保持为拍摄，并带有一个警告命名电池和故障 | 一帧中，Rife 无法绘制的框架通常更接近一侧清洁。 从一个姿势到下一个姿势之间的帧，所以更接近一帧显示的图片的分数也再次显示了它。 在通过默认填充（`rife-v4.6`）到达二进制文件的八个测试中，尝试半个单元格内的每个分数都运行了 214 次二进制文件。 边规则运行它 124 次并制作相同的单元（采用这样的帧的 3.10.0 运行它 90 次）。 |
| 整个与否 | 整个运行或保持整个 | 一半 保留的图片和再次打开。 |
| 订购| 和`source_projection` 之前的幽灵屏幕，包裹混合，部分弹出和跳跃修复。 然后，一旦修复运行（跳跃修复，幽灵 rife 框架，简化的重新计时，重叠的包裹，包裹混合，部分弹出，缝桥），再次读取切割以保持单元格，并再次以相同的方式进行修复。 （`held_fill.again`，下）。 | 读取流和包裹的所有内容都将播放，并且运行维修离开也被填充。 |
| NO RIFE | 将保持的细胞作为成膜、切割通过和`warning:`线命名 运动，细胞和 `sprite-gen rife install`； `held_fill.unmade` 记录它们 | 从来没有失败，从不沉默。 |
| `--fill-held off` | 像以前一样，字节对字节，在后面没有再读 维修； 读数都是一样的。 对于 `video-cycle-align`，它提供了对齐的环路，因为它们脱离了对齐； 对于 `video-stop`，它像以前一样播放每一帧，并为每次保持运行带有警告线。 | |
| 字节字节 | 无固定单元的切割按以前交付：六个合成切割（固定和周期性步行，一个单次跳跃，一个固定 摆动，一次下跌，一次回归）被固定在引擎上的解码图片（提交886936e）：条带PNG、GIF、WebP和`cycle/`的每一帧 单元格，解码为 RGBA，每个帧的大小和帧数。 测试不再固定文件字节，因为相同的像素在 Linux 和 macOS 上以不同的 PNG 字节写入（zlib 不同），尽管在每个平台上更改引擎之前的引擎和这个仍然写入相同的文件（`tests/video/test_held_fill.py`）。 这些引脚保持，条带元数据仅增长 `fps` 和 `holds`。 没有保持单元格的站点与以前相同的图片。 一个循环显示没有保持单元的集合，由在此更改之前在引擎上测量的图片摘要固定（提交 4f5ccd5）。 | |

将其细胞制作的切割由其渲染单元上的接缝门读取（`seam_measurement`），从中恢复
源帧（`video-loop-repair`）读取它为`source-processing-unsupported`，`video-cycle-align` 读取
在它自己的单元格上的图纸，而不是在夹子上。

<a name="read-again-after-the-repairs"></a>
### 修复后再次读取

填充在它之前运行的地方运行：在锚点和 `source_projection`，在幽灵屏幕之前，包裹混合，部分弹出和跳跃修复。 随后的维修（跳跃修复、幽灵 rife 框架、简化的重新计时、重叠的包裹、包裹混合、部分弹出、缝桥）不变：它们保持切割的细胞计数和节拍，而不是填充物。 他们仍然可以在第一次填充没有看到的情况下留下。 因此，一旦它们运行，再次读取切割的单元格，然后以相同的方式再次进行修复，以相同的方式判断，相同的保持。 这是 `held_fill.again`, 记录为 `held_fill.again` 在循环报告和条带元数据（`before`, `made`, `frames`, `cells`, `poses`, `held_runs`)。 它的 `warning:` 行以 `read again after the repair:`。 在这个读数找到一个运行的地方，它还读取了它现在播放的剪切的位置，在它的图纸之间：相同的读取接缝和步进门（`drawing_firsts` in `video-loop`）。 在读取找到运行时，保持只读。 读数为2或3的位置，并且发现的是许多单元长，运行保持成拍摄，使用保持 `drawn` （相同的保持从第一次填充中绘制的两个或三个的切割得到），并在条带中列出 `holds`。 这就是为什么：在重复画面的两个人身上画的步行将像素放在一边，将其读作绘制的框架，因此第一个填充物不保留； 一旦锚将其框架向后移动，一对将作为一张图片读取。 使那对再次将步行变成一个画框，然后在其单元上读取接缝，然后拒绝关闭的环路。

一个拍摄的幽灵修复让位于它旁边的框架（它的框架已经被拒绝了，`ghost_given_way`）没有再试过； 它自己的警告已经给它命名了。 `--fill-held off` 也将重新读取。

在测试的合成步行者上测量的没有工作人员：它的维修留下了四次跑步和一次包装步骤，再次显示一张图片，42/48 poses/cells。 再读一遍，是48/48。

<a name="an-alignment-aligned-as-filmed-filled-at-the-end"></a>
### 对齐方式：对齐成膜，在末端填充

`video-cycle-align` （和 `video-set --align-cycles auto`) 将其帧之间的帧与拍摄时的帧之间进行，从不从帧中进行填充。 何时 `video-loop` 以剪辑的速率切割一个循环（不是一次播放，不是效果的寿命） `--out-fps`) 并再次制作了它的保管单元（`held_fill.made`，或 `held_fill.again.made`)，一旦填满的切口通过了每个门，它的 GIF 和 WebP 被写入 `video-loop` 第二次剪辑剪辑的框架 `--fill-held off`, 使用其报告的 `cut_args` 和 `frames_dir` 通过 `loop.cut_again` （没有提供者电话）。 那个切口是内置的 `.cycle.source.cut/` 在循环旁边； 如果它采用与第一个相同的剪辑帧（`cycle_drawings` 开始和长度），它的框架，条带（`<name>.strip.png`）和条带记录（`<name>.strip.json`) 被放置在适当的位置 `cycle.source/` 一改名和 `.cycle.source.cut/` 被移除，而传递的循环（`cycle/`, strip, strip record, gif, webp) 保持填满之一。 stderr 宣布在其行和音符之前的第二次剪辑 `cycle.source/` 被保留。 循环报告和打印摘要 JSON 记录 `cycle_source`: `kept` (`true`), `dir` (`cycle.source`), `fill_held` (`off`), `cells` （切割的单元格与填充关闭）， `made_before` (`held_fill.made`)，或 `kept` (`false`) 和 `why` 当第二次切割失败或采用其他帧时，在 STDERR 上发出警告（填充的循环仍在传递）。

哪里 `cycle.source/` 在一个循环旁边有一个条形记录，显示没有制作单元格， `video-cycle-align` 从它对齐并没有切割，因此在对齐集合的地方不需要剪辑的框架（一个应用程序在一个地方进行剪切并在另一个地方对齐 `cycle.source/` 与环路的循环框架、条带、条带记录和报告）。 只有在 `cycle.source/` 不存在的情况下（由 4.1.0 或更低版本切割的循环，第二次切割失败或未随身携带的文件夹）是一个从不对齐的循环 `video-loop` 再次从 用 `--fill-held off`剪辑帧，使用其报告的 `cut_args` 和 `frames_dir` （无提供商调用），保留为 `cycle.source/` （其帧、条带和条带） 记录）并对齐。 `cycle_align.cut_again` 仅在对齐本身再次切割时记录它： `report`, `fill_held` (`off`), `cells`, `made_before`。 无法再次切割的地方（在它旁边没有报告，切割前的报告记录了他们的论点，框架移动，切割再次取了另一个框架窗口），对齐停止，命名循环以及原因，并说：携带 `cycle.source/` `video-loop` 用填充物切割），或用 `video-loop --fill-held off` 再次切割并对齐。

然后，对齐的每个循环都被读取，并在末端填充（默认为`--fill-held auto`），因为`video-loop`填充了一个循环：它的第一个单元格，一个三两或三的循环和一个长于三个单元的保持，每个单元 框架由 `held` 故障等组成。 这也捕获了对齐自己的重采样需要两次（`--between nearest`，或被拒绝的帧和较近的源帧）。 最后的填充还可以要求在 `--between auto` 下的循环本身已经为该循环进行的重采样并让路之间的帧。 该框架取自重新采样的内容，而 Rife 不再为其运行。 使用 `--between-cache` 时，这样的帧不会再询问目录，因此报表的 `between_cache` 对每帧进行一次计数。 条带记录和报告行的 `held_fill` 说明做了什么； `holds` 列出了保存的内容。 `--fill-held off` 提供对齐的回路，当它们脱离对齐时。 一个循环显示没有保持单元的集合，由在此更改之前在引擎上测量的图片摘要固定（提交 4f5ccd5）。

`--out-fps F` 给出集合中的每个循环的f，高于循环的自身速率，一旦对齐：每个单元在其旁边的单元之间，在其旁边的单元格之间，再也没有显示一个单元，每个单元都循环相同数量的单元格。 条带元数据表示 `out_fps` 和 `source_fps`。 不高于循环本身的速率被拒绝。 以更高速率对齐的环路再次以其源速率与其 `cycle.source/` 对齐。

| 步骤 | 帧 | 记录 |
| --- | --- | --- |
| 拍摄的 | 切割。 `video-set` 切割行走和运行它与 `--fill-held off`; 之前填充的循环切割再次从其 `cut_args` 以 `--fill-held off` 并保持为 `cycle.source/`. | `cycle_align.cut_again` (`report`, `fill_held`, `cells`, `made_before`) |
| 对齐 | 帧之间的对齐 由拍摄的帧组成，从不从帧中进行填充。 | |
| 填充 | 对齐读取的每个环 `video-loop` 填充一个循环（`--fill-held auto`）； `--fill-held off` 以对齐方式传递环路。 | 条带记录和报表行的 `held_fill`； `holds` |
| `--out-fps F` | 每一个循环在f 处一次对齐，每个单元之间的单元格之间形成，每一个单元循环相同数目的单元格。 | 条带元数据的 `out_fps` 和 `source_fps` |

`video-set` 运行一组对齐（在两个或多个方向上拍摄，`--align-cycles auto`）用 `--fill-held off` 切割； 对齐在最后填满了它们。 一个独立的 `video-loop` 和所有其他项目仍然像以前一样填充。 将要对齐的项目切割后没有对齐（例如跳过对齐），填充为 (`loop.cut_again`)，因此该套件提供的内容被填充； 其`loop.cut_again.why`是`not aligned`。 `video-set --out-fps` 与对齐之前被拒绝。 现在，对齐的行走和运行一次对齐（`video-cycle-align --out-fps`），其余的由 `video-loop --out-fps` 给出。 每个项目的 `loop.poses` 和 `loop.held_fill` 是交付的循环中的那些（在它运行的对齐之后）。

<a name="an-effects-lifetime-named-not-filled"></a>
### 一个效应的生命周期： 命名，不填充

一个 `lifetime` 切割（一个效应的生命周期）被读取为被保留的单元格，每次运行都以 `warning:` 线路：`cells A-B of the effect's lifetime show one picture, played as filmed, an effect's lifetime is not filled`。 没有制作框架。

原因：根据四种合成效果（斜线、火花、爆发、火焰；黑色发光，以亮度 alpha 键，24 fps 键）为单位测量，每个摊位充满 rife-v4.25。 制作了 12 帧，法官没有拒绝，全部在第一次尝试。 两个被打破（火花被涂成一个灰色的团块，火焰双重曝光），第三个留下一个应该褪色为灰色圆盘的闪光。 幽灵屏幕上没有显示四个（绘制部分覆盖），因此法官无法分辨出糟糕的效果。 填充将提供这些框架，因此生命周期保持警告。

<a name="a-rate-above-the-clips---out-fps-f"></a>
### 比剪辑高出的速率：`--out-fps F`

`video-loop --out-fps F`（和 `video-set --out-fps F`）给出了在 f 处的切割 Clip的`--fps`：每个单元格在一个
时间，由它旁边的帧之间的帧之间的框架制作，判断为填充的帧，从不显示帧
再次。 一个循环在其周期的秒内有 round(l x f / fps) 单元，有时为 k x l / 单元格； 从第一帧到最后一帧的剪辑播放了一次
，round((l - 1) x f / fps) + 1 个单元格，每个 1/F。 帧时间上的单元是
帧； 显示一张图片（保持保持）的两帧之间的一个是该图片； 一帧没有制作（
故障，或`held`：帧显示其旁边的帧的图片，或者它之前的单元格的图片，再次）是更近的
帧，在 `out_fps.shown_again` 中列出，并在 `warning:` 行中命名。 记录的 `out_fps.source_frames` 为
帧提供了每个单元格（NULL 创建的位置），条带记录的 `cell_record` 读取其 `source_frame`
（`docs/video-pipeline.md` 第 6 节）。 `cycle/` 保存每个单元； 条带将它们保持在
直至其单元和宽度上限，像任何条带一样经过它们（`subsampled`）。 条带元数据表示 `out_fps`
和 `source_fps`，`source_cut.times` 代替 `samples`。 在没有 rife 的情况下，通过
A `warning:` 线和 `out_fps.applied` 线路以自己的速率交付。 `video-cycle-align` 和`video-stop` 拒绝这样的一个循环（每个都使它的
以剪辑的速率从剪切中的剪切速率自带），并将其读作`source-processing-unsupported`。

其中 sprite-gen 以高于给定的速率提供帧的速率：

| 路径 | 在 | 之前 现在 |
|---|---|---|
| `video-loop --gif-fps`, `--n-out` | GIF 和 webp 永不容纳更多 帧比剪切（更高的请求在切割的帧上封顶，从不重复） | 相同； `--out-fps` 以更高的速率使细胞自身 |
| `video-cycle-align --length` | RIFE 的帧之间； 仅使用 `--between nearest` 再次显示的帧，或在其中创建帧被拒绝并采用较近的源帧（命名） | 对齐，然后对齐的每个环路被读取为保持的单元格并在末端填充 (`--fill-held auto`)：在其旁边的单元之间再次进行两次重采样的帧； `--fill-held off` 在排出对齐时提供循环 |
| `video-loop --out-fps` (新) | 无 | 的帧之间，从不显示一个帧 |
| `scene-render` 在资产的 | 上显示在多个场景帧上显示的资产的一个小区 | 默认情况下，Asset 是拍摄剪辑（`video-loop` 或 `video-stop` 条带，其边车名称 `source_cut`）的图层，默认情况下在场景中给出 (`--fill-held auto`)：每帧单元的时间落在，或者两个单元之间的两个单元之间的帧，判断为 `video-loop` 判断一个为被保留单元制作的帧； 故意停留； 一个不显示单元格的层在其时间选择时保留其单元格（以条带的精确速率）并且不进行帧，并以 25、20、30、12 和 48 fps 渲染字节对字节的字节进行条带化； 不是被拍摄剪辑（静止画面、图集行、像素绘图）的图层，将其单元格保存为绘制的； `--fill-held off` 为每个层的时序选择 |
| `video-stop --fps` | 给出的帧速率，不是输出速率 | 不变； 默认情况下，会重新创建一个停滞的停止单元 (`video-stop --fill-held auto`) |
| `video-cycle-align --out-fps F` | 无（新） | 集合处的每个环路，高于环路自身的速率，一次 对齐：每个单元在它自己的时间，在它旁边的单元之间，再也没有显示一个单元格，每个单元的单元数都相同； 条带元数据中的 `out_fps` 和 `source_fps`； 不高于循环本身的速率被拒绝； 一个已经以更高速率对齐的环路与其源速率 `cycle.source/` 以其源速率再次对齐 |
| `video-set --out-fps` 对齐集 | 拒绝 | 对齐的行走和运行一次对齐（`video-cycle-align --out-fps`），其余的由 `video-loop --out-fps` |
| `video-chain`（新增） | 无 | 根据 [视频处理流程第 9 节](video-pipeline.md#9-pieces-of-clips-played-as-one-move-video-chain) 使用 RIFE 生成中间帧，未列入清单的帧不重复展示 |

<a name="what-it-takes-from-sprite-gen"></a>
### 从 sprite-gen 中获取的东西

| 零件 | 从 | 中获取 |
|---|---|---|
| 缩略图 在 | `loop._small_features` 上读取步骤 | |
| 什么是| `held.HOLDS` | |
| 剪裁是三分还是三 | `held.measure_cycle` (`cycle_drawings`), `held.measure` (`drawings`) | |
| 一帧的判断 | `align.measure_made`, `interpolation_quality.faults`, `looks` | |
| A 帧在另一个分数处再次制作 | `align.RETIME_T`, `align.RETIME_WINDOW_MAX` | |
| 仅在一帧制作后定位； 无异常 | `_repair_jumps` 和 `_bridge_seam` | |
| 重影检查结果 | `interpolation_quality.ghost_screen` | |
| 固体像素 | `legs.LOW_ALPHA` | |
| 车身的第十分之一高 | `rife.GHOST_BAND` | |
| 相同的图片 (`same_steps`) | 新 | 一个距离的距离 (`nonloop.STABLE_MAX`, `held.measure` 的步骤）读取一小部分的一像素移动； `held.measure` 读取重绘图纸的节奏，而不是再次显示的框架。 |
| 一帧是否显示自己的图片（`same_picture`，故障`held`） | `same_steps`，上面的读数，对每对 | |
| 静止的零件 (`still_kept`) | 新 | `rife.hole` 读取孔 通过肢体，`inspect-motion` 一英尺的位置跨越一个人标记； 两者都不读中间的一个中间的帧是否保持不动。 |
| 高速率（`times`，`upsample`） | | `align.resample` 将环路重新采样为环到长度； 从第一帧到最后一帧播放的剪辑一次。 |
| 包裹读数 (`held_fill.wrap_same`) | 新 | 步进读数 邻居在切割中，因此它看不到切割的一个单元太长。 包裹步骤将最后一个单元格与第一个单元格配对，并且仅在拍摄时的切割帧上读取该对，看到最后一个单元格显示第一个单元格的图片。 |
| 再次切割 (`cut_args`, `loop.cut_again`) | 切割的自身参数，记录在循环报告中 | 相同的帧与这些参数和给定的更改（例如 `fill_held="off"`）再次切割，没有提供者调用，将对齐方式进行切割，并在 `video-set` 的未对齐项目中填充。 它拒绝记录 `cut_args` 之前的报告，以及移动的帧。 |
| 保持列表 (`held_fill.intended`, `held_fill.strip_holds`) | | 运行时保持的运行意味着它（`keep`，`held_fill.KEEPS`中的种类）是条带单元中的列表中的一列，`{from, to, kind, reason}`，相同的列表形式 渲染器的保持列表使用，因此 `inspect-holds` 和 `scene-render` 直接从条带中读取 hold。 |
| 对齐的末端 填充 | `held_fill.fill`，填充本身 | 不 它自己的：对齐的循环被填充，因为`video-loop`填充了一个循环，具有相同的保持和相同的判断（其中包括`held`故障），因此对齐的`held_fill`和 `holds` 读取为循环的 do。 |

<a name="related"></a>
## 相关文档

- [video-pipeline.md](video-pipeline.md) — 这些维修在内部运行的管道
- [loop-review.md](loop-review.md) — 回顾的决策循环记录
- [docs/README.md](README.md) — 文档索引
