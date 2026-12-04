import { expect, test, type Page } from "@playwright/test";

// Story 4.8: demokontoen med historikk (FR-27, AD-14). Playwright kjører appen i demomodus,
// så demokontoen fra README finnes: én analyse per testpar og en andre runde av ett par, slik
// at minst ett gap går igjen.

const DEMO_EPOST = "demo@seksti-sju.local";
const DEMO_PASSORD = "demo1234";

const rader = (page: Page) => page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem");
const gapliste = (page: Page) => page.getByRole("list", { name: "Gap som går igjen" }).getByRole("listitem");

async function loggInnSomDemo(page: Page) {
  await page.goto("/logg-inn");
  await page.getByLabel("E-post").fill(DEMO_EPOST);
  await page.getByLabel("Passord").fill(DEMO_PASSORD);
  const svar = page.waitForResponse((r) => r.url().endsWith("/api/konto/logg-inn"));
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
  expect((await svar).status()).toBe(200);
}

async function apneHistorikk(page: Page) {
  await page.goto("/historikk");
  await expect(page.getByRole("heading", { level: 1, name: "Historikk" })).toBeVisible();
}

test("demokontoen viser én analyse per testpar, andre runde og et gap som går igjen", async ({ page }) => {
  const testpar = (await (await page.request.get("/api/demo/testpar")).json()) as unknown[];
  expect(testpar.length).toBeGreaterThanOrEqual(5);
  await loggInnSomDemo(page);
  await apneHistorikk(page);
  await expect(rader(page).first()).toBeVisible();
  expect(await rader(page).count()).toBeGreaterThanOrEqual(testpar.length + 1);
  await expect(rader(page).filter({ hasText: /\(runde 2\)/ }).first()).toBeVisible();
  await expect(gapliste(page).first()).toBeVisible();
  await expect(gapliste(page).first()).toHaveText(/: Ikke funnet i \d+ av \d+ analyser$/);
});

// Skjermbilder til manuell kontroll (lagres under test-results/, committes ikke).
for (const bredde of [390, 1280]) {
  for (const tema of ["light", "dark"] as const) {
    test(`skjermbilde av Historikk for demokontoen, ${bredde} px, ${tema}`, async ({ page }, testInfo) => {
      await page.setViewportSize({ width: bredde, height: 900 });
      await page.emulateMedia({ colorScheme: tema });
      await loggInnSomDemo(page);
      await apneHistorikk(page);
      await expect(gapliste(page).first()).toBeVisible();
      // Ingen horisontal rulling (NFR-9).
      expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
      await page.screenshot({ path: testInfo.outputPath(`historikk-demokonto-${bredde}-${tema}.png`), fullPage: true });
    });
  }
}
