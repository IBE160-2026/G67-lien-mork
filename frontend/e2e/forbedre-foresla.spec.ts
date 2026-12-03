import { expect, test, type Page } from "@playwright/test";

// Forbedre med Foreslå i demomodus (story 3.2): Resultat → Forbedre → KI-informasjon →
// forslag, spørsmål og brevdisposisjon fra de ferdiginnspilte svarene. Ingen kall går
// ut av maskinen.

const RESULTAT = "Slik treffer CV-en din annonsen";
const KI_INFO =
  "Før vi lager noe: CV-en og stillingsannonsen din sendes til språkmodellen Claude Haiku 5.5 fra Anthropic.";
const DEMO_INFO = "Ingenting sendes i demomodus.";

interface Sitat {
  deler: { tekst: string; uthevet: boolean }[];
}
interface Analyse {
  sprak: "nb" | "en";
  stillingstittel: string;
  nokkelord: { indeks: number; tekst: string; klassifisering: string }[];
  gap: number[];
}
interface Forbedre {
  forslag: { nokkelord_indeks: number; sitat: Sitat; rad: string }[];
  sporsmal: { nokkelord_indeks: number }[];
  brevdisposisjon: { relevant_erfaring: { sitater: Sitat[] }[] };
}

function testparKnapp(page: Page, fagfelt: string) {
  return page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) });
}

/** Analyserer et testpar og returnerer analysesvaret som ble vist. */
async function analyser(page: Page, fagfelt: string): Promise<Analyse> {
  const svar = page.waitForResponse("**/api/analyse");
  await page.goto("/");
  await testparKnapp(page, fagfelt).click();
  const analyse = (await (await svar).json()) as Analyse;
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  return analyse;
}

/** Alle forespørsler som går til en annen vert enn appen selv. */
function eksterneForesporsler(page: Page): string[] {
  const eksterne: string[] = [];
  page.on("request", (foresporsel) => {
    const vert = new URL(foresporsel.url()).hostname;
    if (vert !== "127.0.0.1" && vert !== "localhost") eksterne.push(foresporsel.url());
  });
  return eksterne;
}

