import { expect, test, type Page } from "@playwright/test";

const OVERSKRIFT = "Slik treffer CV-en din annonsen";
const BARE_TESTPAR = "I demomodus kan du bare analysere testparene. Velg et av dem.";
const CV_TOM = "Legg inn CV-en din først, som tekst eller PDF.";
const ANNONSE_TOM = "Lim inn stillingsannonsen først.";
const FOR_LANG = "Annonsen er for lang (over 15 000 tegn). Korte den ned til kravene og det du skal gjøre.";
const NY_LINJE = "- Budsjettering og fakturering i linjeforeningen";

type Klassifisering = "treff" | "delvis_treff" | "ikke_funnet";
interface Resultat {
  cv: string;
  annonse: string;
  score: number;
  nokkelord: { indeks: number; tekst: string; klassifisering: Klassifisering }[];
  nokkelord_token: string;
  nokkelord_gjenbrukt: boolean;
  endring: {
    forrige_score: number;
    ny_score: number;
    endrede: { indeks: number; fra: Klassifisering; til: Klassifisering }[];
  } | null;
}

const NAVN: Record<Klassifisering, string> = {
  treff: "Treff",
  delvis_treff: "Delvis treff",
  ikke_funnet: "Ikke funnet",
};

/** Analyserer Økonomi fra Demo-skjermen og gir resultatet API-et svarte med. */
async function analyserOkonomi(page: Page): Promise<Resultat> {
  await page.goto("/");
  const svar = page.waitForResponse("**/api/analyse");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Økonomi/ }).click();
  const resultat = (await (await svar).json()) as Resultat;
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeVisible();
  return resultat;
}

async function apneEndre(page: Page) {
  await page.getByRole("link", { name: "Endre CV og analyser på nytt" }).click();
  await expect(page).toHaveURL(/\/\?endre=1$/);
  const h1 = page.getByRole("heading", { level: 1, name: "Analyse" });
  await expect(h1).toBeVisible();
  await expect(h1).toBeFocused();
}

const cvFelt = (page: Page) => page.getByRole("textbox", { name: "CV", exact: true });
const annonseFelt = (page: Page) => page.getByRole("textbox", { name: "Stillingsannonse" });

test("Resultat har én primærknapp som åpner skjemaet med CV og annonse forhåndsutfylt", async ({ page }) => {
  const resultat = await analyserOkonomi(page);
  // Første analyse er ikke en ny analyse: ingen tilstandskort.
  await expect(page.getByTestId("endring-kort")).toHaveCount(0);

  await apneEndre(page);
  await expect(cvFelt(page)).toHaveValue(resultat.cv);
  await expect(annonseFelt(page)).toHaveValue(resultat.annonse);
  const antall = Array.from(resultat.annonse).length.toLocaleString("nb-NO");
  await expect(page.getByText(`${antall} / 15 000 tegn`)).toBeVisible();
  await expect(page.getByRole("button", { name: "Analyser" })).toBeVisible();
  await expect(page.getByRole("link", { name: "Velg et annet testpar" })).toBeVisible();
  // Demoteksten vises ikke i skjemaet, og testparene heller ikke.
  await expect(page.getByText(BARE_TESTPAR)).toHaveCount(0);
  await expect(page.getByRole("list", { name: "Testpar" })).toHaveCount(0);

  // «Velg et annet testpar» går tilbake til testparene.
  await page.getByRole("link", { name: "Velg et annet testpar" }).click();
  await expect(page.getByRole("list", { name: "Testpar" })).toBeVisible();
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeFocused();
});

