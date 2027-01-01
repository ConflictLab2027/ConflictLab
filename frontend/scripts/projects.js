
/*
 * Conflict Lab
 * Project Management
 */

let projects = [];
let editingProjectId = null;

let activeProjectId = localStorage.getItem(
    "conflictlab_active_project"
);


// Safe HTML rendering

function escapeHtml(value) {
    const element = document.createElement("div");
    element.textContent = String(value ?? "");
    return element.innerHTML;
}


// API communication

async function projectRequest(path = "", options = {}) {

    const response = await apiFetch(
        "/api/projects" + path,
        {
            ...options,
            headers: {
                "Content-Type": "application/json"
            },
            cache: "no-store"
        }
    );

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            typeof data.detail === "string"
                ? data.detail
                : "Project request failed."
        );
    }

    return data;
}


// Projects page

function renderProjects() {
    return `
        <div class="breadcrumb">Workspace / Projects</div>

        <div class="dashboard-heading">
            <div>
                <h1>Projects</h1>
                <p class="page-description">
                    Create and manage your research projects.
                </p>
            </div>

            <button class="btn btn-primary"
                    onclick="openProjectDialog()">
                + New project
            </button>
        </div>

        <section class="card dashboard-section">

            <div class="section-toolbar">
                <h2>Active project</h2>
                <button class="btn btn-secondary"
                        onclick="openLocalRepositoryImport()">
                    Import Local Project
                </button>

                <button class="btn btn-secondary"
                        onclick="openZipRepositoryImport()">
                    Import ZIP Repository
                </button>

                <button class="btn btn-secondary"
                        onclick="openGitRepositoryImport()">
                    Clone Git Repository
                </button>
            </div>

            <div id="repository-details"
                 class="page-description"></div>

            <div id="repository-git-status"
                 class="page-description"></div>

            <div id="repository-baseline"
                 class="page-description"
                 aria-live="polite"></div>

            <div id="repository-protection"
                 class="page-description"
                 aria-live="polite"></div>

            <div id="agent-a-workspace"
                 class="page-description"
                 aria-live="polite"></div>

            <div id="agent-b-workspace"
                 class="page-description"
                 aria-live="polite"></div>


            <p id="active-project-name"
               class="page-description">
                No project selected.
            </p>

        </section>

        <section class="card dashboard-section">

            <div class="section-toolbar">
                <h2>All projects</h2>

                <button class="btn btn-secondary"
                        onclick="loadProjects()">
                    Refresh
                </button>
            </div>

            <p id="projects-message"
               role="status"
               aria-live="polite"></p>

            <table>
                <thead>
                    <tr>
                        <th>Project name</th>
                        <th>Language</th>
                        <th>Agents</th>
                        <th>Status</th>
                        <th>Created</th>
                        <th>Actions</th>
                    </tr>
                </thead>

                <tbody id="projects-table-body">
                    <tr>
                        <td colspan="6"
                            class="dashboard-empty">
                            Loading projects...
                        </td>
                    </tr>
                </tbody>
            </table>

        </section>

        <dialog id="project-dialog"
                class="project-dialog">

            <form id="project-form">

                <div class="dialog-header">

                    <h2 id="project-dialog-title">
                        Create project
                    </h2>

                    <button type="button"
                            class="btn btn-secondary"
                            onclick="closeProjectDialog()">
                        Close
                    </button>

                </div>

                <div class="dialog-body">

                    <div class="form-group">
                        <label class="form-label"
                               for="project-name">
                            Project name *
                        </label>

                        <input class="form-control"
                               id="project-name"
                               name="name"
                               maxlength="100"
                               required>
                    </div>

                    <div class="form-group">
                        <label class="form-label"
                               for="project-description">
                            Description
                        </label>

                        <textarea class="form-control"
                                  id="project-description"
                                  name="description"
                                  maxlength="1000"
                                  rows="4"></textarea>
                    </div>

                    <div class="form-group">
                        <label class="form-label"
                               for="project-language">
                            Programming language
                        </label>

                        <select class="form-control"
                                id="project-language"
                                name="language">
                            <option value="Python">
                                Python
                            </option>
                        </select>
                    </div>

                    <div class="form-group">
                        <label class="form-label"
                               for="project-agents">
                            Number of agents
                        </label>

                        <select class="form-control"
                                id="project-agents"
                                name="agents">
                            <option value="2">
                                2 agents
                            </option>
                        </select>
                    </div>

                    <div id="project-form-message"
                         role="status"
                         aria-live="polite">
                    </div>

                </div>

                <div class="dialog-footer">

                    <button type="button"
                            class="btn btn-secondary"
                            onclick="closeProjectDialog()">
                        Cancel
                    </button>

                    <button type="submit"
                            id="project-submit"
                            class="btn btn-primary">
                        Create project
                    </button>

                </div>

            </form>

        </dialog>
    `;
}


