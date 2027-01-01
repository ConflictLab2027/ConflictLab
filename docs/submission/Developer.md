# Developer guide

## Start here

From the extracted root, follow [Windows setup](../../WINDOWS.md). Use the existing conflictlab Python 3.12 environment. Keep the server on loopback with one worker and lifespan enabled. The project relies on local trust. Never expose the development server directly to other users. Never version an environment file. The archived data are unblinded.

| Change area | Start here | Invariant to test |
|---|---|---|
| Assembly and startup | backend/main.py, config.py, storage_lock.py | Only one writer owns the database lifespan. |
| Repository import | backend/services/ and backend/api/ | Reject paths outside managed storage and verify baseline hashes. |
| Agent proposals | backend/agents/task_worker.py and generation_service.py | Generation stores a proposal without changing files. |
| Application | backend/agents/application_service.py | Revalidate sources, target one workspace and retain recovery records. |
| Analysis | backend/ast_engine, change_detector, conflict_detector | Reparse both edits against a common parent. Preserve incomplete status. |
| Resolution | backend/resolver, validator, merge_engine | Bind decisions to current evidence. Keep runtime and live writes disabled. |
| Pilot | backend/benchmark and research/ | Preserve the frozen inputs and hashes. Version any new study separately. |
| UI | frontend/index.html, scripts/ and styles/ under frontend | Keep navigation, browser state and report downloads consistent. |
| Delivery | scripts/build_windows.py and scripts/windows.py | Include only distributable paths. Refuse altered packaged files. |

See [design diagrams](Diagrams.pdf) and [API operations](API.md). Settings are read through the CONFLICTLAB_ prefix. Use separate TEMP roots for test database, logs and workspaces. The browser stores the selected project and roadmap overrides locally. Check the selected project after changing installations.

## Change and verification loop

1. Work in a development checkout. Identify the router, service, persistence code, browser caller and nearest tests. Add a test for the invalid case as well as success.
2. Exercise a small offline group with `python -B -m pytest -p no:cacheprovider -q tests/integration/test_analytics_api.py`. Browser acceptance requires Playwright, Edge and a private server. Git integration tests need explicit permission for disposable repositories. Do not enable live inference, Docker execution or integration writes as part of routine checks.
3. For route changes regenerate the schema from `backend.main.app.openapi()` with isolated paths. Review request limits, status codes and response examples. Update the operation table and browser client together. A generic response schema still needs handler-level tests.
4. To diagnose a stuck task, inspect Activity Logs, the saved result and application status. Preserve any recovery files. On a clean stop, follow the trusted backup procedure before attempting recovery. Never delete storage to clear a lock.
5. M16 report sources are in render.py. A separate documentation environment with ReportLab can regenerate the three PDFs. The application does not require ReportLab. Review the pages after any layout change. The local distribution uses fixed names for the paper, slide deck and appendix.

## Reproduce the pilot tables without executing candidates

Run from the distribution root with a fresh output name.

```powershell
python -B -m research.experiments.verify
python -B -m backend.benchmark.reports --output recomputed.zip
Get-FileHash -Algorithm SHA256 -Path recomputed.zip,research/results/m14-evidence.zip
```

A matching digest verifies reconstruction from the archived observations. A fresh model run can differ. Review the [protocol](../../research/experiments/protocol.md), [label provenance](../../research/ground_truth/README.md), [study](../../research/M14.md) and [security log](../M14_SECURITY.md) before designing another study.

## Build a new Windows package

With a new output filename, run `python -B -m scripts.build_windows --output local-review.zip`. Compare two builds using Get-FileHash. The inner package-manifest.json lists each payload digest. Compare an external SHA-256 receipt from a trusted source before extracting. A matching digest alone does not establish authorship. Preserve previous outputs. Inspect archives for personal paths, credentials, private projects and stale studies before any authorized distribution.

The delivered ZIP includes the backend, frontend, standard Windows launchers, test sources, validation image definition, local documentation and research materials. It omits local environment settings, logs, personal projects, prior release ZIPs, internal development histories and one-off legacy maintenance scripts. Model weights, dependencies and container images are external. The image definition confers no permission to execute a candidate.
