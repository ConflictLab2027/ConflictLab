# Merge Manager demonstration

**Can two changes work together when neither works alone?** In this
fixed project both agents fail the same test. Their combined edits pass.

This is a recorded run from an isolated Windows Temp project using real
Git, Docker Desktop, pytest and Edge. The normal dashboard stays in
preview mode. These inputs were authored for the experiment.

## 1. Show what changed

The original `sample.py` sets both x and y to 1. Agent A updates only
x. Agent B updates only y. The baseline test accepts a total of 2 for
backward compatibility and a total of 5 for the planned update.

| Version | x | y | Total | Test |
|---|---:|---:|---:|---|
| Original | 1 | 1 | 2 | Passed |
| Agent A | 2 | 1 | 3 | Failed |
| Agent B | 1 | 3 | 4 | Failed |
| Combined | 2 | 3 | 5 | Passed |

![The preview combines x and y in sample.py. Runtime tests are still pending.](preview.png)

There is one changed file. The fixed test and an unrelated Python file
remain unchanged. Static checks alone cannot approve this combination.

## 2. Compare the decision and test results

The first review recorded a rejection. A new preview and explicit
acceptance started four isolated test runs. Open [the receipt](receipt.json)
and compare `validation.checks` with `validation.runtime.results`.
Both agents regressed on `test_sample.py::test_pair`. The combination
passed. The server checked the project again before publishing the
integration commit.

![An accepted decision is recorded above the rejection and snapshot.](accepted.png)

The [merged ZIP](integration.zip) was downloaded before rollback. It
contains only the three project files. The accepted commit in
[history.json](history.json) has three parents, one for the prior
integration state and one for each captured agent file tree. These
agent snapshots belong to the integration repository. They do not
modify either agent's own Git history.

## 3. Show recovery

![A new rollback commit appears above the original decisions.](rollback.png)

In [the version history](history.json), compare the first and last
`tree` values. They match, while the accepted tree differs. The rollback
commit points back to the merge, preserving the decision trail.
The original project and both agent versions retained their contents.
The old download is evidence of the accepted state. The current export
endpoint refuses that stale commit after rollback.

This example tests integration and recovery. It does not establish
accuracy on other conflicts or authorize real repository writes.