// Load saved projects

async function loadProjects() {

    const table = document.getElementById(
        "projects-table-body"
    );

    if (!table) return;

    try {

        projects = await projectRequest();

        if (!table.isConnected) return;

        if (
            activeProjectId &&
            !projects.some(
                p => String(p.id) === activeProjectId
            )
        ) {
            activeProjectId = null;

            localStorage.removeItem(
                "conflictlab_active_project"
            );
        }

        renderProjectRows();
        updateActiveProject();
        loadRepositoryDetails();
    loadRepositoryGitStatus();
    loadRepositoryBaseline();
    loadAgentAWorkspace();
    loadAgentBWorkspace();
    loadRepositoryProtection();

    } catch (error) {

        table.innerHTML = `
            <tr>
                <td colspan="6"
                    class="dashboard-empty">
                    ${escapeHtml(error.message)}
                </td>
            </tr>
        `;
    }
}


// Display project records

function renderProjectRows() {

    const table = document.getElementById(
        "projects-table-body"
    );

    if (!table) return;

    if (projects.length === 0) {

        table.innerHTML = `
            <tr>
                <td colspan="6"
                    class="dashboard-empty">
                    No projects yet. Create your first project.
                </td>
            </tr>
        `;

        return;
    }

    table.innerHTML = projects.map(project => {

        const selected =
            String(project.id) === activeProjectId;

        return `
            <tr>
                <td>
                    <strong>
                        ${escapeHtml(project.name)}
                    </strong>

                    <div class="text-muted text-small">
                        ${escapeHtml(project.description)}
                    </div>
                </td>

                <td>${escapeHtml(project.language)}</td>

                <td>${escapeHtml(project.agents)}</td>

                <td>
                    ${selected
                        ? "Selected"
                        : escapeHtml(project.status)}
                </td>

                <td>
                    ${escapeHtml(project.created_at)}
                </td>

                <td>
                    <div class="project-actions">

                        <button class="btn btn-secondary"
                                onclick="selectProject(${Number(project.id)})"
                                ${selected ? "disabled" : ""}>
                            ${selected ? "Selected" : "Select"}
                        </button>

                        <button class="btn btn-secondary"
                                onclick="editProject(${Number(project.id)})">
                            Edit
                        </button>

                        <button class="btn btn-secondary"
                                style="color:var(--danger)"
                                onclick="deleteProject(${Number(project.id)})">
                            Delete
                        </button>

                    </div>
                </td>
            </tr>
        `;

    }).join("");
}


// Select active project

function selectProject(id) {

    if (!projects.some(p => p.id === id)) return;

    activeProjectId = String(id);

    localStorage.setItem(
        "conflictlab_active_project",
        activeProjectId
    );

    renderProjectRows();
    updateActiveProject();
        loadRepositoryDetails();
    loadRepositoryGitStatus();
    loadRepositoryBaseline();
    loadAgentAWorkspace();
    loadAgentBWorkspace();
    loadRepositoryProtection();

    showProjectsMessage("Project selected.");
}


function updateActiveProject() {

    const element = document.getElementById(
        "active-project-name"
    );

    if (!element) return;

    const project = projects.find(
        p => String(p.id) === activeProjectId
    );

    element.textContent = project
        ? project.name + " | " + project.language
          + " | " + project.agents + " agents"
        : "No project selected.";
}


// Open creation dialog

function openProjectDialog() {

    editingProjectId = null;

    const form = document.getElementById("project-form");

    form.reset();

    document.getElementById(
        "project-dialog-title"
    ).textContent = "Create project";

    document.getElementById(
        "project-submit"
    ).textContent = "Create project";

    document.getElementById(
        "project-form-message"
    ).textContent = "";

    document.getElementById(
        "project-dialog"
    ).showModal();
}


// Open editing dialog

function editProject(id) {

    const project = projects.find(p => p.id === id);

    if (!project) return;

    openProjectDialog();

    editingProjectId = id;

    document.getElementById(
        "project-dialog-title"
    ).textContent = "Edit project";

    document.getElementById(
        "project-submit"
    ).textContent = "Save changes";

    document.getElementById(
        "project-name"
    ).value = project.name;

    document.getElementById(
        "project-description"
    ).value = project.description;
}


