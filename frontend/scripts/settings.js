
function renderSettings() {

    return `
        <div class="breadcrumb">
            System / Settings
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Settings</h1>
                <p class="page-description">
                    Application preferences and runtime configuration.
                </p>
            </div>

            <button class="btn btn-secondary"
                    onclick="loadSettings()">
                Refresh configuration
            </button>
        </div>

        <section class="card dashboard-section">

            <h2>Appearance</h2>

            <div class="settings-row">

                <div>
                    <strong>Application theme</strong>
                    <p class="page-description">
                        Choose your preferred interface appearance.
                    </p>
                </div>

                <select class="form-control settings-select"
                        id="settings-theme"
                        onchange="changeSettingsTheme(this.value)">

                    <option value="light"
                        ${getTheme() === "light" ? "selected" : ""}>
                        Light
                    </option>

                    <option value="dark"
                        ${getTheme() === "dark" ? "selected" : ""}>
                        Dark
                    </option>

                </select>

            </div>

        </section>

        <p id="settings-status"
           class="page-description">
            Loading configuration...
        </p>

        <div id="settings-content"></div>

        <section class="card dashboard-section"
                 id="slm-playground">

            <h2>Local AI Playground</h2>

            <p class="page-description">
                Generate Python code using locally installed models.
                Generated code is not executed.
            </p>

            <p id="slm-status">Checking Ollama...</p>

            <label>Installed model</label>
            <select id="slm-model" class="form-control"></select>

            <br>

            <label>Temperature</label>
            <input id="slm-temperature"
                   class="form-control"
                   type="number" min="0" max="1"
                   step="0.1" value="0.2">

            <br>

            <label>Context window</label>
            <select id="slm-context" class="form-control">
                <option value="2048">2048 tokens</option>
                <option value="4096" selected>4096 tokens</option>
                <option value="8192">8192 tokens</option>
            </select>

            <br>

            <label>Maximum output tokens</label>
            <input id="slm-output-limit"
                   class="form-control"
                   type="number" min="64" max="2048"
                   value="1024">

            <br>

            <label>Development task</label>
            <textarea id="slm-task"
                      class="form-control"
                      rows="5"
                      maxlength="12000"
                      placeholder="Describe the Python code you want..."></textarea>

            <br>

            <button id="slm-generate"
                    class="btn btn-primary"
                    onclick="generateSLMCode()" disabled>
                Generate Python Code
            </button>

            <button class="btn btn-secondary"
                    onclick="loadSLMModels()">
                Refresh Models
            </button>

            <br><br>

            <h3>Generated Python Code</h3>
            <pre id="slm-code"
                 style="white-space:pre-wrap;overflow:auto"></pre>

            <h3>Explanation</h3>
            <p id="slm-explanation"></p>

            <h3>Inference Metrics</h3>
            <pre id="slm-metrics"
                 style="white-space:pre-wrap"></pre>

        </section>


        <section class="card dashboard-section">

            <h2>Configuration management</h2>

            <p class="page-description">
                Runtime configuration is loaded from backend/config.py
                and supported environment variables.
            </p>

            <p class="page-description">
                Backend settings are read-only in this interface.
                Changes require updating the environment configuration
                and restarting the backend.
            </p>

            <button class="btn btn-secondary"
                    onclick="downloadSettings()">
                Export configuration
            </button>

        </section>
    `;
}


let loadedSettings = null;


function changeSettingsTheme(theme) {

    applyTheme(theme);

    showNotification(
        "Appearance preference saved.",
        "success"
    );
}


function settingsSection(title, values) {

    return `
        <section class="card dashboard-section">

            <h2>${escapeHtml(title)}</h2>

            ${values.map(([label, value]) => `

                <div class="settings-row">

                    <span>${escapeHtml(label)}</span>

                    <span class="settings-value">
                        ${escapeHtml(String(value ?? "Unavailable"))}
                    </span>

                </div>

            `).join("")}

        </section>
    `;
}


