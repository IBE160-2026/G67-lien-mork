---
title: 'Story 1.2: Appens ramme med navigasjon, tema og demobanner'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '1efe9c0d18aceaf7c208ff543643d152157e3a0e'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/key-mobil-navigasjon.html'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/mockups/direction-myke-kort.html'
warnings: []
deferred:
  - summary: >-
      Focus moves to h1 on client navigation but has no e2e test; only one route exists.
    evidence: |-
      FokusVedSidebytte.tsx untested; add test in story 1.7 when Resultat route exists.
    location: >-
      frontend/components/FokusVedSidebytte.tsx
    severity: low
---

<intent-contract>

## Intent

**Problem:** The app has only a placeholder page. Every later screen needs a shared, accessible frame: design tokens, top bar with wordmark and «Meny», a menu with theme choice, a non-dismissible demo banner driven by `GET /api/status`, skip link, focus handling and responsive layout.

**Approach:** Implement the design tokens from DESIGN.md as CSS variables in Tailwind 4 (light + dark), a client-side frame (`DemoBanner`, `TopBar`, `Meny`) in the root layout, theme handling with `localStorage`, and an Analyse placeholder page as the home route. Build components from the mockups, no component library.

## Boundaries & Constraints

**Always:**
- Tokens (colors light/dark, typography, spacing scale, radii, 940 px content width, 700 px container breakpoint, 2 px borders, no shadows/gradients) exactly as DESIGN.md; status colours only for status and the demo banner.
- Top bar: wordmark «Seksti-sju», context pill (per mockup), link «Analyse» visible at ≥700 px, button «Meny». No bottom tab bar (story 4.1). No links to pages that do not exist yet («Slik regnes scoren» is added in 1.10, «Logg inn» in 4.1, Historikk 4.4, Mine data 4.6).
- Menu panel below the top bar: group «Utseende» with radio options «Følg enheten», «Lys», «Mørk». Button has `aria-expanded`/`aria-controls`; Enter/Space opens; Esc closes and returns focus to «Meny»; no focus trap; clicking outside closes.
- Theme choice persisted only in `localStorage` (key e.g. `seksti-sju-tema`), overrides `prefers-color-scheme`; applied before first paint (inline script setting `data-theme` on `<html>`) to avoid a flash; all storage access wrapped in try/catch. «Følg enheten» removes the override.
- Demo banner above the top bar on every screen when `/api/status` says `demomodus: true`, text exactly «Demomodus: appen bruker ferdiginnspilte svar og kaller ikke KI.», not dismissible. Status is fetched once from a client component with a relative path (AD-2); if the fetch fails, no banner and no crash.
- Skip link «Hopp til innhold» to `#innhold` (the `<main>`), visible 3 px accent focus ring on all focusable elements, focus moved to the page `h1` on client-side route change (a small hook/component in the layout), one `h1` per screen, tap targets ≥44 px, no horizontal scroll at 375 px, `prefers-reduced-motion` respected, body text ≥14 px.
- Home route `/` is the Analyse screen placeholder: `h1` «Analyse» and one short line; real content comes in 1.7.

**Never:** No component library, no web fonts, no other browser storage than the theme key, no business logic, no hand-written API types beyond a minimal `{demomodus: boolean}` read (generated types arrive in 1.6 — keep the status fetch in one small module `lib/status.ts` so it can switch to generated types then).

</intent-contract>

## Code Map

- `frontend/app/layout.tsx` -- root layout (`<html lang="nb">`, `LayoutProps<"/">`); mount frame here.
- `frontend/app/globals.css` -- has template variables `--background/--foreground`; replace with full token set (`@theme` in Tailwind 4) with `[data-theme="dark"]` and media-query dark variants guarded by `:root:not([data-theme="light"])`.
- `frontend/app/page.tsx` -- placeholder home; becomes Analyse placeholder.
- `frontend/lib/meldinger.ts` -- Norwegian texts; add the banner text here if you treat it as a message, or keep UI strings in components.
- `frontend/e2e/oppstart.spec.ts`, `frontend/playwright.config.ts` -- existing e2e harness (demo mode, waits for `/api/status`).
- `frontend/vitest.config.mts` -- unit tests (node env); add a DOM env (e.g. `jsdom` or `happy-dom` devDependency) only if you unit-test components.

## Tasks & Acceptance

**Execution:**
- `frontend/app/globals.css` -- tokens + base styles (focus ring, skip link, reduced motion).
- `frontend/app/layout.tsx` -- theme pre-paint script, `<DemoBanner/>`, `<TopBar/>`, `<main id="innhold" tabIndex={-1}>`, focus-to-h1 on navigation.
- `frontend/components/DemoBanner.tsx`, `TopBar.tsx`, `Meny.tsx`, `TemaVelger.tsx` (or similar), `FokusVedSidebytte.tsx` -- client components.
- `frontend/lib/status.ts` -- `hentStatus()` fetching `/api/status`; `frontend/lib/tema.ts` -- read/write/apply theme with try/catch (unit-test it).
- `frontend/app/page.tsx` -- Analyse placeholder.
- `frontend/e2e/ramme.spec.ts` -- demo banner text visible; «Meny» opens with keyboard, Esc closes and focus returns; choosing «Mørk» sets dark theme and survives reload; skip link focuses main; at 375 px width `document.documentElement.scrollWidth <= 375`; «Analyse» link visible at 1280 px and hidden at 390 px.

