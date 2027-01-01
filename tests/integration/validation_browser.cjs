// Fixed private Git/SQLite fixture. The Docker variant uses an exact file allowlist.
const docker = process.argv[3] === "docker";
const {chromium} = require("playwright");
const fs = require("node:fs/promises");
const assert = require("node:assert/strict");

async function run() {
    const url = process.argv[2];
    assert.match(url, /^http:\/\/127\.0\.0\.1:\d+$/);
    const browser = await chromium.launch({channel:"msedge", headless:true});
    const page = await browser.newPage({viewport:{width:1400,height:900}});
    page.setDefaultTimeout(25000);
    const errors = [];
    const id = name => page.locator("#" + name);
    const button = name => page.getByRole("button", {name, exact:true});
    const go = name => page.goto(url + "/#" + name);
    page.on("pageerror", error => errors.push(error.message));
    await page.route("**/*", route => new URL(route.request().url()).origin === url ?
        route.continue() : route.abort());
    try {
        await go("projects");
        const pick = page.locator('button[onclick="selectProject(1)"]');
        await pick.waitFor();
        if (await pick.isEnabled()) await pick.click();
        await go("validation");
        await id("vc-choice").waitFor();
        assert.ok(await id("vc-check").isDisabled());
        await go("resolution");
        await button("Prepare preview").click();
        await page.getByText("Manual resolution", {exact:true}).click();
        await id("rs-code-S1").fill("value = 27\n");
        await id("rs-reason").fill("Check literal assignment");
        await button("Stage manual candidate").click();
        await button("Approve for validation").click();
        await button("Open Validation Center").waitFor();
        const review = page.waitForEvent("download");
        await button("Export review").click();
        const file = await (await review).path();
        await button("Open Validation Center").click();
        await id("vc-criteria").fill("sample.py::value == 27\npytest test_sample.py::test_value");
        await button("Run static checks").click();
        await page.getByText("Validation blocked",{exact:true}).waitFor();
        assert.match(await id("vc-result").innerText(), /Merge blocked/);
        if (docker) {
            await button("Run isolated tests").click();
            await page.getByText("Required checks passed",{exact:true}).waitFor();
            assert.match(await id("vc-result").innerText(), /Eligible for review/);
        } else assert.ok(await id("vc-run").isHidden());
        const download = page.waitForEvent("download");
        await button("Export validation report").click();
        const data = JSON.parse(await fs.readFile(await (await download).path(), "utf8"));
        assert.equal(data.status, docker ? "passed" : "blocked");
        assert.equal(data.merge_eligible,docker);
        assert.equal(data.checks[1].states.agent_a, docker ? "failed" : "not run");
        assert.equal(data.versions.candidate.test_count,1);
        if (!docker) {
            const criteria = await id("vc-criteria").inputValue();
            await button("Open Merge Manager").click();
            await page.getByText("Reviewed candidate",{exact:true}).waitFor();
            await page.getByText(/Preview only. Live Git writes are disabled/).waitFor();
            assert.equal(await id("mm-criteria").inputValue(), criteria);
            assert.ok(!await id("mm-criteria").isEditable());
            await button("Preview combination").click();
            await page.getByText("Static checks passed",{exact:true}).waitFor();
            assert.match(await id("mm-preview-area").innerText(), /value = 27/);
            assert.equal(await button("Validate and merge").count(), 0);
            assert.equal(await button("Reject changes").count(), 0);
            await go("validation");
            await id("vc-choice").waitFor();
        }
        await page.reload();
        await id("vc-choice").waitFor();
        assert.ok(await id("vc-check").isDisabled());
        await id("vc-file").setInputFiles(file);
        await id("vc-patch").waitFor();
        await page.setViewportSize({width:800,height:960});
        await id("vc-criteria").fill('sample.py::value == "<img src=x>"');
        await button("Run static checks").click();
        await page.getByText("Validation failed",{exact:true}).waitFor();
        assert.equal(await id("vc-result").locator("img").count(),0);
        assert.match(await id("vc-result").innerText(), /mismatch/);
        await button("Use feedback in Resolution Studio").click();
        await id("rs-feedback").waitFor();
        assert.match(await id("rs-feedback").inputValue(), /mismatch/);
        await button("Prepare preview").click();
        await id("rs-plan").getByText(/reported_test_failure/).waitFor({state:"attached"});
        await go("roadmap");
        await page.getByRole("heading",{name:"Milestone 11 - Automated validation engine"}).waitFor();
        assert.equal(await page.locator("td").filter({hasText:/^M11\.\d\d$/}).count(),18);
        const milestone = page.locator("section").filter({has:page.getByRole("heading",
            {name:"Milestone 11 - Automated validation engine"})});
        assert.match(await milestone.innerText(), /18\/18 tasks implemented.*73%/);
        assert.match(await milestone.innerText(), /controlled experiment/);
        assert.equal(await milestone.locator("select").count(),18);
        assert.ok(await milestone.locator("select").evaluateAll(items => items.every(i => i.value === "implemented")));
        assert.deepEqual(errors, []);
    } finally {
        await browser.close();
    }
}
run().catch(error => { console.error(error); process.exitCode=1; });
