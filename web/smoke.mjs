import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({ channel: "chrome", headless: true });
try {
  for (const width of [1340, 390]) {
    const p = await browser.newPage({ viewport: { width, height: 860 } });
    p.setDefaultTimeout(12000);
    const errors = [];
    p.on("pageerror", (e) => errors.push(e.message));
    await p.goto(process.env.PATCHPILOT_URL || "http://127.0.0.1:8017");
    await p.locator(".hot").first().waitFor();
    assert.equal(await p.locator(".hit").count(), 2);
    assert(
      await p.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
    await p.locator(".hit").nth(1).click();
    await p.locator(".hot").first().waitFor();
    await p.getByText("useful", { exact: true }).click();
    await p.getByText("Review saved", { exact: false }).waitFor();
    await p.getByText("Reveal expected files").click();
    assert.equal(
      await p.locator(".answer p").first().innerText(),
      "duration.py",
    );
    await p.getByLabel("Issue report").fill("zxyunknown");
    await p.getByText("Find files").click();
    await p.getByText("No matching files", { exact: false }).waitFor();
    const selector = p.getByLabel("Snapshot");
    if ((await selector.locator("option").count()) > 1) {
      await selector.selectOption("1");
      await p.locator(".hot").first().waitFor();
      await p.getByText("Reveal historical fix").click();
      await p.locator(".answer p").first().waitFor();
      await p.getByText("View historical diff").click();
      assert((await p.locator("pre").innerText()).includes("diff --git"));
      await selector.selectOption("0");
      await p.locator(".hot").first().waitFor();
    }
    assert.deepEqual(errors, []);
    console.log("Passed", width);
    await p.close();
  }
} finally {
  await browser.close();
}
