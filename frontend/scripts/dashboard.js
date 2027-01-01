
/*
 * Conflict Lab
 * Overview Dashboard
 */

function renderDashboard() {
    return `
        <div class="breadcrumb">Workspace / Overview</div>

        <div class="dashboard-heading">
            <div>
                <h1>Overview</h1>
                <p class="page-description">
                    Monitor your projects, experiments
                    and development environment.
                </p>
            </div>

            <button class="btn btn-primary"
                    onclick="location.hash='projects'">
                + New project
            </button>
        </div>

        <div class="card dashboard-section">
            <div class="section-toolbar">
                <h2>Review conflicts</h2>
                <a class="btn btn-secondary" href="#reports">Open Reports</a>
            </div>
            <p class="page-description">Compare fixed examples or download a report for the selected project.</p>
        </div>

        <section class="stats-grid">

            ${statCard("Total projects")}
            ${statCard("Experiments")}
            ${statCard("Detected conflicts")}
            ${statCard("Resolved conflicts")}

        </section>

        <section class="card dashboard-section">

            <div class="section-toolbar">
                <h2>Recent projects</h2>

                <button class="btn btn-secondary"
                        onclick="location.hash='projects'">
                    View projects
                </button>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Project name</th>
                        <th>Language</th>
                        <th>Status</th>
                        <th>Last updated</th>
                    </tr>
                </thead>

                <tbody>
                    <tr>
                        <td colspan="4"
                            class="dashboard-empty">
                            Project storage not initialized.
                        </td>
                    </tr>
                </tbody>
            </table>

        </section>

        <div class="dashboard-columns">

            <section class="card">

                <div class="section-toolbar">
                    <h2>System health</h2>

                    <button class="btn btn-secondary"
                            onclick="refreshDashboardHealth()">
                        Refresh
                    </button>
                </div>

                <div class="health-row">
                    <span>FastAPI backend</span>
                    <span id="backend-health"
                          class="status">
                        Checking...
                    </span>
                </div>

                <div class="health-row">
                    <span>SQLite database</span>
                    <span class="text-muted">
                        Not initialized
                    </span>
                </div>

                <div class="health-row">
                    <span>Ollama runtime</span>
                    <span class="text-muted">
                        Not checked
                    </span>
                </div>

                <div class="health-row">
                    <span>Application version</span>
                    <span id="dashboard-version">
                        Loading...
                    </span>
                </div>

            </section>

            <section class="card">

                <h2>Recent activity</h2>

                <div class="dashboard-empty">
                    Activity tracking not initialized.
                </div>

            </section>

        </div>

        <section class="card dashboard-section">

            <h2>Quick actions</h2>

            <div class="quick-actions">

                ${actionButton("Projects", "projects")}
                ${actionButton("Code workspace", "code")}
                ${actionButton("AST explorer", "ast")}
                ${actionButton("Conflict center", "conflicts")}
                ${actionButton("Experiment lab", "experiments")}
                ${actionButton("Environment health", "health")}

            </div>

        </section>
    `;
}


function statCard(label) {
    return `
        <article class="card stat-card">
            <span class="text-muted">${label}</span>
            <div class="stat-value">&mdash;</div>
            <span class="text-small text-muted">
                Awaiting data
            </span>
        </article>
    `;
}


function actionButton(label, page) {
    return `
        <button class="btn btn-secondary"
                onclick="location.hash='${page}'">
            ${label}
        </button>
    `;
}


async function refreshDashboardHealth() {

    const health = document.getElementById("backend-health");
    const version = document.getElementById("dashboard-version");

    if (!health || !version) return;

    health.className = "status";
    health.textContent = "Checking...";
    version.textContent = "Loading...";

    try {

        const response = await apiFetch("/health", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("Health request failed");
        }

        const data = await response.json();

        if (data.status !== "healthy") {
            throw new Error("Backend unhealthy");
        }

        health.className = "status status-success";

        health.innerHTML = `
            <span class="status-dot"></span>
            Operational
        `;

        version.textContent = data.version || "Unknown";

    } catch (error) {

        health.className = "status status-danger";

        health.innerHTML = `
            <span class="status-dot"></span>
            Unavailable
        `;

        version.textContent = "Unknown";

        console.error("Health check failed:", error);
    }
}


