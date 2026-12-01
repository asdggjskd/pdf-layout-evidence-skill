# PDF Layout Evidence Skill

面向科研 PDF 的可复核版面解析 Skill。核心能力包括多栏/跨栏阅读顺序与排序轨迹、页眉页脚及竖排侧边标记分离、节号—标题合并、图内文字分诊、数值表格固定列与续表候选、前导/内部空单元格、非语义 Markdown 表格、公式编号与特殊字符保留、证据约束的字形及行尾连接、零文字层和混合页面 OCR 隔离、局部区域渲染/OCR，以及页码—区块—坐标—引句—来源哈希证据审计。

## 目录

- `pdf-layout-evidence/`：可编辑 Skill 工作副本，也是正式包内容来源；
- `tests/`：合成 PDF 生成、回归和局部对照脚本；
- `build_submission.py`：明确 allowlist 的正式包构建与验证；
- `SUBMISSION_LEDGER.md`：真实平台提交账本；
- `V5_VALIDATION_REPORT.md`：v5.0 的本地、公开论文、打包与平台基础设施失败证据；
- `V6_VALIDATION_REPORT.md`：当前 v6.0 本地候选的缺陷修复、负向回归、公开论文和精确 ZIP 验证。

## 使用

运行时只需 Python 3.10+ 标准库和 Poppler `pdftotext`/`pdftoppm`；自动 OCR 可选 Tesseract 与对应语言包。完整调用和合同处理见 `pdf-layout-evidence/SKILL.md`，方法及限制见 `pdf-layout-evidence/references/method.md`。

```bash
python3 pdf-layout-evidence/scripts/parse_pdf.py \
  --pdf /path/to/paper.pdf \
  --output-dir /path/to/output \
  --work-dir /path/to/work \
  --ocr auto \
  --render-pages 1
```

输出包括 `document.json`、`document.md` 和 `extraction_audit.json`。所有表格、公式、OCR 与版面候选均需按任务影响进行页面渲染核验；自动输出不能直接视为视觉真值。

## 本地验证

开发测试额外使用 Matplotlib 生成明确标注的合成 PDF，不需要正式案例或网络：

```bash
python3 tests/run_tests.py
python3 tests/benchmark.py
```

当前 v6.0 本地回归为 **16/16** 通过，覆盖无关目录调用、双栏顺序、章节、表格、特殊字符、结果合同、缺失 PDF、不确定状态、图像型/混合页面 OCR、数值表格与续表、区域渲染，以及错误区块引句、错误证据/主来源哈希、歧义连字符、窄列、前导空单元格、页底标题、侧边标记和脚注标签。合成对照中，普通 Poppler 文本的六个标记顺序为 `R1,L1,R2,L2,R3,L3`，Skill 为预期的 `L1,L2,L3,R1,R2,R3`；15 对顺序关系准确率分别为 0.60 与 1.00。所有合成结果均不是平台成绩或普遍性能结论。

