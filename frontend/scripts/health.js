
let systemHealthTimer = null;
let systemHealthLoading = false;

function renderSystemHealth() {

    return `
        <div class="breadcrumb">
            System / Environment Health
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Environment Health</h1>
                <p class="page-description">
                    Monitor local hardware and application services.
                </p>
            </div>

            <button class="btn btn-secondary"
                    onclick="loadSystemHealth()">
                Refresh
            </button>
        </div>

        <p id="system-health-status"
           class="page-description">
            Checking system...
        </p>

        <div id="system-health-content"></div>

        <p class="page-description text-small">
            Hardware measurements refresh every 5 seconds.
        </p>
    `;
}


function healthMetric(label, value, detail) {

    const percentage = Math.max(
        0, Math.min(100, Number(value) || 0)
    );

    const color = percentage >= 90
        ? "#b42318"
        : percentage >= 75
        ? "#b7791f"
        : "#2458a6";

    return `
        <section class="card dashboard-section">

            <p class="page-description">
                ${escapeHtml(label)}
            </p>

            <h1>${percentage.toFixed(1)}%</h1>

            <div class="system-meter">
                <div style="
                    width:${percentage}%;
                    background:${color};
                "></div>
            </div>

            <p class="page-description">
                ${escapeHtml(detail)}
            </p>

        </section>
    `;
}


function healthTable(title, rows) {

    return `
        <section class="card dashboard-section">

            <h2>${escapeHtml(title)}</h2>

            <table>
                <tbody>
                    ${rows.map(([name, value]) => `
                        <tr>
                            <td>${escapeHtml(name)}</td>
                            <td>${escapeHtml(value)}</td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>

        </section>
    `;
}


async function loadSystemHealth() {

    const content = document.getElementById(
        "system-health-content"
    );

    const status = document.getElementById(
        "system-health-status"
    );

    if (!content || systemHealthLoading) return;

    systemHealthLoading = true;

    try {

        const response = await apiFetch(
            "/api/system/health",
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("System health request failed.");
        }

        const data = await response.json();

        if (!content.isConnected) return;

        const gpu = data.gpu.devices[0];

        content.innerHTML = `

            <div class="system-health-grid">

                ${healthMetric(
                    "CPU usage",
                    data.cpu.usage,
                    data.cpu.physical_cores + " physical cores | " +
                    data.cpu.logical_cores + " logical cores"
                )}

                ${healthMetric(
                    "RAM usage",
                    data.memory.usage,
                    data.memory.used_gb + " / " +
                    data.memory.total_gb + " GB"
                )}

                ${healthMetric(
                    "Disk usage",
                    data.disk.usage,
                    data.disk.free_gb + " GB available"
                )}

                ${gpu
                    ? healthMetric(
                        "GPU utilization",
                        gpu.utilization,
                        gpu.name
                    )
                    : healthTable("GPU", [
                        ["Monitoring", "Unavailable"]
                    ])
                }

            </div>

            <div class="agent-grid">

                ${healthTable("Application services", [
                    ["FastAPI", data.backend],
                    ["SQLite", data.database],
                    ["Ollama", data.ollama.status],
                    ["Configured model", data.ollama.configured_model],
                    ["Model installed",
                        data.ollama.model_available === null
                        ? "Not checked"
                        : data.ollama.model_available
                        ? "Yes" : "No"
                    ],
                    ["Application version", data.version]
                ])}

                ${healthTable("Development environment", [
                    ["Operating system", data.os],
                    ["Python version", data.python],
                    ["Processor", data.cpu.name],
                    ["Environment", data.environment]
                ])}

            </div>

            ${gpu ? healthTable("GPU information", [
                ["Graphics processor", gpu.name],
                ["Total VRAM", gpu.memory_total_mb + " MB"],
                ["Used VRAM", gpu.memory_used_mb + " MB"],
                ["Temperature", gpu.temperature + " C"]
            ]) : ""}

            ${healthTable("Installed Ollama models",
                data.ollama.models.length
                ? data.ollama.models.map(
                    model => ["Model", model]
                )
                : [["Models", "None reported"]]
            )}

        `;

        status.textContent =
            "Connected | Last updated: " +
            new Date().toLocaleTimeString();

        status.style.color = "var(--success)";

    } catch (error) {

        if (!content.isConnected) return;

        status.textContent =
            "Monitoring unavailable: " + error.message;

        status.style.color = "var(--danger)";

    } finally {

        systemHealthLoading = false;
    }
}


function initializeSystemHealth() {

    disposeSystemHealth();

    loadSystemHealth();

    systemHealthTimer = setInterval(
        loadSystemHealth, 5000
    );
}


function disposeSystemHealth() {

    if (systemHealthTimer !== null) {

        clearInterval(systemHealthTimer);

        systemHealthTimer = null;
    }
}
