import { expect, test, type Page } from "@playwright/test";

// Story 4.1: opprette konto med samtykke (FR-17) og fanelinjen under 700 px.

const SAMTYKKE_TEKST =
  "CV-er, stillingsannonser og resultater lagres kryptert, til du selv sletter dem. " +
  "Når du ber om forslag, sendes teksten til språkmodellen. " +
  "Du kan se alt som er lagret og slette det når som helst.";
const PASSORD = "hemmelig-passord-42";

let teller = 0;
/** En e-postadresse som ikke er brukt i denne kjøringen (demo.db er ny ved hver oppstart). */
function nyEpost(): string {
  teller += 1;
  return `student${Date.now()}-${teller}@eksempel.no`;
}

async function fyllUt(page: Page, epost: string, passord: string, samtykke: boolean) {
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(passord);
  if (samtykke) await page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." }).check();
}

const opprettKnapp = (page: Page) => page.getByRole("button", { name: "Opprett konto" });

test("registrering i demomodus går til Logg inn med bekreftelse, uten ny sideinnlasting", async ({
  page,
}) => {
  await page.goto("/registrer");
  await expect(page.getByRole("heading", { level: 1, name: "Opprett konto" })).toBeVisible();
  await expect(page.getByRole("heading", { level: 2, name: "Dette lagrer vi" })).toBeVisible();
  await expect(page.getByText(SAMTYKKE_TEKST, { exact: true })).toBeVisible();
  const samtykke = page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." });
  await expect(samtykke).not.toBeChecked();

  // Merke på vinduet: forsvinner det, ble siden lastet inn på nytt.
  await page.evaluate(() => ((window as unknown as { merke: string }).merke = "samme-side"));

  const epost = nyEpost();
  await fyllUt(page, epost, PASSORD, true);
  const svar = page.waitForResponse((r) => r.url().endsWith("/api/konto") && r.request().method() === "POST");
  await opprettKnapp(page).click();
  expect((await svar).status()).toBe(201);

  // Parameteret fjernes, men bekreftelsen blir stående.
  await expect(page).toHaveURL(/\/logg-inn$/);
  await expect(page.getByRole("heading", { level: 1, name: "Logg inn" })).toBeFocused();
  await expect(page.getByRole("status").filter({ hasText: "Kontoen er opprettet. Logg inn." })).toBeVisible();
  expect(await page.evaluate(() => (window as unknown as { merke?: string }).merke)).toBe("samme-side");

  // Ingenting i nettleserlageret (utenom temavalget) og ingen cookie ennå.
  const lager = await page.evaluate(() => ({
    local: Object.keys(localStorage).filter((n) => n !== "seksti-sju-tema"),
    session: sessionStorage.length,
    cookies: document.cookie,
  }));
  expect(lager).toEqual({ local: [], session: 0, cookies: "" });

  // Ny innlasting viser ikke bekreftelsen igjen.
  await page.reload();
  await expect(page.getByRole("heading", { level: 1, name: "Logg inn" })).toBeVisible();
  await expect(page.getByText("Kontoen er opprettet. Logg inn.")).toHaveCount(0);
});

test("uten samtykke vises feilen under avkrysningen, og ingenting sendes", async ({ page }) => {
  let kall = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/api/konto")) kall += 1;
  });
  await page.goto("/registrer");
  const epost = nyEpost();
  await fyllUt(page, epost, PASSORD, false);
  await opprettKnapp(page).click();

  const samtykke = page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." });
  const melding = "Kryss av for at du har lest hva vi lagrer, så kan du lage kontoen.";
  await expect(page.getByText(melding)).toBeVisible();
  await expect(samtykke).toBeFocused();
  await expect(samtykke).toHaveAttribute("aria-invalid", "true");
  await expect(page).toHaveURL(/\/registrer$/);
  expect(kall).toBe(0);

  // Feltene beholdes; med samtykke går det.
  await expect(page.getByLabel("E-post")).toHaveValue(epost);
  await samtykke.check();
  await expect(page.getByText(melding)).toHaveCount(0);
  await opprettKnapp(page).click();
  await expect(page).toHaveURL(/\/logg-inn$/);
  expect(kall).toBe(1);
});

test("feil hos tjeneren gir feilkortet, beholder feltene, og «Prøv igjen» sender på nytt", async ({ page }) => {
  let kall = 0;
  await page.route("**/api/konto", async (rute) => {
    kall += 1;
    if (kall === 1) {
      await rute.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } });
    } else {
      await rute.continue();
    }
  });
  await page.goto("/registrer");
  const epost = nyEpost();
  await fyllUt(page, epost, PASSORD, true);
  await opprettKnapp(page).click();

  const kort = page.locator("#registrer-tilstand");
  await expect(kort).toContainText("Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt.");
  await expect(page.getByLabel("E-post")).toHaveValue(epost);
  await expect(page.getByLabel("Passord")).toHaveValue(PASSORD);
  await expect(page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." })).toBeChecked();

  await kort.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page).toHaveURL(/\/logg-inn$/);
  expect(kall).toBe(2);
});

test("e-post som er i bruk gir feil under e-postfeltet", async ({ page }) => {
  const epost = nyEpost();
  const forste = await page.request.post("/api/konto", {
    data: { epost, passord: PASSORD, samtykke: true },
  });
  expect(forste.status()).toBe(201);

  await page.goto("/registrer");
  await fyllUt(page, epost.toUpperCase(), PASSORD, true);
  await opprettKnapp(page).click();

  const felt = page.getByLabel("E-post");
  await expect(
    page.getByText("Det finnes allerede en konto med denne e-postadressen. Logg inn i stedet."),
  ).toBeVisible();
  await expect(felt).toBeFocused();
  await expect(felt).toHaveAttribute("aria-invalid", "true");
  await expect(page).toHaveURL(/\/registrer$/);
});

