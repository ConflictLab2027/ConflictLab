/* Conflict Lab - Baseline-relative change detection */

function renderChanges() {

    return `
        <div class="breadcrumb">
            Analysis / Structural Changes
        </div>

        <h1>Structural Changes</h1>

        <p class="page-description">
            Detect independent agent changes against
            the immutable repository baseline.
        </p>

        ${renderStructuralPanel()}

        <section class="card changes-card">

            <div class="section-toolbar changes-toolbar">
                <h2>File Change Detection</h2>

                <button class="btn btn-primary"
                        id="scan-additions-button"
                        onclick="scanFileAdditions()">
                    Scan Both Agents
                </button>
            </div>

            <p id="changes-project" class="text-muted">
                Loading active project...
            </p>

            <p id="changes-status" role="status"
               aria-live="polite">
                Ready to scan.
            </p>

        </section>

        <section class="changes-grid" style="
            display:grid;
            grid-template-columns:repeat(2,minmax(0,1fr));
            gap:16px;
            margin-top:16px;
        ">

            <div class="card changes-card">
                <h2>Agent A</h2>
                <div id="changes-agent-a">
                    Awaiting scan.
                </div>
            </div>

            <div class="card changes-card">
                <h2>Agent B</h2>
                <div id="changes-agent-b">
                    Awaiting scan.
                </div>
            </div>

        </section>

    `;
}


function renderAdditionResult(container, data) {

    container.replaceChildren();

    const summary = document.createElement("h3");

    summary.textContent =
        data.added_count + " added file(s)";

    container.appendChild(summary);

    const details = document.createElement("p");

    details.className = "text-muted";

    details.textContent =
        "Baseline: " + data.baseline_file_count +
        " | Current: " + data.current_file_count +
        " | Added bytes: " + data.added_bytes;

    container.appendChild(details);

    if (data.added_count === 0) {

        const empty = document.createElement("p");

        empty.textContent = "No new files detected.";

        container.appendChild(empty);

        return;
    }

    for (const file of data.added_files) {

        const item = document.createElement("div");

        item.style.padding = "12px 0";
        item.style.borderTop = "1px solid currentColor";

        const name = document.createElement("strong");

        name.textContent = "+ " + file.path;
        name.style.color = "#16a34a";
        name.style.overflowWrap = "anywhere";

        const size = document.createElement("p");

        size.textContent = file.size + " bytes | Added";

        const hash = document.createElement("small");

        hash.className = "text-muted";
        hash.style.overflowWrap = "anywhere";

        hash.textContent = "SHA-256: " + file.sha256;

        item.append(name, size, hash);

        appendDiffButton(item, data, file.path);

        container.appendChild(item);
    }
}


async function scanFileAdditions() {

    const button = document.getElementById(
        "scan-additions-button"
    );

    const status = document.getElementById(
        "changes-status"
    );

    const projectLabel = document.getElementById(
        "changes-project"
    );

    const agentA = document.getElementById(
        "changes-agent-a"
    );

    const agentB = document.getElementById(
        "changes-agent-b"
    );

    if (!button || button.disabled) return;

    const projectId = localStorage.getItem(
        "conflictlab_active_project"
    );

    if (!projectId) {

        projectLabel.textContent =
            "No active project selected.";

        status.textContent =
            "Select a project from the Projects page.";

        return;
    }

    const isCurrent = () =>
        button.isConnected &&
        localStorage.getItem(
            "conflictlab_active_project"
        ) === projectId;

    button.disabled = true;

    status.textContent = "Scanning agent workspaces...";

    agentA.textContent = "Scanning...";
    agentB.textContent = "Scanning...";

    try {

        const projectResponse = await apiFetch(
            "/api/projects/" + projectId
        );

        const project = await projectResponse.json();

        if (!isCurrent()) return;

        if (!projectResponse.ok) {
            throw new Error("Active project unavailable.");
        }

        projectLabel.textContent =
            "Active project: " + project.name;

        async function scanAgent(agent, container) {

            try {

                const response = await apiFetch(
                    "/api/changes/project/" +
                    projectId +
                    "/all?agent=" +
                    agent
                );

                const data = await response.json();

                if (!isCurrent()) return false;

                if (!response.ok) {

                    throw new Error(
                        typeof data.detail === "string"
                            ? data.detail
                            : "Scan failed."
                    );
                }

                renderUnifiedChanges(container, data);
            renderAgentCommitPanel(
                container,
                data.project_id,
                data.agent_name
            );
            renderWorkspaceResetPanel(
                container,
                data.project_id,
                data.agent_name
            );

                return true;

            } catch (error) {

                if (isCurrent()) {
                    container.textContent = error.message;
                }

                return false;
            }
        }

        const results = await Promise.all([
            scanAgent("agent_a", agentA),
            scanAgent("agent_b", agentB)
        ]);

        if (!isCurrent()) return;

        status.textContent = results.every(Boolean)
            ? "Both agent scans completed successfully."
            : "Scan completed with errors.";

    } catch (error) {

        if (isCurrent()) {
            status.textContent = error.message;
            agentA.textContent = "Scan unavailable.";
            agentB.textContent = "Scan unavailable.";
        }

    } finally {

        if (button.isConnected) {
            button.disabled = false;
        }
    }
}




