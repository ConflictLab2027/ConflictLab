# Conflict Lab - Architectural Decisions

## M16 documentation and final submission | 16 December 2026

**22/22 local deliverables. 288 implementation items through M16. Weighted implementation 100%. Human verification, formal acceptance and publication pending.**

1. Track 288 implemented items independently of verification and approval. Include M01's 12 fixed items in the implementation total. The verified dropdown count has 276 editable rows. Preserve prior local choices. Replace the obsolete Overview engine placeholder with a link direction to project-level analysis.
2. Use a self-contained local source ZIP with an explicit documentation list, test sources, validation image sources and pinned research evidence. Keep personal data, development logs and internal histories out of the distribution. Retain the M15 ZIP. The distribution identifier changed to M16 while application version 0.1.0 stayed unchanged.
3. Deliver a printable report, diagrams and widescreen PDF slides with editable Python rendering source. No institutional template, byline or signature was assumed. Cite primary technical documentation and the local frozen study. Keep AI review distinct from independent human verification.
4. Distinguish source package reproducibility from experiment replication. Rebuilding archived evidence does not repeat inference or candidate execution. No changes were made to runtime approval, model configuration, integration controls, benchmark labels or scoring.

---

## Historical checkpoints through M15

## M15 reliability and distribution decisions • 15 December 2026

1. Retain the existing single-process FastAPI and SQLite design. Database and workspace schema initialization now occurs within the application lifespan. An operating-system lock next to the configured database coordinates the active backend and offline backup. A second owner cannot mark another server's active tasks as interrupted. Serve with lifespan enabled and a single worker. A remaining lock file does not imply an active owner.
2. Fresh systems create empty agent storage roots before recovery discovery. Do not silently recreate a missing registered agent directory. Startup resolves interrupted generation to failed or cancelled and leaves application recovery evidence for its existing recovery process.
3. Keep offline backups local, trusted and distinct from the software package. Snapshot SQLite through its backup API and verify database integrity, foreign keys, workspace identity and file hashes. Restore copies to a new path, rebases repository and agent registrations and checks again before publication. Reject linked files, hard-linked files, unresolved recovery and existing destinations. Failed operations can leave sensitive incomplete staging folders. Stop the backend and external writers first. The lock does not cover external editors. A separately retained receipt detects modification. No encryption, signing or concurrent live restore is implied.
4. Reuse Conflict Center and its snapshot digest for registered project reports. Run both detector methods on three fixed, pinned Python examples for demonstration. No user-supplied paths or executable candidate input enter the demo. Demo mode uses a temporary database, console logs, loopback binding and a server-side GET allowlist. A query string alone only changes the page layout.
5. Reject network-style paths and hard links on import, exclude SSH and AWS configuration directories and reject linked archives. Retain the existing bounded path and file access controls. This is local development software. Keep the normal app on loopback with trusted inputs. The checks are not an independent penetration test.
6. Coalesce expensive hardware and model health samples for up to two seconds from sampling start, keyed to model and installation settings. Recheck SQLite on every request. No conflict scan or workspace result is cached.
7. Deliver an unsigned Windows source ZIP. Build only from application and launcher files, local minified editor assets, third-party notices and selected research records. Archive members have stable metadata and SHA-256 entries. The external receipt covers the ZIP. Extract only trusted copies. Existing pinned dependencies are checked before launch. Creating a missing environment requires explicit `--install` and network access. No installation ran in this verification.
8. Preserve the M14 restrictions. The offline pilot viewer reads existing evidence and the package contains no routine for replaying model outputs. Generic Docker execution and live integration stay off. Owner release approval and human verification remain open.

---

## Earlier records through M14

## M14 evidence and execution decisions • 15 December 2026

