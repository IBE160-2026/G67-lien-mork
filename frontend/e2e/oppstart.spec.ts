import { expect, test } from "@playwright/test";

test("appen starter i demomodus", async ({ page, request }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Seksti-sju/);
  await expect(page.getByRole("heading", { level: 1, name: "Seksti-sju" })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "nb");

  // /api/status går gjennom Next.js (rewrites) til FastAPI.
  const svar = await request.get("/api/status");
  expect(svar.status()).toBe(200);
  const status = await svar.json();
  expect(status.demomodus).toBe(true);
  expect(status.modell).toBe("claude-haiku-5-5");
  expect(typeof status.prompt_versjon).toBe("string");
});

test("ukjent API-rute følger feilkontrakten gjennom Next.js", async ({ request }) => {
  const svar = await request.get("/api/finnes-ikke");
  expect(svar.status()).toBe(404);
  expect(await svar.json()).toEqual({
    feil: [{ kode: "IKKE_FUNNET", felt: null, detaljer: null }],
  });
});
