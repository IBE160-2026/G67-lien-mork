import { expect, test, type Page } from "@playwright/test";

const TITTEL = "Slik regnes scoren";
const RESULTAT_OVERSKRIFT = "Slik treffer CV-en din annonsen";
const FORMEL =
  "Score = (Treff + 0,5 × Delvis treff) ÷ antall nøkkelord × 100, rundet til nærmeste hele tall (halvveis rundes opp)";

const hovednavigasjon = (page: Page) => page.getByRole("navigation", { name: "Hovednavigasjon" });
const innhold = (page: Page) => page.locator("main#innhold");

async function sjekkInnhold(page: Page) {
  const h1 = page.getByRole("heading", { level: 1 });
  await expect(h1).toHaveCount(1);
  await expect(h1).toHaveText(TITTEL);

  for (const navn of ["✓ Treff", "◐ Delvis treff", "✕ Ikke funnet"]) {
    await expect(innhold(page).getByText(navn, { exact: true }).first()).toBeVisible();
  }
  await expect(page.getByTestId("formel")).toHaveText(FORMEL);
  await expect(page.getByTestId("regneeksempel")).toHaveText(
    "12 nøkkelord, 7 Treff og 1 Delvis treff: (7 + 0,5) ÷ 12 × 100 = 62,5, som blir 63.",
  );
  const ats = page.getByTestId("ats-forklaring");
  await expect(ats).toContainText("ATS-er (rekrutteringssystemer som sorterer søknader)");
  await expect(ats).toContainText("ikke offentlige");
  await expect(innhold(page).getByText("Laget av språkmodellen (KI)", { exact: true })).toHaveCount(1);
  await expect(innhold(page).getByText("Regnet ut av vanlig kode", { exact: true })).toHaveCount(2);
  expect(await innhold(page).textContent()).not.toContain("!");
}

test("lenken står i toppfeltet ved 1280 px, og siden viser formel, eksempel og ATS-forklaring", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const lenke = hovednavigasjon(page).getByRole("link", { name: TITTEL, exact: true });
  await expect(lenke).toBeVisible();
  await expect(lenke).not.toHaveAttribute("aria-current");

  await lenke.click();
  await expect(page).toHaveURL(/\/slik-regnes-scoren$/);
  await expect(page.getByRole("heading", { level: 1, name: TITTEL })).toBeFocused();
  await expect(lenke).toHaveAttribute("aria-current", "page");
  await expect(page.locator("header").getByText("Scoren", { exact: true })).toBeVisible();
  await expect(hovednavigasjon(page).getByRole("link", { name: "Analyse", exact: true })).not.toHaveAttribute(
    "aria-current",
  );
  await sjekkInnhold(page);
});

test.describe("390 px", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("lenken står først i menyen, og siden har ingen sideveis rulling", async ({ page }) => {
    await page.goto("/");
    await expect(
      page.locator("header").getByRole("link", { name: TITTEL, exact: true }).first(),
    ).toBeHidden();

    const meny = page.getByRole("button", { name: "Meny" });
    await meny.click();
    const panel = page.locator(`#${await meny.getAttribute("aria-controls")}`);
    const lenke = panel.getByRole("link", { name: TITTEL, exact: true });
    await expect(lenke).toBeVisible();
    // Lenken ligger over «Utseende».
    const lenkeBoks = await lenke.boundingBox();
    const utseendeBoks = await panel.getByRole("group", { name: "Utseende" }).boundingBox();
    expect(lenkeBoks).not.toBeNull();
    expect(utseendeBoks).not.toBeNull();
    expect(lenkeBoks!.y + lenkeBoks!.height).toBeLessThanOrEqual(utseendeBoks!.y);
    expect(lenkeBoks!.height).toBeGreaterThanOrEqual(44);

    await lenke.click();
    await expect(page).toHaveURL(/\/slik-regnes-scoren$/);
    await expect(panel).toBeHidden();
    await expect(page.getByRole("heading", { level: 1, name: TITTEL })).toBeFocused();
    await sjekkInnhold(page);

    await meny.click();
    await expect(lenke).toHaveAttribute("aria-current", "page");
    // Allerede på siden: panelet lukkes, og fokus går tilbake til «Meny».
    await lenke.click();
    await expect(panel).toBeHidden();
    await expect(meny).toBeFocused();

    await page.setViewportSize({ width: 375, height: 812 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  });
});

test("fra et resultat: åpne siden og gå tilbake, så står resultatet uendret", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const svar = page.waitForResponse("**/api/analyse");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Økonomi/ }).click();
  const resultat = (await (await svar).json()) as { score: number; stillingstittel: string };
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT_OVERSKRIFT })).toBeVisible();
  const ring = page.getByRole("img", { name: `Score ${resultat.score} av 100` });
  await expect(ring).toBeVisible();

  // Markør på window: forsvinner den, er siden lastet inn på nytt.
  await page.evaluate(() => ((window as unknown as { merke: string }).merke = "samme-side"));
  let analyseKall = 0;
  page.on("request", (foresporsel) => {
    if (foresporsel.method() === "POST" && new URL(foresporsel.url()).pathname === "/api/analyse") {
      analyseKall += 1;
    }
  });

  // Tekstlenken under handlingsknappene på Resultat, så nettleserens «tilbake».
  await innhold(page).getByRole("link", { name: TITTEL, exact: true }).click();
  await expect(page).toHaveURL(/\/slik-regnes-scoren$/);
  await expect(page.getByRole("heading", { level: 1, name: TITTEL })).toBeFocused();
  await page.goBack();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT_OVERSKRIFT })).toBeVisible();
  await expect(ring).toBeVisible();
  await expect(page.getByText(resultat.stillingstittel)).toBeVisible();

  // Samme vei via lenken i toppfeltet.
  await hovednavigasjon(page).getByRole("link", { name: TITTEL, exact: true }).click();
  await expect(page).toHaveURL(/\/slik-regnes-scoren$/);
  await page.goBack();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(ring).toBeVisible();

  expect(await page.evaluate(() => (window as unknown as { merke?: string }).merke)).toBe("samme-side");
  expect(analyseKall).toBe(0);
});
