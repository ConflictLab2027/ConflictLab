/* Findings are local review evidence. No merge or workspace write actions. */
function renderConflictCenter() {
    return `
    <div id="conflict-center">
        <div class="breadcrumb">Conflict Analysis / Conflict Center</div>
        <div class="dashboard-heading">
            <div><h1>Conflict Center</h1>
                <p class="page-description">Review competing Python edits against the captured Git baseline.</p>
            </div>
            <div class="cc-actions">
                <button class="btn btn-secondary" id="cc-export" disabled>Export JSON</button>
                <button class="btn btn-primary" id="cc-run">Detect conflicts</button>
            </div>
        </div>
        <section class="card cc-summary">
            <h2 id="cc-status" role="status">Ready to compare both agents</h2>
            <p class="text-muted" id="cc-meta"></p>
            <div id="cc-issues"></div>
            <div id="cc-totals"></div>
        </section>
        <div id="cc-review" hidden>
            <div class="cc-filters">
                <input class="form-control" type="search" id="cc-query" aria-label="Search conflicts"
                       placeholder="Search symbol, file or rule">
                <select id="cc-rule" class="form-control" aria-label="Conflict category"></select>
                <select id="cc-severity" class="form-control" aria-label="Severity">
                    <option value="">All severities</option>
                    <option value="high">High</option>
                    <option value="medium">Medium</option>
                    <option value="low">Low</option>
                </select>
            </div>
            <p id="cc-count" role="status" class="text-muted"></p>
            <div class="cc-columns">
                <section class="card" id="cc-list" aria-label="Matching findings"></section>
                <section class="card" id="cc-detail" aria-label="Conflict evidence"></section>
            </div>
        </div>
        <section id="cc-history" class="card" hidden></section>
        <p class="text-muted cc-note">Static analysis can miss runtime interactions. Recheck after edits.
            The download includes every finding and dependency, including filtered results.</p>
    </div>`;
}

function initializeConflictCenter() {
    const root = document.getElementById("conflict-center");
    const view = key => root.querySelector("#cc-" + key);
    const active = () => localStorage.getItem("conflictlab_active_project");
    const project = active();
    const current = () => root.isConnected && active() === project;
    const status = view("status");
    let report, snapshot;
    view("history").dataset.project = project || "";
    if (project) conflictReasoning.history(project);

    function text(parent, tag, value, style = "") {
        const element = document.createElement(tag);
        element.textContent = value;
        element.className = style;
        parent.append(element);
        return element;
    }

    function showFinding(button, item) {
        view("list").querySelector("[aria-current]")?.removeAttribute("aria-current");
        button.setAttribute("aria-current", "true");
        const pane = view("detail");
        pane.replaceChildren();
        text(pane, "span", item.severity, "cc-badge cc-" + item.severity);
        text(pane, "h2", item.rule + " · " + item.title);
        text(pane, "code", item.subject);
        text(pane, "p", item.explanation);
        if (item.dependency) {
            const edge = item.dependency;
            text(pane, "p", edge.source + "  →  " + edge.target +
                "  ·  " + edge.kind + " on line " + edge.line, "cc-edge");
        }
        for (const [label, evidence] of [["Agent A", item.agent_a], ["Agent B", item.agent_b]]) {
            const box = text(pane, "section", "", "cc-evidence");
            text(box, "h3", label + " · " + evidence.change.replaceAll("_", " ") + " " + evidence.kind);
            text(box, "code", evidence.path);
            for (const [side, node] of [["Baseline", evidence.before], [label, evidence.after]]) {
                const range = node?.span;
                const location = range ? " · L" + range.line + "–" + range.end_line : "";
                const description = node ? node.name + location + " · " + node.fingerprint.slice(0, 12) :
                    "Absent";
                const line = text(box, "p", side + "  ·  " + description, "cc-location");
                if (node) line.title = node.fingerprint;
            }
        }
        text(pane, "small", "Evidence ID  " + item.id, "text-muted");
        conflictReasoning.attach(pane, project, item, snapshot, current);
    }

    function filter() {
        if (!report) return;
        const q = view("query").value.trim().toLowerCase();
        const rule = view("rule").value;
        const severity = view("severity").value;
        const list = view("list");
        list.replaceChildren();
        view("detail").replaceChildren();
        const matches = report.findings.filter(item =>
            (!rule || item.rule === rule) && (!severity || item.severity === severity) &&
            (!q || [item.rule, item.title, item.subject, item.agent_a.path, item.agent_b.path,
                item.agent_a.scope, item.agent_b.scope].some(value => value.toLowerCase().includes(q))));
        view("count").textContent = matches.length + " of " + report.findings.length + " findings";
        for (const item of matches) {
            const button = text(list, "button", "");
            text(button, "span", item.severity, "cc-badge cc-" + item.severity);
            text(button, "strong", item.rule + " · " + item.title);
            text(button, "code", item.subject);
            button.onclick = () => showFinding(button, item);
            if (list.childElementCount === 1) showFinding(button, item);
        }
        if (!matches.length) text(list, "p", "No matching findings. Try clearing a filter.");
        list.scrollTop = 0;
    }

    function render(data) {
        report = data;
        status.textContent = {
            incomplete: "Incomplete comparison · no verdict",
            clear: "No conflicts detected by the current rules",
            review: "Conflicts to review · " + data.findings.length
        }[data.status];
        view("meta").textContent = "Project " + project + " · Baseline " +
            data.baseline_commit.slice(0, 12) + " · " + data.identical_pairs +
            " identical edit pairs · " + data.edges.length + " dependency edges";
        for (const issue of data.issues) {
            text(view("issues"), "p", [issue.agent === "agent_a" ? "Agent A" : "Agent B",
                issue.path, issue.reason].filter(Boolean).join(" · "));
        }
        if (data.findings.length) {
            for (const level of ["high", "medium", "low"]) {
                text(view("totals"), "span", level + "  " + (data.severity_counts[level] || 0),
                    "cc-badge cc-" + level);
            }
            const rules = new Map(data.findings.map(item => [item.rule, item.title]));
            view("rule").replaceChildren(new Option("All categories", ""));
            for (const [rule, title] of [...rules].sort()) {
                view("rule").add(new Option(rule + " · " + title, rule));
            }
            view("query").value = view("severity").value = "";
            view("review").hidden = false;
            filter();
        }
        view("export").disabled = false;
    }

    view("query").oninput = filter;
    view("rule").onchange = view("severity").onchange = filter;
    view("export").onclick = () => {
        if (!current() || !report) return;
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)],
            {type: "application/json"}));
        link.download = "conflicts-" + project + "-" + report.baseline_commit.slice(0, 12) + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    };
    if (!project) {
        status.textContent = "Select a project in Project Management first.";
        view("run").disabled = true;
        return;
    }
    view("meta").textContent = "Project " + project + " · Read-only scan";
    view("run").onclick = async () => {
        if (!current()) return;
        report = null;
        view("run").disabled = view("export").disabled = view("review").hidden = true;
        for (const key of ["meta", "list", "detail", "issues", "totals"]) view(key).replaceChildren();
        status.textContent = "Comparing Agent A and Agent B…";
        try {
            const response = await apiFetch("/api/conflicts/project/" + encodeURIComponent(project), {}, 90000);
            const data = await response.json();
            if (!current()) return;
            if (!response.ok) throw new Error(typeof data.detail === "string" ?
                data.detail : "No verdict available.");
            snapshot = response.headers.get("X-Conflict-Snapshot");
            render(data);
        } catch (error) {
            if (current()) status.textContent = error.message;
        } finally {
            if (current()) view("run").disabled = false;
        }
    };
}
