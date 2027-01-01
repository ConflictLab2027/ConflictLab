// Fixed two-line fixture and private, disposable integration repository.
const {chromium} = require("playwright");
const fs = require("node:fs/promises");
const assert = require("node:assert/strict");

async function run() {
    const url=process.argv[2];
    assert.match(url,/^http:\/\/127\.0\.0\.1:\d+$/);
    const browser=await chromium.launch({channel:"msedge",headless:true});
    const page=await browser.newPage({viewport:{width:1280,height:960}});
    page.setDefaultTimeout(90000);
    const errors=[];
    const button = name => page.getByRole("button",{name,exact:true});
    const id = name => page.locator("#mm-"+name);
    page.on("pageerror",e => errors.push(e.message));
    page.on("dialog",dialog => dialog.accept());
    await page.route("**/*",route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    try {
        await page.goto(url+"/#projects");
        const pick=page.locator('button[onclick="selectProject(1)"]');
        await pick.waitFor();
        if (await pick.isEnabled()) await pick.click();
        await page.goto(url+"/#merge");
        await page.getByText(/No integration decisions/).waitFor();
        await id("criteria").fill("pytest test_sample.py::test_pair");
        await button("Preview combination").click();
        await page.getByText("Static checks passed",{exact:true}).waitFor();
        assert.match(await id("preview-area").innerText(),/\+y=3/);
        await button("Reject changes").click();
        await page.getByText(/Rejection recorded/).first().waitFor();
        await button("Preview combination").click();
        await button("Validate and merge").click();
        await button("Export merged ZIP").waitFor();
        await page.reload();
        await button("Export merged ZIP").waitFor();
        const download=page.waitForEvent("download");
        await button("Export merged ZIP").click();
        const file=await download;
        assert.match(file.suggestedFilename(),/integration-[a-f0-9]+\.zip/);
        const bytes=await fs.readFile(await file.path());
        assert.equal(bytes.subarray(0,2).toString(),"PK");
        await page.setViewportSize({width:800,height:960});
        await button("Roll back integration").click();
        await page.getByText(/Snapshot restored/).waitFor();
        const history=await id("history").innerText();
        assert.match(history,/rollback[\s\S]*accepted[\s\S]*rejected[\s\S]*snapshot/);
        assert.equal(await button("Export merged ZIP").count(),0);
        await page.goto(url+"/#roadmap");
        await page.getByRole("heading",{name:"Milestone 12 - Merge and rollback system"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M12\.\d\d$/}).count(),12);
        assert.deepEqual(errors,[]);
    } finally {
        await browser.close();
    }
}
run().catch(error => {console.error(error);process.exitCode=1;});
