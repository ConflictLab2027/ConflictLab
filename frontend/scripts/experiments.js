
function renderExperiments() {

    return `
        <div class="breadcrumb">
            Research / Experiment Lab
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Experiment Lab</h1>
                <p class="page-description">
                    Create and manage research experiments.
                </p>
            </div>
        </div>

        ${benchmarkLab.render()}

        <section class="card dashboard-section">

            <h2>Create project experiment</h2>

            <form id="experiment-form"
                  class="experiment-form">

                <label for="experiment-project">
                    Project
                </label>

                <select id="experiment-project"
                        class="form-control"
                        required>
                    <option value="">
                        Loading projects...
                    </option>
                </select>

                <label for="experiment-name">
                    Experiment name
                </label>

                <input id="experiment-name"
                       class="form-control"
                       maxlength="150"
                       placeholder="Enter experiment name"
                       required>

                <button type="submit"
                        id="experiment-submit"
                        class="btn btn-primary">
                    Create experiment
                </button>

            </form>

            <p class="page-description text-small">
                Project records stay pending. Run the controlled benchmark above separately.
            </p>

        </section>

        <section class="card dashboard-section">

            <div class="section-toolbar">

                <h2>Saved experiments</h2>

                <button class="btn btn-secondary"
                        onclick="loadExperiments()">
                    Refresh
                </button>

            </div>

            <table>

                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Experiment</th>
                        <th>Project</th>
                        <th>Status</th>
                        <th>Created (UTC)</th>
                        <th>Actions</th>
                    </tr>
                </thead>

                <tbody id="experiment-table">
                    <tr>
                        <td colspan="6">Loading...</td>
                    </tr>
                </tbody>

            </table>

        </section>
    `;
}


async function initializeExperiments() {
    benchmarkLab.init();

    const select = document.getElementById(
        "experiment-project"
    );

    const form = document.getElementById(
        "experiment-form"
    );

    const button = document.getElementById(
        "experiment-submit"
    );

    form.addEventListener("submit", createExperiment);

    button.disabled = true;

    try {

        const response = await apiFetch("/api/projects");

        if (!response.ok) {
            throw new Error("Unable to load projects.");
        }

        const projects = await response.json();

        if (!select.isConnected) return;

        select.replaceChildren(
            new Option("Select a project", "")
        );

        projects.forEach(project => {

            select.add(
                new Option(project.name, project.id)
            );
        });

        const active = localStorage.getItem(
            "conflictlab_active_project"
        );

        if (active) select.value = active;

        button.disabled = projects.length === 0;

        if (!projects.length) select.options[0].text = "Create a project for this form";

    } catch (error) {

        showNotification(error.message, "error");
    }

    loadExperiments();
}


async function loadExperiments() {

    const table = document.getElementById(
        "experiment-table"
    );

    if (!table) return;

    try {

        const response = await apiFetch(
            "/api/experiments"
        );

        if (!response.ok) {
            throw new Error("Unable to load experiments.");
        }

        const records = await response.json();

        if (!table.isConnected) return;

        table.replaceChildren();

        if (!records.length) {

            const row = table.insertRow();
            const cell = row.insertCell();

            cell.colSpan = 6;
            cell.textContent = "No experiments created yet.";
        }

        records.forEach(record => {

            const row = table.insertRow();

            [
                record.id,
                record.name,
                record.project_name,
                record.status,
                record.created_at
            ].forEach(value => {

                row.insertCell().textContent =
                    String(value ?? "-");
            });

            const actions = row.insertCell();

            const button = document.createElement("button");

            button.className = "btn btn-secondary";
            button.textContent = "Delete";
            button.disabled = record.status !== "pending";

            button.onclick = () =>
                deleteExperiment(record.id);

            actions.appendChild(button);
        });

    } catch (error) {

        if (!table.isConnected) return;

        table.replaceChildren();

        const cell = table.insertRow().insertCell();

        cell.colSpan = 6;
        cell.textContent = error.message;
    }
}


async function createExperiment(event) {

    event.preventDefault();

    const button = document.getElementById(
        "experiment-submit"
    );

    const name = document.getElementById(
        "experiment-name"
    );

    const project = document.getElementById(
        "experiment-project"
    );

    if (button.disabled) return;

    button.disabled = true;
    button.textContent = "Saving...";

    try {

        const response = await apiFetch(
            "/api/experiments",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    project_id: Number(project.value),
                    name: name.value.trim()
                })
            }
        );

        if (!response.ok) {
            throw new Error("Experiment creation failed.");
        }

        name.value = "";

        showNotification(
            "Experiment saved successfully.",
            "success"
        );

        await loadExperiments();

    } catch (error) {

        showNotification(error.message, "error");

    } finally {

        button.disabled = false;
        button.textContent = "Create experiment";
    }
}


async function deleteExperiment(id) {

    if (!confirm("Delete this pending experiment?")) {
        return;
    }

    try {

        const response = await apiFetch(
            "/api/experiments/" + id,
            { method: "DELETE" }
        );

        if (!response.ok) {
            throw new Error("Experiment deletion failed.");
        }

        showNotification(
            "Experiment deleted.",
            "success"
        );

        await loadExperiments();

    } catch (error) {

        showNotification(error.message, "error");
    }
}
