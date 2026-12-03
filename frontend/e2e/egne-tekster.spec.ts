import { expect, test, type APIRequestContext, type Page } from "@playwright/test";

// Story 2.3: inndataskjemaet på Analyse i normal modus. Playwright kjører appen i
// demomodus, så `/api/status` rutes til normal modus, og `/api/analyse` rutes til
// svar testen bestemmer. Det vellykkede svaret er et ekte demoresultat.

const ANNONSE_TOM = "Lim inn stillingsannonsen først.";
const CV_TOM = "Legg inn CV-en din først, som tekst eller PDF.";
const FOR_KORT = "Teksten er for kort til at vi kan se hvilket språk den er på. Skriv minst 30 ord.";
const ULIKT =
  "CV-en er på norsk, og annonsen er på engelsk. Seksti-sju sammenligner bare tekster på samme språk. " +
  "Lim inn CV-en på engelsk, eller velg en norsk annonse.";
const IKKE_STOTTET_CV = "CV-en ser ut til å være på et språk vi ikke støtter. Seksti-sju støtter norsk og engelsk.";
const FOR_LANG = "Annonsen er for lang (over 15 000 tegn). Korte den ned til kravene og det du skal gjøre.";
const VENTETID = "Det kan ta opptil 15 sekunder.";
const OVERSKRIFT = "Slik treffer CV-en din annonsen";

const ANNONSE = "Vi søker en trainee i økonomi. Du kan Excel og liker tall.";
const CV = "Ingrid Solberg\nStudent i økonomi og administrasjon.";

async function normalModus(page: Page) {
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
}

function feilsvar(page: Page, status: number, feil: { kode: string; felt: string | null; detaljer?: unknown }[]) {
  return page.route("**/api/analyse", (rute) =>
    rute.fulfill({ status, json: { feil: feil.map((f) => ({ detaljer: null, ...f })) } }),
  );
}

/** Et ekte resultat fra demomodus (Økonomi), så formen er den API-et faktisk gir. */
async function ektResultat(request: APIRequestContext) {
  const testpar = (await (await request.get("/api/demo/testpar")).json()) as { id: string; cv: string; annonse: string }[];
  const par = testpar.find((p) => p.id === "01-okonomi")!;
  const svar = await request.post("/api/analyse", { data: { cv: par.cv, annonse: par.annonse } });
  expect(svar.status()).toBe(200);
  return (await svar.json()) as { cv: string; annonse: string; score: number };
}

const annonseFelt = (page: Page) => page.getByRole("textbox", { name: "Stillingsannonse" });
const cvFelt = (page: Page) => page.getByRole("textbox", { name: "CV", exact: true });

async function apne(page: Page) {
  await normalModus(page);
  await page.goto("/");
  await expect(annonseFelt(page)).toBeVisible();
}

function tellAnalysekall(page: Page) {
  const teller = { kall: 0 };
  page.on("request", (req) => {
    if (req.url().includes("/api/analyse")) teller.kall += 1;
  });
  return teller;
}

test("tomt skjema: etiketter, hjelpetekster, teller og ingen testpar", async ({ page }) => {
  await apne(page);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.getByText("Se hvor godt CV-en din treffer en stillingsannonse.")).toBeVisible();
  await expect(annonseFelt(page)).toHaveValue("");
  await expect(cvFelt(page)).toHaveValue("");
  await expect(page.getByText("Lim inn hele annonsen.")).toBeVisible();
  await expect(page.getByText("Lim inn CV-en som tekst, eller last opp en PDF.")).toBeVisible();
  await expect(page.getByText("0 / 15 000 tegn")).toBeVisible();
  await expect(page.getByRole("button", { name: "Analyser" })).toBeEnabled();
  await expect(page.getByRole("list", { name: "Testpar" })).toHaveCount(0);
  // Annonsen står før CV-en.
  const annonseTopp = (await annonseFelt(page).boundingBox())!.y;
  const cvTopp = (await cvFelt(page).boundingBox())!.y;
  expect(annonseTopp).toBeLessThan(cvTopp);

  await annonseFelt(page).fill("Hei på deg");
  await expect(page.getByText("10 / 15 000 tegn")).toBeVisible();
});

