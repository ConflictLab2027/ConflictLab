/* Validation Center keeps review inputs in memory. Rebuild every report on the server. */
const validationCenter = (() => {
    const names = { baseline:"Baseline", agent_a:"Agent A", agent_b:"Agent B", candidate:"Candidate" };
    const active = () => localStorage.getItem("conflictlab_active_project");
    let preferred = null;
    function open(plan, item) {
        preferred = plan.plan_hash + item.candidate_id;
        location.hash = "validation";
    }
    function render() {
        return `<div id="validation-center">
            <div class="breadcrumb">Resolution and Validation / Validation Center</div>
            <div class="dashboard-heading">
                <div><h1>Validation Center</h1>
                <p class="page-description">Compare an approved candidate with the baseline and both agents.</p></div>
                <a href="#resolution" class="btn btn-secondary">Resolution Studio</a>
            </div>
            <section class="card vc-card">
                <div class="vc-row">
                    <label for="vc-choice">Approved candidate</label>
                    <button class="btn btn-secondary" id="vc-import">Load exported review</button>
                    <input type="file" id="vc-file" accept=".json" hidden>
                </div>
                <select class="form-control" id="vc-choice"></select>
                <details id="vc-patch" hidden><summary>Review proposed replacements</summary><pre></pre></details>
                <label for="vc-criteria">Task criteria (optional)</label>
                <textarea class="form-control" id="vc-criteria" rows="3" placeholder="sample.py::value == 27" maxlength="3072"></textarea>
                <p class="page-description">Use one check per line, up to 12. Check a definition with
                <code>file.py::Class.method</code> or a literal assignment with <code>file.py::name == "text"</code>.
                To require a discovered baseline test, add <code>pytest test_sample.py::test_value</code>.
                Static checks never run tests. Runtime validation checks the full suite and reports the selected tests separately.</p>
                <div class="vc-row">
                    <button id="vc-check" class="btn btn-primary">Run static checks</button>
                    <button id="vc-run" class="btn btn-secondary" hidden>Run isolated tests</button>
                    <span role="status" id="vc-status"></span>
                </div>
            </section>
            <div id="vc-result"></div>
        </div>`;
    }
    function add(parent, tag, text, cls="") {
        const el = document.createElement(tag);
        el.textContent = text;
        el.className = cls;
        parent.append(el);
        return el;
    }
    function save(data) {
        const link = document.createElement("a");
        link.href = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:"application/json"}));
        link.download = "validation-" + data.report_hash.slice(0,12) + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }
    function table(parent, labels, rows) {
        const box = add(parent, "div", "", "vc-table");
        const tbl = add(box, "table", "");
        const head = add(add(tbl,"thead",""), "tr","");
        labels.forEach(label => add(head, "th", label));
        const body = add(tbl,"tbody","");
        for (const values of rows) {
            const row = add(body, "tr", "");
            values.forEach(value => add(row, "td", String(value)));
        }
    }
    function show(parent, data) {
        const card = add(parent, "section", "", "card vc-card");
        const row = add(card, "div", "", "vc-row");
        const status = data.status === "blocked" ? "Validation blocked" :
            data.status === "failed" ? "Validation failed" : "Required checks passed";
        add(row, "h2", status);
        add(row, "button", "Export validation report", "btn btn-secondary").onclick = () => save(data);
        add(card, "p", (data.static_passed ? "Candidate static checks passed" : "Candidate static checks failed") +
            " · " + (data.merge_eligible ? "Eligible for review" : "Merge blocked") + " · " + data.seconds + " s",
            data.merge_eligible ? "" : "vc-notice");
        data.blockers.forEach(reason => add(card, "p", reason));
        const runtime = data.runtime;
        table(card, ["Version","Python files","Syntax errors","Issues","Tests found","Runtime"],
            Object.entries(names).map(([key,name]) => {
                const v = data.versions[key];
                return [name,v.files,v.syntax_errors,v.issue_count,v.test_count,runtime.results[key]?.status || "Not run"];
            }));
        add(card,"p","Test discovery uses names in source. Only a runtime result confirms execution.", "page-description");
        if (data.checks.length) {
            add(card,"h3","Task criteria");
            table(card, ["Criterion",...Object.values(names)], data.checks.map(c =>
                [c.criterion + (c.regression ? " · regression" : ""), ...Object.keys(names).map(k => c.states[k])]));
        }
        for (const [key,label] of Object.entries(names)) {
            const v = data.versions[key], run = runtime.results[key];
            const detail = add(card,"details","");
            detail.open = key === "candidate" && v.issue_count > 0;
            add(detail, "summary", label + " · " + v.issue_count + " issues · " + v.test_count + " tests found");
            if (v.issues.length) add(detail,"pre",v.issues.join("\n"));
            if (v.tests.length) add(detail,"pre",v.tests.join("\n"));
            if (v.issue_count > v.issues.length || v.test_count > v.tests.length)
                add(detail,"p","Lists show up to 50 issues and 100 discovered tests per version.");
            if (run) add(detail,"pre",JSON.stringify({run, regressions:runtime.regressions[key]}, null, 2));
        }
        if (data.feedback) {
            add(card, "h3", "Feedback for Resolution Studio");
            add(card, "pre", data.feedback);
            add(card, "button", "Use feedback in Resolution Studio", "btn btn-secondary").onclick = () => {
                if (String(data.project_id) === active()) resolutionStudio.useFeedback(data.project_id, data.feedback);
            };
        }
        add(card,"p","Candidate " + data.candidate_id.slice(0,12) + " · Baseline " + data.baseline_commit.slice(0,12) +
            " · " + new Date(data.at).toLocaleString(), "page-description");
    }
    function init() {
        const project = active(), root = document.getElementById("validation-center");
        const current = () => root.isConnected && project === active();
        const el = key => root.querySelector("#vc-" + key);
        const select = el("choice"), status = el("status"), result = el("result");
        const options = new Map();
        function reset() {
            result.replaceChildren();
            el("run").hidden = true;
            const choice = options.get(select.value);
            el("patch").hidden = !choice;
            el("patch").querySelector("pre").textContent = choice ? JSON.stringify(JSON.parse(choice.patch),null,2) : "";
            el("check").disabled = !choice;
            select.disabled = !options.size;
            status.textContent = choice ? "Ready to verify the current project." :
                "Approve a candidate in Resolution Studio or load an exported review.";
        }
        function include(batch, imported) {
            const plan = batch.plan;
            if (String(plan.project_id) !== project || plan.schema !== "conflictlab.resolution.v1" ||
                !Array.isArray(batch.decisions) || !Array.isArray(batch.candidates)) return;
            const added = [];
            for (const d of batch.decisions) {
                if (d.decision !== "approved" || d.merged !== false || d.plan_hash !== plan.plan_hash) continue;
                const item = batch.candidates.find(c => c.candidate_id === d.candidate_id);
                if (!item?.patch || !/^[a-f0-9]{64}$/.test(item.candidate_id)) continue;
                const id = plan.plan_hash + item.candidate_id;
                if (!options.has(id)) {
                    options.set(id, {snapshot:plan.snapshot, plan_hash:plan.plan_hash, feedback:plan.feedback,
                        decision:"approved", candidate_id:item.candidate_id, confirmed:true, patch:JSON.stringify(item.patch)});
                    select.add(new Option((imported ? "Loaded review" : "Tab review") + " · " +
                        item.candidate_id.slice(0,12) + " · " + new Date(d.at).toLocaleString(), id));
                }
                added.push(id);
            }
            return added[0];
        }
        if (!project) {
            reset();
            el("import").disabled = true;
            status.textContent = "Select a project first.";
            return;
        }
        resolutionStudio.batches(project).forEach(batch => include(batch, false));
        if (options.has(preferred)) select.value = preferred;
        preferred = null;
        select.onchange = reset;
        el("criteria").oninput = reset;
        el("import").onclick = () => el("file").click();
        el("file").onchange = async () => {
            const input = el("file"), file = input.files[0];
            input.value = "";
            if (!file) return;
            try {
                if (file.size > 24*1024*1024) throw Error();
                const batch = JSON.parse(await file.text());
                if (!current()) return;
                const first = include(batch,true);
                if (!first) throw Error();
                select.value = first;
                reset();
                el("patch").open = true;
            } catch {
                reset();
                status.textContent = "Choose an approved JSON review for this project under 24 MiB.";
            }
        };
        async function check(runtime) {
            if (!current() || !options.has(select.value)) return;
            const body = {...options.get(select.value), criteria:el("criteria").value, run_tests:runtime};
            result.replaceChildren();
            el("run").hidden = true;
            const controls = [select,el("criteria"),el("check"),el("import")];
            controls.forEach(c => c.disabled = true);
            status.textContent = runtime ? "Running isolated tests…" : "Checking four versions…";
            try {
                const response = await apiFetch("/api/validation/project/" + encodeURIComponent(project) + "/check",
                    {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)},
                    runtime ? 1500000 : 120000);
                const data = await response.json();
                if (!current()) return;
                if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Invalid validation inputs.");
                show(result, data);
                if (data.static_passed) {
                    add(result.firstElementChild, "button", "Open Merge Manager", "btn btn-secondary")
                        .onclick = () => { if (current()) mergeManager.open(project, body); };
                }
                el("run").hidden = !data.runtime.ready;
                status.textContent = "Report ready. Export before leaving this page.";
            } catch (error) {
                status.textContent = error.message;
            } finally {
                controls.forEach(c => c.disabled = false);
            }
        }
        el("check").onclick = () => check(false);
        el("run").onclick = () => check(true);
        reset();
    }
    return {open, render, init};
})();
