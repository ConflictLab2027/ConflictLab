
/*
 * Conflict Lab - Agent Monitoring
 */

function renderAgents() {

    return `
        <div class="breadcrumb">
            Workspace / AI Agents
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>AI Agents</h1>
                <p class="page-description">
                    Monitor independent development agents.
                </p>
            </div>

            <button class="btn btn-secondary"
                    onclick="loadAgentProject()">
                Refresh
            </button>
        </div>

        <section class="card dashboard-section">
            <h2>Active project</h2>
            <p id="agent-project-name">
                Checking selected project...
            </p>
        </section>

        <section class="card dashboard-section">
            <details id="agent-scenario" ontoggle="loadFixtureScenarios(this)">
                <summary>Controlled scenarios <span>Fixture mode</span></summary>
                <p class="page-description">
                    Replay fixed edits in two temporary folders. No model calls, code execution,
                    Git commits or changes to the selected project.
                </p>
                <div class="fixture-toolbar">
                    <label>Scenario
                        <select id="fixture-case" class="form-control" disabled></select>
                    </label>
                    <button class="btn btn-primary" type="button" id="fixture-run" disabled>
                        Run scenario
                    </button>
                    <button class="btn btn-secondary" type="button" id="fixture-export" hidden>
                        Download JSON
                    </button>
                </div>
                <p id="fixture-note" role="status" class="page-description"></p>
                <div id="fixture-results"></div>
            </details>
        </section>

        <div class="agent-grid">

            ${renderAgentCard("A")}
            ${renderAgentCard("B")}

        </div>

        <section class="card dashboard-section">
            <h2>Execution activity</h2>

            <div id="agent-execution-activity">
                Loading execution activity...
            </div>
        </section>

        <section class="card dashboard-section">
            <h2>Execution configuration</h2>

            <table>
                <tbody>
                    <tr>
                        <td>Execution architecture</td>
                        <td>Independent development agents</td>
                    </tr>
                    <tr>
                        <td>Configured agent slots</td>
                        <td>2</td>
                    </tr>
                    <tr>
                        <td>Execution engine</td>
                        <td id="agent-engine">Serialized local inference</td>
                    </tr>
                    <tr>
                        <td>Workspace isolation</td>
                        <td>Independent agent workspaces</td>
                    </tr>
                </tbody>
            </table>
        </section>
    `;
}


function renderAgentCard(agent) {

    return `
        <section class="card dashboard-section">

            <div class="section-toolbar">
                <h2>Agent ${agent}</h2>

                <span id="agent-state-${agent}" class="agent-status">
                    Not started
                </span>
            </div>

            <p class="page-description">
                Independent development agent
            </p>

            <table>
                <tbody>
                    <tr>
                        <td>Assigned task</td>
                        <td id="agent-task-${agent}">Not assigned</td>
                    </tr>
                    <tr>
                        <td>Model</td>
                        <td id="agent-model-${agent}">Not connected</td>
                    </tr>
                    <tr>
                        <td>Workspace</td>
                        <td id="agent-workspace-${agent}">Not initialized</td>
                    </tr>
                    <tr>
                        <td>Applied files</td>
                        <td id="agent-applied-${agent}">0</td>
                    </tr>
                    <tr>
                        <td>Inference time</td>
                        <td id="agent-duration-${agent}">Not available</td>
                    </tr>
                </tbody>
            </table>

            <div class="agent-progress-label">
                <span>Lifecycle progress</span>
                <span id="agent-progress-label-${agent}">0%</span>
            </div>

            <div class="agent-progress-track">
                <div id="agent-progress-fill-${agent}" class="agent-progress-fill"></div>
            </div>

            
            <div class="agent-context-panel" style="margin-top:20px;">

                <h3>Task instruction</h3>

                <textarea
                    id="agent-instruction-${agent}"
                    rows="4"
                    maxlength="4000"
                    placeholder="Describe the coding task..."
                    aria-label="Agent ${agent} task instruction"
                    style="width:100%;box-sizing:border-box;resize:vertical;padding:10px;font:inherit;color:inherit;background:transparent;border:1px solid currentColor;border-radius:6px;"
                ></textarea>

                <div class="agent-controls">

                    <button
                        id="agent-preview-${agent}"
                        class="btn btn-secondary"
                        onclick="previewAgentContext('${agent}')">
                        Preview context
                    </button>

                </div>

                <p id="agent-context-status-${agent}"
                   class="page-description text-small"
                   role="status">
                    No manual context preview collected.
                </p>

                <div id="agent-context-result-${agent}">
                </div>

            </div>

            <div class="agent-controls">
                <button
                    id="agent-start-${agent}"
                    class="btn btn-primary"
                    onclick="submitAgentTask('${agent}')">
                    Start agent
                </button>

                <button
                    id="agent-stop-${agent}"
                    class="btn btn-secondary"
                    onclick="cancelAgentTask('${agent}')"
                    disabled>
                    Stop
                </button>
            </div>

            <p id="agent-execution-status-${agent}"
               class="page-description text-small"
               role="status">
                Ready for generation preview.
            </p>
            <div id="agent-execution-result-${agent}"></div>

        </section>
    `;
}


async function loadAgentProjectName() {

    const element = document.getElementById(
        "agent-project-name"
    );

    if (!element) return;

    const id = localStorage.getItem(
        "conflictlab_active_project"
    );

    if (!id) {
        element.textContent = "No project selected.";
        return;
    }

    try {

        const response = await apiFetch(
            "/api/projects/" + encodeURIComponent(id),
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("Selected project unavailable.");
        }

        const project = await response.json();

        if (!element.isConnected) return;

        element.textContent =
            project.name + " | " +
            project.language + " | " +
            project.agents + " agents";

    } catch (error) {

        element.textContent = error.message;
    }
}


