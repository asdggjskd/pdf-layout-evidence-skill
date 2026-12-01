# 提交账本

Challenge：`product-arena-08-3027d350`

Problem：`ARMI:2611.000030v14`

Harness：官方 DeepSeek Harness（题面合同）；平台 attempt 记录中的执行标识以实际返回为准。

模型：本轮提交者自报为 `Kimi`；Harness 自报为 `SciMaster`。官方评测的模型、任务版本与实际原生轨迹由平台记录，不从提交者字段反推。

## 尝试记录

| 时间（UTC） | Attempt | Job | 版本/Commit | ARM Bundle SHA-256 | 终态 | 正式分数 | 决策 |
|---|---|---|---|---|---|---|---|
| 2026-11-29 | null | null | v1.0 / `f2a888fba9d2a2199ff35b1a2000eda99c20ec10` | `c1cec5750c1c34527d99be21cd62081b1d31d62639f8bffdb3ef5f968a02590a` | dry_run | null | CLI 轨迹与打包验证通过；不是平台成绩 |
| 2026-11-29T10:06:21Z | 125610 | 98520 | v1.0 / `f2a888fba9d2a2199ff35b1a2000eda99c20ec10` | `c1cec5750c1c34527d99be21cd62081b1d31d62639f8bffdb3ef5f968a02590a` | final | **65.6667** | 2026-11-29T10:30:57Z 完成；当时最佳，保留回退 |
| 2026-11-29T10:44:12Z | 125723 | 98618 | v1.1 / `7a8a9a1258b97b04a5d5dcd7b3f8a286f3201f3f` | `61333e58f228545fe0ec903ee5994c73199484acc535542c49cd8287d5bc2eaf` | final | **61.6667** | 2026-11-29T11:09:38Z 完成；相对下降 4.0000，回滚到 v1.0 |
| 2026-11-29T11:26:47Z | 125988 | 98835 | v2.0 / `40f96a7eb605a90574343f9d21170399198b31b3` | `37b14b7c38acaa6195df9d2a1d2fc53c0668971f53774676f800c4b9fb6b647f` | final | **63.6667** | 2026-11-29T11:54:16Z 完成；相对最佳下降 2.0000，回滚到 v1.0 |
| 2026-11-29T12:04:48Z | 126206 | 98988 | v2.1 / `9526cec110a0c4e5cb12f9ea0043a1354cae77ef` | `09a250d3482da8a411ca51a94af60e4239ca8fee4502a4409d24cb46442e832b` | final | **65.6667** | 2026-11-29T12:31:42Z 完成；并列此前最佳 |
| 2026-11-29T12:40:27Z | 126406 | 99077 | v2.2 / `422e1bc6341697e82ddf901187f0e42c8febfb73` | `7aab4ad5f37a60680e245b84992ba4436613e6c432e99542618ef1735c94e864` | final | **66.6667** | 2026-11-29T13:11:32Z 完成；此前最佳 |
| 2026-11-29T13:16:56Z | 126595 | 99129 | v2.3 / `f23dd6bbd1087c58151af8960dabee99fb8bf67a` | `21b7f0bfc04c63c92900426a4ba24eba837a430699f051547736beae443d186b` | final | **71.6667** | 2026-11-29T13:46:48Z 完成；提高 5.0000，当前最佳，距目标 3.3333 |
| 2026-11-29T14:01:01Z | 126764 | 99281 | v3.0 / `cc0ee60e62bfc398d301fd74a0f595233c02cc01` | `bab8ffb7a561ab26213b82433a51dc7f8b23d2775cbafcf23020f9dea8fd2881` | final | **63.6667** | 2026-11-29T14:26:26Z 完成；下降 8.0000，回滚到 v2.3 |
| 2026-11-29T14:45:07Z | 126948 | 99437 | v3.1 / `e4567b5df3de04053ee1b833a2d123faaa60d139` | `26bb82452bdb44757fad10b00da084ee4fac82d6e3868f139066187348e16d21` | final | **66.3333** | 2026-11-29T15:21:19Z 完成；下降 5.3334，最终实验结束，重提 v2.3 |
| 2026-11-30T13:19:17Z | 129821 | 101988 | v4.0 / `85e858c8a47e4c35c220a56d4fe7c4c9faeefcd3` | `2fe128051c220dfef420efd9266fbaa068ecf4b435bd6419938eab651e8e2bd9` | final | **60.6667** | 本轮第 1/3 次；2026-11-30T15:34:34Z 更新为 `completed/scored`，`scoreIsFinal=true`；低于 70，开发实质性替代候选 |

