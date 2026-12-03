import { expect, test, type Page } from "@playwright/test";

const OVERSKRIFT = "Slik treffer CV-en din annonsen";
const BARE_TESTPAR = "I demomodus kan du bare analysere testparene. Velg et av dem.";
const INTERN_FEIL = "Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt.";

function testparKnapp(page: Page, fagfelt: string) {
  return page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) });
}

/** Holder analysekallene til `slipp()` kalles, og teller dem. */
async function holdAnalyse(page: Page) {
  let slipp!: () => void;
  const sluppet = new Promise<void>((løs) => (slipp = løs));
  const kall: string[] = [];
  await page.route("**/api/analyse", async (rute) => {
    kall.push(rute.request().postData() ?? "");
    await sluppet;
    await rute.continue();
  });
  return { slipp, kall };
}

test("Demo-skjermen viser fem testpar i id-rekkefølge", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.getByText(BARE_TESTPAR)).toBeVisible();
  const kort = page.getByRole("list", { name: "Testpar" }).getByRole("button");
  await expect(kort).toHaveCount(5);
  const testpar: { id: string; fagfelt: string; stillingstittel: string; sprak: string }[] = await (
    await page.request.get("/api/demo/testpar")
  ).json();
  testpar.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  for (const [i, par] of testpar.entries()) {
    await expect(kort.nth(i)).toContainText(par.fagfelt);
    await expect(kort.nth(i)).toContainText(par.stillingstittel);
    await expect(kort.nth(i)).toContainText(par.sprak === "en" ? "Engelsk" : "Norsk");
    const boks = await kort.nth(i).boundingBox();
    expect(boks!.height).toBeGreaterThanOrEqual(44);
  }
});

test("valgt par gir fremdrift, så resultat med fokus på overskriften", async ({ page }) => {
  await page.goto("/");
  const { slipp, kall } = await holdAnalyse(page);
  const okonomi = testparKnapp(page, "Økonomi");
  await okonomi.click();

  const fremdrift = page.locator("#testpar-01-okonomi-tilstand");
  await expect(fremdrift).toBeVisible();
  await expect(fremdrift).toContainText("Henter nøkkelord fra annonsen");
  await expect(fremdrift).toContainText("Regner ut score");
  await expect(fremdrift.getByText("✦ KI")).toBeVisible();
  await expect(fremdrift.getByText("Kode", { exact: true })).toBeVisible();
  // Ingen ventetid i demomodus.
  await expect(page.getByText("Det kan ta opptil 15 sekunder.")).toHaveCount(0);
  await expect(okonomi).toContainText("Analyserer…");
  await expect(okonomi).toHaveAttribute("aria-disabled", "true");

  // Trinnene går videre på tidtaker mens svaret holdes.
  await expect(fremdrift.locator('[aria-current="step"]')).toContainText("Regner ut score");
  const trinn = fremdrift.getByRole("listitem");
  await expect(trinn.nth(0)).toContainText("(ferdig)");
  await expect(trinn.nth(1)).toContainText("(ferdig)");

  // Kallet er det samme som i normal modus: bare cv og annonse, ingen testpar_id.
  await expect.poll(() => kall.length).toBe(1);
  expect(Object.keys(JSON.parse(kall[0])).sort()).toEqual(["annonse", "cv"]);
  slipp();

  await expect(page).toHaveURL(/\/resultat$/);
  const h1 = page.getByRole("heading", { level: 1, name: OVERSKRIFT });
  await expect(h1).toBeVisible();
  await expect(h1).toBeFocused();
  // Scoren kommer fra de ekte, ferdiginnspilte svarene (story 2.2); her sjekkes bare formen.
  await expect(page.getByRole("img", { name: /^Score \d{1,3} av 100$/ })).toBeVisible();
  await expect(page.locator('[aria-live="polite"]').filter({ hasText: OVERSKRIFT })).toHaveCount(1);
});

test("dobbeltklikk gir nøyaktig ett kall", async ({ page }) => {
  await page.goto("/");
  const { slipp, kall } = await holdAnalyse(page);
  const okonomi = testparKnapp(page, "Økonomi");
  await okonomi.dblclick();
  // Kortene er aria-disabled mens analysen kjører; force klikker likevel, slik en bruker kan.
  await okonomi.click({ force: true });
  await testparKnapp(page, "Sykepleie").click({ force: true });
  slipp();
  await expect(page).toHaveURL(/\/resultat$/);
  expect(kall).toHaveLength(1);
});

test("feil fra API-et gir feilkort, og «Prøv igjen» sender samme kall", async ({ page }) => {
  await page.goto("/");
  const kropper: string[] = [];
  await page.route("**/api/analyse", (rute) => {
    kropper.push(rute.request().postData() ?? "");
    if (kropper.length === 1) {
      return rute.fulfill({
        status: 422,
        json: { feil: [{ kode: "BARE_TESTPAR", felt: "annonse", detaljer: null }] },
      });
    }
    return rute.continue();
  });
  const okonomi = testparKnapp(page, "Økonomi");
  await okonomi.click();

  const feilkort = page.getByRole("alert").filter({ hasText: BARE_TESTPAR });
  await expect(feilkort).toBeVisible();
  await expect(feilkort.getByRole("button")).toHaveCount(1);
  // Paret er fortsatt valgt.
  await expect(okonomi).toHaveAttribute("data-valgt", "true");

  await feilkort.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page).toHaveURL(/\/resultat$/);
  expect(kropper).toHaveLength(2);
  expect(kropper[1]).toBe(kropper[0]);
});