/* M05: Read-only repository context preview */

async function previewAgentContext(agent) {

    const projectId = localStorage.getItem(
        "conflictlab_active_project"
    );

    const input = document.getElementById(
        "agent-instruction-" + agent
    );

    const button = document.getElementById(
        "agent-preview-" + agent
    );

    const status = document.getElementById(
        "agent-context-status-" + agent
    );

    const output = document.getElementById(
        "agent-context-result-" + agent
    );

    if (!input || !button || !status || !output) return;

    output.replaceChildren();

    if (!projectId) {
        status.textContent = "Select a project first.";
        return;
    }

    const instruction = input.value.trim();

    if (!instruction) {
        status.textContent = "Enter a task instruction.";
        input.focus();
        return;
    }

    const agentName = "agent_" + agent.toLowerCase();

    button.disabled = true;

    status.textContent = "Checking agent workspace...";

    function isCurrent() {
        return status.isConnected &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    try {

        const workspaceResponse = await apiFetch(
            "/api/workspaces/project/" +
            encodeURIComponent(projectId) +
            "/agent-" + agent.toLowerCase()
        );

        if (!workspaceResponse.ok) {

            if (workspaceResponse.status === 404) {
                throw new Error(
                    "Agent workspace not initialized. Create it first."
                );
            }

            throw new Error("Unable to retrieve workspace.");
        }

        const workspace = await workspaceResponse.json();

        if (!isCurrent()) return;

        status.textContent = "Collecting repository context...";

        const response = await apiFetch(
            "/api/agents/context/preview",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    workspace_id: workspace.id,
                    agent_name: agentName,
                    instruction: instruction
                })
            }
        );

        const result = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {

            throw new Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "Context preview request rejected."
            );
        }

        if (
            result.workspace_id !== workspace.id ||
            result.agent_name !== agentName
        ) {
            throw new Error("Context identity mismatch.");
        }

        if (input.value.trim() !== instruction) {
            status.textContent =
                "Instruction changed. Preview again.";
            return;
        }

        status.textContent =
            "Context collected successfully.";

        const summary = document.createElement("p");

        summary.className = "page-description";

        summary.textContent =
            result.selected_files.length +
            " selected / " +
            result.available_file_count +
            " available files | " +
            result.context_characters +
            " / 6000 characters";

        output.appendChild(summary);

        for (const file of result.selected_files) {

            const details = document.createElement("details");

            details.style.marginBottom = "10px";

            const heading = document.createElement("summary");

            heading.textContent = file.path;

            heading.style.cursor = "pointer";

            const source = document.createElement("pre");

            source.style.maxHeight = "240px";
            source.style.overflow = "auto";
            source.style.padding = "10px";
            source.style.whiteSpace = "pre-wrap";
            source.style.overflowWrap = "anywhere";

            source.textContent = file.content;

            details.appendChild(heading);
            details.appendChild(source);

            output.appendChild(details);
        }

        if (result.selected_files.length === 0) {

            const message = document.createElement("p");

            message.textContent =
                "No eligible source files were selected.";

            output.appendChild(message);
        }

    } catch (error) {

        if (isCurrent()) {
            output.replaceChildren();
            status.textContent = error.message;
        }

    } finally {

        if (button.isConnected) {
            button.disabled = false;
        }
    }
}


/* M05: Independent agent task submission */

async function submitAgentTask(agent) {

    if (!["A", "B"].includes(agent)) return;

    const projectId = localStorage.getItem(
        "conflictlab_active_project"
    );

    const input = document.getElementById(
        "agent-instruction-" + agent
    );

    const button = document.getElementById(
        "agent-start-" + agent
    );

    const status = document.getElementById(
        "agent-execution-status-" + agent
    );

    const output = document.getElementById(
        "agent-execution-result-" + agent
    );

    if (!input || !button || !status || !output) return;
    if (button.disabled) return;

    if (!projectId) {
        status.textContent = "Select a project first.";
        return;
    }

    const instruction = input.value.trim();

    if (!instruction || instruction.length > 4000) {
        status.textContent =
            "Enter an instruction between 1 and 4000 characters.";
        input.focus();
        return;
    }

    const agentName = "agent_" + agent.toLowerCase();

    function isCurrent() {
        return status.isConnected &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    button.disabled = true;
    input.disabled = true;

    output.replaceChildren();

    resetAgentExecutionMetrics(agent);

    status.textContent = "Checking agent workspace...";

    try {

        const workspaceResponse = await apiFetch(
            "/api/workspaces/project/" +
            encodeURIComponent(projectId) +
            "/agent-" + agent.toLowerCase()
        );

        if (!workspaceResponse.ok) {
            throw new Error(
                "Agent workspace unavailable. Initialize it first."
            );
        }

        const workspace = await workspaceResponse.json();

        if (!isCurrent()) return;

        if (!workspace.id ||
            workspace.agent_name !== agentName) {
            throw new Error("Workspace identity mismatch.");
        }

        status.textContent = "Submitting generation task...";

        const response = await apiFetch(
            "/api/agents/tasks",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    workspace_id: workspace.id,
                    agent_name: agentName,
                    instruction: instruction
                })
            }
        );

        const result = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "Task submission rejected."
            );
        }

        const task = result.task;

        if (!task ||
            !task.id ||
            task.workspace_id !== workspace.id ||
            task.agent_name !== agentName) {
            throw new Error("Task identity mismatch.");
        }

        status.textContent =
            "Task accepted. Status: " + task.status;

        const details = document.createElement("p");

        details.className = "page-description text-small";
        details.textContent = "Task ID: " + task.id;

        output.appendChild(details);

        const notice = document.createElement("p");

        notice.className = "page-description text-small";
        notice.textContent =
            "Generation and file application are separate steps.";

        output.appendChild(notice);

        updateAgentIndicators(agent, task);

        await monitorAgentTask(
            agent,
            task.id,
            workspace.id,
            projectId,
            status,
            output
        );

    } catch (error) {

        if (isCurrent()) {

            status.textContent = error.message;

            const state = document.getElementById(
                "agent-state-" + agent
            );

            if (state && state.textContent === "Submitting") {
                state.textContent = "Submission error";
            }
        }

    } finally {

        if (isCurrent()) {
            button.disabled = false;
            input.disabled = false;
        }
    }
}


