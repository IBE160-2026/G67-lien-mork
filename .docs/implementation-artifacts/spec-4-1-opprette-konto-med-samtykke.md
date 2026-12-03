---
title: 'Story 4.1: Opprette konto med samtykke'
type: 'feature'
created: '2026-12-03'
status: 'done'
baseline_revision: '774031b995314350b293c108d53214d99966f85f'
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

**Problem:** Students who want to keep analyses need an account, created only after they have read and accepted what is stored (FR-17).

**Approach:** Add the storage adapter (SQLAlchemy, only place using it), the `KONTO` table, `services/konto.py` with registration (bcrypt), `POST /api/konto`, and the registration page; add «Logg inn» to the menu and the bottom tab bar (Analyse, Logg inn) below 700 px.

## Boundaries & Constraints

**Always:**
- Dependencies `sqlalchemy==2.1.9`, `bcrypt==5.0.0` (and `pyjwt==2.15.1` may be added now or in 4.2). Only `backend/app/adapters/lagring/` imports `sqlalchemy` (architecture test).
- `adapters/lagring/`: engine for the settings' database file (`demo.db`/`app.db` in `backend/`; in demo mode delete and recreate the file at startup per AD-14; tests use SQLite in memory), `create_all` at startup, `Konto` model `{id: UUID4 str, epost (lowercased, unique), passord_hash, samtykke_tid (UTC ISO), opprettet}`. Repository functions take explicit arguments; email/password hash/consent time are the only unencrypted personal fields allowed (AD-12). Build `Fernet(ENCRYPTION_KEY)` helper now in `adapters/lagring/kryptering.py` for later stories.
- `services/konto.py`: `registrer(epost, passord, samtykke)` — `samtykke is not True` → `AppFeil(SAMTYKKE_MANGLER)`; invalid email shape → `UGYLDIG_FORESPORSEL` felt `epost`; password must be 8–72 bytes UTF-8 (else `UGYLDIG_FORESPORSEL` felt `passord`); existing email (case-insensitive) → `EPOST_I_BRUK` felt `epost`; bcrypt hash; consent time now (clock injected).
- `POST /api/konto` `{epost, passord, samtykke}` → 201 `{konto: {id, epost}}` (no cookie yet; login in 4.2 — but if simple, the frontend may log in right after registering once 4.2 exists). Error contract as AD-15; add Norwegian texts for any new field-specific messages to `meldinger.ts` (e.g. weak password text «Passordet må være minst 8 tegn.»).
- Frontend: menu item «Logg inn» (→ `/logg-inn`); `/registrer` page: `h1` «Opprett konto», fields «E-post», «Passord», the consent block (heading «Dette lagrer vi», the EXPERIENCE text, checkbox «Jeg har lest dette og samtykker.»), primary «Opprett konto»; field errors as in the analysis form; success → client navigation to `/logg-inn` with a short confirmation «Kontoen er opprettet. Logg inn.» (login page itself is story 4.2 — create a minimal `/logg-inn` page with heading and the link «Opprett konto» now if needed for the flow). All via `fetch`, no full page reload.
- Bottom tab bar (`bottom-tab-bar`): below 700 px container width, fixed at the bottom, 64 px, list of links (not ARIA tabs), utlogget: «Analyse», «Logg inn»; active tab with colour, bold label and surface; content gets bottom padding so nothing is hidden. Top bar unchanged at ≥700 px except «Logg inn» in the menu.
- No Feide/Google login, email verification or password reset.

**Never:** No plaintext passwords or logs of emails/passwords; no SQLAlchemy outside the adapter; no browser storage.

</intent-contract>

## Code Map

- `backend/app/config.py` (database file, keys), `main.py` (build adapters), `api/avhengigheter.py`, `core/feilkoder.py` (`SAMTYKKE_MANGLER`, `EPOST_I_BRUK` exist).
- `frontend/components/{TopBar,Meny}.tsx`, `app/layout.tsx`, `lib/meldinger.ts`, `components/TekstFelt.tsx`.

## Tasks & Acceptance

**Execution:**
- Backend: `adapters/lagring/{__init__,modeller,kryptering,repo}.py`, `services/konto.py`, `api/konto.py`, tests (`test_konto.py`, architecture test for sqlalchemy).
- Frontend: `app/registrer/page.tsx`, minimal `app/logg-inn/page.tsx`, `components/Fanelinje.tsx`, menu link, e2e `konto.spec.ts` (register in demo mode; consent missing → error; duplicate email → error; tab bar at 390 px shows Analyse and Logg inn).

