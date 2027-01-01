// Requires an isolated test server started by test_agent_browser.py.
const { chromium } = require("playwright");
const assert = require("node:assert/strict");

async function run() {
    const live = process.argv[3] === "live";
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel: "msedge", headless: true});
    const page = await browser.newPage({viewport:{width:1440,height:940}});
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    try {
        await page.goto(url + "/#projects");
        const select = page.locator('button[onclick="selectProject(1)"]');
        await select.waitFor();
        if (await select.isEnabled()) await select.click();
        await page.goto(url + "/#agents");
        await page.locator("#agent-scenario summary").click();
        const selectCase = page.locator("#fixture-case");
        const fingerprint = page.locator("#fixture-fingerprint");
        const runCase = page.locator("#fixture-run");
        for (const key of ["separate-files", "separate-lines", "same-line", "delete-modify", "multi-file"]) {
            await selectCase.selectOption(key);
            assert.equal(await fingerprint.count(), 0);
            await runCase.click();
            await fingerprint.waitFor();
            assert.match(await fingerprint.innerText(), /^[0-9a-f]{64}$/);
            assert.equal(await page.locator(".fixture-columns section").count(), 3);
            if (key === "delete-modify") {
                assert.match(await page.locator(".fixture-columns").innerText(), /Deleted/);
            }
        }
        const first = await fingerprint.innerText();
        const downloadPromise = page.waitForEvent("download");
        await page.locator("#fixture-export").click();
        const download = await downloadPromise;
        const exported = JSON.parse(await require("node:fs/promises").readFile(await download.path(), "utf8"));
        assert.equal(exported.report_sha256, first);
        assert.equal(exported.mode, "fixture");
        assert.equal(exported.inference_used, false);
        assert.equal(exported.agents.agent_b.edits.length, 2);
        await runCase.click();
        await page.locator("#fixture-export").waitFor({state:"visible"});
        assert.equal(await fingerprint.innerText(), first);
        await page.locator("#agent-scenario summary").click();
        if (live) {
            for (const agent of ["A", "B"]) {
                const value = agent === "A" ? 12 : 27;
                await page.locator("#agent-instruction-" + agent).fill(
                    "Modify only sample.py. Replace its single assignment with value = " +
                    value + ". Return exactly one modify edit with that line and no other code.");
                await page.locator("#agent-start-" + agent).click();
            }
        }
        for (const agent of ["A","B"]) {
            const root = page.locator("#agent-execution-result-" + agent);
            const check = page.locator("#agent-confirm-" + agent);
            await check.waitFor({timeout:live ? 80000 : 15000});
            assert.match(await root.innerText(), live ? /qwen2\.5-coder:3b/ : /Fixture data/);
            const button = page.locator("#agent-apply-" + agent);
            assert.equal(await button.isDisabled(), true);
            await root.locator("summary").filter({hasText:"MODIFY | sample.py"}).click();
            assert.equal((await root.locator("details[open] pre").last().innerText()).trim(),
                         live ? (agent === "A" ? "value = 12" : "value = 27") : "value = 7");
            await check.check();
            await button.click();
            await root.getByText("Applied changes", {exact:true}).waitFor();
            assert.equal(await page.locator("#agent-applied-" + agent).innerText(), live ? "1" : "2");
            assert.equal(await button.count(), 0);
        }
        await page.reload();
        for (const agent of ["A","B"]) {
            await page.locator("#agent-execution-result-" + agent)
                .getByText("Applied changes", {exact:true}).waitFor();
            assert.equal(await page.locator("#agent-applied-" + agent).innerText(), live ? "1" : "2");
            assert.equal(await page.locator("#agent-apply-" + agent).count(), 0);
        }
        await page.goto(url + "/#roadmap");
        await page.getByText("M05.20", {exact:true}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M05\.\d\d$/}).count(), 20);
        assert.equal(await page.locator("tr").filter({hasText:/M05[.]\d\d/})
            .locator("option:checked").filter({hasText:/Implemented|Verified/}).count(), 20);
        assert.deepEqual(errors, []);
        console.log(live ? "Edge live inference and application passed" : "Edge: fixture review, confirmation, application, reload and replay protection passed");
    } catch (error) {
        console.error((await page.locator("body").innerText()).slice(-1700), errors);
        throw error;
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