/* M05: Independent task lifecycle monitoring */

async function monitorAgentTask(
    agent,
    taskId,
    workspaceId,
    projectId,
    statusElement,
    outputElement
) {

    const agentName = "agent_" + agent.toLowerCase();

    const terminalStates = new Set([
        "completed",
        "failed",
        "cancelled"
    ]);

    const descriptions = {
        pending: "Waiting in execution queue",
        preparing: "Collecting repository context",
        generating: "Generating proposed edits",
        validating: "Validating generation result",
        completed: "Generation completed",
        failed: "Generation failed",
        cancelled: "Task cancelled"
    };

    const query = new URLSearchParams({
        workspace_id: workspaceId,
        agent_name: agentName
    });

    function isCurrent() {
        return statusElement.isConnected &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    const lifecycle = document.createElement("p");

    lifecycle.className = "page-description text-small";

    outputElement.appendChild(lifecycle);

    let consecutiveFailures = 0;

    while (isCurrent()) {

        let task;

        try {

            const response = await apiFetch(
                "/api/agents/tasks/" +
                encodeURIComponent(taskId) +
                "?" + query.toString()
            );

            if (!isCurrent()) return;

            if (!response.ok) {
                throw new Error(
                    "Task status unavailable: HTTP " +
                    response.status
                );
            }

            const body = await response.json();

            if (!isCurrent()) return;

            task = body.task;

            if (!task ||
                task.id !== taskId ||
                task.workspace_id !== workspaceId ||
                task.agent_name !== agentName) {
                throw new Error(
                    "Task monitoring identity mismatch."
                );
            }

            if (!Object.prototype.hasOwnProperty.call(
                descriptions,
                task.status
            )) {
                throw new Error(
                    "Unknown task lifecycle state."
                );
            }

            consecutiveFailures = 0;

        } catch (error) {

            if (!isCurrent()) return;

            consecutiveFailures += 1;

            statusElement.textContent =
                "Monitoring connection interrupted.";

            lifecycle.textContent =
                "Retrying task status. The backend task " +
                "may still be running.";

            await new Promise(
                resolve => setTimeout(
                    resolve,
                    Math.min(
                        1000 * consecutiveFailures,
                        10000
                    )
                )
            );

            continue;
        }

        updateAgentIndicators(agent, task);

        statusElement.textContent =
            descriptions[task.status];

        lifecycle.textContent =
            "Current state: " + task.status;

        if (task.cancellation_requested &&
            !terminalStates.has(task.status)) {

            lifecycle.textContent +=
                " | Cancellation requested";
        }

        if (terminalStates.has(task.status)) {

            await loadExecutionActivity(projectId);

            if (!isCurrent()) return;

            if (task.status === "completed") {

                lifecycle.textContent =
                    "Generation completed. See the stored result below.";

                await displayAgentResult(
                    agent,
                    task,
                    projectId,
                    outputElement
                );

            } else if (task.status === "failed") {

                lifecycle.textContent =
                    task.error_message ||
                    "Generation failed.";

            } else {

                lifecycle.textContent =
                    "Task cancelled.";
            }

            return task;
        }

        await new Promise(
            resolve => setTimeout(resolve, 1000)
        );
    }
}


/* M05: Visual task lifecycle indicators */

function updateAgentIndicators(agent, task) {

    const progress = {
        pending: 10,
        preparing: 25,
        generating: 50,
        validating: 85,
        completed: 100,
        failed: 0,
        cancelled: 0
    };

    const state = document.getElementById(
        "agent-state-" + agent
    );

    const assigned = document.getElementById(
        "agent-task-" + agent
    );

    const workspace = document.getElementById(
        "agent-workspace-" + agent
    );

    const label = document.getElementById(
        "agent-progress-label-" + agent
    );

    const fill = document.getElementById(
        "agent-progress-fill-" + agent
    );

    if (!state || !assigned || !workspace ||
        !label || !fill) return;

    const status = task.status;

    const stop = document.getElementById(
        "agent-stop-" + agent
    );

    if (stop) {

        const active = [
            "pending",
            "preparing",
            "generating",
            "validating"
        ].includes(status);

        stop.dataset.taskId = task.id;
        stop.dataset.workspaceId = task.workspace_id;
        stop.dataset.projectId = localStorage.getItem(
            "conflictlab_active_project"
        ) || "";

        stop.disabled =
            !active ||
            Boolean(task.cancellation_requested) ||
            stop.dataset.requesting === "true";

        stop.textContent =
            active && task.cancellation_requested
                ? "Cancelling..."
                : "Stop";
    }

    if (["failed", "cancelled"].includes(status)) {

        const model = document.getElementById(
            "agent-model-" + agent
        );

        const duration = document.getElementById(
            "agent-duration-" + agent
        );

        if (model) {
            model.textContent = "Not recorded";
        }

        if (duration) {
            duration.textContent = "Not available";
        }
    }

    const percentage = progress[status] ?? 0;

    state.textContent =
        status.charAt(0).toUpperCase() +
        status.slice(1);

    if (status === "completed") {

        state.style.color = "var(--success)";
        fill.style.backgroundColor = "var(--success)";

    } else if (status === "failed") {

        state.style.color = "var(--danger)";
        fill.style.backgroundColor = "var(--danger)";

    } else {

        state.style.color = "";
        fill.style.backgroundColor = "";
    }

    assigned.textContent = task.instruction;

    assigned.style.overflowWrap = "anywhere";

    workspace.textContent = task.workspace_id;

    workspace.style.overflowWrap = "anywhere";

    label.textContent = percentage + "%";

    fill.style.width = percentage + "%";

    if (task.cancellation_requested &&
        !["completed", "failed", "cancelled"].includes(status)) {

        state.textContent = "Cancelling";
    }
}


/* M05: Cooperative agent cancellation */

async function cancelAgentTask(agent) {

    if (!["A", "B"].includes(agent)) return;

    const button = document.getElementById(
        "agent-stop-" + agent
    );

    const status = document.getElementById(
        "agent-execution-status-" + agent
    );

    if (!button || !status || button.disabled) return;

    const taskId = button.dataset.taskId;
    const workspaceId = button.dataset.workspaceId;
    const projectId = button.dataset.projectId;
    const agentName = "agent_" + agent.toLowerCase();

    function isCurrent() {
        return button.isConnected &&
            status.isConnected &&
            button.dataset.taskId === taskId &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    if (!taskId || !workspaceId ||
        !projectId || !isCurrent()) return;

    button.disabled = true;
    button.dataset.requesting = "true";
    button.textContent = "Requesting...";

    try {

        const response = await apiFetch(
            "/api/agents/tasks/" +
            encodeURIComponent(taskId) +
            "/cancel",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    workspace_id: workspaceId,
                    agent_name: agentName
                })
            }
        );

        const result = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                typeof result.detail === "string"
                    ? result.detail
                    : "Cancellation request rejected."
            );
        }

        const task = result.task;

        if (!task ||
            task.id !== taskId ||
            task.workspace_id !== workspaceId ||
            task.agent_name !== agentName) {

            throw new Error(
                "Cancellation identity mismatch."
            );
        }

        status.textContent =
            task.status === "cancelled"
                ? "Task cancelled."
                : "Cancellation requested. Waiting for worker.";

    } catch (error) {

        if (isCurrent()) {
            status.textContent = error.message;
        }

    } finally {

        if (isCurrent()) {

            delete button.dataset.requesting;

            // The next polling response determines
            // whether cancellation remains available.
        }
    }
}


