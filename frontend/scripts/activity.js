
let activityTimer = null;
let activityRequestRunning = false;

function renderActivity() {

    return `
        <div class="breadcrumb">
            System / Activity Logs
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Activity Logs</h1>
                <p class="page-description">
                    Monitor recorded application events.
                </p>
            </div>

            <button class="btn btn-secondary"
                    onclick="loadActivity()">
                Refresh
            </button>
        </div>

        <section class="card dashboard-section">

            <div class="section-toolbar">
                <h2>Activity feed</h2>
                <span id="activity-status">
                    Connecting...
                </span>
            </div>

            <p id="activity-summary"
               class="page-description">
                Loading activity...
            </p>

            <table>
                <thead>
                    <tr>
                        <th>Event ID</th>
                        <th>Action</th>
                        <th>Description</th>
                        <th>Project ID</th>
                        <th>Timestamp (UTC)</th>
                    </tr>
                </thead>

                <tbody id="activity-table">
                    <tr>
                        <td colspan="5">
                            Loading...
                        </td>
                    </tr>
                </tbody>
            </table>

        </section>

        <p class="page-description text-small">
            Automatically refreshes every 5 seconds.
            Showing up to 100 recent recorded events.
        </p>
    `;
}


async function loadActivity() {

    const table = document.getElementById(
        "activity-table"
    );

    const status = document.getElementById(
        "activity-status"
    );

    const summary = document.getElementById(
        "activity-summary"
    );

    if (!table || activityRequestRunning) return;

    activityRequestRunning = true;

    try {

        const response = await apiFetch(
            "/api/activity?limit=100",
            { cache: "no-store" }
        );

        if (!response.ok) {
            throw new Error("Unable to retrieve activity.");
        }

        const records = await response.json();

        if (!table.isConnected) return;

        table.replaceChildren();

        if (!records.length) {

            const row = table.insertRow();
            const cell = row.insertCell();

            cell.colSpan = 5;
            cell.className = "dashboard-empty";
            cell.textContent = "No recorded activity.";
        }

        records.forEach(record => {

            const row = table.insertRow();

            const values = [
                record.id,
                record.action,
                record.message,
                record.project_id ?? "-",
                record.created_at
            ];

            values.forEach(value => {
                row.insertCell().textContent =
                    String(value ?? "-");
            });
        });

        status.textContent = "Live";
        status.style.color = "var(--success)";

        summary.textContent =
            records.length + " recent events | Updated " +
            new Date().toLocaleTimeString();

    } catch (error) {

        if (!table.isConnected) return;

        status.textContent = "Disconnected";
        status.style.color = "var(--danger)";

        summary.textContent = error.message;

    } finally {

        activityRequestRunning = false;
    }
}


function initializeActivity() {

    disposeActivity();

    loadActivity();

    activityTimer = setInterval(loadActivity, 5000);
}


function disposeActivity() {

    if (activityTimer !== null) {

        clearInterval(activityTimer);

        activityTimer = null;
    }
}