test("svar utenfor feilkontrakten gir INTERN_FEIL", async ({ page }) => {
  await page.goto("/");
  await page.route("**/api/analyse", (rute) =>
    rute.fulfill({ status: 500, contentType: "text/html", body: "<html>Internal Server Error</html>" }),
  );
  await testparKnapp(page, "Økonomi").click();
  await expect(page.getByRole("alert").filter({ hasText: INTERN_FEIL })).toBeVisible();
  await expect(page.getByRole("button", { name: "Prøv igjen" })).toBeVisible();
});

test("ny innlasting av /resultat gir Analyse uten feil", async ({ page }) => {
  await page.goto("/");
  await testparKnapp(page, "Økonomi").click();
  await expect(page).toHaveURL(/\/resultat$/);
  await page.reload();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  // Next.js har sin egen rutemelder med role="alert" utenfor <main>.
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
});

test("direkte til /resultat uten økt gir Analyse", async ({ page }) => {
  await page.goto("/resultat");
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  // Next.js har sin egen rutemelder med role="alert" utenfor <main>.
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
});

test("alle fem par gir resultat, og økten ligger ikke i nettleserlageret", async ({ page }) => {
  await page.goto("/");
  const testpar: { fagfelt: string }[] = await (await page.request.get("/api/demo/testpar")).json();
  expect(testpar).toHaveLength(5);
  for (const par of testpar) {
    await testparKnapp(page, par.fagfelt).click();
    await expect(page).toHaveURL(/\/resultat$/);
    await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeFocused();
    await expect(page.getByRole("img", { name: /^Score \d{1,3} av 100$/ })).toBeVisible();
    // Tilbake til Analyse med klientnavigasjon (økten beholdes).
    await page.getByRole("link", { name: "Analyse", exact: true }).click();
    await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeFocused();
  }

  const lager = await page.evaluate(() => ({
    local: Object.keys(localStorage),
    session: sessionStorage.length,
    cookies: document.cookie,
  }));
  expect(lager.local.filter((nokkel) => nokkel !== "seksti-sju-tema")).toEqual([]);
  expect(lager.session).toBe(0);
  expect(lager.cookies).toBe("");
});

test("feilet statuskall gir feilkort, og «Prøv igjen» henter modusen på nytt", async ({ page }) => {
  // Alle kall feiler til testen slår av feilen (banneret og React i utvikling kaller også).
  let feiler = true;
  await page.route("**/api/status", (rute) => (feiler ? rute.abort() : rute.continue()));
  await page.goto("/");
  const feilkort = page.getByRole("main").getByRole("alert").filter({ hasText: INTERN_FEIL });
  // Kallet prøves 10 ganger med 1 s mellom før feilkortet vises.
  await expect(feilkort).toBeVisible({ timeout: 20_000 });
  feiler = false;
  await feilkort.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page.getByRole("list", { name: "Testpar" }).getByRole("button")).toHaveCount(5);
  await expect(page.getByRole("main").getByRole("alert")).toHaveCount(0);
});

test("normal modus viser plassholderen og ingen testpar", async ({ page }) => {
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
  await page.goto("/");
  await expect(page.getByText("Feltene for stillingsannonse og CV kommer snart.")).toBeVisible();
  await expect(page.getByRole("list", { name: "Testpar" })).toHaveCount(0);
  await expect(page.getByText(BARE_TESTPAR)).toHaveCount(0);
});

test("feilet testparliste gir feilkort, og «Prøv igjen» viser kortene", async ({ page }) => {
  let feiler = true;
  await page.route("**/api/demo/testpar", (rute) => (feiler ? rute.abort() : rute.continue()));
  await page.goto("/");
  const feilkort = page.getByRole("main").getByRole("alert").filter({ hasText: INTERN_FEIL });
  // Kallet prøves 10 ganger med 1 s mellom før feilkortet vises.
  await expect(feilkort).toBeVisible({ timeout: 20_000 });
  feiler = false;
  await feilkort.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page.getByRole("list", { name: "Testpar" }).getByRole("button")).toHaveCount(5);
});

test("tom testparliste gir INTERN_FEIL med «Prøv igjen»", async ({ page }) => {
  await page.route("**/api/demo/testpar", (rute) => rute.fulfill({ json: [] }));
  await page.goto("/");
  const feilkort = page.getByRole("main").getByRole("alert").filter({ hasText: INTERN_FEIL });
  await expect(feilkort).toBeVisible();
  await expect(feilkort.getByRole("button", { name: "Prøv igjen" })).toBeVisible();
});

test("«Prøv igjen» etter analysefeil gir fokus til det valgte kortet", async ({ page }) => {
  await page.goto("/");
  let kall = 0;
  let slipp!: () => void;
  const sluppet = new Promise<void>((løs) => (slipp = løs));
  await page.route("**/api/analyse", async (rute) => {
    kall += 1;
    if (kall === 1) {
      return rute.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL" }] } });
    }
    await sluppet;
    return rute.continue();
  });
  const okonomi = testparKnapp(page, "Økonomi");
  await okonomi.click();
  await page.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(okonomi).toBeFocused();
  slipp();
  await expect(page).toHaveURL(/\/resultat$/);
});

test("på Resultat ved 1280 px er «Analyse» aktiv og toppfeltet viser «Resultat»", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await testparKnapp(page, "Økonomi").click();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("link", { name: "Analyse", exact: true })).toHaveAttribute(
    "aria-current",
    "page",
  );
  await expect(page.locator("header").getByText("Resultat", { exact: true })).toBeVisible();
});