1. Retain the existing label freeze and both M13 artifacts. Preserve blind human review and sign-off as separate pending decisions. No automatic relabeling.
2. Count each detection case once. Inconsistent repeats and incomplete predictions are unknown. Report coverage, descriptive Wilson intervals, sample variability and repeat observations. Template reuse restricts interpretation. Keep responses paired by case, method and seed.
3. The owner authorized one isolated behavioral assessment exclusively for the eight archived M13 responses. This approval has been consumed. Require source review and pinned hashes, no network, no host mounts, non-root disposable containers, resource and time limits and confirmed cleanup. See the [security log](M14_SECURITY.md) and [recorded inspections and tests](../research/results/m14-behavior.json). No persistent execution option was added.
4. Success requires the original combined check and both additional probes. Report the pass rate for tests, A, B, both tasks and structural matches separately. Distinguish exceptions in candidate tests from infrastructure failures. The probes were designed after inspecting outputs and only sample behavior.
5. Collect resource measurements on a separate replay because earlier runs lacked utilization samples. Exclude replay outputs from scoring. Separate Python process overhead, host CPU activity and Ollama model allocation. No replay-generated code was executed.
6. Use local read-only routes for pinned evidence and exclusive-create CLI exports. Reject digest mismatches. New static CLI comparisons do not inherit behavioral authorization, test outcomes or resource measurements. No migration or additional dependencies.
7. The [research record](../research/M14.md) covers all six questions. General claims require broader independent data, human verification and a separately approved protocol.

---

## Earlier records through M13

## M13 experimental design • 15 December 2026

- The owner approved a fresh blind AI reviewer. Supply only the shared rubric and anonymized scenario snapshots with tasks. Preserve the original labels, reviewer labels, justifications, confidence, flags, agreement, kappa and adjudication fields. Keep human approval pending. [Review record](../research/ground_truth/README.md).
- Use fixed Python repository snapshots for the benchmark. The v1 files pin ten examples in each of six families. Both methods receive the same edits. Runtime inputs are case IDs, repeat count, first seed and mode. No client-provided program, path or host is accepted.
- Standalone Git merge-file uses temporary files for nontrivial merges. Identity checks handle trivial files. The structural path uses the existing M06–M08 engines. Tool failures remain unclassified. Resolution adds only the observed structural evidence to an otherwise identical prompt. Compare paths, syntax and ASTs without importing candidate modules.
- Run paired inference on loopback only with a fixed local model. The web process shares the generation lock and permits one case per paired batch. The CLI permits larger serial batches. Browser results require download. CLI output is exclusive-create. No live project writes, database migration or new dependencies.
- Preserve pilot artifacts even where assisted inference underperformed. Preserve the original incomplete acceptance test and document an additive probe separately. Hash-check every fixed Docker input and never read model responses in the Docker test harness.
- [Study protocol](../research/experiments/protocol.md) and [CooperBench shortlist](../research/benchmarks/cooperbench.md) document sampling and external-validity constraints. This pilot supports engineering verification. It does not authorize publication or formal evaluation.

---

## Earlier records through M12

## M12 integration design on 15 December 2026

- Preserve the original and both agents. The owner selected separate
  managed integration storage. When enabled for testing, the service
  uses `workspaces_dir/integration/<repository UUID>`. Only the server
  derives this path. The integration repository is Git metadata only.
  It has no working checkout. Export the accepted tree as a ZIP.
  `INTEGRATION_ENABLED` and the regular Docker switch remain false.
- Use the existing shared commit lock and recovery guard. Verify the
  registered baseline commit, tag, tree, committed objects and original
  working files. Compare full scans to the M07 structural evidence.
  Clear scans use line-level three-way alignment. A conflict requires
  a confirmed M10 candidate, restaged from verified regions. Reject
  unclassified overlapping edits. The client cannot submit shell commands,
  destination paths or a precomputed successful validation report.
- Bound the full version to 128 files and 8 MiB. Limit Python to 64
  UTF-8 files without BOM, 256 KiB per file and 4 MiB per version. The
  reviewed-candidate path also inherits M10 and M11 limits. Unchanged
  non-Python assets are preserved byte for byte. Refuse changed non-Python
  files, protected paths, ambiguous names and oversized snapshots.
  Runtime testing covers the Python snapshot and the available image
  dependencies. External data and dependencies may need a separate design.
- POST operations under `/api/merge/project/{project_id}` include
  `preview`, `decision`, `rollback` and `export`. GET `history` returns
  the current first-parent timeline. Decisions require confirmation,
  current plan digest and expected integration head. Recompute the M11
  report outside the lock for acceptance and recheck the complete
  sources under the lock before publication. A failed candidate is
  blocked. An explicit rejection records the same tree as before.