function renderModificationResult(container, data) {

    const section = document.createElement("section");

    section.style.marginTop = "20px";
    section.style.paddingTop = "16px";
    section.style.borderTop = "1px solid currentColor";

    const heading = document.createElement("h3");

    heading.textContent =
        data.modified_count + " modified file(s)";

    section.appendChild(heading);

    if (data.modified_count === 0) {

        const empty = document.createElement("p");

        empty.textContent = "No modified files detected.";

        section.appendChild(empty);
        container.appendChild(section);

        return;
    }

    for (const file of data.modified_files) {

        const item = document.createElement("div");

        item.style.padding = "12px 0";
        item.style.borderTop = "1px solid currentColor";
        item.style.overflowWrap = "anywhere";

        const name = document.createElement("strong");

        name.textContent = "~ " + file.path;
        name.style.color = "#d97706";

        const size = document.createElement("p");

        size.textContent =
            "Original: " + file.original_size +
            " bytes | Current: " + file.current_size +
            " bytes";

        const difference = document.createElement("p");

        const delta = file.size_difference;

        difference.textContent =
            "Size difference: " +
            (delta > 0 ? "+" : "") +
            delta + " bytes";

        const originalHash = document.createElement("p");

        originalHash.className = "text-muted";
        originalHash.style.fontSize = "12px";

        originalHash.textContent =
            "Original SHA-256: " + file.original_sha256;

        const currentHash = document.createElement("p");

        currentHash.className = "text-muted";
        currentHash.style.fontSize = "12px";

        currentHash.textContent =
            "Current SHA-256: " + file.current_sha256;

        item.append(
            name,
            size,
            difference,
            originalHash,
            currentHash
        );

        appendDiffButton(item, data, file.path);

        section.appendChild(item);
    }

    container.appendChild(section);
}



function renderUnifiedChanges(container, data) {

    renderAdditionResult(container, data);
    renderModificationResult(container, data);
    renderDeletionResult(container, data);
    renderRenameResult(container, data);
    renderAmbiguousMatches(container, data);

    const summary = document.createElement("h3");

    summary.textContent =
        data.total_changes + " total change(s)";

    summary.style.marginBottom = "16px";

    container.prepend(summary);
}


function createChangeSection(container, headingText) {

    const section = document.createElement("section");

    section.style.marginTop = "20px";
    section.style.paddingTop = "16px";
    section.style.borderTop = "1px solid currentColor";
    section.style.overflowWrap = "anywhere";

    const heading = document.createElement("h3");

    heading.textContent = headingText;

    section.appendChild(heading);
    container.appendChild(section);

    return section;
}


function appendChangeText(container, value, muted = false) {

    const paragraph = document.createElement("p");

    paragraph.textContent = value;

    if (muted) {
        paragraph.className = "text-muted";
        paragraph.style.fontSize = "12px";
    }

    container.appendChild(paragraph);
}


function createChangeItem(section, label, color) {

    const item = document.createElement("div");

    item.style.padding = "12px 0";
    item.style.borderTop = "1px solid currentColor";
    item.style.overflowWrap = "anywhere";

    const name = document.createElement("strong");

    name.textContent = label;
    name.style.color = color;

    item.appendChild(name);
    section.appendChild(item);

    return item;
}


