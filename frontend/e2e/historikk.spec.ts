import { expect, test, type Page, type Request } from "@playwright/test";

// Story 4.4: historikk og gjenbruk av lagret CV (FR-20, AD-19) i demomodus.

const PASSORD = "hemmelig-passord-42";
const RESULTAT = "Slik treffer CV-en din annonsen";
const TOM = "Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»";
const DEMO_TEKST = "I demomodus kan du bare analysere testparene.";

let teller = 0;

/** Registrerer og logger inn med API-et; cookien deles med siden. */
async function innlogget(page: Page) {
  teller += 1;
  const epost = `historikk${Date.now()}-${teller}@eksempel.no`;
  expect((await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } })).status()).toBe(201);
  expect((await page.request.post("/api/konto/logg-inn", { data: { epost, passord: PASSORD } })).status()).toBe(200);
  return epost;
}

const ring = (page: Page) => page.getByRole("img", { name: /^Score \d+ av 100$/ });
const nokkelord = (page: Page) => page.locator("section[aria-labelledby='nokkelord-tittel']");
const rader = (page: Page) => page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem");
const hovednavigasjon = (page: Page) => page.getByRole("navigation", { name: "Hovednavigasjon" });

/** Analyserer et testpar og lagrer det med navnet; gir det Resultat viste. */
async function analyserOgLagre(page: Page, fagfelt: string, navn: string) {
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  const vist = {
    score: await ring(page).getAttribute("aria-label"),
    fordeling: await page.getByRole("list", { name: "Fordeling" }).textContent(),
    nokkelord: await nokkelord(page).textContent(),
  };
  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Lagre analysen" });
  await dialog.getByLabel("Navn på analysen").fill(navn);
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser") && r.request().method() === "POST");
  await dialog.getByRole("button", { name: "Lagre", exact: true }).click();
  const svar = await post;
  expect(svar.status()).toBe(201);
  await expect(page.getByText(`Lagret som «${navn}»`)).toBeVisible();
  return { ...vist, ...((await svar.json()) as { id: string; lagret_cv_id: string }) };
}

function kallTil(page: Page, prefiks: string): Request[] {
  const kall: Request[] = [];
  page.on("request", (r) => {
    if (new URL(r.url()).pathname.startsWith(prefiks)) kall.push(r);
  });
  return kall;
}

test("utlogget sendes Historikk til Logg inn og tilbake etter innlogging", async ({ page }) => {
  await page.goto("/historikk");
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fhistorikk$/);
  await expect(hovednavigasjon(page).getByRole("link", { name: "Historikk" })).toHaveCount(0);

  // Innlogging fører tilbake til Historikk.
  teller += 1;
  const epost = `historikk${Date.now()}-${teller}@eksempel.no`;
  expect((await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } })).status()).toBe(201);
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
  await expect(page).toHaveURL(/\/historikk$/);
  await expect(page.getByRole("heading", { level: 1, name: "Historikk" })).toBeVisible();
  await expect(page.getByText(TOM, { exact: true })).toBeVisible();
});

test("tom historikk viser forklaringen og lenke til Analyse", async ({ page }) => {
  await innlogget(page);
  await page.goto("/");
  // Historikk i toppfeltet bare innlogget.
  await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
  await expect(page).toHaveURL(/\/historikk$/);
  await expect(page.getByRole("heading", { level: 1, name: "Historikk" })).toBeFocused();
  await expect(hovednavigasjon(page).getByRole("link", { name: "Historikk" })).toHaveAttribute("aria-current", "page");
  await expect(page.getByText(TOM, { exact: true })).toBeVisible();
  await page.getByRole("main").getByRole("link", { name: "Gå til Analyse" }).click();
  await expect(page).toHaveURL(/\/$/);
});

