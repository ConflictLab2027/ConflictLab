# Conflict Lab - Test Report

## M16 documentation and final submission | 16 December 2026

**22/22 local deliverables. 288 implementation items through M16. Weighted implementation 100%. Human verification, formal acceptance and publication pending.**

**11 distinct targeted pytest cases passed, zero failures and zero skips.** The 7 delivery and analytics cases passed in 41.91 seconds, the 3 submission cases in 1.11 seconds and the Windows packaging test in 21.43 seconds. The 3 submission tests passed again from an extracted copy in 1.06 seconds. The repeat is excluded from the count. The full historical M15 suite was not rerun. A Starlette TestClient warning about httpx remains.

- Edge used isolated application storage and a loopback server. It found the M16 heading, 288/288 implementation count and 276 editable rows, exercised report downloads and checked demo navigation and analytics. Other workflow tests covered controlled agent edits, recovery, backups, invalid inputs, model failure and health sampling. Git test commits stayed in Windows Temp.
- Checked both changed front-end scripts with Node and compiled 164 packaged Python sources in memory. Compared the 71 operations over 63 paths to the FastAPI schema. Checked the 22-item traceability table and local submission links. Rendered the report, defense slides and diagrams for visual review. Checked report references against Git merge-file documentation, Python 3.12 ast documentation, scikit-learn's kappa definition and the Qwen2.5-Coder technical report.
- The offline M13 audit verified the original detection and paired artifacts. M14 archive recomputation matched the saved evidence ZIP byte for byte. Recounted decisions and outcomes from CSV. No inference, Docker assessment, model code execution or human label verification occurred during M16.
- The Windows distribution passed setup verification with the existing environment, standard and restricted launcher smoke checks and rejection of a modified file. Verified 357 payload hashes plus the manifest. A clean extraction rebuilt the same 4,084,007 bytes. SHA-256 `fb7b1000b0fe219031c809e19c1dc38472efbc2fde5b9c82e5cffea2264fc054`. Fresh network installation and a different PC remain untested.

---

## Historical checkpoints through M15

## M15 verification • 15 December 2026

**258 pytest cases collected. The final results across five disjoint groups were 239 passed, 19 skipped and zero failures.** These are grouped results, not one invocation. The original groups began before the last startup and launcher changes. The M15 workflow and package tests were checked separately against those changes. A Starlette TestClient httpx deprecation warning remains.

| Group | Passed | Skipped | Seconds |
|---|---:|---:|---:|
| Unit, agent, application and AST | 191 | 3 | 267.79 |
| Benchmark, conflict, merge, reasoning and reset | 20 | 9 | 462.45 |
| Analytics, resolution, scenarios, structural and validation | 22 | 7 | 381.10 |
| M15 delivery workflows | 5 | 0 | 47.20 |
| M15 Windows package | 1 | 0 | 36.88 |

Seven live inference checks and twelve Docker-dependent checks were intentionally skipped. The original three groups ran concurrently. Their elapsed times are not additive. Unit and integration checks used the existing conflictlab Conda environment, disabled plugin autoload and no pytest cache. Edge and private Windows Temp Git tests were enabled. The distribution test requires the opt-in setting `CONFLICTLAB_PACKAGE_TEST=1`.

### What was verified

- **Static and artifact checks.** Compiled 162 Python files in memory. Node checked six JS/CJS scripts. Verified local script and stylesheet references, counts for editable roadmap rows, disabled integration and Docker switches, all 289 ZIP member hashes and the external receipt. A fresh offline M14 evidence rebuild matched the saved ZIP exactly.
- **Application workflow.** In private storage, created a project, imported a one-file Python repository while excluding a dummy environment file, created an experiment and provisioned both agents. Applied two controlled fixture proposals through the real application endpoint. The resulting conflict report and digest were checked, the input bytes and baseline stayed intact, and no model code ran.
- **Recovery.** Tested two interrupted tasks with a cancellation request on one. Restarted the lifespan on the same database, observed failed and cancelled states, and checked the original report and experiment. Verified that a running server or unfinished task blocked offline backup. Snapshotted a stopped system, created a separate restore, reopened its database, checked both rebased agent paths, baseline integrity and the same conflict report. Wrong receipts, altered backup files and an occupied destination were refused. No production state was used.
- **Failure handling.** Rejected invalid local inputs, a traversing ZIP entry, hard-linked inputs and an unsupported Git URL. A local closed socket gave a disconnected model status and HTTP 503. A local stalled socket hit the configured client timeout without model inference. Five immediate mocked health samples used one hardware probe, with a fresh sample after expiry.
- **Browser.** Headless Edge opened a private application, selected a registered project, downloaded and parsed JSON and verified its digest field. It checked the demonstration navigation, the C09 dependency finding, compatible results, stale-download clearing and transition to Analytics. Separate API checks compared all three examples twice.
- **Windows extraction.** Two in-memory builds matched. Extracted to a new Windows Temp path with spaces, checked dependencies with the packaged Setup batch, launched standard and restricted smoke modes on ephemeral loopback ports, verified demo refusal of project reads and writes, and checked cleanup. A modified private copy failed manifest verification. The final ZIP matched the tested bytes, 3,790,094 bytes and 290 entries including the manifest.

### Defects found and corrected

1. The first demo shutdown retained the rotating log on Windows. A generic logging shutdown still left the handle open. Temporary modes now use a console handler. Removed only the two inspected failed-run residues. Subsequent smoke tests exited cleanly.
2. A fresh installation initially rejected Agent A's first application with HTTP 409 because recovery discovery expected both storage roots. Startup now prepares unregistered roots. The full workflow and restore passed after correction.
3. The first package verification failed to activate the existing environment in the temporary extraction. Both launchers now locate the existing interpreter directly in known Conda installations or the active conflictlab environment, with an activation fallback. The final extracted-copy check passed.

The [software ZIP](../dist/ConflictLab-M15.zip) SHA-256 is `3face9c5b6cda84beaaf3df21ddf9219b6d66109ca96181118a0e509b399d803`. No fresh network install, separate Windows machine, real-user restore, live service deployment, signing, release or human research approval was tested or claimed.

