import { expect, test, type Page } from "@playwright/test";

const OVERSKRIFT = "Slik treffer CV-en din annonsen";
const FA_NOKKELORD = "Annonsen har få konkrete krav. Her er de vi fant.";
const INGEN_GAP = "Alle nøkkelordene fra stillingsannonsen er funnet i CV-en.";
const IKKE_FUNNET_TEKST = "Verken nøkkelordet eller noe synonym står i CV-en.";

type Klassifisering = "treff" | "delvis_treff" | "ikke_funnet";
interface Sitat {
  deler: { tekst: string; uthevet: boolean }[];
}
interface Nokkelord {
  indeks: number;
  tekst: string;
  klassifisering: Klassifisering;
  sitat: Sitat | null;
  synonym: string | null;
  annonse_sitat: Sitat | null;
}
interface Resultat {
  sprak: "nb" | "en";
  stillingstittel: string;
  score: number;
  nokkelord: Nokkelord[];
  fordeling: Record<Klassifisering, number>;
  gap: number[];
  merknader: string[];
}

const NAVN: Record<Klassifisering, string> = {
  treff: "Treff",
  delvis_treff: "Delvis treff",
  ikke_funnet: "Ikke funnet",
};

function testparKnapp(page: Page, fagfelt: string) {
  return page.getByRole("list", { name: "Testpar" }).getByRole("button", { name: new RegExp(fagfelt) });
}

function gruppe(page: Page, status: Klassifisering) {
  return page.locator(`details[data-status="${status}"]`);
}

/**
 * Velger et testpar og venter på Resultat. `endre` kan bytte ut svaret fra API-et
 * (f.eks. uten gap); resultatet som ble vist, returneres.
 */
async function analyser(
  page: Page,
  fagfelt: string,
  endre?: (resultat: Resultat) => Resultat,
): Promise<Resultat> {
  let vist: Resultat | null = null;
  await page.route("**/api/analyse", async (rute) => {
    const svar = await rute.fetch();
    const resultat = (await svar.json()) as Resultat;
    vist = endre ? endre(resultat) : resultat;
    await rute.fulfill({ response: svar, json: vist });
  });
  await page.goto("/");
  await testparKnapp(page, fagfelt).click();
  await expect(page).toHaveURL(/\/resultat$/);
  await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeVisible();
  await page.unroute("**/api/analyse");
  expect(vist).not.toBeNull();
  return vist!;
}

async function ingenSideveisRulling(page: Page) {
  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
}

test("alle fem par: score, fliser og grupper følger API-svaret, uten sideveis rulling på 375 px", async ({
  page,
}) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  const testpar: { fagfelt: string }[] = await (await page.request.get("/api/demo/testpar")).json();
  expect(testpar).toHaveLength(5);

  for (const par of testpar) {
    const resultat = await analyser(page, par.fagfelt);
    await expect(page.getByRole("img", { name: `Score ${resultat.score} av 100` })).toBeVisible();

    const fliser = page.getByRole("list", { name: "Fordeling" }).getByRole("listitem");
    await expect(fliser).toHaveCount(3);
    const statuser: Klassifisering[] = ["treff", "delvis_treff", "ikke_funnet"];
    for (const [i, status] of statuser.entries()) {
      await expect(fliser.nth(i)).toContainText(String(resultat.fordeling[status]));
      await expect(fliser.nth(i)).toContainText(NAVN[status]);

      const antall = resultat.fordeling[status];
      if (antall === 0) {
        await expect(gruppe(page, status)).toHaveCount(0);
      } else {
        await expect(gruppe(page, status).locator("summary")).toContainText(`${NAVN[status]} · ${antall}`);
        await expect(gruppe(page, status).getByRole("listitem")).toHaveCount(
          resultat.nokkelord.filter((ord) => ord.klassifisering === status).length,
        );
      }
    }
    // Tre fliser i én rad.
    const topper = await fliser.evaluateAll((li) => li.map((el) => el.getBoundingClientRect().top));
    expect(new Set(topper).size).toBe(1);

    await expect(page.locator("section[aria-labelledby=gapanalyse-tittel] ol > li")).toHaveCount(
      resultat.gap.length,
    );
    await ingenSideveisRulling(page);
  }
});

