# Conflict Lab - Roadmap

## M16 documentation and final submission | 16 December 2026

**22/22 local deliverables. 288 implementation items through M16. Weighted implementation 100%. Human verification, formal acceptance and publication pending.**

The final four percentage points cover local delivery. See the [submission index](submission/README.md), [verified package](../dist/ConflictLab-M16.zip) and [tests](TEST_REPORT.md). The owner retains approval for any actual submission or release.

| ID | Deliverable | Location |
|---|---|---|
| M16.01 | Finalize project requirements | Report p. 2 |
| M16.02 | System architecture | Report p. 3 |
| M16.03 | Use-case diagrams | Diagrams p. 1 |
| M16.04 | Data flow diagrams | Diagrams p. 2 |
| M16.05 | Sequence diagrams | Diagrams pp. 3-4 |
| M16.06 | Class diagrams | Diagrams p. 5 |
| M16.07 | Database ER diagram | Diagrams p. 6 |
| M16.08 | Algorithms and pseudocode | Report p. 6 |
| M16.09 | API documentation | API.md and openapi.json |
| M16.10 | Developer documentation | Developer.md |
| M16.11 | Installation guide | WINDOWS.md |
| M16.12 | User manual | Manual.md |
| M16.13 | Experimental methodology | Report p. 7 and research/experiments/protocol.md |
| M16.14 | Results and discussion | Report pp. 8-9 and research/M14.md |
| M16.15 | Limitations and threats to validity | Report p. 10 |
| M16.16 | Future scope | Report p. 10 |
| M16.17 | Verify references and citations | Report p. 11, numbered sources and evidence index |
| M16.18 | Final project report | Report.pdf |
| M16.19 | Presentation slides | Defense.pdf |
| M16.20 | Demonstration script | Defense.md, timed demonstration |
| M16.21 | Viva questions and answers | Defense.md, 16 questions |
| M16.22 | Package source code and research artifacts | ConflictLab-M16.zip, manifest and separate receipt |

---

## Historical checkpoints through M15

## M15 integration, reliability and packaging • 15 December 2026

20/20 implementation tasks. Weight 5%. Cumulative implementation weight 96%. This checkpoint records engineering evidence for local Windows use.

| Task | Capability | Evidence |
|---|---|---|
| M15.01 | Integrate all backend modules | Startup guard and initialized schemas, report API and integration tests |
| M15.02 | Integrate all dashboard screens | Reports replaces the final pending screen, linked from Overview and Analytics |
| M15.03 | End-to-end workflow | Fresh project, import, task proposals, independent edits and conflict report |
| M15.04 | Test API endpoints | Private API and Windows smoke runs |
| M15.05 | Test database persistence | Projects, experiments and tasks persisted across restart and restore |
| M15.06 | Agent failure recovery | Interrupted generation became failed without replay |
| M15.07 | Test invalid repository inputs | Invalid local, ZIP traversal, hard links and unsupported Git URL rejected |
| M15.08 | Test model connection failures | Local closed port, model status and 503 handling |
| M15.09 | Test cancellation and timeout behavior | Interrupted cancellation, worker regression and real stalled loopback response |
| M15.10 | Test application restart recovery | Repeated application lifespan and retained reports |
| M15.11 | Review file access restrictions | Local and archive guards, managed paths and backup link refusal |
| M15.12 | Review generated-code execution safety | Both execution switches checked off, M14 approval remains exhausted |
| M15.13 | Optimize performance | Five immediate requests reused one sample, expiry refreshed it |
| M15.14 | Improve UI consistency | Shared dashboard styling, report status and cleared stale downloads |
| M15.15 | Backup and restore | Trusted offline snapshot, receipt check, refusal to overwrite and restored metadata |
| M15.16 | Verify Windows installation | Extracted copy on this Windows PC with existing Conda environment |
| M15.17 | Final installation package | Reproducible 290-entry source ZIP and external SHA-256 |
| M15.18 | Reproducible demonstration mode | Three pinned cases with repeatable results and restricted server |
| M15.19 | End-to-end acceptance testing | Private API, Edge download and clean package startup and shutdown |
| M15.20 | Resolve critical defects | Addressed fresh storage, temporary logging cleanup and environment detection defects |

See [Windows instructions](../WINDOWS.md) and [test scope](TEST_REPORT.md). M16 remains pending.

---

## Earlier records through M14

