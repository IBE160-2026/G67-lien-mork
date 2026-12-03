import { expect, test, type Page } from "@playwright/test";

// Sensortesten (FR-28, SM-3): det sensor gjør etter README-en, for alle fem testpar i demomodus.
// Ingen ruter byttes ut; svarene kommer fra den ekte backenden. Testen ser bare kallene
// nettleseren gjør; at backenden ikke kaller KI i demomodus, dekkes av backendtestene.

const OVERSKRIFT = "Slik treffer CV-en din annonsen";
const BANNERTEKST = "Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.";
const LOKALE_VERTER = new Set(["127.0.0.1", "localhost", "[::1]"]);

interface Testpar {
  id: string;
  fagfelt: string;
}

function testparKnapp(page: Page, fagfelt: string) {
  // Vanlig tekst (ikke regex): delstreng-treff i knappens navn.
  return page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: fagfelt });
}

/** Samler alle http(s)-kall fra nettleseren som går til en annen vert enn denne maskinen. */
function eksterneKall(page: Page): string[] {
  const eksterne: string[] = [];
  page.on("request", (forespørsel) => {
    const url = new URL(forespørsel.url());
    if ((url.protocol === "http:" || url.protocol === "https:") && !LOKALE_VERTER.has(url.hostname)) {
      eksterne.push(url.href);
    }
  });
  return eksterne;
}

test("sensortest: alle fem testpar går fra valg til resultat, og nettleseren gjør ingen eksterne kall", async ({
  page,
}) => {
  const eksterne = eksterneKall(page);

  const statusSvar = await page.request.get("/api/status");
  expect(statusSvar.ok()).toBe(true);
  expect((await statusSvar.json()).demomodus).toBe(true);

  const testparSvar = await page.request.get("/api/demo/testpar");
  expect(testparSvar.ok()).toBe(true);
  const testpar: Testpar[] = await testparSvar.json();
  expect(testpar.map((par) => par.id)).toEqual([
    "01-okonomi",
    "02-informatikk",
    "03-sykepleie",
    "04-ingenior",
    "05-laerer",
  ]);

  for (const [i, par] of testpar.entries()) {
    await test.step(par.id, async () => {
      await page.goto("/");
      await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
      if (i === 0) {
        // Det gule banneret viser sensor at appen går i demomodus.
        await expect(page.getByText(BANNERTEKST)).toBeVisible();
      }
      await testparKnapp(page, par.fagfelt).click();

      await expect(page).toHaveURL(/\/resultat$/);
      await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeVisible();
      await expect(page.getByRole("img", { name: /^Score \d{1,3} av 100$/ })).toBeVisible();
      await expect(page.getByText("av 100", { exact: true })).toBeVisible();

      const fliser = page.getByRole("list", { name: "Fordeling" }).getByRole("listitem");
      await expect(fliser).toHaveCount(3);
      for (let n = 0; n < 3; n++) {
        await expect(fliser.nth(n)).toBeVisible();
      }
      await expect(fliser.nth(0)).toContainText("Treff");
      await expect(fliser.nth(1)).toContainText("Delvis treff");
      await expect(fliser.nth(2)).toContainText("Ikke funnet");
    });
  }

  // Nettleseren gjør ingen eksterne kall: alt går til denne maskinen.
  expect(eksterne).toEqual([]);
});