- Create an immutable baseline snapshot and two agent snapshot commits
  within the integration repository. The acceptance commit has three
  parents, the prior integration state and the two agent snapshots.
  It records the baseline, plan, candidate and validation digests.
  The per-agent parents represent verified file trees, not references
  into the original agents' independent Git stores.
- Read back the trees and verify manifests. Publish through a single
  compare-and-swap update of `refs/heads/integration`. A failure before
  publication can leave unreachable Git objects. A lost acknowledgment
  requires a history refresh. Old head requests cannot publish twice.
  Rollback adds a new commit restoring the exact prior tree. Only one
  integration may be active against the immutable baseline. Roll it
  back before replacement. Only the current accepted head is exportable.
- Before any activation, separately review authentication, consent,
  application access to local Git storage, untrusted test evidence and
  recovery from filesystem failures. The lock coordinates this backend
  process. It cannot prevent external edits. A downloaded archive or
  receipt grants no future write authority.

---

## Earlier records through M11

## M11.11 controlled exception on 15 December 2026

The owner approved one controlled Docker experiment with genuine Ollama
integer assignments. This exception is spent. It did not change the
general prohibition on arbitrary model-code execution.

- Restrict the experiment to a disposable Windows Temp lab and a single
  Docker validation batch. Use the already reviewed Linux image by ID.
  Validate all four source sets before testing, then check the exact
  serialized payload again before each container starts.
- Permit only sample.py with a single assignment of 1 for baseline,
  12 for Agent A, and 27 for Agent B and candidate, with an optional
  final line ending. Require the identical fixed test_sample.py in
  every version. Reject extra files or text. No model-generated tests.
- The fixture accepts 1 or 27 for backward compatibility. The task
  specifically requires 27. The target was supplied to the resolver.
  Passing demonstrates enforcement on this example and does not
  establish the reliability of a model or safety of arbitrary code.
- Leave the application settings unchanged. The temporary review
  receipt and passing evidence authorize no merge. The harness was
  process-local and is not an application endpoint or opt-in to rerun.

---

## Earlier M11 verification records

## M11 Docker test boundary on 15 December 2026

- Use the local Docker Desktop Linux engine through its named pipe.
  The dedicated build context contained the image recipe, ignore rules
  and Python guest runner. The project root was excluded. The image
  stayed local. Its immutable ID is in [Docker setup](DOCKER_SETUP.md).
- Real test containers are opt-in. The per-process pytest fixture checks
  the image ID, OS, user, entry point and absence of image volumes. It
  checks the actual container configuration before startup and verifies
  removal of test container IDs. No application setting reads the opt-in.
- The API and Edge fixtures restrict the complete set of source files
  and exact contents for all four versions before container execution.
  The baseline and both agent inputs are fixed. The candidate can only
  be the approved 12 or 27 example. The probes for runtime restrictions,
  timeout and output limits are separate authored tests.
- A line beginning with `pytest ` in task criteria must name an ID in
  the displayed baseline discovery list. Run the entire suite. Compare
  the requested ID and all its parameterized cases after execution.
  A selector never becomes a command argument. Require a pass on both
  the baseline and candidate. A selected ID missing from every version
  still blocks acceptance. Rebuild the capture after a runtime batch
  so a changed workspace cannot receive a current passing report.
- The reviewed image ran fixed code successfully. Container restrictions
  and report hashes do not prove a hostile test process is trustworthy.
  Guest pytest output can be affected by code in that process. Engine
  failure during cleanup was simulated only. Neither untrusted runtime
  activation nor merge is authorized by this checkpoint.

---

## Earlier M11 static checkpoint

## M11 static checks and disabled Docker transport, 15 December 2026

- POST `/api/validation/project/{project_id}/check` requires an explicit
  approved review with strict confirmation, current snapshot, plan hash,
  candidate ID and exact patch. Rebuild the captured sources and restage
  the patch. A changed digest rejects the request. Approval is an
  assertion from the local reviewer. Exported JSON is untrusted and
  carries no durable authority. No authentication or receipt signing
  was added. Protect the runtime endpoint separately before activation.