## M14 research analytics and evaluation • 15 December 2026

24/24 implementation tasks. Weight 6%. Cumulative implementation weight 91%. Numbers below describe the controlled pilot against AI-reviewed labels. Human verification remains pending.

| Task | Capability | Evidence |
|---|---|---|
| M14.01 | True positives | Git 40 and AST 50 |
| M14.02 | True negatives | 10 for each detector |
| M14.03 | False positives | Zero for each detector |
| M14.04 | False negatives | Git 10 and AST zero |
| M14.05 | Detection precision | 100% for both methods |
| M14.06 | Detection recall | Git 80% and AST 100% |
| M14.07 | F1-score | Git 88.9% and AST 100% |
| M14.08 | Detection accuracy | Git 83.3% and AST 100% |
| M14.09 | Resolution success rate | All checks passed for 2/4 plain and 0/4 assisted |
| M14.10 | Test pass rate | 6/12 plain and 4/12 assisted tests passed |
| M14.11 | Task preservation | A, B and joint probes with documented limits |
| M14.12 | Detection latency | 120 observations per detector |
| M14.13 | Resolution latency | Four original requests per method |
| M14.14 | Total execution time | 5.3063 s detection, 8.4798 s paired, 14.5540 s separate behavioral evaluation |
| M14.15 | CPU and RAM consumption | Separate replay with sampled usage and CPU time |
| M14.16 | GPU memory where available | Ollama model allocation sampled during paired replay |
| M14.17 | Compare experimental approaches | Matched inputs, seeds and counterbalanced method order |
| M14.18 | Results by conflict category | Six detection families and two sampled resolution families |
| M14.19 | Analyze failed resolutions | Six failed attempts with output, test and exception details |
| M14.20 | Quantify uncertainty and variability | Descriptive Wilson intervals, sample SD and repeat variability |
| M14.21 | Research charts | Three offline SVG charts and dashboard comparison bars |
| M14.22 | Publication-ready tables | Five printable tables and a six-page PDF |
| M14.23 | Export raw experimental data | ZIP, source JSON, CSV, SHA-256 manifest and static CLI |
| M14.24 | Research Analytics dashboard | Edge filters, case review, tables and evidence download |

The [research record](../research/M14.md) documents RQ1–RQ6. The [one-time experiment](M14_SECURITY.md) is closed. M15 and M16 remain pending.

---

## Earlier records through M13

## M13 benchmark and experiment framework • 15 December 2026

21/21 implementation tasks. Milestone weight 7%. Cumulative weight 85%. Human sign-off on the AI-reviewed corpus remains pending.

| Task | Capability | Evidence |
|---|---|---|
| M13.01 | Define experimental research questions | Detection, resolution and repeatability questions |
| M13.02 | Benchmark selection criteria | Explicit inclusion and exclusion protocol |
| M13.03 | Controlled Python repositories | 60 Python package snapshot triples |
| M13.04 | Paired agent tasks | Two task descriptions and complete edits per ID |
| M13.05 | Conflict-free scenarios | Ten negative pairs, same-file and separate-file |
| M13.06 | Overlapping conflict scenarios | Expression, removal and signature families |
| M13.07 | Dependency conflict scenarios | Ten provider and consumer pairs |
| M13.08 | Multi-file conflict scenarios | Ten class and helper module pairs |
| M13.09 | Independently reviewed labels (AI review, human sign-off pending) | Frozen v1, 60/60 agreements, κ = 1, pending human verification |
| M13.10 | Task-specific acceptance tests | 60 tests plus a documented supplemental assertion |
| M13.11 | Investigate suitable CooperBench tasks | Two external Python task pairs assessed, no execution |
| M13.12 | Git-based textual baseline | Standalone three-way merge and trivial identity handling |
| M13.13 | AST-based detection experiments | Production detector, two repetitions on all 60 cases |
| M13.14 | SLM-only resolution baseline | Four local inference calls in the paired pilot |
| M13.15 | AST-assisted resolution experiments | Four matched calls with structural evidence |
| M13.16 | Repeated experiment runs | Two passes and counterbalanced method order |
| M13.17 | Record model parameters and seeds where supported | Generation settings, model digest, seeds 42 and 43 |
| M13.18 | Record hardware and software configuration | Host, software and source fingerprints in JSON |
| M13.19 | Batch experiment runner | CLI and stateless API with bounded selection |
| M13.20 | Save complete experiment artifacts | Two audited archives plus browser download |
| M13.21 | Experiment Lab interface | Edge detection and local model workflows |

