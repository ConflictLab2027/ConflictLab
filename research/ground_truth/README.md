# Frozen review record for M13 v1

**AI-reviewed labels. Human verification and sign-off are pending.** No human annotation, adjudication or approval is claimed. This is a controlled pilot set.

## What the reviewer saw

The assignment used a fresh Codex GPT-6 reviewer context on 15 December 2026. The reviewer received only instructions for reading and returning the review and [the blind packet](blind.json). The packet contains the predefined decision rule, two tasks, full base and edited Python files and opaque identifiers sorted by a hash of the scenario. Agent roles alternate within each family. There are no family names, proposed labels, existing confidence scores, detector reports, reference solutions, acceptance tests or expected outcomes in the packet.

The reviewer was told to read only that file, make one independent binary judgment per ID, avoid assumptions about class balance, explain the specific reason, give high, medium or low confidence, and indicate whether human review was needed. This was a fresh conversation context with a read-only assignment. It was not a separate filesystem sandbox. No detector outputs had yet been collected for v1. GPT-6 (Codex) is the reviewer-reported model identity. The exact model build and sampling settings were unavailable. The local Qwen model used later in the resolution pilot did not label cases.

## Evidence in chronological order

1. The [builder](../benchmarks/build.py) created the blind packet, [fixtures](../benchmarks/fixtures.json) and [original labels](original.json) in exclusive-create mode. The original labels were assigned by the author from the scenario design. Their SHA-256 was `c83254e0c256b524d1165cbef551dff4c24c68f8e1d20d0b99b2f873d9c0a3f7` before review and remained unchanged.
2. [Reviewer judgments](reviewer.tsv) preserve the returned rows as tab-separated ID, label, confidence, human-review flag and justification, without a header. The model identity is recorded separately. All 60 judgments had high self-reported confidence. No case was flagged.
3. [Review calculation](freeze.py) checks unique and matching IDs, legal labels and confidence, reasons and flags. The [v1 freeze](freeze.json) contains the two-rater table, queue, labels, pending human status, UTC timestamp and SHA-256 hashes using LF line endings. The digest of the freeze is `7824cff9b0564e54e74714cbad6390da61f5418613eb0221d4508a42ca75216a`. The runner pins it and verifies the four source artifacts before running. This detects drift relative to the code. It is not a digital signature.
4. Labels froze at 12:27:03 UTC. The saved detection run started at 12:29:11 UTC. No label was changed after inspecting predictions.

| Original / reviewer | Compatible | Conflict | Total |
|---|---:|---:|---:|
| Compatible | 10 | 0 | 10 |
| Conflict | 0 | 50 | 50 |
| Total | 10 | 50 | 60 |

Observed agreement was 60/60 or **100%**. Agreement expected from the marginal frequencies was (10² + 50²) / 60² = 0.722222. Unweighted Cohen’s κ = (1 − 0.722222) / (1 − 0.722222) = **1.00**. The implementation reports null if marginal agreement equals one. This is agreement between two sets of labels. It says nothing on its own about detector accuracy or the correctness of either set.

## Human review and adjudication

There were **zero disagreements**, so the adjudication list is empty. A disagreement, low confidence or explicit review flag would retain both full judgments and empty decision, rationale, adjudicator and timestamp fields. The calculation blocks release of a consensus set in that case. No automatic relabeling, majority vote or prediction-based correction is permitted.

For independent human verification, provide only the blind packet, collect the human judgments before revealing other labels and preserve them separately. Compare by ID. Resolve disputed cases using the task requirements, record who decided, when and why, and retain the earlier versions. Record explicit sign-off separately. Any corrected corpus requires a new frozen version before evaluation. Never edit the pilot freeze or treat an empty queue as approval.

The author and reviewer share a model family. Their errors may correlate. The same six templates recur across ten transformations, with more conflicts than compatible pairs. All-high confidence is uncalibrated. The agreement statistic is descriptive for these cases only.