test("Resultat → Forbedre → KI-informasjon → forslag, spørsmål og brevdisposisjon", async ({ page }) => {
  const eksterne = eksterneForesporsler(page);
  const analyse = await analyser(page, "Økonomi");

  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page).toHaveURL(/\/forbedre$/);
  const h1 = page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" });
  await expect(h1).toBeVisible();
  await expect(h1).toBeFocused();
  await expect(page.getByText(analyse.stillingstittel, { exact: true })).toBeVisible();
  // Forbedre er en underside av Analyse.
  await expect(
    page.getByRole("navigation", { name: "Hovednavigasjon" }).getByRole("link", { name: "Analyse" }),
  ).toHaveAttribute("aria-current", "page");

  const modus = page.getByRole("group", { name: "Skrivemodus" });
  await expect(modus.getByRole("radio", { name: /^Foreslå: du får råd og skriver selv/ })).toBeChecked();
  const skrivOm = modus.getByRole("radio", { name: /^Skriv om: du får tekst du kan bruke/ });
  await expect(skrivOm).toBeDisabled();
  await expect(modus.getByText("Kommer snart.")).toBeVisible();
  await expect(modus.getByText("Du kan bytte før hver generering.")).toBeVisible();

  // Første «Lag forslag» viser KI-informasjonen og gjør ingen kall.
  const kall: string[] = [];
  page.on("request", (f) => {
    if (f.url().includes("/api/forbedre")) kall.push(f.postData() ?? "");
  });
  await page.getByRole("button", { name: "Lag forslag" }).click();
  const info = page.getByRole("region", { name: /Før vi lager noe/ });
  await expect(info).toBeVisible();
  await expect(info).toBeFocused();
  await expect(info).toContainText(KI_INFO);
  await expect(info).toContainText(DEMO_INFO);
  expect(kall).toHaveLength(0);

  const svar = page.waitForResponse("**/api/forbedre");
  await info.getByRole("button", { name: "Forstått, lag forslag" }).click();
  const forbedre = (await (await svar).json()) as Forbedre;
  expect(kall).toHaveLength(1);
  // Klienten sender aldri klassifisering, score eller sitater.
  expect(Object.keys(JSON.parse(kall[0])).sort()).toEqual(
    ["annonse", "cv", "nokkelord", "nokkelord_token", "skrivemodus"].sort(),
  );
  expect(JSON.parse(kall[0]).skrivemodus).toBe("foresla");

  // Forslag til CV-en: ett kort per forslag, hvert med sitat og uthevet treff.
  const forslagOverskrift = page.getByRole("heading", { level: 2, name: "Forslag til CV-en" });
  await expect(forslagOverskrift).toBeFocused();
  await expect(info).toHaveCount(0);
  const forslagKort = page.locator('section[aria-labelledby="forslag-tittel"] li');
  expect(forbedre.forslag.length).toBeGreaterThan(0);
  expect(forbedre.forslag.length).toBeLessThanOrEqual(8);
  await expect(forslagKort).toHaveCount(forbedre.forslag.length);
  for (const [i, f] of forbedre.forslag.entries()) {
    const kort = forslagKort.nth(i);
    const ord = analyse.nokkelord.find((n) => n.indeks === f.nokkelord_indeks)!;
    await expect(kort.getByRole("heading", { level: 3 })).toHaveText(ord.tekst);
    await expect(kort).toContainText(f.sitat.deler.map((d) => d.tekst).join(""));
    await expect(kort).toContainText(f.rad);
    const uthevet = f.sitat.deler.filter((d) => d.uthevet);
    await expect(kort.locator("mark")).toHaveCount(uthevet.length);
  }
  await expect(
    page.locator('section[aria-labelledby="forslag-tittel"]').getByText("✦ KI"),
  ).toBeVisible();

  // Spørsmål for hvert nøkkelord som er Ikke funnet, uten «Kopier».
  const sporsmal = page.locator('section[aria-labelledby="sporsmal-tittel"]');
  await expect(sporsmal.getByRole("heading", { level: 2 })).toHaveText("Spørsmål om det som mangler");
  await expect(sporsmal.locator("li")).toHaveCount(analyse.gap.length);
  for (const indeks of analyse.gap) {
    const ord = analyse.nokkelord.find((n) => n.indeks === indeks)!;
    await expect(
      sporsmal.getByText(`Har du erfaring med ${ord.tekst}? Legg det i så fall til selv.`),
    ).toBeVisible();
  }
  await expect(sporsmal.getByRole("button")).toHaveCount(0);

  // Brevdisposisjon med fire merkede deler og sitatene erfaringspunktene bygger på.
  const disposisjon = page.locator('section[aria-labelledby="brevdisposisjon-tittel"]');
  await expect(disposisjon.getByRole("heading", { level: 3 })).toHaveText([
    "Innledning",
    "Motivasjon",
    "Relevant erfaring",
    "Avslutning",
  ]);
  await expect(disposisjon.getByText(/^Bygger på:/)).toHaveCount(
    forbedre.brevdisposisjon.relevant_erfaring.length,
  );
  await expect(disposisjon.getByText("✦ KI")).toBeVisible();

  expect(eksterne).toEqual([]);

  // Andre generering i samme økt: ingen KI-informasjon, rett til forslagene.
  const nytt = page.waitForResponse("**/api/forbedre");
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await expect(page.getByRole("region", { name: /Før vi lager noe/ })).toHaveCount(0);
  await nytt;
  await expect(forslagOverskrift).toBeVisible();
  expect(kall).toHaveLength(2);
});

test("engelsk testpar: spørsmål og innhold på engelsk med lang=en, uten sideveis rulling på 375 px", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 800 });
  const analyse = await analyser(page, "Informatikk");
  expect(analyse.sprak).toBe("en");
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  await expect(page.getByRole("heading", { level: 2, name: "Forslag til CV-en" })).toBeVisible();

  const sporsmal = page.locator('section[aria-labelledby="sporsmal-tittel"]');
  const forste = analyse.nokkelord.find((n) => n.indeks === analyse.gap[0])!;
  const tekst = sporsmal.getByText(`Do you have experience with ${forste.tekst}? If so, add it yourself.`);
  await expect(tekst).toBeVisible();
  await expect(tekst).toHaveAttribute("lang", "en");
  await expect(
    page.locator('section[aria-labelledby="forslag-tittel"] li').first().locator("[lang=en]").first(),
  ).toBeVisible();

  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
});

