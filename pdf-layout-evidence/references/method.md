# 方法与输出说明

## 提取与阅读顺序

解析器调用 `pdftotext -bbox-layout -enc UTF-8`，从 XHTML 中恢复页、区块、行、词及坐标；另调用普通 `pdftotext` 计算词项多重集一致性。所有坐标使用 PDF point，原点位于页面左上角，格式为 `[x0, y0, x1, y1]`。

阅读顺序先分离极端页边、重复页眉页脚和高窄外侧 `side_peripheral`，再识别跨栏区块。普通区块按纵向中心分配到相邻跨栏区块之间的水平带；带内寻找中央垂直空白沟槽，先左栏后右栏，并可递归处理多栏。无法分栏时按纵坐标、横坐标和原生序号排序。每页保留 `native_block_order`、`reading_order`、`peripheral_blocks` 和 `ordering_trace`，并检查排序前后的正文区块集合一致，防止重复或丢块。

## 文本保真与可读视图

默认的 `plain-confirmed` 字形处理仅针对水平间距不超过 0.25 point 的接触或重叠词元：拼接词经 NFKC 规范化后须存在于同一 PDF 的普通 `pdftotext` 词项集合，且含有字母。受影响行保留 `raw_text` 与 `raw_words`，区块保留 `raw_text`，全局 `changes` 记录逐处修正。`--glyph-repair off` 可保留完全未改写的 bbox 词元。

每个区块另有 `continuous_text` 行连接视图。普通换行连接为空格；行尾连字符同时参考普通文字层与未断行 bbox 词元。若去连字符形式作为未断行 bbox 词元真实出现，优先按软断词处理；若存在未断行复合词、内部连字符或明确名词性复合修饰语证据，且没有未断行去连字符反证，则保留印刷连字符并记录 `ambiguous=true`。因此 `task-` / `specific` 不会被仅因普通层存在 `taskspecific` 而静默误并，`representa-` / `tion` 等软断词仍可恢复。`text` 的原始换行不变，连接位置、左右原词、证据和结果记录在 `changes` 中；`audit.ambiguous_line_join_count` 汇总歧义数量。

位于目标行左侧、间距不超过 8 point、垂直位置符合上标且高度不超过目标行 85% 的纯数字块，可作为脚注标签并入目标行。目标行通过 `merged_label` 保存标签区块、bbox、间隙和原文字；原标签区块保留并标为 `merged_part`，词元不复制到目标 `words`，以免重复计数。

`audit.internal_token_coverage` 同时报告原始/重建词元和 `continuous_text` 与普通文字层的一致性。两者都只是内部提取器一致性，不是视觉转写准确率。

## 角色与结构候选

同基线的纯节号与含文字字符的短标题合并为章节候选，并记录 `merged_from`；合并后强制 `text == continuous_text`。页底位置不单独排除这种有同行证据的标题，但 URL、邮箱和句末标点会降低候选资格。编号标题的编号之后必须包含拉丁字母或 CJK 字符；多行纯数值矩阵也不因页底位置被归为脚注。因此 `71.4 74.9` 等纯数字表格块不会被当作章节号。前置元数据收集在遇到 Abstract/摘要边界时停止。

图题之前的短小区块标为 `figure_text`，但不删除原文。表格同时检查题注之前和之后：按行基线聚合相邻区块，先按行内水平间距形成 `provisional_cell_count`，再以至少两个数值词元的候选数据行估计全表垂直间隙；数值证据不足时使用全部行。所有词元随后映射到固定 `column_index`，并逐行检查词元守恒。全局对齐只改变列位置，不把原本单单元格的分组说明提升为主表行。输出包括：

- `rows`：由原始行级证据确认的至少两个多单元格候选构成的表格主体；
- `supplemental_rows`：位于首末多单元格行之间的单单元格候选行，标为 `single_cell_uncertain`，不自动并入主体；
- `column_index`、`empty`、`nonempty_cell_count`：固定列位置及前导/内部空单元格；
- `column_model`、`word_conservation_checked`：全表或行内列模型及词元守恒检查；
- `block_ids`、`line_ids`、`line_bbox`：逐行来源；
- `page`、`bbox`、`row_count`、`column_count`、`markdown`：表格定位和可读候选；
- `continues_table_id`、`continued_by_table_id`、`continuation_evidence`：仅由同标签的明确续表题注建立的双向链接。

