// Run only on the isolated fixture server from browser_runner.py.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel: "msedge", headless: true});
    const page = await browser.newPage({viewport: {width: 1440, height: 980}});
    page.setDefaultTimeout(12000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    const view = key => page.locator("#struct-" + key);
    const rows = view("list").locator("button");
    try {
        await page.goto(url + "/#projects");
        const select = page.locator('button[onclick="selectProject(1)"]');
        await select.waitFor();
        if (await select.isEnabled()) await select.click();
        await page.goto(url + "/#changes");
        await page.locator("#changes-status").getByText(/Both agent scans completed/).waitFor();
        await view("run").click();
        await view("status").getByText(/2 identical pairs/).waitFor();
        assert.match(await view("status").innerText(), /1 unchanged AST/);
        assert.equal(await rows.count(), 6);
        await view("next").click();
        assert.equal(await rows.count(), 1);
        await view("prev").click();
        await view("change").selectOption("identical");
        assert.equal(await rows.count(), 4);
        await view("agent").selectOption("agent_b");
        await view("kind").selectOption("signature");
        assert.equal(await rows.count(), 1);
        assert.match(await view("left").locator("mark").innerText(), /def total\(a\)/);
        assert.match(await view("right").locator("mark").innerText(), /def total\(a, b=1\)/);
        assert.match(await view("right-label").innerText(), /Agent B/);
        assert.ok((await view("left").boundingBox()).x < (await view("right").boundingBox()).x);
        await view("search").fill("missing");
        assert.equal(await view("preview").isVisible(), false);
        await view("agent").selectOption("agent_a");
        await view("change").selectOption("added");
        await view("kind").selectOption("function");
        await view("search").fill("FRESH");
        assert.equal(await rows.count(), 1);
        assert.match(await view("right").innerText(), /<img src=x>/);
        assert.equal(await view("right").locator("img").count(), 0);
        assert.match(await view("left").innerText(), /Absent/);
        const event = page.waitForEvent("download");
        await view("export").click();
        const report = JSON.parse(await fs.readFile(await (await event).path(), "utf8"));
        assert.equal(report.schema, "conflictlab.structural.v1");
        assert.equal(report.identical_pairs, 2);
        assert.equal(report.agents.agent_b.files[1].records.length, 2);
        assert.doesNotMatch(JSON.stringify(report), /agent_source|baseline_source|<img/);
        await page.setViewportSize({width: 800, height: 960});
        assert.ok((await view("left").boundingBox()).y < (await view("right").boundingBox()).y);
        await page.goto(url + "/#roadmap");
        await page.getByRole("heading", {name: "Milestone 07 - Structural change detection"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M07\.\d\d$/}).count(), 19);
        assert.deepEqual(errors, []);
    } catch (error) {
        console.error((await page.locator("body").innerText()).slice(-1900), errors);
        throw error;
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
