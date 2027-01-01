// Run only through the private, disposable lab test server.
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel: "msedge", headless: true});
    const page = await browser.newPage({viewport: {width: 1440, height: 940}});
    const errors = [];
    page.setDefaultTimeout(10000);
    page.on("pageerror", err => errors.push(err.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    const view = id => page.locator("#ast-" + id);
    async function download(id) {
        const event = page.waitForEvent("download");
        await view(id).click();
        return JSON.parse(await fs.readFile(await (await event).path(), "utf8"));
    }
    try {
        await page.goto(url + "/#projects");
        const select = page.locator('button[onclick="selectProject(1)"]');
        await select.waitFor();
        if (await select.isEnabled()) await select.click();
        await page.goto(url + "/#ast");
        await view("tree").getByText("ClassDef Example").click();
        await view("tree").getByText("FunctionDef run").click();
        assert.match(await view("detail").innerText(), /def run\(self\)/);
        assert.match(await view("source").locator("mark").innerText(), /return 42/);
        const index = await download("index-export");
        const file = await download("export");
        assert.equal(file.schema, "conflictlab.ast.v1");
        assert.equal(file.workspace, "original");
        assert.equal(file.fingerprint, index.files[0].fingerprint);
        assert.equal(file.nodes[file.symbols[1].node].kind, "FunctionDef");
        await view("workspace").selectOption("agent_a");
        await view("tree").getByText("ClassDef Revised").waitFor();
        await view("symbol").selectOption({index: 2});
        assert.match(await view("detail").innerText(), /async def fetch/);
        assert.match(await view("source").innerText(), /<img/);
        assert.equal(await view("source").locator("img").count(), 0);
        assert.equal((await download("export")).workspace, "agent_a");
        await view("file").selectOption("second.py");
        await view("tree").getByText("FunctionDef another").waitFor();
        await view("workspace").selectOption("agent_b");
        await view("message").getByText(/Syntax error on line 1/).waitFor();
        assert.equal(await view("tree").locator("button").count(), 0);
        assert.equal((await download("export")).status, "invalid");
        await view("workspace").selectOption("original");
        await view("tree").getByText("ClassDef Example").waitFor();
        await page.setViewportSize({width: 800, height: 940});
        const panels = await page.locator(".ast-panel").all();
        assert.ok((await panels[1].boundingBox()).y > (await panels[0].boundingBox()).y);
        await page.goto(url + "/#roadmap");
        await page.getByRole("heading", {name: "Milestone 06 - Python AST analysis", exact: true}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M06\.\d\d$/}).count(), 20);
        assert.deepEqual(errors, []);
    } catch (error) {
        console.error((await page.locator("body").innerText()).slice(-1000), errors);
        throw error;
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode = 1; });
