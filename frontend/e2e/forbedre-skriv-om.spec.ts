import { expect, test, type Page } from "@playwright/test";

// Forbedre med Skriv om i demomodus (story 3.3): omskrevne tekster ved siden av sitatet de
// erstatter, og et utkast til søknadsbrev med «Bygger på» per avsnitt, fra de
// ferdiginnspilte svarene. Ingen kall går ut av maskinen.

const RESULTAT = "Slik treffer CV-en din annonsen";
const BYTTET = "Dette er svaret for Foreslå. Trykk «Lag forslag» for å lage det andre.";

interface Sitat {
  deler: { tekst: string; uthevet: boolean }[];
}
interface Analyse {
  sprak: "nb" | "en";
  nokkelord: { indeks: number; tekst: string; klassifisering: string }[];
  gap: number[];
}
interface Setning {
  tekst: string;
  markert_nokkelord: string | null;
}
interface Forbedre {
  skrivemodus: string;
  omskrivinger: { nokkelord_indeks: number; sitat: Sitat; omskrevet: string }[];
  brevutkast: { avsnitt: { setninger: Setning[]; sitater: Sitat[] }[] };
}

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

function skrivOmValg(page: Page) {
  return page
    .getByRole("group", { name: "Skrivemodus" })
    .getByRole("radio", { name: /^Skriv om: du får tekst du kan bruke/ });
}

/** Velger Skriv om, lager tekst (med KI-informasjonen først) og returnerer svaret. */
async function lagSkrivOm(page: Page): Promise<Forbedre> {
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toBeVisible();
  await skrivOmValg(page).check();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  const svar = page.waitForResponse("**/api/forbedre");
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  return (await (await svar).json()) as Forbedre;
}

function sitattekst(sitat: Sitat): string {
  return sitat.deler
    .map((d) => d.tekst)
    .join("")
    .replace(/\s+/g, " ")
    .trim();
}

test("Skriv om viser før/etter-kort og et søknadsbrevutkast med «Bygger på» per avsnitt", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  const eksterne: string[] = [];
  page.on("request", (f) => {
    const vert = new URL(f.url()).hostname;
    if (vert !== "127.0.0.1" && vert !== "localhost") eksterne.push(f.url());
  });
  const kall: string[] = [];
  page.on("request", (f) => {
    if (f.url().includes("/api/forbedre")) kall.push(f.postData() ?? "");
  });

  const analyse = await analyser(page, "Økonomi");
  const forbedre = await lagSkrivOm(page);
  expect(kall).toHaveLength(1);
  expect(JSON.parse(kall[0]).skrivemodus).toBe("skriv_om");
  expect(forbedre.skrivemodus).toBe("skriv_om");

  const overskrift = page.getByRole("heading", { level: 2, name: "Omskrevne tekster" });
  await expect(overskrift).toBeFocused();
  await expect(page.getByRole("heading", { level: 2, name: "Forslag til CV-en" })).toHaveCount(0);

  // Ett før/etter-kort per omskriving: nøkkelordet, «Fra CV-en» med sitatet og «Omskrevet».
  const seksjon = page.locator('section[aria-labelledby="omskrivinger-tittel"]');
  await expect(seksjon.getByText("✦ KI")).toBeVisible();
  const kort = seksjon.locator("li");
  expect(forbedre.omskrivinger.length).toBeGreaterThan(0);
  await expect(kort).toHaveCount(forbedre.omskrivinger.length);
  for (const [i, o] of forbedre.omskrivinger.entries()) {
    const k = kort.nth(i);
    const ord = analyse.nokkelord.find((n) => n.indeks === o.nokkelord_indeks)!;
    expect(["treff", "delvis_treff"]).toContain(ord.klassifisering);
    await expect(k.getByRole("heading", { level: 3 })).toHaveText(ord.tekst);
    await expect(k.getByText("Fra CV-en", { exact: true })).toBeVisible();
    await expect(k.getByText("Omskrevet", { exact: true })).toBeVisible();
    await expect(k).toContainText(sitattekst(o.sitat));
    await expect(k).toContainText(o.omskrevet);
    await expect(k.locator("mark")).toHaveCount(o.sitat.deler.filter((d) => d.uthevet).length);
  }

  // Side om side på bred skjerm.
  const fra = kort.first().getByText("Fra CV-en", { exact: true });
  const omskrevet = kort.first().getByText("Omskrevet", { exact: true });
  const [a, b] = [await fra.boundingBox(), await omskrevet.boundingBox()];
  expect(Math.abs(a!.y - b!.y)).toBeLessThan(5); // «Omskrevet» har 2 px kant
  expect(b!.x).toBeGreaterThan(a!.x + 100);

  // Spørsmål for hvert nøkkelord som er Ikke funnet, som i Foreslå.
  const sporsmal = page.locator('section[aria-labelledby="sporsmal-tittel"]');
  await expect(sporsmal.locator("li")).toHaveCount(analyse.gap.length);

  // Brevutkastet: ett avsnitt per element, hvert med sine sitater.
  const brev = page.locator('section[aria-labelledby="brevutkast-tittel"]');
  await expect(brev.getByRole("heading", { level: 2 })).toHaveText("Utkast til søknadsbrev");
  await expect(brev.getByText("✦ KI")).toBeVisible();
  const avsnitt = brev.getByRole("list", { name: "Avsnitt" }).locator("> li");
  await expect(avsnitt).toHaveCount(forbedre.brevutkast.avsnitt.length);
  for (const [i, a] of forbedre.brevutkast.avsnitt.entries()) {
    const element = avsnitt.nth(i);
    await expect(element).toContainText(a.setninger[0].tekst);
    const bygger = element.getByText(/^Bygger på:/);
    await expect(bygger).toHaveCount(1);
    for (const sitat of a.sitater) await expect(bygger).toContainText(`«${sitattekst(sitat)}»`);
  }

  expect(eksterne).toEqual([]);
});

