/* Structural comparisons are snapshots. Source strings never become markup. */
function renderStructuralPanel() {
    return `
    <section class="card" id="structural-panel">
        <div class="struct-bar">
            <h2>Python structure</h2>
            <button class="btn btn-secondary" id="struct-export" disabled>Export report</button>
            <button class="btn btn-primary" id="struct-run">Compare both agents</button>
        </div>
        <p id="struct-status" role="status">Compare Python files against the captured Git baseline.
            Comments and formatting are ignored.</p>
        <div id="struct-issues"></div>
        <div id="struct-results" hidden>
            <div class="struct-filters">
                <input type="search" class="form-control" id="struct-search"
                       placeholder="Search file, name or scope" aria-label="Search structural changes">
                <select class="form-control" id="struct-agent" aria-label="Agent">
                    <option value="">Both agents</option>
                    <option value="agent_a">Agent A</option>
                    <option value="agent_b">Agent B</option>
                </select>
                <select class="form-control" id="struct-kind" aria-label="Structure type"></select>
                <select class="form-control" id="struct-change" aria-label="Change type">
                    <option value="">All changes</option>
                    <option value="added">Added</option>
                    <option value="modified">Modified</option>
                    <option value="deleted">Deleted</option>
                    <option value="possible_rename">Possible rename</option>
                    <option value="identical">Identical edits</option>
                </select>
            </div>
            <div class="struct-bar">
                <p id="struct-count" role="status"></p>
                <button class="btn btn-secondary" id="struct-prev">Previous</button>
                <button class="btn btn-secondary" id="struct-next">Next</button>
            </div>
            <div id="struct-list"></div>
            <div id="struct-preview" hidden>
                <h3 id="struct-title"></h3>
                <div class="struct-pair">
                    <section><h4 id="struct-left-label"></h4><pre id="struct-left" tabindex="0"></pre></section>
                    <section><h4 id="struct-right-label"></h4><pre id="struct-right" tabindex="0"></pre></section>
                </div>
            </div>
        </div>
        <p class="text-muted">Run again after edits. Export includes all records and locations,
            without full source files. Treat reports as private.</p>
    </section>`;
}