function renderDeletionResult(container, data) {

    const section = createChangeSection(
        container,
        data.deleted_count + " deleted file(s)"
    );

    if (data.deleted_count === 0) {

        appendChangeText(
            section,
            "No deleted files detected."
        );

        return;
    }

    appendChangeText(
        section,
        "Deleted bytes: " + data.deleted_bytes
    );

    for (const file of data.deleted_files) {

        const item = createChangeItem(
            section,
            "- " + file.path,
            "#dc2626"
        );

        appendChangeText(
            item,
            "Original size: " + file.size + " bytes"
        );

        appendChangeText(
            item,
            "Original SHA-256: " + file.sha256,
            true
        );

        appendDiffButton(item, data, file.path);
    }
}


function renderRenameResult(container, data) {

    const section = createChangeSection(
        container,
        data.renamed_count + " renamed file(s)"
    );

    if (data.renamed_count === 0) {

        appendChangeText(
            section,
            "No rename candidates detected."
        );

        return;
    }

    for (const file of data.renamed_files) {

        const item = createChangeItem(
            section,
            file.original_path + " \u2192 " + file.current_path,
            "#3b82f6"
        );

        appendChangeText(
            item,
            "Original path: " + file.original_path
        );

        appendChangeText(
            item,
            "Current path: " + file.current_path
        );

        appendChangeText(
            item,
            "Size: " + file.size + " bytes"
        );

        appendChangeText(
            item,
            "Match: Exact-content rename candidate"
        );

        appendChangeText(
            item,
            "SHA-256: " + file.sha256,
            true
        );

        appendDiffButton(item, data, file.current_path);
    }
}


function renderAmbiguousMatches(container, data) {

    const section = createChangeSection(
        container,
        data.ambiguous_count + " ambiguous rename group(s)"
    );

    if (data.ambiguous_count === 0) {

        appendChangeText(
            section,
            "No ambiguous rename matches."
        );

        return;
    }

    appendChangeText(
        section,
        "These candidates remain classified as additions and deletions."
    );

    for (const match of data.ambiguous_matches) {

        const item = createChangeItem(
            section,
            "Ambiguous rename match",
            "#d97706"
        );

        appendChangeText(
            item,
            "Original paths: " + match.original_paths.join(", ")
        );

        appendChangeText(
            item,
            "Current paths: " + match.current_paths.join(", ")
        );

        appendChangeText(
            item,
            match.reason
        );

        appendChangeText(
            item,
            "SHA-256: " + match.sha256,
            true
        );
    }
}


function appendDiffButton(container, data, filePath) {

    const button = document.createElement("button");

    button.type = "button";
    button.className = "btn btn-primary";
    button.textContent = "View Diff";

    button.style.display = "block";
    button.style.marginTop = "12px";

    button.addEventListener("click", () => {

        openFileDiff(
            data.project_id,
            data.agent_name,
            filePath
        );

    });

    container.appendChild(button);
}

let diffRequestId = 0;