test("Økonomi: ring, fliser, grupper og gapanalyse følger API-svaret", async ({ page }) => {
  // Tallene kommer fra de ekte, ferdiginnspilte svarene (story 2.2), ikke fra fasiten.
  const resultat = await analyser(page, "Økonomi");
  const { treff, delvis_treff, ikke_funnet } = resultat.fordeling;
  await expect(page.getByRole("img", { name: `Score ${resultat.score} av 100` })).toBeVisible();
  await expect(page.getByText(resultat.stillingstittel)).toBeVisible();

  const fliser = page.getByRole("list", { name: "Fordeling" }).getByRole("listitem");
  await expect(fliser.nth(0)).toHaveText(new RegExp(`^${treff}\\s*✓ Treff$`));
  await expect(fliser.nth(1)).toHaveText(new RegExp(`^${delvis_treff}\\s*◐ Delvis treff$`));
  await expect(fliser.nth(2)).toHaveText(new RegExp(`^${ikke_funnet}\\s*✕ Ikke funnet$`));

  // Forankret i begge ender, så «Treff · 1» ikke godtas når det står «Treff · 15».
  await expect(gruppe(page, "treff").locator("summary h3")).toHaveText(new RegExp(`^Treff · ${treff}$`));
  await expect(gruppe(page, "delvis_treff").locator("summary h3")).toHaveText(
    new RegExp(`^Delvis treff · ${delvis_treff}$`),
  );
  await expect(gruppe(page, "ikke_funnet").locator("summary h3")).toHaveText(
    new RegExp(`^Ikke funnet · ${ikke_funnet}$`),
  );
  for (const status of ["treff", "delvis_treff", "ikke_funnet"] as const) {
    await expect(gruppe(page, status)).toHaveAttribute("open", "");
  }

  // KI ved nøkkelordene, Kode ved score og fliser, ingen forklaringsboks.
  const nokkelordSeksjon = page.getByRole("region", { name: "Nøkkelord fra annonsen" });
  await expect(nokkelordSeksjon.getByText("Laget av språkmodellen (KI)")).toHaveCount(1);
  await expect(page.getByText("Regnet ut av vanlig kode")).toHaveCount(2);
  await expect(page.getByText(FA_NOKKELORD)).toHaveCount(0);

  // Ikke funnet-kort har den faste teksten og intet sitat.
  const budsjettering = gruppe(page, "ikke_funnet").getByRole("listitem").filter({ hasText: /budsjettering/i });
  await expect(budsjettering).toContainText(IKKE_FUNNET_TEKST);
  await expect(budsjettering.locator("mark")).toHaveCount(0);

  // Treff-kort: sitatet i «» med treffordet uthevet.
  const regnskap = gruppe(page, "treff").getByRole("listitem").filter({ has: page.getByRole("heading", { name: "regnskap" }) });
  await expect(regnskap).toContainText("✓ Treff");
  await expect(regnskap.locator("mark")).toHaveText("regnskap");

  const gap = page.locator("section[aria-labelledby=gapanalyse-tittel]");
  await expect(gap.getByRole("heading", { level: 2, name: "Gapanalyse: dette mangler i CV-en" })).toBeVisible();
  const linjer = gap.locator("ol > li");
  const gapTekster = resultat.gap.map((i) => resultat.nokkelord[i].tekst);
  await expect(linjer).toHaveCount(gapTekster.length);
  for (const [i, tekst] of gapTekster.entries()) {
    await expect(linjer.nth(i)).toContainText(tekst);
    await expect(linjer.nth(i)).toContainText("Annonsen: «");
  }
  // Gap som fasiten krever, er med (SM-1 sjekkes fullt ut i backend-testene).
  expect(gapTekster.map((tekst) => tekst.toLowerCase())).toEqual(
    expect.arrayContaining(["budsjettering", "sql"]),
  );
  await expect(page.getByText(INGEN_GAP)).toHaveCount(0);
});

test("Delvis treff-kortet viser merke, uthevet synonym i sitatet og synonymet", async ({ page }) => {
  await analyser(page, "Økonomi");
  const kort = gruppe(page, "delvis_treff").getByRole("listitem");
  await expect(kort).toHaveCount(1);
  await expect(kort.getByRole("heading", { level: 4 })).toHaveText("Microsoft Excel");
  await expect(kort).toContainText("◐ Delvis treff");
  const mark = kort.locator("mark");
  await expect(mark).toHaveText("Excel");
  const stil = await mark.evaluate((el) => {
    const s = getComputedStyle(el);
    return {
      vekt: s.fontWeight,
      bakgrunn: s.backgroundColor,
      strek: s.textDecorationLine,
      tykkelse: s.textDecorationThickness,
      bryt: getComputedStyle(el.parentElement!).overflowWrap,
    };
  });
  expect(stil).toEqual({
    vekt: "900",
    bakgrunn: "rgba(0, 0, 0, 0)",
    strek: "underline",
    tykkelse: "2px",
    bryt: "anywhere",
  });
  await expect(kort).toContainText("«");
  await expect(kort).toContainText("Synonym: «Excel»");
});

