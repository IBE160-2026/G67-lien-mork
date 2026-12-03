import { expect, test, type Page } from "@playwright/test";

// Story 2.4: last opp CV-en som PDF. Playwright kjører appen i demomodus; `/api/status`
// rutes til normal modus, mens `/api/cv/pdf` er den ekte backenden (lik i begge moduser).
// PDF-ene bygges her i testen, så ingen binærfiler må sjekkes inn.

const LINJER = ["Ingrid Solberg", "Bachelor i økonomi og administrasjon", "Excel, SQL og Power BI"];
const UTLEST = LINJER.join("\n");
const LEST_UT = "Dette leste vi ut av PDF-en. Rett det som er feil.";
const UGYLDIG = "Bare PDF-filer under 5 MB kan lastes opp.";
const UTEN_TEKST =
  "Fant ingen tekst i PDF-en. Den ser ut som et skannet bilde. Lim inn CV-en som tekst i stedet.";
const SKREVET = "Min CV som jeg har skrevet selv.";

/**
 * En gyldig PDF med én A4-side; linjene blir tekstlaget (Helvetica, WinAnsi). Uten linjer:
 * tom side. `fyll` legger inn omtrent så mange byte med kommentarlinjer etter hodet.
 */
function lagPdf(linjer: string[] = [], fyll = 0): Buffer {
  const streng = (t: string) => "(" + t.replace(/[\\()]/g, (c) => "\\" + c) + ")";
  const objekter = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>"];
  const side = "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842]";
  if (linjer.length > 0) {
    const innhold = `BT /F1 12 Tf 16 TL 72 770 Td ${linjer.map((l) => `${streng(l)} Tj`).join(" T* ")} ET`;
    objekter.push(
      `${side} /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>`,
      `<< /Length ${Buffer.byteLength(innhold, "latin1")} >>\nstream\n${innhold}\nendstream`,
      "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    );
  } else {
    objekter.push(`${side} >>`);
  }
  let ut = "%PDF-1.4\n";
  for (let igjen = fyll; igjen > 0; igjen -= 1024) ut += "%" + "x".repeat(Math.max(0, Math.min(1024, igjen) - 2)) + "\n";
  const posisjoner: number[] = [];
  objekter.forEach((objekt, i) => {
    posisjoner.push(Buffer.byteLength(ut, "latin1"));
    ut += `${i + 1} 0 obj\n${objekt}\nendobj\n`;
  });
  const xref = Buffer.byteLength(ut, "latin1");
  ut += `xref\n0 ${objekter.length + 1}\n0000000000 65535 f \n`;
  ut += posisjoner.map((p) => `${String(p).padStart(10, "0")} 00000 n \n`).join("");
  ut += `trailer\n<< /Size ${objekter.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(ut, "latin1");
}

const pdfFil = (navn = "cv.pdf", linjer = LINJER) => ({ name: navn, mimeType: "application/pdf", buffer: lagPdf(linjer) });

async function normalModus(page: Page) {
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
}

const cvFelt = (page: Page) => page.getByRole("textbox", { name: "CV", exact: true });
const lastOppKnapp = (page: Page) => page.getByRole("button", { name: "Last opp PDF" });
const filInput = (page: Page) => page.locator('input[type="file"]');

async function apne(page: Page) {
  await normalModus(page);
  await page.goto("/");
  await expect(cvFelt(page)).toBeVisible();
}

test("filfeltet: tekst, hjelp, knapp og skjult filvelger for PDF", async ({ page }) => {
  await apne(page);
  const sone = page.getByTestId("fil-slipp");
  await expect(sone).toContainText("Dra filen hit, eller velg den.");
  await expect(sone).toContainText("Bare PDF, under 5 MB.");
  await expect(lastOppKnapp(page)).toBeVisible();
  await expect(filInput(page)).toHaveAttribute("accept", "application/pdf");
  await expect(filInput(page)).toBeHidden();
  // Filfeltet står mellom hjelpeteksten og CV-feltet.
  const soneBunn = (await sone.boundingBox())!;
  expect(soneBunn.y + soneBunn.height).toBeLessThan((await cvFelt(page).boundingBox())!.y);
});

test("PDF med tekst: CV-feltet fylles, hjelpetekst og filrad med «Fjern», og teksten kan rettes før «Analyser»", async ({
  page,
}) => {
  await apne(page);
  const fil = pdfFil();
  const svar = page.waitForResponse("**/api/cv/pdf");
  await filInput(page).setInputFiles(fil);
  expect((await svar).status()).toBe(200);

  await expect(cvFelt(page)).toHaveValue(UTLEST);
  await expect(page.locator("#analyse-cv-merknad")).toHaveText(LEST_UT);
  await expect(cvFelt(page)).toHaveAttribute("aria-describedby", /analyse-cv-merknad/);
  const kb = Math.max(1, Math.round(fil.buffer.length / 1024));
  await expect(page.getByText(`cv.pdf · ${kb} kB`)).toBeVisible();
  await expect(page.getByRole("button", { name: "Fjern cv.pdf" })).toHaveText("Fjern");
  await expect(page.getByTestId("fil-slipp")).toHaveCount(0);

  // Studenten retter teksten, og «Analyser» sender den rettede teksten.
  const rettet = `${UTLEST}\nPower BI-sertifisering`;
  await cvFelt(page).fill(rettet);
  await page.getByRole("textbox", { name: "Stillingsannonse" }).fill("Vi søker en trainee i økonomi.");
  await page.route("**/api/analyse", (rute) =>
    rute.fulfill({ status: 422, json: { feil: [{ kode: "SPRAK_FOR_KORT", felt: "annonse", detaljer: null }] } }),
  );
  const foresporsel = page.waitForRequest("**/api/analyse");
  await page.getByRole("button", { name: "Analyser" }).click();
  expect((await foresporsel).postDataJSON()).toEqual({ cv: rettet, annonse: "Vi søker en trainee i økonomi." });

  // «Fjern» tar bort filraden og hjelpeteksten, men beholder teksten.
  await page.getByRole("button", { name: "Fjern cv.pdf" }).click();
  await expect(page.getByText(/cv\.pdf ·/)).toHaveCount(0);
  await expect(page.locator("#analyse-cv-merknad")).toHaveCount(0);
  await expect(cvFelt(page)).toHaveValue(rettet);
  await expect(lastOppKnapp(page)).toBeFocused();
});

test("tekstfil: feiltekst under filfeltet, og det som er skrevet i CV-feltet beholdes", async ({ page }) => {
  await apne(page);
  await cvFelt(page).fill(SKREVET);
  let kall = 0;
  page.on("request", (req) => {
    if (req.url().includes("/api/cv/pdf")) kall += 1;
  });
  await filInput(page).setInputFiles({ name: "cv.txt", mimeType: "text/plain", buffer: Buffer.from(UTLEST) });

  await expect(page.locator("#analyse-pdf-feil")).toHaveText(`✕${UGYLDIG}`);
  await expect(page.locator("#analyse-pdf-feil")).toHaveAttribute("role", "alert");
  await expect(lastOppKnapp(page)).toHaveAttribute("aria-describedby", /analyse-pdf-feil/);
  await expect(cvFelt(page)).toHaveValue(SKREVET);
  await expect(page.locator("#analyse-cv-merknad")).toHaveCount(0);
  // Forhåndssjekken stopper tekstfilen uten kall.
  expect(kall).toBe(0);
});

test("fil som utgir seg for å være PDF: tjeneren svarer PDF_UGYLDIG, og teksten beholdes", async ({ page }) => {
  await apne(page);
  await cvFelt(page).fill(SKREVET);
  const svar = page.waitForResponse("**/api/cv/pdf");
  await filInput(page).setInputFiles({ name: "cv.pdf", mimeType: "application/pdf", buffer: Buffer.from(UTLEST) });
  expect((await svar).status()).toBe(400);
  await expect(page.locator("#analyse-pdf-feil")).toHaveText(`✕${UGYLDIG}`);
  await expect(cvFelt(page)).toHaveValue(SKREVET);
});

test("skannet PDF: feilkort med «Lim inn som tekst» som flytter fokus til CV-feltet", async ({ page }) => {
  await apne(page);
  await cvFelt(page).fill(SKREVET);
  const svar = page.waitForResponse("**/api/cv/pdf");
  await filInput(page).setInputFiles(pdfFil("skannet.pdf", []));
  expect((await svar).status()).toBe(422);

  const kort = page.locator("#analyse-pdf-feil");
  await expect(kort).toHaveAttribute("role", "alert");
  await expect(kort).toContainText(UTEN_TEKST);
  await expect(cvFelt(page)).toHaveValue(SKREVET);
  await kort.getByRole("button", { name: "Lim inn som tekst" }).click();
  await expect(cvFelt(page)).toBeFocused();
  // Filfeltet er der fortsatt, så studenten kan prøve en annen fil.
  await expect(lastOppKnapp(page)).toBeVisible();
});

test("tastatur: Enter på «Last opp PDF» åpner filvelgeren", async ({ page }) => {
  await apne(page);
  await lastOppKnapp(page).focus();
  const velger = page.waitForEvent("filechooser");
  await page.keyboard.press("Enter");
  await (await velger).setFiles(pdfFil());
  await expect(cvFelt(page)).toHaveValue(UTLEST);

  await page.getByRole("button", { name: "Fjern cv.pdf" }).click();
  const velger2 = page.waitForEvent("filechooser");
  await page.keyboard.press("Space");
  await (await velger2).setFiles(pdfFil("ny.pdf"));
  await expect(page.getByText(/ny\.pdf ·/)).toBeVisible();
});

test("dra og slipp: kanten blir aktiv, og en sluppet PDF leses ut", async ({ page }) => {
  await apne(page);
  const sone = page.getByTestId("fil-slipp");
  const base64 = lagPdf(LINJER).toString("base64");
  const overforing = await page.evaluateHandle((b64) => {
    const dt = new DataTransfer();
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    dt.items.add(new File([bytes], "sluppet.pdf", { type: "application/pdf" }));
    return dt;
  }, base64);

  await sone.dispatchEvent("dragenter", { dataTransfer: overforing });
  await sone.dispatchEvent("dragover", { dataTransfer: overforing });
  await expect(sone).toHaveAttribute("data-aktiv", "true");
  await sone.dispatchEvent("drop", { dataTransfer: overforing });
  await expect(cvFelt(page)).toHaveValue(UTLEST);
  await expect(page.getByText(/sluppet\.pdf ·/)).toBeVisible();
});

test("en PDF på nesten 5 MB går gjennom Next.js til backenden og leses ut", async ({ page }) => {
  await apne(page);
  const stor = lagPdf(LINJER, 5 * 1024 * 1024 - 4096);
  expect(stor.length).toBeGreaterThan(5 * 1024 * 1024 - 4096);
  expect(stor.length).toBeLessThanOrEqual(5 * 1024 * 1024);
  const svar = page.waitForResponse("**/api/cv/pdf");
  await filInput(page).setInputFiles({ name: "stor.pdf", mimeType: "application/pdf", buffer: stor });
  expect((await svar).status()).toBe(200);
  await expect(cvFelt(page)).toHaveValue(UTLEST);
  await expect(page.getByText(/stor\.pdf · 5 MB/)).toBeVisible();
});

test("etter opplasting får «Fjern» fokus, og statusområdet melder at CV-en er fylt inn", async ({ page }) => {
  await apne(page);
  await filInput(page).setInputFiles(pdfFil());
  await expect(page.getByRole("button", { name: "Fjern cv.pdf" })).toBeFocused();
  await expect(page.getByRole("status").filter({ hasText: "CV-en er fylt inn fra PDF-en." })).toHaveCount(1);
});

test("mens PDF-en leses: «Analyser» venter, CV-feltet er skrivebeskyttet, og ingen analyse sendes", async ({ page }) => {
  await apne(page);
  await page.getByRole("textbox", { name: "Stillingsannonse" }).fill("Vi søker en trainee i økonomi.");
  await cvFelt(page).fill(SKREVET);
  let slipp = () => {};
  const sluppet = new Promise<void>((r) => (slipp = r));
  await page.route("**/api/cv/pdf", async (rute) => {
    await sluppet;
    await rute.continue();
  });
  let analyser = 0;
  page.on("request", (req) => {
    if (req.url().includes("/api/analyse")) analyser += 1;
  });
  await filInput(page).setInputFiles(pdfFil());

  const knapp = page.getByRole("button", { name: "Venter på PDF-en…" });
  await expect(knapp).toHaveAttribute("aria-disabled", "true");
  await expect(lastOppKnapp(page)).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Leser PDF-en…" })).toBeVisible();
  await expect(cvFelt(page)).toHaveAttribute("readonly", "");
  await knapp.click({ force: true });
  expect(analyser).toBe(0);

  slipp();
  await expect(cvFelt(page)).toHaveValue(UTLEST);
  await expect(cvFelt(page)).not.toHaveAttribute("readonly", "");
  await expect(page.getByRole("button", { name: "Analyser" })).not.toHaveAttribute("aria-disabled", "true");
  expect(analyser).toBe(0);
});

test("PDF-feil forsvinner når studenten skriver i CV-feltet", async ({ page }) => {
  await apne(page);
  await filInput(page).setInputFiles({ name: "cv.txt", mimeType: "text/plain", buffer: Buffer.from("x") });
  await expect(page.locator("#analyse-pdf-feil")).toHaveText(`✕${UGYLDIG}`);
  await cvFelt(page).fill(SKREVET);
  await expect(page.locator("#analyse-pdf-feil")).toHaveCount(0);

  await filInput(page).setInputFiles(pdfFil("skannet.pdf", []));
  await expect(page.locator("#analyse-pdf-feil")).toContainText(UTEN_TEKST);
  await cvFelt(page).fill(`${SKREVET} Mer.`);
  await expect(page.locator("#analyse-pdf-feil")).toHaveCount(0);
});

test("tømmes CV-feltet, forsvinner filraden og merknaden", async ({ page }) => {
  await apne(page);
  await filInput(page).setInputFiles(pdfFil());
  await expect(page.locator("#analyse-cv-merknad")).toBeVisible();
  await cvFelt(page).fill("");
  await expect(page.locator("#analyse-cv-merknad")).toHaveCount(0);
  await expect(page.getByText(/cv\.pdf ·/)).toHaveCount(0);
  await expect(lastOppKnapp(page)).toBeVisible();
  await cvFelt(page).fill(SKREVET);
  await expect(page.getByText(/cv\.pdf ·/)).toHaveCount(0);
});

async function overforing(page: Page, navn: string[]) {
  const base64 = lagPdf(LINJER).toString("base64");
  return page.evaluateHandle(
    ({ b64, navn }) => {
      const dt = new DataTransfer();
      const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
      for (const n of navn) dt.items.add(new File([bytes], n, { type: "application/pdf" }));
      return dt;
    },
    { b64: base64, navn },
  );
}

test("flere filer sluppet samtidig: ingen brukes, og PDF_UGYLDIG-teksten vises", async ({ page }) => {
  await apne(page);
  await cvFelt(page).fill(SKREVET);
  let kall = 0;
  page.on("request", (req) => {
    if (req.url().includes("/api/cv/pdf")) kall += 1;
  });
  await page.getByTestId("fil-slipp").dispatchEvent("drop", { dataTransfer: await overforing(page, ["a.pdf", "b.pdf"]) });
  await expect(page.locator("#analyse-pdf-feil")).toHaveText(`✕${UGYLDIG}`);
  await expect(cvFelt(page)).toHaveValue(SKREVET);
  expect(kall).toBe(0);
});

test("en fil sluppet utenfor feltet åpnes ikke i nettleseren", async ({ page }) => {
  await apne(page);
  const dt = await overforing(page, ["cv.pdf"]);
  const hindret = await page.evaluate(
    (dt) =>
      ["dragover", "drop"].map((type) => {
        const e = new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true });
        document.querySelector("h1")!.dispatchEvent(e);
        return e.defaultPrevented;
      }),
    dt,
  );
  expect(hindret).toEqual([true, true]);
  await expect(page).toHaveURL(/\/$/);
});

test("filfeltet og filraden har ingen sideveis rulling på 375 px", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await apne(page);
  await filInput(page).setInputFiles(pdfFil("et-veldig-langt-filnavn-uten-mellomrom-for-cv-en-til-ingrid-solberg.pdf"));
  await expect(page.locator("#analyse-cv-merknad")).toBeVisible();
  const bredder = await page.evaluate(() => ({
    rull: document.documentElement.scrollWidth,
    synlig: document.documentElement.clientWidth,
  }));
  expect(bredder.rull).toBeLessThanOrEqual(bredder.synlig);
});