---

## Earlier records through M14

## M14 verification • 15 December 2026

**252 tests collected, 233 passed, 19 opt-in skips, zero failures.** The original broad run lost its terminal before the final totals could be retrieved. The replacement run used three disjoint test groups with the existing conflictlab environment, private Windows Temp Git tests and Edge enabled. Live inference and Docker tests were switched off. The separate final M14 selection below overlaps these groups. The existing Starlette TestClient httpx deprecation warning remains.

| Disjoint group | Passed | Skipped | Elapsed |
|---|---:|---:|---:|
| Unit, agent, application and AST | 191 | 3 | 149.05 s |
| Benchmark, conflict, merge, reasoning and reset | 20 | 9 | 271.19 s |
| Analytics, resolution, scenarios, structural and validation | 22 | 7 | 223.53 s |

The 19 skips comprise 12 Docker-dependent checks and seven live model checks. The groups ran concurrently. Their durations are not additive.

| Verification | Observed result |
|---|---|
| Final M14 selection | 10/10 passed in 16.30 seconds, no failures or skips |
| Unit and offline | Confusion counts, unknowns, zero denominators, Wilson bounds, variability, evidence integrity, missing data, duplicate trials, policy drift, response hashes, CSV and ZIP checks, static CLI and no overwrite |
| Private API | Read-only routes, blocked mutations, download headers and digest mismatch handling for each pinned input |
| Actual Edge | Family filter, selected-family rates and differing decisions, failure and all-attempt views, ZIP download, printable tables and charts, narrower viewport |
| Static checks | 155 Python files compiled in memory and ten scripts syntax checked. Prior M11 digests and M12 rollback and ZIP manifest verified. M13 source run audit passed |
| Report | Reviewed all six rendered PDF pages. Checked SHA-256 manifest, SVG parsing, derived files and byte-identical ZIP rebuild |
| Resource replay | Separate 120 detection trials and four paired trials with eight real loopback calls. No generated replay code executed or mixed into the original results |
| One-time Docker evaluation | Eight archived attempts, 24 individual pytest checks, 10 passed and 14 failed. These are experiment outcomes, excluded from regression totals |
| Cleanup | Eight removals verified individually and checked again by ID. Application Docker and integration switches are disabled |

### Experimental outcomes

Of the eight archived responses that compiled, two SLM-only responses passed all checks. Six attempts failed at least one check. Four arithmetic attempts missed the required composition. Both assisted dependency responses lacked audit.report, raising AttributeError. No timeouts, infrastructure errors or observed security violations occurred. These were two deliberately chosen cases with four distinct packages. No resolution claim extends to untested families. Labels remain AI-reviewed with human verification pending.

The [research record](../research/M14.md), [security log](M14_SECURITY.md), [raw test evidence](../research/results/m14-behavior.json) and [PDF report](../research/metrics/M14-pilot.pdf) preserve the results. The ZIP SHA-256 is `42d50db54b0cf10122c52b9cee0f6c1391b75bc4c4715931116f3befabfddd23`. The special authorization is spent. Future regression checks validate archived evidence without executing model-generated code.

---

## Earlier records through M13

## M13 verification • 15 December 2026

**Combined regression 240/240 passed in 555.38 seconds, zero failures and zero skips.** The combined command used the conflictlab Conda environment, local inference, Edge, temporary Git and the pinned local Docker fixture settings described below.

```powershell
python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit tests/integration
```

The final M13 selection passed **12/12 in 27.79 seconds**, zero failures or skips, after adding the fixed controls and live browser inference test. Ten of these were already included in the combined selection. Final collection found 242 distinct cases. These are overlapping runs. The Starlette TestClient httpx deprecation warning remains.

| Scope | Observations |
|---|---|
| Static | 147 Python files compiled in memory. Eight JS/CJS syntax checks passed. Rechecked M11 report digests, M12 archive and rollback evidence, disabled application Docker and live integration switches. |
| Unit and mocked | Seven cases covered deterministic rebuild, blind schema, label agreement, adjudication, undefined kappa, tampering, Git error, malformed output, controlled mocked prompts and optional seed transport. |
| API | One private lab case exercised Git and structural comparisons, invalid IDs, duplicate inputs, forbidden source and output paths, strict typing, busy state and integrity failure with lock release. |
| Edge | Two private browser cases covered selection, gating, inspection, 20 detection rows, JSON downloads, and separately two real loopback model calls. The project form remained present. |
| Fixed Docker | Two outer cases verified 60 reference test IDs and 240 control package IDs. These inner checks are separate from the pytest totals. The fixture checks the image, isolation and cleanup. |
| Engineering pilot | [Detection](../research/results/m13-detection.json) contains 120 trials, 90 merge-file calls. [Paired run](../research/results/m13-paired.json) contains four trials, two merge-file calls and eight genuine Qwen outputs. The extra browser calls are outside the pilot. |
| Audit | Recomputed review statistics and SHA-256 values. Verified chronology, paired inputs, repeat consistency, recorded predictions, generation requests and static outcomes offline. |

### Interpretation

- [Blind AI review](../research/ground_truth/README.md) agreed on 60/60 cases. Human verification and sign-off are pending. The 60 repeated-template cases are not a representative accuracy sample.
- Git flagged 40 and AST flagged 50 unique pairs on each pass. The difference comprises ten provider renames with new consumers. The AST engine flagged them under C09. The SLM-only arm matched reference ASTs twice in four responses. The assisted arm had zero matches in four. All eight compiled. No generated code was executed.
- Original v1 acceptance tests passed all references but accepted one of 180 incomplete controls. The [supplement](../research/benchmarks/acceptance_extra.json) tests zero in case 68992b2d34ed. With it, the checks accepted all 60 reference packages and rejected all 180 controls. This was a separate fixed-fixture audit. Archived v1 artifacts, labels and model results were preserved.
- [Reproduction steps and limitations](../research/README.md) cover the environment, settings, interpretation and follow-up. No formal evaluation, real project commits or live integration writes.

---

## Earlier records through M12

## M12 integration verification on 15 December 2026

