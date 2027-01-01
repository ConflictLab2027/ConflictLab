# Conflict Lab - Developer Handover

## M16 documentation and final submission | 16 December 2026

**22/22 local deliverables. 288 implementation items through M16. Weighted implementation 100%. Human verification, formal acceptance and publication pending.**

Start at the [submission index](submission/README.md). It maps all 22 items to their files. Open the [paper](submission/Report.pdf), [diagram appendix](submission/Diagrams.pdf), [presentation](submission/Defense.pdf), [demonstration and viva](submission/Defense.md), [manual](submission/Manual.md), [API reference](submission/API.md) and [developer guide](submission/Developer.md). Use the [Windows guide](../WINDOWS.md) and [M16 ZIP](../dist/ConflictLab-M16.zip) with its [SHA-256 receipt](../dist/ConflictLab-M16.zip.sha256).

The submission is local. Keep the live PyCharm installation for existing projects. A clean extraction has no user workspaces. For a demonstration run scripts/Demo_Windows.bat and compare Broken import, Overlapping changes and Independent changes. Use the dedicated launcher to restrict the session. In a running development browser, refresh the page after saving any unsent task text to see the new roadmap.

The independent result is an engineering package and controlled pilot. The 60 synthetic cases are AI-reviewed. Only eight archived responses from two tasks had behavioral evaluation. No further execution is authorized. Live integration writes remain disabled. No project commit, push, external submission or production restore occurred. The owner still needs to review institutional formatting, authorship and declarations, obtain human verification and decide on formal evaluation and release. Preserve historical acceptance caveats below.

---

## Historical checkpoints through M15

## M15 integration, reliability and packaging • 15 December 2026

**20/20 implementation tasks. 266 tasks through M15. Cumulative implementation weight 96%.** The Windows distribution and demonstration are ready for local review. Owner acceptance, independent human verification of M13 labels, formal evaluation, publication and release remain pending.

### Start here

