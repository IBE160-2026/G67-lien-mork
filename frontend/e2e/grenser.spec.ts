import { expect, test, type Page } from "@playwright/test";

// Story 2.5: grensen på 20 kall i timen (NFR-12) på Analyse i normal modus. Playwright
// kjører appen i demomodus, så `/api/status` rutes til normal modus, og `/api/analyse`
// rutes til 429 `GRENSE_TIME`.

const GRENSE = "Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen.";

const annonseFelt = (page: Page) => page.getByRole("textbox", { name: "Stillingsannonse" });
const cvFelt = (page: Page) => page.getByRole("textbox", { name: "CV", exact: true });
const analyserKnapp = (page: Page) => page.getByRole("button", { name: "Analyser" });

async function apneMedGrense(page: Page) {
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
  const teller = { kall: 0 };
  await page.route("**/api/analyse", (rute) => {
    teller.kall += 1;
    return rute.fulfill({
      status: 429,
      json: { feil: [{ kode: "GRENSE_TIME", felt: null, detaljer: null }] },
    });
  });
  await page.goto("/");
  await expect(annonseFelt(page)).toBeVisible();
  await annonseFelt(page).fill("Vi søker en trainee i økonomi. Du kan Excel og liker tall.");
  await cvFelt(page).fill("Ingrid Solberg\nStudent i økonomi og administrasjon.");
  return teller;
}

test("GRENSE_TIME: meldingen over knappen, «Analyser» avslått med forklaring og ingen nye kall", async ({ page }) => {
  const teller = await apneMedGrense(page);
  await analyserKnapp(page).click();

  const melding = page.locator("#analyse-grense");
  await expect(melding).toContainText(GRENSE);
  await expect(melding).toHaveAttribute("role", "alert");
  await expect(analyserKnapp(page)).toBeDisabled();
  await expect(analyserKnapp(page)).toHaveAttribute("aria-describedby", "analyse-grense");
  await expect(analyserKnapp(page)).toHaveAccessibleDescription(GRENSE);
  // Fokus går til meldingen, ikke til <body>, når knappen blir avslått.
  await expect(melding.locator("..")).toBeFocused();
  // Ikke som feilkortet med «Prøv igjen».
  await expect(page.getByRole("button", { name: "Prøv igjen" })).toHaveCount(0);
  await expect(page.locator("#analyse-tilstand")).toHaveCount(0);

  // Meldingen står over knappen.
  const meldingBunn = (await melding.boundingBox())!;
  const knappTopp = (await analyserKnapp(page).boundingBox())!.y;
  expect(meldingBunn.y + meldingBunn.height).toBeLessThanOrEqual(knappTopp);

  // Ingen forespørsel mens knappen er avslått, heller ikke med tvungent klikk eller Enter.
  await analyserKnapp(page).click({ force: true });
  await analyserKnapp(page).dispatchEvent("click");
  await page.locator("form").evaluate((f: HTMLFormElement) => f.requestSubmit());
  await expect(analyserKnapp(page)).toBeDisabled();
  expect(teller.kall).toBe(1);

  // Tekstene beholdes.
  await expect(annonseFelt(page)).toHaveValue("Vi søker en trainee i økonomi. Du kan Excel og liker tall.");
  await expect(cvFelt(page)).toHaveValue("Ingrid Solberg\nStudent i økonomi og administrasjon.");
});

test("GRENSE_TIME: å endre et felt slår «Analyser» på igjen", async ({ page }) => {
  const teller = await apneMedGrense(page);
  await analyserKnapp(page).click();
  await expect(analyserKnapp(page)).toBeDisabled();

  await cvFelt(page).press("End");
  await cvFelt(page).pressSequentially(" Ny linje.");
  await expect(page.locator("#analyse-grense")).toHaveCount(0);
  await expect(analyserKnapp(page)).toBeEnabled();
  await expect(analyserKnapp(page)).not.toHaveAttribute("aria-describedby", "analyse-grense");

  await analyserKnapp(page).click();
  await expect(page.locator("#analyse-grense")).toContainText(GRENSE);
  expect(teller.kall).toBe(2);
});

test("GRENSE_TIME på «Endre CV og analyser på nytt»: samme melding, avslått knapp og ingen nye kall", async ({
  page,
}) => {
  // En ekte demoanalyse først, så Resultat og «Endre» har innhold.
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Økonomi/ }).click();
  await expect(page).toHaveURL(/\/resultat$/);

  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
  const teller = { kall: 0 };
  await page.route("**/api/analyse", (rute) => {
    teller.kall += 1;
    return rute.fulfill({
      status: 429,
      json: { feil: [{ kode: "GRENSE_TIME", felt: null, detaljer: null }] },
    });
  });
  await page.getByRole("link", { name: "Endre CV og analyser på nytt" }).click();
  await expect(page).toHaveURL(/\/\?endre=1$/);

  await cvFelt(page).press("End");
  await cvFelt(page).pressSequentially(" Ny linje.");
  await analyserKnapp(page).click();

  const melding = page.locator("#endre-grense");
  await expect(melding).toContainText(GRENSE);
  await expect(melding.locator("..")).toBeFocused();
  await expect(analyserKnapp(page)).toBeDisabled();
  await expect(analyserKnapp(page)).toHaveAttribute("aria-describedby", "endre-grense");
  await expect(page.getByRole("button", { name: "Prøv igjen" })).toHaveCount(0);

  await analyserKnapp(page).click({ force: true });
  await page.locator("form").evaluate((f: HTMLFormElement) => f.requestSubmit());
  await expect(analyserKnapp(page)).toBeDisabled();
  expect(teller.kall).toBe(1);
  await expect(page).toHaveURL(/\/\?endre=1$/);
});
