---
name: pdf-layout-evidence
description: 解析科研 PDF 并恢复可复核的版面结构与阅读顺序。当任务要求文献文档解析、多栏/跨栏正文提取、章节层级、复杂表格与续表候选、公式和特殊字符、扫描或混合页面 OCR、局部图像核验、逐段页码和坐标证据，或输入合同要求结构化 PDF 解析结果时使用。不用于已有纯文本的一般摘要、不依赖 PDF 的知识图谱构建或与版面解析无关的格式转换。
---

# PDF layout and evidence workflow

以实际 PDF、`task.md` 和 `case.json` 为事实依据。交付物必须同时满足原始输出合同和证据可回查要求；不得用一段看似完整的全文代替结构化解析，也不得把自动候选当作视觉真值。

## 输入与运行边界

1. 完整读取 `/input/task.md`、`/input/case.json`；若存在 `/input/environment/resources.yaml`，同时读取。相对资源路径相对于其所在 `environment/` 目录解析。只处理实际材料，不依据文件名或领域标签猜内容。
2. 保留原始 `case_id`、每个 `output_contract` 字段及其类型。不要用本 Skill 的通用字段替换合同字段，也不要删除暂时无法确定的字段。
3. 中间文件写入 `/app/work`，最终解析、预览和 `/app/output/result.json` 写入 `/app/output`。多份 PDF 使用独立的 `<source-id>/` 子目录，避免覆盖。
4. 从本 `SKILL.md` 所在目录解析脚本；评测安装目录通常为 `/skills/weekly-skill`。不要依赖当前工作目录或作者机器路径。

## 最小调用

需要确定性文字坐标、多栏重排、表格候选或 OCR 时运行：

```bash
python3 /skills/weekly-skill/scripts/parse_pdf.py \
  --pdf /input/environment/ACTUAL.pdf \
  --output-dir /app/output/ACTUAL_SOURCE \
  --work-dir /app/work/ACTUAL_SOURCE \
  --ocr auto \
  --render-pages 1
```

输出为 `document.json`、可读的 `document.md`、`extraction_audit.json`，以及所请求或低文字量页面的 `previews/page-NNNN.png`。脚本失败返回非零，但仍尽量留下 `status=failed` 的 `document.json`；不得因此声称解析成功。

默认 `--glyph-repair plain-confirmed` 只合并接触或轻微重叠、且拼接词得到同一 PDF 普通文字层支持的字形片段，原始词元和文本仍保留。需要完全未改写的 bbox 词元视图时显式使用 `--glyph-repair off`，不要通过覆盖文件销毁另一视图。

尽早初始化案例结果；已有结果时先读取，只有明确需要重建时才用 `--force`：

```bash
python3 /skills/weekly-skill/scripts/result_contract.py init \
  --case /input/case.json \
  --document /app/output/ACTUAL_SOURCE/document.json \
  --result /app/output/result.json
```

`init` 只创建含全部合同字段的 `partial` 或 `failed` 占位结果，字段值为 `null`，不代表任务完成。多 PDF 案例只初始化一次，再汇总各来源。

## 执行顺序

### 1. 分诊并保存可用结果

先查看 `extraction_audit.json`，确认来源与解析器 SHA-256、页数、实际工具版本、低文字量页、替换字符、字形重建、行连接（含歧义连接）和内部词项一致性。`source.parser_sha256` 将输出绑定到实际运行脚本，防止代码与产物漂移。`internal_token_coverage` 比较 Poppler 输出的一致性，不是视觉转写准确率；`continuous_text_agreement` 也不证明科学内容或字符转写正确。

无文字层、OCR 不可用、加密、损坏和超时应分别记录。没有 OCR 时，不安装未声明软件；使用题面提供的 OCR 工具，或将相关页面标为不可读并给出人工接管位置。

`--ocr auto` 对零原生词页面建立主 OCR 文本层；对 1–19 个原生词的页面生成 `pages[].ocr_blocks` 独立补充层。混合页 OCR **不进入原生 `reading_order`**，以免重复正文或用图内标签覆盖有效文字层。使用补充层前必须渲染核查并在 `changes` 中记录选择。