- Extract the [Windows source ZIP](../dist/ConflictLab-M15.zip) to a new local folder. Compare its [SHA-256 receipt](../dist/ConflictLab-M15.zip.sha256). It includes the application, launcher scripts, Monaco assets and notices, and selected research evidence. It does not bundle Python, Git, Conda, models or a personal database.
- Use the [Windows guide](../WINDOWS.md). From the extracted root, run `scripts\Setup_Windows.bat --verify`. The existing conflictlab Python 3.12 environment was verified. Fresh network installation was not tested.
- For a presentation, double-click `scripts\Demo_Windows.bat`. In [Reports](http://127.0.0.1:8015/?demo=1#reports), generate the broken-import, overlapping and independent examples. Open Research Analytics and download evidence. The restricted launcher uses temporary storage. Stop with Ctrl+C.
- For ordinary development, run `scripts\Start_Windows.bat` or use `uvicorn backend.main:app --host 127.0.0.1 --port 8000` in PyCharm with the conflictlab interpreter. The [Reports screen](http://127.0.0.1:8000/#reports) also supports existing registered projects with both agents.

### Continue safely

The new `backend/storage_lock.py` and `backend/maintenance.py` coordinate startup and offline backups. Restore only into a new storage root. The guide includes the required receipt and startup commands. The application never restores a backup through HTTP. Inspect [architecture](DECISIONS.md), [test results](TEST_REPORT.md) and [M14 security restrictions](M14_SECURITY.md) before extending this work.

The M14 single-use authorization was consumed. No candidate execution, real project commits, pushes or live integration writes took place for M15. The existing model-generated responses remain research data only. The test Git activity stayed in disposable Windows Temp repositories. No production backup or restore was performed.

Next milestone is M16 documentation and final submission, pending. It should keep local implementation, human verification and owner release approval distinct.

---

## Earlier records through M14

## M14 research analytics and evaluation • 15 December 2026

**24/24 implementation tasks. 246 tasks through M14. Cumulative implementation weight 91%.** These are controlled pilot results with AI-reviewed labels. Human verification, formal evaluation, owner acceptance and release remain pending.

### Open the dashboard

Use the existing conflictlab Conda environment at the PyCharm project root and start or restart the single backend.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [Research Analytics](http://127.0.0.1:8000/#analytics). Choose **dependency**, expand differing decisions, inspect **Failures only**, then choose **Print tables** or **Download evidence**. Reviewing the archive requires no project selection, inference or Docker service.

### Resume safely

- [Research findings](../research/M14.md), [six-page report](../research/metrics/M14-pilot.pdf), [evidence ZIP](../research/results/m14-evidence.zip), [verification](TEST_REPORT.md) and [security log](M14_SECURITY.md).
- Git made 50/60 correct decisions and AST made 60/60 on synthetic cases. One repeated dependency pattern accounts for the entire difference.
- The one-time behavioral assessment tested eight archived responses from two tasks and two seeds. SLM-only passed all checks twice in four attempts. Assisted responses passed all checks zero times in four attempts. The task probes were added after inspecting the responses. These limited observations do not establish a general method ranking.
- **The special authorization is exhausted.** Do not rerun these responses or execute new model output without fresh specific approval. The application Docker runner and live Git integration are disabled. M13 frozen labels and archived inputs remain unchanged. The M13 acceptance supplement applies to a different case.
- See `backend/benchmark/`, `backend/api/analytics.py`, `backend/main.py`, the analytics script and stylesheet, index and roadmap. The separate resource sampler lives under `research/experiments/`. Recompute offline with `python -B -m backend.benchmark.reports --output research/results/recomputed-m14.zip` using an unused filename.
- Next is M15 integration, reliability and packaging, pending approval. No project commit, push or deployment.

---

## Earlier records through M13

## M13 benchmark and experiment framework • 15 December 2026

**21/21 implementation tasks. 222 through M13. Cumulative implementation weight 85%.** The controlled pilot is complete. The 60 labels are AI-reviewed, with human verification and sign-off pending. Formal evaluation, owner acceptance and release remain open.

### Open the feature

In PyCharm, use the existing conflictlab environment at the project root. Restart the single backend if it is serving earlier code.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open [Experiment Lab](http://127.0.0.1:8000/#experiments), choose the dependency group, run two repetitions and download JSON. Inspect the C09 import finding and the clean textual merge. For paired inference pick one case and use the local Ollama option. No project is required.

### Resume safely

- Start with the [operator guide and observed results](../research/README.md), [blind review record](../research/ground_truth/README.md) and [test report](TEST_REPORT.md). Verify with `python -B -m research.experiments.verify` from the project root.
- The frozen v1 record contains 50 conflicts and 10 compatible pairs. Preserve the original, review and freeze. Collect human judgments separately. No human sign-off is implied by perfect agreement.
- The original v1 tests missed one incomplete solution. The [supplement](../research/benchmarks/acceptance_extra.json) closes this gap in the fixed control suite. Incorporate it in a versioned profile before future behavioral scoring. Neither pilot executed generated packages.
- See `backend/benchmark/`, `backend/api/benchmark.py`, `backend/slm/client.py`, `backend/main.py`, the benchmark and experiments scripts, roadmap, index and benchmark stylesheet. All experiment data and scripts live under `research/`. The runner reads frozen package snapshots, with no production database or registered workspace requirement.
- M12 preview-only integration and the disabled application Docker runner remain unchanged. Test Git commits stayed in disposable Windows Temp repositories. No ConflictLab commit, push or deployment.
- Next milestone is M14 research analytics and evaluation, pending. Keep formal claims, independent human approval and any runtime activation separate.

---

## Earlier records through M12

## M12 merge and rollback completed on 15 December 2026

**12/12 implementation tasks. 201 tasks through M12, 78% roadmap
weight.** The owner selected one separate managed integration repository
per project. Live Git writes and general Docker execution remain disabled.
All integration commits were created in disposable Windows Temp test
repositories. No project commit, push, release or database change was made.

### Use the preview

In the existing conflictlab Conda environment, restart the single Uvicorn
backend from the project root if it is still serving the previous code.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

1. Refresh [the dashboard](http://127.0.0.1:8000/) and select an
   imported project with both agent workspaces.
2. For independent edits, open [Merge Manager](http://127.0.0.1:8000/#merge).
   Optionally enter task criteria. Choose **Preview combination**.
3. For conflicts, approve the candidate for validation in Resolution
   Studio. In Validation Center, run static checks and choose **Open
   Merge Manager**. Review the candidate ID and retained criteria, then
   choose **Preview combination**. If static checks fail, revise the
   candidate first. A runtime block is expected on the live dashboard.
4. Inspect the baseline ID, changed paths, final file count and diffs.
   The regular dashboard has no active merge, rejection, export or
   rollback controls. A test fixture exercised those actions with
   real Docker and Git. See [the recorded demonstration](m12/README.md).

### Code and next milestone

- `backend/merge_engine/planning.py` verifies the source versions and
  combines files. `service.py` controls the destination and revalidation.
  `journal.py` manages Git history, recovery and ZIP export.
- `backend/api/merge.py` defines the routes registered in
  `backend/main.py`. `backend/validator/service.py` shares the M11
  validation policy with the final combination.
- `frontend/index.html` loads `frontend/scripts/merge.js` and
  `frontend/styles/merge.css`. Validation handoff and milestone status
  are in `frontend/scripts/validation.js` and `frontend/scripts/roadmap.js`.
- See [verification](TEST_REPORT.md) and [operating limits](DECISIONS.md).
  Both supplied master references list the same twelve requirements.
  M13 benchmark and experiment framework is next. No standing approval
  exists for live integration, arbitrary code execution or publication.

---

## Earlier records through M11

## M11 automated validation completed on 15 December 2026

**18/18 implementation tasks. 189 tasks through M11, 73% cumulative
roadmap weight.** The owner approved one tightly constrained experiment.
It has finished. The application runner is still disabled, and the
standard dashboard offers static validation. No standing authorization
for other generated code or repeated demonstrations is implied.

### Demonstrate the result

Open [the experiment guide](m11/README.md) and the
[recorded evidence](m11/controlled.json). Local qwen2.5-coder:3b produced
independent edits 12 and 27. The resolver was told the target was 27
and proposed it on its first attempt. Each version was checked in its
own restricted Docker container. The original, Agent B and candidate
passed the unchanged test. Agent A reproduced the regression. No
candidate was merged. The evidence describes a controlled example,
not an independent accuracy measurement.

The dashboard milestone table reflects 18/18 and 73%. Refresh the
existing dashboard and open Project Roadmap. In Validation Center,
ordinary approvals still lead to static checks with runtime blocked.
The recorded report is evidence, not an M10 review to upload.

### Engineering handoff

- M11.11 used the existing Docker transport in a short-lived test
  process, with an additional one-batch allowlist on the complete
  snapshots and exact outgoing bytes. No persistent execution switch
  or new service was added.
- The closing changes update `frontend/scripts/roadmap.js`, the asset
  version in `frontend/index.html`, the Edge regression in
  `tests/integration/validation_browser.cjs` and the documentation.
  See the [test report](TEST_REPORT.md) for verification boundaries.
- M12 merge and rollback is next and has not started. Before widening
  runtime access, obtain separate authorization and address consent,
  request authentication and the trustworthiness of guest output.
  A historical report cannot authorize a future merge.

---

## Earlier M11 verification records

## M11 real Docker verification on 15 December 2026

The local Linux engine and validation image were verified with fixed
fixtures. **17 of 18 tasks are implemented.** M11.11 still has a pending
generated-code execution check. The normal application has
`ENABLED = False` and an empty `IMAGE_ID`. The private test harness
temporarily enables the Docker path only in its own process. No model
output was executed. No M12 work, merge, project commit, push, database
change or release was performed.

### Show a working example

Open [the comparison guide](m11/README.md) and the two real API reports
for [value 27](m11/passed.json) and [value 12](m11/failed.json).
The fixed task admits 1 and 27. The second proposal repeated Agent A's
regression. Both proposals passed static analysis. No source file was
changed by validation.

In the regular dashboard, follow the M11 review steps below. In **Task
criteria** you can now add a line such as `pytest test_sample.py::test_value`
using a listed baseline test ID. Static reports show **not run** for
this check. The full runtime flow was tested through Edge on an isolated
loopback fixture with an exact file allowlist.

### Files and continuation

- `backend/validator/service.py` handles named tests, compares their
  outcomes and captures fresh inputs after runtime testing.
- `frontend/scripts/validation.js`, `frontend/scripts/roadmap.js` and
  `frontend/index.html` explain the new criteria and current status.
- `tests/integration/test_validation_docker.py` adds opt-in Docker checks.
  `tests/unit/test_validation.py`, `tests/integration/test_validation_api.py`
  and `tests/integration/validation_browser.cjs` cover the policy and UI.
- [Docker setup](DOCKER_SETUP.md) records the reviewed local image and
  reproducible checks. [Test report](TEST_REPORT.md) separates fixed
  executable fixtures from live model inference.

Next, obtain explicit authorization before testing even an allowlisted
model-produced assignment. A restricted experiment would not grant
permission for general execution. Keep the regular runner disabled
until separately approved. Review request authentication, confirmation
and evidence integrity before any wider use.

---

## Earlier M11 static checkpoint

## M11 Validation Center, 15 December 2026

**Partial checkpoint.** The owner authorized preparing a disabled Docker
runner and asked for [Windows installation steps](DOCKER_SETUP.md).
Docker Desktop and WSL were absent. No installation, system configuration
change, image build or generated-code execution took place. Installing
Docker does not activate execution. M12 has not started.

### Review a proposal

1. In PyCharm, use the conflictlab environment in the ConflictLab root.
   Restart the existing single backend if needed.

   ```powershell
   uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```

2. Refresh [the dashboard](http://127.0.0.1:8000/) and select a project
   with a conflict. In Resolution Studio, prepare and review a candidate.
   Choose **Approve for validation** and **Open Validation Center**.
   An earlier approved review JSON can also be loaded directly in
   [Validation Center](http://127.0.0.1:8000/#validation) for the same
   project. Check the proposed replacements before proceeding.
3. Optionally enter task checks, one per line. For example, use
   `sample.py::value == 27` for a literal assignment or
   `sample.py::Widget.render` for a method. Choose **Run static checks**.
4. Review all four versions. Test names are discovery hints. A clean
   candidate still shows **Validation blocked** while runtime evidence is
   missing. A failing criterion shows **Validation failed**. Choose
   **Export validation report** before leaving. Reports can contain
   private names, criteria or output, so keep them local.
5. Choose **Use feedback in Resolution Studio** on a failed candidate,
   inspect the text and prepare a fresh preview. The handoff does not
   initiate generation. Changing a workspace invalidates the old review.

### Implementation map

- `backend/resolver/resolution.py` exposes the same verified capture to
  `backend/validator/capture.py`. Static analysis, reporting and the
  disabled Docker transport are in `backend/validator/static_checks.py`,
  `service.py` and `docker_runner.py`. The new `backend/api/validation.py`
  route is registered in `backend/main.py`.
- `validation_image/` holds the Dockerfile, restricted build context
  and guest pytest entry point. Keep the entry point inside its image.
- `frontend/index.html` loads `frontend/scripts/validation.js` and
  `frontend/styles/validation.css`. Studio handoff and roadmap status
  live in `frontend/scripts/resolution.js` and `frontend/scripts/roadmap.js`.
- See [test evidence](TEST_REPORT.md), [limits](DECISIONS.md) and the
  [M11 task table](ROADMAP.md). The two supplied master PDFs agree on
  the 18 M11 tasks and the isolation requirement.

After the owner prepares Docker, verify the local engine and obtain
authorization for live isolation testing. Keep generated code blocked
until that boundary has been verified and approved. No project commit,
push, release or database migration was performed.

---

## Earlier records through M10

## M10 Resolution Studio, 15 December 2026

ConflictLab can propose changes for a batch of Python conflicts and
record a review. Candidates remain separate from the original and both
agent workspaces. M11 automated validation and M12 merge are pending.

### Try the review in PyCharm

Open the ConflictLab project with the existing conflictlab Conda
interpreter. Start a single backend from the project root, restarting
your previous process first if it is still serving the old code.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

1. Refresh [the dashboard](http://127.0.0.1:8000/). Select a project
   where both agents have applied competing edits. For an example, follow
   the [Phase I demo](phase_one/README.md). Conflict Center shows the
   findings and offers the optional M09 assessment.
2. Open [Resolution Studio](http://127.0.0.1:8000/#resolution). If you
   already have a test failure, enter a short description without secrets.
   Choose **Prepare preview**. Review the original, both edits, affected
   paths and the prompt. Changed feedback or files require a new preview.
3. With local Ollama available, choose **Generate candidate** or
   **Request two alternatives**. A batch may produce fewer distinct
   candidates. For manual work, open **Manual resolution**, enter
   replacement code and a rationale, then choose **Stage manual candidate**.
4. Check each file and diff. Model explanations can be wrong. **Edit
   manually** starts from a proposal. **Reject candidate** or **Approve
   for validation** records a decision without executing or merging code.
5. **Export review** saves the batch as JSON. Export before refreshing
   or closing the tab. The tab holds the five latest batches across
   projects and lists downloads for the active project. Exports may
   contain private source, objectives and feedback. Keep them local.

### Code and evidence

- `backend/resolver/patches.py` aligns changes, checks patches and stages
  temporary files. `backend/resolver/resolution.py` prepares the prompt and
  handles model attempts. `backend/api/resolution.py` exposes the four
  operations, registered in `backend/main.py`.
- `backend/change_detector/structural_service.py` optionally retains
  formatting-only text. `backend/slm/client.py` supports a response schema
  and a per-call retry limit.
- `frontend/index.html` loads `frontend/scripts/resolution.js` and
  `frontend/styles/resolution.css`. `frontend/scripts/roadmap.js` lists M10.
- See [test evidence](TEST_REPORT.md) and [design limits](DECISIONS.md).
  Both supplied master references covered M10. No separate M10 execution
  prompt was found in the supplied material.

The next decision is the M11 validation boundary. Obtain authorization
before executing any generated code, committing or publishing. The
project has no new persistent review table. Test commits remain limited
to disposable Windows Temp repositories.

---

## Earlier records through M09

## M09 conflict context and reasoning, 15 December 2026

The owner asked to continue from the M08 checkpoint. Work proceeded
through M09 only, using the 12 requirements in the master roadmap and
master context. No separate M09 prompt was located among the supplied
materials. No GitHub release, project commit, push or M10 work was done.

### Review a conflict in PyCharm and the dashboard

Use the same conflictlab Conda environment in the project root. Restart
the existing single backend when convenient with the command below.

```powershell
uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Refresh the dashboard once to load the new scripts. Select an imported
project with independent changes in both workspaces. For a reproducible
example see the [Phase I demonstration](phase_one/README.md). Use the
live project in the dashboard. Archived reports cannot be submitted as
requests.

1. Open Conflict Center, choose Detect conflicts and select a finding.
2. Choose Preview context. Check the objectives, code, relevant baseline
   tests, dependency details, omissions and exact local prompt. Missing
   objectives mean no matching applied task was identified.
3. Export request if needed. Only Run local assessment sends the prompt
   to Ollama. The server reconstructs the evidence and verifies the hash
   before sending. After edits, detect again and preview the new finding.
4. Review Summary, Risk and Suggested check. Treat these as model advice.
   No tests, generated source or merges run as part of this action.
5. Choose Export full trace to keep the input, output and metadata.
   Recent assessments retains the latest ten returned runs in the current
   tab across projects, filtered by project. Navigating within the app
   preserves them. Reloading or closing the tab clears them. Files may
   contain private code and instructions. Store them locally.

### Code map and next decision

- backend/resolver/context.py handles excerpts, budgeting and output
  validation. capture.py verifies the selected evidence and reads task
  provenance and tests. runtime.py runs the local model under the shared
  generation lock and returns the trace.
- backend/api/conflicts.py supplies the snapshot header. The reasoning
  routes in backend/api/reasoning.py register in backend/main.py.
- frontend/index.html loads scripts/reasoning.js and styles/reasoning.css.
  scripts/conflicts.js connects the selection and scripts/roadmap.js
  reflects the M09 tasks. See TEST_REPORT.md for the exact test scope.

The review system rejected a persistent schema initializer. The implemented
recording path uses no new table or server-side history. Obtain separate
approval before introducing database persistence. Do not implement M10,
publish a release, commit the real project or execute generated code
without authorization. Temporary test commits remain limited to disposable
Windows Temp repositories.

---

## Earlier records through M08

## M08 Conflict Center, 15 December 2026

The owner authorized starting M08 after the M07 review. Both supplied
master documents list 21 tasks and 12 categories. No separate M08
execution prompt was located among the supplied materials. This entry
supersedes the preceding pause. Formal acceptance remains with the owner.

[Review the Phase I demonstration and exports](phase_one/README.md).
The guide includes a real two-agent local model run on a disposable
project, screenshots, diagrams, setup guidance, a walkthrough and viva
questions. No GitHub release, project commit or push was made.

### Review workflow

After a backend restart and dashboard refresh, select a project with
both agents provisioned. Open Conflict Center and choose Detect conflicts.
Check for an incomplete result before reviewing any counts. Select a
severity, category or search term and inspect both sides. Export JSON
retains all findings. Compare hashes with the M07 download only when the
baseline and both captured file hashes match. Rerun after edits.

### Code map

- backend/conflict_detector/dependencies.py extracts static references
  and import bindings from changed Python files.
- backend/conflict_detector/engine.py evaluates C01–C12 on M07 records.
  backend/api/conflicts.py exposes GET /api/conflicts/project/{project_id}
  and backend/main.py registers the router.
- frontend/index.html loads scripts/conflicts.js and styles/conflicts.css.
  scripts/roadmap.js includes M08. No database migration or new package.
- tests/unit/test_conflicts.py, tests/integration/test_conflicts_api.py
  and tests/integration/conflict_browser.cjs contain the rule, repository,
  Edge and live tests. See TEST_REPORT.md.

### Next decision

Review the local evidence, approve any release separately, then confirm
the M09 scope before work on context and reasoning. Preserve source
privacy, workspace isolation, confirmation gates and the existing recovery
safeguards. No M09 code, merge or automatic repair was started. Use a
single backend process. Approval for commits covers temporary Windows
test repositories only. Do not execute generated code.

---

## Earlier records through M07

## M07 structural change detection, 15 December 2026

The owner authorized starting M07 after the M06 review. This entry
supersedes the preceding pause. Both supplied master PDFs specify 19 tasks.
No standalone M07 prompt was located in the supplied files. See the
current TEST_REPORT.md for verification evidence and limitations.

### Review the feature

Use the existing conflictlab Conda environment and the actual PyCharm
project. Restart a running backend when appropriate and reload the
dashboard. Select an imported project with two provisioned agents. Open
Structural Changes and choose Compare both agents. The existing file scan,
textual diff, commit and reset controls remain separate. The structural
scan does not require an agent commit.

Review any partial-report warnings before interpreting the counts. Search
by file, definition or scope, filter by agent, structure or change, and
select a row for the mapped source. Identical edits display one record
per agent. A function and its signature can have separate records.
Run the comparison again after edits. Export report saves all records
including filtered-out ones. Full source fields are omitted from the JSON
download. Names, expressions and relative paths can still be private.

### Implementation map

- backend/change_detector/structural.py compares M06 trees and pairs
  identical records. structural_service.py captures both workspaces.
  workspace_scanner.py accepts an optional file filter.
  backend/api/changes.py exposes the read-only report.
- frontend/index.html loads scripts/structural.js and styles/structural.css.
  scripts/changes.js embeds the panel. scripts/ui.js accepts an optional
  timeout. scripts/roadmap.js displays the 19 tasks.
- tests/unit/test_structural.py covers tree comparisons. See
  tests/integration/test_structural_api.py and structural_browser.cjs
  for the API and Edge fixtures.

### Next handover

M07 has implementation and scoped verification evidence for 19/19 tasks.
M08 conflict detection has not started. Confirm owner acceptance and
authorization for M08 before proceeding. Check the master roadmap and
obtain a specific prompt if available. Use complete reports as inputs.
An identical detail or candidate rename alone is insufficient evidence of
compatibility or conflict. Retain the M05 recovery and workspace safeguards.
Changes remain uncommitted. Git commit authorization covers disposable
Windows Temp test repositories only. Never execute generated source.

---

## Earlier records through M06

## M06 Python AST analysis, 15 December 2026

The owner asked to get started after the M05 review. That direction was
interpreted as permission to begin M06. No separate formal sign-off is
inferred. The master roadmap and execution prompt supplied the 20 tasks.
No separate M06 execution prompt was located in the supplied materials.

### Review the explorer

Use the existing conflictlab Conda environment and the PyCharm project.
Restart an already running backend during an appropriate maintenance window
and refresh the dashboard. The existing single-process constraint applies.
Select an imported project, then open AST Explorer. Choose Original or an
already provisioned agent workspace. Choose a Python file, expand its tree
and jump to a function or class. Source highlighting covers the selected
lines. The detail pane gives exact locations for nodes with spans.
Refresh the index after changes. Export index downloads summaries. Export
AST JSON includes the selected source. Treat both as private project data.

### Code and next checkpoint

- backend/ast_engine/analysis.py handles parsing and fingerprints.
  backend/ast_engine/workspace.py handles indexing and bounded reads.
  backend/api/ast_analysis.py registers through backend/main.py.
- frontend/index.html loads scripts/ast.js and styles/ast.css.
  scripts/roadmap.js now displays M05 and M06.
- tests/unit/test_ast_analysis.py and tests/integration/test_ast_api.py
  cover the engine and routes. ast_browser.cjs drives Edge. browser_runner.py
  shares the disposable server with test_agent_browser.py.
- M06 has implementation evidence for 20/20 tasks. See TEST_REPORT.md and
  DECISIONS.md for scope and limits. Earlier records remain historical.
  M07 has not started. Confirm milestone acceptance and the next scope
  before structural comparison work. Obtain its specific prompt if available.

Git changes remain uncommitted. Do not run generated code. Use only
disposable Windows Temp repositories for test commits. Preserve M05
authorization, isolation, baseline and manual recovery safeguards.

---

## Earlier records through M05

## M05 implementation complete, 15 December 2026

All 20 M05 tasks have implementation and scoped verification evidence. The
cumulative implementation weight is 26%. Owner sign-off is pending. M06
has not started. This entry supersedes the earlier review checkpoints.

### Running and reviewing the work

Use the conflictlab Conda environment from C:\Users\syedt\PycharmProjects\ConflictLab.
Restart any existing backend to load the changed modules and refresh the
dashboard. Use one Uvicorn process with reload disabled. For two agent
workers, set CONFLICTLAB_CONCURRENT_AGENTS=true for that process before
startup. Local inference remains serialized. The default is one worker.

1. For a repeatable demonstration, open AI Agents, expand Controlled
   scenarios and choose one of the five cases. Run it twice and compare the
   SHA-256 values. Download JSON to retain the evidence. The runner uses
   only synthetic files in temporary folders and never calls Ollama.
2. For live work, choose an authorized project and provision both agent
   workspaces from its verified baseline. Assign tasks, review selected
   sources, prompts, generated files and deletions, then confirm each
   proposal separately. Application does not execute code or create commits.
3. If a response is lost, refresh the stored task result before retrying.
   A past application record does not guarantee unchanged current files.
   For interrupted work, preserve the application row, backup and manifest.
   Stop mutations, inspect logs, Git HEAD and stored history, and seek an
   approved recovery plan. Never delete evidence to bypass the guard.

TEST_REPORT.md records 67 passing M05 cases, ten additional regression
modules and fixture hashes. ROADMAP.md maps task IDs to evidence.
Implementation changes are uncommitted. Authorization for Git commits
covers disposable Windows Temp test repositories only.

### Continuation prompt for use after owner approval

> Continue ConflictLab in the existing PyCharm project. Confirm explicit
> M05 acceptance and authorization for M06 first. Read the latest entries
> in all five docs, the master roadmap and the M06 execution prompt.
> Inspect current source and preserve independent agent histories, baseline
> content, stored results, local-only inference and the recovery safeguards.
> Begin M06 with read-only inspection of the AST analysis requirements.
> Never execute generated code. Keep validation in disposable workspaces
> and distinguish fixtures from live evidence. Do not commit, push, reset
> registered data or change system settings without explicit authorization.

---

## Archived checkpoints

The following records are historical. The entry above is current.

## Current handover for M05 review, 15 December 2026

This section supersedes earlier instructions to restart from 5.12P.3.
Configured storage validation, scoped reset integration and confirmed file
application are implemented. The latest evidence covers both API and Edge
runs with isolated temporary Git repositories, SQLite and real local
Ollama. See TEST_REPORT.md for opt-in test commands and limitations.

Use the existing conflictlab Conda environment. Restart any already-running
backend before using these changes. Keep automatic reload off and use one
Uvicorn process. For optional two-worker scheduling set the process variable
CONFLICTLAB_CONCURRENT_AGENTS=true before startup. One worker is the default.
Local inference remains serialized. Never run generated Python.

On AI Agents, select a project with existing agent workspaces, assign a task
and inspect the stored proposal, model inputs, metrics and file contents.
Generation alone does not apply edits. Use the approval checkbox and Apply
changes only for authorized changes. Application creates no Git commit.
After an uncertain response, refresh the same task and inspect its application
status before taking further action. An applied status describes a past event.
Later edits or a reset may change the files again.

If recovery evidence remains, stop mutations. Inspect agent_edit_applications,
the retained directories under the configured agent roots, matching Git HEAD,
database history and local logs. Preserve evidence. Do not blindly retry,
delete backups, reset the database or change Git history. Manual recovery
requires an approved plan. Keep all experiments isolated from registered data.

Next review the M05.18-20 acceptance scope in ROADMAP.md and the outstanding
items in TEST_REPORT.md with the owner. No M06 work or milestone credit
until explicit approval. Authorizations for test commits cover disposable
Windows Temp repositories only. All implementation changes are uncommitted.

## Earlier M05 snapshots in reverse order

## Confirmed file application API (15 December 2026)

POST /api/agents/tasks/{task_id}/apply accepts workspace_id, agent_name
and strict boolean confirmed. Inspect GET /api/agents/tasks/{task_id}/result
with workspace_id and agent_name to recover the durable application outcome.
Only a completed stored proposal is eligible. No automatic execution or
commit. Preserve retained evidence and investigate recovery_required locally.

## Reset integration verified on 15 December 2026

5.12P.4 and the follow-on nested reset integration passed isolated tests.
Next address uncertain transaction outcomes and file application safety.
Keep all application tests isolated from the registered workspaces and DB.
The notes below are dated snapshots, newest first.

## Resume M05 from 5.12P.3 (15 December 2026)

Use the conflictlab Conda environment in C:\Users\syedt\PycharmProjects\ConflictLab.
The dated M05 entries supersede older next-step and model notes. Keep all
M03/M04 data and unresolved acceptance items. The current model default is
qwen2.5-coder:3b. Keep inference local and serialized.

The user accepted 5.12P.3, scoped reset runtime verification (23/23).
Next is 5.12P.4, configured storage validation. In backend/agents compare
recovery_guard.py with recovery_discovery.py. Check membership in the
configured agent parent, directory replacement and Windows junctions.
Then integrate the scope in backend/services/workspace_reset_service.py
under COMMIT_LOCK. Both commit_manager.py and agent_commit_service.py
repeat the guard. The active reset backup currently blocks its own nested
commit. Verify with disposable Git repositories and isolated SQLite.

Keep existing workspaces, originals, production DB and project Git history
untouched. Test commits are authorized only in disposable Windows Temp
repositories. Never execute generated code. See ROADMAP.md for the remaining
acceptance work and TEST_REPORT.md for the limits of the recorded checks.

## Historical record through M04

Date: 14 December 2026

## Project

AST-Based Conflict Detection and SLM-Assisted Resolution
in Multi-Agent Software Development.

## Current implementation

M01, M02 and M03 implemented.
Weighted implementation progress: 13%.
M03 final regression: 17/17 suites passed.

Read PROGRESS.md, ROADMAP.md, DECISIONS.md and TEST_REPORT.md
before implementing another milestone.

## Environment

- Windows 11
- PyCharm
- Conda environment: conflictlab
- Python 3.12
- FastAPI, SQLite, HTML, CSS, JavaScript
- Monaco Editor
- Git
- Ollama
- Qwen2.5-Coder 1.5B configured
- AMD Ryzen 7 7735HS
- 16 GB RAM
- NVIDIA RTX 4050 Laptop GPU, 6 GB VRAM

## Running the application

Terminal 1:
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

Terminal 2:
Development commands, implementation and tests.

Dashboard: http://127.0.0.1:8000
API documentation: http://127.0.0.1:8000/docs

Do not use automatic reload.

## Important source locations

- backend/api/repositories.py
- backend/api/workspaces.py
- backend/api/file_explorer.py
- backend/api/changes.py
- backend/api/commits.py
- backend/services/
- backend/change_detector/
- frontend/scripts/projects.js
- frontend/scripts/editor.js
- frontend/scripts/changes.js
- frontend/scripts/roadmap.js

## Existing data

Seven repositories and four agent workspaces.
Do not delete, overwrite or reset existing research data
without explicit authorization.

## Development rules

- Inspect actual source before changing existing code.
- Preserve all previously implemented functionality.
- Work on one milestone per context window.
- Batch related implementation and testing.
- Minimize unnecessary backend restarts.
- Never fabricate successful tests.
- Use copy-paste-ready PowerShell commands.
- Update persistent documentation after each milestone.
- Do not commit or publish without authorization.

## Next milestone

Follow M04 exactly as defined in the master development plan.
Do not invent or reorder its tasks.

Review outstanding M03 acceptance evidence before formal sign-off.

## M04 Completion Record

LATEST PROJECT STATE - supersedes earlier progress and model settings.

Current milestone: M04 implemented; targeted acceptance passed.
Weighted implementation: 18%.
Next milestone: M05 - Multi-agent Framework.
Next cumulative target: 26%.

Environment:
- Windows 11
- Python 3.12.16
- Conda environment: conflictlab
- PyCharm
- FastAPI and SQLite
- NVIDIA RTX 4050 Laptop GPU, 6 GB VRAM
- Ollama 0.40.22
- Qwen2.5-Coder 3B

New modules:
- backend/slm/client.py
- backend/slm/prompts.py
- backend/slm/response_parser.py
- backend/slm/service.py
- backend/api/slm.py

New endpoints:
- GET /api/slm/models
- GET /api/slm/health
- POST /api/slm/generate

Frontend:
- Settings Local AI Playground.
- Model selection and inference controls.
- Generated Python, explanation and metrics.
- M04 roadmap tracking.

Testing:
- 29/29 M04 acceptance checks passed.
- 149/149 targeted repository regression checks passed.
- Final SQLite integrity check passed.
- Seven original repository baselines verified.

Preservation requirements:
- Preserve all existing projects and experiments.
- Preserve seven repositories and seven baselines.
- Preserve four existing agent workspaces.
- Preserve five existing agent commits.
- Do not execute untrusted generated code.
- Do not commit or publish without authorization.
- Carry forward every outstanding limitation.
- Follow the authoritative master roadmap.