test("to lagrede analyser vises nyeste først, og «Åpne» viser øyeblikksbildet uendret", async ({ page }) => {
  await innlogget(page);
  const okonomi = await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
  const informatikk = await analyserOgLagre(page, "Informatikk", "Summer intern");

  await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
  await expect(rader(page)).toHaveCount(2);
  const [forste, andre] = [rader(page).nth(0), rader(page).nth(1)];
  await expect(forste.getByRole("heading", { level: 3 })).toHaveText("Summer intern");
  await expect(forste.getByRole("heading", { level: 3 })).toHaveAttribute("lang", "en");
  await expect(andre.getByRole("heading", { level: 3 })).toHaveText("Trainee økonomi");
  await expect(andre.getByRole("heading", { level: 3 })).not.toHaveAttribute("lang");
  // Datoen i lokal tid, og scoren.
  const iDag = await page.evaluate(() =>
    new Date().toLocaleDateString("nb-NO", { day: "numeric", month: "long", year: "numeric" }),
  );
  await expect(andre.locator("time")).toHaveText(iDag);
  await expect(andre).toContainText(okonomi.score!);
  await expect(forste).toContainText(informatikk.score!);
  await expect(andre.getByRole("button", { name: "Åpne" })).toHaveAccessibleDescription("Trainee økonomi");

  // Åpne Økonomi mens Informatikk står i økten: samme score, fordeling og nøkkelord, uten ny analyse.
  const analysekall = kallTil(page, "/api/analyse");
  const put = kallTil(page, "/api/analyser/");
  await andre.getByRole("button", { name: "Åpne" }).click();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await expect(ring(page)).toHaveAttribute("aria-label", okonomi.score!);
  await expect(page.getByRole("list", { name: "Fordeling" })).toHaveText(okonomi.fordeling!);
  await expect(nokkelord(page)).toHaveText(okonomi.nokkelord!);
  expect(analysekall.filter((r) => new URL(r.url()).pathname === "/api/analyse")).toHaveLength(0);

  // En ny «Lagre» skriver over samme rad.
  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "Lagre analysen" });
  await dialog.getByLabel("Navn på analysen").fill("Trainee økonomi 2");
  const svar = page.waitForResponse((r) => r.request().method() === "PUT");
  await dialog.getByRole("button", { name: "Lagre", exact: true }).click();
  expect((await svar).status()).toBe(200);
  const putKall = put.filter((r) => r.method() === "PUT");
  expect(putKall.map((r) => new URL(r.url()).pathname)).toEqual([`/api/analyser/${okonomi.id}`]);
  expect((putKall[0].postDataJSON() as { lagret_cv_id?: string }).lagret_cv_id).toBe(okonomi.lagret_cv_id);

  await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
  await expect(rader(page)).toHaveCount(2);
  await expect(rader(page).getByRole("heading", { level: 3 })).toHaveText(["Summer intern", "Trainee økonomi 2"]);
});

test("i demomodus går «Analyser lagret CV mot ny annonse» til testparene", async ({ page }) => {
  await innlogget(page);
  await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
  await page.goto("/historikk");
  const cver = kallTil(page, "/api/cver");
  await rader(page).first().getByRole("button", { name: "Analyser lagret CV mot ny annonse" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByText(DEMO_TEKST)).toBeVisible();
  await expect(page.getByRole("list", { name: "Testpar" })).toBeVisible();
  expect(cver).toHaveLength(0);
});

test("i normal modus fylles CV-feltet med den lagrede CV-en, og trinn 1 får bare teksten", async ({ page }) => {
  await innlogget(page);
  const lagret = await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
  const cv = (await (await page.request.get(`/api/cver/${lagret.lagret_cv_id}`)).json()) as { cv: string };

  // Frontend ser normal modus; backend er fortsatt i demomodus og svarer på testparet.
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "x", modell: "claude-haiku-5-5" } }),
  );
  await page.goto("/historikk");
  await rader(page).first().getByRole("button", { name: "Analyser lagret CV mot ny annonse" }).click();
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByLabel("CV", { exact: true })).toHaveValue(cv.cv);
  await expect(page.getByLabel("Stillingsannonse")).toHaveValue("");

  // Annonsen fra testparet (hentet fra demo-API-et) limes inn, og analysen sender bare tekstene.
  const testpar = (await (await page.request.get("/api/demo/testpar")).json()) as { id: string; annonse: string }[];
  await page.getByLabel("Stillingsannonse").fill(testpar.find((p) => p.id === "01-okonomi")!.annonse);
  const analyse = page.waitForRequest((r) => new URL(r.url()).pathname === "/api/analyse");
  await page.getByRole("button", { name: "Analyser", exact: true }).click();
  expect(Object.keys((await analyse).postDataJSON() as object).sort()).toEqual(["annonse", "cv"]);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();

  // Lagringen gjenbruker den lagrede CV-en.
  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const post = page.waitForRequest((r) => r.url().endsWith("/api/analyser") && r.method() === "POST");
  await page.getByRole("dialog", { name: "Lagre analysen" }).getByRole("button", { name: "Lagre", exact: true }).click();
  expect(((await post).postDataJSON() as { lagret_cv_id?: string }).lagret_cv_id).toBe(lagret.lagret_cv_id);
  await expect(page.getByText(/^Lagret som/)).toBeVisible();
  expect(((await (await page.request.get("/api/cver")).json()) as unknown[]).length).toBe(1);
});