- Reconstruct four Python-only versions in memory from verified baseline
  Git content, agent edits and reviewed replacements. Cap at 64 paths,
  256 KiB per file, 2 MiB baseline and 4 MiB per version. Other resources,
  environment files and project dependencies are excluded. Projects
  needing fixtures or external packages can require a separate test image.
- Detect direct class and function definitions, duplicate names,
  declaration kind changes, missing baseline assignments and modules.
  Inspect named test files, common pytest functions, Test classes and
  TestCase methods. Changes to these test files or conftest.py block
  runtime eligibility. Static discovery can miss dynamic tests, aliases,
  fixtures, nested declarations or indirect imports. A deliberate rename
  or API removal may require manual review.
- Up to 12 declarative criteria compare definition presence or direct
  module assignments to JSON scalar literals. Equality is type-sensitive.
  Expressions, dynamic rebinding and control flow are outside this check.
  A match describes a source pattern. It does not establish behavior.
- Report static failures, unmet criteria, possible regressions and
  missing evidence separately. Eligibility requires complete runtime
  results, the same nonempty test ID set across four comparable runs,
  and clean baseline and candidate results. Individual agent failures
  are comparison evidence. A candidate may repair an agent failure.
  Missing, skipped or failing candidate tests block acceptance. No
  current report can authorize a merge. M12 must independently recheck
  the inputs, criteria and final combined version.
- Docker execution is gated off in source with an empty image ID. The
  prepared transport targets the local Windows Linux-engine pipe, with
  a private CLI configuration and an environment allowlist. Each version
  would receive Python text via stdin in its own non-root container.
  The proposed restrictions include no host mounts, no external network,
  a read-only root, temporary working storage and CPU, PID, memory and
  output limits. The host enforces a per-version timeout, default 120 s.
  Only the returned container ID is used for cleanup. Engine loss or an
  interrupted create can leave resources behind. Verify on Docker first.
- Test reports from within an untrusted process can be misleading.
  Digests support comparison, not authenticity. See the
  [readiness guide](DOCKER_SETUP.md) before deciding on activation.

---

## Earlier records through M10

## M10 candidate generation and review, 15 December 2026

- POST `/api/resolution/project/{project_id}/` operations are `preview`,
  `generate`, `manual` and `decision`. Each rebuilds the verified M07
  capture and checks the M08 snapshot. After preview, require the same
  plan hash and explicit confirmation. Review restages the patch and
  checks its content ID. Stale evidence returns 409. These checks apply
  at request time. A workspace can change during inference.
- Use complete scans only. The batch covers captured Python changes,
  including formatting-only files. Cap at 32 paths, 32 findings and
  24 editable regions. Three-way alignment is limited to 3,000 lines
  per file version. The server chooses paths. A patch contains one
  replacement per region and an explanation. Only a whole-file region
  with a missing agent side can request file absence.
- Keep disjoint edits outside the editable regions. Align nearby
  assignments and declarations to separate adjacent insertions. For
  unclassified overlaps, combine only distinct simple assignment
  insertions or refuse the batch. Broad regions, dependent edits,
  competing file additions and changes within one line need human review.
  Alignment cannot prove that both intentions survive.
- Reuse M09 task provenance and relevant tests for the first finding as
  space allows. Include optional user-reported failure text. Reserve
  output and margin using a conservative UTF-8 byte estimate. If the full
  regions exceed the budget, offer manual editing only.
- Use the shared generation lock and a loopback Ollama endpoint on
  port 11434. The model name must not contain `cloud`. Use a locally
  installed model. Request one or two distinct candidates. Cap each
  generation request at one to three attempts according to configuration,
  including invalid and duplicate outputs. Disable nested request retries.
  For alternatives raise temperature by 0.25 up to 1.
- Parse, syntax-check and read back a temporary overlay of affected
  Python files. Remove the temporary directory after staging. The overlay
  excludes unchanged dependencies and uses decoded source, so BOM and
  line endings can differ. The digest covers paths and candidate content.
  No import, test execution or application occurs.
- Keep review batches in tab memory with explicit JSON export. Receipts
  describe review decisions only. They provide no durable authorization
  for later execution or merge. No database schema or startup change
  is required for storage. Future validation must independently verify
  inputs and establish a safe execution boundary.