See [the operator guide and evidence](../research/README.md). M14 through M16 remain pending.

---

## Earlier records through M12

## M12 merge and rollback system, 15 December 2026

12/12 tasks implemented. Weight 5%. The cumulative implementation weight
is 78%. Approval for this checkpoint covered a separate per-project
integration repository with live writes disabled.

| Task | Capability | Evidence |
|---|---|---|
| M12.01 | Merge compatible independent changes | Different lines in one file retained both edits |
| M12.02 | Merge validated conflict resolutions | Approved M10 manual candidate reconstructed and revalidated |
| M12.03 | Preserve unrelated modifications | Unrelated file unchanged in ZIP, binary-safe Git tree read-back |
| M12.04 | Check baseline version consistency | Original drift, stale plans and old version requests refused |
| M12.05 | Final combined validation | Fresh M11 runtime checks on four versions, failing combination blocked |
| M12.06 | Pre-merge snapshot | Initial snapshot and exact prior integration commit retained |
| M12.07 | Git merge commits | Three distinct parents, accepted tree verified and Git integrity checked |
| M12.08 | Rollback | New commit restored the earlier tree without rewriting history |
| M12.09 | Version history | First-parent history survived browser reload |
| M12.10 | Record accepted and rejected changes | Rejection retained its tree and acceptance recorded the validation digest |
| M12.11 | Merge Manager interface | Preview-only handoff and full fixed-fixture Edge flow |
| M12.12 | Export final merged repository | Accepted ZIP matched its manifest, stale export blocked after rollback |

The [recorded demonstration](m12/README.md) uses an isolated project.
M13 through M16 remain pending.

---

## Earlier records through M11

## M11 automated validation completed on 15 December 2026

18/18 tasks implemented. M11 contributes 8% for a cumulative 73%.
The [approved experiment](m11/controlled.json) verified isolated execution
of allowlisted Ollama code. Ordinary application execution stays disabled.

| Task | Capability | State | Evidence |
|---|---|---|---|
| M11.01 | Validate Python syntax | Implemented | Bounded AST and compilation checks |
| M11.02 | Structural consistency | Implemented | Baseline declaration and module comparisons |
| M11.03 | Detect duplicate or missing definitions | Implemented | Class, function, method and assignment checks |
| M11.04 | Discover existing project tests | Implemented | Pytest and unittest naming patterns |
| M11.05 | Execute baseline tests | Implemented | Baseline 1 passed in Linux |
| M11.06 | Execute individual agent tests | Implemented | A failed at 12 and B passed at 27 |
| M11.07 | Execute candidate resolution tests | Implemented | Fixed candidates 27 and 12 passed and failed respectively |
| M11.08 | Task-specific acceptance tests | Implemented | Named pytest criteria, parametrizations and missing cases |
| M11.09 | Detect regressions | Implemented | Observed the same failing ID in agent and candidate |
| M11.10 | Test execution timeout | Implemented | Two-second limit ended a sleeping case |
| M11.11 | Isolate execution of generated code | Implemented | Four restricted Docker runs with reviewed integer assignments and a fixed test |
| M11.12 | Restrict filesystem and network access | Implemented | Host inspection and guest filesystem and interface checks |
| M11.13 | Capture test output and errors | Implemented | Pytest assertion text and rejection of oversized output |
| M11.14 | Validation reports | Implemented | Exported JSON with four sets of test outcomes |
| M11.15 | Return test feedback to resolver | Implemented | Failure details passed into a new preview |
| M11.16 | Enforce acceptance criteria | Implemented | Missing required cases and stale input block approval |
| M11.17 | Validation Center interface | Implemented | Private Edge flow with real Docker and fixed inputs |
| M11.18 | Prevent failed candidates from merging | Implemented | Failing test produced merge_eligible false. No merge endpoint |

M12 merge and rollback remains pending.

---

## Earlier M11 verification records

## M11 Docker verification, 15 December 2026

17 of 18 implementation tasks. Fixed fixtures verified all four execution
paths through the API and browser. The application runner remains disabled.
The completed milestone weight stays at 65% pending the M11.11 check.