test("før/etter-kortene stables på 375 px, med lang=en og uten sideveis rulling", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  const analyse = await analyser(page, "Informatikk");
  expect(analyse.sprak).toBe("en");
  await lagSkrivOm(page);
  const kort = page.locator('section[aria-labelledby="omskrivinger-tittel"] li').first();
  await expect(kort).toBeVisible();
  const fra = await kort.getByText("Fra CV-en", { exact: true }).boundingBox();
  const omskrevet = await kort.getByText("Omskrevet", { exact: true }).boundingBox();
  expect(omskrevet!.y).toBeGreaterThan(fra!.y + 20);
  await expect(kort.locator("p[lang=en]").first()).toBeVisible();
  await expect(
    page.locator('section[aria-labelledby="brevutkast-tittel"] [lang=en]').first(),
  ).toBeVisible();

  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
});

test("bytte av skrivemodus beholder forrige svar til det nye er kommet", async ({ page }) => {
  await analyser(page, "Økonomi");
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  const forslag = page.getByRole("heading", { level: 2, name: "Forslag til CV-en" });
  await expect(forslag).toBeVisible();

  // Bytte av modus alene endrer ikke det som vises.
  await skrivOmValg(page).check();
  await expect(forslag).toBeVisible();
  await expect(page.getByText(BYTTET)).toBeVisible();

  let slipp!: () => void;
  const sluppet = new Promise<void>((los) => (slipp = los));
  await page.route("**/api/forbedre", async (rute) => {
    await sluppet;
    await rute.continue();
  });
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await expect(page.getByRole("button", { name: "Lager forslag…" })).toBeVisible();
  await expect(forslag).toBeVisible();
  await expect(page.locator("[aria-busy=true]")).toContainText(
    "Viser forrige svar mens det nye lages.",
  );
  await expect(page.locator("[aria-busy=true]").getByRole("heading", { name: "Forslag til CV-en" })).toBeVisible();
  await expect(page.getByText(BYTTET)).toHaveCount(0);
  slipp();
  const omskrevne = page.getByRole("heading", { level: 2, name: "Omskrevne tekster" });
  await expect(omskrevne).toBeVisible();
  await expect(omskrevne).toBeFocused();
  await expect(forslag).toHaveCount(0);
  await expect(page.locator("[aria-busy=true]")).toHaveCount(0);
  await expect(page.getByText("Viser forrige svar mens det nye lages.")).toHaveCount(0);
  await expect(page.getByText(/^Dette er svaret for/)).toHaveCount(0);

  // Tilbake til Foreslå uten å generere: notatet sier hvilken modus svaret er for.
  await page.getByRole("group", { name: "Skrivemodus" }).getByRole("radio", { name: /^Foreslå/ }).check();
  await expect(
    page.getByText("Dette er svaret for Skriv om. Trykk «Lag forslag» for å lage det andre."),
  ).toBeVisible();
});

test("markert setning i brevutkastet vises med ⚠ og forklaring", async ({ page }) => {
  await analyser(page, "Økonomi");
  await page.route("**/api/forbedre", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    kropp.brevutkast.avsnitt[0].setninger.push({
      tekst: "Jeg er klar til å bruke SQL i analysearbeidet.",
      markert_nokkelord: "SQL",
    });
    await rute.fulfill({ response: svar, json: kropp });
  });
  await lagSkrivOm(page);
  const forste = page
    .locator('section[aria-labelledby="brevutkast-tittel"]')
    .getByRole("list", { name: "Avsnitt" })
    .locator("> li")
    .first();
  await expect(forste).toContainText("Jeg er klar til å bruke SQL i analysearbeidet.");
  await expect(forste).toContainText("⚠");
  await expect(forste).toContainText(
    "Denne setningen nevner «SQL», som ikke står i CV-en. Behold den bare hvis det stemmer.",
  );
});

test("uten omskrivinger vises «Omskrevne tekster» med en tom tilstand", async ({ page }) => {
  await analyser(page, "Økonomi");
  await page.route("**/api/forbedre", async (rute) => {
    const svar = await rute.fetch();
    const kropp = await svar.json();
    kropp.omskrivinger = [];
    await rute.fulfill({ response: svar, json: kropp });
  });
  await lagSkrivOm(page);
  const seksjon = page.locator('section[aria-labelledby="omskrivinger-tittel"]');
  await expect(seksjon.getByRole("heading", { level: 2 })).toHaveText("Omskrevne tekster");
  await expect(seksjon.getByText("Vi har ingen omskrevne tekster denne gangen.")).toBeVisible();
  await expect(seksjon.locator("li")).toHaveCount(0);
  await expect(page.locator('section[aria-labelledby="brevutkast-tittel"]')).toBeVisible();
});
