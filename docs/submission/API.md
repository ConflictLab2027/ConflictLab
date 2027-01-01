# Local API reference

The standard server uses http://127.0.0.1:8000. The [OpenAPI document](openapi.json) gives the request schemas and constraints. The live service also exposes /openapi.json. The restricted demo exposes only an allowlisted subset. Keep the development service private.

## Read a fixed example

```powershell
$r = Invoke-RestMethod http://127.0.0.1:8000/api/reports/demo/dependency
$r.git.prediction
$r.ast.prediction
```

The response contains case snapshots, Git and AST decisions, the freeze digest and flags for inference, execution and workspace writes. Expect compatible and conflict. Other example names are overlap and independent. The response header X-Conflict-Snapshot identifies the snapshot. A 409 warrants checking Git and the frozen inputs.

## Task lifecycle

POST /api/agents/context/preview accepts the following shape. Substitute the actual managed workspace identifier from the active project. Do not use a filesystem path.

```json
{"workspace_id":"workspace-id","agent_name":"agent_a","instruction":"Apply a 10% discount only in calculate_total."}
```

POST /api/agents/tasks accepts the same fields. A 202 acknowledges scheduling. Fetch the task by ID with workspace_id and agent_name as query parameters. Retrieve its result after completion. Cancellation is a request. Read back the final state before retrying. Apply is a distinct file-changing operation that requires an explicit review. Never blindly retry an application, reset or integration request.

Inputs normally use JSON. For uploads use the media type under requestBody.content. A question mark below denotes an optional parameter. Resolve named schemas under components.schemas. Status codes below are those declared by OpenAPI. Runtime refusals and domain errors may include other codes. On a 422 check field types, required IDs and lengths. Reconcile stale evidence before retrying a conflict response. A 503 can indicate a missing local service. Where the response schema is empty inspect the matching backend/api handler and integration tests. No route listing grants permission to use a disabled operation.

## 71 operations across 63 paths

