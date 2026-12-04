<a name="subject-profiles---character-vs-effect"></a>
# 主题配置文件 - 字符与效果

> 拥有：`character` vs `effect` 主题和他们设置的稀疏帧底 · 索引： [docs/README.md](README.md)

稀疏帧楼层 (`--min-used-pixels`) 捕获空帧和 提取碎片。 正确的楼层取决于运行所绘制的内容以及其单元格的几何形状。 一个角色通常比拼写火花更填满它的单元格，而用户可以选择任何分辨率，因此两个配置文件都没有一个绝对像素常数。

```jsonc
// sprite-request.json
{ "subject": "effect" }   // omit the field for the default character profile
```

```bash
sprite-gen prepare --subject effect ...
```

```text
equivalent_side = ceil(sqrt(cell_width * cell_height))

character floor = equivalent_side
effect floor    = ceil(equivalent_side / 2)
```

几何平均值为矩形单元提供了一个等效的一侧，而不会使任一轴规范。 按 `k` 缩放两个轴可按 `k` 缩放地板，而不是 `k^2`：此防护装置可保护最小的可读线性占用空间，而不是在每个分辨率下施加一个覆盖百分比。 不包括安全边距，因为整数边距四舍五入可能会使单元格生长时地板减少。

| 小区 | 字符 | 效果 |
|---|---:|---:|
| 16x16 | 16 | 8 |
| 32x32 | 32 | 16 |
| 64x64 | 64 | 32 |
| 128x128 | 128 | 64 |
| 256x256 | 256 | 128 |
| 192x208 | 200 | 100 |

一个明确的 `--min-used-pixels` 总是获胜。 显式值被标记到 `extract_args` 中，因此 HEAL 可以准确地再现它们。 轮廓派生的值没有被标记，因为帧是原始输入、请求和引擎的缓存； 更改 `subject` 必须重新解析 HEAL 上的公式。

<a name="synthetic-boundary-battery"></a>
## 合成边界电池

存储库验证使用生成的实体形状条带而不是私有生产数据的轮廓。

| 不透明 px/frame AT 64x64 | 字符 | 效果 |
|---|---|---|
| 16 | 失败 | 失败 |
| 约 36 | 故障 | PASS |
| 64 及以上 | 通行 | 通行 |

相同的测试从 16 到每个方格大小 512，矩形细胞，任一轴上的单调生长，未知的主体排斥，明确的超越，治愈行为和构成行为。

<a name="end-to-end-public-gallery"></a>
## 端到端公共画廊

这些公共示例是通过 `prepare --subject effect`、`gen`、`extract` 和 `compose-atlas` 无地板覆盖。

<p align="center">
  <img src="assets/subject-effect-ember.gif" width="72" alt="ember burst" />
  <img src="assets/subject-effect-venom.gif" width="72" alt="venom orb" />
  <img src="assets/subject-effect-sigil.gif" width="72" alt="spark sigil" />
  <img src="assets/subject-effect-wisp.gif" width="72" alt="wisp flame" />
</p>

![Subject-Profile效果图库](assets/subject-effects-gallery.png)

## Practices

- 在请求中声明 `subject`。 该请求是运行的 ssot 并与 Heal、Curation 和后来的维护者一起传播。
- 读 `frames-manifest.json` 每当提取报告 `ok: false`; 它记录每个被拒绝的帧和测量的计数。
- 仅在派生配置文件下方的故意离群值中使用 `--min-used-pixels`。
- 将色键的色调远离纤细或半透明的效果颜色，因此不混合不会将主体擦除到碎片带中。
- 不会每次运行降低全球底线。 这将禁用无关对象的碎片保护。

<a name="related"></a>
## 相关文档

- [docs/README.md](README.md) — 文档索引
