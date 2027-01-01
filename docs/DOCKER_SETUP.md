# Docker Desktop setup for ConflictLab on Windows

## M11.11 status after the controlled experiment

One approved, strictly allowlisted model experiment ran in the reviewed
local image. Its [saved report](m11/controlled.json) records all four
versions, the regression and cleanup. The earlier fixed-fixture commands
below do not repeat this experiment. Leave the normal runner disabled.
No further installation is needed for this checkpoint.

---

## Earlier Docker setup and verification

## Verified local state on 15 December 2026

The owner installed WSL and Docker Desktop, enabled Virtual Machine
Platform and restarted Windows. The local Linux engine responded on the
Docker Desktop named pipe. WSL 3.0.5.0 listed docker-desktop running in
WSL 2. The client and server reported 29.10.1. The earlier steps below
are for a fresh installation.

The fixed-fixture tests used the local image
`conflictlab-validation:m11-20261215` with immutable ID
`sha256:497b941c02e45e7ca6b1b54691f3e53f9a30508119d2ff42715a5880b805f6b9`.
The application runner remains disabled. Do not reconfigure it to run untrusted
reviews using the test opt-in.

### Reproduce the fixed Docker probes

Use the existing conflictlab environment at the project root, with Docker
Desktop running. Verify the local image ID matches the one above. The
PowerShell example uses the existing image and the same disposable
Windows Temp Git fixture scope as the test report.

```powershell
docker --host npipe:////./pipe/dockerDesktopLinuxEngine image inspect conflictlab-validation:m11-20261215 --format '{{.Id}}'
$env:CONFLICTLAB_DOCKER_TEST_IMAGE = 'sha256:497b941c02e45e7ca6b1b54691f3e53f9a30508119d2ff42715a5880b805f6b9'
$env:CONFLICTLAB_TEMP_GIT_TESTS = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
python -B -m pytest -p no:cacheprovider -q tests/integration/test_validation_docker.py
```

The Edge case also needs the Node, Playwright and browser opt-in settings
in [the test report](TEST_REPORT.md). The Docker opt-in is read only by
the test module. The image ID may differ on rebuild. Review any new
image before using it. The build context is `validation_image/` alone,
never the project root. The tested build command was
`docker --host npipe:////./pipe/dockerDesktopLinuxEngine build --builder default --progress=plain --tag conflictlab-validation:m11-20261215 ./validation_image`.
The base image and package dependencies can change on a rebuild.

See [the fixed example](m11/README.md) for the two recorded reports.

---

## Original installation instructions and pre-test checkpoint

Use this guide to prepare the machine for M11 runtime verification.
**The ConflictLab runner stays disabled after installation.** Static
checks are available now. PyCharm, the conflictlab Conda environment and
the Uvicorn startup command stay the same.

## 1. Install the Windows Subsystem for Linux

The December 15 check found Windows 11 x64, about 15.3 GiB usable RAM
and an active hypervisor. The WSL command reported that WSL was absent.
Save work before restarting Windows.

Open **PowerShell as administrator** and run the following command.

```powershell
wsl --install --no-distribution
```

Restart Windows when prompted. Open PowerShell again and check WSL.

```powershell
wsl --update
wsl --version
```

Check that WSL is at least 2.1.5. The latest stable version is preferable.
Docker Desktop can use WSL 2 without a separate Ubuntu installation.
See [Microsoft's WSL commands](https://learn.microsoft.com/en-us/windows/wsl/basic-commands)
and [Docker's WSL guide](https://docs.docker.com/desktop/features/wsl/).

## 2. Install and start Docker Desktop

1. Download **Docker Desktop for Windows – x86_64** from the
   [official Windows installer page](https://docs.docker.com/desktop/setup/install/windows-install/).
2. Choose the per-user installation if offered. Select the **WSL 2**
   backend. Use Linux containers. Follow the restart prompts.
3. Start Docker Desktop from the Start menu and review the terms.
   Wait for the engine to report that it is running.
4. Open a **new PowerShell window**. If using a PyCharm terminal that
   predates the installation, restart PyCharm to refresh its environment.

## 3. Verify the local engine

```powershell
docker version
docker info --format '{{.OSType}}'
```

The first command should show both Client and Server. The second should
print `linux`. If the server is unavailable, check that Docker Desktop
has finished starting. If the result is `windows`, switch to Linux
containers from the Docker Desktop menu. These commands do not pull
an image or run project code. See [Docker version](https://docs.docker.com/reference/cli/docker/version/)
and [Docker info](https://docs.docker.com/reference/cli/docker/system/info/).

**Stop here for the current checkpoint.** No project folder sharing,
Docker socket mounting, Kubernetes, TCP daemon exposure, project image
build or third-party image pull is needed for these checks. Leave the
ConflictLab runner disabled. If installation fails, keep the exact
error text, excluding private data or credentials.

## Next engineering check, pending approval

Verify the CLI path and local Linux engine pipe. Review the dedicated
`validation_image` build context and dependency versions before any
download. The image recipe uses Python 3.12 slim and pytest 9.2.0.
Validate the built image ID and actual isolation with fixed, authored
fixtures before considering any generated code. Confirm non-root identity,
no network or host mounts, read-only root, bounded writable storage, PID
and memory limits, timeout, output caps, cleanup and rejection of missing
or altered test evidence. Check failure behavior after a lost engine
connection. Docker isolation carries [residual security risks](https://docs.docker.com/engine/security/).
Review consent and evidence integrity before enabling the runtime API.
Untrusted code inside the test process can interfere with pytest output.
A review export or passing report alone cannot authorize a merge.
