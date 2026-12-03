import { expect, test, type Page, type Request } from "@playwright/test";

// Story 4.3: lagre en analyse (FR-19, AD-9, AD-19) i demomodus.

const PASSORD = "hemmelig-passord-42";
const RESULTAT = "Slik treffer CV-en din annonsen";

let teller = 0;
function nyEpost(): string {
  teller += 1;
  return `lagre${Date.now()}-${teller}@eksempel.no`;
}

async function registrer(page: Page, epost: string) {
  const svar = await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } });
  expect(svar.status()).toBe(201);
}

/** Registrerer og logger inn med API-et; cookien deles med siden. */
async function innlogget(page: Page) {
  const epost = nyEpost();
  await registrer(page, epost);
  expect((await page.request.post("/api/konto/logg-inn", { data: { epost, passord: PASSORD } })).status()).toBe(200);
  return epost;
}

/** Merke på vinduet: forsvinner det, ble siden lastet inn på nytt. */
async function settMerke(page: Page) {
  await page.evaluate(() => ((window as unknown as { merke: string }).merke = "samme-side"));
}
async function sammeSide(page: Page) {
  expect(await page.evaluate(() => (window as unknown as { merke?: string }).merke)).toBe("samme-side");
}

async function analyser(page: Page, fagfelt = "Økonomi") {
  const svar = page.waitForResponse("**/api/analyse");
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) }).click();
  const analyse = (await (await svar).json()) as { stillingstittel: string; score: number };
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  return analyse;
}

const lagreKnapp = (page: Page) => page.getByRole("button", { name: "Lagre", exact: true }).first();
const dialog = (page: Page) => page.getByRole("dialog", { name: "Lagre analysen" });
const navnFelt = (page: Page) => dialog(page).getByLabel("Navn på analysen");
const lagreIDialog = (page: Page) => dialog(page).getByRole("button", { name: "Lagre", exact: true });

function lagringer(page: Page): Request[] {
  const kall: Request[] = [];
  page.on("request", (r) => {
    if (new URL(r.url()).pathname.startsWith("/api/analyser")) kall.push(r);
  });
  return kall;
}

test("innlogget: lagre med navn, «Lagret som», og lagre på nytt med PUT", async ({ page }) => {
  await innlogget(page);
  const kall = lagringer(page);
  const analyse = await analyser(page);

  // Dialogen: navnet er forhåndsutfylt med stillingstittelen og har fokus.
  await lagreKnapp(page).click();
  await expect(dialog(page)).toBeVisible();
  await expect(navnFelt(page)).toHaveValue(analyse.stillingstittel);
  await expect(navnFelt(page)).toBeFocused();

  // Fokus går i ring inne i dialogen.
  await page.getByRole("dialog").getByRole("button", { name: "Avbryt" }).focus();
  await page.keyboard.press("Tab");
  await expect(navnFelt(page)).toBeFocused();
  await page.keyboard.press("Shift+Tab");
  await expect(dialog(page).getByRole("button", { name: "Avbryt" })).toBeFocused();

  // Esc lukker som «Avbryt», og fokus går tilbake til «Lagre».
  await page.keyboard.press("Escape");
  await expect(dialog(page)).toHaveCount(0);
  await expect(lagreKnapp(page)).toBeFocused();
  expect(kall).toHaveLength(0);

  // Tomt navn gir feilen under feltet, uten kall.
  await lagreKnapp(page).click();
  await navnFelt(page).fill("   ");
  await lagreIDialog(page).click();
  await expect(navnFelt(page)).toHaveAccessibleDescription("Gi analysen et navn.");
  await expect(navnFelt(page)).toBeFocused();
  expect(kall).toHaveLength(0);

  // Lagre: POST, «Lagret som «…»» i 3 sekunder, og fokus tilbake til «Lagre».
  await navnFelt(page).fill("Trainee økonomi");
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser") && r.request().method() === "POST");
  await lagreIDialog(page).click();
  const postSvar = await post;
  expect(postSvar.status()).toBe(201);
  const { id } = (await postSvar.json()) as { id: string };
  const body = postSvar.request().postDataJSON() as Record<string, unknown>;
  expect(Object.keys(body).sort()).toEqual(["annonse", "cv", "navn", "nokkelord", "nokkelord_token"]);
  expect(body.navn).toBe("Trainee økonomi");

  await expect(dialog(page)).toHaveCount(0);
  const status = page.getByRole("status").filter({ hasText: "Lagret som" });
  await expect(status).toHaveText("Lagret som «Trainee økonomi»");
  await expect(lagreKnapp(page)).toBeFocused();
  await expect(page.getByText("Lagret som «Trainee økonomi»")).toHaveCount(0, { timeout: 5000 });

  // Lagre på nytt i samme økt: PUT mot samme id.
  await lagreKnapp(page).click();
  await navnFelt(page).fill("Trainee økonomi, runde 2");
  const put = page.waitForResponse((r) => r.request().method() === "PUT");
  await lagreIDialog(page).click();
  const putSvar = await put;
  expect(new URL(putSvar.url()).pathname).toBe(`/api/analyser/${id}`);
  expect(putSvar.status()).toBe(200);
  await expect(page.getByText("Lagret som «Trainee økonomi, runde 2»")).toBeVisible();

  // Ingenting fra økten i nettleserlageret (AD-9).
  const lager = await page.evaluate(() => ({
    local: Object.keys(localStorage).filter((n) => n !== "seksti-sju-tema"),
    session: sessionStorage.length,
  }));
  expect(lager).toEqual({ local: [], session: 0 });
});