**Acceptance Criteria:**
- Given demo mode, when any screen loads, then the banner with the exact text is above the top bar and has no close control.
- Given the menu, when opened with Enter/Space, then «Utseende» with three options is shown, and Esc closes it and focus returns to «Meny».
- Given «Lys» or «Mørk» chosen, when the page reloads, then the choice persists and overrides the OS preference; «Følg enheten» follows the OS again.
- Given 375 px viewport, when the page renders, then there is no horizontal scrolling and «Meny» remains reachable.

## Spec Change Log

## Review Triage Log

### 2026-12-02 — Review pass
- verdicts: 19 findings — high 0, medium 3, low 14, false 0, maybe-false 2
- findings:
  - `[low]` `[reject]` Blind: arbitrary Tailwind values (px-[14px] etc.) — values match mockup; no user harm.
  - `[low]` `[patch]` Blind: default `text-sm` in TemaVelger legend — replaced with DESIGN token.
  - `[low]` `[reject]` Blind: spacing steps 1–8 redefined — documented in globals.css; consistent use.
  - `[low]` `[reject]` Blind: dark palette defined twice — required by the two selectors (data-theme and media query).
  - `[low]` `[reject]` Blind: banner pops in after fetch — AD-2 requires client fetch of `/api/status`.
  - `[maybe-false]` `[reject]` Blind: `role="status"` announcement timing — would be low at most.
  - `[low]` `[defer]` Blind: focus-on-navigation untested — only one route exists; test arrives with story 1.7.
  - `[medium]` `[patch]` Blind: menu stays open when focus leaves; Esc steals focus — focusout closes the panel.
  - `[low]` `[patch]` Blind: background reads can race — `expect.poll`.
  - `[low]` `[reject]` Blind: «Analyse» repeated (pill, link, h1) — UX-DR5 specifies both pill and link.
  - `[low]` `[reject]` Blind: loose hentStatus test — cosmetic.
  - `[low]` `[reject]` Edge: storage failure makes radio snap back — rare (private mode quota), theme still applies.
  - `[medium]` `[patch]` Edge: focusout — same root as Blind menu finding.
  - `[maybe-false]` `[reject]` Edge: overflow below 375 px — NFR-9 sets 375 px floor; tested at 375.
  - `[low]` `[reject]` Edge: localStorage length assertion — test-only, passes.
  - `[medium]` `[patch]` VerifGap: banner absent/failed status untested — route-intercept e2e tests added.
  - `[low]` `[patch]` VerifGap: pre-paint script not verified — served HTML asserted to contain script in head.
  - `[low]` `[defer]` VerifGap: focus to h1 — same as Blind deferral.
  - `[low]` `[reject]` VerifGap: cross-tab theme sync untested — beyond spec.
  - Intent audit (descriptive): container-width breakpoint per UX-DR3; banner-off and focus-on-navigation untested — addressed/deferred above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: all pass
- `cd frontend && npm run typecheck && npm test && npm run lint` -- expected: pass
- `cd frontend && npm run e2e` -- expected: all pass

**Manual checks (if no CLI):**
- Playwright screenshots of `/` at 390 px and 1280 px in light and dark (save outside the repo or in ignored `test-results/`), compared against the mockups and DESIGN.md.

## Auto Run Result

Status: done

**Summary:** Design tokens (light/dark) as CSS variables in Tailwind 4, frame with demo banner (from `/api/status`), top bar (wordmark, context pill, Analyse link ≥700 px container, «Meny»), menu panel with «Utseende» theme choice persisted in `localStorage` and applied pre-paint, skip link, focus ring, focus-to-h1 on navigation, Analyse placeholder on `/`.

**Files:** `frontend/app/{globals.css,layout.tsx,page.tsx}`, `frontend/components/{DemoBanner,TopBar,Meny,TemaVelger,FokusVedSidebytte}.tsx`, `frontend/lib/{status,tema}.ts(+tests)`, `frontend/e2e/{ramme,oppstart}.spec.ts`.

**Review:** 19 findings; 5 fixes applied (1 medium root: menu focusout; banner-off tests; pre-paint script test; token legend; poll-based assertions), 1 deferred (focus-to-h1 e2e until a second route exists), rest rejected with reasons.

**Follow-up review recommended:** false — no high; medium patches covered by new e2e tests.

**Verification:** pytest 36 passed; typecheck, lint ok; vitest 28 passed; Playwright 13 passed; screenshots 390/1280 light/dark inspected.