---

## Earlier records through M09

## M09 conflict context and reasoning, 15 December 2026

- M08 returns X-Conflict-Snapshot, the SHA-256 digest of the canonical
  detection report. The M08 JSON shape is unchanged. POST
  /api/reasoning/project/{project_id}/preview accepts finding_id and
  snapshot. POST /api/reasoning/project/{project_id}/run additionally
  requires request_hash and a strict boolean confirmed set to true.
  No user-supplied path, objective, model, prompt or source is accepted.
- Recompute M07 and M08 on each request. Reject partial reports, missing
  findings, a changed snapshot or changed request. This checks the capture
  at request time. Files may still change during inference. Verify again
  before any later action. An approval is tied to the inputs and can be
  repeated while those inputs are unchanged.
- Preserve each side's original and modified sections from that capture.
  Null represents an absent node or file. Include the finding, dependency
  evidence, hashes, both filenames, source spans and the latest matching
  applied task per path in the owning registered workspace. Require the
  current file digest to match its recorded result. This is attribution by
  matching content, not proof of authorship. Recreated identical bytes or
  a repeated deletion can be ambiguous.
- Rank baseline test_*.py and *_test.py files by module stem, then inspect
  up to six permitted Git-verified files of at most 64 KiB each. Prefer
  matching assertions and select up to three excerpts. Exclude blocked
  paths. This heuristic does not discover all tests, inspect agent-only
  test files or establish coverage. Retrieved tests are data only.
- Reserve the configured output tokens plus 256 for overhead. Budget input
  by UTF-8 bytes as a conservative estimate. Keep the rule, primary edge,
  both agents and original context together. Reduce excerpt and objective
  limits symmetrically before adding related references and tests. Report
  omissions. Refuse prompts that cannot fit. Display the exact prompt.
- Use the existing model and generation lock at temperature zero. Restrict
  the client to loopback Ollama on port 11434 and reject cloud-labelled
  models. The operator must use a trusted local model and daemon. The
  model receives untrusted source and task text. Require a JSON object
  with exactly three unique nonblank string fields named summary, risk and
  check. Schema validity cannot establish factual accuracy.
- Each returned run includes the request, timestamps, ID, status, model
  metrics, bounded raw output when available, validated assessment or error
  and a trace digest. SHA-256 uses sorted compact UTF-8 JSON excluding
  the corresponding digest field. Digests detect changes but are not
  signatures. Failed preflight checks generate no model trace.
- Automatic approval review rejected the proposed database initializer.
  No schema or startup persistence change was made. The tab retains up to
  ten returned traces and allows user-directed JSON export. Closing the
  page during a request or losing the connection may lose the output.
  Durable server history is outside this checkpoint.

---

## Earlier records through M08

## M08 conflict detection decisions, 15 December 2026

- GET /api/conflicts/project/{project_id} generates a fresh M07 report
  server-side. The endpoint accepts a validated project ID and uses the
  registered Git baseline. No supplied file path, source text or external
  report is trusted. Successful responses carry no-store caching policy.
- The conflictlab.conflicts.v1 report describes changed Python files only.
  An incomplete M07 capture yields incomplete with diagnostics and no
  findings. Limit or verification errors return a failed request. Clear
  means the current rules found no candidates. Review indicates candidates.
  The browser drops old results before a scan.
- Compare lexical definitions, module statements, assignment targets and
  import bindings. Suppress M07 identical record pairs. Divergent signatures
  take precedence over ordinary overlaps. Class fingerprints aggregate
  methods, so check actual class headers before raising C10. Divergent
  additions of a whole file or deletion versus modification use C11.
- C01 and C02 are competing function and method edits. C03 covers symbol
  removal versus editing. C04 covers incompatible new definitions and
  collisions across binding kinds. C05 covers competing signatures.
  C06 checks a changed consumer against a deleted provider or changed
  declaration. C07 compares local import bindings. C08 checks competing
  assignment targets. C09 reviews possible renames against edits and uses.
  C10 checks class structure. C11 also covers divergent changes to the
  same module statement or order. C12 flags potential behavioral impact
  when a changed consumer uses an edited implementation.