function closeProjectDialog() {

    document.getElementById(
        "project-dialog"
    )?.close();
}


// Save project

function initializeProjects() {

    const form = document.getElementById("project-form");

    if (!form) return;

    loadProjects();

    form.addEventListener("submit", async event => {

        event.preventDefault();

        const data = new FormData(form);

        const message = document.getElementById(
            "project-form-message"
        );

        const submit = document.getElementById(
            "project-submit"
        );

        const project = {
            name: String(data.get("name")).trim(),
            description: String(
                data.get("description")
            ).trim(),
            language: "Python",
            agents: 2
        };

        if (!project.name) {
            message.textContent =
                "Project name is required.";

            message.style.color = "var(--danger)";
            return;
        }

        const isEditing = editingProjectId !== null;

        submit.disabled = true;

        message.style.color = "var(--text-muted)";
        message.textContent = "Saving project...";

        try {

            const saved = await projectRequest(
                isEditing ? "/" + editingProjectId : "",
                {
                    method: isEditing ? "PUT" : "POST",
                    body: JSON.stringify(project)
                }
            );

            if (!isEditing) {

                activeProjectId = String(saved.id);

                localStorage.setItem(
                    "conflictlab_active_project",
                    activeProjectId
                );
            }

            if (!form.isConnected) return;

            closeProjectDialog();

            await loadProjects();

            showProjectsMessage(
                isEditing
                    ? "Project updated successfully."
                    : "Project created successfully."
            );

        } catch (error) {

            message.style.color = "var(--danger)";
            message.textContent = error.message;

        } finally {

            submit.disabled = false;
        }
    });
}


// Delete project

async function deleteProject(id) {

    const project = projects.find(p => p.id === id);

    if (!project) return;

    const confirmed = window.confirm(
        `Permanently delete "${project.name}"?`
    );

    if (!confirmed) return;

    try {

        await projectRequest(
            "/" + id,
            { method: "DELETE" }
        );

        if (activeProjectId === String(id)) {

            activeProjectId = null;

            localStorage.removeItem(
                "conflictlab_active_project"
            );
        }

        await loadProjects();

        showProjectsMessage(
            "Project deleted successfully."
        );

    } catch (error) {

        showProjectsMessage(error.message, true);
    }
}


// Feedback messages

function showProjectsMessage(message, error = false) {

    const element = document.getElementById(
        "projects-message"
    );

    if (!element) return;

    element.textContent = message;

    element.style.color = error
        ? "var(--danger)"
        : "var(--success)";

    element.style.marginBottom = "12px";
}

async function openLocalRepositoryImport() {

    if (!activeProjectId) {
        showProjectsMessage("Select or create a project first.", true);
        return;
    }

    const projectId = Number(activeProjectId);

    const sourcePath = window.prompt(
        "Enter the absolute folder path of your local Python project:"
    );

    if (!sourcePath || !sourcePath.trim()) return;

    showProjectsMessage("Importing repository...");

    try {

        const response = await apiFetch(
            "/api/repositories/import/local",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    project_id: projectId,
                    source_path: sourcePath.trim()
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Repository import failed."
            );
        }

        await loadProjects();

        showProjectsMessage(
            "Repository imported successfully: " + data.name
        );

    } catch (error) {
        showProjectsMessage(error.message, true);
    }
}


async function loadRepositoryDetails() {

    const element = document.getElementById(
        "repository-details"
    );

    if (!element) return;

    element.textContent = "";

    if (!activeProjectId) return;

    const projectId = activeProjectId;

    try {

        const response = await apiFetch(
            "/api/repositories/project/" + projectId
        );

        if (!element.isConnected ||
            activeProjectId !== projectId) return;

        if (response.status === 404) {
            element.textContent = "No repository imported.";
            return;
        }

        if (!response.ok) {
            throw new Error("Unable to retrieve repository.");
        }

        const repository = await response.json();

        if (!element.isConnected ||
            activeProjectId !== projectId) return;

        element.innerHTML = `
            <div style="margin-top:16px">
                <strong>Repository information</strong>
                <p>Name: ${escapeHtml(repository.name)}</p>
                <p>Source: ${escapeHtml(repository.source_type)}</p>
                <p>Total files: ${escapeHtml(repository.file_count)}</p>
                <p>Python files: ${escapeHtml(repository.python_file_count)}</p>
                <p>Size: ${(repository.total_bytes / 1024).toFixed(2)} KB</p>
                <p>Status: ${escapeHtml(repository.status)}</p>
            </div>
        `;

    } catch (error) {
        if (element.isConnected &&
            activeProjectId === projectId) {
            element.textContent = error.message;
        }
    }
}