230/230 pytest cases passed in 532.41 seconds, 0 failures and 0 skips. The combined command was
`python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit tests/integration`
using the existing conflictlab Conda environment. The earlier M11
instructions record the Edge, local model, temporary Git and Docker
test settings, including the [reviewed image ID](DOCKER_SETUP.md).
The Starlette TestClient httpx deprecation warning remains.

| Selection | Passed | Evidence |
|---|---:|---|
| Earlier M05 through M11 tests | 221 | Existing suite including real local inference, browser and fixed Docker checks |
| tests/integration/test_merge_api.py, preview and decision gates | 3 | Combined lines, preservation, conflict and non-Python refusal, baseline drift, disabled writes, invalid confirmations, stale plans, rejection history |
| Same module, Docker API | 3 | Independent combination, failing final test with no published history, approved manual resolution, ZIP contents and append-only rollback |
| Same module, Git integrity and recovery | 2 | Simulated interruption before publication, lost acknowledgment after publication, duplicate request refusal, changed config, nested binary and empty files, path safety and manifest mismatch |
| Same module, Edge | 1 | tests/integration/merge_browser.cjs with real Git and Docker, rejection, acceptance, reload, ZIP download, rollback and 12 roadmap entries |

The four M12 Docker tests used four independent containers per test and
a fixed file allowlist. Only the private test process enabled integration.
Application Docker execution and live writes stayed disabled. Ollama
regression tests generated proposals for inspection only. No new
model-generated code was executed.

### Separate checks outside the combined total

- The updated tests/integration/validation_browser.cjs passed separately
  in 14.61 seconds on the preview-only path. A confirmed manual candidate
  reached Merge Manager with the criteria retained. Live mutation controls
  were absent.
- A second disposable project shared the test database. Distinct repository
  IDs produced separate Git histories. A plan from project one was refused
  on project two. Cross-project export and rollback requests returned 409
  in both directions. Neither history moved. An unrelated README was
  retained in the second preview.
- A separate [Edge demonstration](m12/README.md) recorded four events.
  Both agent fixtures failed the required test separately. The combined
  version passed in a four-version validation taking 6.4471 seconds.
  The exported ZIP matched the accepted manifest byte for byte. The
  restored tree matched the initial snapshot and Git fsck --full
  completed successfully. The capture harness initially supplied an
  absolute script path to a helper expecting a filename. Correcting its
  temporary script location allowed the demonstration to run.
- Compiled 137 Python files in memory. Node syntax checks passed for
  merge.js, validation.js, roadmap.js, merge_browser.cjs and
  validation_browser.cjs. Verified receipt and archive hashes against
  version history, checked the tracked backend/main.py diff for whitespace
  and confirmed both live switches remain off.

These are controlled integration and recovery checks. They do not
benchmark accuracy, reproduce an actual power loss, authorize real
project commits or certify safety of arbitrary generated code.

---

## Earlier records through M11

## M11.11 controlled execution on 15 December 2026

The approved one-time experiment passed. See the [live evidence](m11/controlled.json)
and [demonstration guide](m11/README.md). The experiment ran independently
of the fixed-fixture pytest suite.

| Version | Assignment | Existing test | Regression |
|---|---:|---|---|
| Baseline | 1 | Passed | Reference |
| Agent A | 12 | Failed as expected | test_sample.py::test_value |
| Agent B | 27 | Passed | None |
| Candidate | 27 | Passed | None |

Local qwen2.5-coder:3b generated both independent edits, then generated
the candidate on its first attempt in 2.0341 seconds with 419 input
tokens and 125 output tokens. The prompt explicitly required 27.
Validation took 6.9518 seconds. The baseline test permits either 1 or
27. The separate target criterion requires 27.

Four negative probes rejected extra text, an additional file, an altered
test and an unexpected number before Docker execution. The complete
snapshots and serialized inputs were checked against an exact allowlist.
The fixture inspected the container settings before startup. All four
distinct containers were removed. The original and agent versions
remained unchanged during validation and baseline integrity verified.
The report and outer evidence digests were independently recomputed.
The Docker runner was confirmed disabled afterward.

### Closing regression checks

- 27/27 passed in 61.39 seconds, zero failures and zero skips, with
  the existing Starlette TestClient warning. The targeted run covered
  tests/unit/test_validation.py and tests/integration/test_validation_api.py.
  Edge verified the updated M11 heading, 18 implementation rows and
  cumulative 73% in the roadmap. These cases overlap the earlier 221/221
  suite. The full suite preceded the final dashboard status update.
- 132 Python files compiled in memory. Node syntax checks passed for
  validation.js, roadmap.js and validation_browser.cjs. The two earlier
  fixed report digests also verified.
- The expected failure in the guest is the regression being detected.
  It is separate from the host pytest results. No general-purpose
  execution was enabled and no repeated live batch was run.

---

## Earlier M11 verification records

## M11 real Docker tests on 15 December 2026

221/221 pytest cases passed in 362.84 seconds, 0 failures and 0 skips. Existing Starlette TestClient deprecation warning for httpx.
The full run used the existing conflictlab Conda interpreter with
`python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit tests/integration`.
It enabled the temporary Git, local Ollama and Edge options below plus
the [Docker fixture image ID](DOCKER_SETUP.md). The model tests generate
and inspect edits. No model-generated source was run in Docker or on
the host.

| Test selection | Passed | What ran |
|---|---:|---|
| Earlier cases through M10 | 188 | Existing suite including actual local inference and private Git fixtures |
| tests/unit/test_validation.py | 22 | Static analysis, result policy, selected parameterizations, mocks and bounded helper I/O |
| tests/integration/test_validation_api.py | 5 | Private API and Edge, disabled path, simulated regressions, absent required test and changed workspace during a run |
| tests/integration/test_validation_docker.py | 6 | Local Docker Desktop engine with fixed inputs, including the private Edge flow |

### Evidence and limits

- The Docker subset starts 18 temporary containers per complete pass.
  Two fresh instances verify UID/GID 65532, zero effective capabilities,
  no new privileges, read-only root, no Docker socket, isolated writable
  storage and loopback-only networking. The guest checks cgroup limits
  of 512 MiB, 64 processes and one CPU. Host inspection checks no
  privileged mode, host mounts, added devices or external network.
