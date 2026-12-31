import { chromium } from "playwright";
import { globSync, readFileSync, statSync } from "node:fs";
import assert from "node:assert/strict";

function builtFile(pathname) {
  const file = "dist" + decodeURIComponent(pathname);
  if (statSync(file, { throwIfNoEntry: false })?.isFile()) return file;
  return file.replace(/\/$/, "") + "/index.html";
}

const browser = await chromium.launch({ channel: process.env.CHROME_CHANNEL });
try {
  const page = await browser.newPage({ reducedMotion: "reduce" });
  const base = "https://gutted.dev";
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== base) return route.abort();
    const file = builtFile(url.pathname);
    return statSync(file, { throwIfNoEntry: false })?.isFile()
      ? route.fulfill({ path: file })
      : route.fulfill({ status: 404, path: "dist/404.html" });
  });
  const errors = new Set();
  page.on("pageerror", (err) => errors.add(err.message));
  const docs = [];
  for (const file of globSync("**/index.html", { cwd: "dist" })) {
    const url =
      base + "/" + file.replaceAll("\\", "/").replace("index.html", "");
    if (url.startsWith(base + "/docs/")) docs.push(url.slice(0, -1));
    await page.goto(url);
    for (const href of await page
      .locator("a")
      .evaluateAll((nodes) => nodes.map((a) => a.href))) {
      const target = new URL(href);
      if (target.origin !== base) continue;
      const targetFile = builtFile(target.pathname);
      if (!statSync(targetFile, { throwIfNoEntry: false })?.isFile()) {
        errors.add(href);
        continue;
      }
      if (target.hash && targetFile.endsWith(".html")) {
        const html = readFileSync(targetFile, "utf8");
        if (!html.includes(`id="${decodeURIComponent(target.hash.slice(1))}"`))
          errors.add(href);
      }
    }
    for (const width of [1280, 375]) {
      await page.setViewportSize({ width, height: 850 });
      await page.evaluate(() => document.fonts.ready);
      if (
        await page.evaluate(
          () => document.documentElement.scrollWidth > innerWidth,
        )
      )
        errors.add(url + " overflow " + width);
    }
  }
  await page.goto(base + "/docs");
  const sidebar = await page
    .locator("[data-blume-nav-tree] a")
    .evaluateAll((links) => links.map((link) => link.href));
  assert.deepEqual(
    sidebar.sort(),
    docs.sort(),
    "Every doc appears once in the sidebar",
  );

  for (const [width, dimensions] of [
    [1280, [2520, 1520]],
    [375, [960, 520]],
  ]) {
    await page.setViewportSize({ width, height: 850 });
    await page.goto(base + "/");
    assert.deepEqual(
      await page.locator(".workbench img").evaluate(async (img) => {
        await img.decode();
        return [img.naturalWidth, img.naturalHeight];
      }),
      dimensions,
    );
  }
  assert.equal(await page.locator(".anatomy").count(), 0);
  await page.setViewportSize({ width: 1280, height: 850 });
  const screen = page.locator(".screen");
  const transform = () =>
    screen.locator("picture").evaluate((el) => getComputedStyle(el).transform);
  await screen.hover({ position: { x: 40, y: 40 } });
  assert.equal(await transform(), "none");
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await screen.hover({ position: { x: 80, y: 80 } });
  await page.waitForFunction(() =>
    getComputedStyle(
      document.querySelector(".screen picture"),
    ).transform.startsWith("matrix3d"),
  );
  await page.mouse.move(0, 0);
  await page.waitForFunction(
    () =>
      getComputedStyle(document.querySelector(".screen picture")).transform ===
      "none",
  );

  await page.getByRole("link", { name: "Roadmap" }).click();
  const roadmap = page.getByRole("region", { name: "Feature progress" });
  const rows = roadmap
    .getByRole("row")
    .filter({ has: page.getByRole("rowheader") });
  const results = roadmap.locator(".roadmap-count");
  const count = globSync("../docs/*/features.tsv")
    .map(
      (file) => readFileSync(file, "utf8").trimEnd().split(/\r?\n/).length - 1,
    )
    .reduce((sum, size) => sum + size, 0)
    .toLocaleString("en");
  await rows.first().waitFor();
  assert.equal(await rows.count(), 25);
  assert.equal(await results.textContent(), `1–25 of ${count} features`);
  await roadmap.getByRole("button", { name: "Next" }).click();
  assert.equal(await results.textContent(), `26–50 of ${count} features`);
  await roadmap.getByRole("button", { name: "Previous" }).click();
  assert.equal(await results.textContent(), `1–25 of ${count} features`);

  await roadmap.getByLabel("Area").selectOption({ label: "Interface" });
  await roadmap.getByLabel("Status").selectOption("done");
  for (const row of await rows.all()) {
    assert.equal(await row.getByRole("link").textContent(), "Interface");
    assert.equal(await row.locator(".roadmap-status").textContent(), "Done");
  }
  await roadmap.getByLabel("Search features").fill("INTERFACE.TABBED-PANELS");
  assert.equal(await results.textContent(), "1 feature");
  assert.match(await rows.first().textContent(), /Stack panels as tabs/);
  assert.equal(
    await roadmap
      .getByRole("region", { name: "Feature table" })
      .evaluate((region) => region.scrollWidth <= region.clientWidth),
    true,
  );
  await roadmap.getByLabel("Status").selectOption("planned");
  assert.equal(await results.textContent(), "No matching features.");
  assert.equal(await rows.count(), 0);

  await page.getByRole("button", { name: "Search", exact: true }).click();
  const search = page.getByRole("dialog");
  await search.getByRole("combobox").fill("Native workbench experiment");
  await search
    .getByRole("option", { name: /Native workbench experiment/ })
    .first()
    .waitFor();

  assert.deepEqual([...errors], []);
} finally {
  await browser.close();
}
