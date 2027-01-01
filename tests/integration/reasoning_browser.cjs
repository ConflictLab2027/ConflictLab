// Real Edge against a disposable local lab. The model response is a controlled fixture.
const {chromium} = require("playwright");
const fs = require("node:fs/promises");
const assert = require("node:assert/strict");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel: "msedge", headless: true});
    const page = await browser.newPage({viewport: {width: 1440, height: 960}});
    page.setDefaultTimeout(18000);
    const errors = [];
    const id = key => page.locator("#" + key);
    const go = key => page.goto(url + "/#" + key);
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    async function download(button) {
        const event = page.waitForEvent("download");
        await button.click();
        return JSON.parse(await fs.readFile(await (await event).path(), "utf8"));
    }
    try {
        await go("projects");
        const pick = page.locator('button[onclick="selectProject(1)"]');
        await pick.waitFor();
        if (await pick.isEnabled()) await pick.click();
        await go("conflicts");
        await id("cc-run").click();
        await id("reason-preview").click();
        const prompt = await id("reason-prompt").innerText();
        assert.match(prompt, /test_sample\.py/);
        const request = await download(page.getByRole("button", {name: "Export request"}));
        assert.equal(request.prompt, prompt);
        assert.equal(await id("reason-export").count(), 0);
        await id("reason-run").click();
        const trace = await download(id("reason-export"));
        assert.equal(trace.status, "completed");
        assert.deepEqual(trace.request, request);
        assert.equal(trace.result.assessment.summary, "<img src=x> fixture");
        assert.equal(await page.locator(".cc-reason img").count(), 0);
        assert.match(await page.locator(".cc-advisory").innerText(), /unsupported claims/);
        await go("roadmap");
        await page.getByRole("heading", {name:"Milestone 09 - Conflict context and reasoning"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M09\.\d\d$/}).count(), 12);
        await go("conflicts");
        const history = await download(id("cc-history").locator("button"));
        assert.deepEqual(history, trace);
        await page.reload();
        await id("cc-run").waitFor();
        assert.equal(await id("cc-history").isVisible(), false);
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