八次正式实验 attempt 均为 `execStatus=completed`、`scoreIsFinal=true`、`harbor_errors=0`；随后的最高分重提单列记录。平台只返回总分和通用评语，未提供案例级分数；因此不把差值归因到具体案例，也不声称已证明全部变化均由单项代码修改造成。

## v1.0（历史回退点）核验

- 已评分源码 commit：`f2a888fba9d2a2199ff35b1a2000eda99c20ec10`。
- 正式资源 ZIP：`build/v1.0-attempt-125610.zip`；SHA-256 `e618c81a8ad41852a5a424603aa998947658d694f2df0b692a88b0ec8b2da15f`；6 个文本文件，未压缩总量 65,632 字节。
- 已评分 ARM bundle：`build/v1.0-attempt-125610-arm.zip`；SHA-256 `c1cec5750c1c34527d99be21cd62081b1d31d62639f8bffdb3ef5f968a02590a`；157,389 字节。
- 轨迹：脱敏可见对话导出，不是完整 native SciMaster session log；11/11 事件通过 CLI 校验。平台 `native_trace/raw_messages.jsonl` SHA-256 为 `0fd2a91f4c39b1e6da44561fa2391d341a6ab3e65211cc123873886a8852d2e5`；规范化 `traces/trace.jsonl` SHA-256 为 `5aa14ab34f21cef17d10ff88bbba3a77794e22bb6395ce2b7226ebb6a8933e6c`；原始脱敏导出 SHA-256 为 `9aad6ea4a3e2db681e644194c37a2df23485b32805a361f71c69d959269dd7de`。
- Bundle 审计：25 个条目；`outputs/` 与 `results/` 无禁用后缀；无凭据模式命中；ZIP CRC 正常。
- 回滚后重新运行 v1.0 原始回归：6/6 通过，2.877 秒；重新构建的资源 ZIP 与 `build/v1.0-attempt-125610.zip` 的 SHA-256 完全一致，即逐字节相同。

## v1.1（未采用）核验

- 单一试验变量：仅保留首个与末个多单元格行之间的单单元格表格行，标为 `single_cell_uncertain`；未自动推断真实跨列。
- 本地依据：v1.0 在真实 Table 2 中遗漏 `Top Leaderboard Systems (Dec 10th, 2018)`、`Published`、`Ours`；v1.1 恢复了这三个候选行。合成表格 4 行精确匹配，原始回归 6/6 通过；这些不是平台分数。
- 正式资源 ZIP：`build/v1.1-attempt-125723.zip`；SHA-256 `a6c56f41acf8be1b62c995b88c45c37e7864c1f6021c5c50a509d731e66633cd`；6 个文本文件，未压缩总量 66,537 字节。
- ARM bundle：`build/v1.1-attempt-125723-arm.zip`；SHA-256 `61333e58f228545fe0ec903ee5994c73199484acc535542c49cd8287d5bc2eaf`；165,836 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：16/16 事件通过 CLI 校验。平台 native trace SHA-256 为 `4636eb1b8e6c7cc07b08fe4b61595d274d4b71ac5c067c929a401a9788cd1e50`；规范化 trace SHA-256 为 `bce6b56726bb99017b0f89c88ca23cb5884230b4998c1cd002a7081fd64e95a1`；原始脱敏导出 SHA-256 为 `05de4281e14d782c425243cccac45ce4c10d580da750f6999273f8742ae7b506`。
- 从冻结 ZIP 独立运行合成烟雾测试：6 个文件哈希全部匹配，4 行表格完整，`Group A` 保留。正式评分下降后，该版本不再作为当前提交目录内容，但所有回退材料均保留。