test("bedre CV: samme nøkkelord og token sendes, og deltakortet viser tallene fra endring", async ({
  page,
}) => {
  const forrige = await analyserOkonomi(page);
  await apneEndre(page);

  const nyCv = `${forrige.cv}\n${NY_LINJE}`;
  await cvFelt(page).fill(nyCv);

  const foresporsel = page.waitForRequest("**/api/analyse");
  const svar = page.waitForResponse("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  const body = (await foresporsel).postDataJSON();
  expect(body).toEqual({
    cv: nyCv,
    annonse: forrige.annonse,
    nokkelord: [...forrige.nokkelord].sort((a, b) => a.indeks - b.indeks).map((n) => n.tekst),
    nokkelord_token: forrige.nokkelord_token,
    forrige_cv: forrige.cv,
  });
  const ny = (await (await svar).json()) as Resultat;

  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeFocused();
  expect(ny.nokkelord_gjenbrukt).toBe(true);
  expect(ny.endring).not.toBeNull();
  const endring = ny.endring!;
  expect(endring.forrige_score).toBe(forrige.score);
  expect(endring.ny_score).toBe(ny.score);

  const kort = page.getByTestId("endring-kort");
  await expect(kort.getByTestId("nokkelord-kilde")).toHaveText("Samme nøkkelord som sist");
  const forskjell = endring.ny_score - endring.forrige_score;
  const endringTekst =
    forskjell > 0 ? `↑ ${forskjell} poeng` : forskjell < 0 ? `↓ ${-forskjell} poeng` : "Ingen endring i score";
  await expect(kort.getByTestId("score-delta")).toHaveText(
    `Forrige analyse ${endring.forrige_score} → Ny analyse ${endring.ny_score}, ${endringTekst}`,
  );
  const linjer = kort.getByRole("list", { name: "Nøkkelord som endret status" }).getByRole("listitem");
  await expect(linjer).toHaveCount(endring.endrede.length);
  for (const [i, endret] of endring.endrede.entries()) {
    const tekst = ny.nokkelord.find((n) => n.indeks === endret.indeks)!.tekst;
    await expect(linjer.nth(i)).toHaveText(`${tekst}: ${NAVN[endret.fra]} → ${NAVN[endret.til]}`);
  }
  // Kortet står over scoren.
  const kortTopp = (await kort.boundingBox())!.y;
  const ringTopp = (await page.getByRole("img", { name: `Score ${ny.score} av 100` }).boundingBox())!.y;
  expect(kortTopp).toBeLessThan(ringTopp);
});

test("endret annonse i demomodus: bare cv og annonse sendes, BARE_TESTPAR vises og feltene beholdes", async ({
  page,
}) => {
  const forrige = await analyserOkonomi(page);
  await apneEndre(page);
  const status = page.getByTestId("nokkelord-status");
  await expect(status).toHaveAttribute("aria-live", "polite");
  await expect(status).toHaveText("Samme nøkkelord som sist");

  const nyAnnonse = `${forrige.annonse}\nVi ønsker også erfaring med lønn.`;
  await annonseFelt(page).fill(nyAnnonse);
  await expect(status).toHaveText("Annonsen er endret, så nye nøkkelord hentes");

  const foresporsel = page.waitForRequest("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  const body = (await foresporsel).postDataJSON();
  expect(body).toEqual({ cv: forrige.cv, annonse: nyAnnonse });

  const feilkort = page.locator("#endre-tilstand");
  await expect(feilkort).toHaveAttribute("role", "alert");
  await expect(feilkort).toContainText(BARE_TESTPAR);
  const lenke = feilkort.getByRole("link", { name: "Velg et annet testpar" });
  await expect(lenke).toHaveAttribute("href", "/");
  await expect(feilkort.getByRole("button", { name: "Prøv igjen" })).toHaveCount(0);
  await expect(page).toHaveURL(/\/\?endre=1$/);
  await expect(annonseFelt(page)).toHaveValue(nyAnnonse);
  await expect(cvFelt(page)).toHaveValue(forrige.cv);

  // Feilen forsvinner når et felt redigeres.
  await cvFelt(page).fill(`${forrige.cv}\nmer`);
  await expect(feilkort).toHaveCount(0);
});

test("endret annonse med vellykket svar: ingen nøkkelord, token eller forrige_cv, og «Nye nøkkelord fra annonsen»", async ({
  page,
}) => {
  const forrige = await analyserOkonomi(page);
  await apneEndre(page);
  const nyAnnonse = `${forrige.annonse}\nVi ønsker også erfaring med lønn.`;
  await annonseFelt(page).fill(nyAnnonse);

  await page.route("**/api/analyse", (rute) =>
    rute.fulfill({
      json: { ...forrige, annonse: nyAnnonse, nokkelord_gjenbrukt: false, endring: null },
    }),
  );
  const foresporsel = page.waitForRequest("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  const body = (await foresporsel).postDataJSON();
  expect(body).not.toHaveProperty("nokkelord");
  expect(body).not.toHaveProperty("nokkelord_token");
  expect(body).not.toHaveProperty("forrige_cv");

  await expect(page).toHaveURL(/\/resultat$/);
  const kort = page.getByTestId("endring-kort");
  await expect(kort.getByTestId("nokkelord-kilde")).toHaveText("Nye nøkkelord fra annonsen");
  await expect(kort.getByTestId("score-delta")).toHaveCount(0);
});

test("begge feltene tomme: oppsummering, to feltfeil og fokus på første felt", async ({ page }) => {
  await analyserOkonomi(page);
  await apneEndre(page);
  let kall = 0;
  page.on("request", (req) => {
    if (req.url().includes("/api/analyse")) kall += 1;
  });
  await cvFelt(page).fill("");
  await annonseFelt(page).fill("");
  await page.getByRole("button", { name: "Analyser" }).click();

  const oppsummering = page.locator("#innhold form [role=alert]").first();
  await expect(oppsummering.getByRole("link", { name: CV_TOM })).toBeVisible();
  await expect(oppsummering.getByRole("link", { name: ANNONSE_TOM })).toBeVisible();
  await expect(cvFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(annonseFelt(page)).toHaveAttribute("aria-invalid", "true");
  await expect(page.locator("#endre-cv-feil")).toHaveText(`✕${CV_TOM}`);
  await expect(page.locator("#endre-annonse-feil")).toHaveText(`✕${ANNONSE_TOM}`);
  await expect(cvFelt(page)).toBeFocused();
  expect(kall).toBe(0);
});

test("ANNONSE_FOR_LANG fra API-et vises under «Stillingsannonse» med fokus dit", async ({ page }) => {
  await analyserOkonomi(page);
  await apneEndre(page);
  await page.route("**/api/analyse", (rute) =>
    rute.fulfill({
      status: 400,
      json: { feil: [{ kode: "ANNONSE_FOR_LANG", felt: "annonse", detaljer: null }] },
    }),
  );
  await page.getByRole("button", { name: "Analyser" }).click();

  const felt = annonseFelt(page);
  await expect(felt).toBeFocused();
  await expect(felt).toHaveAttribute("aria-invalid", "true");
  await expect(felt).toHaveAttribute("aria-describedby", /endre-annonse-feil/);
  await expect(page.locator("#endre-annonse-feil")).toHaveText(`✕${FOR_LANG}`);
  await expect(page.locator("#endre-tilstand")).toHaveCount(0);
  await expect(cvFelt(page)).not.toHaveAttribute("aria-invalid", "true");

  // Feilen forsvinner når brukeren redigerer.
  await felt.fill("Kortere annonse");
  await expect(page.locator("#endre-annonse-feil")).toHaveCount(0);
});

test("tom CV: feil under feltet, fokus til feltet og ingen forespørsel", async ({ page }) => {
  await analyserOkonomi(page);
  await apneEndre(page);

  let kall = 0;
  page.on("request", (req) => {
    if (req.url().includes("/api/analyse")) kall += 1;
  });
  await cvFelt(page).fill("   ");
  await page.getByRole("button", { name: "Analyser" }).click();

  const felt = cvFelt(page);
  await expect(felt).toBeFocused();
  await expect(felt).toHaveAttribute("aria-invalid", "true");
  const feilId = (await felt.getAttribute("aria-describedby"))!.split(" ").find((id) => id.endsWith("-feil"))!;
  await expect(page.locator(`#${feilId}`)).toHaveText(`✕${CV_TOM}`);
  await expect(page).toHaveURL(/\/\?endre=1$/);
  expect(kall).toBe(0);

  // Feilen forsvinner når CV-en fylles inn igjen.
  await felt.fill("Ny CV");
  await expect(felt).not.toHaveAttribute("aria-invalid", "true");
});

test("ny innlasting av /?endre=1 viser vanlig Analyse uten feil", async ({ page }) => {
  await analyserOkonomi(page);
  await apneEndre(page);
  await page.reload();
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.getByRole("list", { name: "Testpar" })).toBeVisible();
  await expect(page.getByText(BARE_TESTPAR)).toBeVisible();
  await expect(cvFelt(page)).toHaveCount(0);
  // Ingen feilkort (Next.js sin rutemelder har også role="alert", men er tom).
  await expect(page.locator("#innhold [role=alert]")).toHaveCount(0);
});

test("skjemaet har ingen sideveis rulling på 375 px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await analyserOkonomi(page);
  await apneEndre(page);
  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
});