- A sleeping test timed out after a two-second test budget. Oversized
  output was rejected. Empty and skipped suites failed. The fixture
  verified cleanup against its own IDs. A final Docker query showed
  zero remaining ConflictLab validation containers. A lost Docker daemon was not
  tested live.
- Two API validations ran eight containers. Edge ran four more.
  The regression was detected by exact pytest ID. A clean candidate
  passed and a broken candidate failed. Named criteria and exported JSON
  were checked. The [comparison guide](m11/README.md) links separate
  report captures with independently verified SHA-256 digests.
- During development 29/31 targeted cases passed. An edit removed an
  import from a probe and an assertion expected the text AssertionError
  instead of pytest's rendered comparison. Restoring the import and
  checking the actual expression fixed both. The expanded 33/33 targeted
  cases passed in 76.45 seconds before the last host inspection check.
  A separate probe and the full suite cover that inspection.
- In-memory compilation succeeded for 132 Python files. Node checked
  validation.js, roadmap.js and validation_browser.cjs. Targeted runs,
  guest tests and the separate report captures are excluded from the
  combined pytest total.

---

## Earlier M11 static checkpoint

## M11 partial validation checkpoint, 15 December 2026

213/213 pytest cases passed in 435.06 seconds, 0 failures and 0 skips. The combined run used `python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit tests/integration`
in the existing conflictlab Conda environment. Browser, local Ollama and
temporary Git opt-ins were enabled. The existing Starlette TestClient
deprecation warning concerns httpx. Docker remained disabled.

| Selection | Passed | Evidence |
|---|---:|---|
| Earlier M05 through M10 cases | 188 | Existing agent, recovery, model, structural analysis, detection, resolution and browser suite |
| tests/unit/test_validation.py | 21 | Non-execution sentinel, syntax, declarations, criteria, static discovery, regression comparisons, simulated container policy and real bounded I/O with fixed helper snippets |
| tests/integration/test_validation_api.py | 3 | Private Git and SQLite, four versions, changed test suite, stale inputs, strict fields, disabled runner and simulated runtime failures |
| test_validation_browser with validation_browser.cjs | 1 | Real Edge and loopback server. Manual approval, static report, JSON export and reimport, narrow viewport, literal HTML display, resolution feedback and all 18 roadmap rows |

The combined run began before the final CLI configuration and import
adjustments. A separate run of the 25 M11 cases on the final code passed
in 49.91 seconds. This overlaps the combined count. No isolated
container was started. The validation image has not been built.

### Additional checks outside the pytest totals

- 131 Python files compiled in memory, including the guest entry point.
  Node syntax checks passed for validation.js, resolution.js, roadmap.js
  and validation_browser.cjs. The tracked backend/main.py diff passed
  whitespace checking.
- Fixed Python helpers verified timeout, the 64 KiB stream limit,
  separate stdout and stderr, an isolated CLI config and environment
  filtering. Simulated pytest events covered setup and teardown failures,
  skipped cases and missing results. Simulated cleanup failure released
  the local lock and blocked acceptance. A timeout in each of the four
  versions blocked eligibility.
- A standalone read-only probe initially failed because importing the
  report policy opened the application log via repository imports.
  Deferring capture imports until validation fixed the read-only probe.
- An independent disposable run used two live qwen2.5-coder:3b tasks to
  produce 12 and 27. M09 identified C08. The first M10 attempt was
  unresolved. The second produced 27, with 3.1069 seconds for the batch.
  M11 found test_sample.py::test_value. The literal criterion expecting
  27 matched agent B and the candidate. The report digest verified and
  merge remained blocked. Changing the criterion to 1 produced a failure
  message in the next resolver preview. The source and agent copies
  remained 1, 12 and 27. No proposed source was imported or executed.

Actual validation of Linux isolation, test collection, timeouts, resource
limits, output integrity and container cleanup is pending. Green tests
here verify ConflictLab itself. They do not certify generated candidates.

---

## Earlier records through M10

## M10 Resolution Studio verification, 15 December 2026

188/188 pytest cases passed in 369.05 seconds, 0 failures and 0 skips. The run used the existing conflictlab Conda environment with
the browser, live model and temporary Git opt-ins enabled. See the M05
PowerShell configuration below for the runtime paths. Run from the project
root with `python -B -m pytest -p no:cacheprovider -q --tb=short tests/unit tests/integration`.
The existing Starlette TestClient deprecation warning concerns httpx.

| Selection | Passed | Evidence |
|---|---:|---|
| tests/unit/test_resolution.py | 22 | Region alignment, independent edits, deterministic content IDs, invalid paths and patches, temporary file read-back and cleanup, no-execution sentinel |
| tests/integration/test_resolution_api.py, controlled API cases | 3 | Private SQLite and Git, strict confirmation, stale decisions, alternatives, retry limits, feedback, invalid and unavailable model responses, cross-file C06 and formatting |
| test_live_resolution | 1 | Authored competing edits, real local Ollama inference, syntax and staging checks, unchanged source and agent files |
| test_resolution_browser with resolution_browser.cjs | 1 | Real Edge and private loopback server with controlled replies, selection, rejection, manual edit, approval, JSON download, literal text rendering, narrow layout and history lifetime |
| Previous M05 through M09 cases | 161 | Regression suite including local generation, agent application, recovery, AST, structural changes, conflicts, assessment and browser tests |

### Additional evidence outside the combined count

- Compiled 123 Python files under backend and tests in memory. Node syntax
  checks passed for resolution.js, roadmap.js and resolution_browser.cjs.
- Exercised the 12 positive conflict fixtures C01 through C12. Each
  produced regions and staged both side selections. This checks patch
  mechanics, not conflict accuracy or correctness of the selected code.
- A targeted local qwen2.5-coder:3b run proposed `value = 27` on the first
  attempt in 5.5647 seconds with 219 input and 87 output tokens. Its
  explanation incorrectly attributed 27 to both agents. The review shows
  both edits and labels model explanations unverified.
