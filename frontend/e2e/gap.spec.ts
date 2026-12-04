import { expect, test, type Page } from "@playwright/test";

// Story 4.5: tilbakevendende gap i Historikk (FR-21) i demomodus. Testparene deler ingen
// gap med hverandre, så «går igjen» lages ved å lagre samme testpar to ganger; rekkefølge,
// engelsk tekst og feil prøves med et omdirigert svar fra `GET /api/gap`.

const PASSORD = "hemmelig-passord-42";
const FOR_FA = "Gap som går igjen vises her når du har lagret to analyser.";
const INGEN = "Ingen gap går igjen ennå.";

let teller = 0;

async function innlogget(page: Page) {
  teller += 1;
  const epost = `gap${Date.now()}-${teller}@eksempel.no`;
  expect((await page.request.post("/api/konto", { data: { epost, passord: PASSORD, samtykke: true } })).status()).toBe(201);
  expect((await page.request.post("/api/konto/logg-inn", { data: { epost, passord: PASSORD } })).status()).toBe(200);
}

interface Testpar {
  id: string;
  cv: string;
  annonse: string;
}

interface Analyse {
  nokkelord: { tekst: string; klassifisering: string }[];
  nokkelord_token: string;
}

/**
 * Analyserer og lagrer et testpar gjennom API-et, som «Lagre» gjør (samme cookie); gir
 * analysesvaret.
 */
async function lagre(page: Page, id: string, navn: string): Promise<Analyse> {
  const alle = (await (await page.request.get("/api/demo/testpar")).json()) as Testpar[];
  const par = alle.find((p) => p.id === id);
  if (!par) throw new Error(`fant ikke testparet ${id}`);
  const analyse = (await (await page.request.post("/api/analyse", { data: { cv: par.cv, annonse: par.annonse } })).json()) as Analyse;
  const svar = await page.request.post("/api/analyser", {
    data: {
      navn,
      cv: par.cv,
      annonse: par.annonse,
      nokkelord: analyse.nokkelord.map((n) => n.tekst),
      nokkelord_token: analyse.nokkelord_token,
    },
  });
  expect(svar.status()).toBe(201);
  return analyse;
}

const antallIkkeFunnet = (analyse: Analyse) =>
  analyse.nokkelord.filter((n) => n.klassifisering === "ikke_funnet").length;

const seksjon = (page: Page) => page.getByRole("region", { name: "Gap som går igjen" });
const gapliste = (page: Page) => page.getByRole("list", { name: "Gap som går igjen" }).getByRole("listitem");

async function apneHistorikk(page: Page) {
  await page.goto("/historikk");
  await expect(page.getByRole("heading", { level: 1, name: "Historikk" })).toBeVisible();
}