| Task | Capability | State | Evidence |
|---|---|---|---|
| M11.01 | Validate Python syntax | Implemented | Bounded AST and compilation checks |
| M11.02 | Structural consistency | Implemented | Baseline declaration and module comparisons |
| M11.03 | Detect duplicate or missing definitions | Implemented | Class, function, method and assignment checks |
| M11.04 | Discover existing project tests | Implemented | Pytest and unittest naming patterns |
| M11.05 | Execute baseline tests | Implemented | Baseline 1 passed in Linux |
| M11.06 | Execute individual agent tests | Implemented | A failed at 12 and B passed at 27 |
| M11.07 | Execute candidate resolution tests | Implemented | Fixed candidates 27 and 12 passed and failed respectively |
| M11.08 | Task-specific acceptance tests | Implemented | Named pytest criteria, parametrizations and missing cases |
| M11.09 | Detect regressions | Implemented | Observed the same failing ID in agent and candidate |
| M11.10 | Test execution timeout | Implemented | Two-second limit ended a sleeping case |
| M11.11 | Isolate execution of generated code | Partial | Verified on fixed inputs only. Generated code remains disabled |
| M11.12 | Restrict filesystem and network access | Implemented | Host inspection and guest filesystem and interface checks |
| M11.13 | Capture test output and errors | Implemented | Pytest assertion text and rejection of oversized output |
| M11.14 | Validation reports | Implemented | Exported JSON with four sets of test outcomes |
| M11.15 | Return test feedback to resolver | Implemented | Failure details passed into a new preview |
| M11.16 | Enforce acceptance criteria | Implemented | Missing required cases and stale input block approval |
| M11.17 | Validation Center interface | Implemented | Private Edge flow with real Docker and fixed inputs |
| M11.18 | Prevent failed candidates from merging | Implemented | Failing test produced merge_eligible false. No merge endpoint |

See the [comparison](m11/README.md) and [test record](TEST_REPORT.md).
M12 and later milestones remain pending.

---

## Earlier M11 static checkpoint

## M11 automated validation engine, 15 December 2026

9/18 implemented and 9 partial. Weight 8%. The 73% target remains
pending. The owner requested that Docker execution stay disabled.

| Task | Capability | State | Evidence |
|---|---|---|---|
| M11.01 | Validate Python syntax | Implemented | Parse and compile bounded source without importing it |
| M11.02 | Structural consistency | Implemented | Module removals, changes of declaration kind and test protection |
| M11.03 | Detect duplicate or missing definitions | Implemented | Compare named functions, methods, classes and module assignments |
| M11.04 | Discover existing project tests | Implemented | Static pytest-style and unittest naming patterns |
| M11.05 | Execute baseline tests | Partial | Baseline input prepared, container run pending |
| M11.06 | Execute individual agent tests | Partial | Separate agent inputs prepared, execution pending |
| M11.07 | Execute candidate resolution tests | Partial | Restaged candidate, execution pending |
| M11.08 | Task-specific acceptance tests | Partial | Declarative checks work, behavioral tests pending |
| M11.09 | Detect regressions | Partial | Static criterion differences and simulated per-test regressions |
| M11.10 | Test execution timeout | Partial | Fixed helper times out, container cleanup unverified |
| M11.11 | Isolate execution of generated code | Partial | Dedicated image recipe and disabled local runner |
| M11.12 | Restrict filesystem and network access | Partial | Configuration checked, isolation still needs a real container |
| M11.13 | Capture test output and errors | Partial | Bounded stdout and stderr checked on fixed helpers |
| M11.14 | Validation reports | Implemented | Downloadable report with content digest and blockers |
| M11.15 | Return test feedback to resolver | Implemented | Candidate issue summary sent to a fresh resolver preview |
| M11.16 | Enforce acceptance criteria | Implemented | Required checks and missing evidence block eligibility |
| M11.17 | Validation Center interface | Implemented | Browser review, export, reimport and feedback |
| M11.18 | Prevent failed candidates from merging | Implemented | No approval or static-only outcome permits merge. M12 must recheck |

Do not count the disabled runner as verified isolation. M12 merge and
rollback and later milestones remain pending.

---

## Earlier records through M10

## M10 SLM-assisted conflict resolution, 15 December 2026

20/20 tasks implemented. Weight 10%. Cumulative implementation weight
65%. The acceptance check was generation of reviewable proposals while
preserving the original and agent workspaces.

