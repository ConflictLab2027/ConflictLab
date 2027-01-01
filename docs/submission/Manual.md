# Conflict Lab user manual

## Choose the right session

Start in the project root with [the Windows guide](../../WINDOWS.md). The ZIP contains an independent installation with no saved projects. To continue a project created in PyCharm, use the original installation. Do not start a second backend on the same database.

| Goal | Launcher | First page |
|---|---|---|
| Present fixed examples without Ollama | `scripts\Demo_Windows.bat` | [Reports](http://127.0.0.1:8015/?demo=1#reports) |
| Work with your own Python project | `scripts\Start_Windows.bat` | [Overview](http://127.0.0.1:8000/) |

In PyCharm, use the conflictlab interpreter. Open Terminal in the project root, enter `uvicorn backend.main:app --host 127.0.0.1 --port 8000` and keep the terminal open. End a session with Ctrl+C after tasks finish. For a first presentation, use the [five-minute demo](Defense.md).

## A two-agent walkthrough

Use a disposable teaching example. Keep credentials and private data out of imported folders, prompts and exports. This exercise requires no Git commit, merge or execution of generated code.

1. On **Overview**, check project and experiment counts. For findings, open a specific project in **Conflict Center**. A missing global count does not mean zero conflicts.
2. In **Environment Health**, check FastAPI, SQLite and Ollama. For model proposals, verify that the configured model is installed. The default is qwen2.5-coder:3b. For a disconnected service, check that Ollama is running locally and compare the model name with `ollama list`. The initial agent card can lack a model name before generation.
3. On **Projects**, create a Python project with two agents and a unique name such as Cart demo. Select it. If you already imported the cart, use the existing project and continue at step 6.
4. Create a separate folder called ShoppingCartDemo outside Conflict Lab. Save these lines in a plain text file named `shopping_cart.py`. Show file extensions in Explorer and check the file does not end in .txt.

```python
def calculate_total(price, quantity):
    total = price * quantity
    return total


def display_bill(price, quantity):
    total = calculate_total(price, quantity)
    print("Total amount:", total)


display_bill(100, 2)
```

5. Choose **Import Local Project** and provide the full folder path. ZIP and Git imports are alternatives for approved sources. A local folder is sufficient here. Check for one Python file, a captured baseline and read-only protection. Use **Verify Baseline** and **Verify Protection** if unsure. Stop on a mismatch. Create Agent A Workspace and then Agent B Workspace. Both should show ready with the same baseline commit.
6. In **Code Workspace**, change Scratch Workspace to Original Repository. Select shopping_cart.py. Multiplying 100 by 2 gives 200. Compare each agent copy using the same menu. Scratch edits do not change the project.
7. On **AI Agents**, check the active project and enter one instruction per card. Keep Controlled scenarios closed for a model run.

   **A** Change only the body of calculate_total in shopping_cart.py. Apply a 10% discount to price times quantity. Keep the signature, display_bill and final call intact. For 100 and 2 the result should be 180.

   **B** Change only the body of calculate_total in shopping_cart.py. Add 18% GST to price times quantity. Keep the signature, display_bill and final call intact. For 100 and 2 the result should be 236.

8. Click **Preview context** for each agent and confirm the intended file. Click **Start agent** on A. A completed generation is a stored proposal. Expand **MODIFY | shopping_cart.py** and inspect the entire replacement. Reject unrelated changes, new imports, calls or missing functions. Check that the multiplier is equivalent to 0.90. Stop and revise the task if the result is wrong. Do not paste generated code into a terminal.
9. Only when you approve the complete edit, tick the approval box and choose **Apply changes**. Confirm one applied file and inspect the agent copy. Repeat for B, expecting a multiplier equivalent to 1.18. The expected totals are arithmetic examples. This walkthrough does not execute generated files. Agents have separate histories. The worker serializes model calls even if both tasks are submitted. **Stop** requests cancellation. Check terminal status before retrying.
10. In **AST Explorer**, select Original and refresh the index. Select the file and calculate_total. Compare the node and source with Agent A and Agent B. **Export index** captures the inventory and **Export AST JSON** captures the file tree.
11. In **Structural Changes**, click **Compare both agents**. Inspect the function body changes against the original. Use Previous and Next to navigate. Export the report. If a side is empty, check its applied count and selected project.
12. In **Conflict Center**, click **Detect conflicts**. Search for calculate_total. Inspect both versions, severity, rule, evidence and any linked dependency. Use **Export JSON**. The two intended changes overlap. The actual finding depends on the files applied. If a scan is incomplete, review the issues before treating it as clear.
13. In **Resolution Studio**, scan the current workspaces and **Prepare preview**. Read the task requirements and evidence. A reviewer must decide whether tax applies before or after discount and specify rounding. With tax on the discounted price and no intermediate rounding, 200 x 0.90 x 1.18 gives 212.40. This is one possible business rule. Enter the intended policy as feedback. Inspect a manual candidate or request a model candidate. Review and export a decision before leaving this screen. Approval here records a decision.
14. In **Validation Center**, select an approved candidate or **Load exported review**. Inspect replacements. For a definition check enter `shopping_cart.py::calculate_total` and choose **Run static checks**. This checks the definition, not the value 212.40. Read failures and skipped checks. Runtime execution remains disabled.
15. In **Merge Manager**, check the selected inputs before **Preview combination**. Review any blockers and history. Stop at preview. No live integration write or rollback is enabled. Keep review exports separately from project backups.
16. In **Reports**, select the project, generate a report and save JSON. Recreate the report after any change. Exports can include source text. Review them before sharing.

## Research and system screens

- **Experiment Lab** runs separate benchmark cases. Select the dependency group, two repetitions and detection only. Choose **Run pilot** and **Download JSON**. New runs have their own identifiers. Preserve the archived study. Optional paired generation needs the local model.
- **Research Analytics** reads the archived pilot. Filter to dependency and inspect the disagreements. Use Failures only to inspect unsuccessful repairs. The family comparison remains global. Print tables or download evidence. The historical behavioral run cannot be repeated under the existing authorization.
- **Project Roadmap** records implementation separately from verification. Changes to task dropdowns are local to this browser. Reset statuses clears those overrides. It does not restore source files.
- **Activity Logs** helps correlate events with tasks. Check the time and project before diagnosing a failure. **Settings** shows configuration. Review local settings without sharing secrets. Return to **Environment Health** to check resource pressure.

## When something goes wrong

| Symptom | First check |
|---|---|
| Empty main.py | Switch away from Scratch Workspace. |
| No Python source files | Inspect the actual file extension and selected folder. |
| Proposal says completed with zero applied files | Expand the proposed file and decide whether to approve. |
| Conflict scan has no results | Verify both edits in Code Workspace, remove filters and rescan. |
| Model timed out | Wait for the terminal task state, check memory and model health, then try one task. |
| Stale evidence or a changed baseline | Stop, verify the baseline, and regenerate the evidence from the correct workspace. |
| Recovery required | Preserve files and application logs. Do not reset or delete workspaces. Consult the developer guide. |
| Address already in use | Reopen the existing app. For an independent installation use a separate storage root and port. |

For trusted offline backup and restore, follow [Windows operations](../../WINDOWS.md). Never restore over live storage.
