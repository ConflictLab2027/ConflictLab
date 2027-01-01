const benchmarkLab = (() => {
    const render = () => `
        <section class="card dashboard-section" id="benchmark">
            <div class="section-toolbar">
                <h2>Controlled Python benchmark</h2>
                <span>v1 · AI-reviewed · Human sign-off pending</span>
            </div>
            <p>Compare Git and AST detection on fixed snapshots. No project selection required.</p>
            <form id="bm-form">
                <label>Cases<select class="form-control" id="bm-case" required></select></label>
                <label>Methods<select class="form-control" id="bm-mode">
                    <option value="detect">Git + AST</option>
                    <option value="paired">Add paired local SLM</option>
                </select></label>
                <label>Repeats<input class="form-control" id="bm-repeats" type="number"
                    required min="1" max="5" value="2"></label>
                <label>First seed<input class="form-control" id="bm-seed" type="number"
                    required min="0" max="2147483642" value="42"></label>
                <button class="btn btn-primary" id="bm-run" disabled>Run pilot</button>
            </form>
            <p id="bm-hint"></p>
            <p id="bm-status" role="status">Verifying frozen cases…</p>
            <div id="bm-output" hidden>
                <div class="section-toolbar">
                    <h3>Latest pilot</h3>
                    <button class="btn btn-secondary" id="bm-save">Download JSON</button>
                </div>
                <p id="bm-info"></p>
                <div class="bm-scroll"><table>
                    <thead><tr><th>Case</th><th>Repeat</th><th>Frozen label</th>
                    <th>Git</th><th>AST</th><th>SLM only</th><th>AST-assisted</th></tr></thead>
                    <tbody id="bm-rows"></tbody>
                </table></div>
                <details id="bm-details" hidden><summary>Recorded trial</summary><pre></pre></details>
                <p>AST matches measure structure only. Generated packages are never executed.
                   Download before leaving this page or starting another run.</p>
            </div>
        </section>`;

    async function init() {
        const root = document.getElementById("benchmark");
        const get = key => root.querySelector("#bm-" + key);
        const choice = get("case"), mode = get("mode"), form = get("form");
        const status = get("status"), run = get("run");
        let artifact, cases, busy = false;
        const selected = () => cases.filter(c =>
            choice.value === "all" || choice.value === c.family || choice.value === c.id);
        const paired = () => mode.value === "paired";
        function explain() {
            const rows = selected();
            const single = rows.length === 1;
            run.disabled = busy || !rows.length || (paired() && !single);
            get("seed").disabled = !paired();
            get("hint").textContent = (single ?
                "A · " + rows[0].task_a + " B · " + rows[0].task_b : rows.length + " cases. ") +
                (paired() ? (single ? " Two local Ollama calls per repeat. This may take several minutes."
                                    : "Choose one case for local inference.") :
                " Detection is deterministic and uses no model.");
        }
        function display() {
            const rows = get("rows");
            rows.replaceChildren();
            get("details").hidden = true;
            get("info").textContent = artifact.trials.length + " trials · " +
                artifact.run_id + " · Select a case to inspect its evidence.";
            for (const trial of artifact.trials) {
                const row = rows.insertRow();
                const button = document.createElement("button");
                button.type = "button";
                button.textContent = trial.id;
                button.onclick = () => {
                    const area = get("details");
                    area.querySelector("pre").textContent = JSON.stringify(trial, null, 2);
                    area.hidden = false;
                    area.open = true;
                    area.scrollIntoView({block:"nearest"});
                };
                row.insertCell().append(button);
                const result = name => trial.resolution?.find(v => v.method === name)?.status || "—";
                for (const value of [trial.repeat, artifact.freeze.labels[trial.id],
                    trial.git.prediction || "unknown", trial.ast.prediction || "unknown",
                    result("slm_only"), result("ast_assisted")]) {
                    row.insertCell().textContent = value;
                }
            }
            get("output").hidden = false;
        }
        try {
            const response = await apiFetch("/api/benchmark/cases");
            if (!response.ok) throw new Error("Cannot verify benchmark files.");
            cases = (await response.json()).cases;
            choice.add(new Option("All " + cases.length + " cases", "all"));
            for (const family of [...new Set(cases.map(c => c.family))].sort()) {
                choice.add(new Option(family.replaceAll("_", " ") + " · group", family));
            }
            for (const c of cases) choice.add(new Option(c.id + " · " + c.family, c.id));
            choice.onchange = mode.onchange = explain;
            explain();
            status.textContent = "";
        } catch (error) {
            status.textContent = error.message;
            return;
        }
        form.onsubmit = async event => {
            event.preventDefault();
            if (run.disabled) return;
            busy = true;
            run.disabled = true;
            const request = {ids:selected().map(c => c.id), paired:paired(),
                repeats:Number(get("repeats").value), seed:Number(get("seed").value)};
            get("output").hidden = true;
            status.textContent = "Running pilot… Stay on this page to download the results.";
            try {
                const response = await apiFetch("/api/benchmark/run", {method:"POST",
                    headers:{"Content-Type":"application/json"}, body:JSON.stringify(request)}, 3300000);
                const body = await response.json();
                if (!response.ok) throw new Error(typeof body.detail === "string" ?
                    body.detail : "Check the selected cases and run settings.");
                artifact = body;
                display();
                status.textContent = "Pilot recorded in this tab.";
            } catch (error) {
                status.textContent = error.message;
            } finally {
                busy = false;
                explain();
            }
        };
        get("save").onclick = () => {
            const link = document.createElement("a");
            link.href = URL.createObjectURL(new Blob([JSON.stringify(artifact, null, 2)],
                {type:"application/json"}));
            link.download = "m13-" + artifact.run_id + ".json";
            link.click();
            setTimeout(() => URL.revokeObjectURL(link.href), 1000);
        };
    }
    return {render, init};
})();