/* M05: Persisted generation result display */

async function displayAgentResult(
    agent,
    task,
    projectId,
    output
) {

    const agentName = "agent_" + agent.toLowerCase();

    const query = new URLSearchParams({
        workspace_id: task.workspace_id,
        agent_name: agentName
    });

    function isCurrent() {
        return output.isConnected &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    const panel = document.createElement("div");

    panel.style.marginTop = "16px";

    output.appendChild(panel);

    function addText(parent, tag, value) {

        const element = document.createElement(tag);

        element.textContent = String(value ?? "Unavailable");

        parent.appendChild(element);

        return element;
    }

    addText(panel, "p", "Loading generation result...");

    try {

        const response = await apiFetch(
            "/api/agents/tasks/" +
            encodeURIComponent(task.id) +
            "/result?" + query.toString()
        );

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                "Unable to retrieve generation result."
            );
        }

        const result = await response.json();

        if (!isCurrent()) return;

        if (
            result.task_id !== task.id ||
            result.effective_context?.agent_name !== agentName ||
            result.effective_context?.workspace_id !== task.workspace_id
        ) {
            throw new Error("Generation result identity mismatch.");
        }

        if (
            result.edits_applied !== (result.application?.status === "applied") ||
            String(result.effective_context?.project_id) !== projectId ||
            result.code_executed !== false
        ) {
            throw new Error("Unexpected generation result mode.");
        }

        const edits = result.response?.edits;

        if (!Array.isArray(edits)) {
            throw new Error("Invalid generation result.");
        }

        const metrics = result.metrics || {};

        const model = document.getElementById(
            "agent-model-" + agent
        );

        const duration = document.getElementById(
            "agent-duration-" + agent
        );

        const applied = document.getElementById(
            "agent-applied-" + agent
        );

        const seconds =
            typeof metrics.wall_time_seconds === "number"
                ? metrics.wall_time_seconds.toFixed(3) + " s"
                : "Unavailable";

        if (model) {
            model.textContent = result.model;
        }

        if (duration) {
            duration.textContent = seconds;
        }

        const count = result.edits_applied ? result.application.edit_count : 0;
        if (applied) {
            applied.textContent = String(count);
        }

        panel.replaceChildren();

        addText(panel, "h3", result.edits_applied ? "Applied changes" : "Generation result (proposal)");

        addText(
            panel,
            "p",
            "Model-proposed changes: " + result.response.summary
        );

        if (result.model === "fixture") {
            addText(panel, "strong", "Fixture data / No model inference");
        }
        const table = document.createElement("table");

        const rows = [
            ["Model", result.model],
            ["Inference duration", seconds],
            ["Input tokens", metrics.input_tokens],
            ["Output tokens", metrics.output_tokens],
            ["Total tokens", metrics.total_tokens],
            ["Request attempts", metrics.request_attempts],
            ["Response attempts", metrics.response_attempts],
            ["Proposed files", edits.length],
            ["Applied files", count]
        ];

        for (const [label, value] of rows) {

            const row = table.insertRow();

            row.insertCell().textContent = label;

            row.insertCell().textContent =
                String(value ?? "Unavailable");
        }

        panel.appendChild(table);

        renderAgentResearchTrace(panel, result);

        addText(panel, "h3", result.edits_applied ? "Applied files" : "Proposed file changes");

        for (const edit of edits) {

            const details = document.createElement("details");

            details.style.marginTop = "10px";

            const heading = addText(
                details,
                "summary",
                edit.operation.toUpperCase() +
                " | " + edit.path
            );

            heading.style.cursor = "pointer";

            const code = addText(
                details,
                "pre",
                edit.operation === "delete"
                    ? "Proposed file deletion."
                    : edit.content
            );

            code.style.maxHeight = "360px";
            code.style.overflow = "auto";
            code.style.padding = "12px";
            code.style.border = "1px solid var(--border-color)";
            code.style.borderRadius = "6px";
            code.style.fontSize = "13px";

            panel.appendChild(details);
        }

        const notice = addText(panel, "p", "");
        notice.className = "page-description text-small";
        notice.setAttribute("role", "status");
        const messages = {
            applied: "Applied to Agent " + agent + ". This action ran no code and created no commit.",
            rolled_back: "Application failed. Original contents were restored.",
            recovery_required: "Manual recovery required. Check the local logs.",
            applying: "Application recorded as in progress. Check recovery before retrying."
        };
        if (result.application) {
            notice.textContent = messages[result.application.status] ||
                "Unknown application state. Refresh before continuing.";
            return;
        }

        notice.textContent = "Review all proposed files before applying. No code will run.";
        const choice = document.createElement("label");
        const check = document.createElement("input");
        check.type = "checkbox";
        check.id = "agent-confirm-" + agent;
        const removed = edits.filter(edit => edit.operation === "delete").length;
        choice.append(check, " I approve " + edits.length + (edits.length === 1 ? " change in Agent " : " changes in Agent ") +
            agent + " (" + removed + " deletions).");
        const controls = document.createElement("div");
        controls.className = "agent-controls";
        const apply = addText(controls, "button", "Apply changes");
        apply.id = "agent-apply-" + agent;
        apply.className = "btn btn-primary";
        apply.disabled = true;
        check.onchange = () => { apply.disabled = !check.checked; };
        panel.append(choice, controls);

        apply.onclick = async () => {
            if (!check.checked || apply.disabled || !panel.isConnected || !isCurrent()) return;
            const start = document.getElementById("agent-start-" + agent);
            start.disabled = true;
            check.disabled = apply.disabled = true;
            notice.textContent = "Checking source files and applying changes...";
            try {
                const reply = await apiFetch(
                    "/api/agents/tasks/" + encodeURIComponent(task.id) + "/apply",
                    {
                        method: "POST",
                        headers: {"Content-Type": "application/json"},
                        body: JSON.stringify({
                            workspace_id: task.workspace_id,
                            agent_name: agentName,
                            confirmed: true
                        })
                    }
                );
                const outcome = await reply.json();
                if (!panel.isConnected || !isCurrent()) return;
                if (!reply.ok || outcome.task_id !== task.id ||
                    outcome.workspace_id !== task.workspace_id || outcome.agent_name !== agentName ||
                    outcome.status !== "applied" || outcome.code_executed !== false) {
                    notice.textContent = (typeof outcome.detail === "string"
                        ? outcome.detail : "Unable to verify the outcome.") +
                        " Refresh to check the recorded state.";
                    return;
                }
                panel.remove();
                await displayAgentResult(agent, task, projectId, output);
                if (!outcome.recovery_cleanup_complete && isCurrent()) {
                    addText(output, "p", "Recovery files remain. Check the local logs.");
                }
            } catch {
                notice.textContent = "Outcome unknown. Refresh to check the recorded state.";
            } finally {
                if (isCurrent()) start.disabled = false;
            }
        };

    } catch (error) {

        if (!isCurrent()) return;

        panel.replaceChildren();

        addText(
            panel,
            "p",
            "Result display error: " + error.message
        );
    }
}


