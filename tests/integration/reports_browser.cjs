const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs/promises");
async function test(){
    const base=process.argv[2];
    assert.match(base,/^http:\/\/127\.0\.0\.1:\d+$/);
    const browser=await chromium.launch({channel:"msedge",headless:true});
    try{
        const page=await browser.newPage({viewport:{width:1330,height:930}});
        const errors=[];
        page.on("pageerror",error=>errors.push(error.message));
        await page.route("**/*",route=>new URL(route.request().url()).origin===base?route.continue():route.abort());
        await page.goto(base+"/#roadmap");
        await page.getByText("Milestone 16 - Documentation and final submission").waitFor();
        assert.match(await page.locator(".roadmap-stats").innerText(), /288 \/ 288/);
        assert.equal(await page.locator(".roadmap-select").count(),276);
        await page.goto(base+"/#reports");
        await page.selectOption("#report-source","project/1");
        await page.click("#report-submit");
        await page.locator("#report-save").waitFor();
        assert.match(await page.locator("#report-status").innerText(),/clear/);
        const download=page.waitForEvent("download");
        await page.click("#report-save");
        const file=await download;
        const item=JSON.parse(await fs.readFile(await file.path(),"utf8"));
        assert.equal(item.report.project_id,1);
        assert.match(item.snapshot,/^[a-f0-9]{64}$/);
        await page.goto(base+"/?demo=1#reports");
        assert.equal(await page.locator(".nav-item").count(),2);
        await page.click("#report-submit");
        await page.locator("#report-save").waitFor();
        assert.match(await page.locator("#report-result").innerText(),/C09/);
        await page.selectOption("#report-source","independent");
        assert.ok(await page.locator("#report-save").isHidden());
        await page.click("#report-submit");
        await page.locator("#report-save").waitFor();
        assert.match(await page.locator("#report-status").innerText(),/clear/);
        await page.locator(".nav-item[data-page=analytics]").click();
        await page.locator("#ra-family").waitFor();
        assert.deepEqual(errors,[]);
    }finally{await browser.close();}
}
test().catch(e=>{console.error(e);process.exitCode=1});