test("færre enn to lagrede analyser viser forklaringen", async ({ page }) => {
  await innlogget(page);
  await apneHistorikk(page);
  await expect(seksjon(page).getByRole("heading", { level: 2, name: "Gap som går igjen" })).toBeVisible();
  await expect(seksjon(page).getByText(FOR_FA, { exact: true })).toBeVisible();

  await lagre(page, "01-okonomi", "Trainee økonomi");
  await apneHistorikk(page);
  await expect(page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem")).toHaveCount(1);
  await expect(seksjon(page).getByText(FOR_FA, { exact: true })).toBeVisible();
  await expect(gapliste(page)).toHaveCount(0);
});

test("to analyser uten felles gap viser «Ingen gap går igjen ennå.»", async ({ page }) => {
  await innlogget(page);
  await lagre(page, "01-okonomi", "Trainee økonomi");
  await lagre(page, "03-sykepleie", "Sykepleier");
  await apneHistorikk(page);
  await expect(seksjon(page).getByText(INGEN, { exact: true })).toBeVisible();
  await expect(seksjon(page).getByText(FOR_FA)).toHaveCount(0);
});

test("et gap som går igjen vises med antall, bare innen samme språk", async ({ page }) => {
  await innlogget(page);
  const okonomi = await lagre(page, "01-okonomi", "Første");
  await lagre(page, "03-sykepleie", "Sykepleier");
  await lagre(page, "02-informatikk", "Engelsk");
  await lagre(page, "01-okonomi", "Andre");

  const svar = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/gap");
  await apneHistorikk(page);
  expect((await svar).status()).toBe(200);
  // Tre norske analyser; den engelske telles ikke med i «av».
  await expect(gapliste(page).filter({ hasText: /^SQL:/ })).toHaveText("SQL: Ikke funnet i 2 av 3 analyser");
  // Hvert Ikke funnet-nøkkelord i økonomi-analysen går igjen.
  await expect(gapliste(page)).toHaveCount(antallIkkeFunnet(okonomi));
  for (const tekst of await gapliste(page).allTextContents()) {
    expect(tekst).toMatch(/: Ikke funnet i 2 av 3 analyser$/);
  }
});

test("listen vises i rekkefølgen fra tjeneren, med lang=en på engelske nøkkelord", async ({ page }) => {
  await innlogget(page);
  await lagre(page, "01-okonomi", "Første");
  await lagre(page, "02-informatikk", "Andre");
  await page.route("/api/gap", (route) =>
    route.fulfill({
      json: {
        gap: [
          { tekst: "SQL", sprak: "nb", antall: 3, av: 5 },
          { tekst: "unit testing", sprak: "en", antall: 2, av: 2 },
          { tekst: "Power BI", sprak: "nb", antall: 2, av: 5 },
        ],
      },
    }),
  );
  await apneHistorikk(page);
  await expect(gapliste(page)).toHaveText([
    "SQL: Ikke funnet i 3 av 5 analyser",
    "unit testing: Ikke funnet i 2 av 2 analyser",
    "Power BI: Ikke funnet i 2 av 5 analyser",
  ]);
  await expect(gapliste(page).nth(1).locator("[lang='en']")).toHaveText("unit testing");
  await expect(gapliste(page).nth(0).locator("[lang]")).toHaveCount(0);
});

test("feil ved henting av gapene gir «Prøv igjen» uten å miste listen", async ({ page }) => {
  await innlogget(page);
  await lagre(page, "01-okonomi", "Første");
  await lagre(page, "01-okonomi", "Andre");
  let forsok = 0;
  await page.route("/api/gap", async (route) => {
    forsok += 1;
    if (forsok === 1) {
      await route.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } });
    } else {
      await route.continue();
    }
  });
  await apneHistorikk(page);
  await expect(page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem")).toHaveCount(2);
  await seksjon(page).getByRole("button", { name: "Prøv igjen" }).click();
  await expect(gapliste(page).filter({ hasText: /^SQL:/ })).toHaveText("SQL: Ikke funnet i 2 av 2 analyser");
});

test("feil i listen og «Prøv igjen» henter gapene etterpå", async ({ page }) => {
  await innlogget(page);
  await lagre(page, "01-okonomi", "Første");
  await lagre(page, "01-okonomi", "Andre");
  let forsok = 0;
  await page.route("/api/analyser", async (route) => {
    forsok += 1;
    if (forsok === 1) {
      await route.fulfill({ status: 500, json: { feil: [{ kode: "INTERN_FEIL", felt: null, detaljer: null }] } });
    } else {
      await route.continue();
    }
  });
  const gapKall: string[] = [];
  page.on("request", (r) => {
    if (new URL(r.url()).pathname === "/api/gap") gapKall.push(r.url());
  });
  await apneHistorikk(page);
  await page.getByRole("button", { name: "Prøv igjen" }).click();
  await expect(page.getByRole("list", { name: "Lagrede analyser" }).getByRole("listitem")).toHaveCount(2);
  await expect(gapliste(page).filter({ hasText: /^SQL:/ })).toHaveText("SQL: Ikke funnet i 2 av 2 analyser");
  await expect(seksjon(page).getByText("Henter gapene…")).toHaveCount(0);
  expect(gapKall).toHaveLength(1);
});

test("med færre enn to analyser hentes gapene ikke", async ({ page }) => {
  await innlogget(page);
  await lagre(page, "01-okonomi", "Første");
  const gapKall: string[] = [];
  page.on("request", (r) => {
    if (new URL(r.url()).pathname === "/api/gap") gapKall.push(r.url());
  });
  const liste = page.waitForResponse((r) => new URL(r.url()).pathname === "/api/analyser");
  await apneHistorikk(page);
  await liste;
  await expect(seksjon(page).getByText(FOR_FA, { exact: true })).toBeVisible();
  expect(gapKall).toHaveLength(0);
});
