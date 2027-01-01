const reportCenter = (() => {
    function render(demo) {
        return `<div id="report-center">
          <div class="breadcrumb">Research / Reports</div>
          <div class="dashboard-heading">
            <div><h1>${demo ? "Demonstration · Reports" : "Reports"}</h1>
            <p class="page-description">Compare textual and structural decisions or review the archived pilot.</p></div>
            <a class="btn btn-secondary" href="#analytics">Research Analytics</a>
          </div>
          <section class="card dashboard-section">
            <h2>Conflict review</h2>
            <form id="report-form">
                <label>Source<select class="form-control" id="report-source">
                    <option value="dependency">Demo · Broken import</option>
                    <option value="overlap">Demo · Overlapping changes</option>
                    <option value="independent">Demo · Independent changes</option>
                </select></label>
                <button class="btn btn-primary" id="report-submit">Generate report</button>
                <button type="button" hidden class="btn btn-secondary" id="report-save">Download JSON</button>
            </form>
            <p id="report-hint"></p><p id="report-status" role="status"></p>
            <div id="report-result"></div>
          </section>
          <section class="card dashboard-section">
            <h2>Archived research pilot</h2>
            <p>60 AI-reviewed cases. Human verification is pending. Downloads contain the unblinded evidence.</p>
            <div class="rp-links">
              <a href="/api/analytics/tables" target="_blank" rel="noopener">Print tables and figures</a>
              <a href="/api/analytics/download" download>Download evidence ZIP</a>
            </div>
          </section></div>`;
    }
    async function init(demo) {
        const root = document.getElementById("report-center");
        const get = name => root.querySelector("#report-"+name);
        const source = get("source"), output = get("result");
        const active = localStorage.getItem("conflictlab_active_project");
        let data, filename;
        function add(parent, tag, text) {
            const el = document.createElement(tag);
            el.textContent = text;
            parent.append(el);
            return el;
        }
        function reset() {
            get("save").hidden = true;
            output.replaceChildren();
            get("status").textContent = "";
            get("hint").textContent = source.value.startsWith("project/") ?
                "Scans the current baseline and both agent workspaces. Review the report before sharing." :
                "Runs Git and AST detection on fixed Python examples. No inference, code execution or project edits.";
        }
        source.onchange = reset;
        reset();
        get("form").onsubmit = async e => {
            e.preventDefault();
            reset();
            const key = source.value, project = key.startsWith("project/");
            get("submit").disabled = source.disabled = true;
            get("status").textContent = "Analyzing changes…";
            try {
                const response = await apiFetch(project ? "/api/conflicts/"+key : "/api/reports/demo/"+key, {}, 90000);
                const report = await response.json();
                if (!response.ok) throw new Error(typeof report.detail==="string" ? report.detail : "Report unavailable.");
                const snapshot = response.headers.get("X-Conflict-Snapshot");
                const scan = project ? report : report.ast.report;
                data = {snapshot, report};
                filename = "conflictlab-"+key.replace("/","-")+".json";
                if (!project) {
                    add(output,"h3","Git · "+report.git.prediction+"    /    AST · "+(report.ast.prediction || "unknown"));
                    add(output,"p","Agent A · "+report.case.task_a);
                    add(output,"p","Agent B · "+report.case.task_b);
                    const grid=add(output,"div","");
                    grid.className="rp-grid";
                    for (const [name,files] of [["Baseline",report.case.base],["Agent A",report.case.agent_a],["Agent B",report.case.agent_b]]) {
                        const box=add(grid,"div","");
                        add(box,"h3",name);
                        add(box,"pre",Object.entries(files).map(([p,s])=>p+"\n"+(s||"(empty)")).join("\n"));
                    }
                } else add(output,"h3","Project "+scan.project_id+" · "+scan.status);
                for (const f of scan.findings) {
                    add(output,"h3",f.rule+" · "+f.subject);
                    add(output,"p",f.explanation);
                }
                if (scan.status==="incomplete") add(output,"p","Incomplete analysis. A safe merge has not been established.");
                const detail=add(output,"details","");
                add(detail,"summary","View evidence and snapshot");
                add(detail,"pre",JSON.stringify(data,null,2));
                get("status").textContent=scan.findings.length+" findings · "+scan.status;
                get("save").hidden=false;
            } catch (error) {
                get("status").textContent=error.message;
            } finally { get("submit").disabled = source.disabled = false; }
        };
        get("save").onclick=()=>{
            const a=document.createElement("a");
            a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:"application/json"}));
            a.download=filename;
            a.click();
            setTimeout(()=>URL.revokeObjectURL(a.href),1000);
        };
        if (demo) return;
        try {
            const response=await apiFetch("/api/projects");
            if(!response.ok) throw new Error();
            const projects=await response.json();
            for (const p of projects) source.add(new Option("Project · "+p.name,"project/"+p.id));
            if (!source.disabled && !data && projects.some(p=>String(p.id)===active) && source.value==="dependency") {
                source.value="project/"+active;
                reset();
            }
        } catch {
            get("status").textContent="Projects unavailable. Fixed examples remain available.";
        }
    }
    return {render, init};
})();
