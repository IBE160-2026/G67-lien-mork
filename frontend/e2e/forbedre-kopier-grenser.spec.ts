import { expect, test, type Page } from "@playwright/test";

// Story 3.4: «Kopier» i trinn 2 (FR-16), grensen på 3 genereringer (`GRENSE_TRINN2`,
// NFR-12) og demolåsen for en endret CV (FR-26). Appen kjører i demomodus; grensen rutes.

const RESULTAT = "Slik treffer CV-en din annonsen";
const GRENSE = "Du har laget 3 utkast til denne analysen. Endre CV-en eller annonsen for å lage flere.";
const DEMOLAS =
  "I demomodus finnes forslag bare for testparenes opprinnelige CV. Analyser den opprinnelige CV-en for å prøve Forbedre.";
const NY_LINJE = "- Budsjettering og fakturering i linjeforeningen";
const INTERN_FEIL_FRI = "Prøv igjen";
const BYTTES_UT = "Den endrede CV-en byttes ut med testparets opprinnelige CV.";

// Faste tekster fra det ferdiginnspilte svaret for testpar 01-okonomi (PROMPT_VERSJON v1).
const FORSTE_RAD =
  "Regnskap er et sentralt ord i annonsen, men CV-en viser det bare indirekte. Legg til en linje under utdanningen som beskriver regnskapsrelevante oppgaver, for eksempel fra emnet grunnleggende regnskap, slik at arbeidsgiveren ser kompetansen tydelig.";
const DISPOSISJON_START =
  "Innledning\nÅpne med hvilken stilling du søker og at du er siste år på bachelor i økonomi og administrasjon ved Handelshøyskolen i Bergen. Nevn kort at du søker fordi du ønsker å jobbe med regnskap og dataanalyse i et handelsselskap.\n\nMotivasjon\n";
const FORSTE_OMSKREVET =
  "Daglig kundeservice og oppfølging av reklamasjoner som ledd i regnskapsrelaterte oppgaver. Kassaoppgjør og varemottak ga regnskap i praksis.";
const UTKAST_START = "Jeg søker stillingen som trainee i økonomi og regnskap hos Nordvik Handel AS.";
const MARKERT = "Jeg er klar til å bruke SQL i analysearbeidet.";

interface Sitat {
  deler: { tekst: string; uthevet: boolean }[];
}
interface Setning {
  tekst: string;
  markert_nokkelord: string | null;
}
interface Analyse {
  cv: string;
  annonse: string;
}
interface Forbedre {
  forslag: { nokkelord_indeks: number; sitat: Sitat; rad: string }[];
  brevdisposisjon: {
    innledning: Setning[];
    motivasjon: Setning[];
    relevant_erfaring: { setninger: Setning[]; sitater: Sitat[] }[];
    avslutning: Setning[];
  } | null;
  omskrivinger: { nokkelord_indeks: number; sitat: Sitat; omskrevet: string }[];
  brevutkast: { avsnitt: { setninger: Setning[]; sitater: Sitat[] }[] } | null;
}

const lagForslagKnapp = (page: Page) => page.getByRole("button", { name: "Lag forslag" });

function testparKnapp(page: Page, fagfelt: string) {
  return page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) });
}

async function analyser(page: Page, fagfelt: string): Promise<Analyse> {
  const svar = page.waitForResponse("**/api/analyse");
  await page.goto("/");
  await testparKnapp(page, fagfelt).click();
  const analyse = (await (await svar).json()) as Analyse;
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  return analyse;
}

async function apneForbedre(page: Page) {
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page).toHaveURL(/\/forbedre$/);
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toBeVisible();
}

/** Lager forslag i valgt skrivemodus (KI-informasjonen først) og gir svaret fra API-et. */
async function lag(page: Page, modus: "foresla" | "skriv_om"): Promise<Forbedre> {
  if (modus === "skriv_om") {
    await page
      .getByRole("group", { name: "Skrivemodus" })
      .getByRole("radio", { name: /^Skriv om: du får tekst du kan bruke/ })
      .check();
  }
  await lagForslagKnapp(page).click();
  const svar = page.waitForResponse("**/api/forbedre");
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  return (await (await svar).json()) as Forbedre;
}