| Task | Capability | Evidence |
|---|---|---|
| M10.01 | Conflict resolver | Verified M08 snapshot and three-way region plan |
| M10.02 | Conflict-specific prompts | Rule, explanation, region data and dependencies in the prompt |
| M10.03 | Generate candidate code | Local qwen2.5-coder:3b proposal for C08 |
| M10.04 | Preserve independent edits | Disjoint lines, adjacent additions and formatting-only changes |
| M10.05 | Multi-file resolution | Two-file candidate and cross-file C06 |
| M10.06 | Extract structured patches | JSON schema and server-owned region identifiers |
| M10.07 | Validate patch format | Reject extra fields, invalid code, markers and missing or repeated regions |
| M10.08 | Temporary workspace staging | Read-back in Windows Temp and cleanup check |
| M10.09 | Resolution explanations | Rationale displayed with an unverified label for model output |
| M10.10 | Original and candidate comparison | Paired full file views and unified diff |
| M10.11 | Alternative candidates | Distinct content IDs and two-choice browser flow |
| M10.12 | Bounded retries | Shared attempt limit with no inner HTTP retries |
| M10.13 | Test failure feedback | Optional reported failure in the verified prompt |
| M10.14 | Unresolved conflict handling | Exhaustion and incomplete scan cases |
| M10.15 | Manual intervention | Manual replacements and rationale in Edge |
| M10.16 | Model configuration | Configured local model, temperature, context and output limits |
| M10.17 | Resolution duration | Batch and per-attempt seconds |
| M10.18 | Attempt history | Tab history and exported JSON |
| M10.19 | Resolution Studio | Dashboard navigation, narrow layout and review controls |
| M10.20 | Candidate approval and rejection | Restaged hash check, stale decision refusal and review receipts |

M11 automated validation (8%) is next. M11 through M16 remain pending.
See [decisions](DECISIONS.md) for the limits of candidate review.

---

## Earlier records through M09

## M09 conflict context and reasoning, 15 December 2026

12/12 tasks implemented. Weight 5%. Cumulative implementation weight
55%. See the test report and decisions for the recording and model limits.

| Task | Capability | Evidence |
|---|---|---|
| M09.01 | Extract conflicting code sections | Span mapping and Unicode clipping |
| M09.02 | Original code context | Baseline excerpts from the verified capture |
| M09.03 | Both agents’ modifications | Paired snippets and explicit absent sides |
| M09.04 | Applied task objectives | Application manifest matches and unmatched edit case |
| M09.05 | AST evidence | Rule, scope, before and after hashes and source spans |
| M09.06 | Dependency relationships | Cross-file C06 and primary dependency edge |
| M09.07 | Relevant test retrieval | Verified test_sample.py with matching assertion |
| M09.08 | Context prioritization | Both sides retained under pressure |
| M09.09 | Context-window management | Byte estimate, reserved output and refusal case |
| M09.10 | Structured assessment prompt | Exact prompt preview and export |
| M09.11 | Machine-readable output | Strict three-field response and actual Ollama call |
| M09.12 | Record requests and responses | Full trace and tab-local history with verified Edge download |

The Phase I demonstration remains available. M10 through M16 remain
pending. The M08 remaining-roadmap table below is historical.

---

## Earlier records through M08

## M08 conflict detection engine, 15 December 2026

21/21 tasks implemented. Weight 8%. Cumulative implementation weight
50%. [Local Phase I materials](phase_one/README.md) are available for
owner review. An external release remains pending separate approval.

| Task | Capability | Evidence |
|---|---|---|
| M08.01 | Conflict rule engine | C01–C12 with deterministic output |
| M08.02 | Overlapping symbol detection | Function and method cases in both directions |
| M08.03 | Delete-modify detection | Removed symbol and edited class |
| M08.04 | Incompatible additions | New symbol, import and assignment collisions |
| M08.05 | Signature conflicts | Divergent contract and identical signature cases |
| M08.06 | Static dependency graph | Changed references, imports, aliases and methods |
| M08.07 | Dependency conflicts | Cross-file consumer, deleted provider and modified contract |
| M08.08 | Import conflicts | Independent and competing aliases |
| M08.09 | Variable conflicts | Live C08 example plus unpacked and subscript targets |
| M08.10 | Rename-reference heuristics | Old-name call and edited renamed symbol |
| M08.11 | Class structure conflicts | Divergent bases and independent methods |
| M08.12 | File-level conflicts | Deleted module, competing creation and reordered statements |
| M08.13 | Filter identical changes | Matched pairs and preserved body differences |
| M08.14 | Conflict severity | Three priorities with severity counts |
| M08.15 | Human-readable explanations | Rule explanations shown in Edge |
| M08.16 | Evidence and rule identifiers | Rule, evidence ID, fingerprints, locations and graph |
| M08.17 | Conflict visualization dashboard | Rendered two-sided evidence on wide and narrow displays |
| M08.18 | Conflict filtering | Search, severity, category and empty filter results |
| M08.19 | Positive and negative cases | Compatible, independent, overlapping and incomplete inputs |
| M08.20 | Automated rule tests | Pure tree tests plus disposable integration tests |
| M08.21 | Export conflict reports | Full JSON downloaded despite active filters and independently replayed |

