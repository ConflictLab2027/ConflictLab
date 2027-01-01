// Controlled responses via the private server in the isolated test harness.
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
    const id = name => page.locator("#rs-" + name);
    const button = name => page.getByRole("button", {name, exact:true});
    const go = name => page.goto(url + "/#" + name);
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    try {
        await go("projects");
        const pick = page.locator('button[onclick="selectProject(1)"]');
        await pick.waitFor();
        if (await pick.isEnabled()) await pick.click();
        await go("resolution");
        await id("feedback").fill("test_value expected 27");
        await id("preview").click();
        await button("Request two alternatives").click();
        await id("candidate").selectOption("1");
        assert.match(await id("output").innerText(), /value = 27/);
        await button("Reject candidate").click();
        await page.getByText(/Review rejected/).waitFor();
        await id("candidate").selectOption("0");
        await button("Edit manually").click();
        await id("code-S1").fill("value = 19");
        await id("reason").fill("Review <img src=x>");
        await button("Stage manual candidate").click();
        await id("output").getByText("Review <img src=x>").waitFor();
        assert.equal(await id("output").locator("img").count(), 0);
        await button("Approve for validation").click();
        await page.getByText(/Review approved/).waitFor();
        const download = page.waitForEvent("download");
        await id("export").click();
        const data = JSON.parse(await fs.readFile(await (await download).path(), "utf8"));
        assert.equal(data.candidates.length, 3);
        assert.equal(data.attempts.length, 2);
        assert.deepEqual(data.decisions.map(d => d.decision), ["rejected", "approved"]);
        assert.ok(data.decisions.every(d => !d.merged));
        assert.match(data.plan.prompt, /test_value expected 27/);
        await page.setViewportSize({width:800,height:960});
        const columns = id("output").locator(".rs-pair > div");
        assert.ok((await columns.nth(1).boundingBox()).y > (await columns.nth(0).boundingBox()).y);
        await go("roadmap");
        await page.getByRole("heading", {name:"Milestone 10 - SLM-assisted conflict resolution"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M10\.\d\d$/}).count(), 20);
        await go("resolution");
        await button("Export batch").waitFor();
        await page.reload();
        await id("preview").waitFor();
        assert.equal(await id("history").isVisible(), false);
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