## v2.0（未采用）核验

- 单一试验变量：仅把 `SKILL.md` 从 107 行、7,963 字节压缩为 44 行、4,652 字节；解析器、合同工具、方法说明和示例的哈希均与 v1.0 相同。
- 本地原始回归 6/6 通过，2.697 秒；从正式 ZIP 独立运行合成烟雾测试，6 个文件哈希全部匹配，表格结果保持 v1.0 的 3 行。
- 正式资源 ZIP：`build/v2.0-attempt-125988.zip`；SHA-256 `9d162dc33ff62b7d7362f52c0b047ef26a0e785b1216b376b2319d1e0d330182`；6 个文本文件，未压缩总量 62,321 字节。
- ARM bundle：`build/v2.0-attempt-125988-arm.zip`；SHA-256 `37b14b7c38acaa6195df9d2a1d2fc53c0668971f53774676f800c4b9fb6b647f`；158,837 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：19/19 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `4ea6a11d626f6b238fb3740c6082fc6dc8c7edf57ce798854df21c4e8e0f11d6`，规范化 trace SHA-256 为 `329ee5717b0f5a670a79304914c3cc3711a6d47d486a432f3bb4f850193a959b`。
- 正式得分 63.6667，未超过当时的最佳且未达到 75 分目标。源码、两个 ZIP、独立提交目录和轨迹均保留，但当时最佳仍为 v1.0。

## v2.1（并列最佳）核验

- 单一试验变量：从 v1.0 主指令出发，仅将解析器与合同脚本改为按需调用；现有读取工具能准确完成合同时不强制运行脚本，算法与资源不变。
- 本地回归 6/6 通过，2.865 秒。正式资源 ZIP：`build/v2.1-attempt-126206.zip`，SHA-256 `a18fad709dd71331410a09c8a607b20d524ad2b494102f71b3f30a3cb2a6ff03`；6 个文本文件，未压缩总量 66,116 字节。
- ARM bundle：`build/v2.1-attempt-126206-arm.zip`；SHA-256 `09a250d3482da8a411ca51a94af60e4239ca8fee4502a4409d24cb46442e832b`；171,928 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：24/24 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `b1fb8a8fe40a42b1b54fa00b9477eb391ed0c960a7bf9f7a41c4d3c7618ebdda`，规范化 trace SHA-256 为 `0b4eec8d6963e3c5d8cb0073b713f36337e7c7002da5724c58be92413063b13e`。
- 正式得分 65.6667，与 v1.0 并列最佳。公开 `main` 已在评分前补齐到 commit `9526cec110a0c4e5cb12f9ea0043a1354cae77ef`，未登录 Raw GitHub 可读取可选调用规则。

## v2.2（此前最佳）核验

- 单一试验变量：区分自动 `document.status` 与案例完成状态；完成后移除 `unfinished_case`，`success` 必须具有非空 `sources`。真实不确定性仍可保留，解析算法不变。
- 本地回归 6/6 通过，2.953 秒；新增占位 `success` 与空来源 `success` 两个拒绝断言。真实 16 页样本的 `partial` 仅由内部提取器一致性警告触发，支持该项合同分诊。
- 正式资源 ZIP：`build/v2.2-attempt-126406.zip`，SHA-256 `ac74f190006856bcd0de8730290490f54bc0e393bedecd25feab06ea3e4e0d4a`；6 个文本文件，未压缩总量 67,218 字节。
- ARM bundle：`build/v2.2-attempt-126406-arm.zip`；SHA-256 `7aab4ad5f37a60680e245b84992ba4436613e6c432e99542618ef1735c94e864`；178,944 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：28/28 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `2bb5720c17ea66db35a782cd2675df4cd1933e5beeac1b028570e5306d5960b5`，规范化 trace SHA-256 为 `66422c45fb7027ff404e287c135d6b32d0695f7e6f02b018a678c1b1d60eff3a`。
- 正式得分 66.6667，发布后成为当时最佳，后被 v2.3 超过；公开 `main` 与 commit `422e1bc6341697e82ddf901187f0e42c8febfb73` 一致。