- The dependency graph is limited to changed Python inputs and references
  in the edited scope. It follows simple names, qualified calls, explicit
  aliases, relative imports and conventional self/cls calls. It does not
  perform type inference, full-project reachability, precise control flow,
  dynamic dispatch or wildcard import resolution. Repeated bindings and
  complex shadowing can produce false positives and false negatives.
  Severity reflects review priority and does not express probability.
- High priority applies to C03 through C07, C10 and C11. Medium applies to
  C01, C02, C08 and C09. Low applies to C12. Findings carry stable evidence
  IDs derived from the rule and evidence, before/after locations and hashes,
  and any dependency edge. Reports also carry baseline and file hashes.
  The export omits full source fields but can contain private names.
- In addition to M06/M07 bounds, limit each file to 5,000 dependency edges
  and 6 MiB of edge labels. Cap each scan at 10,000 edges, 1,000 findings
  and 6 MiB of estimated serialized evidence excluding metadata. An exceeded
  bound blocks the verdict. The UI allows 90 seconds per scan.
- No database change, model call during detection, external transmission,
  source execution or merge is required. The optional live browser test
  uses local inference for the preceding M05 generation step only.

---

## Earlier records through M07

## M07 structural comparison decisions, 15 December 2026

- GET /api/changes/project/{project_id}/structural returns a no-store
  conflictlab.structural.v1 report with baseline commit and manifest hash,
  per-agent files and records, partial status and identical pair count.
  The server resolves both workspaces. No user-supplied source path,
  persistent comparison table, dependency or migration is needed.
- Validate the manifest and each agent's baseline identity. Under the
  existing COMMIT_LOCK scan eligible Python files and capture changed
  agent bytes using scan digests. Read verified original content from
  the captured Git commit after releasing the lock. Reuse baseline bytes
  within a report. An external process can still change files during a
  scan. This is a bounded observation, not an atomic filesystem snapshot.
- Compare M06 fingerprints for changed .py and .pyi files. Byte-identical
  paths need no parsing. Equal ASTs count separately. Invalid syntax,
  unreadable files, omitted paths and rejected workspaces result in
  explicit diagnostics or a failed request. Do not infer deletions from
  an unavailable workspace or failed parse.
- Match definitions by path and lexical identity, with distinct component
  hashes for signatures and inheritance. A unique same-scope and same-kind
  removed/added pair with equal structure after excluding the name is a
  possible rename. This deliberately misses edited or cross-file moves.
  A Python file move appears as removal/addition in this view.
- Match assignments, imports and calls by scope and fingerprint, then
  by label in occurrence order. A lone unmatched call or import on each
  side can be paired as a modification. A module record captures surviving
  top-level statement reordering. Repeated expressions and shadowed
  definitions are heuristic. There is no runtime binding analysis.
- Compare each edit with its counterpart on the same path using kind,
  action, scope, structural hashes and baseline coordinates. Added
  expression records also use structural position. Pair once per occurrence.
  A shared signature can coexist with divergent bodies. Identical records
  are evidence for the next milestone, not a conflict-resolution decision.
- Reuse M06 per-file bounds. Per agent, examine up to 64 changed Python
  paths, 2 MiB combined baseline and agent inputs, 5,000 records per file
  and a 6 MiB serialized file-content budget plus diagnostics and metadata.
  Report any omissions. Only the structural request uses a 90-second
  dashboard timeout. The default stays at 15 seconds. Files are never run.
- Return mapped source for local review. Render it as text and strip full
  source fields from downloads. Preserve raw-byte hashes, locations and
  fingerprints for reproducibility. The report can still contain sensitive
  symbol names and expressions.

---

## Earlier records through M06

## M06 engineering decisions, 15 December 2026

- Use the existing Python 3.12 standard library. Parse in memory and compile
  the tree for contextual syntax validation only. Never import the target
  module or execute its code. This parser runs in the server process.
  Resource checks do not provide a process sandbox.
- Return conflictlab.ast.v1 JSON. Node IDs are per-file preorder offsets.
  Each node records its parent, field, optional sequence position and child
  references. Spans use one-based lines, zero-based UTF-8 byte columns and
  exclusive ends. Nodes without locations have a null span. Syntax error
  offsets follow Python's diagnostic convention.