async function openFileDiff(projectId, agentName, filePath) {

    const activeProject = localStorage.getItem(
        "conflictlab_active_project"
    );

    if (String(projectId) !== activeProject) return;

    const previous = document.getElementById("file-diff-dialog");

    if (previous) {
        previous.close();
        previous.remove();
    }

    const requestId = ++diffRequestId;

    const dialog = document.createElement("dialog");

    dialog.id = "file-diff-dialog";
    dialog.className = "card diff-dialog";
    dialog.setAttribute("aria-labelledby", "diff-dialog-title");

    dialog.style.width = "min(1200px, 94vw)";
    dialog.style.maxWidth = "94vw";
    dialog.style.maxHeight = "90vh";
    dialog.style.boxSizing = "border-box";
    dialog.style.overflow = "auto";
    dialog.style.overflowWrap = "anywhere";
    dialog.style.margin = "auto";
    dialog.style.padding = "clamp(12px, 2vw, 24px)";
    dialog.style.borderRadius = "12px";
    dialog.style.border = "1px solid currentColor";
    dialog.style.background = "var(--card-bg, Canvas)";
    dialog.style.color = "var(--text-primary, CanvasText)";

    dialog.style.colorScheme =
        getComputedStyle(document.documentElement).colorScheme;

    const toolbar = document.createElement("div");
    toolbar.className = "section-toolbar";
    toolbar.style.display = "flex";
    toolbar.style.flexWrap = "wrap";
    toolbar.style.alignItems = "center";
    toolbar.style.justifyContent = "space-between";
    toolbar.style.gap = "12px";

    const title = document.createElement("h2");
    title.id = "diff-dialog-title";
    title.textContent = "File Differences";

    const closeButton = document.createElement("button");
    closeButton.className = "btn";
    closeButton.type = "button";
    closeButton.textContent = "Close";

    closeButton.addEventListener("click", () => {
        dialog.close();
    });

    toolbar.append(title, closeButton);

    const metadata = document.createElement("p");
    metadata.className = "text-muted";
    metadata.style.overflowWrap = "anywhere";

    metadata.textContent =
        (agentName === "agent_a" ? "Agent A" : "Agent B")
        + " | " + filePath;

    const content = document.createElement("div");
    content.setAttribute("aria-live", "polite");
    content.textContent = "Loading file differences...";

    dialog.append(toolbar, metadata, content);

    dialog.addEventListener("close", () => {
        dialog.remove();
    });

    document.body.appendChild(dialog);

    dialog.showModal();

    const isCurrent = () =>
        requestId === diffRequestId &&
        dialog.isConnected &&
        dialog.open &&
        localStorage.getItem(
            "conflictlab_active_project"
        ) === String(projectId);

    try {

        const params = new URLSearchParams({
            agent: agentName,
            path: filePath,
            context_lines: "3"
        });

        const response = await apiFetch(
            "/api/changes/project/" +
            encodeURIComponent(projectId) +
            "/diff?" + params.toString()
        );

        const data = await response.json();

        if (!isCurrent()) return;

        if (!response.ok) {

            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Unable to retrieve file differences."
            );
        }

        renderFileDiff(content, data);

    } catch (error) {

        if (isCurrent()) {
            content.replaceChildren();

            const warning = document.createElement("p");

            warning.setAttribute("role", "alert");

            warning.textContent =
                "Unable to load diff: " + error.message;

            warning.style.padding = "12px";
            warning.style.borderRadius = "8px";
            warning.style.background = "rgba(239,68,68,0.15)";

            const retry = document.createElement("button");

            retry.type = "button";
            retry.className = "btn btn-primary";
            retry.textContent = "Retry";

            retry.addEventListener("click", () => {
                openFileDiff(projectId, agentName, filePath);
            });

            content.append(warning, retry);
        }
    }
}


function renderFileDiff(container, data) {

    container.replaceChildren();

    const heading = document.createElement("h3");

    heading.textContent =
        "Change type: " + data.change_type;

    container.appendChild(heading);

    const status = document.createElement("p");

    if (data.is_binary) {

        status.textContent =
            "Binary or unsupported text encoding. " +
            "Textual comparison is unavailable.";

        status.style.padding = "12px";
        status.style.borderRadius = "8px";
        status.style.background = "rgba(245,158,11,0.15)";

    } else if (
        data.change_type === "renamed" &&
        !data.content_changed
    ) {

        status.textContent =
            "Exact-content rename detected. " +
            "The file path changed, but its content is identical.";

    } else if (!data.unified_diff) {

        status.textContent =
            "No line-level differences detected.";

    } else {

        status.textContent =
            "File differences retrieved successfully.";
    }

    container.appendChild(status);

    renderDiffStatistics(container, data);

    const preview = document.createElement("pre");

    preview.style.whiteSpace = "pre";
    preview.style.overflow = "auto";
    preview.style.maxHeight = "60vh";
    preview.style.padding = "16px";

    preview.textContent = data.is_binary
        ? "Textual preview unavailable."
        : data.unified_diff || "No textual differences.";

    if (data.is_binary) {
        container.appendChild(preview);
    } else {
        const diffPanel = document.createElement("div");
        const controls = document.createElement("div");

        controls.style.display = "flex";
        controls.style.flexWrap = "wrap";
        controls.style.gap = "8px";
        controls.style.marginBottom = "16px";

        const unifiedButton = document.createElement("button");
        unifiedButton.type = "button";
        unifiedButton.className = "btn btn-primary";
        unifiedButton.textContent = "Unified Diff";

        const sideButton = document.createElement("button");
        sideButton.type = "button";
        sideButton.className = "btn";
        sideButton.textContent = "Side-by-Side";

        function switchView(mode) {

            const unified = mode === "unified";

            unifiedButton.className = unified
                ? "btn btn-primary" : "btn";

            sideButton.className = unified
                ? "btn" : "btn btn-primary";

            unifiedButton.setAttribute(
                "aria-pressed", String(unified)
            );

            sideButton.setAttribute(
                "aria-pressed", String(!unified)
            );

            if (unified) {
                renderUnifiedDiffPreview(diffPanel, data);
            } else {
                renderSideBySideDiff(diffPanel, data);
            }
        }

        unifiedButton.addEventListener(
            "click", () => switchView("unified")
        );

        sideButton.addEventListener(
            "click", () => switchView("side")
        );

        controls.append(unifiedButton, sideButton);

        container.append(controls, diffPanel);

        switchView("unified");
    }
}


