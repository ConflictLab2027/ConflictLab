# M11 validation demonstrations

## Controlled Ollama demonstration, 15 December 2026

Open [controlled.json](controlled.json) for the approved live run. In
this experiment the two local coding agents proposed the assignments
and the local resolver generated the candidate. The resolver received
the required value in advance. This tests the validation workflow.

| Version | Assignment | Target 27 | Existing pytest case |
|---|---:|---|---|
| Original | 1 | Mismatch | Passed |
| Agent A | 12 | Mismatch | Failed |
| Agent B | 27 | Match | Passed |
| Candidate | 27 | Match | Passed |

1. Compare `assignments` with the fixed test in `test_source`. It allows
   either the original value or the requested replacement.
2. Open `report.checks` to distinguish task compliance from compatibility.
   Find Agent A's exact failure under `report.runtime.results.agent_a.output`.
3. Compare `report.runtime.regressions`, `report.merge_eligible` and
   `review.merged`. The candidate satisfied the checks and no merge
   occurred. All four temporary containers were removed.

This run used four new containers and did not modify the original
or either agent file during validation. The runner is disabled in the
ordinary dashboard. The fixed examples below are separate runs.

---

## Earlier fixed-fixture demonstration

A syntactically valid change can still break a test. Both candidates in
this experiment passed static analysis. One failed in Docker.

The fixture uses one assignment in `sample.py` and one baseline test
in `test_sample.py`. The requirement allows either the old value or the
planned replacement.

```python
from sample import value

def test_value():
    assert value in (1, 27)
```

| Version | Value | Isolated pytest result |
|---|---:|---|
| Baseline | 1 | Passed |
| Agent A fixture | 12 | Failed |
| Agent B fixture | 27 | Passed |
| [Candidate that preserved the requirement](passed.json) | 27 | Passed |
| [Candidate that repeated the regression](failed.json) | 12 | Failed |

### Show the evidence

1. Open the two JSON reports. Compare `baseline_commit` and `plan_hash`.
   They match. Each candidate has a separate content ID.
2. Compare `static_passed` and `checks[0].states`. Both candidates were
   valid Python. The second candidate failed the same test as Agent A.
3. In the failing report open `runtime.results.candidate.output`. Pytest
   shows the exact assertion and observed value. The `feedback` field
   identifies the regression for the next review.
4. Compare `merge_eligible`. Only the passing fixture met the validation
   policy. Neither report was applied to a repository.

The two reports come from separate API requests, each running four
disposable containers on the local Docker Desktop engine. The inputs
were fixed in advance. These examples establish behavior on one fixture,
without measuring model accuracy or authorizing future code execution.
The `runtime.enabled` flag here describes the isolated test process only.
The regular application remains static-only. Use these files as evidence,
not as review inputs. Validation Center imports M10 review JSON.

For reproducibility see [the M11 test record](../TEST_REPORT.md)
and [Docker setup](../DOCKER_SETUP.md).