async function openZipRepositoryImport() {

    if (!activeProjectId) {
        showProjectsMessage(
            "Select or create a project first.", true
        );
        return;
    }

    const projectId = Number(activeProjectId);

    const zipPath = window.prompt(
        "Enter the absolute path of your ZIP repository:"
    );

    if (!zipPath || !zipPath.trim()) return;

    showProjectsMessage("Importing ZIP repository...");

    try {

        const response = await apiFetch(
            "/api/repositories/import/zip",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    project_id: projectId,
                    zip_path: zipPath.trim()
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "ZIP repository import failed."
            );
        }

        await loadProjects();

        showProjectsMessage(
            "ZIP repository imported successfully: " + data.name
        );

    } catch (error) {
        showProjectsMessage(error.message, true);
    }
}


async function openGitRepositoryImport() {

    if (!activeProjectId) {
        showProjectsMessage(
            "Select or create a project first.", true
        );
        return;
    }

    const projectId = Number(activeProjectId);

    const repositoryUrl = window.prompt(
        "Enter a public GitHub repository URL:"
    );

    if (!repositoryUrl || !repositoryUrl.trim()) return;

    showProjectsMessage(
        "Cloning Git repository. Please wait..."
    );

    try {

        const response = await apiFetch(
            "/api/repositories/import/git",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    project_id: projectId,
                    repository_url: repositoryUrl.trim()
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Git repository import failed."
            );
        }

        await loadProjects();

        showProjectsMessage(
            "Git repository cloned successfully: " + data.name
        );

    } catch (error) {
        showProjectsMessage(error.message, true);
    }
}


async function loadRepositoryGitStatus() {

    const container = document.getElementById(
        "repository-git-status"
    );

    if (!container) return;

    container.textContent = "";

    if (!activeProjectId) return;

    const projectId = Number(activeProjectId);

    try {

        const response = await apiFetch(
            `/api/repositories/project/${projectId}/git-status`,
            { cache: "no-store" }
        );

        if (Number(activeProjectId) !== projectId) return;

        if (response.status === 404) return;

        if (!response.ok) {
            throw new Error("Git status unavailable");
        }

        const data = await response.json();

        if (Number(activeProjectId) !== projectId) return;

        if (data.git_initialized) {

            container.innerHTML = `
                <strong>Git version control:</strong> Initialized
                &nbsp; | &nbsp;
                <strong>Branch:</strong> ${escapeHtml(data.branch || "-")}
            `;

        } else {

            container.textContent =
                "Git version control: Not initialized";
        }

    } catch (error) {
        if (Number(activeProjectId) === projectId) {
            container.textContent = "Git status unavailable";
        }
    }
}