另以 16 页公开双栏论文作非正式回归。v6.0 的 **21/21** 项断言通过：八张表保留，Table 3 的 Human 行恢复为 5 个对齐单元格，Table 4/7 表头正确，Table 6 为 8 行×7 列且首个数值行完整，Table 1 前导空单元格保留；复合词、页底标题、侧边 arXiv 标记和脚注编号均按预期处理。`continuous_text` 与普通 Poppler 输出的内部词项一致性为 0.992583，原始 bbox 词项一致性保持 0.966673；该数值下降与有意保留复合词连字符相容，但不用于证明视觉准确率。测试来源为 arXiv:1810.04805。[arXiv PDF](https://arxiv.org/pdf/1810.04805)

## 平台实测与版本选择

- `v1.0-candidate`：attempt `125610` 正式得分 **65.6667/100**，为此前最佳版本和保留回退点。
- `v1.1-table-rows`：attempt `125723` 正式得分 **61.6667/100**，相对下降 4.0000，已回滚。该试验只保留表格内部的单单元格分组行；平台没有提供案例级分数，不能对降幅作进一步归因。
- `v2.0-concise-skill`：attempt `125988` 正式得分 **63.6667/100**，相对最佳下降 2.0000，已回滚。该试验仅将主指令从 107 行压缩到 44 行，所有运行资源保持不变。
- `v2.1-optional-tools`：attempt `126206` 正式得分 **65.6667/100**，与 v1.0 并列此前最佳。该试验仅将解析与合同脚本改为按需调用，没有改变算法。
- `v2.2-finalization-contract`：attempt `126406` 正式得分 **66.6667/100**，提高 1.0000。该试验区分自动解析状态与案例完成状态，并拒绝带初始化占位或空来源的 `success`。
- `v2.3-python3-invocation`：attempt `126595` 正式得分 **71.6667/100**，提高 5.0000，为当前最佳。该试验仅将 6 处运行命令改为 `python3`；距离 75 分目标还差 3.3333，不能对总分增幅作案例级归因。
- `v3.0-region-previews`：attempt `126764` 正式得分 **63.6667/100**，相对最佳下降 8.0000，已回滚。局部裁剪的本地正向与失败测试均通过，真实表格图也可读，但未转化为平台得分提升；当前运行包不包含该试验脚本。
- `v3.1-front-matter-boundary`：attempt `126948` 正式得分 **66.3333/100**，相对最佳下降 5.3334，已回滚。该最终实验修复了合成页摘要后正文误标，真实 BERT 首页角色保持不变，但仍未提高平台总分。按用户要求，此后只重提最高分 v2.3，不再开发新变体。
- `final-resubmit-v2.3`：attempt `127098` 的公开 API 现已返回 **65.6667/100**；此前记录的最后已知 `queued` 已由此真实终态替代。该结果说明相同 bundle 不保证复现 71.6667，不据此推断具体评分维度。
- `v4.0-touching-glyph-reconstruction`：attempt `129821` 已于 2026-11-30T15:34:34Z 获得最终成绩 **60.6667/100**（`scoreIsFinal=true`）。本轮第 1/3 次新提交未达 70 分，保留完整包与轨迹，下一候选进行实质性功能修改；平台未提供案例级或维度级反馈，不能据此把差值归因于字形重建。
- `v5.0-layout-table-evidence`：实质性替代候选，修复数值表格误分类并新增连续阅读视图、续表/补充行、混合页 OCR 隔离、区域核验和证据审计。12/12 回归、公开论文对照及最终 ZIP 独立执行均通过；运行版本公开 commit 为 `e7fd54cd9f634ab728b72dd8edbeff2149c353de`，六个远端运行文件已匿名核验哈希。最终 ARM SHA-256 为 `98922d1d66c86dd0ea08332b6fd5734f2b903326e8e7694be969d1674bbdcc4f`，离线审计与官方 preflight 均通过。第 2/3 次 attempt `130709` 与第 3/3 次故障恢复 attempt `130855` 分别于 2026-11-30T21:55:16Z、2026-11-30T23:18:22Z 因 `JudgeUnavailable/evaluation_error` 终止，二者均 `harbor_score=null`、`scoreIsFinal=false`，因此 v5.0 没有有效平台分数。三次新提交已全部使用并停止；本轮唯一有效成绩仍为 v4.0 的 60.6667，历史有效最佳仍为 v2.3 的 71.6667。详见 `V5_VALIDATION_REPORT.md` 与 `build/v5.0-final-status.json`。

- `v6.0-local-defect-repair`：在三次提交用完后，仅作为本地候选修复公开产物中可复现的连字符、表格列、页底标题、侧边标记、脚注标签和证据绑定缺陷。16/16 合成与负向回归、21/21 公开论文断言、精确 ZIP 独立执行均通过；资源 ZIP SHA-256 为 `b021024ddfb01751030d2c861b22ffd9aacc07757864adb16d981dfe04f22afb`。**未创建平台 attempt，没有 v6.0 平台成绩，也不据此声称达到 70 分。**详见 `V6_VALIDATION_REPORT.md`。

当前最佳回退资源为 `build/v2.3-attempt-126595.zip`，SHA-256 为 `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`，与 attempt `126595` 的保存包逐字节一致。后续候选单独冻结，低于最佳时恢复该回退点；完整版本、轨迹和监控记录见 `SUBMISSION_LEDGER.md` 与 `monitoring_summary.json`。

## 构建正式包

```bash
python3 build_submission.py --github-url https://github.com/OWNER/REPOSITORY/tree/main/pdf-layout-evidence
```

构建器仅接收 6 个 Skill 文本资源并生成根部 `GITHUB_URL.txt`，检查 UTF-8、LF、frontmatter、相对引用、Python 语法、凭据模式、文件数量与大小、软链接及 ZIP 逐项哈希。测试、缓存、真实论文、正式答案和提交日志不会进入正式包。
