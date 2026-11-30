# v5.0 validation report

## Scope and submission boundary

Candidate: `v5.0-layout-table-evidence` for challenge `product-arena-08-3027d350`. It replaces v4.0 after attempt `129821` reached a genuine final score of **60.6667/100**. This report contains only local synthetic, public-paper, packaging, and publication evidence; none is represented as an official platform score.

The candidate preserves the exact `case_id`/`output_contract` workflow and makes substantive changes to reading-order auditing, numeric-table classification, line-joined reading text, supplemental table rows, explicit continuation links, mixed-page OCR isolation, region-level rendering/OCR, and final evidence auditing.

## Reproducible public-paper baseline

The public, 16-page arXiv:1810.04805 PDF was used only as a smoke test, not as a formal case. Comparing the saved v4.0 baseline with the v5.0 candidate:

| Observation | v4.0 | v5.0 |
|---|---:|---:|
| Table candidates | 6 | 8 |
| Table 3 candidate rows | absent | 8 |
| Table 4 candidate rows | absent | 8 |
| Table 7 candidate rows | 6 | 12 |
| Pure-numeric blocks mislabeled as headings | 9 | 0 |
| Plain-confirmed touching-glyph repairs | 191 | 191 |
| Raw/bbox token agreement with plain Poppler | 0.966673 | 0.966673 |
| `continuous_text` token agreement with plain Poppler | not available | 0.996545 |
| Plain-confirmed line-end joins | not available | 327 |
| Pages with lossless, unique reading-order ID sets | not explicitly checked | 16/16 |

The immediate cause of the missing tables was reproduced: strings such as `71.4 74.9` matched the numbered-heading prefix rule, and the table collector then excluded those blocks as headings. Requiring a textual title after a section number recovered Table 3 and Table 4 and restored the additional Table 7 rows. This is a code-level observation on one public paper, not a claim about hidden cases or score causality.

The v5.0 default retains v4.0's same-PDF plain-text-confirmed touching-glyph reconstruction. An explicit `--glyph-repair off` mode preserves untouched bbox tokens. The new `continuous_text` view never overwrites raw `text`; every evidence-confirmed line-end hyphen join is recorded.

## Expanded synthetic regressions

`python3 tests/run_tests.py` completed **12/12 tests in 8.709 seconds** before the recorded resource build. Coverage includes:

- positive two-column ordering, unique/lossless reading-order IDs, ordering trace, merged headings, and page/block coordinates;
- existing 3×3 table, Greek symbols, equation label, and seven evidence-confirmed glyph repairs;
- optional raw bbox mode and confirmed removal/retention/rejection of line-end hyphen joins;
- numeric-only table cells, supplemental single-cell rows, `Table S1` continuation, and bidirectional continuation links;
- mixed-page OCR isolation from native reading order and automatic preview generation;
- valid evidence, out-of-range page rejection, strict unmatched-quote rejection, and source hashing;
- hash-bound region rendering and unknown-block rejection;
- missing PDF, image-only/OCR-unavailable behavior, undetermined output, missing fields, placeholder success, and empty sources.

All PDFs and expected values in this suite are explicitly synthetic. The tests do not include formal cases, prepared answers, or hidden material.

## Formal resource package

- ZIP: `build/v5.0-layout-table-evidence.zip`
- SHA-256: `e0d5cc151ee7bb4d18a805937adb6427193dcf78ebfd73ccb27958e258c8b106`
- Contents: seven UTF-8/LF files, 106,362 uncompressed bytes; ZIP bytes 34,648; no symlinks or executable shell entry point.
- Parser SHA-256: `72010a0942d8ba3901a3f298cfa91eec6b8b67b740690eb676a8af9718297277`.
- `SKILL.md` SHA-256: `89637d8a1acc5c1a762fee62ad84620106d3eb81aa46635fe8e258f51ab59666`.
- `result_contract.py` SHA-256: `570c48ea50f73b77659cc53d83051e6f98f61fd43f6cc1c38ed197ff304fe44b`.
- `render_region.py` SHA-256: `7f676f9f409d3b1ea60a811bc01e7c1afe97e073d4dd48ffb8c422771c5b028e`.
- `GITHUB_URL.txt`: `https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`.

The explicit build allowlist now includes the new region tool. The builder validated UTF-8/LF, frontmatter, resource links, Python syntax, credential patterns, per-file and aggregate limits, ZIP CRC, and per-file ZIP hashes.

