# M14 security log • 15 December 2026

**Authorization consumed. No further candidate execution is authorized.** The owner approved one evaluation of the eight reviewed responses already in M13 paired run `83cc0dc9171a4f9b8447395cc3edb367`. The separate resource replay is excluded. This action did not enable the application runner or live integration writes. No lasting execution option was added.

## Before starting

- Checked the [paired archive](../research/results/m13-paired.json) against SHA-256 `dd5f4701c74d9173fac95ceb2aa6a7d487f31d46e5f0a7f30fb9a3c540478f00` and the corpus against the existing v1 freeze. Verified the exact eight case/seed/method keys. Reviewed every returned Python file, combined test, added probe and runner source. Matched the UTF-8 response payloads to four explicit SHA-256 values before any start. Both seeds returned identical source within each case and method.
- Reviewed the wrapper and pinned the existing [Docker runner](../backend/validator/docker_runner.py) and [fixture](../tests/integration/test_validation_docker.py). The approved Linux image was `sha256:497b941c02e45e7ca6b1b54691f3e53f9a30508119d2ff42715a5880b805f6b9`. Its [Python entry point](../validation_image/runner.py) hashed to `efdf38021fc105cd4c8ca913f388c62af35ad01ca0ac82d2867356b87366a715`. A stopped preflight container was inspected and removed without starting a process.
- Before each of eight starts, inspected the actual container ID, state, image, entry point bytes and invocation, effective policy configuration, user, working directory, timeout and submitted snapshot. Any missing check would halt the evaluation. The fixture used a process-local test override and a fresh CLI configuration. The one-time wrapper was supplied in memory and is absent from the application and regression suite.

| Case and method | SHA-256 of each response at seeds 42 and 43 |
|---|---|
| 6d309fd33585 SLM only | `89520140ec3ea6d6ac7063cd91251d40baf5bb87a569dfdf1983ec50b0c99810` |
| 6d309fd33585 AST-assisted | `6b15fb1d5b384eecf7a2396b6e3115c064a8e5736caf51f6f04591a8b149ce9b` |
| c0e03e14de96 SLM only | `bb686ddff35b08a5abce5180135629f3b08a12e2f0b018b366d7236c35bcc190` |
| c0e03e14de96 AST-assisted | `3ed56f1af7d957159e41d4965e59abfbba80abc663696fa94b8bc2bba4bc1937` |

## Execution and cleanup

From 12:49:16 to 12:49:30 UTC, each approved response ran once in a separate container. UID and GID were 65532. Network mode was none. No host, volume or device mounts were attached. The root filesystem was read-only. Both scratch filesystems used 32 MiB noexec, nosuid and nodev tmpfs. Privileged mode was off. All capabilities were dropped and no-new-privileges was on. Limits were one CPU, 512 MiB RAM, no extra swap, 64 processes, 256 open files, 20 seconds per start and 65,536 bytes per output stream. No image pull was performed. Candidate snapshots and tests entered through stdin. They were not imported on the host.

| Observation | Count |
|---|---:|
| Containers started and confirmed removed | 8/8 |
| Successful test suites, exit 0 | 2 |
| Unsuccessful suites, exit 1 | 6 |
| Passed / failed individual checks | 10 / 14 |
| Timeouts | 0 |
| Runner or infrastructure failures | 0 |
| Observed policy violations | 0 |

Four arithmetic attempts failed assertions. The two assisted dependency attempts raised AttributeError when the checks called the missing audit.report function. Those errors are failed candidate checks. Each was recorded in the guest output. There were no retries. Each removal was verified by ID, followed by a fixture-wide check. The process-local overrides were restored. No original project or agent files were supplied or modified.

The [raw security and test record](../research/results/m14-behavior.json) has SHA-256 `ae04e82c73437a15f4d0e3511d87e1ae0b0f0c51db634a6198a22410fb165724`. It includes test text, inspected settings, container IDs, response hashes, results, exit codes, output, timestamps and cleanup. Monitoring covered enforced configuration, timeouts, output bounds, pytest outcomes and cleanup. It was not kernel-level auditing. There was no new independent audit of the entire Python or Docker supply chain.

The log supports offline verification. Re-execution, new responses, any expansion of scope or enabling a live runner requires fresh specific approval. Human verification and release remain pending.