async function loadDashboardData() {

    const stats = document.querySelectorAll(".stat-card");
    const table = document.querySelector(".dashboard-section tbody");
    const healthRows = document.querySelectorAll(".health-row");
    const activity = document.querySelector(
        ".dashboard-columns section:nth-child(2) .dashboard-empty"
    );

    try {
        const response = await apiFetch("/api/dashboard", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error("Dashboard request failed");
        }

        const data = await response.json();

        if (!table || !table.isConnected) return;

        const values = [
            data.total_projects,
            data.total_experiments,
            data.detected_conflicts,
            data.resolved_conflicts
        ];

        stats.forEach((card, index) => {
            const value = values[index];

            card.querySelector(".stat-value").textContent =
                value ?? "?";

            card.querySelector(".text-small").textContent =
                value === null
                    ? "See project details in Conflict Center"
                    : "Database records";
        });

        table.replaceChildren();

        if (data.recent_projects.length === 0) {
            const row = table.insertRow();
            const cell = row.insertCell();
            cell.colSpan = 4;
            cell.className = "dashboard-empty";
            cell.textContent = "No projects yet.";
        }

        data.recent_projects.forEach(project => {
            const row = table.insertRow();

            [
                project.name,
                project.language,
                project.status,
                project.updated_at
            ].forEach(value => {
                row.insertCell().textContent = value;
            });
        });

        if (healthRows[1]) {
            const status = healthRows[1].lastElementChild;
            status.textContent = "Operational";
            status.style.color = "var(--success)";
        }

        if (activity) {
            activity.replaceChildren();
            activity.style.textAlign = "left";
            activity.style.padding = "12px 0";

            if (!data.recent_activity.length) {
                activity.textContent = "No recorded activity.";
            }

            data.recent_activity.forEach(item => {
                const entry = document.createElement("div");
                entry.style.padding = "10px 0";
                entry.style.borderBottom =
                    "1px solid var(--border-color)";

                const message = document.createElement("div");
                message.textContent = item.message;

                const time = document.createElement("small");
                time.textContent = item.created_at;

                entry.append(message, time);
                activity.append(entry);
            });
        }

    } catch (error) {
        if (table && table.isConnected) {
            table.rows[0].cells[0].textContent =
                "Unable to load dashboard data.";
        }

        console.error(error);
    }
}


async function syncOverviewServices() {

    const rows = Array.from(
        document.querySelectorAll(".health-row")
    );

    if (!rows.length) return;

    try {

        const response = await apiFetch(
            "/api/system/health"
        );

        if (!response.ok) {
            throw new Error("Health check failed.");
        }

        const data = await response.json();

        const services = {
            "fastapi": data.backend,
            "backend": data.backend,
            "sqlite": data.database,
            "database": data.database,
            "ollama": data.ollama.status
        };

        rows.forEach(row => {

            if (!row.isConnected) return;

            const label = row.firstElementChild;

            const status = row.lastElementChild;

            if (!label || !status || label === status) {
                return;
            }

            const name = label.textContent.toLowerCase();

            const key = Object.keys(services).find(
                key => name.includes(key)
            );

            if (!key) return;

            status.textContent = services[key];

            status.style.color =
                services[key] === "Operational"
                ? "var(--success)"
                : "var(--danger)";
        });

    } catch (error) {

        console.error("Overview health:", error);

        rows.forEach(row => {

            if (!row.isConnected) return;

            const status = row.lastElementChild;

            if (status && status !== row.firstElementChild) {

                status.textContent = "Unavailable";
                status.style.color = "var(--danger)";
            }
        });
    }
}
