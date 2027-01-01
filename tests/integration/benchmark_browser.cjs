const {chromium} = require("playwright");
const fs = require("node:fs/promises");
const assert = require("node:assert/strict");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel:"msedge", headless:true});
    try {
        const page = await browser.newPage({viewport:{width:1280,height:940}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.route("**/*", route => new URL(route.request().url()).origin === url ?
            route.continue() : route.abort());
        await page.goto(url+"/#experiments");
        const get = name => page.locator("#bm-"+name);
        await get("case").selectOption("dependency");
        assert.equal(await get("case").locator("option").count(), 67);
        await get("mode").selectOption("paired");
        assert.equal(await get("run").isEnabled(), false);
        await get("case").selectOption("6d309fd33585");
        assert.ok(await get("run").isEnabled());
        if (process.argv[3] === "live") {
            await get("repeats").fill("1");
            await get("run").click();
            await get("save").waitFor({timeout:150000});
            const secondDownload = page.waitForEvent("download");
            await get("save").click();
            const result = JSON.parse(await fs.readFile(await (await secondDownload).path(), "utf8"));
            assert.equal(result.trials.length, 1);
            assert.equal(result.config.paired, true);
            assert.match(result.environment.model_digest, /^[a-f0-9]{64}$/);
            const pair = result.trials[0].resolution;
            assert.deepEqual(pair.map(r => r.method), ["slm_only", "ast_assisted"]);
            for (const row of pair) {
                assert.equal(row.request.seed, 42);
                assert.equal(row.executed, false);
                assert.equal(row.response.model, "qwen2.5-coder:3b");
                assert.ok(row.response.response.length > 0);
                assert.match(await get("rows").innerText(), new RegExp(row.status));
            }
            assert.deepEqual(errors, []);
            return;
        }
        await get("mode").selectOption("detect");
        await get("case").selectOption("dependency");
        await get("run").click();
        await get("save").waitFor();
        assert.equal(await get("rows").locator("tr").count(), 20);
        await get("rows").locator("button").first().click();
        assert.match(await get("details").innerText(), /prediction/);
        const download = page.waitForEvent("download");
        await get("save").click();
        const file = await download;
        const artifact = JSON.parse(await fs.readFile(await file.path(), "utf8"));
        assert.equal(file.suggestedFilename(), "m13-"+artifact.run_id+".json");
        assert.equal(artifact.trials.length, 20);
        assert.equal(artifact.freeze.human_sign_off, "pending");
        assert.ok(await page.locator("#experiment-form").isVisible());
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
}
run().catch(e => { console.error(e); process.exitCode=1; });
