import { expect, test, type Page } from "@playwright/test";

// Story 4.2: logge inn og ut (FR-18, AD-9, AD-13).

const PASSORD = "hemmelig-passord-42";
const FEILTEKST = "Feil e-post eller passord.";

let teller = 0;
function nyEpost(): string {
  teller += 1;
  return `innlogging${Date.now()}-${teller}@eksempel.no`;
}

async function registrer(page: Page, epost: string) {
  const svar = await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } });
  expect(svar.status()).toBe(201);
}

/** Merke på vinduet: forsvinner det, ble siden lastet inn på nytt. */
async function settMerke(page: Page) {
  await page.evaluate(() => ((window as unknown as { merke: string }).merke = "samme-side"));
}
async function sammeSide(page: Page) {
  expect(await page.evaluate(() => (window as unknown as { merke?: string }).merke)).toBe("samme-side");
}

async function fyllUtOgLoggInn(page: Page, epost: string, passord: string) {
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(passord);
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
}

const meny = (page: Page) => page.getByRole("button", { name: "Meny" });
const menypanel = (page: Page) => page.getByRole("group", { name: "Meny" });

test("registrer → logg inn → «Logg ut» i menyen → logg ut, uten ny sideinnlasting", async ({ page }) => {
  const epost = nyEpost();
  await page.goto("/registrer");
  await settMerke(page);
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." }).check();
  await page.getByRole("button", { name: "Opprett konto" }).click();
  await expect(page).toHaveURL(/\/logg-inn$/);

  const svar = page.waitForResponse((r) => r.url().endsWith("/api/konto/logg-inn"));
  await fyllUtOgLoggInn(page, epost.toUpperCase(), PASSORD);
  const innlogging = await svar;
  expect(innlogging.status()).toBe(200);
  const cookie = (await innlogging.headerValue("set-cookie")) ?? "";
  expect(cookie).toMatch(/^seksti_sju_okt=/);
  expect(cookie).toMatch(/HttpOnly/i);
  expect(cookie).toMatch(/SameSite=strict/i);

  // Tilbake til Analyse på klienten.
  await expect(page).toHaveURL(/\/$/);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeFocused();
  await sammeSide(page);

  // Tokenet er usynlig for skript, og ingenting havner i nettleserlageret.
  const lager = await page.evaluate(() => ({
    local: Object.keys(localStorage).filter((n) => n !== "seksti-sju-tema"),
    session: sessionStorage.length,
    cookies: document.cookie,
  }));
  expect(lager).toEqual({ local: [], session: 0, cookies: "" });
  const cookies = await page.context().cookies();
  const okt = cookies.find((c) => c.name === "seksti_sju_okt");
  expect(okt?.httpOnly).toBe(true);
  expect(okt?.sameSite).toBe("Strict");

  await meny(page).click();
  await expect(menypanel(page).getByRole("button", { name: "Logg ut" })).toBeVisible();
  await expect(menypanel(page).getByRole("link", { name: "Logg inn" })).toHaveCount(0);

  // Innloggingen overlever ny innlasting (cookien), og /meg sier hvem.
  await page.reload();
  await meny(page).click();
  await expect(menypanel(page).getByRole("button", { name: "Logg ut" })).toBeVisible();
  await page.getByRole("link", { name: "Slik regnes scoren" }).first().click();
  await expect(page).toHaveURL(/\/slik-regnes-scoren$/);
  await settMerke(page);

  const ut = page.waitForResponse((r) => r.url().endsWith("/api/konto/logg-ut"));
  await meny(page).click();
  await menypanel(page).getByRole("button", { name: "Logg ut" }).click();
  expect((await ut).status()).toBe(204);
  await expect(page).toHaveURL(/\/$/);
  await sammeSide(page);
  expect((await page.context().cookies()).find((c) => c.name === "seksti_sju_okt")).toBeUndefined();

  await meny(page).click();
  await expect(menypanel(page).getByRole("link", { name: "Logg inn" })).toBeVisible();
  await expect(menypanel(page).getByRole("button", { name: "Logg ut" })).toHaveCount(0);
  expect((await page.request.get("/api/konto/meg")).status()).toBe(401);
});