async function utklipp(page: Page): Promise<string> {
  // Utklippstavlen i Windows gir linjeskift tilbake som \r\n.
  return (await page.evaluate(() => navigator.clipboard.readText())).replace(/\r\n/g, "\n");
}


test("Foreslå: «Kopier» på forslag gir bare rådet, og disposisjonen kopieres uten «Bygger på»", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await analyser(page, "Økonomi");
  await apneForbedre(page);
  const forbedre = await lag(page, "foresla");

  const kort = page.locator('section[aria-labelledby="forslag-tittel"] li');
  await expect(kort).toHaveCount(forbedre.forslag.length);
  await expect(kort.getByRole("button", { name: /^Kopier rådet for / })).toHaveCount(forbedre.forslag.length);

  const knapp = kort.first().getByRole("button", { name: "Kopier rådet for Regnskap", exact: true });
  await expect(knapp).toHaveText("Kopier");
  await knapp.click();
  await expect(kort.first().getByRole("button", { name: "Kopiert" })).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Kopiert" })).toHaveCount(1);
  expect(await utklipp(page)).toBe(FORSTE_RAD);

  // Spørsmålskortene har ingen «Kopier».
  await expect(page.locator('section[aria-labelledby="sporsmal-tittel"]').getByRole("button")).toHaveCount(0);

  // Brevdisposisjonen som helhet: overskrifter og kulepunkter, ingen «Bygger på» eller sitater.
  const disposisjon = page.locator('section[aria-labelledby="brevdisposisjon-tittel"]');
  await disposisjon.getByRole("button", { name: "Kopier brevdisposisjonen" }).click();
  await expect(disposisjon.getByRole("button", { name: "Kopiert" })).toBeVisible();
  const tekst = await utklipp(page);
  expect(tekst.startsWith(DISPOSISJON_START)).toBe(true);
  const deler = tekst.split("\n\n");
  expect(deler.map((d) => d.split("\n")[0])).toEqual([
    "Innledning",
    "Motivasjon",
    "Relevant erfaring",
    "Avslutning",
  ]);
  const punkter = deler[2].split("\n").slice(1);
  expect(punkter).toHaveLength(forbedre.brevdisposisjon!.relevant_erfaring.length);
  for (const punkt of punkter) expect(punkt).toMatch(/^- \S/);
  expect(tekst).not.toMatch(/\n{3}/);
  expect(tekst).not.toContain("Bygger på");
  expect(tekst).not.toMatch(/[«»<>⚠]/);

  // «Kopiert» står i 2 sekunder.
  await expect(disposisjon.getByRole("button", { name: "Kopier brevdisposisjonen" })).toBeVisible({
    timeout: 3500,
  });
});

test("Skriv om: «Kopier» gir bare den omskrevne teksten, og brevutkastet kopieres uten ⚠", async ({
  page,
  context,
}) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await analyser(page, "Økonomi");
  // En markert setning i utkastet, så det er noe å la være å kopiere.
  await page.route("**/api/forbedre", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    if (kropp.brevutkast) {
      kropp.brevutkast.avsnitt[0].setninger.push({
        tekst: MARKERT,
        markert_nokkelord: "SQL",
      });
    }
    await rute.fulfill({ response: svar, json: kropp });
  });
  await apneForbedre(page);
  const forbedre = await lag(page, "skriv_om");

  const kort = page.locator('section[aria-labelledby="omskrivinger-tittel"] li');
  await expect(kort).toHaveCount(forbedre.omskrivinger.length);
  await kort
    .first()
    .getByRole("button", { name: "Kopier omskrevet tekst for Regnskap", exact: true })
    .click();
  await expect(kort.first().getByRole("button", { name: "Kopiert" })).toBeVisible();
  expect(await utklipp(page)).toBe(FORSTE_OMSKREVET);

  const utkast = page.locator('section[aria-labelledby="brevutkast-tittel"]');
  await expect(utkast).toContainText("⚠");
  await utkast.getByRole("button", { name: "Kopier søknadsbrevutkastet" }).click();
  await expect(utkast.getByRole("button", { name: "Kopiert" })).toBeVisible();
  const tekst = await utklipp(page);
  expect(tekst.startsWith(UTKAST_START)).toBe(true);
  const avsnitt = tekst.split("\n\n");
  expect(avsnitt).toHaveLength(forbedre.brevutkast!.avsnitt.length);
  expect(avsnitt.every((a) => a.trim() !== "" && !a.includes("\n"))).toBe(true);
  // Den markerte setningen kopieres som den står, uten ⚠ og forklaring.
  expect(avsnitt[0].endsWith(` ${MARKERT}`)).toBe(true);
  expect(tekst).not.toMatch(/⚠|Denne setningen|Bygger på|[«»]/);
});