### 2. 阅读与版面核验

优先阅读 `document.md`，按需定位 `document.json` 中的页、区块、行和词，避免把超长 JSON 全部载入上下文。每个区块保留 `native_index`；`native_block_order`、`reading_order` 和 `ordering_trace` 均可审计。跨栏区块按纵向中心划分水平带，带内按栏间空白递归排序；这仍是确定性版面假设，不是天然真值。高窄外侧竖排文字标为 `side_peripheral` 并保留在 `peripheral_blocks`，不插入正文顺序。

`document.md` 的正文区块使用 `continuous_text` 行连接视图，`document.json` 的 `text` 保留原始换行。普通换行连接为空格；行尾连字符结合普通文字层和未断行 bbox 词元判定，不能用普通文本中的拼接词单独证明原连字符可删。复合词证据冲突时保留印刷连字符，并在 `changes` 记录 `ambiguous=true`；常见软断词仍允许去连字符。该视图不自动跨区块或跨页拼句，逐字引句仍须对照原始行和页面图像。

至少渲染并检查首页、栏位转换页、低文字量页，以及最终答案实际使用的每个表格或公式页。追加整页预览：

```bash
pdftoppm -f PAGE -l PAGE -r 180 -png -singlefile \
  /input/environment/ACTUAL.pdf /app/output/previews/page-PAGE
```

需要核查一个区块或精确区域时，使用哈希绑定的局部工具：

```bash
python3 /skills/weekly-skill/scripts/render_region.py \
  --pdf /input/environment/ACTUAL.pdf \
  --document /app/output/ACTUAL_SOURCE/document.json \
  --block-id p0006-b0011 \
  --output-dir /app/output/ACTUAL_SOURCE/regions/table-caption \
  --dpi 300
```

也可用 `--page N --bbox x0,y0,x1,y1` 代替 `--block-id`，或追加 `--ocr-language eng` 生成局部 OCR。工具拒绝处理 SHA-256 不匹配的 PDF。`region.json` 同时列出重叠原生区块、实际渲染 bbox 和 OCR 词坐标；图像或 OCR 置信度本身不等于转写正确。

核查正文是否串栏、跨栏标题是否误置、页眉页脚或竖排侧边标记是否混入正文、跨页句子是否被误拼接。左侧同基线的较小纯数字脚注标签可并入目标行，原编号区块标为 `merged_part`，并通过 `merged_label` 保留坐标和原始文本；不得重复计数词元。不得静默改 Unicode、上下标、希腊字母或数字。视觉修正必须记录原区块 ID、原值、修正内容和原因。

### 3. 处理结构候选

- **前置元数据与章节**：`title_candidate`、`front_matter_candidate` 和章节层级均需结合首页核验。摘要边界停止前置角色收集；节号与同行标题合并时，`merged_from` 保留原区块 ID，且 `text` 与 `continuous_text` 必须同步。页底不单独作为排除理由，但 URL、邮箱等脚注风险不参与标题合并。纯数字表格块不得仅凭数字前缀或页底位置标为章节标题/脚注。
- **图**：`figure_text` 是图题前方区域内疑似图内文字；根据渲染图决定保留为图结构还是恢复为正文。
- **表**：`table_candidates` 来自同基线线段；先以行内间距形成候选，再用数值密集数据行的全表垂直空白带估计固定列界，并将所有行映射回 `column_index`。主行资格仍由原始 `provisional_cell_count` 决定，避免把分组说明提升为数据行。前导/内部空单元格保留为空字符串，`word_conservation_checked` 检查词元不丢不重。`supplemental_rows` 保存单单元格候选，不得未经视觉核查提升为完整行。每行保留 `block_ids`、`line_ids` 和坐标。`markdown` 中的 `Column N` 只是渲染标签，不表示已识别表头；多层表头和跨行跨列仍须视觉核验。
- **续表**：只有明确出现 `continued`、`continuation`、`cont.` 或“续表”且标签一致时才链接；`continues_table_id` 与 `continued_by_table_id` 双向记录，`continuation_evidence` 指向题注。没有明确证据时不因列数相似而拼接。
- **公式**：保留 `raw_text`、公式编号、页码和 bbox。只有逐符号对照渲染图后才输出 LaTeX 或声称保真，否则明确标记不确定。
- **OCR**：词置信度不是正确率。低置信度词、上下标、表格和公式必须视觉复核；未复核 OCR 文本不得标为逐字原文。