test.describe("390 px", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("fanelinjen viser Analyse, Historikk og Mine data innlogget", async ({ page }) => {
    await innlogget(page);
    await page.goto("/");
    const fanelinje = page.getByRole("navigation", { name: "Fanelinje" });
    await expect(fanelinje.getByRole("listitem")).toHaveText(["Analyse", "Historikk", "Mine data"]);
    await fanelinje.getByRole("link", { name: "Historikk" }).click();
    await expect(page).toHaveURL(/\/historikk$/);
    await expect(fanelinje.getByRole("link", { name: "Historikk" })).toHaveAttribute("aria-current", "page");
    await expect(fanelinje.getByRole("link", { name: "Analyse" })).not.toHaveAttribute("aria-current");
    await expect(page.getByText(TOM, { exact: true })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  });
});

test("lagret etter «Skriv om»: «Åpne» viser teksten på Forbedre, og «Lagre» sender trinn 2 med PUT", async ({ page }) => {
  await innlogget(page);
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Økonomi/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await page
    .getByRole("group", { name: "Skrivemodus" })
    .getByRole("radio", { name: /^Skriv om: du får tekst du kan bruke/ })
    .check();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  await expect(page.getByRole("heading", { name: "Omskrevne tekster" })).toBeVisible();
  const omskrevet = await page.locator("main").textContent();

  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser") && r.request().method() === "POST");
  await page.getByRole("dialog", { name: "Lagre analysen" }).getByRole("button", { name: "Lagre", exact: true }).click();
  const { id } = (await (await post).json()) as { id: string };
  const trinn2 = ((await post).request().postDataJSON() as { trinn2: unknown }).trinn2;

  // En annen analyse i økten først; «Åpne» erstatter den.
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Sykepleie/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
  await rader(page).first().getByRole("button", { name: "Åpne" }).click();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByTestId("endring-kort")).toHaveCount(0);

  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page.getByRole("heading", { name: "Omskrevne tekster" })).toBeVisible();
  // Knappen viser «Laster …» til kontoen er lastet; vent, så teksten sammenlignes i ro.
  await expect(page.getByRole("button", { name: "Lag forslag" })).toBeVisible();
  // Samme tekst; bare merknaden om at svaret er fra Skriv om (velgeren står på Foreslå) er ny.
  const vist = (await page.locator("main").textContent())!.replace(
    "Dette er svaret for Skriv om. Trykk «Lag forslag» for å lage det andre.",
    "",
  );
  expect(vist).toBe(omskrevet);

  await page.getByRole("button", { name: "Lagre", exact: true }).click();
  const put = page.waitForRequest((r) => r.method() === "PUT");
  await page.getByRole("dialog", { name: "Lagre analysen" }).getByRole("button", { name: "Lagre", exact: true }).click();
  const putKall = await put;
  expect(new URL(putKall.url()).pathname).toBe(`/api/analyser/${id}`);
  expect((putKall.postDataJSON() as { trinn2: unknown }).trinn2).toEqual(trinn2);
});

