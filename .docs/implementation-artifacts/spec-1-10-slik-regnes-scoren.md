---
title: 'Story 1.10: «Slik regnes scoren»'
type: 'feature'
created: '2026-12-02'
status: 'done'
baseline_revision: '39534984c337fb63cbaddf16b6b3fcb5bf2ca6a9'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/implementation-artifacts/epic-1-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Students must be able to read how the score is computed and understand it is the tool's own rule, not a real ATS (FR-9), and what the KI and Kode pills mean (UX-DR18).

**Approach:** Add a static page `/slik-regnes-scoren` and link to it from the top bar (desktop), the menu and the result page; navigating back keeps the session.

## Boundaries & Constraints

**Always:**
- Page `h1` «Slik regnes scoren». Sections (`h2`): the three classifications (Treff, Delvis treff, Ikke funnet) using the PRD §3 definitions in plain Norwegian with the same status badges (icon + text) as the result page and a short example each (e.g. «prosjekt» i «ledet prosjektet»; «JS» for «JavaScript»; compound rule «matematikk» i «matematikkdidaktikk»); the formula in mono: «Score = (Treff + 0,5 × Delvis treff) ÷ antall nøkkelord × 100, rundet til nærmeste hele tall (halvveis rundes opp)»; a worked example «12 nøkkelord, 7 Treff og 1 Delvis treff: (7 + 0,5) ÷ 12 × 100 = 62,5, som blir 63»; a clear statement that the score is Seksti-sju's own rule, and that real ATS systems (explain «ATS» first time: «rekrutteringssystemer som sorterer søknader») differ and are not public; an explanation of the pills: «✦ KI» = keywords were picked by the language model from the ad, «Kode» = the classification and score are computed by ordinary code, the same every time.
- The page is static content (server component is fine — it fetches nothing).
- Links «Slik regnes scoren»: in the top bar at container ≥700 px, as the first item in the menu panel (above «Utseende»), and on the result page as a text link below the action buttons. Active link uses `aria-current="page"`.
- Navigating to the page and back (browser back or a link to `/resultat`) keeps `AnalyseKontekst` (client-side navigation only; no full reload).
- One `h1`, focus to `h1` on navigation (existing component), Norwegian bokmål, du-form, no exclamation marks, no horizontal scroll at 375 px.

**Never:** No computation in the page (the example numbers are fixed text). No new API calls.

</intent-contract>

## Code Map

- `frontend/components/{TopBar,Meny}.tsx` -- add links.
- `frontend/app/resultat/page.tsx` -- add link.
- `frontend/lib/AnalyseKontekst.tsx` -- provider in root layout keeps state across client navigation.

## Tasks & Acceptance

**Execution:**
- `frontend/app/slik-regnes-scoren/page.tsx` -- content.
- `frontend/components/{TopBar,Meny}.tsx`, `frontend/app/resultat/page.tsx` -- links.
- `frontend/e2e/slik-regnes-scoren.spec.ts` -- link visible in top bar at 1280 px and in the menu at 390 px; page shows formula, example «63» and the ATS statement; from a result, open the page and go back → result still shown with the same score.

**Acceptance Criteria:**
- Given a result in the session, when the student opens «Slik regnes scoren» and goes back, then the result is unchanged.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 21 findings — high 0, medium 1, low 15, false 2, maybe-false 3
- findings:
  - `[low]` `[patch]` VerifGap: «Scoren» pill untested — e2e assertion.
  - `[medium]` `[patch]` Edge: menu link on the current page drops focus to body — focus returned to «Meny».
  - `[maybe-false]` `[reject]` Edge: focus briefly lost during navigation — h1 gets focus right after.
  - `[low]` `[patch]` Edge: compound rule overstated — «ett ord, minst fem bokstaver».
  - `[low]` `[patch]` Edge: JS example without language — marked as English.
  - `[low]` `[patch]` Edge: null bounding boxes — asserted not null.
  - `[maybe-false]` `[reject]` Edge: duplicate job title strict-mode — test passes; title appears once.
  - `[low]` `[patch]` Edge: request counter matches any URL — POST + exact path.
  - `[medium]` `[patch]` Blind: menu focus — same as Edge.
  - `[low]` `[patch]` Blind: compound rule — same as Edge.
  - `[low]` `[patch]` Blind: edge cases unexplained — zero-keyword sentence and Treff-before-Delvis added.
  - `[low]` `[patch]` Blind: duplicated Ikke funnet text — shared constant.
  - `[low]` `[reject]` Blind: StatusMerke not used in tiles/groups — different shapes.
  - `[low]` `[patch]` Blind: pill untested — same as VerifGap.
  - `[low]` `[reject]` Blind: fragile Kode count — passes; low.
  - `[low]` `[reject]` Blind: 375 px check with menu open — open menu is the wider case.
  - `[low]` `[reject]` Blind: direct navigation untested — static page, no state.
  - `[low]` `[reject]` Blind: trailing space / title conventions — cosmetic.
  - `[false]` `[reject]` Intent: rule text not tied to backend tests — static explanatory page by design (AD-4); examples match FR-5 table tested in backend.
  - `[false]` `[reject]` Intent: no in-page back link — story requires that going back keeps the session, which is tested.
  - `[maybe-false]` `[reject]` Intent: explanation texts not asserted — formula, example and ATS statement are asserted.

## Verification

**Commands:**
- `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass
- `cd backend && uv run pytest` -- expected: pass

**Manual checks (if no CLI):**
- Screenshots of the page at 390 px and 1280 px, light and dark.

## Auto Run Result

Status: done

**Summary:** Static page `/slik-regnes-scoren` (three classifications with badges and examples, formula, worked example 63, «Seksti-sjus egen regel» with ATS explained, KI/Kode pills explained), linked from the top bar (≥700 px), first in the menu, and from the result page; client navigation keeps the session; shared `StatusMerke`.

**Review:** 21 findings; patches: menu focus on same page, precise compound-rule text, language-marked synonym examples, shared Ikke funnet text, zero-keyword and Treff-before-Delvis sentences, e2e pill/request-filter/null checks. Rest rejected.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected.