## v2.3（当前最佳）核验

- 单一试验变量：仅将 `SKILL.md` 与最小示例中的 6 条命令从 `python` 改为 `python3`，解析脚本与最终合同规则不变。
- 使用 `python3` 运行原始回归 6/6 通过，3.160 秒；使用同一命令完成正式构建。该观测不支持对总分增幅作案例级定量归因。
- 正式资源 ZIP：`build/v2.3-attempt-126595.zip`，SHA-256 `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`；6 个文本文件，未压缩总量 67,224 字节。
- ARM bundle：`build/v2.3-attempt-126595-arm.zip`；SHA-256 `21b7f0bfc04c63c92900426a4ba24eba837a430699f051547736beae443d186b`；182,708 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：32/32 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `2f6bbe1b3520f9e99c845fc6fb17b25893bcb676769b20b95f81e6d9de56e669`，规范化 trace SHA-256 为 `d001c447df03de6b6f3035bd6e141caf9e57a411f7cb0008e28dd3ae85587190`。
- 正式得分 71.6667，为当前最佳；公开 `main` 与 commit `f23dd6bbd1087c58151af8960dabee99fb8bf67a` 一致。

## v3.0（未采用）核验

- 单一试验变量：新增哈希绑定的 300 dpi 区块/表格局部裁剪脚本及说明，既有解析规则不变。
- 本地回归 7/7 通过，3.228 秒；正式 ZIP 独立链路测试通过，7 个文件哈希全部匹配。合成表格和真实 Table 2 局部图均经人工查看，裁剪范围完整；未知区域返回非零。
- 正式资源 ZIP：`build/v3.0-attempt-126764.zip`，SHA-256 `6c340c663f8d127410c478196364519039d509cb3168b087b849f07df00f54be`；7 个文本文件，未压缩总量 76,207 字节。
- ARM bundle：`build/v3.0-attempt-126764-arm.zip`；SHA-256 `bab8ffb7a561ab26213b82433a51dc7f8b23d2775cbafcf23020f9dea8fd2881`；206,587 字节；27 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：36/36 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `8ffd08c9ff4cb6ece291a75cb44f7317148053a3983ebe8b9dadf8eec9d6fb3e`，规范化 trace SHA-256 为 `4b36eedd5a0cfdb87836ea79eb262a376319f67d2ba8cca1bb135260711414c6`。
- 正式得分 63.6667，低于最佳 8.0000，未采用。运行内容已恢复为 v2.3；v3.0 的 commit、ZIP、目录、轨迹和最终记录均保留。

## v3.1（最终实验，未采用）核验

- 单一试验变量：已有前置候选后，遇到开头三个词含 `Abstract` 或前 20 字符含“摘要”的正文即停止前置元数据收集。
- 本地回归 6/6 通过，3.020 秒；新增断言确认摘要块与 L1/R1 正文不再误标。真实 BERT 首页的标题、作者和机构区块与此前结果完全一致。
- 正式 ZIP 独立测试通过，6 个文件哈希全部匹配；资源 ZIP SHA-256 `60a1d797a257662a3bcc5f203a9837c2bd08fb693cc805b9b2081de240a0a8b2`，未压缩总量 67,699 字节。
- ARM bundle：`build/v3.1-attempt-126948-arm.zip`；SHA-256 `26bb82452bdb44757fad10b00da084ee4fac82d6e3868f139066187348e16d21`；193,890 字节；25 个条目；无禁用输出类型、凭据模式命中或 CRC 错误。
- 轨迹：40/40 事件通过 CLI 校验；native 与原始脱敏导出 SHA-256 均为 `269cfab168371a6a4a35bd61b4ea820ffc518c85316f13b88dc3c0769370d151`，规范化 trace SHA-256 为 `35828f76a7cfb7c715ff48c75f7e4acde15c3d5a31bd5f315ec7fcd3234dfecf`。
- 正式得分 66.3333，低于最佳 5.3334。按用户指示停止实验，恢复并最终重提 v2.3 最高分版本。

