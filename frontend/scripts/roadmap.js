
const roadmapTasks = [
    ["M02.01", "Application branding and visual design", "implemented"],
    ["M02.02", "Sidebar navigation", "verified"],
    ["M02.03", "Main overview dashboard", "verified"],
    ["M02.04", "Project creation interface", "verified"],
    ["M02.05", "Project selection and management", "implemented"],
    ["M02.06", "Code editor integration", "implemented"],
    ["M02.07", "Agent monitoring interface", "implemented"],
    ["M02.08", "Live activity feed", "implemented"],
    ["M02.09", "Progress tracking", "implemented"],
    ["M02.10", "System health indicators", "implemented"],
    ["M02.11", "Dark and light themes", "implemented"],
    ["M02.12", "Loading and error states", "implemented"],
    ["M02.13", "SQLite database initialization", "verified"],
    ["M02.14", "Project and experiment persistence", "implemented"],
    ["M02.15", "Backend API integration", "verified"],
    ["M02.16", "Settings and configuration", "implemented"],
    ["M03.01", "Import local Python projects", "implemented"],
    ["M03.02", "Import ZIP repositories", "implemented"],
    ["M03.03", "Clone supported Git repositories", "implemented"],
    ["M03.04", "Initialize Git version control", "implemented"],
    ["M03.05", "Capture immutable baseline snapshot", "implemented"],
    ["M03.06", "Create Agent A isolated workspace", "implemented"],
    ["M03.07", "Create Agent B isolated workspace", "implemented"],
    ["M03.08", "Repository file explorer", "implemented"],
    ["M03.09", "Track file additions", "implemented"],
    ["M03.10", "Track file modifications", "implemented"],
    ["M03.11", "Track file deletions and renames", "implemented"],
    ["M03.12", "Generate textual code differences", "implemented"],
    ["M03.13", "Save independent agent commits", "implemented"],
    ["M03.14", "Workspace reset functionality", "implemented"],
    ["M03.15", "Protect original repository", "implemented"],
    ["M03.16", "Validate file paths and restrict workspace access", "implemented"],
    ["M04.01", "Inspect laptop hardware", "verified"],
    ["M04.02", "Download and install Ollama", "verified"],
    ["M04.03", "Download suitable Qwen2.5-Coder model", "verified"],
    ["M04.04", "Verify local inference", "verified"],
    ["M04.05", "Implement model API client", "verified"],
    ["M04.06", "Create reusable prompt templates", "verified"],
    ["M04.07", "Configure model temperature", "verified"],
    ["M04.08", "Configure context and output limits", "verified"],
    ["M04.09", "Extract structured model responses", "verified"],
    ["M04.10", "Handle malformed responses", "verified"],
    ["M04.11", "Implement timeout and retry handling", "verified"],
    ["M04.12", "Track inference duration", "verified"],
    ["M04.13", "Track token usage", "verified"],
    ["M04.14", "Model selection interface", "implemented"],
    ["M04.15", "Connection health checks", "verified"],
    ["M05.01", "Reusable coding agent", "implemented"],
    ["M05.02", "Agent A", "implemented"],
    ["M05.03", "Agent B", "implemented"],
    ["M05.04", "Task assignment", "implemented"],
    ["M05.05", "Repository context", "implemented"],
    ["M05.06", "Relevant file selection", "implemented"],
    ["M05.07", "Task-specific prompts", "implemented"],
    ["M05.08", "Structured edit responses", "implemented"],
    ["M05.09", "Apply changes to isolated workspaces", "implemented"],
    ["M05.10", "Multi-file changes", "implemented"],
    ["M05.11", "Independent execution", "implemented"],
    ["M05.12", "Optional concurrent orchestration", "implemented"],
    ["M05.13", "Task lifecycle", "implemented"],
    ["M05.14", "Agent activity logs", "implemented"],
    ["M05.15", "Stored prompts and generated code", "implemented"],
    ["M05.16", "Failure handling", "implemented"],
    ["M05.17", "Cancellation", "implemented"],
    ["M05.18", "File authorization", "implemented"],
    ["M05.19", "Controlled scenarios", "implemented"],
    ["M05.20", "Reproducible fixture demonstration", "implemented"],
    ["M06.01", "Python source parser", "implemented"],
    ["M06.02", "AST representations", "implemented"],
    ["M06.03", "Module-level definitions", "implemented"],
    ["M06.04", "Functions", "implemented"],
    ["M06.05", "Asynchronous functions", "implemented"],
    ["M06.06", "Classes and methods", "implemented"],
    ["M06.07", "Variables and assignments", "implemented"],
    ["M06.08", "Imports", "implemented"],
    ["M06.09", "Function signatures", "implemented"],
    ["M06.10", "Decorators", "implemented"],
    ["M06.11", "Return statements", "implemented"],
    ["M06.12", "Function calls", "implemented"],
    ["M06.13", "Inheritance relationships", "implemented"],
    ["M06.14", "Qualified symbol identifiers", "implemented"],
    ["M06.15", "Source locations", "implemented"],
    ["M06.16", "Structural fingerprints", "implemented"],
    ["M06.17", "Invalid syntax handling", "implemented"],
    ["M06.18", "Repository-wide AST indexing", "implemented"],
    ["M06.19", "Interactive AST tree explorer", "implemented"],
    ["M06.20", "Structured AST export", "implemented"],
    ["M07.01", "Compare baseline AST with Agent A", "implemented"],
    ["M07.02", "Compare baseline AST with Agent B", "implemented"],
    ["M07.03", "Added functions", "implemented"],
    ["M07.04", "Deleted functions", "implemented"],
    ["M07.05", "Modified functions", "implemented"],
    ["M07.06", "Class and method changes", "implemented"],
    ["M07.07", "Function signature changes", "implemented"],
    ["M07.08", "Variable changes", "implemented"],
    ["M07.09", "Import changes", "implemented"],
    ["M07.10", "Inheritance changes", "implemented"],
    ["M07.11", "Changed function calls", "implemented"],
    ["M07.12", "Potential symbol renames", "implemented"],
    ["M07.13", "Ignore formatting-only changes", "implemented"],
    ["M07.14", "Identical agent modifications", "implemented"],
    ["M07.15", "Structured change records", "implemented"],
    ["M07.16", "Map changes to source", "implemented"],
    ["M07.17", "Side-by-side change viewer", "implemented"],
    ["M07.18", "Filtering and search", "implemented"],
    ["M07.19", "Export change reports", "implemented"],
    ["M08.01", "Conflict rule engine", "implemented"],
    ["M08.02", "Overlapping symbol detection", "implemented"],
    ["M08.03", "Delete-modify detection", "implemented"],
    ["M08.04", "Incompatible additions", "implemented"],
    ["M08.05", "Signature conflicts", "implemented"],
    ["M08.06", "Static dependency graph", "implemented"],
    ["M08.07", "Dependency conflicts", "implemented"],
    ["M08.08", "Import conflicts", "implemented"],
    ["M08.09", "Variable conflicts", "implemented"],
    ["M08.10", "Rename-reference heuristics", "implemented"],
    ["M08.11", "Class structure conflicts", "implemented"],
    ["M08.12", "File-level conflicts", "implemented"],
    ["M08.13", "Filter identical changes", "implemented"],
    ["M08.14", "Conflict severity", "implemented"],
    ["M08.15", "Human-readable explanations", "implemented"],
    ["M08.16", "Evidence and rule identifiers", "implemented"],
    ["M08.17", "Conflict visualization dashboard", "implemented"],
    ["M08.18", "Conflict filtering", "implemented"],
    ["M08.19", "Positive and negative cases", "implemented"],
    ["M08.20", "Automated rule tests", "implemented"],
    ["M08.21", "Export conflict reports", "implemented"],
    ["M09.01", "Extract conflicting code sections", "implemented"],
    ["M09.02", "Original code context", "implemented"],
    ["M09.03", "Both agents’ modifications", "implemented"],
    ["M09.04", "Applied task objectives", "implemented"],
    ["M09.05", "AST evidence", "implemented"],
    ["M09.06", "Dependency relationships", "implemented"],
    ["M09.07", "Relevant test retrieval", "implemented"],
    ["M09.08", "Context prioritization", "implemented"],
    ["M09.09", "Context-window management", "implemented"],
    ["M09.10", "Structured assessment prompt", "implemented"],
    ["M09.11", "Machine-readable output", "implemented"],
    ["M09.12", "Record requests and responses", "implemented"],
    ["M10.01", "Conflict resolver", "implemented"],
    ["M10.02", "Conflict-specific prompts", "implemented"],
    ["M10.03", "Generate candidate code", "implemented"],
    ["M10.04", "Preserve independent edits", "implemented"],
    ["M10.05", "Multi-file resolution", "implemented"],
    ["M10.06", "Extract structured patches", "implemented"],
    ["M10.07", "Validate patch format", "implemented"],
    ["M10.08", "Temporary workspace staging", "implemented"],
    ["M10.09", "Resolution explanations", "implemented"],
    ["M10.10", "Original and candidate comparison", "implemented"],
    ["M10.11", "Alternative candidates", "implemented"],
    ["M10.12", "Bounded retries", "implemented"],
    ["M10.13", "Test failure feedback", "implemented"],
    ["M10.14", "Unresolved conflict handling", "implemented"],
    ["M10.15", "Manual intervention", "implemented"],
    ["M10.16", "Model configuration", "implemented"],
    ["M10.17", "Resolution duration", "implemented"],
    ["M10.18", "Attempt history", "implemented"],
    ["M10.19", "Resolution Studio", "implemented"],
    ["M10.20", "Candidate approval and rejection", "implemented"],
    ["M11.01", "Validate Python syntax", "implemented"],
    ["M11.02", "Structural consistency", "implemented"],
    ["M11.03", "Detect duplicate or missing definitions", "implemented"],
    ["M11.04", "Discover existing project tests", "implemented"],
    ["M11.05", "Execute baseline tests", "implemented"],
    ["M11.06", "Execute individual agent tests", "implemented"],
    ["M11.07", "Execute candidate resolution tests", "implemented"],
    ["M11.08", "Task-specific acceptance tests", "implemented"],
    ["M11.09", "Detect regressions", "implemented"],
    ["M11.10", "Test execution timeout", "implemented"],
    ["M11.11", "Isolate execution of generated code", "implemented"],
    ["M11.12", "Restrict filesystem and network access", "implemented"],
    ["M11.13", "Capture test output and errors", "implemented"],
    ["M11.14", "Validation reports", "implemented"],
    ["M11.15", "Return test feedback to resolver", "implemented"],
    ["M11.16", "Enforce acceptance criteria", "implemented"],
    ["M11.17", "Validation Center interface", "implemented"],
    ["M11.18", "Prevent failed candidates from merging", "implemented"],
    ["M12.01", "Merge compatible independent changes", "implemented"],
    ["M12.02", "Merge validated conflict resolutions", "implemented"],
    ["M12.03", "Preserve unrelated modifications", "implemented"],
    ["M12.04", "Check baseline version consistency", "implemented"],
    ["M12.05", "Final combined validation", "implemented"],
    ["M12.06", "Pre-merge snapshot", "implemented"],
    ["M12.07", "Git merge commits", "implemented"],
    ["M12.08", "Rollback", "implemented"],
    ["M12.09", "Version history", "implemented"],
    ["M12.10", "Record accepted and rejected changes", "implemented"],
    ["M12.11", "Merge Manager interface", "implemented"],
    ["M12.12", "Export final merged repository", "implemented"],
    ["M13.01", "Define experimental research questions", "implemented"],
    ["M13.02", "Benchmark selection criteria", "implemented"],
    ["M13.03", "Controlled Python repositories", "implemented"],
    ["M13.04", "Paired agent tasks", "implemented"],
    ["M13.05", "Conflict-free scenarios", "implemented"],
    ["M13.06", "Overlapping conflict scenarios", "implemented"],
    ["M13.07", "Dependency conflict scenarios", "implemented"],
    ["M13.08", "Multi-file conflict scenarios", "implemented"],
    ["M13.09", "Independently reviewed labels (AI review, human sign-off pending)", "implemented"],
    ["M13.10", "Task-specific acceptance tests", "implemented"],
    ["M13.11", "Investigate suitable CooperBench tasks", "implemented"],
    ["M13.12", "Git-based textual baseline", "implemented"],
    ["M13.13", "AST-based detection experiments", "implemented"],
    ["M13.14", "SLM-only resolution baseline", "implemented"],
    ["M13.15", "AST-assisted resolution experiments", "implemented"],
    ["M13.16", "Repeated experiment runs", "implemented"],
    ["M13.17", "Record model parameters and seeds where supported", "implemented"],
    ["M13.18", "Record hardware and software configuration", "implemented"],
    ["M13.19", "Batch experiment runner", "implemented"],
    ["M13.20", "Save complete experiment artifacts", "implemented"],
    ["M13.21", "Experiment Lab interface", "implemented"],
    ["M14.01", "True positives", "implemented"],
    ["M14.02", "True negatives", "implemented"],
    ["M14.03", "False positives", "implemented"],
    ["M14.04", "False negatives", "implemented"],
    ["M14.05", "Detection precision", "implemented"],
    ["M14.06", "Detection recall", "implemented"],
    ["M14.07", "F1-score", "implemented"],
    ["M14.08", "Detection accuracy", "implemented"],
    ["M14.09", "Resolution success rate", "implemented"],
    ["M14.10", "Test pass rate", "implemented"],
    ["M14.11", "Task preservation", "implemented"],
    ["M14.12", "Detection latency", "implemented"],
    ["M14.13", "Resolution latency", "implemented"],
    ["M14.14", "Total execution time", "implemented"],
    ["M14.15", "CPU and RAM consumption", "implemented"],
    ["M14.16", "GPU memory where available", "implemented"],
    ["M14.17", "Compare experimental approaches", "implemented"],
    ["M14.18", "Results by conflict category", "implemented"],
    ["M14.19", "Analyze failed resolutions", "implemented"],
    ["M14.20", "Quantify uncertainty and variability", "implemented"],
    ["M14.21", "Research charts", "implemented"],
    ["M14.22", "Publication-ready tables", "implemented"],
    ["M14.23", "Export raw experimental data", "implemented"],
    ["M14.24", "Research Analytics dashboard", "implemented"],
    ["M15.01", "Integrate all backend modules", "implemented"],
    ["M15.02", "Integrate all dashboard screens", "implemented"],
    ["M15.03", "End-to-end workflow", "implemented"],
    ["M15.04", "Test API endpoints", "implemented"],
    ["M15.05", "Test database persistence", "implemented"],
    ["M15.06", "Agent failure recovery", "implemented"],
    ["M15.07", "Test invalid repository inputs", "implemented"],
    ["M15.08", "Test model connection failures", "implemented"],
    ["M15.09", "Test cancellation and timeout behavior", "implemented"],
    ["M15.10", "Test application restart recovery", "implemented"],
    ["M15.11", "Review file access restrictions", "implemented"],
    ["M15.12", "Review generated-code execution safety", "implemented"],
    ["M15.13", "Optimize performance", "implemented"],
    ["M15.14", "Improve UI consistency", "implemented"],
    ["M15.15", "Backup and restore", "implemented"],
    ["M15.16", "Verify Windows installation", "implemented"],
    ["M15.17", "Final installation package", "implemented"],
    ["M15.18", "Reproducible demonstration mode", "implemented"],
    ["M15.19", "End-to-end acceptance testing", "implemented"],
    ["M15.20", "Resolve critical defects", "implemented"],
    ["M16.01", "Finalize project requirements", "implemented"],
    ["M16.02", "System architecture", "implemented"],
    ["M16.03", "Use-case diagrams", "implemented"],
    ["M16.04", "Data flow diagrams", "implemented"],
    ["M16.05", "Sequence diagrams", "implemented"],
    ["M16.06", "Class diagrams", "implemented"],
    ["M16.07", "Database ER diagram", "implemented"],
    ["M16.08", "Algorithms and pseudocode", "implemented"],
    ["M16.09", "API documentation", "implemented"],
    ["M16.10", "Developer documentation", "implemented"],
    ["M16.11", "Installation guide", "implemented"],
    ["M16.12", "User manual", "implemented"],
    ["M16.13", "Experimental methodology", "implemented"],
    ["M16.14", "Results and discussion", "implemented"],
    ["M16.15", "Limitations and threats to validity", "implemented"],
    ["M16.16", "Future scope", "implemented"],
    ["M16.17", "Verify references and citations", "implemented"],
    ["M16.18", "Final project report", "implemented"],
    ["M16.19", "Presentation slides", "implemented"],
    ["M16.20", "Demonstration script", "implemented"],
    ["M16.21", "Viva questions and answers", "implemented"],
    ["M16.22", "Package source code and research artifacts", "implemented"]
];

