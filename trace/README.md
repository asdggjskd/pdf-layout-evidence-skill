# Trace provenance

`trace_steps.json` is a typed-step summary of recorded actions in the current SciMaster session. It contains actual decisions, tool categories, observed outcomes, artifact paths, public commits, and local validation results. It is **not** a complete native SciMaster session log and does not contain hidden reasoning, system prompts, credentials, official test cases, or prepared answers.

The file exists because the available session metadata contained only the session ID and no native JSONL path. Artifact timestamps use observed UTC modification times; the v4.0 terminal decision uses the official attempt update time. Narrative decisions are linked to supporting evidence times rather than presented as hidden native-event timestamps.

The official CLI 0.1.58 converts this summary to `trace_steps.jsonl`; `trace validate` checks that the JSONL contains usable typed events. Conversion/validation establishes accepted trace syntax only. It neither converts the summary into a native session nor establishes platform evaluation quality. Unknown cost/token values are left unknown rather than invented. The packaged trace ends at the pre-ARM decision. Dry-run/preflight, submission receipts, monitoring and terminal errors are stored separately under `build/v5.0-*.json` so the frozen bundle and its native trace remain byte-identical.
