# v4.0 validation and handoff report

## Scope

Candidate: `v4.0-touching-glyph-reconstruction` for challenge `product-arena-08-3027d350`.

The only production-behavior change is evidence-confirmed reconstruction of touching glyph fragments. Adjacent fragments are joined only when their horizontal gap is at most 0.25 PDF point, the NFKC-normalized joined token occurs in the same PDF's plain `pdftotext` output, and the joined text contains a letter. Original `raw_text`, `raw_words`, coordinates, uncertainty, and per-repair change records are retained. No dictionary-based or scientific-content guessing is used.

All numerical results below are local synthetic or packaging checks. They are not official platform scores.

## Formal resource package

- ZIP: `build/v4.0-touching-glyph-reconstruction.zip`
- SHA-256: `a9be981f707d06932bb0eae88e2257be7b8e84aaf635c52932415c25c92ca898`
- Contents: six UTF-8/LF text files, 72,925 uncompressed bytes; no symlinks or executable shell entry point.
- Parser SHA-256: `07c0710d6d81c41b4e62350395cc58abdb5b608cdea1283e00360f3e66a9d1ef`.
- `GITHUB_URL.txt`: `https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence`.

Rebuild command:

```powershell
python3 build_submission.py --github-url "https://github.com/asdggjskd/pdf-layout-evidence-skill/tree/main/pdf-layout-evidence" --output-dir submission/v4.0-touching-glyph-reconstruction --zip build/v4.0-touching-glyph-reconstruction.zip --report build/v4.0-touching-glyph-reconstruction-report.json
```

## Local execution evidence

- `python3 tests/run_tests.py`: 7/7 tests passed in 4.037 seconds. The suite covers positive two-column extraction, tables, Greek characters, missing PDF, unavailable OCR, undetermined output, result-contract rejection, and confirmed versus unconfirmed glyph reconstruction.
- A compatibility-wrapper run also passed 7/7 in 3.936 seconds. A previous rerun collision with an existing synthetic `result.json` was resolved by isolating every test invocation in a unique output directory; production code was not changed.
- Final ZIP independent execution: all six file hashes and ZIP CRC matched; the unpacked parser ran from an unrelated working directory; synthetic touching-glyph repairs = 7, table candidates = 1, table rows = 3; `result_contract.py check` returned valid.
- The synthetic fixture raised internal token agreement from 0.9426 to 1.00. This is a deliberately constructed local fixture, not an official case result.

Logs are under `build/v4.0-logs/`. Generated PDFs, test outputs, and caches are excluded from the formal `outputs/` Skill directory.

## Public source verification

Repository: `https://github.com/asdggjskd/pdf-layout-evidence-skill`.

Initial runtime publication commit: `a938eb915ca8992597d3530dc1e5d7a5b00578fb`, tree `39f12f7a4e0b2d593b02728ba023b00b0b0ea894`.

Anonymous GitHub page and API reads succeeded. The public `main` reference matched that commit at verification time, and all five runtime files had remote SHA-256 values identical to the local formal package. Later documentation or test-only commits must leave those runtime bytes unchanged.

## Trace and submission tooling

- `trace/trace_steps.json` is an honest typed-step summary of recorded current-session actions, not a complete native SciMaster session log.
- Official Playground CLI 0.1.58 raw package SHA-256 `ac03c8ec2490eeda43d904673e552c364590a523d9a7c370d4383ce5c0694146` matched the checksum declared by the official `install.sh`; the install script itself was not executed.
- The CLI converted 20 typed steps to JSONL. `trace validate` reported 20 JSONL events, 20 usable events, and `valid=true`.
- The converter's separate strict summary reports zero cost/token fields and a local thin-thought gate. Those values are unknown and were not fabricated. The platform protocol states that these local checks are not server refusal rules.

Formal ARM packaging produced an initial CLI bundle with SHA-256 `622288ef35f158ef6087f8480b3a3c7382d8f3608f6c7b5c2f62aad5f23714ff`. Offline schema validation identified the CLI's placeholder characterization as invalid against the simultaneously published official schema. Only `characterization.json` was replaced with observed, schema-valid evidence, and zero DOS timestamps were replaced with real source-file modification times. The final ARM bundle has SHA-256 `2fe128051c220dfef420efd9266fbaa068ecf4b435bd6419938eab651e8e2bd9`, 278,269 bytes, and 38 file entries. The exact final file passed official CLI preflight/dry-run with zero warnings, all three official schemas, 20 trace rows, seven paired tool calls, artifact time windows, six output hashes, and credential scanning.

Attempt `129821`, job `101988`, subsequently reached the genuine terminal state: `updatedAt=2026-11-30T15:34:34Z`, `execStatus=completed`, `status=scored`, `scoreIsFinal=true`, `harbor_errors=0`, and **score 60.6667/100** (`resultsJson.harbor_score=60.666667`, `trace_factor=1.0`). The platform returned only the generic summary “Received and graded in full. Solid — refine for a more complete and rigorous solution.” This is the first of at most three new attempts in the current session; two remain. The score does not identify a causal rubric dimension.

## Historical decision boundary

The historical best is attempt `126595` at 71.6667/100. The identical-bundle resubmission `127098` scored 65.6667, so identical content is not resubmitted to gamble on another score. The current session permits at most three new attempts and stops after a current-session valid score of at least 70. Exact v2.3 rollback ZIP SHA-256: `5fcc24bdc55a093c5894e8b93e29ca922b587ebfa1e6820de911e2d086d26f5c`.