## Independent execution of the exact ZIP

`.tmp/verify_v5_zip.py` unpacked the final ZIP into `build/v5-independent-gfdjz3kn`, verified every file hash, and executed the unpacked scripts from an unrelated working directory. The following passed:

- synthetic parsing, glyph reconstruction, table reconstruction, and merged-heading Markdown;
- result initialization and `check --document --strict-evidence` with a real extracted heading, bbox, and quote;
- region PNG generation with matching source SHA-256;
- synthetic numeric-table recovery, supplemental row retention, and bidirectional continuation links;
- public-paper parsing from the unpacked ZIP with eight tables, Table 3/4 = 8 rows each, and `continuous_text_agreement = 0.9965454175980492`.

Machine-readable output: `build/v5.0-independent-validation.json`.

## Publication and official preflight status

The validated runtime was fast-forward published to public GitHub at commit `e7fd54cd9f634ab728b72dd8edbeff2149c353de` (tree `004a784b2b63f8ef937dbdd3c9661181739b8b1e`). Anonymous raw downloads from `main` matched all six runtime resources byte-for-byte against the resource report; see `build/publication-v5.0.json`. `GITHUB_URL.txt` is the generated seventh resource and points to this public Skill directory.

Official CLI 0.1.58 dry-run built the ARM 1.1 bundle with 21 typed events, six paired tool calls, native trace and raw messages. The schema-fixed final prebuilt bundle then passed official dry-run/preflight with `bundle_warnings=[]`. Final ARM SHA-256 is `98922d1d66c86dd0ea08332b6fd5734f2b903326e8e7694be969d1674bbdcc4f` (375,830 bytes, 36 file entries). Offline audit additionally passed official manifest/characterization/trace schemas, output/resource hashes, mirrored outputs/results, artifact paths/time windows, valid ZIP timestamps and zero credential-pattern hits; see `build/v5.0-arm-audit.json` and `build/v5.0-final-preflight.json`.

After those gates, attempt `130709` / job `102676` was created at 2026-11-30T17:11:41Z as the session's second new submission. Worker metadata confirmed the frozen bundle hash, size and entry count; native trace SHA-256 is `2aa82c52c208f87e139a3ad267fb228f90d450dda206281953b9082456a335b7`. After 358 polls over about 4h39m, it reached `pending_review` / `execStatus=failed` at 2026-11-30T21:55:16Z with `JudgeUnavailable`, `harbor_status=evaluation_error`, `harbor_score=null`, and `scoreIsFinal=false`. The default zero was not a score. A same-attempt re-upload returned `evaluation_failed` and did not requeue it; no new attempt was created by that operation.

The third and final new attempt, `130855` / job `102803`, was created at 2026-11-30T21:58:37Z solely to recover from this unscored infrastructure failure. It intentionally reused the identical frozen bundle and trace; this is not score-variance gambling because attempt `130709` never produced a score. After 96 official status polls, attempt `130855` also terminated with the same infrastructure error at 2026-11-30T23:18:22Z: `status=pending_review`, `execStatus=failed`, `harbor_status=evaluation_error`, `JudgeUnavailable`, verifier return code 1, no timeout, `harbor_score=null`, and `scoreIsFinal=false`. The canonical ingress hash and six-file count matched attempt `130709`. No official v5.0 score was ever produced; the displayed zero is non-final and is excluded from comparisons.

All three new attempts are now used. Monitoring and submissions have stopped. The only valid current-session score remains v4.0 attempt `129821` = 60.6667/100; the historical valid best remains v2.3 attempt `126595` = 71.6667/100. The 70-point current-session target was not reached, but the observed blocker is judge availability rather than a scored v5.0 deficiency. Final evidence is `build/v5.0-final-status.json`. Actual response summaries are `build/v5.0-submission.json`, `build/v5.0-evaluation-error.json`, `build/v5.0-same-attempt-retry.json`, and `build/v5.0-infrastructure-retry-submission.json`. The frozen runtime, ARM bundle, traces and historical rollback archives remain preserved.

## Rollback evidence

Historical best resource: `build/v2.3-attempt-126595.zip`, SHA-256 `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`. V4.0 resource: `build/v4.0-touching-glyph-reconstruction.zip`, SHA-256 `a9be981f707d06932bb0eae88e2257be7b8e84aaf635c52932415c25c92ca898`. Both remain preserved; identical bundles are not resubmitted to gamble on scoring variance.
