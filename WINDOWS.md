# Conflict Lab • Windows installation and demonstration

This is the M16 local Windows source distribution. It includes the FastAPI application, browser scripts, local Monaco assets, the pinned research inputs, the [academic submission](docs/submission/README.md), pilot tables and the launcher scripts. Python, Git, Conda, model weights and Docker are external prerequisites or optional tools. The distribution contains no personal database or registered workspaces.

## Install or verify

1. Extract the entire ZIP into a new writable location such as `C:\Lab`. Open a terminal in the extracted `ConflictLab-M16` folder. Avoid synchronized folders and long paths. Keep this directory separate from any working installation.
2. Use Windows with Git on PATH and Anaconda or Miniconda. When the existing Python 3.12 environment named `conflictlab` is present, run `scripts\Setup_Windows.bat --verify`. It checks the pinned packages, Git, package manifest and pilot evidence without installing anything.
3. Only on a machine without the environment, run `scripts\Setup_Windows.bat --install` to create it and install requirements. This requires network access. The script will not replace or repair an existing environment. A mismatch stops verification. The delivered ZIP was tested with the existing environment. A new-machine dependency installation has not been tested.
4. Run `scripts\Demo_Windows.bat --smoke` for a self-terminating loopback test with temporary storage. During normal use, stop the server with Ctrl+C before shutting down the terminal. Avoid starting multiple backends for one database.

## Demonstrate without a model

Double-click **scripts\Demo_Windows.bat**. It opens [Reports](http://127.0.0.1:8015/?demo=1#reports). Temporary storage and a server-side allowlist restrict this launcher to fixed examples and archived analytics. Adding a query string to the normal backend only changes navigation. Use the dedicated launcher for the restricted session.

1. Select **Demo · Broken import**, then **Generate report**. Read the two agent tasks and compare the three Python snapshots. Git sees edits in separate files. AST flags the old name still imported after the rename.
2. Choose **Demo · Overlapping changes** and generate again. Both methods flag the return expression. Then choose **Demo · Independent changes** to see a compatible pair. Download JSON for a reproducible snapshot.
3. Open **Research Analytics**. Select the dependency family, inspect the differing decisions, then review the six unsuccessful attempts. Show the printed tables and download the evidence ZIP. The archived behavior results have a single-use security record. The demo never reruns model output.
4. Describe these as pilot results with AI-reviewed labels. Human verification is pending. Only two tasks received behavioral evaluation.

## Use the complete local application

Run `scripts\Start_Windows.bat` to start the standard local server. Its default address is [127.0.0.1:8000](http://127.0.0.1:8000/). Use `--port 8010` to select another free port or `--no-browser` to avoid automatic browser launch. In PyCharm, select the existing conflictlab interpreter and run `uvicorn backend.main:app --host 127.0.0.1 --port 8000` from the project root.

The ordinary server exposes local development capabilities. Keep it on loopback and use trusted inputs. The Reports page can also scan a selected project after import and provisioning of both agents. Project imports create managed Git history. Keep any demonstration limited to the fixed examples unless authorized. Local Ollama is optional for inference features. Live integration writes and unrestricted code execution remain disabled.

## Backup and restore

Stop the server and all writers first. A backup contains private source, SQLite data and managed Git histories. Keep it in a trusted, access-controlled location outside the application and retain the printed SHA-256 separately. Treat the backup as sensitive and unencrypted. Use a trusted local folder with an existing parent for each new destination. The receipt verifies integrity against the retained hash. It does not authenticate an unknown source.

In the active conflictlab environment, use these examples with your own new paths.

```powershell
python -B -m backend.maintenance backup "C:\Lab\backup-01"
python -B -m backend.maintenance restore "C:\Lab\backup-01" "C:\Lab\restored-01" --sha256 YOUR_SAVED_DIGEST
.\scripts\Start_Windows.bat --storage "C:\Lab\restored-01"
```

Backups use the configured database and workspace tree. To back up a previously restored instance, set `CONFLICTLAB_DATABASE_PATH` and `CONFLICTLAB_WORKSPACES_DIR` in that terminal to its `data\conflictlab.db` and `workspaces` paths first. Existing destinations are refused. Restore rebases registered repository and agent paths in the new database. Check project lists, baseline integrity and both agents before adopting a restored copy. Keep the previous installation intact. A failed operation may leave a private partial folder named `.conflictlab-incomplete-...`. Never launch from a partial folder.

Backups exclude logs, environment configuration, external source folders and browser-local preferences. Links, active tasks and unresolved application recovery block a backup. Use the same software version for restore. The database lock coordinates this launcher and the maintenance tool. It cannot stop independent editors or older versions from changing files.

## Evidence

The [M14 PDF](research/metrics/M14-pilot.pdf) is included. For the full raw data, tables and SVG figures use **Download evidence**. Verify the pilot offline with `python -B -m research.experiments.verify`. The historical [security log](docs/M14_SECURITY.md) and [study description](research/M14.md) reference some development-only paths in the full project.

No GitHub publication or release signing is included. The one-time M14 execution authorization has expired.