function getRoadmapTasks() {

    let saved = {};

    try {
        saved = JSON.parse(
            localStorage.getItem("conflictlab_roadmap") || "{}"
        ) || {};
    } catch {}

    return roadmapTasks.map(([id, name, status]) => [
        id,
        name,
        ["pending", "partial", "implemented", "verified"]
            .includes(saved[id]) ? saved[id] : status
    ]);
}

function renderRoadmap() {

    const tasks = getRoadmapTasks();

    // M01 has a fixed foundation card outside the editable task list.
    const total = tasks.length + 12;
    const implemented = 12 + tasks.filter(
        t => ["implemented", "verified"].includes(t[2])
    ).length;

    const verified = tasks.filter(
        t => t[2] === "verified"
    ).length;

    const percent = (implemented / total * 100)
        .toFixed(1);

    return `
        <div class="breadcrumb">
            System / Project Roadmap
        </div>

        <div class="dashboard-heading">
            <div>
                <h1>Project Roadmap</h1>
                <p class="page-description">
                    Track implementation and acceptance testing.
                </p>
            </div>

            <button class="btn btn-secondary"
                    onclick="resetRoadmap()">
                Reset statuses
            </button>
        </div>

        <div class="roadmap-stats">

            <section class="card dashboard-section">
                <p>Implemented tasks</p>
                <h1>${implemented} / ${total}</h1>
            </section>

            <section class="card dashboard-section">
                <p>Verified editable tasks</p>
                <h1>${verified} / ${tasks.length}</h1>
            </section>

            <section class="card dashboard-section">
                <p>Tracked task implementation</p>
                <h1>${percent}%</h1>
            </section>

        </div>

        <section class="card dashboard-section">

            <h2>Milestone 01 - Project Foundation</h2>

            <p>Environment and foundation implemented.</p>

            <p class="page-description">
                12/12 implementation tasks completed.
            </p>

        </section>

        <section class="card dashboard-section">

            <h2>Milestone 02 - Application Dashboard</h2>

            <p class="page-description">
                Weight: 5% | Cumulative target: 8%
            </p>

            <div class="roadmap-progress">
                <div style="width:${tasks.filter(t => t[0].startsWith("M02.") && ["implemented", "verified"].includes(t[2])).length / 16 * 100}%"></div>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Task ID</th>
                        <th>Implementation task</th>
                        <th>Status</th>
                    </tr>
                </thead>

                <tbody>

                    ${tasks.filter(t => t[0].startsWith("M02.")).map(([id, name, status]) => `
                        <tr>
                            <td>${id}</td>
                            <td>${name}</td>
                            <td>
                                <select
                                    class="form-control roadmap-select"
                                    onchange="updateRoadmap('${id}', this.value)">

                                    ${[
                                        ["pending", "Pending"],
                                        ["partial", "In progress"],
                                        ["implemented", "Implemented"],
                                        ["verified", "Verified"]
                                    ].map(([value, label]) => `
                                        <option value="${value}"
                                            ${status === value ? "selected" : ""}>
                                            ${label}
                                        </option>
                                    `).join("")}

                                </select>
                            </td>
                        </tr>
                    `).join("")}

                </tbody>
            </table>

        </section>

        <section class="card dashboard-section">

            <h2>Milestone 03 - Repository and Workspace Management</h2>

            <p class="page-description">
                Weight: 5% | Cumulative target: 13%
            </p>

            <p>
                16/16 tasks implemented.
                Final regression: 17/17 suites passed.
            </p>

            <p class="page-description">
                Outstanding acceptance evidence is recorded
                in the project test report.
            </p>

            <table>
                <thead>
                    <tr>
                        <th>Task ID</th>
                        <th>Implementation task</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    ${tasks.filter(t => t[0].startsWith("M03.")).map(([id, name, status]) => `
                        <tr>
                            <td>${id}</td>
                            <td>${name}</td>
                            <td>
                                <select class="form-control roadmap-select"
                                    onchange="updateRoadmap('${id}', this.value)">
                                    ${[
                                        ["pending", "Pending"],
                                        ["partial", "In progress"],
                                        ["implemented", "Implemented"],
                                        ["verified", "Verified"]
                                    ].map(([value, label]) => `
                                        <option value="${value}"
                                            ${status === value ? "selected" : ""}>
                                            ${label}
                                        </option>
                                    `).join("")}
                                </select>
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>

        </section>


        <section class="card dashboard-section">

            <h2>Milestone 04 - Local SLM Integration</h2>

            <p class="page-description">
                Weight: 5% | Cumulative target: 18%
            </p>

            <p>
                15/15 tasks implemented.
                M04 acceptance: 29/29 checks passed.
            </p>

            <p>
                Qwen2.5-Coder 3B | Local Ollama inference
                | Structured Python generation
            </p>

            <div class="roadmap-progress">
                <div style="width:${tasks.filter(t =>
                    t[0].startsWith("M04.") &&
                    ["implemented", "verified"].includes(t[2])
                ).length / 15 * 100}%"></div>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Task ID</th>
                        <th>Implementation task</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    ${tasks.filter(t =>
                        t[0].startsWith("M04.")
                    ).map(([id, name, status]) => `
                        <tr>
                            <td>${id}</td>
                            <td>${name}</td>
                            <td>
                                <select class="form-control roadmap-select"
                                    onchange="updateRoadmap('${id}', this.value)">
                                    ${[
                                        ["pending", "Pending"],
                                        ["partial", "In progress"],
                                        ["implemented", "Implemented"],
                                        ["verified", "Verified"]
                                    ].map(([value, label]) => `
                                        <option value="${value}"
                                            ${status === value ? "selected" : ""}>
                                            ${label}
                                        </option>
                                    `).join("")}
                                </select>
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>

        </section>

        ${[
            ["05", "Multi-agent coding framework", 26],
            ["06", "Python AST analysis", 35],
            ["07", "Structural change detection", 42, 19],
            ["08", "Conflict detection engine", 50, 21],
            ["09", "Conflict context and reasoning", 55, 12],
            ["10", "SLM-assisted conflict resolution", 65, 20],
            ["11", "Automated validation engine", 73, 18],
            ["12", "Merge and rollback system", 78, 12],
            ["13", "Benchmark and experiment framework", 85, 21],
            ["14", "Research analytics and evaluation", 91, 24],
            ["15", "Integration, reliability and packaging", 96, 20],
            ["16", "Documentation and final submission", 100, 22]
        ].map(([number, name, weight, total = 20]) => `
        <section class="card dashboard-section">

            <h2>Milestone ${number} - ${name}</h2>
            <p>${total}/${total} tasks implemented. Cumulative implementation weight through this milestone is ${weight}%.</p>
            ${number === "11" ? `<p>Docker validation was verified in a controlled experiment.
                The standard dashboard runs static checks only.</p>` : ""}
            ${number === "12" ? `<p>Integration was tested in disposable repositories.
                Merge Manager offers preview only while live writes are disabled.</p>` : ""}
            <p class="page-description">
                See the test report for verification scope. Owner acceptance is tracked separately.
                Browser status overrides are local to this device.
            </p>

            <div class="roadmap-progress">
                <div style="width:${tasks.filter(t =>
                    t[0].startsWith("M" + number + ".") &&
                    ["implemented", "verified"].includes(t[2])
                ).length / total * 100}%"></div>
            </div>

            <table>
                <thead>
                    <tr>
                        <th>Task ID</th>
                        <th>Implementation task</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    ${tasks.filter(t =>
                        t[0].startsWith("M" + number + ".")
                    ).map(([id, name, status]) => `
                        <tr>
                            <td>${id}</td>
                            <td>${name}</td>
                            <td>
                                <select class="form-control roadmap-select"
                                    onchange="updateRoadmap('${id}', this.value)">
                                    ${[
                                        ["pending", "Pending"],
                                        ["partial", "In progress"],
                                        ["implemented", "Implemented"],
                                        ["verified", "Verified"]
                                    ].map(([value, label]) => `
                                        <option value="${value}"
                                            ${status === value ? "selected" : ""}>
                                            ${label}
                                        </option>
                                    `).join("")}
                                </select>
                            </td>
                        </tr>
                    `).join("")}
                </tbody>
            </table>

        </section>
        `).join("")}

        <p class="page-description text-small">
            Statuses are manually maintained and stored in this browser.
            Mark tasks verified only after successful testing.
        </p>
    `;
}

function updateRoadmap(id, status) {

    const saved = Object.fromEntries(
        getRoadmapTasks().map(([id, name, status]) => [id, status])
    );

    saved[id] = status;

    localStorage.setItem(
        "conflictlab_roadmap",
        JSON.stringify(saved)
    );

    refreshRoadmap();
}

function refreshRoadmap() {

    const container = document.getElementById(
        "roadmap-container"
    );

    if (container) {
        container.innerHTML = renderRoadmap();
    }
}

function resetRoadmap() {

    if (!confirm("Reset manually updated task statuses?")) {
        return;
    }

    localStorage.removeItem("conflictlab_roadmap");

    refreshRoadmap();
}