方法与字段详见 [references/method.md](references/method.md)。

### 4. 完成原始案例合同

按 `task.md` 和 `output_contract` 填充 `result.json`，而非一律倾倒全部解析结果。关键结论或提取项应携带可复核来源：`file_name` 或 `source_id`、`page`、适用的 `block_id`、`bbox` 和支持该结论的短原文。引句必须来自已检查的文字层或页面图像；解析不确定性与科学结论不确定性分开记录。

若合同要求 Markdown、CSV 或其他可编辑产物，将实际文件放在 `/app/output` 并在结果中引用相对路径。只有实际生成相应产物时才附加预览；纯 JSON/Markdown 输出不需要伪造 Office 文件。

状态含义：

- `success`：合同字段均已填充、`sources` 非空，关键内容已完成必要核验，并已移除 `unfinished_case` 占位；已说明的真实不确定性可以存在。
- `partial`：已有可用结果，但仍有缺页、未核验结构或工具限制；逐项说明。
- `undetermined`：材料不足以判断；保留字段并说明缺少什么，不编造答案。
- `failed`：执行未完成；记录失败工具、错误与人工接管位置。
- `refused`：仅用于实际不能执行的请求，并说明原因。

在 `uncertainty` 中记录未报告、不可读、无法判断和冲突；在 `changes` 中记录初始化、脚本解析、人工/视觉修正及最终核验。`document.status` 只描述自动解析限制，不直接决定案例状态。

### 5. 最终自查

单来源案例运行结构与证据回查：

```bash
python3 /skills/weekly-skill/scripts/result_contract.py check \
  --case /input/case.json \
  --result /app/output/result.json \
  --document /app/output/ACTUAL_SOURCE/document.json \
  --report /app/output/validation.json
```

检查器递归定位含 `page`、`block_id`/`source_block_id`、`bbox`、`quote`/`snippet`/`excerpt`/`evidence_text`/`verbatim` 的证据对象，验证页码、区块归属、坐标范围、区块重叠和来源 SHA-256，并回查引句。声明有效 `block_id` 时，引句只能匹配该区块及其合并来源，不能用同页其他区块替代；只有未声明区块时才允许页面级回退。主输入 `sources` 的哈希也绑定到 `document.json`，改用其他文件名不能绕过。引句未匹配默认产生警告；追加 `--strict-evidence` 将其转为错误。视觉修正后的引句可能合理地不匹配原文字层，此时必须保留区域图和人工变更记录，不能为通过检查而改回原错误。

返回 0 仅表示所检查的结构与引用关系通过；返回 1 时按 `errors` 修复，返回 2 时检查 JSON 或路径。多来源案例应按来源分别核查证据片段，再合并结果，不能用一份 `document.json` 冒认全部来源。最终仍须人工确认所有原始字段与 `case_id` 不变、状态与不确定性一致、预览对应同一 SHA-256 的 PDF。

## 依赖与限制

必需：Python 3.10+ 标准库、Poppler `pdftotext` 与 `pdftoppm`。可选：Tesseract OCR（按需语言包）。均使用题面声明的预装运行时，脚本记录实际版本；无需联网或 `pip install`。

该工具不保证复杂表格、数学公式、竖排文本或 OCR 的自动完全还原，不替代任务相关的视觉核验。900 秒预算内优先保存所有页面的文本层与证据，再核验最终答案实际引用的结构，避免无目标地渲染整份长文档。

最小合成调用与示意输出见 [references/minimal-example.md](references/minimal-example.md)。