## 公开作品与提交链接

- 历史独立公开仓库：`https://github.com/Spaceburial/pdf-layout-evidence-skill`。
- 历史作品目录：`https://github.com/Spaceburial/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`。
- 本轮 v4.0 公开仓库：`https://github.com/asdggjskd/pdf-layout-evidence-skill`；作品目录为 `https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`。
- v4.0 提交目录根部 `GITHUB_URL.txt` 第一行即本轮作品目录链接；未使用第二行，因为链接已经直接定位本题作品。
- 未登录 GitHub 页面与公开 API 均已读取到 v4.0 作品目录。初始运行版本 commit 为 `a938eb915ca8992597d3530dc1e5d7a5b00578fb`；5 个运行文件的远端 SHA-256 与本地正式包全部一致。

## 高分作品参考边界

官方公开 attempts 列表可见非管理员覆盖的 83 分 attempt `74006`、`74050`，但其公开记录没有作品链接；公开 raw-messages 与 bundle 下载均返回 404，讨论区检索也未发现作者分享的方法材料。因此本轮没有复制或声称借鉴高分作品的实现，后续修改仍以可复现缺陷为依据。

## 当前最佳与回退点

**历史会话最佳为 v2.3，attempt `126595`，正式分数 71.6667/100；当时的 75 分目标尚未达到。** v2.2 attempt `126406` 以 66.6667 保留为前一回退点。候选评测期间工作目录可包含新版本，低于最佳时恢复 v2.3。各版本的源码 commit、ZIP、独立提交目录、轨迹及最终响应记录均保留；不得把本地测试结果写成平台成绩。

## 2026-11-30 当前会话（目标 70，最多三次新提交）