- A separate disposable run used two real agent tasks to apply 12 and 27
  independently. M09 identified C08 and both task objectives. M10 received
  the objectives and a baseline assertion expecting 27. It proposed 27 in
  1.701 seconds with 384 input and 115 output tokens and correctly explained
  the disagreement. A rejection receipt confirmed no merge. The original
  remained 1 and the agent copies remained 12 and 27. The assertion was
  prompt evidence only.
- An additional isolated API probe with a controlled model verified
  manual fallback when the prompt exceeded budget, refusal of changed
  feedback and cloud model names, and suppression of duplicate candidates
  within a three-attempt ceiling.
- Early alignment probes exposed an adjacent insertion included in the
  editable region. Added target alignment and regression cases. The first
  22-case run had 21 passes and one failure because the two-file fixture
  declared a finding for only one file. The corrected fixture verifies
  refusal of that undeclared overlap before declaring both findings.

Repeated targeted runs, static checks and the separate live scenario do
not increase the pytest total. No generated Python was executed. Only
disposable Windows Temp test repositories received commits.

---

## Earlier records through M09

## M09 conflict reasoning verification, 15 December 2026

161/161 pytest cases passed in 366.56 seconds, 0 failures and 0 skips in the existing conflictlab Conda environment. The existing
Starlette TestClient warning about httpx remains. The M05 PowerShell
block below supplies the tested runtime paths and three opt-ins.

| Selection | Passed | Evidence |
|---|---:|---|
| tests/unit/test_reasoning.py | 11 | Balanced budgeting, Unicode excerpts, duplicate keys, invalid fields, size limits and digests |
| tests/integration/test_reasoning_api.py | 3 | Disposable Git and SQLite, task provenance, rejected approvals, malformed and unavailable model fixtures, cross-file dependency, stale and partial scans |
| test_live_reasoning in that module | 1 | Authored agent edits and genuine local qwen2.5-coder:3b assessment |
| test_browser_reasoning in that module | 1 | Real headless Edge and private loopback server, controlled model response |
| Earlier M05 through M08 tests | 145 | Previous suite including local agent generations, file application, AST, conflict and browser checks |

The first targeted run had 14 passes and one failure. Test retrieval
selected an import and omitted the relevant assertion. Ranking matching
assertions above imports fixed the case. The 15 targeted cases then
passed. The Edge case subsequently passed separately. These runs overlap
the suite and are excluded from its count.

The focused live run used 358 input and 120 output tokens and returned in
2.108 seconds. It correctly summarized the competing assignments of 12
and 27. It also asserted that the variable was used in multiple places
without sufficient evidence. The UI labels model advice as unverified.
Passing the response schema does not imply factual or behavioral accuracy.

The Edge test checked a prompt download, one confirmed call, inert rendering
of HTML-looking model output, a matching trace download after navigation,
the 12 roadmap rows and memory clearing on reload. It made no genuine
inference. Other API tests rejected a changed file with the same AST,
an incorrect request hash, missing confirmation, extra path input,
off-machine model URLs, a cloud model tag and an occupied model lock.
A cross-file dependency used two distinct file contexts and explicit nulls
for the deleted and newly added sides.

An additional isolated end-to-end run used two genuine local generations
on sample.py with a baseline test file. Both tasks were applied after
checking their proposed edits. Their separate instructions matched the
correct file hashes for 12 and 27. The live C08 assessment then used 400
input and 78 output tokens in 1.352 seconds. Both request and trace digests
recomputed exactly from the returned JSON. The original stayed at 1 and
the agent files stayed at 12 and 27. This run is outside the pytest count.

Separately, the prompt builder processed all 12 existing positive C01–C12
examples in memory. The exact prompts ranged from 870 to 1,074 UTF-8 bytes
with the default 4,096-token context and 1,024-token output reservation.
All 118 backend and test Python files compiled in memory. Node checked
reasoning.js, conflicts.js, roadmap.js and reasoning_browser.cjs. All nine
saved Phase I checksums matched. No production database, registered project
or real project history was used for the runtime tests. Generated source
and retrieved tests were never executed by the assessment workflow.

---

## Earlier records through M08

## M08 engineering verification, 15 December 2026

145/145 pytest cases passed in 288.78 seconds, 0 failures and 0 skips in the existing conflictlab Conda environment. One existing
Starlette warning concerns TestClient and httpx. The PowerShell block
in the M05 archive gives the environment and Node paths. All three
test opt-ins were enabled for tests/unit and tests/integration.

| Selection | Passed | Scope |
|---|---:|---|
| tests/unit/test_conflicts.py | 35 | M06 trees, M07 edits and M08 rules, including symmetric C01–C12 examples |
| tests/integration/test_conflicts_api.py | 3 | Real temporary Git and SQLite, FastAPI, fresh import, limits and unsafe inputs |
| Browser tests in test_conflicts_api.py | 2 | Authored fixture and separate live two-agent Phase I walkthrough |
| Previous M05 through M07 regression cases | 105 | Earlier coverage including local inference, browser flows, baseline integrity and recovery safeguards |

Early checks exposed missed class deletion versus method addition, a
false class clash for matching headers and independent methods, missed
cross-kind additions and competing module calls. Regression tests now
cover each case. Assignment matching uses parsed targets to distinguish
a subscript containing commas from multiple assigned names. The
incomplete-report tests included invalid syntax, a hard-linked file and
an injected low finding limit. No clean verdict was produced for these.

### End-to-end evidence

[Saved live run and artifacts](phase_one/README.md). The opt-in test
created a new project, imported a disposable one-file repository via
FastAPI and provisioned both agent workspaces. Headless Edge submitted
two tasks to qwen2.5-coder:3b on loopback, inspected the proposed text,
confirmed each application and checked the original remained unchanged.
It expanded the assignment in three ASTs and downloaded all three trees,
the M07 report and the M08 report. The expected C08 finding mapped
value = 1 to independent proposals of 12 and 27. Database integrity,
foreign keys, task status, application status and token counts were
checked. No generated source ran.

The archived example comes from the dedicated live browser run. After
the final target and budget changes, the saved ASTs reproduced the
structural records and the complete conflict JSON exactly. The combined
suite also ran the live workflow. The dedicated run overlaps the suite
and is excluded from its count. The two-finding browser fixture tested
severity, category, case-insensitive search, empty results, export of
filtered-out findings, the narrow layout and all 21 M08 roadmap rows.