test("på Forbedre lagres trinn 2-svaret med analysen", async ({ page }) => {
  await innlogget(page);
  await analyser(page);
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toBeVisible();
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();
  await expect(page.getByRole("heading", { name: "Forslag til CV-en" })).toBeVisible();

  await lagreKnapp(page).click();
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser"));
  await lagreIDialog(page).click();
  const svar = await post;
  expect(svar.status()).toBe(201);
  const body = svar.request().postDataJSON() as { trinn2?: { skrivemodus: string } };
  expect(body.trinn2?.skrivemodus).toBe("foresla");
  await expect(page.getByRole("status").filter({ hasText: "Lagret som" })).toContainText("Lagret som «");
});

test("utlogget: «Lagre» går til Logg inn og tilbake til analysen i samme økt", async ({ page }) => {
  const epost = nyEpost();
  await registrer(page, epost);
  const analyse = await analyser(page);
  await settMerke(page);

  await lagreKnapp(page).click();
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);
  await expect(dialog(page)).toHaveCount(0);
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();

  // Tilbake på Resultat med samme analyse, uten ny sideinnlasting.
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await expect(page.getByText(analyse.stillingstittel, { exact: true })).toBeVisible();
  await sammeSide(page);

  await lagreKnapp(page).click();
  await expect(navnFelt(page)).toHaveValue(analyse.stillingstittel);
  const post = page.waitForResponse((r) => r.url().endsWith("/api/analyser"));
  await lagreIDialog(page).click();
  expect((await post).status()).toBe(201);
  await expect(page.getByText(`Lagret som «${analyse.stillingstittel}»`)).toBeVisible();
});

test("utløpt økt: tjeneren svarer IKKE_INNLOGGET, og studenten sendes til Logg inn", async ({ page }) => {
  await innlogget(page);
  await analyser(page);
  await settMerke(page);
  await lagreKnapp(page).click();
  // Cookien forsvinner (f.eks. utløpt) mens dialogen er åpen.
  await page.context().clearCookies();
  await lagreIDialog(page).click();
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);
  await sammeSide(page);
});

/** Lagrer med navnet som står, og gir svaret. */
async function lagreNa(page: Page, metode: "POST" | "PUT" = "POST") {
  await lagreKnapp(page).click();
  const svar = page.waitForResponse(
    (r) => new URL(r.url()).pathname.startsWith("/api/analyser") && r.request().method() === metode,
  );
  await lagreIDialog(page).click();
  return svar;
}

test("lagret analyse er borte: PUT gir IKKE_FUNNET, så lagres en ny, og neste lagring bruker den", async ({
  page,
}) => {
  await innlogget(page);
  await analyser(page);
  const forste = await lagreNa(page);
  expect(forste.status()).toBe(201);
  const { id: gammel, lagret_cv_id } = (await forste.json()) as { id: string; lagret_cv_id: string };
  await expect(page.getByRole("status").filter({ hasText: "Lagret som" })).toBeVisible();

  // Tjeneren sier at den lagrede analysen ikke finnes lenger (f.eks. slettet i en annen fane).
  await page.route("**/api/analyser/*", (route) =>
    route.request().method() === "PUT"
      ? route.fulfill({
          status: 404,
          contentType: "application/json",
          body: JSON.stringify({ feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }] }),
        })
      : route.continue(),
  );
  const put = page.waitForResponse((r) => r.request().method() === "PUT");
  const post = lagreNa(page, "POST");
  expect((await put).status()).toBe(404);
  const nySvar = await post;
  expect(nySvar.status()).toBe(201);
  const ny = (await nySvar.json()) as { id: string; navn: string; lagret_cv_id: string };
  expect(ny.id).not.toBe(gammel);
  // Samme CV i samme økt: den lagrede CV-en gjenbrukes.
  expect(nySvar.request().postDataJSON().lagret_cv_id).toBe(lagret_cv_id);
  expect(ny.lagret_cv_id).toBe(lagret_cv_id);
  await expect(page.getByRole("status").filter({ hasText: "Lagret som" })).toHaveText(`Lagret som «${ny.navn}»`);
  await page.unroute("**/api/analyser/*");

  const neste = await lagreNa(page, "PUT");
  expect(new URL(neste.url()).pathname).toBe(`/api/analyser/${ny.id}`);
  expect(neste.status()).toBe(200);
});

