# ConflictLab | Phase I demonstration

15 December 2026 · Local engineering review · M01 through M08

Two local agents edited independent copies of a one-line Python module.
The original assignment set `value` to 1. Agent A chose the requested
value 12 and Agent B chose 27. Conflict Center identified competing writes
to the same symbol and assigned medium review priority.

[Open the conflict report](conflicts.json) · [Review both edits](changes.json) ·
[Read the task log](tasks.json) · [See verification scope](../TEST_REPORT.md)

![Conflict Center showing the C08 finding and two fingerprint trails](review.png)

## Evidence from the live run

A disposable project was created through FastAPI, imported from a local
directory and provisioned with separate Git workspaces. The Edge test
submitted both tasks to the actual worker, checked the proposed text,
confirmed each edit independently and inspected the applied files.
The test server used a private loopback port and a temporary SQLite database.
The local model was `qwen2.5-coder:3b`. No generated code ran.

| Version | Assignment | Model wall time | AST and full source |
|---|---|---:|---|
| Baseline | `value = 1` | — | [Original](original.json) |
| Agent A | `value = 12` | 3.482 s | [Agent A](agent_a.json) |
| Agent B | `value = 27` | 0.807 s | [Agent B](agent_b.json) |

Each generation recorded 404 input and 58 output tokens. Timings are
individual measurements. The exported AST documents contain the exact
sample.py text in the source field. In this case the target is an assignment,
so the named class and function list is empty. Select Assign to see the
target, value and source location.

![Agent B assignment in the interactive AST Explorer](ast.png)

![Structural Changes comparing Agent A with the original](comparison.png)

The task log contains selected database fields. The comparison and conflict
downloads retain both agents' evidence. Their baseline commit must match.
Compare each change's after fingerprint with the corresponding finding and
the Assign node in the agent's AST. Check the before fingerprint against
the original. [The checksum list](SHA256SUMS.txt) covers the nine captured
artifacts. A repeat run may have different Git IDs and timings.

## System architecture

```mermaid
flowchart LR
    UI[Browser dashboard] --> API[Local FastAPI]
    API --> DB[(SQLite)]
    API --> Git[Verified baseline commit]
    API --> Jobs[Agent worker]
    Jobs --> Model[Local Ollama]
    Jobs --> Review[Validated proposals and separate approvals]
    Review --> A[Agent A workspace]
    Review --> B[Agent B workspace]
    Git --> Capture[Verified source capture]
    A --> Capture
    B --> Capture
    Capture --> AST[M06 Python ASTs]
    AST --> Changes[M07 structural comparison]
    Changes --> Rules[M08 rules and static references]
    Rules --> UI
    UI --> Files[Local JSON evidence]
```

```mermaid
sequenceDiagram
    participant Reviewer
    participant App as ConflictLab
    participant Model as Local model
    participant Agent as Independent workspaces
    Reviewer->>App: Import sample project and provision A and B
    loop Once per agent
        Reviewer->>App: Submit task
        App->>Model: Supply isolated context
        Model-->>App: Proposed edit
        App-->>Reviewer: Show validated proposal
        Reviewer->>App: Confirm this edit
        App->>Agent: Apply to the owning workspace
    end
    Reviewer->>App: Detect conflicts
    App->>Agent: Capture changed Python files
    App->>App: Compare with Git baseline and evaluate rules
    App-->>Reviewer: Return findings, locations and fingerprints
```

## Running the application

Use the project root on Windows, Git, the existing conflictlab Conda
environment with Python 3.12 and local Ollama serving qwen2.5-coder:3b.
For a separate authorized installation, the environment specification is
[environment.yml](../../environment.yml). The Conda creation command for a
new environment is `conda env create -f environment.yml`. No fresh
installation was performed for this review. The Edge tests also use Node
and Playwright. See the PowerShell environment block in the
[test report](../TEST_REPORT.md) for the tested runtime paths.

Run `scripts\Start_Windows.bat` from the project root to launch the
dashboard. Keep a single backend process and disable automatic reload.
Use a new disposable demo project, never an existing research workspace.
An import initializes Git and captures a baseline. The automated demo
below confines test commits to Windows Temp.

## Demonstration script

1. Open the two task records and show the separate workspace identities in
   the application. The original module contains only `value = 1`.
2. Explain that each instruction asks for a different value in the same
   assignment. Review each proposal and confirm only the expected edit.
   A and B retain different files and the original stays unchanged.
3. In AST Explorer, switch between Original, Agent A and Agent B. Select
   Assign and export each AST.
4. Open Structural Changes, choose Compare both agents and inspect the two
   assignment records. Export the report.
5. In Conflict Center choose Detect conflicts, filter by C08 and open the
   finding. Show the shared baseline hash and different result hashes.
   Export JSON and compare it with the structural report.
6. Explain the limits. This is one controlled live example. Independent
   edits and other categories are covered by automated fixtures. No
   automatic resolution, execution or benchmark accuracy is claimed.

For an automated reproduction, use the test report's Node paths and set
CONFLICTLAB_TEMP_GIT_TESTS, CONFLICTLAB_BROWSER_TEST and CONFLICTLAB_LIVE_TEST
to 1 in an isolated process. With approval for temporary test commits run
`python -B -m pytest -p no:cacheprovider -s tests/integration/test_conflicts_api.py::test_live_phase_one`.
Set CONFLICTLAB_KEEP_PHASE_ONE to 1 for a new evidence folder under Windows
Temp. The automated run does not overwrite these saved exports.

## Viva questions

**Why compare both agents with the same commit?** A common ancestor
distinguishes work each agent introduced from code both inherited.

**How are comments handled?** Structural fingerprints omit comments and
source positions. Raw file hashes still identify byte differences.

**Why can an AST miss a conflict?** Runtime dispatch, reflection, external
state and business requirements may change behavior without an obvious
syntactic clash. C12 calls for review. A clear scan is limited to these rules.

**What prevents a partial report from looking safe?** Missing or rejected
workspaces, skipped inputs and parse failures block the verdict. Size limit
failures return an error. Resolve the cause and rescan before interpretation.

**What remains?** M09–M12 cover context, resolution, merging and validation.
M13–M14 cover datasets and experiments. M15–M16 cover integration, packaging
and submission. See the [roadmap](../ROADMAP.md). Formal acceptance and an
authorized release are separate from this local evidence package.
