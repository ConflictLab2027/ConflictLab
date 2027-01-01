const {chromium} = require("playwright");
const fs = require("node:fs/promises");
const assert = require("node:assert/strict");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel:"msedge", headless:true});
    try {
        const page = await browser.newPage({viewport:{width:1440,height:960}});
        const errors = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.route("**/*", route => new URL(route.request().url()).origin === url ?
            route.continue() : route.abort());
        await page.goto(url+"/#analytics");
        await page.locator("#ra-family").waitFor();
        assert.match(await page.locator(".ra-stats").innerText(),/83\.3%/);
        assert.equal(await page.locator("#ra-cases tbody tr").count(),10);
        await page.selectOption("#ra-family","dependency");
        assert.match(await page.locator("#ra-selection").innerText(),/10 cases/i);
        await page.selectOption("#ra-family","independent");
        assert.match(await page.locator("#ra-bars").innerText(),/N\/A/);
        assert.equal(await page.locator("#ra-cases tbody tr").count(),0);
        assert.equal(await page.locator("#ra-attempts tbody tr").count(),6);
        await page.locator("#ra-failures").uncheck();
        assert.equal(await page.locator("#ra-attempts tbody tr").count(),8);
        const download = page.waitForEvent("download");
        await page.getByRole("link",{name:"Download evidence"}).click();
        const file = await download;
        assert.equal(file.suggestedFilename(),"conflictlab-m14.zip");
        assert.equal((await fs.readFile(await file.path())).subarray(0,2).toString(),"PK");
        const popup = page.waitForEvent("popup");
        await page.getByRole("link",{name:"Print tables"}).click();
        const print=await popup;
        await print.waitForLoadState();
        assert.equal(await print.locator("table").count(),5);
        assert.equal(await print.locator("svg").count(),3);
        const pdf = await print.pdf({preferCSSPageSize:true});
        assert.ok(pdf.length>5000);
        await page.setViewportSize({width:980,height:800});
        const main=await page.locator("#analytics").boundingBox();
        assert.ok(main.width>200 && main.x+main.width<=982);
        assert.deepEqual(errors,[]);
    } finally {
        await browser.close();
    }
}
run().catch(error => {console.error(error);process.exitCode=1;});