- **历史终态更正**：公开 API `GET /api/attempts/127098` 现已返回 `execStatus=completed`、`resultsJson.harbor_status=scored`、`score=65.6667`，完成时间为 2026-11-29T16:03:05Z。此前“最后已知 `queued`、正式分数 `null`”被该真实记录替代；历史最佳仍为 126595 的 71.6667，但相同 bundle 重提没有复现该分数。
- **恢复证据**：从公开仓库 `Spaceburial/pdf-layout-evidence-skill` 的恢复 commit `3209ea2e12613d78d1792ffd82d6b678bb87dfd9` 逐 blob 恢复 17 个文件，全部 Git blob SHA-1 匹配。解析器 SHA-256 为 `996f0c7740aedb778e2e707d17ad5ad2b1f15f35ee72565c5e1f353c8b99b559`。
- **精确回退包**：`build/v2.3-attempt-126595.zip`；SHA-256 `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`，与历史最佳资源 ZIP 完全一致。公开 `main` 当前 commit 为 `1d87db1d1905fc4cc4df6e97998e7b3484e039e7`，其 5 个运行文件 blob 与恢复版本一致。
- **v4.0 候选变量**：仅增加证据约束的接触字形重建。词元间距须不超过 0.25 point，拼接词经 NFKC 后须存在于同一 PDF 普通文字层；保留 `raw_text`、`raw_words`、坐标和逐处修正记录。栏序、章节、表格、OCR 与合同算法不变。
- **本地验证**：7/7 通过，包括正向双栏、复杂候选表、希腊字母、缺失 PDF、OCR 不可用、信息不足、合同拒绝规则，以及有/无普通文字层支持的字形处理。合成样本 7 处拆分恢复，内部词项一致性由 0.9426 提高到 1.00；这只是合成结果。
- **v4.0 资源包**：`build/v4.0-touching-glyph-reconstruction.zip`；SHA-256 `a9be981f707d06932bb0eae88e2257be7b8e84aaf635c52932415c25c92ca898`；6 个文本文件，未压缩总量 72,925 字节。ZIP CRC、逐文件哈希、frontmatter、UTF-8/LF、资源引用、凭据模式及解包独立运行均通过。`GITHUB_URL.txt` 指向本轮实际公开仓库 `https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`。
- **公开源码与终验**：v4.0 已发布至 `asdggjskd/pdf-layout-evidence-skill`，初始运行版本 commit `a938eb915ca8992597d3530dc1e5d7a5b00578fb`；匿名 API 核验 5 个运行文件全部匹配。2026-11-30T13:00:09Z 隔离回归 7/7 通过，2026-11-30T13:00:45Z 最终 ZIP 在无关工作目录解包执行及合同校验通过。测试重复运行问题仅通过测试目录隔离修复，运行时代码未变。
- **正式提交与最终成绩**：2026-11-30T13:19:17Z 创建 attempt `129821`、job `101988`，本轮第 1/3 次。Worker 确认 ARM bundle `2fe128051c220dfef420efd9266fbaa068ecf4b435bd6419938eab651e8e2bd9`、278,269 字节、38 个条目；native trace SHA-256 `599f3eda021037691a5065d5f8978a92dd3844db1304cb2646808528a6044bfd`。官方记录最终于 2026-11-30T15:34:34Z 更新为 `execStatus=completed`、`status=scored`、`scoreIsFinal=true`、`harbor_errors=0`，正式分数 **60.6667/100**；`resultsJson.harbor_score=60.666667`，`trace_factor=1.0`。
- **v5.0 本地与公开论文验证**：12/12 合成回归通过（8.709 秒）；公开 arXiv:1810.04805 的纯数字误标标题由 9 降为 0，表格候选由 6 增至 8，恢复 Table 3/4（各 8 行），Table 7 由 6 增至 12 行；327 处行尾连接均记录证据。原始词项一致性保持 0.966673，连续阅读视图为 0.996545；这些是本地提取一致性，不是视觉准确率或平台分数。
- **v5.0 资源与独立执行**：`build/v5.0-layout-table-evidence.zip`；SHA-256 `e0d5cc151ee7bb4d18a805937adb6427193dcf78ebfd73ccb27958e258c8b106`；7 个文本文件、106,362 未压缩字节。解析器 SHA-256 `72010a0942d8ba3901a3f298cfa91eec6b8b67b740690eb676a8af9718297277`，新增区域工具 SHA-256 `7f676f9f409d3b1ea60a811bc01e7c1afe97e073d4dd48ffb8c422771c5b028e`。最终 ZIP 在无关目录通过解析、严格证据、局部裁剪、续表和公开论文检查，记录于 `build/v5.0-independent-validation.json`。
- **v5.0 公开发布**：运行版本 commit `e7fd54cd9f634ab728b72dd8edbeff2149c353de`，tree `004a784b2b63f8ef937dbdd3c9661181739b8b1e`；未认证下载公开 `main` 的六个运行文件，SHA-256 与资源报告全部一致。发布记录为 `build/publication-v5.0.json`。
- **v5.0 打包与 preflight**：最终 ARM 为 `build/v5.0-layout-table-evidence-arm-schema-fixed.zip`，SHA-256 `98922d1d66c86dd0ea08332b6fd5734f2b903326e8e7694be969d1674bbdcc4f`，375,830 字节、36 个条目。21 条轨迹事件与 6 组工具调用配对完整，raw/native trace 均存在；官方 manifest、characterization、trace schema，输出哈希、镜像一致性、时间窗、ZIP 时间戳与凭据扫描全部通过。官方 CLI 对最终预建包 dry-run/preflight 返回 `bundle_warnings=[]`，未创建 attempt。
- **v5.0 正式提交**：2026-11-30T17:11:41Z 创建 attempt `130709`、job `102676`，本轮第 2/3 次新提交。Worker 确认 bundle SHA-256 `98922d1d66c86dd0ea08332b6fd5734f2b903326e8e7694be969d1674bbdcc4f`、375,830 字节、36 个条目；native trace SHA-256 `2aa82c52c208f87e139a3ad267fb228f90d450dda206281953b9082456a335b7`。平台记录中的 `countsTowardQuota=false` 不用于放宽用户指定的三次上限。初始状态仅为 `queued`、`scoreIsFinal=false`，没有成绩；详见 `build/v5.0-submission.json`。
- **v5.0 首次评分基础设施失败**：attempt `130709` 经 358 次只读状态轮询、约 4 小时 39 分钟后，于 2026-11-30T21:55:16Z 更新为 `status=pending_review`、`execStatus=failed`、`harbor_status=evaluation_error`、`JudgeUnavailable`、verifier `return_code=1`；`harbor_score=null`、`scoreIsFinal=false`。默认 `score=0` 不是有效成绩。证据保存于 `build/v5.0-evaluation-error.json`。
- **同 attempt 恢复尝试**：只对 `130709` 重传相同冻结 bundle，没有新建 attempt；Worker 返回 `evaluation_failed` 而非 `queued`，job 仍为 `102676`，表明该补传接口不能重置已终止评分。记录为 `build/v5.0-same-attempt-retry.json`。
- **最后一次故障恢复提交**：2026-11-30T21:58:37Z 创建 attempt `130855`、job `102803`，本轮第 3/3 次新提交。bundle SHA-256 与 native trace SHA-256 均同 `130709` 完全一致；因前一次只有 `JudgeUnavailable` 且从无有效或临时分数，这是故障恢复，不是利用评分随机性。初始 `queued`、`scoreIsFinal=false`，详见 `build/v5.0-infrastructure-retry-submission.json`。
- **v5.0 最终恢复尝试仍遇基础设施错误**：attempt `130855` 经 96 次官方状态轮询，于 2026-11-30T23:18:22Z 进入 `status=pending_review`、`execStatus=failed`、`harbor_status=evaluation_error`、`JudgeUnavailable`；verifier `return_code=1`、`timed_out=false`，`harbor_score=null`、`scoreIsFinal=false`。canonical ingress 与 `130709` 的提交哈希和 6 文件数一致。最终状态保存于 `build/v5.0-final-status.json`。
- **最终结论**：本轮三次新提交已全部使用；v4.0 attempt `129821` 的唯一本轮有效成绩仍为 **60.6667/100**，v5.0 没有任何有效平台分数。历史有效最佳仍为 v2.3 attempt `126595` 的 **71.6667/100**。70 分的本轮停止条件未达到，但阻塞原因是平台 `JudgeUnavailable`，不是可观测的 v5.0 低分；不再监控、创建提交或重传。所有运行文件、ARM 包、轨迹、错误与 v2.3 回退包均保留。