| Method | Route | Operation | Inputs | Codes |
|---|---|---|---|---|
| GET | `/api/activity` | Get Activity | query limit? | 200, 422 |
| POST | `/api/agents/context/preview` | Preview Context | application/json ContextPreviewRequest | 200, 422 |
| GET | `/api/agents/scenarios` | List Scenarios | - | 200 |
| POST | `/api/agents/scenarios/run` | Run Fixture | application/json ScenarioRequest | 200, 422 |
| POST | `/api/agents/tasks` | Submit Generation Task | application/json ContextPreviewRequest | 202, 422 |
| GET | `/api/agents/tasks/{task_id}` | Retrieve Generation Task | path task_id, query workspace_id, query agent_name | 200, 422 |
| POST | `/api/agents/tasks/{task_id}/apply` | Apply Task Result | path task_id, application/json ApplicationRequest | 200, 422 |
| POST | `/api/agents/tasks/{task_id}/cancel` | Cancel Generation Task | path task_id, application/json TaskIdentityRequest | 200, 422 |
| GET | `/api/agents/tasks/{task_id}/result` | Retrieve Task Result | path task_id, query workspace_id, query agent_name | 200, 422 |
| GET | `/api/agents/workspaces/{workspace_id}/tasks` | Retrieve Workspace Tasks | path workspace_id, query agent_name | 200, 422 |
| GET | `/api/analytics/download` | Download | - | 200 |
| GET | `/api/analytics/pilot` | Pilot | - | 200 |
| GET | `/api/analytics/tables` | Tables | - | 200 |
| GET | `/api/ast/project/{project_id}/file` | File Report | path project_id, query path, query workspace? | 200, 422 |
| GET | `/api/ast/project/{project_id}/index` | Workspace Index | path project_id, query workspace? | 200, 422 |
| GET | `/api/benchmark/cases` | Catalog | - | 200 |
| POST | `/api/benchmark/run` | Experiment | application/json Batch | 200, 422 |
| GET | `/api/changes/project/{project_id}/additions` | Get File Additions | path project_id, query agent? | 200, 422 |
| GET | `/api/changes/project/{project_id}/all` | Get All Changes | path project_id, query agent? | 200, 422 |
| GET | `/api/changes/project/{project_id}/diff` | Get Project File Diff | path project_id, query path, query agent?, query context_lines? | 200, 422 |
| GET | `/api/changes/project/{project_id}/modifications` | Get File Modifications | path project_id, query agent? | 200, 422 |
| GET | `/api/changes/project/{project_id}/structural` | Get Structural Changes | path project_id | 200, 422 |
| GET | `/api/commits/project/{project_id}` | Commit History | path project_id, query agent? | 200, 422 |
| POST | `/api/commits/project/{project_id}` | Create Commit | path project_id, query agent?, application/json CommitRequest | 201, 422 |
| GET | `/api/conflicts/project/{project_id}` | Project Conflicts | path project_id | 200, 422 |
| GET | `/api/dashboard` | Get Dashboard | - | 200 |
| GET | `/api/experiments` | List Experiments | query project_id? | 200, 422 |
| POST | `/api/experiments` | Create Experiment | application/json ExperimentCreate | 201, 422 |
| DELETE | `/api/experiments/{experiment_id}` | Delete Experiment | path experiment_id | 200, 422 |
| GET | `/api/experiments/{experiment_id}` | Get Experiment | path experiment_id | 200, 422 |
| GET | `/api/files/project/{project_id}/content` | Get File Content | path project_id, query path, query workspace? | 200, 422 |
| GET | `/api/files/project/{project_id}/tree` | Get File Tree | path project_id, query workspace? | 200, 422 |
| GET | `/api/info` | Application Info | - | 200 |
| POST | `/api/merge/project/{project_id}/decision` | Decide | path project_id, application/json backend__api__merge__Decision | 200, 422 |
| POST | `/api/merge/project/{project_id}/export` | Export | path project_id, application/json Version | 200, 422 |
| GET | `/api/merge/project/{project_id}/history` | History | path project_id | 200, 422 |
| POST | `/api/merge/project/{project_id}/preview` | Preview | path project_id, application/json backend__api__merge__Selection | 200, 422 |
| POST | `/api/merge/project/{project_id}/rollback` | Rollback | path project_id, application/json Confirmed | 200, 422 |
| GET | `/api/projects` | List Projects | - | 200 |
| POST | `/api/projects` | Create Project | application/json ProjectCreate | 201, 422 |
| DELETE | `/api/projects/{project_id}` | Delete Project | path project_id | 200, 422 |
| GET | `/api/projects/{project_id}` | Get Project | path project_id | 200, 422 |
| PUT | `/api/projects/{project_id}` | Update Project | path project_id, application/json ProjectUpdate | 200, 422 |
| POST | `/api/reasoning/project/{project_id}/preview` | Preview | path project_id, application/json backend__api__reasoning__Selection | 200, 422 |
| POST | `/api/reasoning/project/{project_id}/run` | Run | path project_id, application/json Approval | 200, 422 |
| GET | `/api/reports/demo/{example}` | Demonstration | path example | 200, 422 |
| POST | `/api/repositories/import/git` | Import Git | application/json GitRepositoryImport | 201, 422 |
| POST | `/api/repositories/import/local` | Import Local | application/json LocalRepositoryImport | 201, 422 |
| POST | `/api/repositories/import/zip` | Import Zip | application/json ZipRepositoryImport | 201, 422 |
| GET | `/api/repositories/project/{project_id}` | Repository Details | path project_id | 200, 422 |
| GET | `/api/repositories/project/{project_id}/baseline` | Repository Baseline | path project_id | 200, 422 |
| GET | `/api/repositories/project/{project_id}/baseline/verify` | Repository Baseline Verification | path project_id | 200, 422 |
| GET | `/api/repositories/project/{project_id}/git-status` | Repository Git Status | path project_id | 200, 422 |
| GET | `/api/repositories/project/{project_id}/protection` | Repository Protection Status | path project_id | 200, 422 |
| POST | `/api/resolution/project/{project_id}/decision` | Decision | path project_id, application/json backend__api__resolution__Decision | 200, 422 |
| POST | `/api/resolution/project/{project_id}/generate` | Candidates | path project_id, application/json Generation | 200, 422 |
| POST | `/api/resolution/project/{project_id}/manual` | Manual | path project_id, application/json Manual | 200, 422 |
| POST | `/api/resolution/project/{project_id}/preview` | Preview | path project_id, application/json Preview | 200, 422 |
| GET | `/api/settings` | Get Settings | - | 200 |
| POST | `/api/slm/generate` | Generate Code | application/json GenerationRequest | 200, 422 |
| GET | `/api/slm/health` | Slm Health | - | 200 |
| GET | `/api/slm/models` | List Models | - | 200 |
| GET | `/api/system/health` | System Health | - | 200 |
| POST | `/api/validation/project/{project_id}/check` | Check | path project_id, application/json Review | 200, 422 |
| GET | `/api/workspaces/project/{project_id}` | Get Project Workspaces | path project_id | 200, 422 |
| GET | `/api/workspaces/project/{project_id}/agent-a` | Get Agent A | path project_id | 200, 422 |
| POST | `/api/workspaces/project/{project_id}/agent-a` | Create Agent A | path project_id | 201, 422 |
| GET | `/api/workspaces/project/{project_id}/agent-b` | Get Agent B | path project_id | 200, 422 |
| POST | `/api/workspaces/project/{project_id}/agent-b` | Create Agent B | path project_id | 201, 422 |
| POST | `/api/workspaces/project/{project_id}/reset` | Reset Workspace | path project_id, query agent?, application/json WorkspaceResetRequest | 200, 422 |
| GET | `/health` | Health Check | - | 200 |