function renderUnifiedDiffPreview(container, data) {

    container.replaceChildren();

    if (!data.unified_diff) {

        appendChangeText(
            container,
            "No textual differences. File content is identical."
        );

        return;
    }

    const panel = document.createElement("div");

    panel.style.overflow = "auto";
    panel.style.maxWidth = "100%";
    panel.style.minWidth = "0";
    panel.style.boxSizing = "border-box";
    panel.style.maxHeight = "55vh";
    panel.style.border = "1px solid currentColor";
    panel.style.borderRadius = "8px";
    panel.style.fontFamily = "Consolas, monospace";
    panel.style.fontSize = "13px";

    let oldLine = 0;
    let newLine = 0;
    let insideHunk = false;

    const lines = data.unified_diff.split("\n");

    if (lines[lines.length - 1] === "") {
        lines.pop();
    }

    for (const line of lines) {

        const row = document.createElement("div");

        row.style.display = "grid";
        row.style.gridTemplateColumns = "55px 55px minmax(max-content, 1fr)";
        row.style.minWidth = "100%";

        const oldNumber = document.createElement("span");
        const newNumber = document.createElement("span");
        const code = document.createElement("span");

        for (const number of [oldNumber, newNumber]) {

            number.style.textAlign = "right";
            number.style.padding = "4px 8px";
            number.style.opacity = "0.65";
            number.style.userSelect = "none";
        }

        code.style.whiteSpace = "pre";
        code.style.padding = "4px 12px";
        code.textContent = line;

        const hunk = line.match(
            /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/
        );

        if (hunk) {

            oldLine = Number(hunk[1]);
            newLine = Number(hunk[2]);
            insideHunk = true;

            row.style.background = "rgba(59,130,246,0.15)";
            code.style.fontWeight = "bold";

        } else if (insideHunk && line.startsWith("+")) {

            newNumber.textContent = newLine++;
            row.style.background = "rgba(34,197,94,0.18)";

        } else if (insideHunk && line.startsWith("-")) {

            oldNumber.textContent = oldLine++;
            row.style.background = "rgba(239,68,68,0.18)";

        } else if (insideHunk && line.startsWith(" ")) {

            oldNumber.textContent = oldLine++;
            newNumber.textContent = newLine++;

        } else {

            code.style.opacity = "0.75";
        }

        row.append(oldNumber, newNumber, code);
        panel.appendChild(row);
    }

    const legend = document.createElement("p");

    legend.className = "text-muted";
    legend.textContent =
        "Line numbers: Original | Current. Green: Added. Red: Removed.";

    container.append(legend, panel);
}