- Scope tracks enclosing named definitions. IDs use a relative path,
  double colon and lexical chain. Repeated names get occurrence suffixes.
  Calls and inheritance are syntactic expressions. No runtime resolution,
  symbol matching across renames, data flow or semantic comparison is implied.
- Hash the decoded UTF-8 source without a leading BOM. Separately hash AST
  kinds, named fields, ordered children and typed values, excluding positions.
  Compare structural hashes only under the same schema and Python grammar.
  No dependency changes, database tables or persisted indexes were needed.
- GET /api/ast/project/{project_id}/index and /file accept workspace values
  original, agent_a and agent_b. The file route also needs path. Use existing
  access checks and COMMIT_LOCK around discovery and individual reads.
  Check identity and size before and after reading. Parse after releasing
  the lock. Index entries can reflect different times during edits.
- Accept UTF-8 .py and .pyi files up to 256 KiB. Limit a tree to 20,000
  nodes, depth 100, 14,000-bit integer literals and a combined detail and
  scope budget of 2,000,000 units. Index up to 512 candidates, 4 MiB of
  source, 180,000 nodes and a 4 MiB estimated symbol budget. Existing tree
  discovery limits still apply. Skipped files, omissions and invalid syntax
  make the index partial. A discovery failure can stop a scan entirely.
  Large scans may exceed the existing dashboard request timeout.

---

## Earlier records through M05

## M05 closure decisions, 15 December 2026

- M05.18 pins the identity of the workspace, parent directories, existing
  targets and staging directories. Revalidate identities and source hashes
  before writes and verify parents during rollback. A different object with
  the same bytes is still a replacement. Preserve uncertain evidence.
- A killed process can leave partial edits. Persist the applying row before
  mutation, retain the manifest and original bytes, and block new mutations
  on restart. A person must approve any manual recovery. No automatic
  destructive repair was added.
- M05.19 and M05.20 use a server-owned catalog. POST /api/agents/scenarios/run
  accepts only a scenario ID. No arbitrary paths, project identifiers or
  proposed code are accepted. The runner uses the production parser, preflight,
  staging and mutation routines on temporary data without changing live
  settings, DB records, Git history or the selected project.
- The fixture run bypasses registered-task persistence by design. Tests replay
  identical edits through that separate API on disposable Git and SQLite
  fixtures. Fixed cases cover separate files, separate lines, the same line,
  deletion versus modification, and two-file changes.
- Report format v1 excludes timestamps, temporary paths and random IDs.
  Use SHA-256 of sorted, compact JSON excluding report_sha256. This detects
  changes to an example and does not authenticate the report.
- Keep the single-process, trusted-localhost boundary. Identity and content
  rechecks reduce filesystem race exposure but do not provide OS-level
  isolation or guarantee atomicity against external writers.

---

## Archived checkpoints

The following records are historical. The entry above is current.

## Current M05 integration decisions, 15 December 2026

- Use a single backend process. One worker remains the default. Opt in to
  two through CONFLICTLAB_CONCURRENT_AGENTS. A shared lock serializes agent
  inference. Context collection and DB work can overlap another task's model
  call. The existing SLM lock also protects the playground.
- Cancellation is cooperative. Cancel queued work before generation and
  discard a late response after cancellation. An in-flight model request
  may continue until it returns or times out. Completed work cannot be
  cancelled. Application requires a separate explicit approval.
- Check the sole expected application directory and DB record before and
  after file mutation. Reject competing recovery records. Verify originals
  on rollback. Persist application activity with the final DB transition.
  On uncertain finalization, reconcile durable state or retain evidence.
- The application API accepts identity and confirmation only. The dashboard
  renders text safely, shows applied counts from DB records and disables
  replay. Generated source remains data. Syntax checks never execute it.
- The dashboard example is a fixed in-memory preview. Browser integration
  tests separately exercise the real backend with stored fixtures and
  genuine model responses. Never use fixture metrics as inference evidence.
- This remains a trusted-localhost, single-process prototype. Thread locks
  do not coordinate independent processes or stop an external writer.
  No schema migration, cloud inference or new package was required.