test("Informatikk (engelsk): nøkkelord, sitater, synonymer og annonseutdrag har lang=en", async ({ page }) => {
  const resultat = await analyser(page, "Informatikk");
  expect(resultat.sprak).toBe("en");
  await expect(page.locator("html")).toHaveAttribute("lang", "nb");
  await expect(page.getByRole("heading", { level: 1 })).not.toHaveAttribute("lang", /.+/);

  const overskrifter = page.locator("details li h4");
  await expect(overskrifter).toHaveCount(resultat.nokkelord.length);
  for (const h4 of await overskrifter.all()) {
    await expect(h4).toHaveAttribute("lang", "en");
  }
  for (const mark of await page.locator("details mark").all()) {
    await expect(mark.locator("xpath=ancestor::*[@lang][1]")).toHaveAttribute("lang", "en");
  }
  const synonym = gruppe(page, "delvis_treff").locator("p", { hasText: "Synonym:" }).locator("span[lang]");
  await expect(synonym).toHaveText("JS");
  await expect(synonym).toHaveAttribute("lang", "en");

  const linjer = page.locator("section[aria-labelledby=gapanalyse-tittel] ol > li");
  await expect(linjer).toHaveCount(resultat.gap.length);
  for (const linje of await linjer.all()) {
    const merket = linje.locator("[lang]");
    expect(await merket.count()).toBeGreaterThanOrEqual(1);
    for (const del of await merket.all()) await expect(del).toHaveAttribute("lang", "en");
  }
  // Grensesnittet er fortsatt norsk.
  await expect(page.getByText("Nøkkelord fra annonsen")).toBeVisible();
  await expect(page.getByRole("button", { name: "Kopier gapanalysen" })).toBeVisible();
});

test("uten gap: suksesskortet i stedet for gaplisten, og Ikke funnet-gruppen er skjult", async ({ page }) => {
  await analyser(page, "Økonomi", (r) => ({
    ...r,
    nokkelord: r.nokkelord.filter((ord) => ord.klassifisering !== "ikke_funnet"),
    fordeling: { ...r.fordeling, ikke_funnet: 0 },
    gap: [],
  }));
  await expect(page.getByText(INGEN_GAP)).toBeVisible();
  await expect(page.getByText("Ingen gap.")).toBeVisible();
  await expect(page.getByRole("heading", { name: "Gapanalyse: dette mangler i CV-en" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Kopier gapanalysen" })).toHaveCount(0);
  await expect(gruppe(page, "ikke_funnet")).toHaveCount(0);
  await expect(gruppe(page, "treff")).toHaveCount(1);
  await expect(page.getByRole("list", { name: "Fordeling" }).getByRole("listitem").nth(2)).toContainText("0");
});

test("få nøkkelord: FA_NOKKELORD-teksten står over nøkkelordene", async ({ page }) => {
  await analyser(page, "Økonomi", (r) => ({ ...r, merknader: ["FA_NOKKELORD"] }));
  const tekst = page.getByText(FA_NOKKELORD);
  await expect(tekst).toBeVisible();
  const [tekstTopp, gruppeTopp] = await Promise.all([
    tekst.evaluate((el) => el.getBoundingClientRect().top),
    gruppe(page, "treff").evaluate((el) => el.getBoundingClientRect().top),
  ]);
  expect(tekstTopp).toBeLessThan(gruppeTopp);
});

test("«Kopier gapanalysen» gir ren nummerert tekst og «Kopiert» i to sekunder", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  const resultat = await analyser(page, "Økonomi");
  const knapp = page.getByRole("button", { name: "Kopier gapanalysen" });
  await knapp.click();
  const kopiert = page.getByRole("button", { name: "Kopiert" });
  await expect(kopiert).toBeVisible();
  await expect(page.getByRole("status").filter({ hasText: "Kopiert" })).toHaveCount(1);

  const tekst = await page.evaluate(() => navigator.clipboard.readText());
  // Utklippstavlen i Windows gir linjeskift tilbake som \r\n.
  const linjer = tekst.split(/\r?\n/);
  expect(linjer).toHaveLength(resultat.gap.length);
  const gapTekster = resultat.gap.map((i) => resultat.nokkelord[i].tekst);
  for (const [i, tekst] of gapTekster.entries()) {
    expect(linjer[i].startsWith(`${i + 1}. ${tekst} – Annonsen: «`)).toBe(true);
    expect(linjer[i]).toMatch(/»$/);
  }
  expect(tekst).not.toMatch(/[<>]/);

  await expect(page.getByRole("button", { name: "Kopier gapanalysen" })).toBeVisible({ timeout: 3500 });
});

test("feil i utklippstavlen: etiketten er uendret og siden virker", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: () => Promise.reject(new Error("nektet")) },
      configurable: true,
    });
  });
  const feil: string[] = [];
  page.on("pageerror", (e) => feil.push(e.message));
  await analyser(page, "Økonomi");
  const knapp = page.getByRole("button", { name: "Kopier gapanalysen" });
  await knapp.click();
  await page.waitForTimeout(300);
  await expect(knapp).toHaveText("Kopier gapanalysen");
  await expect(page.getByRole("button", { name: "Kopiert" })).toHaveCount(0);
  await expect(page.getByRole("heading", { level: 1, name: OVERSKRIFT })).toBeVisible();
  expect(feil).toEqual([]);
});

