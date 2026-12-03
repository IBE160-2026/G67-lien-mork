---
title: 'Story 4.2: Logge inn og ut'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '508d72c4f543af39b5b0df17c6da79159c7b7f74'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/.docs/planning-artifacts/architecture/architecture-Seksti-sju-2026-11-29/ARCHITECTURE-SPINE.md'
  - '{project-root}/.docs/implementation-artifacts/epic-4-context.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/EXPERIENCE.md'
  - '{project-root}/.docs/planning-artifacts/ux-designs/ux-Seksti-sju-2026-11-25/DESIGN.md'
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** Registered students must be able to log in and out so that only they reach their saved data (FR-18).

**Approach:** JWT in an httpOnly `SameSite=Strict` cookie (AD-13), one dependency resolving `konto_id`, `GET /api/konto/meg`, login/logout routes, login page, and frame changes for logged-in state — all without full page reloads so the analysis session survives (AD-9).

## Boundaries & Constraints

**Always:**
- `pyjwt==2.15.1`. `POST /api/konto/logg-inn` `{epost, passord}` → 200 `{konto: {id, epost}}` and `Set-Cookie: seksti_sju_okt=<JWT HS256 with sub=konto_id, iat, exp=+7 days>; HttpOnly; SameSite=Strict; Path=/` (no `Secure` flag because the app runs on http://localhost; note this). Wrong email or password (or unknown email) → 401 `FEIL_INNLOGGING`, same response; use a constant-time path (verify against a dummy hash when the email is unknown).
- `POST /api/konto/logg-ut` deletes the cookie (204). `GET /api/konto/meg` → `{konto: {id, epost}}` or 401 `IKKE_INNLOGGET`.
- One dependency `hent_konto_id` in `api/avhengigheter.py` reads the cookie, verifies the JWT with `JWT_SECRET`, checks the account still exists in storage, returns `konto_id`; otherwise `AppFeil(IKKE_INNLOGGET)`. No route reads the cookie itself.
- Frontend: `lib/konto.ts` with `hentMeg`, `loggInn`, `loggUt` (fetch, relative paths); a `KontoKontekst` (or a field in an existing provider) holding `{epost} | null`, loaded once in the layout via `/api/konto/meg`; `/logg-inn` page: `h1` «Logg inn», «E-post», «Passord», primary «Logg inn», link «Opprett konto»; error «Feil e-post eller passord.»; success → client navigation back to `?neste=` target if given (same-origin path only) else `/`. Menu shows «Logg ut» when logged in (logout → `loggUt`, then client navigation to `/`), «Logg inn» otherwise. Tab bar for logged-in shows «Analyse» (Historikk/Mine data come in 4.4/4.6).
- The analysis session (`AnalyseKontekst`) survives login/logout (no reload).

**Never:** Token never exposed to JS; no localStorage; no full page reload.

</intent-contract>

## Code Map

- `backend/app/services/konto.py`, `adapters/lagring/`, `api/konto.py`, `api/avhengigheter.py` from 4.1; `config.py` (`JWT_SECRET`).
- `frontend/app/logg-inn/page.tsx`, `components/{Meny,Fanelinje}.tsx`, `app/layout.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: login/logout/meg routes, JWT helpers in `services/konto.py`, dependency, tests (cookie flags, wrong password vs unknown email identical response, expired/forged token → IKKE_INNLOGGET, deleted account → IKKE_INNLOGGET).
- Frontend: `lib/konto.ts`, provider, login page, menu/tab changes, e2e (register → login → «Logg ut» visible → logout; analysis result survives login).

**Acceptance Criteria:**
- Given a result in the session, when the student logs in via `/logg-inn?neste=/resultat`, then they return to `/resultat` with the same result shown.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 33 findings — high 0, medium 4, low 19, false 3, maybe-false 7
- findings:
  - `[medium]` `[patch]` Blind / Edge: lazy dummy hash makes first unknown-email login slower — built eagerly.
  - `[low]` `[reject]` Blind / Edge: dummy-hash cost vs stored hashes — single fixed cost (12) for all hashes.
  - `[maybe-false]` `[reject]` Blind: no login rate limit — spine defers limits on account routes; documented.
  - `[maybe-false]` `[reject]` Blind: logout does not revoke tokens — AD-13 specifies cookie deletion; documented; account deletion invalidates.
  - `[medium]` `[patch]` Blind: `lastet` unused → «Logg inn» flash — gated on loading.
  - `[medium]` `[patch]` Blind / Edge: any /meg failure → logged out forever — only IKKE_INNLOGGET; retry; refresh on visibility.
  - `[low]` `[patch]` Blind / Edge: logged-in user sees login form — «Du er logget inn som …».
  - `[low]` `[reject]` Blind: /meg reads the account twice — negligible.
  - `[low]` `[patch]` Blind: neste drops query/hash — included.
  - `[low]` `[patch]` Blind / Edge: logout error not cleared; stale-state double guard; no abort — fixed.
  - `[low]` `[patch]` Blind: skew boundary / claim types untested — tests.
  - `[low]` `[patch]` Blind: misleading test comment; hard-coded base URL — fixed.
  - `[false]` `[reject]` Blind / Intent: generated files missing from diff — excluded from review diff only.
  - `[low]` `[reject]` Blind: long docstring line — cosmetic.
  - `[low]` `[patch]` Edge: malformed stored hash → 500 — treated as no match.
  - `[low]` `[patch]` Edge: percent-encoded account path in neste — decoded.
  - `[maybe-false]` `[reject]` Intent: single tab when logged in contradicts UX — Historikk added in 4.4 immediately after.
  - `[maybe-false]` `[reject]` Intent: extras (neste, timing protection) beyond scope — needed for the AC and FR-18.
  - `[low]` `[reject]` Intent: no component tests — covered by e2e.
  - remaining low items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

Status: done

**Summary:** Login/logout with JWT HS256 (7 days) in httpOnly `SameSite=Strict` cookie `seksti_sju_okt`, identical 401 `FEIL_INNLOGGING` with a constant-cost dummy hash, `GET /api/konto/meg`, one cookie-reading dependency `hent_konto_id` (account must exist; architecture test), `KontoKontekst` (loaded once, refreshed on tab visibility, only IKKE_INNLOGGET = logged out), `/logg-inn` page with safe `?neste=` return (kept through registration), logged-in state on the login page, «Logg ut» in the menu, tab bar for logged-in users; all via fetch and client navigation so the analysis session survives.

**Review:** 33 findings; patches listed in the triage log (4 medium). No login rate limit and no server-side token revocation are documented design choices.

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected.