test("tomme felt og kort passord gir feil under feltene og en oppsummering", async ({ page }) => {
  await page.goto("/registrer");
  await opprettKnapp(page).click();

  const oppsummering = page.getByRole("alert");
  await expect(oppsummering.getByRole("link")).toHaveText([
    "Skriv inn e-postadressen din.",
    "Passordet må være minst 8 tegn.",
    "Kryss av for at du har lest hva vi lagrer, så kan du lage kontoen.",
  ]);
  await expect(page.getByLabel("E-post")).toBeFocused();

  await page.getByLabel("E-post").fill(nyEpost());
  await page.getByLabel("Passord").fill("kort");
  await page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." }).check();
  await opprettKnapp(page).click();
  await expect(page.getByText("Passordet må være minst 8 tegn.")).toBeVisible();
  await expect(page.getByLabel("Passord")).toBeFocused();
});

test("«Logg inn» i menyen og «Opprett konto» på Logg inn fører til registreringen", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Meny" }).click();
  await page.getByRole("group", { name: "Meny" }).getByRole("link", { name: "Logg inn" }).click();
  await expect(page).toHaveURL(/\/logg-inn$/);
  await expect(page.getByRole("heading", { level: 1, name: "Logg inn" })).toBeFocused();
  await expect(page.getByText("Kontoen er opprettet. Logg inn.")).toHaveCount(0);

  await page.getByRole("main").getByRole("link", { name: "Opprett konto" }).click();
  await expect(page).toHaveURL(/\/registrer$/);
  await expect(page.getByRole("heading", { level: 1, name: "Opprett konto" })).toBeFocused();
  // Ingen fanelinje ved 1280 px.
  await expect(page.getByRole("navigation", { name: "Fanelinje" })).toBeHidden();
});

test.describe("390 px", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("fanelinjen viser Analyse og Logg inn, fast nederst", async ({ page }) => {
    await page.goto("/");
    const fanelinje = page.getByRole("navigation", { name: "Fanelinje" });
    await expect(fanelinje).toBeVisible();
    const faner = fanelinje.getByRole("listitem");
    await expect(faner).toHaveText(["Analyse", "Logg inn"]);
    await expect(fanelinje.getByRole("tab")).toHaveCount(0);

    const analyse = fanelinje.getByRole("link", { name: "Analyse" });
    const loggInn = fanelinje.getByRole("link", { name: "Logg inn" });
    await expect(analyse).toHaveAttribute("aria-current", "page");
    await expect(loggInn).not.toHaveAttribute("aria-current");

    const boks = (await fanelinje.boundingBox())!;
    expect(Math.round(boks.y + boks.height)).toBe(844);
    expect(Math.round(boks.height)).toBe(64);
    for (const lenke of [analyse, loggInn]) {
      const b = (await lenke.boundingBox())!;
      expect(b.height).toBeGreaterThanOrEqual(44);
      expect(b.width).toBeGreaterThanOrEqual(44);
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);

    // Aktiv fane skiller seg fra inaktiv på farge, vekt og flaten bak ikonet (UX-DR6).
    const stil = (lenke: typeof analyse) =>
      lenke.evaluate((el) => {
        const ikon = el.querySelector("span")!;
        return {
          farge: getComputedStyle(el).color,
          vekt: Number(getComputedStyle(el).fontWeight),
          flate: getComputedStyle(ikon).backgroundColor,
        };
      });
    const aktivStil = await stil(analyse);
    const inaktivStil = await stil(loggInn);
    expect(aktivStil.farge).not.toBe(inaktivStil.farge);
    expect(aktivStil.vekt).toBeGreaterThanOrEqual(800);
    expect(aktivStil.vekt).toBeGreaterThan(inaktivStil.vekt);
    expect(aktivStil.flate).not.toBe(inaktivStil.flate);

    await loggInn.click();
    await expect(page).toHaveURL(/\/logg-inn$/);
    await expect(loggInn).toHaveAttribute("aria-current", "page");
    await expect(analyse).not.toHaveAttribute("aria-current");

    // Registrer nås fra Logg inn og holder fanen aktiv; siste element skjules ikke av fanelinjen.
    await page.getByRole("main").getByRole("link", { name: "Opprett konto" }).click();
    await expect(page).toHaveURL(/\/registrer$/);
    await expect(loggInn).toHaveAttribute("aria-current", "page");
    await page.evaluate(() => window.scrollTo(0, document.body.scrollHeight));
    const knapp = (await opprettKnapp(page).boundingBox())!;
    const linje = (await fanelinje.boundingBox())!;
    expect(knapp.y + knapp.height).toBeLessThanOrEqual(linje.y);
  });

  test("Analyse er aktiv på Resultat og Slik regnes scoren", async ({ page }) => {
    await page.goto("/");
    const fanelinje = page.getByRole("navigation", { name: "Fanelinje" });
    const analyse = fanelinje.getByRole("link", { name: "Analyse" });
    await page.getByRole("list", { name: "Testpar" }).getByRole("button").first().click();
    await expect(page).toHaveURL(/\/resultat$/);
    await expect(analyse).toHaveAttribute("aria-current", "page");
    await expect(fanelinje.getByRole("link", { name: "Logg inn" })).not.toHaveAttribute("aria-current");

    await page.goto("/slik-regnes-scoren");
    await expect(analyse).toHaveAttribute("aria-current", "page");
  });
});