### Remaining roadmap

| Milestone | Scope | Weight |
|---|---|---:|
| M09 | Conflict context and reasoning | 5% |
| M10 | SLM-assisted conflict resolution | 10% |
| M11 | Automated validation | 8% |
| M12 | Merge and rollback | 5% |
| M13 | Benchmark and experiment framework | 7% |
| M14 | Research analytics and evaluation | 6% |
| M15 | Integration, reliability and packaging | 5% |
| M16 | Documentation and final submission | 4% |

These milestones remain pending. M09 requires owner authorization.

---

## Earlier records through M07

## M07 structural change detection, 15 December 2026

19/19 tasks implemented against the master roadmap. Weight 7%.
Cumulative implementation 42%. Owner acceptance tracked separately.

| Task | Capability | Verification evidence |
|---|---|---|
| M07.01 | Compare baseline AST with Agent A | Temporary Agent A and verified Git content |
| M07.02 | Compare baseline AST with Agent B | Independent B comparison and unchanged baseline evidence |
| M07.03 | Added functions | New and asynchronous definitions |
| M07.04 | Deleted functions | Removed symbol and absent Python module |
| M07.05 | Modified functions | Function body edits |
| M07.06 | Class and method changes | Class, method and nested definitions |
| M07.07 | Function signature changes | Keyword-only parameter, annotations and body-only negative case |
| M07.08 | Variable changes | Typed assignments and scope separation |
| M07.09 | Import changes | Relative import target change |
| M07.10 | Inheritance changes | Base class changes |
| M07.11 | Changed function calls | Changed callees and repeated occurrences |
| M07.12 | Potential symbol renames | Unique class rename, ambiguous matches and edited negatives |
| M07.13 | Ignore formatting-only changes | Comments, whitespace and line endings |
| M07.14 | Identical agent modifications | One-to-one matches, independent edits and insertion order |
| M07.15 | Structured change records | Versioned report, hashes and stable repeat scan |
| M07.16 | Map changes to source | Before and after spans including decorators |
| M07.17 | Side-by-side change viewer | Edge desktop and narrow layouts |
| M07.18 | Filtering and search | Agent, category, matching pairs, search and pagination |
| M07.19 | Export change reports | Read back complete JSON with full source fields excluded |

See DECISIONS.md for matching assumptions and TEST_REPORT.md for scope.
The next milestone covers conflict rules and remains pending approval.

---

## Earlier records through M06

## M06 Python AST analysis, 15 December 2026

20/20 tasks implemented against the master roadmap. Weight 9%.
Cumulative implementation weight 35%. Owner acceptance tracked separately.

| Task | Capability | Evidence |
|---|---|---|
| M06.01 | Python source parser | Python 3.12 parser, empty source and non-execution sentinel |
| M06.02 | AST representations | Preorder records with typed literals and child references |
| M06.03 | Module-level definitions | Module flags and nested scope checks |
| M06.04 | Functions | Named and nested functions plus repeated names |
| M06.05 | Asynchronous functions | Async functions and methods distinguished |
| M06.06 | Classes and methods | Class, static method and nested function scopes |
| M06.07 | Variables and assignments | Unpacking, annotations, augmented and named assignments |
| M06.08 | Imports | Import nodes, relative module and alias metadata |
| M06.09 | Function signatures | Positional-only arguments, defaults, keyword-only values and return type |
| M06.10 | Decorators | Class and method decorators with lexical call scope |
| M06.11 | Return statements | Returned expressions including awaited calls |
| M06.12 | Function calls | Callees and enclosing definitions |
| M06.13 | Inheritance relationships | Generic base and metaclass expressions |
| M06.14 | Qualified symbol identifiers | File, class, method and duplicate suffix checks |
| M06.15 | Source locations | UTF-8 columns, lines and Edge highlighting |
| M06.16 | Structural fingerprints | Formatting stability, changed operators and escaped literal distinction |
| M06.17 | Invalid syntax handling | Parse errors, contextual errors and Edge diagnostics |
| M06.18 | Repository-wide AST indexing | Three workspaces, nested stub, edits, skips and omissions |
| M06.19 | Interactive AST tree explorer | Edge navigation, definition jump and narrow view |
| M06.20 | Structured AST export | Edge downloads and checks both JSON formats |