Separately, all 112 Python files under backend and tests compiled in
memory. Node checked conflicts.js, roadmap.js and conflict_browser.cjs.
No earlier legacy assertion totals were added. These observations cover
controlled cases. They establish neither benchmark accuracy nor safe
automatic resolution. No production repository, production database,
clean-machine installation or external release was tested.

---

## Earlier records through M07

## M07 engineering verification, 15 December 2026

105/105 pytest cases passed in 179.37 seconds, 0 failures and 0 skips in the existing conflictlab Conda environment.
The existing Starlette TestClient deprecation warning remains. Use the
PowerShell reproduction block in the M05 records with all three opt-ins.
The test selection remains tests/unit and tests/integration.

| Selection | Passed | Evidence |
|---|---:|---|
| tests/unit/test_structural.py | 14 | Pure comparisons of valid and invalid M06 trees and pair matching |
| tests/integration/test_structural_api.py excluding browser | 4 | FastAPI, actual temporary Git repositories, SQLite and filesystem operations with selected injected faults |
| test_structural_browser | 1 | Edge on a private loopback server with a controlled pair of agent edits |
| M05 and M06 regressions | 86 | Includes real local Ollama inference, earlier Edge flows, workspace isolation and AST tests |

The M07 API suite verified commit content after the temporary original
checkout was edited. It checked missing files, malformed syntax, excluded
names, unsupported bytes, hard links and mismatched baseline metadata.
Injected cases simulated a changed file between scan and read, a bad
manifest and reduced report limits. Invalid inputs yielded diagnostics.
The two agent snapshots were collected from disposable workspaces.

Edge verified existing file scans, comparison counts, pagination, identical
pairs, filters, search, empty results and two source panes. It displayed
HTML-looking text safely, stacked panes at narrow width, checked all 19
roadmap rows and read back the JSON download with source fields excluded.
M07 used authored fixtures. Live qwen2.5-coder:3b calls belonged to M05
regressions. No generated source was executed.

Exploratory comparisons found that calls inserted at different positions
could be labelled identical and that statement reordering could disappear
alongside another edit. Structural insertion sites and order checks for
surviving module statements now have dedicated regression cases.

### Additional evidence outside pytest

All 107 Python files under backend and tests compiled in memory. For each
file, an in-memory copy with a comment, blank lines and CRLF endings yielded
zero edits. A separately synthesized function addition yielded one added
function. These transformation checks are separate from pytest. Node syntax
checks passed for structural.js, changes.js, ui.js, roadmap.js and
structural_browser.cjs.

Four legacy modules ran with temporary data, log, workspace and database
paths. Unified changes passed 34 tests, file modifications 23, textual
diffs 41 and file additions 28 script checks. The 126 combined legacy
checks overlap earlier evidence. Do not add them to pytest or historical
totals. No production data, external projects, semantic equivalence,
full benchmark corpus or M08 conflict accuracy was evaluated.

---

## Earlier records through M06

## M06 engineering verification, 15 December 2026

86/86 pytest cases passed in 154.63 seconds, 0 failures and 0 skips in the existing conflictlab Conda environment. One existing
Starlette warning concerns TestClient and httpx. The PowerShell reproduction
block under M05 below still applies. All three opt-ins were enabled.

| Selection | Passed | Evidence |
|---|---:|---|
| tests/unit/test_ast_analysis.py | 15 | Definitions, syntax, metadata, source coordinates, hashes, non-execution and limits |
| tests/integration/test_ast_api.py | 3 | Real FastAPI routes, temporary Git/SQLite fixtures, file changes, filtering, hard links and budget controls |
| Browser test in test_ast_api.py | 1 | Headless Edge against a private loopback server, three workspaces and both downloads |
| Existing M05 regression tests | 67 | Same unit and integration selection as the preceding M05 report, including two Edge runs and local Ollama |

The M06 browser case inspected a class method, chose an asynchronous method,
switched files, checked invalid syntax and verified that HTML-like source
remained text. It checked the two downloaded JSON documents, narrow layout
and all 20 M06 roadmap rows. These AST examples are controlled fixtures.
M05 live regressions used qwen2.5-coder:3b on loopback. Test commits and
application operations used temporary repositories. No generated code ran.

Two exploratory inputs revealed a fingerprint collision between a surrogate
escape and literal backslash text, and an integer conversion failure. Both
have fixes and regression tests. Identifier scopes also count toward the
detail budget. Index tests reduced configured limits to exercise omissions.

Separately, 103 Python files under backend and tests compiled in memory and
were analyzed individually, yielding 47,983 nodes and 394 named definitions.
This is a source scan, not 103 more tests. Node syntax checks passed for
ast.js, roadmap.js, agent_browser.cjs and ast_browser.cjs. The earlier
239 legacy checks were not repeated. Do not add overlapping runs together.

The tests did not use production repositories or a production database.
No claim of atomic cross-file snapshots, full language semantics, arbitrary
encoding support or runtime correctness of analyzed code is made.

---

## Earlier records through M05

## M05 final engineering verification, 15 December 2026

The combined Windows run in the conflictlab Conda environment passed
**67/67 pytest cases in 169.08 s**, with zero failures and zero skips.
Starlette reported one existing httpx TestClient deprecation warning.
No packages were installed. This run supersedes earlier overlapping counts.

| Module under tests | Passed | Coverage |
|---|---:|---|
| unit/test_reset_guard.py | 23 | Scope, threads, recovery faults and NTFS junctions |
| unit/test_edit_boundaries.py | 14 | Proposal paths and linked files |
| integration/test_application_boundaries.py | 7 | Replacements, cross-agent junction, actual 8.3 alias and process interruption |
| integration/test_application_api.py | 9 | Seven controlled scenarios and two live local generations per agent |
| integration/test_agent_worker.py | 1 | Controlled overlap, cooperative cancellation and injected failure |
| integration/test_agent_browser.py | 2 | Edge fixture and live flows against local Uvicorn |
| integration/test_reset_api.py | 5 | Git histories, SQLite, competing evidence and lost acknowledgements |
| integration/test_scenarios.py | 6 | Five repeatable scenarios, registered equivalence and invalid requests |