function renderSideBySideDiff(container, data) {

    container.replaceChildren();

    const panel = document.createElement("div");

    panel.style.overflow = "auto";
    panel.style.maxWidth = "100%";
    panel.style.minWidth = "0";
    panel.style.boxSizing = "border-box";
    panel.style.maxHeight = "55vh";
    panel.style.border = "1px solid currentColor";
    panel.style.borderRadius = "8px";
    panel.style.fontFamily = "Consolas, monospace";
    panel.style.fontSize = "13px";

    function createRow(left, right, header = false) {

        const row = document.createElement("div");

        row.style.display = "grid";
        row.style.gridTemplateColumns =
            "minmax(280px,1fr) minmax(280px,1fr)";
        row.style.minWidth = "560px";

        for (const entry of [left, right]) {

            const cell = document.createElement("div");

            cell.style.display = "flex";
            cell.style.borderRight = "1px solid currentColor";
            cell.style.minWidth = "0";

            const number = document.createElement("span");

            number.textContent = entry.number ?? "";
            number.style.flex = "0 0 45px";
            number.style.textAlign = "right";
            number.style.padding = "5px";
            number.style.opacity = "0.65";
            number.style.userSelect = "none";

            const code = document.createElement("span");

            code.textContent = entry.text ?? "";
            code.style.whiteSpace = "pre-wrap";
            code.style.overflowWrap = "anywhere";
            code.style.padding = "5px 10px";
            code.style.flex = "1";

            if (entry.kind === "removed") {
                cell.style.background = "rgba(239,68,68,0.18)";
            }

            if (entry.kind === "added") {
                cell.style.background = "rgba(34,197,94,0.18)";
            }

            if (header) {
                cell.style.background = "rgba(59,130,246,0.15)";
                code.style.fontWeight = "bold";
            }

            cell.append(number, code);
            row.appendChild(cell);
        }

        panel.appendChild(row);
    }

    createRow(
        {text: "Original baseline"},
        {text: "Agent workspace"},
        true
    );

    const empty = {};

    let oldLine = 0;
    let newLine = 0;
    let insideHunk = false;

    let removed = [];
    let added = [];

    function flushChanges() {

        const count = Math.max(
            removed.length,
            added.length
        );

        for (let i = 0; i < count; i++) {

            createRow(
                removed[i] || empty,
                added[i] || empty
            );
        }

        removed = [];
        added = [];
    }

    if (!data.unified_diff) {

        const message = document.createElement("p");

        message.textContent =
            "No textual changes. File content is identical.";

        container.appendChild(message);

        return;
    }

    for (const line of data.unified_diff.split("\n")) {

        const hunk = line.match(
            /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/
        );

        if (hunk) {

            flushChanges();

            oldLine = Number(hunk[1]);
            newLine = Number(hunk[2]);
            insideHunk = true;

            createRow(
                {text: line},
                {text: line},
                true
            );

            continue;
        }

        if (!insideHunk) continue;

        if (line.startsWith("-")) {

            removed.push({
                number: oldLine++,
                text: line.slice(1),
                kind: "removed"
            });

        } else if (line.startsWith("+")) {

            added.push({
                number: newLine++,
                text: line.slice(1),
                kind: "added"
            });

        } else if (line.startsWith(" ")) {

            flushChanges();

            createRow(
                {
                    number: oldLine++,
                    text: line.slice(1)
                },
                {
                    number: newLine++,
                    text: line.slice(1)
                }
            );

        } else if (line.startsWith("\\")) {

            flushChanges();

            createRow(
                {text: line},
                {text: "See unified diff for marker details."}
            );
        }
    }

    flushChanges();

    appendChangeText(
        container,
        "Baseline on the left. Agent changes on the right.",
        true
    );

    container.appendChild(panel);
}



