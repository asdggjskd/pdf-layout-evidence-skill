# v6.0 本地候选验证报告

日期：2026-12-01  
范围：文献 PDF 版面解析 Skill 的本地缺陷修复、公开论文回归、精确 ZIP 独立执行与公开发布。  
平台边界：三次新提交已全部使用；本轮未创建 attempt、未上传 ARM、未请求新评分。v6.0 没有平台分数。

## 1. 起点与修改依据

本轮唯一有效的当前会话成绩为 v4.0 attempt `129821` 的 **60.6667/100**；v5.0 attempts `130709`、`130855` 均因 `JudgeUnavailable/evaluation_error` 终止，`harbor_score=null`、`scoreIsFinal=false`。历史有效最佳仍为 v2.3 attempt `126595` 的 **71.6667/100**。平台没有提供案例级或维度级反馈，因此 v6.0 不根据总分猜测评分原因，而是根据 v5.0 工作代码和公开 arXiv:1810.04805 产物中可复现的缺陷修改。

公开论文仅作非正式验证，来源为 [arXiv:1810.04805](https://arxiv.org/pdf/1810.04805)。合成夹具和公开论文均不属于正式隐藏案例。

## 2. 缺陷与修复矩阵

| 缺陷 | 可复现表现 | v6.0 修复 | 验证 |
|---|---|---|---|
| D1 连字符误删 | `task-specific`、`left-to-right`、`single-model` 被普通文本拼接规则改为错误复合词 | 联合普通文字层、未断行 bbox 词元和复合修饰语证据；冲突时保留印刷连字符并记录 `ambiguous` | 合成正/负分支；公开首页与 Table 1 题注；同时确认 `applying`、`downstream` 等软断词仍恢复 |
| D2 数值矩阵误判 | Table 6 数值块因页底位置被标为脚注，导致表头和左列丢失 | 多行纯数值矩阵不再仅凭位置归为脚注 | Table 6 恢复 8 行×7 列；首行数据为 `3,768,12,5.84,77.9,79.8,88.4` |
| D3 表格列合并/错位 | 6–8 pt 窄间距被合并；前导空单元格在 Markdown 中丢失 | 行内候选与全表列模型分两遍处理；数值密集数据行估计列界；固定 `column_index`、空单元格和词元守恒 | 合成窄列/空单元格测试；Table 1、3、4、7 的目标行与表头 |
| D4 页底标题漏失 | `5 Ablation Studies` 因固定 80% 高度阈值被排除 | 有同行标题证据的合并编号标题不受该阈值排除；URL、邮箱等不参与合并 | 章节索引与 Markdown 均包含 `5 Ablation Studies` |
| D5 竖排侧边标记串入正文 | arXiv 印章位于两个摘要段之间 | 高窄外侧文字标为 `side_peripheral`，保留在 `peripheral_blocks`，不进入正文顺序 | 公开首页区块、阅读顺序和外围索引断言 |
| D6 脚注编号分离 | 独立编号 `2` 排在 Harvard URL 所在块之后 | 对左侧紧邻、同基线、较小字高的纯数字标签进行行级合并；保留来源，不复制词元 | 合成坐标测试；公开 `p0003-b0078` 与目标 URL 行断言 |
| D7 错误区块引句可通过 | 声明标题区块时，引句实际来自同页正文仍被接受 | 有有效 `block_id` 时仅匹配该区块及合并来源；仅未声明区块时允许页面回退 | 单元负向测试和精确 ZIP 严格检查均拒绝 |
| D8 错误哈希可通过 | 无文件名、其他文件名或顶层主来源中的错误 SHA-256 可绕过 | 证据哈希与主输入来源均绑定到 `document.json`，并检查 64 位十六进制形式 | 单元负向测试和精确 ZIP 命令行检查均拒绝 |
| D9 代码/产物漂移 | 旧 Markdown 未包含最终代码合并的标题 | 输出记录 `source.parser_sha256`，合并标题强制文本视图一致，公开产物重新生成 | 本地和 ZIP 内解析器哈希均与产物一致；21 项公开断言通过 |

## 3. 自动测试

### 3.1 合成与负向回归

`tests/run_tests.py` 的最终结果为 **16/16 通过**。覆盖：

- 无关工作目录执行、双栏与跨栏顺序、排序唯一性和完整性；
- 章节合并、表格、公式编号和特殊字符；
- 接触字形重建及 `--glyph-repair off`；
- 普通软断词、复合词保留和歧义记录；
- 数值表格、明确续表、单单元格补充行；
- 混合页 OCR 隔离、图像型 PDF、缺失 PDF 和诚实 `undetermined`；
- 哈希绑定局部区域渲染；
- 正确证据接受、越界页拒绝、严格引句拒绝、同页错误区块拒绝、错误证据哈希和错误主来源哈希拒绝；
- 全表窄列、前导空单元格、词元守恒、页底标题、侧边标记和分离脚注标签；
- 解析器 SHA-256 与 Markdown 记录一致。

### 3.2 公开论文回归

`tests/public_regression.py` 对最终冻结产物给出 **21/21 通过**。关键观测为：

| 表格 | 候选行 | 候选列 | 重点检查 |
|---|---:|---:|---|
| Table 1 | 7 | 10 | 第二行首单元格为空，随后为 `392k` |
| Table 2 | 12 | 5 | 保留候选，不作视觉真值声明 |
| Table 3 | 8 | 5 | Human 行为 `Human,86.3,89.0,86.9,89.5` |
| Table 4 | 8 | 3 | 表头为 `System,Dev,Test` |
| Table 5 | 6 | 6 | 保留候选，不作视觉真值声明 |
| Table 6 | 8 | 7 | 首个数据行七项完整 |
| Table 7 | 12 | 3 | 表头为 `System,Dev F1,Test F1` |
| Table 8 | 8 | 6 | 保留候选，不作视觉真值声明 |

全文保留 16 页、8 个表格候选；327 处行连接中 42 处标为歧义。原始 bbox 词项一致性为 0.966673，`continuous_text` 内部一致性为 0.992583。后者只是与普通 Poppler 输出的提取器一致性，不是视觉转写准确率；有意保留复合词连字符会影响该指标，因此不追求以该指标最大化替代文本正确性。

机器可读记录：`build/v6.0-public-regression.json`。

## 4. 资源包与独立执行

正式资源包：`build/v6.0-layout-table-evidence.zip`。

- ZIP SHA-256：`b021024ddfb01751030d2c861b22ffd9aacc07757864adb16d981dfe04f22afb`
- 文件数：7；未压缩总量：123,347 字节；ZIP 大小：39,522 字节。
- 所有文件为 UTF-8/LF 文本、无软链接；每个文件低于 500 KB，总量低于 2 MB；凭据模式扫描通过。
- `GITHUB_URL.txt` 指向 `https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`。

| 文件 | SHA-256 |
|---|---|
| `SKILL.md` | `640f22e54834e493bbf54e0a24ad8b8b251f372ec81392498a5eb90a968b29e0` |
| `scripts/parse_pdf.py` | `9266d382de515a1dc9039da8c33826ce28a6230ebec4fea5705b3da05977b3e8` |
| `scripts/result_contract.py` | `af70fd6bedd077714f83287783a89bbec82056b1b145f8b59bc98aadf5bc5667` |
| `scripts/render_region.py` | `7f676f9f409d3b1ea60a811bc01e7c1afe97e073d4dd48ffb8c422771c5b028e` |
| `references/method.md` | `ef13c6451aaaf7fcfe895ae56f5186f5ce175c9128632e835eab38f2650ea382` |
| `references/minimal-example.md` | `05231decbdee30625643c6b876b42ed27e56648996c90bb77e3d6c2d1867e778` |
| `GITHUB_URL.txt` | `5ae046411cffe47901423253fe3207f7e64c9ee6c5e4916ca1fec5afcb45eb76` |

精确 ZIP 在新建的无关目录中解压并执行，目录为 `build/v6-independent-de7voaet/`。验证包括逐文件哈希、与工作副本一致、合成解析、严格结果合同、错误区块和错误哈希拒绝、局部渲染、数值表与续表、公开论文 21 项回归。结果为 `valid`，记录于 `build/v6.0-independent-validation.json`。

## 5. 可复现命令

```bash
python3 tests/run_tests.py

python3 pdf-layout-evidence/scripts/parse_pdf.py \
  --pdf .tmp/public-bert-1810.04805.pdf \
  --output-dir .tmp/v6-public-frozen \
  --work-dir .tmp/v6-public-frozen-work \
  --ocr off

python3 tests/public_regression.py \
  --document .tmp/v6-public-frozen/document.json \
  --parser pdf-layout-evidence/scripts/parse_pdf.py \
  --report build/v6.0-public-regression.json

python3 .tmp/verify_v6_zip.py
```

## 6. 限制、停止与回退

全表列模型仍是候选结构推断；多层表头、跨行跨列、扫描页和数学公式需要视觉核验。连字符判断使用文档内部证据和保守启发式，不能证明所有语言与排版均正确。公开论文回归只覆盖已列出的断言，不构成隐藏案例表现或平台得分预测。

v5.0 资源、ARM、轨迹和基础设施错误记录保持不变；历史 v2.3 回退包 `build/v2.3-attempt-126595.zip` 的 SHA-256 仍为 `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`。v6.0 是单独识别的本地候选，不替代既有平台成绩账本，也不触发新的提交或监控。