test("gruppene kan lukkes og åpnes med tastaturet", async ({ page }) => {
  await analyser(page, "Økonomi");
  const treff = gruppe(page, "treff");
  await treff.locator("summary").focus();
  await page.keyboard.press("Enter");
  await expect(treff).not.toHaveAttribute("open", "");
  await expect(treff.getByRole("listitem").first()).toBeHidden();
  await page.keyboard.press("Space");
  await expect(treff).toHaveAttribute("open", "");
  const boks = await treff.locator("summary").boundingBox();
  expect(boks!.height).toBeGreaterThanOrEqual(44);
});

async function treffKortTopper(page: Page) {
  const kort = gruppe(page, "treff").getByRole("listitem");
  return Promise.all([0, 1].map((i) => kort.nth(i).evaluate((el) => el.getBoundingClientRect().top)));
}

test("nøkkelordkortene ligger i to kolonner på 1280 px og i én på 390 px", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await analyser(page, "Økonomi");
  const [forste, andre] = await treffKortTopper(page);
  expect(andre).toBe(forste);

  await page.setViewportSize({ width: 390, height: 900 });
  const [forsteSmal, andreSmal] = await treffKortTopper(page);
  expect(andreSmal).toBeGreaterThan(forsteSmal);
});

test("overskriftene: h2 for nøkkelord, h3 for gruppene i summary, h4 for nøkkelordene", async ({ page }) => {
  const resultat = await analyser(page, "Økonomi");
  const treff = resultat.fordeling.treff;
  await expect(gruppe(page, "treff").locator("summary h3")).toHaveText(`Treff · ${treff}`);
  await expect(page.getByRole("heading", { level: 3 })).toHaveCount(3);
  await expect(gruppe(page, "treff").getByRole("heading", { level: 4 })).toHaveCount(treff);
});

test("sitater og annonseutdrag starter etter listemerket", async ({ page }) => {
  const resultat = await analyser(page, "Økonomi");
  // Innspillingen må ha minst ett gap, og det første må ha et annonseutdrag.
  expect(resultat.gap.length).toBeGreaterThan(0);
  const forsteGap = resultat.nokkelord[resultat.gap[0]];
  expect(forsteGap.annonse_sitat).not.toBeNull();
  const utdrag = forsteGap.annonse_sitat!.deler.map((del) => del.tekst).join("");
  // Annonselinjen er et listepunkt («- …»); utdraget tar ikke med listemerket.
  expect(utdrag).not.toMatch(/^[-•*]\s/);
  const regnskap = gruppe(page, "treff").getByRole("listitem").filter({ has: page.getByRole("heading", { name: "regnskap" }) });
  await expect(regnskap.locator("p").first()).toHaveText(/^«Relevante emner: /);
  await expect(page.locator("section[aria-labelledby=gapanalyse-tittel] ol > li").first()).toContainText(
    `Annonsen: «${utdrag}»`,
  );
});

test("Informatikk: JavaScript siterer «JS»-linjen, og CI/CD har annonseutdrag", async ({ page }) => {
  await analyser(page, "Informatikk");
  const javascript = gruppe(page, "delvis_treff").getByRole("listitem");
  await expect(javascript.locator("mark")).toHaveText("JS");
  await expect(javascript.locator("p").first()).toHaveText("«Python, JS, HTML, CSS»");
  const cicd = page.locator("section[aria-labelledby=gapanalyse-tittel] ol > li").filter({ has: page.getByText("CI/CD", { exact: true }) });
  await expect(cicd).toContainText("Annonsen: «");
});
