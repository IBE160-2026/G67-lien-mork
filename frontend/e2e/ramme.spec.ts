import { expect, test } from "@playwright/test";

const BANNERTEKST = "Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.";

test("demobanneret står over toppfeltet og kan ikke lukkes", async ({ page }) => {
  await page.goto("/");
  const banner = page.getByRole("status").filter({ hasText: BANNERTEKST });
  await expect(banner).toBeVisible();
  await expect(page.getByText(BANNERTEKST, { exact: true })).toBeVisible();
  await expect(banner.getByRole("button")).toHaveCount(0);

  const bannerBoks = await banner.boundingBox();
  const toppfeltBoks = await page.locator("header").boundingBox();
  expect(bannerBoks && toppfeltBoks && bannerBoks.y + bannerBoks.height <= toppfeltBoks.y).toBe(
    true,
  );
});

test("Meny åpnes med tastatur, Esc lukker og gir fokus tilbake", async ({ page }) => {
  await page.goto("/");
  const meny = page.getByRole("button", { name: "Meny" });
  await expect(meny).toHaveAttribute("aria-expanded", "false");

  await meny.focus();
  await page.keyboard.press("Enter");
  await expect(meny).toHaveAttribute("aria-expanded", "true");
  const panel = page.locator(`#${await meny.getAttribute("aria-controls")}`);
  await expect(panel).toBeVisible();
  const utseende = panel.getByRole("group", { name: "Utseende" });
  await expect(utseende.getByRole("radio")).toHaveCount(3);
  for (const navn of ["Følg enheten", "Lys", "Mørk"]) {
    await expect(utseende.getByRole("radio", { name: navn })).toBeVisible();
  }
  await expect(utseende.getByRole("radio", { name: "Følg enheten" })).toBeChecked();

  // Fokus inn i panelet (ingen fokusfelle): først lenken, så Utseende. Så Esc.
  await page.keyboard.press("Tab");
  await expect(panel.getByRole("link", { name: "Slik regnes scoren" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(utseende.getByRole("radio", { name: "Følg enheten" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(panel).toBeHidden();
  await expect(meny).toHaveAttribute("aria-expanded", "false");
  await expect(meny).toBeFocused();

  // Mellomrom åpner også; klikk utenfor lukker.
  await page.keyboard.press("Space");
  await expect(panel).toBeVisible();
  await page.getByRole("heading", { level: 1 }).click();
  await expect(panel).toBeHidden();

  // Tab forbi siste valg («Logg inn»): fokus går ut av menyen, og panelet lukkes.
  await meny.focus();
  await page.keyboard.press("Enter");
  await expect(panel).toBeVisible();
  await page.keyboard.press("Tab");
  await page.keyboard.press("Tab");
  await expect(utseende.getByRole("radio", { name: "Følg enheten" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(panel.getByRole("link", { name: "Logg inn" })).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(panel).toBeHidden();
  await expect(meny).toHaveAttribute("aria-expanded", "false");
});

test("uten demomodus vises ikke banneret", async ({ page }) => {
  await page.route("**/api/status", (rute) =>
    rute.fulfill({ json: { demomodus: false, prompt_versjon: "v1", modell: "x" } }),
  );
  const svar = page.waitForResponse("**/api/status");
  await page.goto("/");
  await svar;
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.getByText(BANNERTEKST)).toHaveCount(0);
});

test("feiler statuskallet, vises ikke banneret og siden virker", async ({ page }) => {
  let kalt = false;
  await page.route("**/api/status", (rute) => {
    kalt = true;
    return rute.abort();
  });
  await page.goto("/");
  await expect.poll(() => kalt).toBe(true);
  await expect(page.getByRole("heading", { level: 1, name: "Analyse" })).toBeVisible();
  await expect(page.getByText(BANNERTEKST)).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Meny" })).toBeVisible();
});

test("temaskriptet ligger i <head> i HTML-en fra serveren", async ({ request }) => {
  const html = await (await request.get("/")).text();
  const head = html.slice(0, html.indexOf("</head>"));
  expect(head).toContain('localStorage.getItem("seksti-sju-tema")');
  expect(head).toContain('setAttribute("data-theme"');
});

test("valgt tema overstyrer enheten og huskes etter ny innlasting", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const html = page.locator("html");
  const bakgrunn = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  await expect(html).not.toHaveAttribute("data-theme");
  await expect.poll(bakgrunn).toBe("rgb(238, 242, 255)");

  await page.getByRole("button", { name: "Meny" }).click();
  await page.getByRole("radio", { name: "Mørk" }).check();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect.poll(bakgrunn).toBe("rgb(17, 19, 42)");

  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "dark");
  await expect.poll(bakgrunn).toBe("rgb(17, 19, 42)");
  await page.getByRole("button", { name: "Meny" }).click();
  await expect(page.getByRole("radio", { name: "Mørk" })).toBeChecked();

  // «Lys» overstyrer en mørk enhet.
  await page.emulateMedia({ colorScheme: "dark" });
  await page.getByRole("radio", { name: "Lys" }).check();
  await page.reload();
  await expect(html).toHaveAttribute("data-theme", "light");
  await expect.poll(bakgrunn).toBe("rgb(238, 242, 255)");

  // «Følg enheten» fjerner overstyringen og følger enheten igjen.
  await page.getByRole("button", { name: "Meny" }).click();
  await page.getByRole("radio", { name: "Følg enheten" }).check();
  await expect(html).not.toHaveAttribute("data-theme");
  await expect.poll(bakgrunn).toBe("rgb(17, 19, 42)");
  expect(await page.evaluate(() => localStorage.length)).toBe(0);
  await page.reload();
  await expect(html).not.toHaveAttribute("data-theme");
  await expect.poll(bakgrunn).toBe("rgb(17, 19, 42)");
});

test("skip-lenken flytter fokus til hovedinnholdet", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  const hopp = page.getByRole("link", { name: "Hopp til innhold" });
  await expect(hopp).toBeFocused();
  await expect(hopp).toBeInViewport();
  await page.keyboard.press("Enter");
  await expect(page.locator("main#innhold")).toBeFocused();
});

test("én h1 per skjerm", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toHaveCount(1);
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Analyse");
});

test.describe("375 px", () => {
  test.use({ viewport: { width: 375, height: 812 } });

  test("ingen horisontal rulling, og Meny kan nås", async ({ page }) => {
    await page.goto("/");
    await expect(page.getByText(BANNERTEKST, { exact: true })).toBeVisible();
    const bredde = await page.evaluate(() => document.documentElement.scrollWidth);
    expect(bredde).toBeLessThanOrEqual(375);

    const meny = page.getByRole("button", { name: "Meny" });
    await expect(meny).toBeInViewport({ ratio: 1 });
    const boks = await meny.boundingBox();
    expect(boks!.height).toBeGreaterThanOrEqual(44);
    await meny.click();
    await expect(page.getByRole("radio", { name: "Mørk" })).toBeInViewport();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  });
});

test.describe("lenken Analyse", () => {
  test("vises ved 1280 px", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");
    const lenke = page.getByRole("link", { name: "Analyse", exact: true });
    await expect(lenke).toBeVisible();
    await expect(lenke).toHaveAttribute("aria-current", "page");
  });

  test("skjules i toppfeltet ved 390 px", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    await expect(page.getByRole("button", { name: "Meny" })).toBeVisible();
    // Under 700 px ligger «Analyse» i fanelinjen i stedet (story 4.1).
    const toppfelt = page.getByRole("navigation", { name: "Hovednavigasjon" });
    await expect(toppfelt.getByRole("link", { name: "Analyse", exact: true })).toBeHidden();
  });
});