The interruption test ended a dedicated child after the first real write in
a disposable two-file application. The parent found the applying row, original
bytes and manifest, verified the second file was absent and confirmed further
applications and reset were blocked. SQLite integrity and foreign keys passed.
This demonstrates detection and containment. Restoration remains manual.

Local qwen2.5-coder:3b generated independent assignments of 12 and 27, then
separate increment and decrement functions in a second case. Function
structure and file contents were checked without executing generated code.
Edge also tested live assignment, approval, reload, applied counts and
replay protection. Browser fixtures and synthetic failures are separate
from genuine inference. Every test commit used a disposable local repository.

### Scenario reproduction

Open AI Agents, expand Controlled scenarios and select Run scenario.
The fixture output includes both edit lists, resulting files and digests.
Each scenario was repeated and compared byte-for-byte at the file level
against the registered application flow on temporary repositories. Edge
checked all five cases, the JSON export and repeatability of the multi-file
case. The v1 fingerprints below were independently read back from the runner.

| Scenario | Report SHA-256 |
|---|---|
| separate-files | `069562aad56099eb69895fd39b078830d89ef49511d02a022382230cafdbf3da` |
| separate-lines | `889eb3fbe4829b6d543ee376533e8861640d2ae03327085eddf41ea5717de06b` |
| same-line | `e71da28718b44fe5825fda1ec1dfc2f625e4c2ac2fd873f09605173357915a6f` |
| delete-modify | `74bcac697c6a039c7f55ee75d50385f01fefd106ae9b5353b694795569035702` |
| multi-file | `3074851322aca759ee41495747fe02cb2dd5b447ca8fada9c2d00488e0e117da` |

### Additional regression evidence

Ten existing script modules reported **239 passing checks** and zero
failures. This separate count combines unittest cases and script assertions.
Do not add it to pytest counts or the historical 1,331 assertions.

| scripts/test_ module suffix | Passed |
|---|---:|
| file_modifications | 23 |
| unified_changes | 34 |
| textual_diffs | 41 |
| file_additions | 28 |
| file_explorer | 40 |
| workspace_database | 18 |
| baseline_hashing | 14 |
| baseline_commit | 12 |
| baseline_database | 14 |
| git_object_verification | 15 |

Each module ran via `python -B -m scripts.test_<suffix>` in a new process
with workspace, data, database and log paths redirected to a fresh Windows
Temp directory. For pytest, use the PowerShell block in the preceding-run
record below with all three opt-ins enabled. Node syntax checks passed for
agents.js, roadmap.js and agent_browser.cjs. All 97 Python files in backend
and tests compiled in memory.

### Boundaries

No production database integrity claim, full legacy script sweep, power-loss
recovery guarantee, generated-code behavior test or model accuracy benchmark
is implied. Earlier M03 fresh-import and M04 model-switching limitations
remain open. Git reported an existing line-ending warning for backend/main.py.
Owner sign-off is pending. M06 has not started.

---

## Archived checkpoints

The following records are historical. The entry above is current.

## Latest verification, 15 December 2026

The combined selection passed 53 tests in 107.28 seconds. A subsequent
live function scenario passed separately in 9.19 seconds. Together these
cover 54 distinct pytest cases, 0 failures and 0 skips. Both runs emitted
the existing Starlette TestClient warning about httpx. Earlier runs overlap
and are excluded. Do not add these counts to the historical 1,331.

| File or group | Passed | Evidence |
|---|---:|---|
| unit/test_reset_guard.py | 23 | Real temporary filesystem, thread and junction checks with selected simulated faults |
| unit/test_edit_boundaries.py | 14 | Unsafe proposal paths, a real hard link and alias-shaped input |
| integration/test_reset_api.py | 5 | Git, SQLite, FastAPI, preserved history and injected transaction faults |
| integration/test_application_api.py | 9 | Seven fixture tests plus two live scenarios, including the separate run |
| integration/test_agent_worker.py | 1 | Real worker pool and DB with controlled model responses, cancellation and failure |
| integration/test_agent_browser.py | 2 | Headless Edge on loopback Uvicorn, one fixture run and one live run |

The change APIs reported two changes for A and zero for B after a two-file
fixture, with the correct original and current diff. A deletion in the B
fixture was restored by reset. A competing backup during registration
blocked mutation. A lost application acknowledgement reconciled correctly.
The database integrity and foreign key checks used temporary databases.

The live API run changed value = 1 to 12 and 27 independently. The second
scenario added increment(n) and decrement(n) independently. Each function
proposal used 427 input and 66 output tokens. Times were 1.944 s and 0.898 s.
Compared syntax trees with expected structures and checked applied bytes,
isolation and baseline integrity. No generated code was executed. Results
are individual observations. Runtime correctness and research performance
remain unevaluated.

Edge exercised project selection, the fixture walkthrough, live submissions,
proposal inspection, confirmation gating, file counts after reload, replay
prevention, two application activity entries and all 20 M05 roadmap rows.
The fixtures used two files per agent. Live browser edits used one file each.

Additional checks outside pytest included Python syntax compilation,
Node syntax checks for the changed scripts and a real Windows 8.3 alias
obtained with GetShortPathNameW. The edit resolver rejected that alias.

### Reproduction in Windows PowerShell

Use an isolated shell in ConflictLab with the conflictlab environment,
Git, local Ollama serving qwen2.5-coder:3b on 127.0.0.1:11434, Edge,
Node and Playwright. Use only with approval for temporary Git commits.
For the bundled runtime used here the Node paths were as follows. Update
them if the desktop runtime changes.

```powershell
$env:CONFLICTLAB_NODE = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\node\bin\node.exe'
$env:NODE_PATH = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt\dependencies\node\node_modules'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
$env:CONFLICTLAB_TEMP_GIT_TESTS = '1'
$env:CONFLICTLAB_LIVE_TEST = '1'
$env:CONFLICTLAB_BROWSER_TEST = '1'
python -B -m pytest -p no:cacheprovider -q tests/unit tests/integration
```

