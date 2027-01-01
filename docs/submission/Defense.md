# Five-minute demonstration and viva

Use [Defense.pdf](Defense.pdf) full screen. Open the restricted session with `scripts\Demo_Windows.bat` before presenting. The two visible modules are intentional. Keep [the six-page pilot tables](../../research/metrics/M14-pilot.pdf) available if the browser fails. The examples use fixed files. Introduce them as replayable cases.

| Time | Show | Suggested narration |
|---|---|---|
| 0:00 to 0:40 | Slides 1 and 2 | Can a clean merge break a program? One agent renames a function and the other adds an import of its old name. |
| 0:40 to 1:20 | Slide 3 | The project keeps an original and two working copies. Each agent proposes edits. A person reviews the file before applying it. |
| 1:20 to 2:30 | Reports, Demo · Broken import, Generate report | Here are the three snapshots. The edits are in separate files. Follow C09 from the caller to the renamed provider. Git sees no overlapping lines. |
| 2:30 to 3:10 | Overlapping changes and Independent changes | Generate each in turn. The first changes the same expression. The second gives a control where both methods accept the pair. Download the report and point out the snapshot. |
| 3:10 to 4:10 | Research Analytics, dependency | These ten variants explain the entire gap. The labels received blind AI review. There is no human verification yet. |
| 4:10 to 4:45 | Failures only, then slide 6 | Every response compiled. In the assisted dependency attempts the provider was renamed but the caller was missing. Compilation alone missed the problem. |
| 4:45 to 5:00 | Slide 9 | The next test needs independent human labels, new repositories and predefined behavioral tests. |

If asked about the live model, explain the separate port 8000 walkthrough in [the user manual](Manual.md). Do not present a fixed example as a live generation. Stop the restricted server with Ctrl+C.

## Viva questions and answers

1. **What is the contribution?** The application links competing Python changes to reviewable structural evidence and records separate measures for detection, proposed resolutions and acceptance.
2. **Why use a baseline?** Both edit sets share a known parent. Without it, a difference between agents cannot reliably be attributed to either task.
3. **What is an AST?** It is a tree of language constructs such as functions, imports and expressions. It lets us compare definitions without treating every formatting change as a new behavior.
4. **Why keep Git?** It captures versions and supplies a reproducible text comparison. The structural detector adds signals about references across files.
5. **Does C09 prove a runtime failure?** It flags a possible rename with a competing reference. Aliasing and dynamic lookup can change what happens at runtime.
6. **Can both agents run together?** They have isolated workspaces. Preparation can overlap. A lock serializes local inference to bound contention.
7. **How are edits protected?** The managed baseline is read-only. A reviewed proposal targets one workspace. Path and source checks precede application. Recovery records support interruption handling.
8. **Why did Git get 83.3%?** Forty true positives and ten true negatives give 50 correct out of 60. Ten dependency cases were false negatives.
9. **Does perfect kappa prove correctness?** No. It describes agreement between the original and AI review after adjusting for expected agreement. Both can share a mistake.
10. **Why only eight responses?** Two selected cases, two methods and two seeds tested the paired workflow. Only two distinct tasks were sampled.
11. **Did AST assistance improve repairs?** It had zero full passes against two without assistance. This sample cannot rank methods generally.
12. **What is the difference between an AST match and a behavior test?** A match compares structure with a reference. A test checks specified behavior on selected inputs. Different trees may implement the same behavior.
13. **How were candidates executed?** A separate one-time restricted Docker study assessed the eight approved archived responses. Current application checks are static. Authorization has expired.
14. **How do you reproduce the report?** Verify the pinned archive, regenerate the evidence offline and compare its hashes. This checks calculations using recorded outcomes.
15. **What would make the evaluation stronger?** Independent human adjudication, a larger held-out corpus across repositories, prospectively specified probes and uncertainty estimates grouped by project.
16. **What remains before release?** Human verification, formal evaluation, owner acceptance, institution-specific submission details and explicit publication authorization remain separate.