test("GRENSE_TRINN2: meldingen over «Lag forslag», knappen avslått med forklaring og ingen nye kall", async ({
  page,
}) => {
  await analyser(page, "Økonomi");
  const teller = { kall: 0 };
  await page.route("**/api/forbedre", (rute) => {
    teller.kall += 1;
    return rute.fulfill({
      status: 429,
      json: { feil: [{ kode: "GRENSE_TRINN2", felt: null, detaljer: null }] },
    });
  });
  await apneForbedre(page);
  await lagForslagKnapp(page).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();

  const melding = page.locator("#skrivemodus-grense");
  await expect(melding).toContainText(GRENSE);
  // Fokus til meldingen i stedet for role="alert", så den leses opp én gang.
  await expect(melding).not.toHaveAttribute("role", "alert");
  await expect(lagForslagKnapp(page)).toHaveAttribute("aria-disabled", "true");
  // Ikke native `disabled`: knappen blir i tabulatorrekkefølgen.
  await expect(lagForslagKnapp(page)).not.toHaveAttribute("disabled", /.*/);
  await expect(lagForslagKnapp(page)).toHaveAttribute("aria-describedby", "skrivemodus-grense");
  await expect(lagForslagKnapp(page)).toHaveAccessibleDescription(GRENSE);
  await expect(melding.locator("..")).toBeFocused();
  // Ikke det vanlige feilkortet med «Prøv igjen».
  await expect(page.getByRole("button", { name: INTERN_FEIL_FRI })).toHaveCount(0);

  // Meldingen står over knappen.
  const boks = (await melding.boundingBox())!;
  const knappTopp = (await lagForslagKnapp(page).boundingBox())!.y;
  expect(boks.y + boks.height).toBeLessThanOrEqual(knappTopp);

  // Knappen er fortsatt i tabulatorrekkefølgen, men gjør ingenting.
  await lagForslagKnapp(page).focus();
  await expect(lagForslagKnapp(page)).toBeFocused();
  await page.keyboard.press("Enter");
  await lagForslagKnapp(page).click({ force: true });
  await lagForslagKnapp(page).dispatchEvent("click");
  expect(teller.kall).toBe(1);

  // Grensen står i økten: tilbake til Resultat og inn igjen gir samme tilstand uten nytt kall.
  await page.getByRole("link", { name: "Tilbake til resultatet" }).click();
  await apneForbedre(page);
  await expect(page.locator("#skrivemodus-grense")).toContainText(GRENSE);
  await expect(lagForslagKnapp(page)).toHaveAttribute("aria-disabled", "true");
  expect(teller.kall).toBe(1);
});

test("GRENSE_TRINN2 etter et svar: forrige svar blir stående sammen med meldingen", async ({ page }) => {
  await analyser(page, "Økonomi");
  let kall = 0;
  await page.route("**/api/forbedre", (rute) => {
    kall += 1;
    if (kall === 1) return rute.continue();
    return rute.fulfill({
      status: 429,
      json: { feil: [{ kode: "GRENSE_TRINN2", felt: null, detaljer: null }] },
    });
  });
  await apneForbedre(page);
  const forbedre = await lag(page, "foresla");
  const kort = page.locator('section[aria-labelledby="forslag-tittel"] li');
  await expect(kort).toHaveCount(forbedre.forslag.length);

  const svar = page.waitForResponse("**/api/forbedre");
  await lagForslagKnapp(page).click();
  expect((await svar).status()).toBe(429);
  await expect(page.locator("#skrivemodus-grense")).toContainText(GRENSE);
  await expect(page.locator("#skrivemodus-grense").locator("..")).toBeFocused();
  await expect(lagForslagKnapp(page)).toHaveAttribute("aria-disabled", "true");
  await expect(kort).toHaveCount(forbedre.forslag.length);
  expect(kall).toBe(2);
});