## 2026-12-01 v6.0 本地修改（不消耗提交）

- 用户要求“分数低进行修改”后，仅开发、验证和发布本地候选；三次平台提交上限仍然适用，未创建 attempt、未重传 ARM、未轮询新评分。
- v6.0 针对公开产物中可复现的 D1–D9 缺陷修改：复合词连字符、数值矩阵脚注误判、全表固定列与空单元格、页底标题、竖排侧边标记、分离脚注标签、错误区块引句、错误来源哈希和解析器/产物漂移。
- 合成与负向回归 **16/16**；公开 arXiv:1810.04805 回归 **21/21**。公开 Table 3/4/6/7 的目标单元格和行数均通过，阅读顺序不重复、不丢正文块；这些是本地证据，不是平台分数。
- 资源包 `build/v6.0-layout-table-evidence.zip`，SHA-256 `b021024ddfb01751030d2c861b22ffd9aacc07757864adb16d981dfe04f22afb`；7 个文本文件、123,347 未压缩字节。解析器 SHA-256 `9266d382de515a1dc9039da8c33826ce28a6230ebec4fea5705b3da05977b3e8`，合同检查器 SHA-256 `af70fd6bedd077714f83287783a89bbec82056b1b145f8b59bc98aadf5bc5667`。
- 精确 ZIP 在无关目录独立执行通过，严格证据接受正确引用并拒绝错误区块和错误主来源哈希；资源限制与凭据扫描通过。记录为 `build/v6.0-independent-validation.json` 与 `build/v6.0-public-regression.json`。
- v5.0 和 v2.3 的历史归档未修改。v6.0 没有有效或临时平台成绩，历史最佳和回退点不变。