async function loadSettings() {

    const content = document.getElementById(
        "settings-content"
    );

    const status = document.getElementById(
        "settings-status"
    );

    if (!content) return;

    loadSLMModels();

    status.textContent = "Loading configuration...";

    try {

        const response = await apiFetch(
            "/api/settings"
        );

        if (!response.ok) {
            throw new Error("Configuration unavailable.");
        }

        const data = await response.json();

        if (!content.isConnected) return;

        loadedSettings = data;

        content.innerHTML = `

            ${settingsSection("Application", [
                ["Application name", data.application.name],
                ["Version", data.application.version],
                ["Environment", data.application.environment],
                ["Debug mode", data.application.debug ? "Enabled" : "Disabled"],
                ["Server host", data.server.host],
                ["Server port", data.server.port]
            ])}

            ${settingsSection("AI model configuration", [
                ["Provider", data.model.provider],
                ["Ollama endpoint", data.model.url],
                ["Configured model", data.model.name],
                ["Temperature", data.model.temperature],
                ["Request timeout", data.model.timeout + " seconds"]
            ])}

            ${settingsSection("Agent configuration", [
                ["Maximum agents", data.agents.maximum_agents],
                ["Maximum resolution attempts", data.agents.maximum_resolution_attempts],
                ["Validation timeout", data.agents.test_timeout + " seconds"]
            ])}

            ${settingsSection("Storage and logging", [
                ["Database location", data.storage.database],
                ["Workspace directory", data.storage.workspaces],
                ["Log directory", data.storage.logs],
                ["Logging level", data.logging.level]
            ])}

        `;

        status.textContent =
            "Runtime configuration loaded successfully.";

        status.style.color = "var(--success)";

    } catch (error) {

        if (!content.isConnected) return;

        loadedSettings = null;

        status.textContent = error.message;

        status.style.color = "var(--danger)";
    }
}


function downloadSettings() {

    if (!loadedSettings) {

        showNotification(
            "Configuration has not been loaded.",
            "warning"
        );

        return;
    }

    const exported = {
        ...loadedSettings,
        preferences: {
            theme: getTheme()
        }
    };

    const blob = new Blob(
        [JSON.stringify(exported, null, 2)],
        { type: "application/json" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;
    link.download = "conflictlab-settings.json";

    document.body.appendChild(link);

    link.click();

    link.remove();

    setTimeout(() => URL.revokeObjectURL(url), 1000);
}


let slmGenerating = false;

async function loadSLMModels() {
    const select = document.getElementById("slm-model");
    const status = document.getElementById("slm-status");
    const button = document.getElementById("slm-generate");

    if (!select || !status || !button) return;

    const previous = select.value;
    button.disabled = true;

    try {
        const response = await apiFetch("/api/slm/health");
        if (!response.ok) throw new Error("Health check failed");

        const data = await response.json();

        if (!select.isConnected) return;

        select.replaceChildren();

        for (const model of data.models) {
            const option = document.createElement("option");
            option.value = model;
            option.textContent = model;
            select.appendChild(option);
        }

        if (data.models.includes(previous)) {
            select.value = previous;
        } else if (data.model_available) {
            select.value = data.configured_model;
        }

        status.textContent = data.connected
            ? "Ollama connected | " + data.models.length + " installed model(s)"
            : "Ollama unavailable";

        button.disabled = slmGenerating ||
            !data.connected || !data.models.length;

    } catch (error) {
        status.textContent = "Connection error: " + error.message;
        button.disabled = true;
    }
}

async function generateSLMCode() {
    if (slmGenerating) return;

    const get = id => document.getElementById(id);

    const task = get("slm-task").value.trim();
    const button = get("slm-generate");
    const status = get("slm-status");
    const code = get("slm-code");
    const explanation = get("slm-explanation");
    const metrics = get("slm-metrics");

    if (!task) {
        status.textContent = "Enter a development task first.";
        return;
    }

    slmGenerating = true;
    button.disabled = true;
    status.textContent = "Generating code locally...";
    code.textContent = "";
    explanation.textContent = "";
    metrics.textContent = "";

    try {
        const response = await apiFetch("/api/slm/generate", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                task: task,
                model: get("slm-model").value,
                temperature: Number(get("slm-temperature").value),
                num_ctx: Number(get("slm-context").value),
                num_predict: Number(get("slm-output-limit").value)
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                typeof data.detail === "string"
                    ? data.detail : "Generation request rejected"
            );
        }

        code.textContent = data.code;
        explanation.textContent = data.explanation;
        metrics.textContent = JSON.stringify(data.metrics, null, 2);

        status.textContent =
            "Generation complete | Python syntax validated";

    } catch (error) {
        status.textContent = "Generation failed: " + error.message;
    } finally {
        slmGenerating = false;
        button.disabled = false;
    }
}
