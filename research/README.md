# M13 • Experiment Lab

This framework compares merge detection and resolution on controlled Python packages without touching registered projects. The v1 labels are AI-reviewed. **Human verification, approval and formal evaluation remain pending.**

## Try a run

From the ConflictLab root in PyCharm, use the existing `conflictlab` environment. Start or restart the single backend with the current code.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [Experiment Lab](http://127.0.0.1:8000/#experiments). No project selection is necessary. The project form below the benchmark stores pending project records independently.

1. Choose the **dependency** group, leave **Git + AST** and two repeats, and select **Run pilot**.
2. Open an ID in the table. Inspect the Git file contents, AST rule C09, affected symbol and dependency edges. A file can merge cleanly while its import now points at a removed provider.
3. Use **Download JSON** before a new run or navigation. The current result is held in this tab. The web server accepts known IDs only and stores no experiment output.
4. For local inference, select a single case and **Add paired local SLM**. Check both task descriptions, repeats and first seed. Each repeat makes two requests to an already available local Ollama instance with `qwen2.5-coder:3b`. Generated files are treated as text. Do not run them.

The API uses GET `/api/benchmark/cases` and POST `/api/benchmark/run`. A paired request can use the following body.

```json
{"ids":["6d309fd33585"],"paired":true,"repeats":2,"seed":42}
```

## Reproduce from the terminal

Use a fresh output name each time. Run paired jobs serially with other model work. The generation lock protects the web process only. The CLI permits the entire corpus for both methods. Omitting IDs selects all 60 cases.

```powershell
python -B research/ground_truth/freeze.py
python -B -m research.experiments.verify
python -B -m backend.benchmark.runner --output research/results/repeat-detection.json
python -B -m backend.benchmark.runner --paired --id 6d309fd33585 --id c0e03e14de96 --seed 42 --repeats 2 --output research/results/repeat-paired.json
```

The first two commands only audit existing evidence. The last two create new artifacts. The CLI refuses to overwrite an existing path. Each batch includes its run ID and UTC interval, inputs, fixture sources, acceptance tests, label freeze and hashes, run settings, host and source metadata, per-trial detector evidence and timings. Paired output adds model metadata, exact prompts, response schemas, generation options, returned envelopes and static outcomes. Report files contain answers. Never use them as blind review inputs. New run IDs and timings will differ. Fixed seeds do not guarantee identical generations.

The web API limits paired runs to one scenario per request, with one to five repeats. It rejects unknown, duplicate or caller-supplied file inputs. Missing model metadata prevents a paired run. Model call errors, incomplete output, invalid paths and invalid Python are distinct outcomes. An unknown detector result is never counted as compatible. Save JSON locally before closing the tab. There is no resumable job queue.

## Evidence and limitations

- [Study questions and selection protocol](experiments/protocol.md) and [CooperBench assessment](benchmarks/cooperbench.md)
- [Blind packet](ground_truth/blind.json), [original labels](ground_truth/original.json), [reviewer rows](ground_truth/reviewer.tsv), [review method and human follow-up](ground_truth/README.md), [freeze](ground_truth/freeze.json)
- [Fixed references and v1 acceptance tests](benchmarks/fixtures.json) and [supplemental assertion](benchmarks/acceptance_extra.json)
- [Full detection pilot](results/m13-detection.json) and [paired pilot](results/m13-paired.json)
- [Artifact verification code](experiments/verify.py) and [isolated control checks](../tests/integration/test_benchmark_references.py)

### What happened on 15 December 2026

The two detection repetitions agreed on every case. Each row below counts unique scenarios once. The AST result uses the existing production heuristic. Ten closely related examples of one import pattern account for the entire difference. These are synthetic pilot observations.

| Family | Cases | AI-reviewed conflicts | Git flagged | AST flagged |
|---|---:|---:|---:|---:|
| Same function | 10 | 10 | 10 | 10 |
| Delete and modify | 10 | 10 | 10 | 10 |
| Signature | 10 | 10 | 10 | 10 |
| Dependency | 10 | 10 | 0 | 10 |
| Multi-file class | 10 | 10 | 10 | 10 |
| Independent | 10 | 0 | 0 | 0 |

The paired pilot made eight real model calls. All eight responses parsed and compiled. With seeds 42 and 43, both methods missed the combined expression on `6d309fd33585`. On `c0e03e14de96`, SLM-only matched both times while the assisted response left the consumer empty both times. Exact reference AST matches were **2/4 SLM-only** and **0/4 assisted**. No candidate was executed or accepted. Differences in prompt length and context, two hand-selected cases and repeated outputs preclude a general ranking.

The recorded environment was Windows 11 build 26300, AMD64, 16 logical CPUs, 16,438,312,960 bytes RAM, Python 3.12.16, Git 2.56.1.windows.2 and Ollama 0.40.22 with Qwen2.5-Coder 3B Q4_K_M. Each request used temperature 0.2, context 4096, output limit 768 and no retries. Device placement and exact accelerator utilization were not measured.

### Acceptance-test audit after the pilot

The original 60 reference packages passed in the pinned Docker test fixture. Testing the unchanged base and each standalone edit exposed one false acceptance among 180 controls. In `68992b2d34ed`, agent A returns `x % 4`. At −3 and 6 it coincides with the combined `max(1, x) % 4`. At zero the required result is 1, while agent A returns 0.

The separate supplement adds this probe. The Docker control test verifies the original gap and the supplemented behavior on the same 240 fixed packages. All 60 references pass and all 180 controls fail the combined criteria with the supplement. No other case changed. The v1 runner and archived artifacts preserve the original acceptance text. Apply the supplement in a separately versioned test profile before any later behavioral evaluation. This correction did not change labels or static comparison results. The tests sample behavior and cannot prove complete correctness.