M07 structural comparison is outside this checkpoint. See TEST_REPORT.md
for isolated and live coverage. Historical entries below reflect prior scope.

---

## Earlier records through M05

## M05 implementation complete, 15 December 2026

20/20 tasks implemented. Weight 8%. Cumulative implementation 26%.
Owner approval remains separate. Browser status overrides are local.

| ID | Implemented capability | Verification scope |
|---|---|---|
| M05.01 | Reusable coding agent | Shared registry and worker exercised by both identities |
| M05.02 | Agent A | Live generation and confirmed local application |
| M05.03 | Agent B | Live generation and independent application |
| M05.04 | Task assignment | API, browser and duplicate submission |
| M05.05 | Repository context | Captured workspace identity and baseline bytes |
| M05.06 | Relevant file selection | Selected file inspection and source hash checks |
| M05.07 | Task-specific prompts | Persisted prompt and task-specific function names |
| M05.08 | Structured edit responses | Local model output and rejected paths |
| M05.09 | Apply to isolated workspaces | Confirmation, ownership, stale source and replay rejection |
| M05.10 | Multi-file edits | Two-file fixtures, failure rollback and abrupt exit |
| M05.11 | Independent execution | Separate outputs and unchanged baseline |
| M05.12 | Optional concurrent orchestration | Context overlap and serialized model access |
| M05.13 | Lifecycle | Real worker, stored outcomes and interrupted work |
| M05.14 | Activity logs | Application records and dashboard activity |
| M05.15 | Prompt and code retention | Stored inputs, responses and metrics after reload |
| M05.16 | Failure handling | Model fault, database acknowledgement loss, retained recovery |
| M05.17 | Cancellation | Waiting and in-flight cancellation, discarded late response |
| M05.18 | File authorization | Replacement, short alias, hard link, junction and traversal tests |
| M05.19 | Controlled scenarios | Five paired fixtures plus two live task types |
| M05.20 | Fixture demonstration | Edge replay, JSON download, digest and file equivalence |

M06 is gated on owner approval. See TEST_REPORT.md for the exact boundaries
of the tests and HANDOVER.md for the continuation prompt.

---

## Archived checkpoints

The following records are historical. The entry above is current.

## M05 evidence for owner review, 15 December 2026

| Tasks | Implementation and evidence | Remaining scope |
|---|---|---|
| M05.01-04 | Registered A/B identities and independent tasks exercised through API and Edge | Owner review |
| M05.05-08 | Context selection, prompts, stored inputs and structured edits exercised with local Qwen | Broader repository sizes and model variability |
| M05.09-10 | Confirmed create, modify, delete and multi-file rollback tested in disposable workspaces | Multi-file tests used controlled fixtures |
| M05.11-12 | Genuine independent edits and opt-in two-worker scheduling tested | No parallel inference claim |
| M05.13-17 | Status, persisted results, prompt/metrics, activity records, duplicate rejection, cancellation and failure paths exercised | Injected failures, no real model outage |
| M05.18 | Path restrictions, ownership, stale source, links and competing recovery tested | Partial. External filesystem races and abrupt process termination remain risks |
| M05.19 | Same-line divergent assignments and independent function proposals exercised with live local inference | Partial. Small controlled sample, no research benchmark |
| M05.20 | Repeatable in-browser fixture preview and isolated two-file backend fixture runs | Partial. Preview is illustrative. Full fixture runs use the opt-in test harness |

Milestone closure remains pending. Review whether wider scenarios and
fault coverage are required for acceptance. Preserve M03/M04 open items.
M06 is outside the current scope.

## Previous roadmap snapshots

## M05.09-11 integration evidence (15 December 2026)