test("id-er fra en annen konto i samme økt brukes ikke: ny POST uten lagret_cv_id", async ({ page }) => {
  await innlogget(page);
  await analyser(page);
  expect((await lagreNa(page)).status()).toBe(201);

  // Logg ut i menyen og inn som en annen konto, uten ny sideinnlasting.
  await page.getByRole("button", { name: "Meny" }).click();
  await page.getByRole("group", { name: "Meny" }).getByRole("button", { name: "Logg ut" }).click();
  await expect(page).toHaveURL(/\/$/);
  const annen = nyEpost();
  await registrer(page, annen);
  await page.getByRole("button", { name: "Meny" }).click();
  await page.getByRole("group", { name: "Meny" }).getByRole("link", { name: "Logg inn" }).click();
  await page.getByLabel("E-post").fill(annen);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
  await expect(page).toHaveURL(/\/$/);

  // Samme testpar på nytt (samme CV) i samme økt.
  await page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: /Økonomi/ }).click();
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  const svar = await lagreNa(page, "POST");
  expect(svar.status()).toBe(201);
  expect(svar.request().postDataJSON()).not.toHaveProperty("lagret_cv_id");
});

test("utlogget: «Lagre» → «Opprett konto» → registrer → logg inn → tilbake og lagre", async ({ page }) => {
  const analyse = await analyser(page);
  await settMerke(page);

  await lagreKnapp(page).click();
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);
  await page.getByRole("main").getByRole("link", { name: "Opprett konto" }).click();
  await expect(page).toHaveURL(/\/registrer\?neste=%2Fresultat$/);

  const epost = nyEpost();
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." }).check();
  await page.getByRole("button", { name: "Opprett konto" }).click();
  // Logg inn viser bekreftelsen og tar `ny` ut av adressen; `neste` blir med.
  await expect(page.getByText("Kontoen er opprettet. Logg inn.")).toBeVisible();
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();

  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: RESULTAT })).toBeVisible();
  await expect(page.getByText(analyse.stillingstittel, { exact: true })).toBeVisible();
  await sammeSide(page);

  expect((await lagreNa(page)).status()).toBe(201);
  const bekreftelse = page.getByText(`Lagret som «${analyse.stillingstittel}»`);
  await expect(bekreftelse).toBeVisible();
  const vist = Date.now();
  // Fortsatt synlig etter ~2,5 s, borte etter ~3,5 s (3 s i EXPERIENCE.md).
  await page.waitForTimeout(Math.max(0, 2500 - (Date.now() - vist)));
  await expect(bekreftelse).toBeVisible({ timeout: 100 });
  await page.waitForTimeout(Math.max(0, 3500 - (Date.now() - vist)));
  await expect(bekreftelse).toHaveCount(0, { timeout: 100 });
});

test("Forbedre: «Lagre» er avslått med forklaring mens forslagene lages", async ({ page }) => {
  await innlogget(page);
  await analyser(page);
  await page.getByRole("link", { name: "Forbedre CV og brev" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Forbedre CV og brev" })).toBeVisible();

  let slipp: () => void = () => {};
  const holdt = new Promise<void>((los) => (slipp = los));
  await page.route("**/api/forbedre", async (route) => {
    await holdt;
    await route.continue();
  });
  await page.getByRole("button", { name: "Lag forslag" }).click();
  await page.getByRole("button", { name: "Forstått, lag forslag" }).click();

  const knapp = lagreKnapp(page);
  await expect(knapp).toHaveAttribute("aria-disabled", "true");
  await expect(knapp).toHaveAccessibleDescription("Du kan lagre når forslagene er ferdige.");
  // Et trykk på den avslåtte knappen gjør ingenting.
  await knapp.click({ force: true });
  await expect(dialog(page)).toHaveCount(0);

  slipp();
  await expect(page.getByRole("heading", { name: "Forslag til CV-en" })).toBeVisible();
  await expect(knapp).not.toHaveAttribute("aria-disabled", "true");
  await knapp.click();
  await expect(dialog(page)).toBeVisible();
});