function renderDiffStatistics(container, data) {

    const stats = data.statistics;

    const metadata = document.createElement("div");

    metadata.style.marginBottom = "16px";
    metadata.style.overflowWrap = "anywhere";

    appendChangeText(
        metadata,
        "Original: " + (data.original_path || "Not present")
    );

    appendChangeText(
        metadata,
        "Current: " + (data.current_path || "Not present")
    );

    appendChangeText(
        metadata,
        "Baseline commit: " + data.baseline_commit,
        true
    );

    appendChangeText(
        metadata,
        "Original size: " + data.original_size +
        " bytes | Current size: " + data.current_size +
        " bytes",
        true
    );

    container.appendChild(metadata);

    if (!stats || !stats.statistics_available) {

        appendChangeText(
            container,
            "Line statistics unavailable for this file."
        );

        return;
    }

    const grid = document.createElement("div");

    grid.style.display = "grid";
    grid.style.gridTemplateColumns =
        "repeat(auto-fit, minmax(120px, 1fr))";
    grid.style.gap = "10px";
    grid.style.marginBottom = "20px";

    const net = stats.net_line_change;

    const items = [
        ["Original lines", stats.original_lines, ""],
        ["Current lines", stats.current_lines, ""],
        ["Added lines",
            stats.added_lines ? "+" + stats.added_lines : "0",
            stats.added_lines ? "#16a34a" : ""],
        ["Removed lines",
            stats.removed_lines ? "-" + stats.removed_lines : "0",
            stats.removed_lines ? "#dc2626" : ""],
        ["Unchanged lines", stats.unchanged_lines, ""],
        ["Net line change", (net > 0 ? "+" : "") + net,
            net > 0 ? "#16a34a" : net < 0 ? "#dc2626" : ""],
        ["Changed lines", stats.total_changed_lines, ""],
        ["Diff hunks", stats.hunk_count, ""]
    ];

    for (const [label, value, color] of items) {

        const card = document.createElement("div");

        card.style.padding = "12px";
        card.style.border = "1px solid currentColor";
        card.style.borderRadius = "8px";
        card.style.minWidth = "0";

        const caption = document.createElement("small");

        caption.className = "text-muted";
        caption.textContent = label;

        const number = document.createElement("div");

        number.textContent = value;
        number.style.fontSize = "22px";
        number.style.fontWeight = "bold";

        if (color) {
            number.style.color = color;
        }

        card.append(caption, number);
        grid.appendChild(card);
    }

    container.appendChild(grid);
}

function renderAgentCommitPanel(container, projectId, agentName) {

    const section = createChangeSection(
        container,
        "Independent Git Commits"
    );

    const status = document.createElement("p");
    status.setAttribute("aria-live", "polite");
    status.textContent = "Loading commit history...";

    const message = document.createElement("input");

    message.type = "text";
    message.placeholder = "Enter commit message";
    message.maxLength = 500;
    message.setAttribute("aria-label", "Commit message");
    message.style.width = "100%";
    message.style.boxSizing = "border-box";
    message.style.padding = "10px";
    message.style.marginBottom = "10px";
    message.style.border = "1px solid currentColor";
    message.style.borderRadius = "6px";
    message.style.background = "transparent";
    message.style.color = "inherit";

    const controls = document.createElement("div");

    controls.style.display = "flex";
    controls.style.flexWrap = "wrap";
    controls.style.gap = "8px";

    const save = document.createElement("button");

    save.type = "button";
    save.className = "btn btn-primary";
    save.textContent = "Save Agent Commit";
    save.disabled = true;

    const refresh = document.createElement("button");

    refresh.type = "button";
    refresh.className = "btn";
    refresh.textContent = "Refresh History";

    const historyPanel = document.createElement("div");

    historyPanel.style.marginTop = "16px";
    historyPanel.style.overflowWrap = "anywhere";

    controls.append(save, refresh);

    section.append(
        status,
        message,
        controls,
        historyPanel
    );

    const endpoint =
        "/api/commits/project/" +
        encodeURIComponent(projectId) +
        "?agent=" + encodeURIComponent(agentName);

    let busy = false;
    let consistent = false;

    function isCurrent() {

        return section.isConnected &&
            String(projectId) ===
            localStorage.getItem("conflictlab_active_project");
    }

    function updateControls() {

        save.disabled =
            busy || !consistent || !message.value.trim();

        refresh.disabled = busy;
        message.disabled = busy;
    }

    async function request(options = {}) {

        const response = await apiFetch(endpoint, options);
        const data = await response.json();

        if (!response.ok) {

            throw new Error(
                typeof data.detail === "string"
                    ? data.detail
                    : "Commit operation failed."
            );
        }

        return data;
    }

    async function loadHistory() {

        if (busy) return;

        busy = true;
        updateControls();

        try {

            const data = await request();

            if (!isCurrent()) return;

            consistent = data.history_consistent;

            historyPanel.replaceChildren();

            appendChangeText(
                historyPanel,
                "Branch: " + data.branch_name
            );

            appendChangeText(
                historyPanel,
                "HEAD: " + data.head_commit,
                true
            );

            appendChangeText(
                historyPanel,
                "Baseline: " + data.baseline_commit,
                true
            );

            appendChangeText(
                historyPanel,
                "Saved commits: " + data.commit_count
            );

            status.textContent = consistent
                ? "Git history and stored metadata are consistent."
                : "History mismatch. Commit creation disabled.";

            status.style.color = consistent
                ? "#16a34a"
                : "#dc2626";

            if (!data.commits.length) {

                appendChangeText(
                    historyPanel,
                    "No independent commits saved yet.",
                    true
                );
            }

            for (const commit of data.commits) {

                const item = createChangeItem(
                    historyPanel,
                    commit.message,
                    "inherit"
                );

                appendChangeText(
                    item,
                    "Commit: " + commit.commit_id,
                    true
                );

                appendChangeText(
                    item,
                    "Parent: " + commit.parent_commit,
                    true
                );

                appendChangeText(
                    item,
                    "Files: " + commit.file_count +
                    " | Bytes: " + commit.total_bytes
                );

                appendChangeText(
                    item,
                    "Manifest: " + commit.manifest_hash,
                    true
                );

                appendChangeText(
                    item,
                    "Created: " + commit.created_at + " UTC",
                    true
                );
            }

        } catch (error) {

            if (!isCurrent()) return;

            consistent = false;

            status.textContent = error.message;
            status.style.color = "#dc2626";

        } finally {

            busy = false;
            updateControls();
        }
    }

    message.addEventListener("input", updateControls);

    refresh.addEventListener("click", loadHistory);

    save.addEventListener("click", async () => {

        if (busy || !consistent) return;

        const value = message.value.trim();

        if (!value) return;

        if (!window.confirm(
            "Save the current files as an independent " +
            agentName + " commit?"
        )) return;

        busy = true;
        updateControls();

        status.textContent = "Creating commit...";
        status.style.color = "inherit";

        let committed = false;

        try {

            const data = await request({
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: value
                })
            });

            if (!isCurrent()) return;

            message.value = "";

            status.textContent =
                "Commit saved: " + data.commit_id;

            status.style.color = "#16a34a";

            committed = true;

        } catch (error) {

            if (!isCurrent()) return;

            status.textContent = error.message;
            status.style.color = "#dc2626";

            consistent = false;

        } finally {

            busy = false;
            updateControls();
        }

        if (committed) await loadHistory();
    });

    loadHistory();
}


