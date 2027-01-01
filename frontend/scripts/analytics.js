const researchAnalytics = (() => {
    const names = {git:"Git textual", ast:"AST", slm_only:"SLM only", ast_assisted:"AST-assisted"};
    const detectors = ["git", "ast"], arms = ["slm_only", "ast_assisted"];
    const percent = n => n == null ? "N/A" : (n*100).toFixed(1) + "%";
    const ms = n => n == null ? "N/A" : (n*1000).toFixed(2);
    const mib = n => n == null ? "N/A" : (n/1048576).toFixed(1);
    const family = name => name.replaceAll("_", " ");
    const escape = value => String(value).replace(/[&<>"']/g, c =>
        ({"&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"})[c]);
    const table = (label, headers, rows) => `
      <div class="ra-scroll"><table aria-label="${escape(label)}">
        <thead><tr>${headers.map(h => `<th scope="col">${escape(h)}</th>`).join("")}</tr></thead>
        <tbody>${rows.map(row => `<tr>${row.map(cell => `<td>${escape(cell)}</td>`).join("")}</tr>`).join("")}</tbody>
      </table></div>`;
    const pill = (caption, value, detail) => `<article class="card"><span>${caption}</span>
      <strong>${value}</strong><p>${detail}</p></article>`;
    const bars = (caption, measures) => `<div class="ra-bar">
      <span>${escape(caption)}</span><div>${measures.map((v,i) =>
        `<div class="ra-track" aria-label="${names[detectors[i]]} ${percent(v)}">
            <i style="width:${(v || 0)*100}%"></i><b>${percent(v)}</b></div>`).join("")}</div></div>`;

    function render() {
        return `<div id="analytics">
          <div class="breadcrumb">Research / Research Analytics</div>
          <div class="ra-heading"><div><h1>Research Analytics</h1>
          <p>Frozen Python pilot · AI-reviewed labels · Human sign-off pending</p></div>
          <nav hidden><a class="btn btn-secondary" href="/api/analytics/tables" target="_blank"
             rel="noopener">Print tables</a>
          <a class="btn btn-primary" href="/api/analytics/download" download>Download evidence</a></nav></div>
          <p id="ra-status" role="status">Verifying archived evidence…</p>
          <div id="ra-content"></div></div>`;
    }
    function display(root, s) {
        const git = s.detection.git, ast = s.detection.ast;
        const resolution = s.resolution;
        const totals = s.runs;
        const methods = [...detectors, ...arms];
        const behavior = s.behavior;
        const resources = Object.entries(s.resources).map(([k,r]) => [k, totals[k].seconds.toFixed(2),
            r.seconds.toFixed(2), r.samples, r.cpu_seconds.toFixed(2), percent(r.host_cpu_percent_mean/100),
            mib(r.peak_rss_bytes), mib(r.model_vram_bytes)]);
        const evidence = root.querySelector("#ra-content");
        evidence.innerHTML = `
          <section class="ra-stats">
            ${pill("Unique cases", git.cases, totals.detection.trials+" detection trials")}
            ${pill("Git accuracy", percent(git.accuracy), git.fn+" missed conflicts")}
            ${pill("AST accuracy", percent(ast.accuracy), ast.fn+" missed conflicts")}
            ${pill("Behavioral checks", behavior.containers+" runs", totals.paired.cases+" cases · 2 seeds · 2 methods")}
          </section>
          <section class="card">
            <div class="ra-heading"><h2>Detection</h2>
              <label>Scenario family <select id="ra-family" class="form-control">
                 <option value="all">All families</option></select></label></div>
            <div class="ra-split">
              <div><h3 id="ra-selection">All families</h3>
                <div id="ra-bars"></div></div>
              <div><h3>Accuracy by family</h3>
                ${Object.entries(s.families).map(([key,v]) =>
                   bars(family(key), detectors.map(m => v.detection[m].accuracy))).join("")}</div>
            </div>
            <div class="ra-key"><span>Git textual</span><span>AST</span></div>
            <div id="ra-matrix"></div>
            <p>One decision per case. Inconsistent or incomplete repeats are unknown. The 95% Wilson intervals
               are descriptive because scenarios share templates. N/A indicates an undefined rate.</p>
            <details><summary id="ra-discord"></summary><div id="ra-cases"></div></details>
          </section>
          <section class="card">
            <h2>Resolution outcomes</h2>
            <p>Two selected cases with two seeds per method. Static matches compare reference ASTs.
               Behavioral success requires the combined acceptance test and both task probes to pass.</p>
            ${table("Resolution", ["Method","AST matches","Success","Tests passed","Task A","Task B","Both tasks"],
                arms.map(m => {
                    const r=resolution[m];
                    return [names[m],r.matches+"/"+r.attempts,r.successes+"/"+r.evaluated,r.passed+"/"+r.tests,
                            percent(r.task_a),percent(r.task_b),percent(r.both)];
                }))}
            <div class="ra-heading"><h3>Attempt review</h3>
                <label><input type="checkbox" id="ra-failures" checked> Failures only</label></div>
            <div id="ra-attempts"></div>
            <p>One-time Docker evaluation · ${behavior.containers} containers removed ·
              ${behavior.timeouts} timeouts · ${behavior.execution_errors} infrastructure errors ·
              ${behavior.security_violations} observed security violations. Live execution is disabled.</p>
          </section>
          <section class="card">
            <h2>Latency and resources</h2>
            ${table("Latency in milliseconds",["Method","Samples","Mean ms","Median ms","SD ms","Min ms","Max ms"],
                methods.map(m => {
                    const d=s.latency_seconds[m] || resolution[m].latency_seconds;
                    return [names[m],d.n,...["mean","median","sd","minimum","maximum"].map(k=>ms(d[k]))];
                }))}
            <p>Model timings include request latency. The first SLM-only call took 4.519 seconds.
               The original paired run excludes the later ${behavior.elapsed_seconds.toFixed(2)} s behavioral evaluation.</p>
            <h3>Separate resource replay</h3>
            ${table("Replay resources",["Batch","Original s","Replay s","Samples","CPU s","Host CPU","RSS MiB","VRAM MiB"],resources)}
            <p>CPU seconds and peak sampled RSS cover the Python runner. Host CPU includes other processes.
               VRAM is the peak sampled Ollama model allocation. Replay responses were excluded from scoring.</p>
          </section>
          <section class="card"><h2>Evidence and limits</h2>
            <p>All ten extra AST detections come from the same provider-rename pattern.
               The two resolution cases cannot establish which method generally works better.</p>
            <p>Download the original runs, security and test records, resource samples, labels, CSV files,
               charts, tables and SHA-256 manifest. The dashboard only reads the archived pilot.</p>
            <p>Label freeze <code>${escape(s.freeze_sha256)}</code></p></section>`;
        const get = id => root.querySelector("#ra-"+id);
        for (const key of Object.keys(s.families)) get("family").add(new Option(family(key), key));
        function filter() {
            const key = get("family").value;
            const group = key==="all" ? s : s.families[key];
            const d = group.detection;
            get("selection").textContent = get("family").selectedOptions[0].text + " · " + d.git.cases + " cases";
            get("bars").innerHTML = ["precision","recall","f1","accuracy"].map(k =>
                bars(k==="f1"?"F1":k, detectors.map(m=>d[m][k]))).join("");
            get("matrix").innerHTML = table("Confusion counts",["Method","TP","TN","FP","FN","Unknown","95% accuracy interval"],
              detectors.map(m=>[names[m],d[m].tp,d[m].tn,d[m].fp,d[m].fn,d[m].unknown,
                d[m].accuracy_ci95?.map(percent).join(" – ") || "N/A"]));
            const rows=s.decisions.filter(r => (key==="all" || r.family===key) && r.git!==r.ast);
            get("discord").textContent = rows.length+" differing decisions";
            get("cases").innerHTML=table("Differing decisions",["Case","Family","Label","Git","AST"],
                rows.map(r=>[r.id,family(r.family),r.label,r.git,r.ast]));
        }
        function attempts() {
            const rows=s.outcomes.filter(r=>!get("failures").checked || !r.success);
            get("attempts").innerHTML=table("Resolution attempts",["Case","Seed","Method","Static","Tests","Outcome"],
                rows.map(r=>[r.id,r.seed,names[r.method],family(r.status),r.passed+"/"+r.tests,r.reason || "Passed"]));
        }
        get("family").onchange=filter;
        get("failures").onchange=attempts;
        filter();
        attempts();
        root.querySelector("nav").hidden = false;
    }

    async function init() {
        const root = document.getElementById("analytics");
        const status = root.querySelector("#ra-status");
        try {
            const response = await apiFetch("/api/analytics/pilot");
            if (!response.ok) throw new Error("Unable to verify the archived pilot. Check the evidence files.");
            display(root, await response.json());
            status.hidden = true;
        } catch (error) {
            status.textContent = error.message;
        }
    }
    return {render, init};
})();
