import { expect, test, type Page } from "@playwright/test";

// Story 4.6: se og slette lagrede data (FR-22, FR-23) i demomodus. Skjermbilder ved 390 og
// 1280 px, lys og mørk, havner i test-results/ (ikke i Git).

const PASSORD = "hemmelig-passord-42";
const RESULTAT = "Slik treffer CV-en din annonsen";
const TOM_ANALYSER = "Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»";
const TOM_CVER = "Ingen lagrede CV-er ennå. Gjør en analyse og trykk «Lagre»";
const BEKREFT_KONTO =
  "Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.";
const BEKREFT_CV = "Slette CV-en og analysene som bruker den? Det kan ikke angres.";

let teller = 0;

/** Registrerer og logger inn med API-et; cookien deles med siden. */
async function innlogget(page: Page) {
  teller += 1;
  const epost = `minedata${Date.now()}-${teller}@eksempel.no`;
  expect((await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } })).status()).toBe(201);
  expect((await page.request.post("/api/konto/logg-inn", { data: { epost, passord: PASSORD } })).status()).toBe(200);
  return epost;
}

const hovednavigasjon = (page: Page) => page.getByRole("navigation", { name: "Hovednavigasjon" });
const analyseRader = (page: Page) => page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem");
const cvRader = (page: Page) => page.getByRole("list", { name: "Lagrede CV-er" }).getByRole("listitem");
const dialog = (page: Page) => page.getByRole("alertdialog");

/** Analyserer et testpar og lagrer det med navnet. */
async function analyserOgLagre(page: Page, fagfelt: string, navn: string) {
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const lagre = page.getByRole("dialog", { name: "Lagre analysen" });
  await lagre.getByLabel("Navn på analysen").fill(navn);
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser") && r.request().method() === "POST");
  await lagre.getByRole("button", { name: "Lagre", exact: true }).click();
  expect((await post).status()).toBe(201);
  await expect(page.getByText(`Lagret som «${navn}»`)).toBeVisible();
}

async function skjermbilder(page: Page, navn: string) {
  for (const tema of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme: tema });
    await page.screenshot({ path: test.info().outputPath(`${navn}-${tema}.png`), fullPage: true });
  }
  await page.emulateMedia({ colorScheme: null });
}

test("utlogget sendes Mine data til Logg inn med retur hit", async ({ page }) => {
  await page.goto("/mine-data");
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fmine-data$/);
  await expect(hovednavigasjon(page).getByRole("link", { name: "Mine data" })).toHaveCount(0);
});

test("Mine data viser alt, og en slettet analyse er borte og lagres på nytt med POST", async ({ page }) => {
  await innlogget(page);
  await analyserOgLagre(page, "Økonomi", "Trainee økonomi");

  // Til Mine data med klientnavigasjon, så økten (med resultatet) beholdes.
  await hovednavigasjon(page).getByRole("link", { name: "Mine data" }).click();
  await expect(page).toHaveURL(/\/mine-data$/);
  await expect(page.getByRole("heading", { level: 1, name: "Mine data" })).toBeFocused();
  await expect(hovednavigasjon(page).getByRole("link", { name: "Mine data" })).toHaveAttribute("aria-current", "page");
  for (const seksjon of ["Lagrede CV-er", "Lagrede analyser", "Konto"]) {
    await expect(page.getByRole("heading", { level: 2, name: seksjon })).toBeVisible();
  }
  await expect(page.getByTestId("antall-cver")).toHaveText("1 CV");
  await expect(page.getByTestId("antall-analyser")).toHaveText("1 analyse");
  await expect(cvRader(page)).toHaveCount(1);
  await expect(analyseRader(page)).toHaveCount(1);
  await expect(analyseRader(page)).toContainText("Trainee økonomi");
  await expect(page.getByRole("button", { name: "Slett konto" })).toBeVisible();
  await skjermbilder(page, "mine-data-1280");

  // Dialogen: riktig tekst, fokus på «Avbryt», Esc avbryter og gir fokus tilbake.
  const slett = analyseRader(page).getByRole("button", { name: "Slett" });
  await slett.click();
  await expect(dialog(page)).toBeVisible();
  await expect(dialog(page)).toHaveAccessibleName("Slette analysen «Trainee økonomi»? Det kan ikke angres.");
  await expect(dialog(page).getByRole("button", { name: "Avbryt" })).toBeFocused();
  await expect(dialog(page).getByRole("button", { name: "Slett", exact: true })).toBeVisible();
  // Fokus holdes i dialogen.
  await page.keyboard.press("Tab");
  await expect(dialog(page).getByRole("button", { name: "Slett", exact: true })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(dialog(page).getByRole("button", { name: "Avbryt" })).toBeFocused();
  await skjermbilder(page, "mine-data-dialog-1280");
  await page.keyboard.press("Escape");
  await expect(dialog(page)).toHaveCount(0);
  await expect(slett).toBeFocused();
  await expect(analyseRader(page)).toHaveCount(1);

  // «Slett» sletter.
  await slett.click();
  const svar = page.waitForResponse((r) => new URL(r.url()).pathname.startsWith("/api/analyser/") && r.request().method() === "DELETE");
  await dialog(page).getByRole("button", { name: "Slett", exact: true }).click();
  expect((await svar).status()).toBe(204);
  await expect(dialog(page)).toHaveCount(0);
  await expect(page.getByText(TOM_ANALYSER, { exact: true })).toBeVisible();
  await expect(page.getByTestId("antall-analyser")).toHaveText("0 analyser");
  // CV-en står igjen.
  await expect(cvRader(page)).toHaveCount(1);
  await expect(page.getByRole("heading", { level: 2, name: "Lagrede analyser" })).toBeFocused();

  // Borte fra Historikk også.
  await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
  await expect(page.getByText(TOM_ANALYSER, { exact: true })).toBeVisible();

  // Tilbake til resultatet i økten: «Lagre» lager en ny analyse (POST, ikke PUT).
  await expect(page).toHaveURL(/\/historikk$/);
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1, name: "Mine data" })).toBeVisible();
  await page.goBack();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  const metoder: string[] = [];
  page.on("request", (r) => {
    if (new URL(r.url()).pathname.startsWith("/api/analyser")) metoder.push(r.method());
  });
  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser") && r.request().method() === "POST");
  await page.getByRole("dialog", { name: "Lagre analysen" }).getByRole("button", { name: "Lagre", exact: true }).click();
  expect((await post).status()).toBe(201);
  await expect(page.getByText(/^Lagret som/)).toBeVisible();
  expect(metoder).toEqual(["POST"]);
});