Confirmed stored-proposal API, multi-file fixture rollback and independent
live single-file changes verified. Pending broader scenarios, concurrent
orchestration, browser acceptance, final review and approval.

## Recovery prerequisite for M05.09 (15 December 2026)

Configured reset validation and nested commit integration passed isolated
acceptance. Continue with transaction reconciliation and confirmed file
application. The ordered M05 task list below remains in force.

## Milestone 05 - Multi-agent coding framework (15 December 2026)

Weight 8%, target 26% cumulative. The accepted aggregate is 8/20.
The handover does not establish a full task-by-task acceptance mapping.
These are source observations and remaining acceptance requirements.

| IDs | Scope | Evidence or remaining work |
|---|---|---|
| M05.01-03 | Reusable agent, A and B | base_agent.py and registry.py present |
| M05.04-06 | Tasks, context, file selection | task_database.py, context_builder.py and generation API present |
| M05.07-08 | Task prompts and structured responses | prompt_builder.py and edit_parser.py present |
| M05.09-10 | Isolated application and multi-file changes | Partial service. Complete recovery, API and rollback tests |
| M05.11-12 | Independent and optional concurrent execution | Verify separate workspaces with serialized local inference |
| M05.13-17 | Lifecycle, activity, prompt/code records, failure, cancellation | Partial task worker, lifecycle, result storage and routes. Verify persistence and failure paths |
| M05.18 | File authorization | Partial. Validate storage, links and isolation across mutation paths |
| M05.19-20 | Controlled scenarios and reproducible fixtures | Pending. Label fixture output separately from inference |

5.12P.3 is a recovery substep. It does not certify M05.12. Continue with
5.12P.4. Before M06, require genuine SLM-driven independent changes from
the same baseline, dashboard/browser acceptance, regression, updated
handover and user approval.

## Historical record through M04

This document records the implemented portion of the master roadmap.
The master development plan remains authoritative for future milestones.

## Milestone 01 - Environment and Foundation

Weight: 3%
Implementation: 12/12 tasks.

## Milestone 02 - Application Dashboard

Weight: 5%
Implementation: 16/16 tasks.

## Milestone 03 - Repository and Workspace Management

Weight: 5%
Cumulative implementation target: 13%.

| Task ID | Implementation | Status |
|---|---|---|
| M03.01 | Import local Python projects | Implemented |
| M03.02 | Import ZIP repositories | Implemented |
| M03.03 | Clone supported Git repositories | Implemented |
| M03.04 | Initialize Git version control | Implemented |
| M03.05 | Capture immutable baseline snapshot | Implemented |
| M03.06 | Create Agent A isolated workspace | Implemented |
| M03.07 | Create Agent B isolated workspace | Implemented |
| M03.08 | Repository file explorer | Implemented |
| M03.09 | Track file additions | Implemented |
| M03.10 | Track file modifications | Implemented |
| M03.11 | Track file deletions and renames | Implemented |
| M03.12 | Generate textual code differences | Implemented |
| M03.13 | Save independent agent commits | Implemented |
| M03.14 | Workspace reset functionality | Implemented |
| M03.15 | Protect original repository | Implemented |
| M03.16 | Validate file paths and restrict workspace access | Implemented |

## Acceptance status

Implementation complete.
Final acceptance evidence and security edge cases remain outstanding.

## M04 Completion Record

Milestone 04 - Local SLM Integration
Weight: 5%
Cumulative implementation: 18%
Implementation: 15/15 tasks.
Acceptance suite: 29/29 passed.

| Task ID | Implementation | Status |
|---|---|---|
| M04.01 | Inspect laptop hardware | Verified |
| M04.02 | Download and install Ollama | Verified |
| M04.03 | Download suitable Qwen2.5-Coder model | Verified |
| M04.04 | Verify local inference | Verified |
| M04.05 | Implement model API client | Verified |
| M04.06 | Create reusable prompt templates | Verified |
| M04.07 | Configure model temperature | Verified |
| M04.08 | Configure context and output limits | Verified |
| M04.09 | Extract structured model responses | Verified |
| M04.10 | Handle malformed responses | Verified |
| M04.11 | Implement timeout and retry handling | Verified |
| M04.12 | Track inference duration | Verified |
| M04.13 | Track token usage | Verified |
| M04.14 | Model selection interface | Implemented |
| M04.15 | Connection health checks | Verified |
