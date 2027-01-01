/* All source and Git state is reconstructed on the server for every decision. */
const mergeManager = (() => {
    let pending;
    function open(project, review) {
        pending = {project, review:{...review, run_tests:false}};
        location.hash = "merge";
    }
    function render() {
        return `<div id="merge-manager">
            <div class="breadcrumb">Resolution and Validation / Merge Manager</div>
            <div class="dashboard-heading">
                <div><h1>Merge Manager</h1>
                <p class="page-description">Review changes in a separate integration repository.
                The original and both agent workspaces stay unchanged.</p></div>
                <a href="#validation" class="btn btn-secondary">Validation Center</a>
            </div>
            <section class="card mm-card">
                <div class="mm-row"><h2 id="mm-source">Independent changes</h2>
                <button class="btn btn-secondary" id="mm-reset" hidden>Use independent changes</button></div>
                <p id="mm-note">A reviewed resolution can be sent here from Validation Center.</p>
                <label for="mm-criteria">Task criteria (optional)</label>
                <textarea class="form-control" rows="2" id="mm-criteria" maxlength="3072"
                    placeholder="pytest test_sample.py::test_value"></textarea>
                <div class="mm-row"><button id="mm-preview" class="btn btn-primary">Preview combination</button>
                <span role="status" id="mm-status"></span></div>
            </section>
            <div id="mm-preview-area"></div>
            <section class="card mm-card">
                <div class="mm-row"><h2>Integration history</h2>
                    <button id="mm-refresh" class="btn btn-secondary">Refresh history</button></div>
                <div id="mm-history"></div>
            </section>
        </div>`;
    }
    function init() {
        const root = document.getElementById("merge-manager");
        const el = name => root.querySelector("#mm-" + name);
        const active = () => localStorage.getItem("conflictlab_active_project");
        const project = active(), status = el("status"), panel = el("preview-area");
        const current = () => root.isConnected && project === active();
        let review = pending?.project === project ? pending.review : null, busy = false;
        pending = null;
        function node(parent, tag, text, cls="") {
            const n = document.createElement(tag);
            n.textContent = text;
            n.className = cls;
            parent.append(n);
            return n;
        }
        async function call(route, body) {
            if (!current()) throw Error("Select the project again.");
            const response = await apiFetch("/api/merge/project/" + encodeURIComponent(project) + "/" + route,
                body ? {method:"POST", headers:{"Content-Type":"application/json"},body:JSON.stringify(body)} : {},
                route === "decision" ? 1800000 : 300000);
            if (!current()) throw Error("Project changed.");
            if (response.ok && route === "export") return response.blob();
            const data = await response.json();
            if (!response.ok) throw Error(typeof data.detail === "string" ? data.detail : "Invalid integration request.");
            return data;
        }
        async function work(text, action) {
            if (busy || !current()) return;
            busy = true;
            status.textContent = text;
            root.inert = true;
            try { await action(); }
            catch (err) {
                panel.replaceChildren();
                status.textContent = err.message;
                status.scrollIntoView({block:"nearest"});
            } finally {
                root.inert = false;
                busy = false;
            }
        }
        function button(parent, text, action, primary=false) {
            const b = node(parent,"button",text,"btn " + (primary ? "btn-primary" : "btn-secondary"));
            b.onclick = action;
            return b;
        }
        function history(state) {
            const box = el("history");
            box.replaceChildren();
            if (!state.enabled) {
                node(box,"p","Preview only. Live Git writes are disabled.","mm-alert");
                return;
            }
            if (!state.events.length) node(box,"p","No integration decisions for this project yet.");
            const latest = state.events[0];
            if (latest?.action === "accepted") {
                const row = node(box,"div","","mm-row");
                button(row,"Export merged ZIP",() => work("Checking the accepted tree…",async () => {
                    const blob = await call("export",{head:state.head});
                    const a = document.createElement("a");
                    a.href = URL.createObjectURL(blob);
                    a.download = "integration-" + state.head.slice(0,12) + ".zip";
                    a.click();
                    setTimeout(() => URL.revokeObjectURL(a.href),1000);
                    status.textContent = "Exported the accepted repository files.";
                }),true);
                button(row,"Roll back integration",() => {
                    if (!confirm("Restore the pre-merge snapshot in a new integration commit?")) return;
                    work("Restoring snapshot…",async () => {
                        await call("rollback",{head:state.head,confirmed:true});
                        panel.replaceChildren();
                        history(await call("history"));
                        status.textContent = "Snapshot restored. Previous merge retained in history.";
                    });
                });
            }
            for (const event of state.events) {
                const details = node(box,"details","");
                node(details,"summary",event.action + " · " + event.commit.slice(0,12) + " · " +
                    new Date(event.at).toLocaleString());
                node(details,"pre",JSON.stringify(event,null,2));
            }
        }
        function display({plan,validation,history:state}, selection) {
            panel.replaceChildren();
            history(state);
            const card = node(panel,"section","","card mm-card");
            node(card,"h2","Combined changes");
            node(card,"p",plan.changes.length + " changed · " + plan.files + " final files · Baseline " +
                plan.baseline_commit.slice(0,12));
            for (const file of plan.changes) {
                const detail = node(card,"details","");
                detail.open = plan.changes.length <= 3;
                node(detail,"summary",file.operation + " · " + file.path);
                node(detail,"pre",file.diff || "No visible line differences");
            }
            node(card,"h3",validation.static_passed ? "Static checks passed" : "Static checks failed");
            for (const text of validation.blockers) node(card,"p",text,"mm-alert");
            if (validation.feedback) node(card,"pre",validation.feedback);
            if (!state.enabled) return;
            if (state.events[0]?.action === "accepted") {
                node(card,"p","Roll back the current integration before replacing it.");
                return;
            }
            const row = node(card,"div","","mm-row");
            function decide(decision) {
                const accept = decision === "accept";
                if (!confirm(accept ? "Run final isolated tests and commit only if they pass?" :
                    "Record a rejection without integrating changes?")) return;
                work(accept ? "Revalidating all four versions…" : "Recording decision…",async () => {
                    const result = await call("decision",{selection,decision,confirmed:true,
                        head:state.head,plan_hash:plan.plan_hash});
                    history(await call("history"));
                    row.remove();
                    status.textContent = result.action === "blocked" ? "Validation failed. No merge committed." :
                        result.action === "accepted" ? "Merge committed to the integration repository." :
                        "Rejection recorded. No changes integrated.";
                    node(card,"pre",result.validation.feedback || status.textContent);
                    const details = node(card,"details","");
                    node(details,"summary","Validation report");
                    node(details,"pre",JSON.stringify(result.validation,null,2));
                });
            }
            button(row,"Reject changes",() => decide("reject"));
            button(row,"Validate and merge",() => decide("accept"),true).disabled = !validation.runtime.ready;
        }
        if (!project) {
            status.textContent = "Select a project first.";
            el("preview").disabled = el("refresh").disabled = true;
            return;
        }
        if (review) {
            el("source").textContent = "Reviewed candidate";
            el("note").textContent = review.candidate_id;
            el("criteria").value = review.criteria;
            el("criteria").readOnly = true;
            el("reset").hidden = false;
        }
        el("reset").onclick = () => {
            review = null;
            el("source").textContent = "Independent changes";
            el("note").textContent = "Uses both current agent workspaces.";
            el("criteria").value = "";
            el("criteria").readOnly = false;
            el("reset").hidden = true;
            panel.replaceChildren();
            status.textContent = "";
        };
        el("criteria").oninput = () => { panel.replaceChildren(); status.textContent = ""; };
        el("preview").onclick = () => work("Verifying the baseline and both agents…",async () => {
            const selection = {review,criteria:el("criteria").value};
            panel.replaceChildren();
            display(await call("preview",selection),selection);
            status.textContent = "Preview ready. No changes committed.";
        });
        el("refresh").onclick = () => work("Reading history…",async () => {
            panel.replaceChildren();
            history(await call("history"));
            status.textContent = "";
        });
        el("refresh").click();
    }
    return {open,render,init};
})();