test("begge feltene tomme: to feltfeil, oppsummering, fokus på «Stillingsannonse» og ingen forespørsel", async ({
  page,
}) => {
  await apne(page);
  const teller = tellAnalysekall(page);
  await cvFelt(page).fill(" \n ");
  await page.getByRole("button", { name: "Analyser" }).click();

  const oppsummering = page.locator("#innhold form [role=alert]").first();
  await expect(oppsummering.getByRole("link")).toHaveText([ANNONSE_TOM, CV_TOM]);
  await expect(annonseFelt(page)).toBeFocused();
  await expect(annonseFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(cvFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(annonseFelt(page)).toHaveAttribute("aria-describedby", /analyse-annonse-feil/);
  await expect(cvFelt(page)).toHaveAttribute("aria-describedby", /analyse-cv-feil/);
  await expect(page.locator("#analyse-annonse-feil")).toHaveText(`✕${ANNONSE_TOM}`);
  await expect(page.locator("#analyse-cv-feil")).toHaveText(`✕${CV_TOM}`);
  expect(teller.kall).toBe(0);

  // Lenken i oppsummeringen flytter fokus til feltet.
  await oppsummering.getByRole("link", { name: CV_TOM }).click();
  await expect(cvFelt(page)).toBeFocused();

  // Én feil igjen: ingen oppsummering, bare feilen under feltet.
  await annonseFelt(page).fill(ANNONSE);
  await expect(page.locator("#innhold form [role=alert]")).toHaveCount(0);
  await expect(page.locator("#analyse-cv-feil")).toBeVisible();
  await expect(annonseFelt(page)).not.toHaveAttribute("aria-invalid", "true");
});

test("bare tom CV: feil under CV, ingen oppsummering, fokus til CV", async ({ page }) => {
  await apne(page);
  const teller = tellAnalysekall(page);
  await annonseFelt(page).fill(ANNONSE);
  await page.getByRole("button", { name: "Analyser" }).click();
  await expect(cvFelt(page)).toBeFocused();
  await expect(page.locator("#analyse-cv-feil")).toHaveText(`✕${CV_TOM}`);
  await expect(page.locator("#innhold form [role=alert]")).toHaveCount(0);
  expect(teller.kall).toBe(0);
});

test("SPRAK_FOR_KORT med felt annonse vises under «Stillingsannonse», og tekstene beholdes", async ({ page }) => {
  await apne(page);
  await feilsvar(page, 422, [{ kode: "SPRAK_FOR_KORT", felt: "annonse" }]);
  await annonseFelt(page).fill(ANNONSE);
  await cvFelt(page).fill(CV);
  const foresporsel = page.waitForRequest("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  expect((await foresporsel).postDataJSON()).toEqual({ cv: CV, annonse: ANNONSE });

  await expect(annonseFelt(page)).toBeFocused();
  await expect(annonseFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(page.locator("#analyse-annonse-feil")).toHaveText(`✕${FOR_KORT}`);
  await expect(page.locator("#analyse-tilstand")).toHaveCount(0);
  await expect(cvFelt(page)).not.toHaveAttribute("aria-invalid", "true");
  await expect(annonseFelt(page)).toHaveValue(ANNONSE);
  await expect(cvFelt(page)).toHaveValue(CV);
  await expect(page).toHaveURL(/\/$/);

  // Feilen forsvinner når feltet redigeres.
  await annonseFelt(page).fill(`${ANNONSE} Mer tekst.`);
  await expect(page.locator("#analyse-annonse-feil")).toHaveCount(0);
});

test("SPRAK_IKKE_STOTTET med felt cv sier «CV-en …» under CV-feltet", async ({ page }) => {
  await apne(page);
  await feilsvar(page, 422, [{ kode: "SPRAK_IKKE_STOTTET", felt: "cv" }]);
  await annonseFelt(page).fill(ANNONSE);
  await cvFelt(page).fill(CV);
  await page.getByRole("button", { name: "Analyser" }).click();
  await expect(cvFelt(page)).toBeFocused();
  await expect(page.locator("#analyse-cv-feil")).toHaveText(`✕${IKKE_STOTTET_CV}`);
});

test("SPRAK_ULIKT vises i feilkortet uten «Prøv igjen», og tekstene beholdes", async ({ page }) => {
  await apne(page);
  await feilsvar(page, 422, [{ kode: "SPRAK_ULIKT", felt: null, detaljer: { cv: "nb", annonse: "en" } }]);
  await annonseFelt(page).fill(ANNONSE);
  await cvFelt(page).fill(CV);
  const teller = tellAnalysekall(page);
  await page.getByRole("button", { name: "Analyser" }).click();

  const kort = page.locator("#analyse-tilstand");
  await expect(kort).toHaveAttribute("role", "alert");
  await expect(kort).toContainText(ULIKT);
  await expect(annonseFelt(page)).not.toHaveAttribute("aria-invalid", "true");
  await expect(cvFelt(page)).not.toHaveAttribute("aria-invalid", "true");
  await expect(annonseFelt(page)).toHaveValue(ANNONSE);
  await expect(cvFelt(page)).toHaveValue(CV);

  // Et nytt forsøk med samme tekster feiler likt, så kortet har ingen handling.
  await expect(kort.getByRole("button")).toHaveCount(0);
  await expect(kort.getByRole("link")).toHaveCount(0);
  expect(teller.kall).toBe(1);

  // Studenten endrer en tekst; da forsvinner kortet.
  await cvFelt(page).fill(`${CV} Mer.`);
  await expect(kort).toHaveCount(0);
});

test("ANNONSE_FOR_LANG (400, felt annonse) vises under «Stillingsannonse» med fokus dit", async ({ page }) => {
  await apne(page);
  await feilsvar(page, 400, [{ kode: "ANNONSE_FOR_LANG", felt: "annonse" }]);
  await annonseFelt(page).fill(ANNONSE);
  await cvFelt(page).fill(CV);
  await page.getByRole("button", { name: "Analyser" }).click();

  await expect(annonseFelt(page)).toBeFocused();
  await expect(annonseFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(annonseFelt(page)).toHaveAttribute("aria-describedby", /analyse-annonse-feil/);
  await expect(page.locator("#analyse-annonse-feil")).toHaveText(`✕${FOR_LANG}`);
  await expect(page.locator("#analyse-tilstand")).toHaveCount(0);
  await expect(cvFelt(page)).not.toHaveAttribute("aria-invalid", "true");
});

test("annonse på 15 001 tegn: telleren viser «For lang»", async ({ page }) => {
  await apne(page);
  const teller = page.locator("#analyse-annonse-teller");
  await expect(teller).not.toContainText("For lang");
  await annonseFelt(page).fill("a".repeat(15_001));
  await expect(teller).toContainText("For lang");
  await expect(teller).toContainText((15_001).toLocaleString("nb-NO") + " / " + (15_000).toLocaleString("nb-NO") + " tegn");
});

test("feltløse feil (TIDSAVBRUDD, GRENSE_TIME, INTERN_FEIL) vises i feilkortet", async ({ page }) => {
  await apne(page);
  await annonseFelt(page).fill(ANNONSE);
  await cvFelt(page).fill(CV);
  for (const [status, kode, tekst] of [
    [504, "TIDSAVBRUDD", "Svaret tok for lang tid. Ingenting er lagret. Prøv igjen."],
    [429, "GRENSE_TIME", "Du har brukt opp kallene dine for nå (20 per time). Vent litt, så kan du prøve igjen."],
    [500, "INTERN_FEIL", "Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt."],
  ] as const) {
    await page.unroute("**/api/analyse");
    await feilsvar(page, status, [{ kode, felt: null }]);
    await page.getByRole("button", { name: "Analyser" }).click();
    const kort = page.locator("#analyse-tilstand");
    await expect(kort).toContainText(tekst);
    await expect(kort.getByRole("button", { name: "Prøv igjen" })).toBeVisible();
  }
});

test("vellykket analyse: fremdrift med ventetid, ett kall ved dobbeltklikk, /resultat og tekstene beholdt", async ({
  page,
  request,
}) => {
  const resultat = await ektResultat(request);
  await apne(page);
  const teller = tellAnalysekall(page);
  let slipp = () => {};
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route("**/api/analyse", async (rute) => {
    await sluppet;
    await rute.fulfill({ json: resultat });
  });
  await annonseFelt(page).fill(resultat.annonse);
  await cvFelt(page).fill(resultat.cv);

  const knapp = page.getByRole("button", { name: /Analyser/ });
  await knapp.click();
  await expect(knapp).toHaveText("Analyserer…");
  await expect(knapp).toHaveAttribute("aria-disabled", "true");
  // aria-disabled: Playwright venter ellers på at knappen blir aktiv; et ekte klikk skal ikke gi nytt kall.
  await knapp.click({ force: true });
  await expect(page.locator("#analyse-fremdrift")).toContainText(VENTETID);
  expect(teller.kall).toBe(1);
  slipp();

  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeVisible();
  await expect(page.getByRole("img", { name: `Score ${resultat.score} av 100` })).toBeVisible();
  // Første analyse fra skjemaet er ikke en ny analyse: ingen deltakort.
  await expect(page.getByTestId("endring-kort")).toHaveCount(0);
  expect(teller.kall).toBe(1);

  // Tilbake til Analyse: tekstene står fortsatt i feltene (økten, ikke nettleserlager).
  await page.getByRole("navigation", { name: "Hovednavigasjon" }).getByRole("link", { name: "Analyse" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(annonseFelt(page)).toHaveValue(resultat.annonse);
  await expect(cvFelt(page)).toHaveValue(resultat.cv);
  // Ingen av tekstene står i nettleserlageret (bare temavalget kan ligge i localStorage).
  const lagret = await page.evaluate(() => JSON.stringify({ ...localStorage, ...sessionStorage }));
  expect(lagret).not.toContain(resultat.cv.slice(0, 20));
  expect(lagret).not.toContain(resultat.annonse.slice(0, 20));
});

test("skjemaet har ingen sideveis rulling på 375 px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await apne(page);
  await page.getByRole("button", { name: "Analyser" }).click();
  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
});