## Previous decisions

## Application confirmation and reconciliation (15 December 2026)

Keep generation records immutable. Report separate persisted application
status, omit private recovery paths and require current task ownership.
Pin application staging identity to configured storage. Verify it before
mutation, completion and cleanup. On an uncertain SQLite commit response
check the persisted commit and Git HEAD before deciding whether rollback
is safe. Preserve evidence for manual inspection on uncertain outcomes.

## 5.12P.4 and follow-up work - Configured storage and scoped reset (15 December 2026)

Only a canonical direct child of the configured agent directory may
qualify. Pin its device and file ID at creation. Require exactly one
matching discovered entry while authorized, including on nested guard
checks. Fail closed if it disappears. Recheck before restoration and
cleanup. Use the existing COMMIT_LOCK and restrict authorization to Git
work. Preserve backup evidence on ambiguous commit outcomes.

## M05 decisions through 5.12P.3 (15 December 2026)

- Bind a task to its agent and workspace. Use structured proposals,
  explicit confirmation, source checks and verified staging before edits.
  Preserve rollback evidence when an outcome is uncertain.
- Fail closed on database or discovery errors, interrupted applications,
  retained backups and emergency blocks. Retain evidence across restarts.
- The reset exception is thread-local, short-lived and bound to one
  directory path and filesystem identity. Nested authorization is forbidden.
  Retain both independent commit guards and the shared reentrant COMMIT_LOCK.
- At 5.12P.3 configured storage membership and reset integration remain
  pending. Application checks cannot guarantee isolation from external
  processes racing filesystem operations.

## Historical record through M04

## M03 decisions

### D-M03-01 - Repository ownership
One imported repository per application project.

### D-M03-02 - Supported repository sources
Local Python projects, ZIP archives and public GitHub HTTPS repositories.

### D-M03-03 - Baseline integrity
Git baseline commit, baseline tag and SHA-256 file manifest.
Baseline database records cannot be updated or deleted through normal SQL.

### D-M03-04 - Agent isolation
Separate physical directories, Git metadata and branches.
Agent A and Agent B begin from the same baseline.

### D-M03-05 - Change detection
File content hashes are compared against the original baseline.
Renames are inferred only from unique exact-content matches.

### D-M03-06 - Textual differences
Python difflib supports unified and side-by-side presentation.
Binary and unsupported text content are handled separately.

### D-M03-07 - Independent commits
Each agent maintains its own Git commit history and database records.

### D-M03-08 - Workspace reset
Reset restores baseline content while preserving commit history.
Explicit confirmation is required before discarding changes.

### D-M03-09 - Original protection
Original baseline files are marked read-only.
Imported projects cannot be deleted through the normal project API.

### D-M03-10 - Application startup
Run Uvicorn without automatic reload.
Workspace file changes must not trigger server restarts.

### D-M03-11 - Access restrictions
Reject traversal, restricted paths, invalid workspace identities,
hard-linked file access and linked managed storage.

## Known limitations

- Read-only attributes are not an OS-level security sandbox.
- Same-user processes may bypass file-level protection.
- Filesystem operations are not fully atomic.
- Crash recovery and transaction journaling require further work.
- Concurrent external file changes remain a risk.
- Windows short-name alias testing remains outstanding.
- Dedicated linked-directory rejection tests remain outstanding.
- Fresh-import automatic protection and deletion acceptance
  results have not yet been supplied.
- Git imports do not yet preserve complete upstream provenance.
- Rename detection does not infer edited renames.
- Local AI inference and research performance remain unvalidated.
- Application is intended for trusted localhost development.

## M04 Completion Record

- Use Qwen2.5-Coder 3B through local Ollama.
- Default temperature: 0.2.
- Default context: 4096 tokens.
- Default output limit: 1024 tokens.
- Per-request timeout: 300 seconds.
- Maximum transport retries: 2.
- Maximum structured-response attempts: 2.
- Serialize local inference to manage GPU resources.
- Require structured JSON containing code and explanation.
- Validate generated Python through AST parsing.
- Never automatically execute generated code.
- Expose model selection through the Settings playground.
- Record inference metrics in responses and application logs.
- No cloud model dependency.