function renderWorkspaceResetPanel(container, projectId, agentName) {

    const section = createChangeSection(
        container,
        "Workspace Reset"
    );

    appendChangeText(
        section,
        "Restore baseline files while preserving commit history.",
        true
    );

    const button = document.createElement("button");

    button.type = "button";
    button.className = "btn";
    button.textContent = "Reset to Baseline";
    button.style.color = "#dc2626";
    button.style.border = "1px solid #dc2626";
    button.style.marginTop = "8px";

    const status = document.createElement("p");
    status.setAttribute("aria-live", "polite");

    section.append(button, status);

    button.addEventListener("click", async () => {

        if (!window.confirm(
            "Reset " + agentName + " to the immutable baseline?\n\n" +
            "Uncommitted changes will be discarded.\n" +
            "Previous commits will be preserved."
        )) return;

        button.disabled = true;
        status.textContent = "Resetting workspace...";
        status.style.color = "inherit";

        try {

            const response = await apiFetch(
                "/api/workspaces/project/" +
                encodeURIComponent(projectId) +
                "/reset?agent=" +
                encodeURIComponent(agentName),
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        confirmed: true
                    })
                }
            );

            const data = await response.json();

            if (!response.ok) {
                throw new Error(
                    typeof data.detail === "string"
                        ? data.detail
                        : "Workspace reset failed."
                );
            }

            status.textContent =
                data.status === "already_reset"
                    ? "Workspace is already at baseline."
                    : "Workspace restored. Commit history preserved.";

            status.style.color = "#16a34a";

            window.alert(status.textContent);

            if (
                section.isConnected &&
                String(projectId) ===
                localStorage.getItem("conflictlab_active_project")
            ) {
                await scanFileAdditions();
            }

        } catch (error) {

            status.textContent = error.message;
            status.style.color = "#dc2626";

        } finally {

            button.disabled = false;
        }
    });
}

