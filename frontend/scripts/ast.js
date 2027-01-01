/* Read-only, local AST inspection. All repository content goes through text nodes. */
function renderAstExplorer() {
    return `
    <div id="ast-explorer">
        <div class="breadcrumb">Conflict Analysis / AST Explorer</div>
        <div class="dashboard-heading">
            <div>
                <h1>AST Explorer</h1>
                <p class="page-description">Inspect Python structure and trace each node to its source.</p>
            </div>
            <button id="ast-refresh" class="btn btn-secondary">Refresh index</button>
        </div>
        <section class="card ast-controls">
            <label>Workspace
                <select id="ast-workspace" class="form-control">
                    <option value="original">Original</option>
                    <option value="agent_a">Agent A</option>
                    <option value="agent_b">Agent B</option>
                </select>
            </label>
            <label>Python file<select id="ast-file" class="form-control" disabled></select></label>
            <button id="ast-index-export" class="btn btn-secondary" disabled>Export index</button>
            <button id="ast-export" class="btn btn-primary" disabled>Export AST JSON</button>
            <p id="ast-summary" role="status"></p>
        </section>
        <p id="ast-message" role="status"></p>
        <div class="ast-grid">
            <section class="card ast-panel">
                <h2>Syntax tree</h2>
                <select id="ast-symbol" aria-label="Jump to definition" class="form-control" disabled></select>
                <div id="ast-tree"></div>
            </section>
            <section class="card ast-panel">
                <h2 id="ast-node">Source</h2>
                <pre id="ast-detail"></pre>
                <pre id="ast-source" tabindex="0" aria-label="Python source"></pre>
            </section>
        </div>
        <p class="page-description">Line numbers start at 1. Columns count UTF-8 bytes from 0.
            AST downloads include the selected source file.</p>
    </div>`;
}

function showAstTree(root, report) {
    const view = id => root.querySelector("#ast-" + id);
    const nodes = report.nodes;
    const tree = view("tree");
    const symbol = view("symbol");
    const source = view("source");
    const lines = report.source.split(/\r\n?|\n/);
    const numbered = lines.map((text, i) => String(i + 1).padStart(4) + "   " + text);
    function highlight(span) {
        const start = span ? span.line - 1 : 0;
        const end = span ? span.end_line : 0;
        const mark = document.createElement("mark");
        mark.textContent = numbered.slice(start, end).join("\n");
        source.replaceChildren(start ? numbered.slice(0, start).join("\n") + "\n" : "",
            mark, (end && end < lines.length ? "\n" : "") + numbered.slice(end).join("\n"));
        source.scrollTop = span ? mark.offsetTop - 40 : 0;
        source.scrollLeft = 0;
    }
    if (report.error) {
        const {message, line, offset} = report.error;
        view("message").textContent = "Syntax error" + (line ? " on line " + line : "") +
            (offset > 0 ? ", offset " + offset : "") + " — " + message;
        highlight(line ? {line, end_line: line} : null);
        tree.textContent = "No tree available for this file.";
        return;
    }
    const children = nodes.map(() => []);
    const rows = new Map();
    nodes.forEach(node => {
        if (node.parent !== null) children[node.parent].push(node.id);
    });
    symbol.add(new Option("Module · " + report.symbols.length + " definitions", "0"));
    for (const entry of report.symbols) {
        symbol.add(new Option(entry.id.slice(report.path.length + 2) + "  ·  " + entry.kind, entry.node));
    }
    symbol.disabled = !report.symbols.length;
    let selected;
    function select(id) {
        const node = nodes[id];
        if (selected) selected.removeAttribute("aria-current");
        selected = rows.get(id).button;
        selected.setAttribute("aria-current", "true");
        symbol.value = node.symbol ? String(id) : "0";
        const span = node.span;
        const range = span ? "  ·  " + span.line + ":" + span.column + " – " +
            span.end_line + ":" + span.end_column : "";
        view("node").textContent = node.kind + range;
        const detail = Object.keys(node.detail).length ? node.detail :
            Object.fromEntries(Object.entries(node.fields).filter(([, v]) =>
                !Array.isArray(v) && !(v && typeof v === "object" && "node" in v)));
        view("detail").textContent = (node.symbol || node.scope) + "\n" +
            (Object.keys(detail).length ? JSON.stringify(detail, null, 2) + "\n" : "") +
            "SHA-256  " + node.fingerprint;
        highlight(span);
    }
    function append(id, container) {
        const node = nodes[id];
        const button = document.createElement("button");
        const group = document.createElement("div");
        const label = node.detail.name || node.detail.callee || node.fields.id || "";
        button.textContent = node.kind + (label ? "  " + label : "");
        button.title = node.field || "Module";
        group.hidden = true;
        function expand() {
            if (!children[id].length) return;
            if (!group.childElementCount) children[id].forEach(child => append(child, group));
            group.hidden = false;
            button.setAttribute("aria-expanded", "true");
        }
        if (children[id].length) button.setAttribute("aria-expanded", "false");
        button.onclick = () => {
            if (group.hidden) expand();
            else {
                group.hidden = true;
                button.setAttribute("aria-expanded", "false");
            }
            select(id);
        };
        rows.set(id, {button, expand});
        container.append(button, group);
    }
    append(0, tree);
    rows.get(0).expand();
    select(0);
    symbol.onchange = () => {
        const id = Number(symbol.value);
        const path = [];
        for (let i = id; i !== null; i = nodes[i].parent) path.push(i);
        path.reverse().forEach(i => rows.get(i).expand());
        select(id);
        selected.scrollIntoView({block: "nearest"});
    };
}