test("demolås: endret CV gir låst Forbedre, og «Bruk opprinnelig CV» gir et Forbedre som virker", async ({
  page,
}) => {
  const forste = await analyser(page, "Økonomi");

  // Endre CV-en og analyser på nytt.
  await page.getByRole("link", { name: "Endre CV og analyser på nytt" }).click();
  await expect(page).toHaveURL(/\/\?endre=1$/);
  const cvFelt = page.getByRole("textbox", { name: "CV", exact: true });
  await cvFelt.fill(`${forste.cv}\n${NY_LINJE}`);
  const ny = page.waitForResponse("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  const endret = await (await ny).json();
  expect(endret.trinn2_tilgjengelig).toBe(false);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();

  // «Forbedre CV og brev» vises fortsatt og leder til den låste siden.
  await apneForbedre(page);
  await expect(page.getByText(DEMOLAS)).toBeVisible();
  await expect(page.getByRole("group", { name: "Skrivemodus" })).toHaveCount(0);
  await expect(lagForslagKnapp(page)).toHaveCount(0);
  const bruk = page.getByRole("button", { name: "Bruk opprinnelig CV" });
  await expect(page.getByText(BYTTES_UT)).toBeVisible();
  await expect(bruk).toHaveAccessibleDescription(`${DEMOLAS} ${BYTTES_UT}`);

  // Testparet velges på annonsen; den opprinnelige CV-en analyseres på nytt.
  const testpar = page.waitForResponse("**/api/demo/testpar");
  const foresporsel = page.waitForRequest("**/api/analyse");
  const svar = page.waitForResponse("**/api/analyse");
  await bruk.click();
  await testpar;
  expect((await foresporsel).postDataJSON()).toEqual({ cv: forste.cv, annonse: forste.annonse });
  expect((await (await svar).json()).trinn2_tilgjengelig).toBe(true);

  await expect(page).toHaveURL(/\/forbedre$/);
  await expect(page.getByText(DEMOLAS)).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toBeFocused();
  const forbedre = await lag(page, "foresla");
  expect(forbedre.forslag.length).toBeGreaterThan(0);
  await expect(page.locator('section[aria-labelledby="forslag-tittel"] li')).toHaveCount(
    forbedre.forslag.length,
  );
});

test("demolås: feil ved henting av testparene gir feilkort med fokus, og handlingen låser opp", async ({
  page,
}) => {
  const forste = await analyser(page, "Økonomi");
  await page.getByRole("link", { name: "Endre CV og analyser på nytt" }).click();
  await page.getByRole("textbox", { name: "CV", exact: true }).fill(`${forste.cv}\n${NY_LINJE}`);
  await page.getByRole("button", { name: "Analyser" }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await apneForbedre(page);

  await page.route("**/api/demo/testpar", (rute) => rute.abort());
  const bruk = page.getByRole("button", { name: "Bruk opprinnelig CV" });
  await bruk.click();
  const feilkort = page.locator('div[tabindex="-1"]:has(> [role="alert"])');
  await expect(feilkort).toBeVisible();
  await expect(feilkort).toBeFocused();
  await expect(bruk).toHaveText("Bruk opprinnelig CV");
  await expect(page.getByText(DEMOLAS)).toBeVisible();

  await page.unroute("**/api/demo/testpar");
  await feilkort.getByRole("button", { name: INTERN_FEIL_FRI }).click();
  await expect(page.getByText(DEMOLAS)).toHaveCount(0);
  await expect(page.getByRole("group", { name: "Skrivemodus" })).toBeVisible();
  await expect(page).toHaveURL(/\/forbedre$/);
});
