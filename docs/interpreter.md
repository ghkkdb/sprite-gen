<a name="실행-인터프리터--전역-python3-는-이-스킬의-인터프리터가-아니다"></a>
# 执行解释器 - Global `python3` 不是此技能的解释器

> 拥有：为什么项目 Venv 是唯一的解释器（没有全局 `python3`，没有 Numpy 回退） · 索引： [docs/README.md](README.md)

> 专业从事SKILL.md 集线器（2026-09-09，草本苗条鞋）。 规则本身（venv 绝对路径、pollback 禁止、numpy gate）由集线器保存，其基本原理和细节在这里拥有。

此技能的所有命令均在 ** 存储库根目录上使用 Venv 解释器 ** 执行：

```bash
export SPRITE_GEN_ROOT=/path/to/sprite-gen
$SPRITE_GEN_ROOT/.venv/bin/python <script.py> ...
```

- ** bootstrap 是一行，如 README Quickstart CI ** — `python3 -m venv .venv && .venv/bin/pip install -e .`。
  如果 `.venv` 不存在，请创建并运行它。 如果它是在不同的路径中创建的，它将被解释器的绝对路径所取代。
  不应该改变的不是一条路 **“一切都结束了 `python3` 我不使用它”** 是规则。
- ** 原因 **：依赖的 SOT（枕头，numpy）是 `pyproject.toml`，它的制作地点是这个 Venv 一号。
  全球 `python3` 是 `$PATH` 指向当天的任何解释器（通常在 macOS 中，自制 CPython，
  PEP 668 `EXTERNALLY-MANAGED`），其中包含的包是一个动手声明，真实的东西是不同的。 事实上
  如此分裂：因为自制的python3只有枕头并且缺少numpy，因为它是**。
  ** 处于无处不在的状态。
- ** 禁止 **：“如果 `.venv` 是，如果不是，则未给出 `python3`”（原理 6）。
  如果不是，它是大声制作或失败 - 没有通往另一个解释器的路径。
- **numpy 在没有 ** 的解释器中不做任何事情：入口点是在导入包时。
  停止，并采用上面执行的解释器路径和 bootstrap 命令。 提取路径是相同的字节
  因为我有合同 **没有纯粹的python后备** — 如果你把第二个实现太慢的实现，你会被问到同样的问题。
  答案是两个。 （门 `sprite_gen/_deps.py`，锁定 `tests/test_numpy_dependency_gate.py`）
- ** 子进程继承 **：`heal_run` 和 curation 服务器启动 `sys.executable` 子进程。
  也就是说，如果您以正确的解释器打开父级，则底部自动正确，相反，Curation 服务器设置为 `python3`。
  启动时，服务器调用的重新提取/组合都是错误的。 在哪里修复 **目前一处**是的。
- **`sprite-gen <tool>` 是一个真正的控制台脚本** (`anchor`, `cutout`, `curation`,
  `recolor`、`recolor-palette`、`migrate-breathe`、`migrate-request`…）。 `pip install` this venv 的 `bin/` 写道 shebang this ** 对 venv 的
  由于它指的是解释器 **，因此这种格式没有选择解释器的问题：

  ```bash
  $SPRITE_GEN_ROOT/.venv/bin/sprite-gen <tool> ...
  ```

  - ** 也是这里的绝对路径。 ** - 在此路径中的 MAN `sprite-gen` 已启用 VENV 或在其环境中。
    仅在已安装的外壳内。 `SKILL.md`·`docs/*.md` 在没有激活的情况下在外壳中读取，所以 `python3` 以
    出于同样的原因，我什至不使用 `sprite-gen` （Readme QuickStart 在激活前，除例外）。
  - **在此更改之前制作 `.venv` 没有** — `[project.scripts]` 这是没有这样的东西的安装版本
    未创建 `bin/sprite-gen`。 它是通过再次转动 `pip install -e .` 创建的。
  - `$SPRITE_GEN_ROOT/.venv/bin/python -m sprite_gen.cli <tool> ...` 是一样的
    它是称为 `cli:main` 的等效格式 - 用 Venv 编写，目前还没有控制台脚本。
- **寄存器分为文件**: 相对路径 `python3 scripts/...` 指向相同格式的解释器
  `source .venv/bin/activate` 结束 **写在前面** 仅在自述文件快速入门中。 `SKILL.md` 以
  `docs/*.md` 从没有激活阶段的外壳中读取，因此它可以是绝对的或相对的。 **我们在这里使用对手的类型
  不做 ** — 仅使用上面的一种类型的 Venv 绝对路径。 （这两个文件组中的 `tests/test_entrypoint_interpreter.py`
  锁定它。）

<a name="related"></a>
## 相关文档

- . [docs/README.md](README.md) — 文档索引