function initializeAstExplorer() {
    const root = document.getElementById("ast-explorer");
    const view = id => root.querySelector("#ast-" + id);
    const project = localStorage.getItem("conflictlab_active_project");
    const workspace = view("workspace");
    const file = view("file");
    const summary = view("summary");
    const message = view("message");
    if (!project) {
        summary.textContent = "Select a project in Project Management first.";
        workspace.disabled = view("refresh").disabled = true;
        return;
    }
    let revision = 0;
    let index;
    const current = token => token === revision && root.isConnected &&
        localStorage.getItem("conflictlab_active_project") === project;
    async function request(endpoint, params) {
        const query = new URLSearchParams({workspace: workspace.value, ...params});
        const response = await apiFetch("/api/ast/project/" + encodeURIComponent(project) +
            "/" + endpoint + "?" + query);
        const body = await response.json();
        if (!response.ok) throw new Error(typeof body.detail === "string" ?
            body.detail : "Analysis unavailable.");
        return body;
    }
    function enableExport(id, name, data) {
        const button = view(id);
        button.disabled = false;
        button.onclick = () => {
            const link = document.createElement("a");
            link.href = URL.createObjectURL(new Blob([JSON.stringify(data)], {type: "application/json"}));
            link.download = data.workspace + "-" + name + ".json";
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 1000);
        };
    }
    function clearFile() {
        view("export").disabled = view("symbol").disabled = true;
        view("export").onclick = view("symbol").onchange = null;
        for (const id of ["tree", "source", "detail", "symbol", "message"]) view(id).replaceChildren();
        view("node").textContent = "Source";
    }
    async function loadFile() {
        const token = ++revision;
        clearFile();
        message.textContent = "Parsing file…";
        try {
            const entry = index.files[file.selectedIndex];
            const report = await request("file", {path: file.value});
            if (!current(token)) return;
            message.textContent = entry.source_sha256 === report.source_sha256 ?
                "" : "File differs from the index. Refresh to update the index.";
            showAstTree(root, report);
            enableExport("export", "ast", report);
        } catch (error) {
            if (current(token)) message.textContent = error.message;
        }
    }
    async function refresh() {
        const token = ++revision;
        const previous = file.value;
        clearFile();
        file.replaceChildren();
        file.disabled = view("index-export").disabled = true;
        view("index-export").onclick = null;
        summary.textContent = "Indexing Python files…";
        try {
            const data = await request("index", {});
            if (!current(token)) return;
            index = data;
            enableExport("index-export", "index", data);
            let valid = 0;
            for (const item of data.files) {
                if (item.status === "ok") valid++;
                file.add(new Option(item.path + (item.status === "ok" ? "" : " · " + item.status), item.path));
            }
            summary.textContent = "Project " + project + " · " + (data.total_files ?
                valid + " of " + data.total_files + " Python files parsed" +
                (data.partial ? " · Partial index · " + data.omitted + " omitted by limits" : "") :
                "No Python files found.");
            if (!data.files.length) return;
            file.disabled = false;
            if (data.files.some(item => item.path === previous)) file.value = previous;
            await loadFile();
        } catch (error) {
            if (current(token)) summary.textContent = error.message;
        }
    }
    view("refresh").onclick = workspace.onchange = refresh;
    file.onchange = loadFile;
    refresh();
}