test.describe("feil", () => {
  test("404 på den lagrede CV-en viser feilen på raden, og knappene virker igjen", async ({ page }) => {
    await innlogget(page);
    await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
    await page.route("**/api/status", (rute) =>
      rute.fulfill({ json: { demomodus: false, prompt_versjon: "x", modell: "claude-haiku-5-5" } }),
    );
    await page.route("**/api/cver/*", (rute) =>
      rute.fulfill({ status: 404, json: { feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] } }),
    );
    await page.goto("/historikk");
    const rad = rader(page).first();
    const gjenbruk = rad.getByRole("button", { name: "Analyser lagret CV mot ny annonse" });
    await gjenbruk.click();
    await expect(rad.getByRole("alert")).toHaveText(/Fant ikke dette\./);
    await expect(page).toHaveURL(/\/historikk$/);
    await expect(gjenbruk).not.toHaveAttribute("aria-disabled");
    await expect(rad.getByRole("button", { name: "Åpne" })).not.toHaveAttribute("aria-disabled");

    // Åpne virker fortsatt.
    await page.unroute("**/api/cver/*");
    await rad.getByRole("button", { name: "Åpne" }).click();
    await expect(page).toHaveURL(/\/resultat$/);
  });

  test("404 på «Åpne» viser «Fant ikke dette.» på raden, og økten er urørt", async ({ page }) => {
    // Hvordan siden viser en 404 på «Åpne». At en annens id og en ukjent id gir samme 404
    // (FR-24), bevises i backend/tests/test_tilgang.py.
    await innlogget(page);
    await analyserOgLagre(page, "Økonomi", "Trainee økonomi");

    // En annen analyse i økten, som ikke skal erstattes.
    await page.goto("/");
    await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Sykepleie/ }).click();
    await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
    const forOkt = { score: await ring(page).getAttribute("aria-label"), nokkelord: await nokkelord(page).textContent() };
    expect(forOkt.score).toBeTruthy();
    expect(forOkt.nokkelord).toBeTruthy();

    await hovednavigasjon(page).getByRole("link", { name: "Historikk" }).click();
    await expect(page).toHaveURL(/\/historikk$/);
    await page.route("**/api/analyser/*", (rute) =>
      rute.request().method() === "GET"
        ? rute.fulfill({ status: 404, json: { feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] } })
        : rute.continue(),
    );
    const rad = rader(page).first();
    const apne = rad.getByRole("button", { name: "Åpne" });
    await apne.click();
    await expect(rad.getByRole("alert")).toHaveText(/Fant ikke dette\./);
    await expect(page).toHaveURL(/\/historikk$/);
    await expect(apne).not.toHaveAttribute("aria-disabled");

    // Tilbake til Resultat (klientnavigasjon): økten har fortsatt den forrige analysen.
    await page.goBack();
    await expect(page).toHaveURL(/\/resultat$/);
    await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
    expect(await ring(page).getAttribute("aria-label")).toBe(forOkt.score);
    expect(await nokkelord(page).textContent()).toBe(forOkt.nokkelord);
  });

  test("500 på listen viser feilkortet, og «Prøv igjen» henter den", async ({ page }) => {
    await innlogget(page);
    await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
    let feil = true;
    await page.route((url) => url.pathname === "/api/analyser", (rute) =>
      feil
        ? rute.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } })
        : rute.continue(),
    );
    await page.goto("/historikk");
    await expect(page.getByRole("main").getByRole("alert")).toContainText("✕");
    await expect(rader(page)).toHaveCount(0);
    feil = false;
    await page.getByRole("button", { name: "Prøv igjen" }).click();
    await expect(rader(page)).toHaveCount(1);
  });

  test("401 på en radhandling sender til Logg inn med Historikk som mål", async ({ page }) => {
    await innlogget(page);
    await analyserOgLagre(page, "Økonomi", "Trainee økonomi");
    await page.goto("/historikk");
    await page.route("**/api/analyser/*", (rute) =>
      rute.fulfill({ status: 401, json: { feil: [{ kode: "IKKE_INNLOGGET", felt: null, detaljer: null }] } }),
    );
    await rader(page).first().getByRole("button", { name: "Åpne" }).click();
    await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fhistorikk$/);
  });
});