/* M05: Persistent execution restoration */

async function loadAgentProject() {

    const grid = document.querySelector(".agent-grid");

    if (!grid) return;

    // Do not replace cards during submission,
    // restoration or active monitoring.
    if (grid.querySelector(
        '[id^="agent-start-"]:disabled:not([data-restore-failed="true"])'
    )) return;

    const projectId = localStorage.getItem(
        "conflictlab_active_project"
    );

    // Replacing the cards invalidates old DOM references.
    grid.innerHTML =
        renderAgentCard("A") +
        renderAgentCard("B");

    await Promise.all([
        loadAgentProjectName(),
        loadExecutionActivity(projectId),
        restoreAgentExecution("A", projectId),
        restoreAgentExecution("B", projectId)
    ]);
}


async function restoreAgentExecution(agent, projectId) {

    const agentName = "agent_" + agent.toLowerCase();

    const button = document.getElementById(
        "agent-start-" + agent
    );

    const input = document.getElementById(
        "agent-instruction-" + agent
    );

    const status = document.getElementById(
        "agent-execution-status-" + agent
    );

    const output = document.getElementById(
        "agent-execution-result-" + agent
    );

    const workspaceCell = document.getElementById(
        "agent-workspace-" + agent
    );

    if (!button || !input || !status ||
        !output || !workspaceCell) return;

    function isCurrent() {
        return status.isConnected &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    button.disabled = true;
    input.disabled = true;

    let workspaceReady = false;

    status.textContent = "Restoring execution history...";

    try {

        if (!projectId) {
            status.textContent = "Select a project first.";
            return;
        }

        const workspaceResponse = await apiFetch(
            "/api/workspaces/project/" +
            encodeURIComponent(projectId) +
            "/agent-" + agent.toLowerCase()
        );

        if (!isCurrent()) return;

        if (!workspaceResponse.ok) {
            throw new Error(
                "Agent workspace unavailable."
            );
        }

        const workspace = await workspaceResponse.json();

        if (!isCurrent()) return;

        if (!workspace.id ||
            workspace.agent_name !== agentName) {
            throw new Error(
                "Workspace identity mismatch."
            );
        }

        workspaceCell.textContent = workspace.id;
        workspaceCell.style.overflowWrap = "anywhere";

        const query = new URLSearchParams({
            agent_name: agentName
        });

        const response = await apiFetch(
            "/api/agents/workspaces/" +
            encodeURIComponent(workspace.id) +
            "/tasks?" + query.toString()
        );

        if (!isCurrent()) return;

        if (!response.ok) {
            throw new Error(
                "Unable to retrieve execution history."
            );
        }

        const history = await response.json();

        if (!isCurrent()) return;

        if (
            history.workspace_id !== workspace.id ||
            history.agent_name !== agentName ||
            !Array.isArray(history.tasks)
        ) {
            throw new Error(
                "Execution history identity mismatch."
            );
        }

        if (history.tasks.some(task =>
            !task.id ||
            task.workspace_id !== workspace.id ||
            task.agent_name !== agentName
        )) {
            throw new Error(
                "Invalid task in execution history."
            );
        }

        const engine = document.getElementById("agent-engine");
        if (engine) {
            engine.textContent = history.worker_slots === 2
                ? "Two workers with serialized local inference"
                : "One worker with serialized local inference";
        }
        workspaceReady = true;

        if (history.tasks.length === 0) {

            status.textContent =
                "Ready. No previous executions.";

            return;
        }

        const activeStates = new Set([
            "pending",
            "preparing",
            "generating",
            "validating"
        ]);

        const task = history.tasks.find(
            item => activeStates.has(item.status)
        ) || history.tasks[0];

        input.value = task.instruction;

        updateAgentIndicators(agent, task);

        output.replaceChildren();

        const details = document.createElement("p");

        details.className = "page-description text-small";

        details.textContent =
            "Restored task: " + task.id;

        output.appendChild(details);

        const count = document.createElement("p");

        count.className = "page-description text-small";

        count.textContent =
            "Recorded executions: " + history.tasks.length;

        output.appendChild(count);

        await monitorAgentTask(
            agent,
            task.id,
            workspace.id,
            projectId,
            status,
            output
        );

    } catch (error) {

        if (isCurrent()) {
            status.textContent =
                "Restoration error: " + error.message;
        }

    } finally {

        if (isCurrent()) {

            input.disabled = false;

            button.disabled = !workspaceReady;

            // Allow manual Refresh after a failed restore.
            if (!workspaceReady) {
                button.dataset.restoreFailed = "true";
            }
        }
    }
}


/* M05: Clear previous execution metrics */

function resetAgentExecutionMetrics(agent) {

    const fields = {
        "agent-model-": "Awaiting generation",
        "agent-duration-": "Not available",
        "agent-applied-": "0",
        "agent-task-": "Submitting task...",
        "agent-state-": "Submitting",
        "agent-progress-label-": "0%"
    };

    for (const [prefix, value] of Object.entries(fields)) {

        const element = document.getElementById(
            prefix + agent
        );

        if (element) {
            element.textContent = value;
        }
    }

    const state = document.getElementById(
        "agent-state-" + agent
    );

    if (state) {
        state.style.color = "";
    }

    const fill = document.getElementById(
        "agent-progress-fill-" + agent
    );

    if (fill) {
        fill.style.width = "0%";
        fill.style.backgroundColor = "";
    }

    const stop = document.getElementById(
        "agent-stop-" + agent
    );

    if (stop) {

        stop.disabled = true;
        stop.textContent = "Stop";

        delete stop.dataset.taskId;
        delete stop.dataset.workspaceId;
        delete stop.dataset.projectId;
        delete stop.dataset.requesting;
    }
}


/* M05: Project-specific execution activity */

async function loadExecutionActivity(projectId) {

    const panel = document.getElementById(
        "agent-execution-activity"
    );

    if (!panel) return;

    const requestId = String(
        Number(panel.dataset.requestId || "0") + 1
    );

    panel.dataset.requestId = requestId;

    function isCurrent() {
        return panel.isConnected &&
            panel.dataset.requestId === requestId &&
            localStorage.getItem(
                "conflictlab_active_project"
            ) === projectId;
    }

    if (!projectId) {
        panel.textContent = "Select a project first.";
        return;
    }

    async function fetchHistory(agent) {

        const agentName = "agent_" + agent;

        const workspaceResponse = await apiFetch(
            "/api/workspaces/project/" +
            encodeURIComponent(projectId) +
            "/agent-" + agent
        );

        if (workspaceResponse.status === 404) {
            return [];
        }

        if (!workspaceResponse.ok) {
            throw new Error(
                "Unable to retrieve Agent " +
                agent.toUpperCase() + " workspace."
            );
        }

        const workspace = await workspaceResponse.json();

        if (!workspace.id ||
            workspace.agent_name !== agentName) {
            throw new Error("Workspace identity mismatch.");
        }

        const query = new URLSearchParams({
            agent_name: agentName
        });

        const response = await apiFetch(
            "/api/agents/workspaces/" +
            encodeURIComponent(workspace.id) +
            "/tasks?" + query.toString()
        );

        if (!response.ok) {
            throw new Error("Unable to retrieve task history.");
        }

        const history = await response.json();

        if (
            history.workspace_id !== workspace.id ||
            history.agent_name !== agentName ||
            !Array.isArray(history.tasks)
        ) {
            throw new Error("History identity mismatch.");
        }

        if (history.tasks.some(task =>
            !task.id ||
            task.workspace_id !== workspace.id ||
            task.agent_name !== agentName
        )) {
            throw new Error("Invalid execution record.");
        }

        return history.tasks;
    }

    try {

        const histories = await Promise.all([
            fetchHistory("a"),
            fetchHistory("b")
        ]);

        if (!isCurrent()) return;

        const tasks = histories.flat().sort(
            (a, b) => String(b.created_at).localeCompare(
                String(a.created_at)
            )
        );

        panel.replaceChildren();

        const completed = tasks.filter(
            task => task.status === "completed"
        ).length;

        const cancelled = tasks.filter(
            task => task.status === "cancelled"
        ).length;

        const failed = tasks.filter(
            task => task.status === "failed"
        ).length;

        const active = tasks.filter(
            task => [
                "pending",
                "preparing",
                "generating",
                "validating",
                "applying"
            ].includes(task.status)
        ).length;

        const summary = document.createElement("p");

        summary.className = "page-description";

        summary.textContent =
            "Total: " + tasks.length +
            " | Completed: " + completed +
            " | Cancelled: " + cancelled +
            " | Failed: " + failed +
            " | Active: " + active;

        summary.style.marginBottom = "16px";

        panel.appendChild(summary);

        if (!tasks.length) {

            const empty = document.createElement("div");

            empty.className = "dashboard-empty";
            empty.textContent = "No agent executions recorded.";

            panel.appendChild(empty);
            return;
        }

        const wrapper = document.createElement("div");

        wrapper.style.overflowX = "auto";

        const table = document.createElement("table");
        const header = table.createTHead().insertRow();

        for (const title of [
            "Agent",
            "Task instruction",
            "Status",
            "Created (UTC)",
            "Finished (UTC)"
        ]) {

            const cell = document.createElement("th");

            cell.textContent = title;

            header.appendChild(cell);
        }

        const body = table.createTBody();

        for (const task of tasks) {

            const row = body.insertRow();

            const values = [
                task.agent_name === "agent_a"
                    ? "Agent A"
                    : "Agent B",

                task.instruction,

                task.status.charAt(0).toUpperCase() +
                    task.status.slice(1),

                task.created_at,

                task.finished_at || "Not finished"
            ];

            for (const value of values) {

                const cell = row.insertCell();

                cell.textContent = String(value ?? "");

                cell.style.overflowWrap = "anywhere";
            }

            row.cells[1].style.maxWidth = "480px";

            if (task.status === "completed") {
                row.cells[2].style.color = "var(--success)";
            }

            if (task.status === "failed") {
                row.cells[2].style.color = "var(--danger)";
            }

            row.title = "Task ID: " + task.id;
        }

        wrapper.appendChild(table);
        panel.appendChild(wrapper);

    } catch (error) {

        if (isCurrent()) {

            panel.textContent =
                "Execution activity unavailable: " +
                error.message;
        }
    }
}


/* M05: Stored inference research trace */

function renderAgentResearchTrace(panel, result) {

    const context = result.effective_context || {};
    const budget = result.budget || {};
    const prompt = result.prompt;

    const files = Array.isArray(context.selected_files)
        ? context.selected_files
        : [];

    function addText(parent, tag, value) {

        const element = document.createElement(tag);

        element.textContent = String(value ?? "Unavailable");

        parent.appendChild(element);

        return element;
    }

    function createSection(parent, title) {

        const section = document.createElement("details");

        section.style.marginTop = "12px";
        section.style.marginBottom = "12px";
        section.style.padding = "12px";
        section.style.border =
            "1px solid var(--border-color)";
        section.style.borderRadius = "6px";

        const summary = addText(
            section,
            "summary",
            title
        );

        summary.style.cursor = "pointer";
        summary.style.fontWeight = "600";

        parent.appendChild(section);

        return section;
    }

    function addTable(parent, rows) {

        const table = document.createElement("table");

        for (const [label, value] of rows) {

            const row = table.insertRow();

            row.insertCell().textContent = label;

            row.insertCell().textContent =
                String(value ?? "Unavailable");
        }

        parent.appendChild(table);
    }

    function addCode(parent, content) {

        const code = addText(parent, "pre", content);

        code.style.maxHeight = "420px";
        code.style.overflow = "auto";
        code.style.padding = "12px";
        code.style.fontSize = "13px";
        code.style.whiteSpace = "pre";
        code.style.border =
            "1px solid var(--border-color)";
        code.style.borderRadius = "6px";

        return code;
    }

    const heading = addText(
        panel,
        "h3",
        "Research trace"
    );

    heading.style.marginTop = "20px";

    const description = addText(
        panel,
        "p",
        "Stored inputs from this generation. " +
        "Not reconstructed from current workspace files."
    );

    description.className =
        "page-description text-small";

    // Effective repository context

    const contextSection = createSection(
        panel,
        "Effective repository context (" +
        files.length + " files)"
    );

    addTable(contextSection, [
        ["Available files", context.available_file_count],
        ["Selected files", files.length],
        ["Context characters", context.context_characters],
        ["Agent", context.agent_name],
        ["Workspace", context.workspace_id]
    ]);

    for (const file of files) {

        const fileSection = createSection(
            contextSection,
            file.path
        );

        addText(
            fileSection,
            "p",
            "Characters: " +
            String(file.characters ?? "Unavailable")
        );

        const hash = addText(
            fileSection,
            "p",
            "SHA-256: " +
            String(file.sha256 ?? "Unavailable")
        );

        hash.style.overflowWrap = "anywhere";
        hash.style.fontSize = "12px";

        addCode(fileSection, file.content);
    }

    const inventorySection = createSection(
        contextSection,
        "Repository inventory supplied to model"
    );

    addCode(
        inventorySection,
        JSON.stringify(context.inventory ?? [], null, 2)
    );

    const skippedSection = createSection(
        contextSection,
        "Skipped files"
    );

    addCode(
        skippedSection,
        JSON.stringify(context.skipped_files ?? [], null, 2)
    );

    // Prompt budget

    const budgetSection = createSection(
        panel,
        "Prompt budget"
    );

    const estimate = budget.estimated_input_tokens;
    const limit = budget.input_budget;

    const utilization =
        typeof estimate === "number" &&
        typeof limit === "number" &&
        limit > 0
            ? (estimate / limit * 100).toFixed(1) + "%"
            : "Unavailable";

    addTable(budgetSection, [
        ["Estimated input tokens", estimate],
        ["Input token budget", limit],
        ["Estimated budget utilization", utilization],
        ["Actual input tokens", result.metrics?.input_tokens],
        ["Actual output tokens", result.metrics?.output_tokens],
        ["Reserved output tokens",
            budget.reserved_output_tokens]
    ]);

    addText(
        budgetSection,
        "p",
        "Estimated tokens are conservative budget values, " +
        "not actual tokenizer measurements."
    );

    addText(
        budgetSection,
        "h4",
        "Files removed during budget adjustment"
    );

    addCode(
        budgetSection,
        JSON.stringify(budget.removed_files ?? [], null, 2)
    );

    addText(
        budgetSection,
        "h4",
        "Inventory entries removed"
    );

    addCode(
        budgetSection,
        JSON.stringify(
            budget.removed_inventory ?? [],
            null,
            2
        )
    );

    // Stored model prompt

    const versionMatch =
        typeof prompt === "string"
            ? prompt.match(/^Prompt version:\s*(.+)$/m)
            : null;

    const version = versionMatch
        ? versionMatch[1].trim()
        : "Unavailable";

    const promptSection = createSection(
        panel,
        "Complete model prompt (version " +
        version + ")"
    );

    addCode(promptSection, prompt);
}

async function loadFixtureScenarios(panel) {
    if (!panel.open || panel.dataset.initialized) return;
    panel.dataset.initialized = "true";
    const select = panel.querySelector("#fixture-case");
    const run = panel.querySelector("#fixture-run");
    const download = panel.querySelector("#fixture-export");
    const note = panel.querySelector("#fixture-note");
    const results = panel.querySelector("#fixture-results");
    let report;
    function resetReport() {
        report = null;
        download.hidden = true;
        results.replaceChildren();
    }

    note.textContent = "Loading fixed examples...";
    try {
        const response = await apiFetch("/api/agents/scenarios");
        if (!response.ok) throw new Error();
        const {cases} = await response.json();
        if (!panel.isConnected) return;
        select.replaceChildren(...cases.map(item => new Option(item.title, item.id)));
        select.onchange = () => {
            resetReport();
            note.textContent = cases[select.selectedIndex].description;
        };
        select.onchange();
        select.disabled = run.disabled = false;
    } catch {
        note.textContent = "Could not load scenarios. Close and reopen this section to retry.";
        delete panel.dataset.initialized;
        return;
    }

    run.onclick = async () => {
        resetReport();
        select.disabled = run.disabled = true;
        note.textContent = "Checking the baseline and applying both sets of edits...";
        try {
            const response = await apiFetch("/api/agents/scenarios/run", {
                method: "POST",
                headers: {"Content-Type": "application/json"},
                body: JSON.stringify({scenario: select.value})
            });
            if (!response.ok) throw new Error();
            const data = await response.json();
            if (!panel.isConnected) return;
            if (data.mode !== "fixture" || data.scenario !== select.value ||
                data.inference_used !== false || data.code_executed !== false ||
                data.registered_workspace_modified !== false) throw new Error();

            const columns = document.createElement("div");
            columns.className = "fixture-columns";
            const paths = [...new Set([...Object.keys(data.baseline),
                ...Object.keys(data.agents.agent_a.files), ...Object.keys(data.agents.agent_b.files)])].sort();
            for (const [label, files] of [
                ["Baseline", data.baseline],
                ["Agent A", data.agents.agent_a.files],
                ["Agent B", data.agents.agent_b.files]
            ]) {
                const column = document.createElement("section");
                const heading = document.createElement("h3");
                heading.textContent = label;
                column.append(heading);
                for (const path of paths) {
                    const file = document.createElement("strong");
                    const code = document.createElement("pre");
                    const before = data.baseline[path];
                    const after = files[path];
                    const action = after === before ? "" : after === undefined ? "Deleted" :
                        before === undefined ? "Created" : "Modified";
                    file.textContent = path + (action ? " / " + action : "");
                    code.textContent = after ?? (action ? "Deleted" : "Absent");
                    if (action) code.className = "fixture-change";
                    column.append(file, code);
                }
                columns.append(column);
            }
            const hash = document.createElement("code");
            hash.id = "fixture-fingerprint";
            hash.textContent = data.report_sha256;
            results.append(columns, "Report SHA-256 ", hash);
            report = data;
            download.hidden = false;
            note.textContent = data.description + " Both fixture outputs verified.";
        } catch {
            resetReport();
            note.textContent = "Could not verify the fixture run. Try again.";
        } finally {
            run.disabled = select.disabled = false;
        }
    };

    download.onclick = () => {
        if (!report) return;
        const file = new Blob([JSON.stringify(report, null, 2)], {type:"application/json"});
        const link = document.createElement("a");
        link.href = URL.createObjectURL(file);
        link.download = "conflictlab-fixture-" + report.scenario + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
}