async function loadRepositoryBaseline() {

    const container = document.getElementById(
        "repository-baseline"
    );

    if (!container) return;

    container.textContent = "";

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    const isCurrent = () =>
        container.isConnected &&
        String(activeProjectId) === projectId;

    container.textContent = "Loading baseline information...";

    try {

        const endpoint =
            `/api/repositories/project/${projectId}/baseline`;

        const response = await apiFetch(
            endpoint,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (response.status === 404) {
            container.textContent = "No baseline captured.";
            return;
        }

        if (!response.ok) {
            throw new Error("Baseline information unavailable.");
        }

        const baseline = await response.json();

        if (!isCurrent()) return;

        container.innerHTML = `
            <div style="
                margin-top:16px;
                padding:16px;
                border:1px solid var(--border, #888);
                border-radius:8px;
                overflow-wrap:anywhere;
            ">
                <h3 style="margin-bottom:12px">
                    Repository Baseline
                </h3>

                <p><strong>Status:</strong> Captured</p>

                <p><strong>Commit ID:</strong>
                    <code>${escapeHtml(baseline.commit_id)}</code>
                </p>

                <p><strong>SHA-256:</strong>
                    <code>${escapeHtml(baseline.manifest_hash)}</code>
                </p>

                <p><strong>Baseline tag:</strong>
                    ${escapeHtml(baseline.baseline_tag)}
                </p>

                <p><strong>Captured files:</strong>
                    ${escapeHtml(baseline.file_count)}
                </p>

                <p><strong>Captured at:</strong>
                    ${escapeHtml(baseline.created_at)} UTC
                </p>

                <p id="baseline-integrity-status">
                    Checking integrity...
                </p>

                <button class="btn btn-secondary"
                        onclick="loadRepositoryBaseline()">
                    Verify Baseline
                </button>
            </div>
        `;

        const status = container.querySelector(
            "#baseline-integrity-status"
        );

        try {

            const verificationResponse = await apiFetch(
                endpoint + "/verify",
                { cache: "no-store" }
            );

            if (!isCurrent() || !status.isConnected) return;

            if (!verificationResponse.ok) {
                throw new Error("Verification unavailable.");
            }

            const result = await verificationResponse.json();

            if (!isCurrent() || !status.isConnected) return;

            status.style.color = result.integrity_valid
                ? "var(--success)"
                : "var(--danger)";

            status.textContent = result.integrity_valid
                ? "Integrity: Verified - No changes"
                : "Integrity: FAILED - Baseline mismatch";

        } catch (error) {

            if (isCurrent() && status.isConnected) {
                status.style.color = "var(--danger)";
                status.textContent = "Integrity: Verification unavailable";
            }
        }

    } catch (error) {

        if (isCurrent()) {
            container.textContent = error.message;
        }
    }
}

async function loadAgentAWorkspace() {

    const container = document.getElementById("agent-a-workspace");

    if (!container) return;

    container.textContent = "";

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    const isCurrent = () =>
        container.isConnected &&
        String(activeProjectId) === projectId;

    try {

        const repositoryResponse = await apiFetch(
            `/api/repositories/project/${projectId}`,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (repositoryResponse.status === 404) return;

        if (!repositoryResponse.ok) {
            throw new Error("Repository unavailable.");
        }

        const response = await apiFetch(
            `/api/workspaces/project/${projectId}/agent-a`,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (response.status === 404) {

            container.innerHTML = `
                <div style="border-top:1px solid var(--border);
                            margin-top:16px;padding-top:16px;">
                    <h3>Agent A Workspace</h3>
                    <p>Status: Not created</p>
                    <button class="btn btn-secondary"
                            onclick="createAgentAWorkspace(this)">
                        Create Agent A Workspace
                    </button>
                </div>
            `;

            return;
        }

        if (!response.ok) {
            throw new Error("Workspace unavailable.");
        }

        const workspace = await response.json();

        if (!isCurrent()) return;

        container.innerHTML = `
            <div style="border-top:1px solid var(--border);
                        margin-top:16px;padding-top:16px;">

                <h3>Agent A Workspace</h3>

                <p style="color:#16a34a;">
                    Status: ${escapeHtml(workspace.status)}
                </p>

                <p><strong>Agent:</strong> Agent A</p>

                <p><strong>Branch:</strong>
                    ${escapeHtml(workspace.branch_name)}
                </p>

                <p style="overflow-wrap:anywhere;">
                    <strong>Workspace:</strong>
                    ${escapeHtml(workspace.workspace_path)}
                </p>

                <p style="overflow-wrap:anywhere;">
                    <strong>Baseline commit:</strong>
                    ${escapeHtml(workspace.baseline_commit)}
                </p>

                <p><strong>Created:</strong>
                    ${escapeHtml(workspace.created_at)} UTC
                </p>

                <button class="btn btn-secondary"
                        onclick="loadAgentAWorkspace()">
                    Refresh Workspace
                </button>
            </div>
        `;

    } catch (error) {

        if (isCurrent()) {
            container.textContent = "Agent A workspace unavailable.";
        }
    }
}


async function createAgentAWorkspace(button) {

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    button.disabled = true;
    button.textContent = "Creating workspace...";

    try {

        const response = await apiFetch(
            `/api/workspaces/project/${projectId}/agent-a`,
            { method: "POST" }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Workspace creation failed."
            );
        }

        if (String(activeProjectId) === projectId) {

            showProjectsMessage("Agent A workspace created.");

            await loadAgentAWorkspace();
        }

    } catch (error) {

        if (String(activeProjectId) === projectId) {
            showProjectsMessage(error.message);
        }

    } finally {

        if (button.isConnected) {
            button.disabled = false;
            button.textContent = "Create Agent A Workspace";
        }
    }
}


async function loadAgentBWorkspace() {

    const container = document.getElementById("agent-b-workspace");

    if (!container) return;

    container.textContent = "";

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    const isCurrent = () =>
        container.isConnected &&
        String(activeProjectId) === projectId;

    try {

        const repositoryResponse = await apiFetch(
            `/api/repositories/project/${projectId}`,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (repositoryResponse.status === 404) return;

        if (!repositoryResponse.ok) {
            throw new Error("Repository unavailable.");
        }

        const response = await apiFetch(
            `/api/workspaces/project/${projectId}/agent-b`,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (response.status === 404) {

            container.innerHTML = `
                <div style="border-top:1px solid var(--border);
                            margin-top:16px;padding-top:16px;">
                    <h3>Agent B Workspace</h3>
                    <p>Status: Not created</p>
                    <button class="btn btn-secondary"
                            onclick="createAgentBWorkspace(this)">
                        Create Agent B Workspace
                    </button>
                </div>
            `;

            return;
        }

        if (!response.ok) {
            throw new Error("Workspace unavailable.");
        }

        const workspace = await response.json();

        if (!isCurrent()) return;

        container.innerHTML = `
            <div style="border-top:1px solid var(--border);
                        margin-top:16px;padding-top:16px;">

                <h3>Agent B Workspace</h3>

                <p style="color:#16a34a;">
                    Status: ${escapeHtml(workspace.status)}
                </p>

                <p><strong>Agent:</strong> Agent B</p>

                <p><strong>Branch:</strong>
                    ${escapeHtml(workspace.branch_name)}
                </p>

                <p style="overflow-wrap:anywhere;">
                    <strong>Workspace:</strong>
                    ${escapeHtml(workspace.workspace_path)}
                </p>

                <p style="overflow-wrap:anywhere;">
                    <strong>Baseline commit:</strong>
                    ${escapeHtml(workspace.baseline_commit)}
                </p>

                <p><strong>Created:</strong>
                    ${escapeHtml(workspace.created_at)} UTC
                </p>

                <button class="btn btn-secondary"
                        onclick="loadAgentBWorkspace()">
                    Refresh Workspace
                </button>
            </div>
        `;

    } catch (error) {

        if (isCurrent()) {
            container.textContent = "Agent B workspace unavailable.";
        }
    }
}


async function createAgentBWorkspace(button) {

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    button.disabled = true;
    button.textContent = "Creating workspace...";

    try {

        const response = await apiFetch(
            `/api/workspaces/project/${projectId}/agent-b`,
            { method: "POST" }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Workspace creation failed."
            );
        }

        if (String(activeProjectId) === projectId) {

            showProjectsMessage("Agent B workspace created.");

            await loadAgentBWorkspace();
        }

    } catch (error) {

        if (String(activeProjectId) === projectId) {
            showProjectsMessage(error.message);
        }

    } finally {

        if (button.isConnected) {
            button.disabled = false;
            button.textContent = "Create Agent B Workspace";
        }
    }
}


async function loadRepositoryProtection() {

    const container = document.getElementById(
        "repository-protection"
    );

    if (!container) return;

    container.textContent = "";

    if (!activeProjectId) return;

    const projectId = String(activeProjectId);

    const isCurrent = () =>
        container.isConnected &&
        String(activeProjectId) === projectId;

    try {

        const response = await apiFetch(
            `/api/repositories/project/${projectId}/protection`,
            { cache: "no-store" }
        );

        if (!isCurrent()) return;

        if (response.status === 404) return;

        if (!response.ok) {
            throw new Error("Protection verification unavailable.");
        }

        const data = await response.json();

        if (!isCurrent()) return;

        container.innerHTML = `
            <div style="
                margin-top:16px;
                padding:16px;
                border:1px solid var(--border, #888);
                border-radius:8px;
            ">
                <h3>Original Repository Protection</h3>

                <p style="color:${data.protection_enabled
                    ? "var(--success)"
                    : "var(--danger)"}">
                    <strong>${data.protection_enabled
                        ? "Protected - Read Only"
                        : "Protection incomplete"}</strong>
                </p>

                <p>Protected files:
                    ${escapeHtml(data.protected_files)}
                    / ${escapeHtml(data.total_files)}
                </p>

                <p>Baseline integrity:
                    ${data.integrity_valid ? "Verified" : "Failed"}
                </p>

                <p>Protection mode: File-level read-only</p>

                <button class="btn btn-secondary"
                        onclick="loadRepositoryProtection()">
                    Verify Protection
                </button>
            </div>
        `;

    } catch (error) {

        if (isCurrent()) {
            container.textContent = error.message;
            container.style.color = "var(--danger)";
        }
    }
}