Omit the live and browser flags to exclude those opt-in cases. Omitting
the Git flag skips all tests needing temporary repositories. Live outputs
can vary. Run only these directories for isolated checks. Older scripts
may assume production paths or registered data.

No production DB validation, process-kill crash test, full historical
script rerun, extended workload benchmark or M06 acceptance occurred.
The historical M03 fresh-import issue remains open. Junction and short
alias coverage here applies to specific M05 paths only.

## Earlier verification snapshots

## API and live inference (15 December 2026)

32 passed in the regression selection, 0 failed, 0 skipped, 1 deselected.
Includes the previous 23 guard cases, 5 reset cases including loss of
SQLite acknowledgement, and 4 fixture application cases. Verified ownership,
strict confirmation, stale sources, two simultaneous apply requests with
one success, rollback on second-file failure and replaced recovery storage.
Faults were injected at defined service boundaries.

Separately ran the deselected live test with CONFLICTLAB_LIVE_TEST=1.
1 passed. Both agents started from sample.py with value = 1. Local
qwen2.5-coder:3b produced value = 12 for A and value = 27 for B.
Each used 404 input and 58 output tokens in one attempt. Observed times
were 7.395 s and 0.836 s respectively. The API applied only the reviewed
edits. The baseline remained valid. Inference was serialized. This is a
small controlled example, with no functional or performance claim.

## 5.12P.4 and follow-up work - Configured reset and service regression (15 December 2026)

Before the fix, temporary probes allowed both an unrelated storage root
and disappearance of active evidence. Both now block. The new pytest
suite is independent of the historical 23 checks.

- tests/unit/test_reset_guard.py passed 23/23 with 0 skips. Real
  filesystem, thread contention, directory replacement and two Windows
  junctions. DB responses and selected faults were simulated.
- tests/integration/test_reset_api.py passed 4/4 with 0 skips. FastAPI
  TestClient with lifespan, temporary SQLite, actual Git repositories,
  both agent histories, baseline integrity, no-op and uncommitted resets,
  explicit confirmation, competing evidence and injected lost response.
- Initial sandbox junction/clone denials required local test execution.
  Fixed per-database task initialization in the fixture. The Starlette
  TestClient httpx deprecation warning remains. No production acceptance.

From the repository root in the conflictlab PowerShell environment, set
`$env:CONFLICTLAB_TEMP_GIT_TESTS='1'` only when disposable test commits
are authorized. Run `python -B -m pytest -p no:cacheprovider -q tests/unit tests/integration`.
The Git fixture uses a fresh temporary DB and repositories on each run.

## M05 checkpoint evidence (15 December 2026)

Review M05 Project Documents, terminal output ending on PDF page 246,
and the accepted handover record 5.12P.3 as passed. The 23 distinct PASS
lines matched the 23 expected checks in the original conversation.
The 1,331 cumulative assertions include historical and overlapping checks.

Real temporary directories, discovery and a second thread exercised scope,
expiry and competing evidence. Storage settings and database responses
were substituted. Some faults and linked evidence were simulated. This
was a historical result. It did not run Git, exercise a real junction,
test the production database or verify the full reset workflow.

Pending at this point: configured storage, replacement and junction cases,
nested commit under COMMIT_LOCK, real disposable Git regression, application
and browser acceptance. Preserve all earlier unresolved items.

## Historical record through M04

Date: 14 December 2026

## M01

Environment diagnostics: 41 passed, 1 warning, 0 failed.

## M02

Backend integration: 29/29 passed.
Browser acceptance: 12/12 passed.

## M03 - Selected verified results

| Test | Passed | Failed |
|---|---:|---:|
| Local repository import | 16/16 | 0 |
| ZIP repository import | 20/20 | 0 |
| Git repository import | 21/21 | 0 |
| File explorer | 40/40 | 0 |
| Unified change detection | 34/34 | 0 |
| Textual differences | 41/41 | 0 |
| Baseline API | 51/51 | 0 |
| Security acceptance | 35/35 | 0 |
| Existing repository protection | 7/7 | 0 |
| Final regression suites | 17/17 | 0 |

These results overlap with regression executions and must not
be added together as a unique test count.

## Browser evidence

- Original repository protection displayed.
- Calculator repository protected files: 3/3.
- Baseline integrity verified.
- Agent workspace readiness displayed.
- Repository explorer and textual differences tested.
- Independent commits and workspace resets tested.

## Outstanding acceptance evidence

- Temporary fresh-import acceptance: 16 checks, result not supplied.
- Dedicated linked-directory rejection tests.
- Windows short-filename alias tests.

No formal research performance results are claimed.

## M04 Completion Record

M04 acceptance results:

| Test category | Passed | Failed |
|---|---:|---:|
| Response validation | 8 | 0 |
| Recovery and retries | 4 | 0 |
| Live API acceptance | 8 | 0 |
| Existing endpoint regression | 8 | 0 |
| Database integrity | 1 | 0 |
| Baseline API regression | 51 | 0 |
| File modification regression | 23 | 0 |
| Textual difference regression | 41 | 0 |
| Unified change regression | 34 | 0 |
| Final database integrity | 1 | 0 |
| Total | 179 | 0 |

Browser acceptance:
- Local AI Playground generated actual Python code.
- Explanation and inference metrics displayed.
- M04 roadmap section rendered successfully.

Observed prime-function generation:
- Wall time: 5.287 seconds.
- Input tokens: 88.
- Output tokens: 204.
- Total tokens: 292.
- Generation speed: 71.84 tokens/second.
- Request attempts: 1.
- Response attempts: 1.

All seven repository baselines verified.
No unexpected original source changes detected.

Outstanding limitations:
- Multiple-model switching not verified.
- Generated code functional correctness not established.
- AST parsing does not guarantee compilability or correctness.
- Real Ollama interruption not tested.
- Complex code-generation accuracy not evaluated.
- Timeout is per request, not an overall generation deadline.
- Inference metrics not persisted in SQLite.
- Full repository regression not rerun.
- Existing M03 acceptance and security edge cases remain open.
- Workspace isolation is application-level, not an OS sandbox.