test("feil passord og ukjent e-post gir samme melding, og feltene beholdes", async ({ page }) => {
  const epost = nyEpost();
  await registrer(page, epost);
  await page.goto("/logg-inn");

  for (const [adresse, passord] of [
    [epost, "feil-passord-42"],
    [nyEpost(), PASSORD],
  ]) {
    const svar = page.waitForResponse((r) => r.url().endsWith("/api/konto/logg-inn"));
    await fyllUtOgLoggInn(page, adresse, passord);
    expect((await svar).status()).toBe(401);
    await expect(page.getByRole("main").getByRole("alert")).toContainText(FEILTEKST);
    await expect(page).toHaveURL(/\/logg-inn$/);
    const epostFelt = page.getByLabel("E-post");
    await expect(epostFelt).toBeFocused();
    await expect(epostFelt).toHaveValue(adresse);
    await expect(page.getByLabel("Passord")).toHaveValue(passord);
    for (const felt of [epostFelt, page.getByLabel("Passord")]) {
      await expect(felt).toHaveAttribute("aria-invalid", "true");
      await expect(felt).toHaveAccessibleDescription(FEILTEKST);
    }
  }

  // Endring i et felt fjerner feilen.
  await page.getByLabel("Passord").fill("et-annet-passord");
  await expect(page.getByText(FEILTEKST)).toHaveCount(0);
});

test("tomme felt gir samme melding uten kall", async ({ page }) => {
  let kall = 0;
  page.on("request", (r) => {
    if (r.url().endsWith("/api/konto/logg-inn")) kall += 1;
  });
  await page.goto("/logg-inn");
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(FEILTEKST);
  await page.getByLabel("E-post").fill(nyEpost());
  await page.getByRole("main").getByRole("button", { name: "Logg inn" }).click();
  await expect(page.getByRole("main").getByRole("alert")).toContainText(FEILTEKST);
  expect(kall).toBe(0);
});

test("en adresse utenfor nettstedet i ?neste= gir Analyse", async ({ page }) => {
  const epost = nyEpost();
  await registrer(page, epost);
  await page.goto("/logg-inn?neste=" + encodeURIComponent("//ond.example/resultat"));
  await fyllUtOgLoggInn(page, epost, PASSORD);
  await expect(page).toHaveURL(/^https?:\/\/[^/]+\/$/);
});

test("fra Resultat: Logg inn → Opprett konto → registrering → innlogging ender på Resultat", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("list", { name: "Testpar" }).getByRole("button").first().click();
  await expect(page).toHaveURL(/\/resultat$/);
  const score = await page.getByRole("img", { name: /^Score \d+ av 100$/ }).getAttribute("aria-label");
  await settMerke(page);

  await meny(page).click();
  const lenke = menypanel(page).getByRole("link", { name: "Logg inn" });
  await expect(lenke).toHaveAttribute("href", "/logg-inn?neste=%2Fresultat");
  await lenke.click();
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);

  await page.getByRole("main").getByRole("link", { name: "Opprett konto" }).click();
  await expect(page).toHaveURL(/\/registrer\?neste=%2Fresultat$/);
  const epost = nyEpost();
  await page.getByLabel("E-post").fill(epost);
  await page.getByLabel("Passord").fill(PASSORD);
  await page.getByRole("checkbox", { name: "Jeg har lest dette og samtykker." }).check();
  await page.getByRole("button", { name: "Opprett konto" }).click();

  // Bekreftelsen fjerner `ny=1`, men `neste` blir stående.
  await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);
  await expect(page.getByText("Kontoen er opprettet. Logg inn.")).toBeVisible();
  await fyllUtOgLoggInn(page, epost, PASSORD);
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("img", { name: score! })).toBeVisible();
  await sammeSide(page);
});

test("innlogget på Logg inn: «Du er logget inn som …» og «Logg ut» i stedet for skjemaet", async ({ page }) => {
  const epost = nyEpost();
  await registrer(page, epost);
  await page.goto("/logg-inn");
  await fyllUtOgLoggInn(page, epost, PASSORD);
  await expect(page).toHaveURL(/\/$/);
  await page.goto("/logg-inn");
  await expect(page.getByText(`Du er logget inn som ${epost}.`)).toBeVisible();
  await expect(page.getByLabel("E-post")).toHaveCount(0);
  await page.getByRole("main").getByRole("button", { name: "Logg ut" }).click();
  await expect(page.getByLabel("E-post")).toBeVisible();
  expect((await page.request.get("/api/konto/meg")).status()).toBe(401);
});