test("en slettet CV tar analysene sine med seg", async ({ page }) => {
  await innlogget(page);
  await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
  await analyserOgLagre(page, "Informatikk", "Summer intern");
  await hovednavigasjon(page).getByRole("link", { name: "Mine data" }).click();
  await expect(page.getByTestId("antall-cver")).toHaveText("2 CV-er");
  await expect(page.getByTestId("antall-analyser")).toHaveText("2 analyser");

  // Den eldste CV-en står sist (nyeste først); den hører til «Trainee økonomi».
  await cvRader(page).last().getByRole("button", { name: "Slett" }).click();
  await expect(dialog(page)).toHaveAccessibleName(BEKREFT_CV);
  await dialog(page).getByRole("button", { name: "Slett", exact: true }).click();
  await expect(page.getByTestId("antall-cver")).toHaveText("1 CV");
  await expect(page.getByTestId("antall-analyser")).toHaveText("1 analyse");
  await expect(analyseRader(page)).toHaveText([/Summer intern/]);
});

test("Fant ikke dette når analysen allerede er slettet", async ({ page }) => {
  await innlogget(page);
  await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
  await hovednavigasjon(page).getByRole("link", { name: "Mine data" }).click();
  await expect(analyseRader(page)).toHaveCount(1);
  // Slettet et annet sted (f.eks. i en annen fane).
  const [{ id }] = (await (await page.request.get("/api/analyser")).json()) as { id: string }[];
  expect((await page.request.delete(`/api/analyser/${id}`)).status()).toBe(204);

  await analyseRader(page).getByRole("button", { name: "Slett" }).click();
  await dialog(page).getByRole("button", { name: "Slett", exact: true }).click();
  await expect(dialog(page).getByRole("alert")).toHaveText(/Fant ikke dette\./);
  await dialog(page).getByRole("button", { name: "Avbryt" }).click();
  await expect(page.getByText(TOM_ANALYSER, { exact: true })).toBeVisible();
});

test.describe("390 px", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("Slett konto: tilbake til Analyse, utlogget, og innlogging med samme passord feiler", async ({ page }) => {
    const epost = await innlogget(page);
    await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
    const fanelinje = page.getByRole("navigation", { name: "Fanelinje" });
    await fanelinje.getByRole("link", { name: "Mine data" }).click();
    await expect(page).toHaveURL(/\/mine-data$/);
    await expect(fanelinje.getByRole("link", { name: "Mine data" })).toHaveAttribute("aria-current", "page");
    await expect(page.getByTestId("antall-analyser")).toHaveText("1 analyse");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await skjermbilder(page, "mine-data-390");

    const slettKonto = page.getByRole("button", { name: "Slett konto" });
    await slettKonto.click();
    await expect(dialog(page)).toHaveAccessibleName(BEKREFT_KONTO);
    await expect(dialog(page).getByRole("button", { name: "Avbryt" })).toBeFocused();
    await expect(dialog(page).getByRole("button", { name: "Slett alt" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await skjermbilder(page, "mine-data-dialog-390");

    // Avbryt gir fokus tilbake.
    await dialog(page).getByRole("button", { name: "Avbryt" }).click();
    await expect(slettKonto).toBeFocused();

    await slettKonto.click();
    const svar = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/konto" && r.request().method() === "DELETE");
    await dialog(page).getByRole("button", { name: "Slett alt" }).click();
    expect((await svar).status()).toBe(204);
    await expect(page).toHaveURL(/\/$/);
    await expect(fanelinje.getByRole("listitem")).toHaveText(["Analyse", "Logg inn"]);
    expect((await page.request.get("/api/konto/meg")).status()).toBe(401);

    const igjen = await page.request.post("/api/konto/logg-inn", { data: { epost, passord: PASSORD } });
    expect(igjen.status()).toBe(401);
    expect(await igjen.json()).toEqual({ feil: [{ kode: "FEIL_INNLOGGING", felt: null, detaljer: null }] });
  });

  test("tom konto viser tom-tekstene", async ({ page }) => {
    await innlogget(page);
    await page.goto("/mine-data");
    await expect(page.getByText(TOM_CVER, { exact: true })).toBeVisible();
    await expect(page.getByText(TOM_ANALYSER, { exact: true })).toBeVisible();
    await expect(page.getByTestId("antall-cver")).toHaveText("0 CV-er");
  });
});