**Acceptance Criteria:**
- Given a new email, password and consent, when registering, then the account row has a bcrypt hash and consent time, and the API returns 201.

## Spec Change Log

## Review Triage Log

### 2026-12-03 — Review pass
- verdicts: 36 findings — high 0, medium 4, low 21, false 4, maybe-false 7
- findings:
  - `[maybe-false]` `[reject]` Blind: no rate limit on registration — spine defers limits on account routes (local app).
  - `[maybe-false]` `[reject]` Blind: EPOST_I_BRUK reveals existing accounts — required by the story AC (FR-17).
  - `[medium]` `[patch]` Blind / Edge / Intent: «minst 8 tegn» vs byte count — characters for minimum, bytes for maximum; accurate text.
  - `[medium]` `[patch]` Blind: password not NFC-normalised — NFC before check and hash.
  - `[low]` `[patch]` Blind: no schema length limits — max_length.
  - `[maybe-false]` `[reject]` Blind / Edge: consent not first at HTTP layer for malformed bodies — malformed body is UGYLDIG_FORESPORSEL by AD-15.
  - `[low]` `[patch]` Blind: every IntegrityError → EPOST_I_BRUK — only the email unique violation.
  - `[medium]` `[patch]` Blind / Edge: engine never disposed — lifespan hook.
  - `[low]` `[patch]` Blind: `?ny=1` persists / not announced — replaced after render; announced after mount.
  - `[low]` `[patch]` Blind / Edge: tab bar exact-path matching — prefix/route groups.
  - `[low]` `[patch]` Blind: consent missing from local check — included.
  - `[false]` `[reject]` Blind / Edge: pyjwt unused — used in story 4.2 immediately after.
  - `[false]` `[reject]` Blind / Intent: generated files missing from diff — excluded only from review diff.
  - `[low]` `[patch]` Blind: missing route/DB error tests — added.
  - `[low]` `[patch]` VerifGap: registration error card untested — e2e.
  - `[low]` `[patch]` VerifGap: production bcrypt cost untested — test.
  - `[low]` `[patch]` VerifGap / Edge: wrong text for `grunn: ugyldig` — own text.
  - `[medium]` `[patch]` Intent: tab bar visual active state untested — computed style assertions.
  - `[low]` `[reject]` Intent: only-konto-table not schema-tested — content tables arrive in 4.3.
  - `[low]` `[reject]` Intent: consent text duplicated from EXPERIENCE — constants match the doc.
  - `[maybe-false]` `[reject]` Intent: separate login/register routes — acceptable reading of UX-DR31.
  - `[low]` `[patch]` Edge: double submit — ref guard; abort on unmount.
  - `[low]` `[patch]` Edge: create_all errors → raw traceback — OppstartFeil.
  - `[low]` `[reject]` Edge: sidecar deletion order — low.
  - `[maybe-false]` `[reject]` Edge: multiple workers in demo mode — single local process (AD-1).
  - `[low]` `[patch]` Edge: SQLite URL string formatting — URL.create.
  - `[low]` `[reject]` Edge: StaticPool shared connection in tests — test-only.
  - `[low]` `[reject]` Edge: casefold vs lower for emails — low.
  - remaining items covered above.

## Verification

**Commands:**
- `cd backend && uv run pytest` -- expected: pass
- `npm run typer` (repo root), then `cd frontend && npm run typecheck && npm test && npm run lint && npm run e2e` -- expected: pass

**Manual checks (if no CLI):**
- Playwright screenshots of new/changed pages at 390 px and 1280 px, light and dark, compared with DESIGN.md/EXPERIENCE.md.

## Auto Run Result

Status: done

**Summary:** Storage adapter (`adapters/lagring/`, only SQLAlchemy user, SQLite with `demo.db` recreated in demo mode, `create_all`, Fernet helper, engine disposed on shutdown), `KONTO` table, `services/konto.py` (consent, email shape, NFC password 8 chars–72 bytes, bcrypt cost 12, unique email), `POST /api/konto`, `/registrer` page with «Dette lagrer vi» and consent, minimal `/logg-inn`, «Logg inn» in the menu, bottom tab bar (Analyse, Logg inn) below 700 px.

**Review:** 36 findings; patches listed in the triage log (4 medium). No rate limit on account routes and EPOST_I_BRUK are by design (spine deferral; FR-17).

**Follow-up review recommended:** false.

**Verification:** pytest pass; typecheck, vitest, lint, Playwright pass; screenshots inspected in the first pass.