test("feil ved utlogging: meldingen vises, «Logg ut» står, og siden byttes ikke", async ({ page }) => {
  const epost = nyEpost();
  await registrer(page, epost);
  await page.goto("/logg-inn");
  await fyllUtOgLoggInn(page, epost, PASSORD);
  await expect(page).toHaveURL(/\/$/);
  await page.goto("/slik-regnes-scoren");
  await page.route("**/api/konto/logg-ut", (rute) =>
    rute.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } }),
  );
  await meny(page).click();
  await menypanel(page).getByRole("button", { name: "Logg ut" }).click();
  await expect(menypanel(page).getByRole("alert")).toContainText(
    "Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt.",
  );
  await expect(menypanel(page).getByRole("button", { name: "Logg ut" })).toBeVisible();
  await expect(page).toHaveURL(/\/slik-regnes-scoren$/);

  // Feilen er borte når menyen åpnes igjen.
  await meny(page).click();
  await meny(page).click();
  await expect(menypanel(page).getByRole("alert")).toHaveCount(0);
});

test("feil hos tjeneren ved innlogging: feilkortet, feltene er ikke ugyldige, «Prøv igjen» sender på nytt", async ({
  page,
}) => {
  const epost = nyEpost();
  await registrer(page, epost);
  let kall = 0;
  await page.route("**/api/konto/logg-inn", async (rute) => {
    kall += 1;
    if (kall === 1) {
      await rute.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } });
    } else {
      await rute.continue();
    }
  });
  await page.goto("/logg-inn");
  await fyllUtOgLoggInn(page, epost, PASSORD);
  const kort = page.locator("#logg-inn-tilstand");
  await expect(kort).toContainText("Noe gikk galt hos oss. Ingenting er lagret. Prøv igjen om litt.");
  await expect(page.getByText(FEILTEKST)).toHaveCount(0);
  for (const felt of [page.getByLabel("E-post"), page.getByLabel("Passord")]) {
    await expect(felt).not.toHaveAttribute("aria-invalid", "true");
  }
  await kort.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page).toHaveURL(/\/$/);
  expect(kall).toBe(2);
});

test.describe("390 px", () => {
  test.use({ viewport: { width: 390, height: 844 } });

  test("resultatet i økten overlever innlogging via /logg-inn?neste=/resultat", async ({ page }) => {
    const epost = nyEpost();
    await registrer(page, epost);
    await page.goto("/");
    await page.getByRole("list", { name: "Testpar" }).getByRole("button").first().click();
    await expect(page).toHaveURL(/\/resultat$/);
    const ring = page.getByRole("img", { name: /^Score \d+ av 100$/ });
    await expect(ring).toBeVisible();
    const score = await ring.getAttribute("aria-label");
    const tittel = await page.locator("#innhold h1 + p").first().textContent();
    await settMerke(page);

    // «Logg inn» i fanelinjen tar med Resultat som mål.
    const fanelinje = page.getByRole("navigation", { name: "Fanelinje" });
    await expect(fanelinje.getByRole("listitem")).toHaveText(["Analyse", "Logg inn"]);
    await fanelinje.getByRole("link", { name: "Logg inn" }).click();
    await expect(page).toHaveURL(/\/logg-inn\?neste=%2Fresultat$/);

    await fyllUtOgLoggInn(page, epost, PASSORD);
    await expect(page).toHaveURL(/\/resultat$/);
    await expect(page.getByRole("img", { name: score! })).toBeVisible();
    await expect(page.locator("#innhold h1 + p").first()).toHaveText(tittel!);
    await sammeSide(page);

    // Innlogget: fanelinjen har «Analyse» og «Historikk» (Mine data kommer i story 4.6).
    await expect(fanelinje.getByRole("listitem")).toHaveText(["Analyse", "Historikk"]);
    await expect(fanelinje.getByRole("link", { name: "Analyse" })).toHaveAttribute("aria-current", "page");

    // Utlogging beholder også økten: tilbake til Resultat uten ny analyse.
    await meny(page).click();
    await menypanel(page).getByRole("button", { name: "Logg ut" }).click();
    await expect(page).toHaveURL(/\/$/);
    await expect(fanelinje.getByRole("listitem")).toHaveText(["Analyse", "Logg inn"]);
    await page.goBack();
    await expect(page).toHaveURL(/\/resultat$/);
    await expect(page.getByRole("img", { name: score! })).toBeVisible();
    await sammeSide(page);
  });
});