Markdown 使用 `Column 1` 等非语义列名，并保留空单元格位置，避免把首行自动当作已核实表头。复杂表格的合并单元格、多层表头和跨页结构仍需视觉确认。

## OCR、局部图像与不可读区域

零原生词页面在 Tesseract 可用时经 300 dpi 渲染和 TSV OCR 恢复词坐标及置信度，OCR 作为主文本层。1–19 个原生词的页面也执行 OCR，但结果存放在 `pages[].ocr_blocks`，不进入原生 `reading_order`，以免重复或覆盖。所有 OCR 文本均带不确定性；低文字量页自动进入预览列表。

`render_region.py` 可按 `block_id` 或页码与 bbox 生成 72–600 dpi 的真实裁剪图，并可对局部执行 Tesseract TSV OCR。输入 PDF 的 SHA-256 必须与 `document.json` 一致。`region.json` 记录请求/实际渲染坐标、重叠原生区块和局部 OCR 词坐标；已有 `region.json` 时默认拒绝覆盖。

`unextracted_regions` 汇总低文字量、缺失文字层和混合页风险等页级限制。加密、损坏、权限限制和超时不能靠重排算法解决，必须保留失败状态与人工接管位置。

## 主要输出

`document.json` 包含：

- `source`：输入文件名、字节数、来源 SHA-256 和实际 `parser_sha256`；
- `tools`：实际调用的 Poppler/Tesseract 版本或 `unavailable`；
- `pages[].blocks[]`：`id`、`kind`、原始 `text`、`continuous_text`、行/词、bbox、原生序号、阅读序号、栏位、来源和不确定性；
- `front_matter`、`sections`、`captions`、`figures`、`equation_candidates`、`table_candidates`：指向区块 ID 的结构索引；
- `audit`、`unextracted_regions`、`previews`、`uncertainty`、`changes`：内部一致性、限制、真实预览路径和变更记录。

`document.md` 是同一内容的可读证据图，正文采用 `continuous_text`，并另列混合页 OCR 补充和表格候选。`extraction_audit.json` 是供分诊使用的简短摘要。

## 结果合同与证据审计

`result_contract.py init` 支持简单字段映射、字段列表和常见 JSON Schema `properties` 形式。遇到其他结构时返回非零，此时应直接读取 `case.json` 并手工保留字段。`check` 验证 JSON、字段存在性、`case_id`、状态、来源、不确定性和变更记录；`partial/undetermined/failed` 允许字段为 `null`，但必须解释限制，`success` 不允许未填充字段、空 `sources` 或残留的 `unfinished_case`。

提供 `--document` 时，检查器递归审计证据对象中的页码、`block_id`/`source_block_id`、bbox、引句和来源 SHA-256。声明有效区块后，引句仅匹配该区块及 `merged_from` 来源，不再附加整页文本；未声明区块时才允许页面回退。任何证据对象提供哈希时均必须与主文档一致，主输入 `sources` 也单独核验，不能通过省略或更换 `file_name` 绕过。引句匹配只做 NFKC 与空白规范化，不修改拼写或符号；未匹配默认为警告，`--strict-evidence` 将其提升为错误。视觉修正可能合理地导致原文字层不匹配，此时应保留区域图与变更记录，而非为满足检查器伪造匹配。该报告不构成科学正确性、OCR 准确率或正式平台成绩证明。

## 依赖、安装与来源

无需安装本 Skill 的 Python 包。将完整目录复制到目标 Skill 根目录即可；所有资源均相对该目录解析。运行时使用 Python 3.10+ 标准库、Poppler `pdftotext`/`pdftoppm`；OCR 为可选 Tesseract 及相应语言包。本地缺少某工具不代表平台也缺少，反之亦然。
