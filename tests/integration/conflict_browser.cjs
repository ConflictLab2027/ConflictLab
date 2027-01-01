// Headless Edge on a private test server. All agent edits target disposable files.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const live = process.argv[3] === "live";
    const project = live ? 2 : 1;
    const evidence = live && process.env.CONFLICTLAB_TEST_OUTPUT;
    const browser = await chromium.launch({channel: "msedge", headless: true});
    const page = await browser.newPage({viewport: {width: 1440, height: 1024}});
    page.setDefaultTimeout(15000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    const id = name => page.locator("#" + name);
    const nav = name => page.goto(url + "/#" + name);
    async function capture(name, section) {
        if (evidence) await id(section).screenshot({path: path.join(evidence, name + ".png")});
    }
    async function download(button, name) {
        const event = page.waitForEvent("download");
        await id(button).click();
        const raw = await fs.readFile(await (await event).path());
        if (evidence) await fs.writeFile(path.join(evidence, name + ".json"), raw, {flag:"wx"});
        return JSON.parse(raw);
    }
    try {
        await nav("projects");
        const select = page.locator('button[onclick="selectProject(' + project + ')"]');
        await select.waitFor();
        if (await select.isEnabled()) await select.click();
        let structural;
        if (live) {
            await nav("agents");
            for (const [agent, value] of [["A", 12], ["B", 27]]) {
                await id("agent-instruction-" + agent).fill(
                    "Modify only sample.py. Replace its single assignment with value = " +
                    value + ". Return exactly one modify edit with that line and no other code.");
                await id("agent-start-" + agent).click();
            }
            for (const [agent, value] of [["A", 12], ["B", 27]]) {
                const result = id("agent-execution-result-" + agent);
                const check = id("agent-confirm-" + agent);
                await check.waitFor({timeout: 80000});
                assert.match(await result.innerText(), /qwen2\.5-coder:3b/);
                await result.locator("summary").filter({hasText:"MODIFY | sample.py"}).click();
                assert.equal((await result.locator("details[open] pre").last().innerText()).trim(),
                             "value = " + value);
                await check.check();
                await id("agent-apply-" + agent).click();
                await result.getByText("Applied changes", {exact:true}).waitFor();
            }
            await nav("ast");
            for (const [workspace, value] of [["original", 1], ["agent_a", 12], ["agent_b", 27]]) {
                if (workspace !== "original") await id("ast-workspace").selectOption(workspace);
                await id("ast-tree").getByText("Assign", {exact:true}).click();
                assert.match(await id("ast-source").locator("mark").innerText(), new RegExp("value = " + value));
                const ast = await download("ast-export", workspace);
                assert.equal(ast.workspace, workspace);
                assert.equal(ast.source.trim(), "value = " + value);
            }
            await capture("ast", "ast-explorer");
            await nav("changes");
            await id("struct-run").click();
            await id("struct-status").getByText(/Comparison complete/).waitFor();
            structural = await download("struct-export", "changes");
            assert.equal(structural.project_id, project);
            assert.equal(structural.agents.agent_a.files[0].records[0].kind, "variable");
            await capture("comparison", "structural-panel");
        }
        await nav("conflicts");
        assert.ok(await id("cc-export").isDisabled());
        await id("cc-run").click();
        await id("cc-status").getByText(/Conflicts to review/).waitFor();
        const rows = id("cc-list").locator("button");
        assert.equal(await rows.count(), live ? 1 : 2);
        if (!live) {
            await id("cc-severity").selectOption("high");
            assert.equal(await rows.count(), 1);
            assert.match(await id("cc-detail").innerText(), /C11/);
            await id("cc-severity").selectOption("");
        }
        await id("cc-rule").selectOption("C08");
        await id("cc-query").fill("MISSING");
        assert.equal(await rows.count(), 0);
        await id("cc-query").fill("VaLuE");
        assert.equal(await rows.count(), 1);
        assert.equal(await id("cc-detail").locator(".cc-evidence").count(), 2);
        assert.match(await id("cc-detail").innerText(), /sample.py/);
        const report = await download("cc-export", "conflicts");
        assert.equal(report.schema, "conflictlab.conflicts.v1");
        assert.equal(report.project_id, project);
        assert.equal(report.findings.length, live ? 1 : 2);
        if (live) {
            assert.equal(report.baseline_commit, structural.baseline_commit);
            for (const agent of ["agent_a", "agent_b"]) {
                assert.equal(report.findings[0][agent].after.fingerprint,
                    structural.agents[agent].files[0].records[0].after.fingerprint);
            }
            await capture("review", "conflict-center");
        } else {
            await page.setViewportSize({width: 800, height: 960});
            assert.ok((await id("cc-list").boundingBox()).y < (await id("cc-detail").boundingBox()).y);
        }
        await nav("roadmap");
        await page.getByRole("heading", {name:"Milestone 08 - Conflict detection engine"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M08\.\d\d$/}).count(), 21);
        assert.deepEqual(errors, []);
    } catch (error) {
        console.error((await page.locator("body").innerText()).slice(-1300), errors);
        throw error;
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
