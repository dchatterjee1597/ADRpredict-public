// Optional browser checks. Install Playwright and Chromium, then run node tests/deck.cjs.
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const capture = process.argv.includes("--capture");
(async () => {
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
  });
  try {
    const page = await browser.newPage();
    const errors = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("request", (r) => {
      if (r.url().startsWith("http")) errors.push(r.url());
    });
    page.setDefaultTimeout(4000);
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(pathToFileURL(process.argv.includes("--bundle") ? "build/ADRpredict.html" : "showcase/index.html").href);
    assert.deepEqual(errors, []);
    if (capture) fs.mkdirSync("build/screens", { recursive: true });
    for (const [width, height] of [
      [1366, 768],
      [820, 900],
      [390, 844],
      [320, 700],
    ]) {
      await page.setViewportSize({ width, height });
      for (let i = 0; i < 8; i++) {
        await page.locator("section.active").waitFor();
        const id = await page.locator("section.active").getAttribute("id");
        const [w, h] = await page.evaluate(() => [
          document.documentElement.scrollWidth,
          document.documentElement.scrollHeight,
        ]);
        console.log(width, id, w, h);
        if (width === 1366) assert.ok(h <= height + 1, id + " vertical overflow");
        if (capture && width !== 320)
          await page.screenshot({
            path: "build/screens/" + width + "-" + i + ".png",
            fullPage: true,
          });
        assert.ok(w <= width + 1, id + " overflow");
        await page.click("#next");
        await page.waitForFunction(
          (old) => document.querySelector(".active").id !== old,
          id,
        );
      }
    }
    await page.click("#quiz button:last-child");
    assert.match(await page.innerText("#answer"), /Yes/);
    await page.click("#next");
    await page.click("#funnel button:first-child");
    assert.match(await page.innerText("#join"), /309,849/);
    await page.keyboard.press("ArrowRight");
    await page.click("#grid button[data-i='1']");
    assert.match(await page.innerText("#feature"), /no record/);
    await page.click("#next");
    await page.click("#comparison button[data-i='1']");
    assert.match(await page.innerText("#explain"), /ties/);
    await page.selectOption("#jump", "outcomes");
    await page.selectOption("#model", "LinearSVC");
    await page.selectOption("#sort", "ap");
    await page.selectOption("#curve", "roc");
    await page.click("#rank button:first-child");
    assert.match(await page.innerText("#plot"), /ROC-AUC/);
    await page.click("#next");
    await page.selectOption("#design", "random");
    await page.selectOption("#fit", "LinearSVC");
    await page.selectOption("#metric", "gain");
    assert.match(await page.innerText("#robust"), /26 of 179/);
    await page.click("#next");
    for (const value of await page
      .locator("#example option")
      .allTextContents()) {
      await page.selectOption("#example", value);
      assert.ok(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth + 1,
        ),
      );
    }
    await page.click("#mode");
    assert.equal(await page.locator("section:visible").count(), 8);
    await page.click("#mode");
    assert.equal(await page.locator("section:visible").count(), 1);
    assert.deepEqual(errors, []);
    if (capture) {
      await page.reload();
      await page.pdf({
        path: "build/screens/deck.pdf",
        preferCSSPageSize: true,
        printBackground: true,
      });
    }
  } finally {
    await browser.close();
  }
})().catch((err) => {
  console.error(err);
  process.exitCode = 1;
});