test("Forbedre uten resultat i økten sender stille tilbake til Analyse", async ({ page }) => {
  await page.goto("/forbedre");
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
});

test("feil ved ny generering: feilkortet får fokus, det gamle svaret skjules, «Prøv igjen» virker", async ({
  page,
}) => {
  await analyser(page, "Økonomi");
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  let forsok = 0;
  await page.route("**/api/forbedre", async (rute) => {
    forsok += 1;
    if (forsok === 2) {
      await rute.fulfill({
        status: 502,
        json: { feil: [{ kode: "SITATKONTROLL_FEILET", felt: null, detaljer: null }] },
      });
    } else {
      await rute.continue();
    }
  });
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  const forslag = page.getByRole("heading", { level: 2, name: "Forslag til CV-en" });
  await expect(forslag).toBeVisible();

  await page.getByRole("button", { name: "Lag forslag" }).click();
  const feil = page.getByRole("alert").filter({ hasText: "✕" });
  await expect(feil).toContainText(
    "Vi klarte ikke å lage tekst som holder seg til CV-en din. Prøv igjen.",
  );
  await expect(feil.locator("..")).toBeFocused();
  // Det gamle svaret vises ikke under feilkortet.
  await expect(forslag).toHaveCount(0);
  await feil.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(forslag).toBeVisible();
  await expect(forslag).toBeFocused();
  await expect(feil).toHaveCount(0);
  expect(forsok).toBe(3);
});

test("markert setning i brevdisposisjonen vises med ⚠ og forklaring", async ({ page }) => {
  await analyser(page, "Økonomi");
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await page.route("**/api/forbedre", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    kropp.brevdisposisjon.innledning = [
      { tekst: "Jeg er klar til å bruke SQL i analysearbeidet.", markert_nokkelord: "SQL" },
    ];
    await rute.fulfill({ response: svar, json: kropp });
  });
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  const disposisjon = page.locator('section[aria-labelledby="brevdisposisjon-tittel"]');
  const innledning = disposisjon.locator("li").filter({ has: page.getByRole("heading", { name: "Innledning" }) });
  await expect(innledning).toContainText("Jeg er klar til å bruke SQL i analysearbeidet.");
  await expect(innledning).toContainText("⚠");
  await expect(innledning).toContainText(
    "Denne setningen nevner «SQL», som ikke står i CV-en. Behold den bare hvis det stemmer.",
  );
});

test("«Lag forslag» venter på modusen, og «Tilbake til resultatet» går til Resultat", async ({ page }) => {
  await analyser(page, "Økonomi");
  let slipp!: () => void;
  const sluppet = new Promise<void>((los) => (slipp = los));
  await page.route("**/api/status", async (rute) => {
    await sluppet;
    await rute.continue();
  });
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  const knapp = page.getByRole("button", { name: "Laster …" });
  await expect(knapp).toHaveAttribute("aria-disabled", "true");
  await knapp.click({ force: true });
  await expect(page.getByRole("region", { name: /Før vi lager noe/ })).toHaveCount(0);
  slipp();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await expect(page.getByRole("region", { name: /Før vi lager noe/ })).toContainText(DEMO_INFO);

  await page.getByRole("link", { name: "Tilbake til resultatet" }).click();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
});

test("Forbedre sender tilbake til Resultat når trinn 2 ikke er tilgjengelig", async ({ page }) => {
  await page.route("**/api/analyse", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    await rute.fulfill({ response: svar, json: { ...kropp, trinn2_tilgjengelig: false } });
  });
  await page.goto("/");
  await testparKnapp(page, "Økonomi").click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  // Direkte klientnavigasjon til /forbedre (økten beholdes).
  await page.evaluate(() =>
    (window as unknown as { next: { router: { push: (s: string) => void } } }).next.router.push("/forbedre"),
  );
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toHaveCount(0);
});

test("Resultat viser ikke «Forbedre CV og brev» for en endret CV i demomodus", async ({ page }) => {
  await page.route("**/api/analyse", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    await rute.fulfill({ response: svar, json: { ...kropp, trinn2_tilgjengelig: false } });
  });
  await page.goto("/");
  await testparKnapp(page, "Økonomi").click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await expect(page.getByRole("link", { name: "Endre CV og analyser på nytt" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Forbedre CV og brev" })).toHaveCount(0);
});
