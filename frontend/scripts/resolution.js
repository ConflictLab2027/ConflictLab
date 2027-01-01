/* Candidate review stays in this tab. There is no shared-workspace write action. */
const resolutionStudio = (() => {
    const sessions = [];
    let pendingFeedback = null;
    function useFeedback(project, text) {
        pendingFeedback = {project:String(project), text};
        location.hash = "resolution";
    }
    function batches(project) {
        return sessions.filter(batch => String(batch.plan.project_id) === project);
    }
    const node = (parent, tag, value, cls = "") => {
        const element = document.createElement(tag);
        element.className = cls;
        element.textContent = value;
        parent.append(element);
        return element;
    };
    function render() {
        return `
        <div id="studio">
            <div class="breadcrumb">Resolution and Validation / Resolution Studio</div>
            <div class="dashboard-heading">
                <div><h1>Resolution Studio</h1>
                    <p class="page-description">Prepare candidates for the current Python conflicts.
                    Approval records a review decision. It never changes the repository.</p>
                </div>
                <button id="rs-export" class="btn btn-secondary" disabled>Export review</button>
            </div>
            <section class="card rs-card">
                <label for="rs-feedback">Test failure feedback (optional)</label>
                <textarea class="form-control" id="rs-feedback" rows="2" maxlength="1200"
                    placeholder="Paste a short failure message without secrets. No tests run here."></textarea>
                <div class="rs-row">
                    <button class="btn btn-primary" id="rs-preview">Prepare preview</button>
                    <span id="rs-status" role="status">Scan both workspaces to begin.</span>
                </div>
            </section>
            <div id="rs-plan"></div>
            <div id="rs-output"></div>
            <section class="card rs-card" id="rs-history" hidden></section>
            <p class="text-muted">Export before refreshing. This tab keeps the five most recent batches
            across projects. Downloads can include source, instructions and model responses.</p>
        </div>`;
    }

    function download(batch) {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([JSON.stringify(batch, null, 2)],
            {type: "application/json"}));
        link.download = "resolution-" + batch.plan.project_id + "-" + batch.plan.plan_hash.slice(0,12) + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }

    function init() {
        const root = document.getElementById("studio");
        const get = key => root.querySelector("#rs-" + key);
        const active = () => localStorage.getItem("conflictlab_active_project");
        const project = active();
        if (pendingFeedback?.project === project) get("feedback").value = pendingFeedback.text;
        pendingFeedback = null;
        const current = () => root.isConnected && project === active();
        const status = get("status");
        let batch, busy = false;
        const button = (parent, label, action, primary = false) => {
            const el = node(parent, "button", label, primary ? "btn btn-primary" : "btn btn-secondary");
            el.onclick = action;
            return el;
        };
        const code = (parent, label, source) => {
            const side = node(parent, "div", "");
            node(side, "h4", label);
            node(side, "pre", source === null ? "File absent" : source || "(empty)");
        };
        const pair = (parent, a, b, x, y) => {
            const columns = node(parent, "div", "", "rs-pair");
            code(columns, a, x);
            code(columns, b, y);
        };
        function history() {
            const box = get("history");
            box.replaceChildren();
            const entries = sessions.filter(x => String(x.plan.project_id) === project);
            box.hidden = !entries.length;
            if (!entries.length) return;
            node(box, "h3", "Recent batches");
            for (const session of entries) {
                const line = node(box, "div", "", "rs-row");
                node(line, "span", new Date(session.created).toLocaleTimeString() + " · " +
                    session.attempts.length + " model attempts · " + session.decisions.length + " decisions");
                button(line, "Export batch", () => download(session));
            }
        }
        history();
        if (!project) {
            get("preview").disabled = true;
            status.textContent = "Select a project first.";
            return;
        }
        async function call(operation, data) {
            const res = await apiFetch("/api/resolution/project/" + encodeURIComponent(project) + "/" +
                operation, {method: "POST", headers: {"Content-Type":"application/json"},
                            body: JSON.stringify(data)}, 1050000);
            const body = await res.json();
            if (!res.ok) throw new Error(typeof body.detail === "string" ?
                body.detail : "Invalid resolution request.");
            return body;
        }
        async function work(message, action) {
            if (busy || !current()) return;
            busy = true;
            status.textContent = message;
            root.setAttribute("aria-busy", "true");
            for (const part of root.querySelectorAll("input,button,textarea,select")) {
                if (!part.disabled) {
                    part.disabled = true;
                    part.dataset.restore = "1";
                }
            }
            try {
                await action();
            } catch (error) {
                status.textContent = error.message;
                status.scrollIntoView({block: "nearest"});
            } finally {
                busy = false;
                root.removeAttribute("aria-busy");
                for (const el of root.querySelectorAll("[data-restore]")) {
                    el.disabled = false;
                    delete el.dataset.restore;
                }
                get("export").disabled = !batch;
                history();
            }
        }
        function key() {
            const {feedback, snapshot, plan_hash} = batch.plan;
            if (get("feedback").value !== feedback) throw new Error("Feedback changed. Prepare a new preview.");
            return {feedback, snapshot, plan_hash, confirmed:true};
        }
        function review(item) {
            const output = get("output");
            output.replaceChildren();
            if (batch.attempts.length) {
                const log = node(output, "section", "", "card rs-card");
                node(log, "h3", "Model attempts · " + batch.seconds + " s");
                for (const r of batch.attempts) node(log, "p", "#" + r.number + " · " + r.status +
                    " · " + r.seconds + " s" + (r.reason ? " · " + r.reason : ""));
            }
            if (!item) {
                node(output, "p", "Unresolved. Edit the proposed regions manually or prepare a new batch with feedback.",
                    "rs-notice");
                return;
            }
            const card = node(output, "section", "", "card rs-card");
            const picker = node(card, "select", "", "form-control");
            picker.id = "rs-candidate";
            picker.setAttribute("aria-label", "Review candidate");
            batch.candidates.forEach((c, i) => picker.add(new Option(
                "Candidate " + (i + 1) + " · " + c.origin + " · " + c.candidate_id.slice(0, 10), i)));
            picker.selectedIndex = batch.candidates.indexOf(item);
            picker.onchange = () => review(batch.candidates[picker.selectedIndex]);
            node(card, "h3", item.origin === "ollama" ? "Model explanation · unverified" : "Manual rationale");
            node(card, "p", item.patch.explanation);
            node(card, "p", "Temporary staging and syntax checks passed. Behavior and test results remain unverified.",
                "rs-notice");
            for (const file of item.files) {
                const detail = node(card, "details", "", "rs-file");
                detail.open = item.files.length <= 3 || file.path === batch.plan.regions[0].path;
                node(detail, "summary", file.path);
                pair(detail, "Original", "Candidate", file.original, file.resolved);
                node(detail, "pre", file.diff || "No line differences");
            }
            const controls = node(card, "div", "", "rs-row");
            button(controls, "Edit manually", () => {
                fill(item.patch);
                get("plan").querySelector(".rs-manual").open = true;
                get("plan").querySelector(".rs-manual").scrollIntoView({block:"nearest"});
            });
            const saved = batch.decisions.find(d => d.candidate_id === item.candidate_id);
            if (saved) {
                node(controls, "strong", "Review " + saved.decision + " · No merge performed");
                if (saved.decision === "approved") {
                    button(controls, "Open Validation Center", () => validationCenter.open(batch.plan, item), true);
                }
            } else {
                for (const decision of ["rejected", "approved"]) {
                    button(controls, decision === "approved" ? "Approve for validation" : "Reject candidate",
                        () => work("Verifying the reviewed snapshot…", async () => {
                            const receipt = await call("decision", {...key(), decision,
                                candidate_id:item.candidate_id, patch:JSON.stringify(item.patch)});
                            batch.decisions.push(receipt);
                            status.textContent = "Review recorded in this tab. Export to keep it.";
                            review(item);
                        }), decision === "approved");
                }
            }
        }
        function fill(patch) {
            for (const p of patch.patches) {
                const input = get("code-" + p.id);
                input.value = p.code ?? "";
                const deletion = get("delete-" + p.id);
                if (deletion) deletion.checked = p.code === null;
            }
            get("reason").value = patch.explanation;
        }
        function showPlan(plan) {
            const pane = get("plan");
            const card = node(pane, "section", "", "card rs-card");
            node(card, "h2", plan.findings.length + " findings · " + plan.paths.length + " changed Python files");
            node(card, "p", plan.config.model + " · " + plan.config.limit + " attempts maximum per batch");
            for (const f of plan.findings) node(card, "p", f.rule + " · " + f.subject);
            for (const part of plan.regions) {
                node(card, "h3", part.id + " · " + part.path + " · Original line " + part.line);
                code(card, "Original region", part.original);
                pair(card, "Agent A", "Agent B", part.agent_a, part.agent_b);
            }
            if (plan.prompt) {
                const prompt = node(card, "details", "");
                node(prompt, "summary", "Inspect initial local prompt");
                node(prompt, "pre", plan.prompt);
                const actions = node(card, "div", "", "rs-row");
                for (const n of [1, 2]) {
                    if (n > plan.config.limit) break;
                    button(actions, n === 1 ? "Generate candidate" : "Request two alternatives", () =>
                        work("Waiting for local Ollama…", async () => {
                            const result = await call("generate", {...key(), count:n});
                            batch.attempts = result.attempts;
                            batch.seconds = result.seconds;
                            for (const item of result.candidates) {
                                if (!batch.candidates.some(c => c.candidate_id === item.candidate_id))
                                    batch.candidates.push(item);
                            }
                            actions.remove();
                            status.textContent = result.candidates.length + " distinct model candidates returned.";
                            review(batch.candidates.at(-1));
                            get("output").scrollIntoView({block:"start"});
                        }), n === 1);
                }
            } else node(card, "p", "Input budget exceeded. Manual review only.", "rs-notice");
            const manual = node(card, "details", "", "rs-manual");
            node(manual, "summary", "Manual resolution");
            for (const part of plan.regions) {
                const label = node(manual, "label", part.id + " · " + part.path);
                const input = node(label, "textarea", "", "form-control");
                input.id = "rs-code-" + part.id;
                input.rows = 4;
                input.value = part.agent_a ?? part.agent_b ?? "";
                if (part.whole_file && [part.agent_a, part.agent_b].includes(null)) {
                    const remove = node(manual, "label", "Omit this file from the candidate ");
                    const check = node(remove, "input", "");
                    check.type = "checkbox";
                    check.id = "rs-delete-" + part.id;
                }
            }
            const reason = node(manual, "label", "Rationale");
            node(reason, "textarea", "", "form-control").id = "rs-reason";
            button(manual, "Stage manual candidate", () => work("Checking manual changes…", async () => {
                const patches = plan.regions.map(p => ({id:p.id,
                    code:get("delete-" + p.id)?.checked ? null : get("code-" + p.id).value}));
                const patch = JSON.stringify({explanation:get("reason").value, patches});
                const item = await call("manual", {...key(), patch});
                const prior = batch.candidates.find(c => c.candidate_id === item.candidate_id);
                if (!prior) batch.candidates.push(item);
                status.textContent = prior ? "Candidate already exists." : "Manual candidate ready for review.";
                review(prior || item);
                get("output").scrollIntoView({block:"start"});
            }));
        }
        get("export").onclick = () => { if (batch && current()) download(batch); };
        get("preview").onclick = () => work("Scanning both workspaces…", async () => {
            batch = null;
            get("plan").replaceChildren();
            get("output").replaceChildren();
            const response = await apiFetch("/api/conflicts/project/" + encodeURIComponent(project), {}, 90000);
            if (!response.ok) throw new Error("Cannot verify the project baseline.");
            const report = await response.json();
            if (report.status !== "review") throw new Error(report.status === "clear" ?
                "No conflicts detected." : "Incomplete scan. Review the diagnostics in Conflict Center.");
            const plan = await call("preview", {snapshot:response.headers.get("X-Conflict-Snapshot"),
                feedback:get("feedback").value});
            if (!current()) return;
            batch = {created:new Date().toISOString(), plan, attempts:[], candidates:[], decisions:[]};
            sessions.unshift(batch);
            sessions.splice(5);
            showPlan(plan);
            status.textContent = "Preview ready. Review the regions before generating.";
        });
    }
    return {render, init, batches, useFeedback};
})();
