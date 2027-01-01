/* In-memory only. An explicit download is the durable copy. */
const conflictReasoning = (() => {
    const recent = [];
    const add = (parent, tag, value, cls = "") => {
        const node = document.createElement(tag);
        node.className = cls;
        node.textContent = value;
        parent.append(node);
        return node;
    };

    function download(data) {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)],
            {type: "application/json"}));
        link.download = "reasoning-" + (data.id || data.request_hash) + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    function history(project) {
        const box = document.getElementById("cc-history");
        if (!box || box.dataset.project !== String(project)) return;
        box.replaceChildren();
        const traces = recent.filter(entry => String(entry.project_id) === String(project));
        box.hidden = !traces.length;
        if (!traces.length) return;
        add(box, "h3", "Recent assessments");
        add(box, "p", "This tab keeps the last 10 runs across projects. Export before refreshing or closing.");
        for (const item of traces) {
            const row = add(box, "div", "", "cc-history-row");
            add(row, "span", item.request.finding.rule + " · " + item.request.finding.subject +
                " · " + item.status + " · " + new Date(item.finished_at).toLocaleString());
            add(row, "button", "Export trace", "btn btn-secondary").onclick = () => download(item);
        }
    }

    async function post(project, operation, data) {
        const res = await apiFetch("/api/reasoning/project/" + encodeURIComponent(project) +
            "/" + operation, {method: "POST", headers: {"Content-Type": "application/json"},
                body: JSON.stringify(data)}, operation === "run" ? 1050000 : 120000);
        const payload = await res.json();
        if (!res.ok) throw new Error(typeof payload.detail === "string" ?
            payload.detail : "Cannot verify this request. Detect conflicts again.");
        return payload;
    }

    function attach(pane, project, finding, snapshot, current) {
        const panel = add(pane, "section", "", "cc-reason");
        add(panel, "h3", "Conflict context");
        add(panel, "p", "Inspect the prompt before using local Ollama. Nothing is merged or executed.");
        const preview = add(panel, "button", "Preview context", "btn btn-secondary");
        preview.id = "reason-preview";
        const status = add(panel, "p", "");
        status.setAttribute("role", "status");
        const content = add(panel, "div", "");
        if (!snapshot) {
            status.textContent = "Restart the backend and scan again to enable previews.";
            preview.disabled = true;
            return;
        }
        const key = {finding_id: finding.id, snapshot};
        preview.onclick = async () => {
            if (!current()) return;
            preview.disabled = true;
            content.replaceChildren();
            status.textContent = "Checking the baseline, task history and relevant tests…";
            try {
                const request = await post(project, "preview", key);
                if (!current() || !panel.isConnected) return;
                const {budget, tasks} = request;
                status.textContent = request.model + " · " + budget.input_bytes + " / " +
                    budget.available + " input bytes · " + budget.output + " output tokens reserved";
                for (const agent of ["agent_a", "agent_b"]) {
                    const task = tasks[agent];
                    add(content, "p", (agent === "agent_a" ? "Agent A" : "Agent B") + " · " +
                        (task.instruction || "No matching applied task"));
                }
                add(content, "p", "Excerpt limit " + budget.excerpt_bytes +
                    " bytes per side. Tests omitted or skipped " +
                    (request.skipped_tests + budget.omitted.tests) + " · References omitted " +
                    (request.skipped_edges + budget.omitted.references));
                add(content, "h4", "Exact local prompt");
                add(content, "pre", request.prompt).id = "reason-prompt";
                const controls = add(content, "div", "", "cc-actions");
                add(controls, "button", "Export request", "btn btn-secondary").onclick =
                    () => download(request);
                const run = add(controls, "button", "Run local assessment", "btn btn-primary");
                run.id = "reason-run";
                const result = add(content, "div", "");
                run.onclick = async () => {
                    if (!current() || !panel.isConnected) return;
                    run.disabled = preview.disabled = true;
                    result.replaceChildren();
                    status.textContent = "Checking for edits and requesting a local assessment…";
                    try {
                        const trace = await post(project, "run", {...key,
                            request_hash: request.request_hash, confirmed: true});
                        recent.unshift(trace);
                        recent.splice(10);
                        history(project);
                        if (!current() || !panel.isConnected) return;
                        status.textContent = "Run " + trace.status + " · " + trace.id.slice(0, 10);
                        if (trace.status === "completed") {
                            add(result, "p", "Model advice can contain unsupported claims. Verify against the source. No tests ran.",
                                "cc-advisory");
                            for (const [field, label] of [["summary", "Summary"], ["risk", "Risk"],
                                ["check", "Suggested check"]]) {
                                add(result, "h4", label);
                                add(result, "p", trace.result.assessment[field]);
                            }
                        } else {
                            add(result, "p", trace.result.error);
                        }
                        const save = add(result, "button", "Export full trace", "btn btn-secondary");
                        save.id = "reason-export";
                        save.onclick = () => download(trace);
                    } catch (error) {
                        status.textContent = error.message;
                    } finally {
                        preview.disabled = false;
                    }
                };
            } catch (error) {
                status.textContent = error.message;
            } finally {
                preview.disabled = false;
            }
        };
    }
    return {attach, history};
})();