function initializeStructuralPanel() {
    const root = document.getElementById("structural-panel");
    const view = name => root.querySelector("#struct-" + name);
    const project = localStorage.getItem("conflictlab_active_project");
    const current = () => root.isConnected &&
        localStorage.getItem("conflictlab_active_project") === project;
    const agentName = id => id === "agent_a" ? "Agent A" : "Agent B";
    const size = 6;
    let rows = [], matches = [], start = 0;

    function showSide(id, title, source, side) {
        const box = view(id);
        const span = side?.span;
        view(id + "-label").textContent = title + (span ?
            "  ·  Lines " + span.line + "–" + span.end_line : "");
        if (!side) {
            box.textContent = "Absent on this side";
            return;
        }
        const lines = source.split(/\r\n?|\n/);
        const line = span ? span.line - 1 : 0;
        const end = span ? span.end_line : lines.length;
        const lo = Math.max(line - 2, 0);
        const hi = Math.min(end + 2, lines.length);
        const numbered = lines.slice(lo, hi).map((s, i) => String(lo + i + 1).padStart(4) + "   " + s);
        const highlight = document.createElement("mark");
        highlight.textContent = numbered.slice(line - lo, end - lo).join("\n");
        box.replaceChildren(lo < line ? numbered.slice(0, line - lo).join("\n") + "\n" : "",
            highlight, end < hi ? "\n" + numbered.slice(end - lo).join("\n") : "");
        box.scrollTop = box.scrollLeft = 0;
    }

    function select(button, {file, agent, record}) {
        view("list").querySelector("[aria-current]")?.removeAttribute("aria-current");
        button.setAttribute("aria-current", "true");
        view("preview").hidden = false;
        view("title").textContent = file.path + "  ·  " + record.scope;
        showSide("left", "Baseline", file.baseline_source, record.before);
        showSide("right", agentName(agent), file.agent_source, record.after);
    }

    function display() {
        const list = view("list");
        list.replaceChildren();
        view("preview").hidden = true;
        view("prev").disabled = start === 0;
        view("next").disabled = start + size >= matches.length;
        view("count").textContent = matches.length ?
            (start + 1) + "–" + Math.min(start + size, matches.length) + " of " + matches.length +
            " records" : "No matching structural changes";
        for (const row of matches.slice(start, start + size)) {
            const button = document.createElement("button");
            const {agent, file, record} = row;
            const oldName = record.before?.name;
            const newName = record.after?.name;
            const label = oldName && newName && oldName !== newName ?
                oldName + " → " + newName : newName || oldName;
            for (const text of [agentName(agent), record.change.replace("_", " ") + " · " + record.kind,
                label.includes("::") ? label : file.path + " · " + label,
                record.identical ? "Identical" : ""]) {
                const cell = document.createElement("span");
                cell.textContent = text;
                button.append(cell);
            }
            button.onclick = () => select(button, row);
            list.append(button);
            if (list.childElementCount === 1) select(button, row);
        }
        if (!matches.length) {
            view("left").replaceChildren();
            view("right").replaceChildren();
        }
    }

    function filter() {
        const query = view("search").value.trim().toLowerCase();
        const agentId = view("agent").value;
        const kind = view("kind").value;
        const action = view("change").value;
        matches = rows.filter(({agent, file, record: r}) =>
            (!agentId || agentId === agent) && (!kind || r.kind === kind) &&
            (!action || (action === "identical" ? r.identical : r.change === action)) &&
            (!query || [file.path, r.before?.name, r.after?.name, r.scope]
                .some(value => value?.toLowerCase().includes(query))));
        start = 0;
        display();
    }

    function render(report) {
        let ignored = 0;
        const issue = text => {
            const p = document.createElement("p");
            p.textContent = text;
            view("issues").append(p);
        };
        for (const [agent, result] of Object.entries(report.agents)) {
            const prefix = agentName(agent) + " · ";
            if (result.error) issue(prefix + result.error);
            if (result.omitted) issue(prefix + result.omitted + " paths omitted by scan limits.");
            for (const file of result.files) {
                if (file.status === "unchanged_ast") ignored++;
                if (file.reason) issue(prefix + file.path + " · " + file.reason);
                for (const record of file.records) rows.push({agent, file, record});
            }
        }
        view("status").textContent = (report.partial ? "Partial report" : "Comparison complete") +
            " · Baseline " + report.baseline_commit.slice(0, 10) + " · " + rows.length +
            " records · " + report.identical_pairs + " identical pairs · " + ignored +
            " unchanged AST" + (ignored === 1 ? "" : "s");
        const kind = view("kind");
        kind.replaceChildren(new Option("All structures", ""));
        for (const value of [...new Set(rows.map(row => row.record.kind))].sort()) {
            kind.add(new Option(value, value));
        }
        view("search").value = view("agent").value = view("change").value = "";
        filter();
        view("results").hidden = !rows.length;
        view("export").disabled = false;
        view("export").onclick = () => {
            if (!current()) return;
            const json = JSON.stringify(report, (key, value) =>
                ["baseline_source", "agent_source"].includes(key) ? undefined : value, 2);
            const a = document.createElement("a");
            a.href = URL.createObjectURL(new Blob([json], {type: "application/json"}));
            a.download = "structural-" + project + "-" + report.baseline_commit.slice(0, 10) + ".json";
            a.click();
            setTimeout(() => URL.revokeObjectURL(a.href), 1000);
        };
    }

    view("prev").onclick = () => { start -= size; display(); };
    view("next").onclick = () => { start += size; display(); };
    view("search").oninput = filter;
    view("agent").onchange = view("kind").onchange = view("change").onchange = filter;
    if (!project) {
        view("run").disabled = true;
        view("status").textContent = "Select a project in Project Management first.";
        return;
    }
    view("run").onclick = async () => {
        if (!current()) return;
        view("run").disabled = view("export").disabled = view("results").hidden = true;
        view("export").onclick = null;
        rows = [];
        matches = [];
        start = 0;
        display();
        view("issues").replaceChildren();
        view("status").textContent = "Verifying the baseline and comparing Python files…";
        try {
            const response = await apiFetch("/api/changes/project/" +
                encodeURIComponent(project) + "/structural", {}, 90000);
            const data = await response.json();
            if (!current()) return;
            if (!response.ok) throw new Error(typeof data.detail === "string" ?
                data.detail : "Comparison unavailable.");
            render(data);
        } catch (error) {
            if (current()) view("status").textContent = error.message;
        } finally {
            if (current()) view("run").disabled = false;
        }
    };
}
