import { expect, test } from "@playwright/test";

test("appen starter i demomodus", async ({ page, request }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Seksti-sju/);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "nb");

  // /api/status går gjennom Next.js (rewrites) til FastAPI.
  const svar = await request.get("/api/status");
  expect(svar.status()).toBe(200);
  const status = await svar.json();
  expect(status.demomodus).toBe(true);
  expect(status.modell).toBe("claude-haiku-5-5");
  expect(typeof status.prompt_versjon).toBe("string");
});

test("demomodus gir fem testpar uten fasit gjennom Next.js", async ({ request }) => {
  const svar = await request.get("/api/demo/testpar");
  expect(svar.status()).toBe(200);
  const testpar = await svar.json();
  expect(testpar.map((par: { id: string }) => par.id)).toEqual([
    "01-okonomi",
    "02-informatikk",
    "03-sykepleie",
    "04-ingenior",
    "05-laerer",
  ]);
  for (const par of testpar) {
    expect(Object.keys(par).sort()).toEqual(
      ["annonse", "cv", "fagfelt", "id", "sprak", "stillingstittel"],
    );
    expect(["nb", "en"]).toContain(par.sprak);
  }
});

test("ukjent API-rute følger feilkontrakten gjennom Next.js", async ({ request }) => {
  const svar = await request.get("/api/finnes-ikke");
  expect(svar.status()).toBe(404);
  expect(await svar.json()).toEqual({
    feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }],
  });
});
