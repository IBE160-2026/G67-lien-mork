# Epic 4 Context: Studenten kan lagre analyser, følge gap over tid og slette alt

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Add the account layer (trinn 3): the student registers with explicit consent, logs in and out, saves analyses (with any trinn 2 text), reuses a saved CV against new job ads, sees recurring gaps across saved analyses, sees everything stored about them, and can delete any of it, including the whole account. In demo mode a seeded demo account shows history to the examiner (sensor). Saving data without deletion or access control would be a privacy hole, so **Epic 4 (FR-17–FR-24, FR-27) is delivered as a whole or not at all**. If it is cut, demo mode without the demo account is still complete. It is done when SM-6, SM-7 and SM-9 are met.

## Stories

- Story 4.1: Opprette konto med samtykke
- Story 4.2: Logge inn og ut
- Story 4.3: Lagre en analyse
- Story 4.4: Historikk og gjenbruk av lagret CV
- Story 4.5: Tilbakevendende gap
- Story 4.6: Se og slette lagrede data
- Story 4.7: Tilgangskontroll og sikkerhetstester
- Story 4.8: Demokonto med historikk

## Requirements & Constraints

- **FR-17:** An account (email + password) is created only after consent to what is stored, that it is kept until the student deletes it, and that text is sent to the language model in trinn 2. There is no Feide/Google login, no email verification and no password reset.
- **FR-18:** Log in and log out. A wrong email and a wrong password give the same error.
- **FR-19:** A logged-in student saves an analysis (plus trinn 2 text) with «Lagre». CVs, job ads and results are stored encrypted.
- **FR-20:** History shows the date, the score and the name the student gave. A saved CV can be picked instead of entering the CV again.
- **FR-21:** A keyword that is Ikke funnet in at least two saved analyses is shown with a count («Ikke funnet i 3 av 5 analyser»). «SQL» and «sql» are the same gap.
- **FR-22:** Every saved CV and analysis is visible. The number of rows shown equals the number of rows in the DB.
- **FR-23:** Delete an analysis, a saved CV or the whole account. Each delete is confirmed and cannot be undone. After an account is deleted, no rows linked to it remain.
- **FR-24:** A student can reach only their own data, even when they know another account's id.
- **FR-27:** Demo mode has a demo account with history built from the test set. Its login is in the README. It does not exist in normal mode.
- **NFR-5:** Secrets (API key, `ENCRYPTION_KEY`, `JWT_SECRET`) live only in `.env`, outside Git.
- **NFR-6:** Passwords are stored as secure hashes. Content is encrypted in the DB, and this is tested by reading the fields directly.
- **NFR-7:** No personal data in logs. This is tested by searching the log output for a CV sentence.
- **SM-6:** After «Slett konto», no rows linked to the account remain.
- **SM-7:** Automated tests show that one account cannot fetch another account's analysis or CV.
- **SM-9:** Tests show that content is unreadable in the DB, the password is hashed, no CV sentence appears in the logs, and Mine data matches the DB rows.

## Technical Decisions

- **Storage adapter (AD-12):** Only `adapters/lagring/` imports SQLAlchemy, and an architecture test enforces this. Every content field is Fernet-encrypted with `ENCRYPTION_KEY` before it is written: CV text, job ad, analysis name, score, analysis result and trinn 2 text. Only these are stored in plaintext: ids, `konto_id`, `lagret_cv_id`, timestamps, `sprak`, email, password hash and consent timestamp. Every adapter function takes `konto_id` as a required argument and filters on it. There is no fetch-by-id-only, and another account's data gives `IKKE_FUNNET`. Deletes are explicit per table in one transaction: deleting the account removes all its rows, and deleting a saved CV also removes the analyses that use it. Tables are created with `create_all` at startup, and if the models change, `app.db` is deleted. Story 4.1 creates only the konto table. Story 4.3 adds lagret CV and analyse.
- **Data model:** KONTO 1–n LAGRET_CV, KONTO 1–n ANALYSE, LAGRET_CV 1–n ANALYSE. Each ANALYSE points to exactly one LAGRET_CV. Recurring gaps are computed when read, never stored.
- **Auth (AD-13):** bcrypt password hashes, with passwords of at most 72 bytes. Registering without `samtykke: true` gives `SAMTYKKE_MANGLER`, and an email that already exists gives `EPOST_I_BRUK`. Login sets a JWT (PyJWT, HS256, `JWT_SECRET`, 7-day expiry) in an httpOnly cookie with `SameSite=Strict`, and logout deletes the cookie. A single dependency in `api/avhengigheter.py` reads the cookie, **checks that the account still exists** and returns `konto_id`, or else `IKKE_INNLOGGET`. No route reads the cookie itself. The frontend never sees the token and asks `GET /api/konto/meg` who is logged in. A token for a deleted account gives `IKKE_INNLOGGET`. Login errors use `FEIL_INNLOGGING` (401).
- **Session (AD-9):** Login, registration and logout use `fetch` plus client-side navigation, never a full page reload, so `AnalyseKontekst` survives. After a save, the reducer action `lagret` stores `analyse_id`. `cv_endret` and `annonse_endret` clear `analyse_id`. Nothing from the session goes to browser storage.
- **Save flow (AD-19):** `POST /api/analyser` takes `{navn, cv, annonse, nokkelord, nokkelord_token, lagret_cv_id?, trinn2?}`. The server checks the token (otherwise `NOKKELORD_UGYLDIG`), **recomputes the analysis in `core`** and stores its own `AnalyseResultat` snapshot. It never accepts a score or classification from the client. Trinn 2 text is re-checked with `core/sitatkontroll.py` and rejected with `SITATKONTROLL_FEILET` if it fails. When the session already has `analyse_id`, a re-save uses `PUT /api/analyser/{id}`. A `lagret_cv_id` is reused only if it belongs to the account and its decrypted text equals `cv`, and otherwise a new LAGRET_CV is created. Trinn 1/2 never accept `lagret_cv_id`: the client fetches the text with `GET /api/cver/{id}` and posts it as plain text. «Åpne» shows the stored snapshot unchanged. FR-21 reads from the snapshots.
- **Recurring gaps (AD-5):** Keywords are compared with `samme_nokkelord(a, b, sprak, med_synonymer=False)` from `core/klassifisering.py` (symmetric, lowercase, inflection endings stripped, no compound rule), and only within the same `sprak`.
- **Demo account (AD-14):** In demo mode, `demo.db` is deleted and recreated at every startup. `services/historikk.seed_demokonto()` creates `demo@seksti-sju.local` / `demo1234` (constants in `config.py`, repeated in the README) with one saved analysis per test pair, **going through the same path as `POST /api/analyser`**. At least one gap must recur, and a test checks this. Registration is allowed in demo mode, but those accounts vanish on restart. Normal mode uses `app.db` and has no demo account.
- **Routes (binding):** `POST /api/konto` · `POST /api/konto/logg-inn` · `POST /api/konto/logg-ut` · `GET /api/konto/meg` · `DELETE /api/konto` · `GET`/`POST /api/analyser` · `GET`/`PUT`/`DELETE /api/analyser/{id}` · `GET /api/cver` · `GET`/`DELETE /api/cver/{id}` · `GET /api/gap` · `GET /api/mine-data`.
- **Conventions:** Ids are UUID4 strings, and times are ISO 8601 UTC (the frontend shows the local date). `sprak` (`nb`/`en`) is included in history responses, and English content gets `lang="en"`. Errors follow `{"feil":[{kode,felt,detaljer}]}`, with `felt` ∈ `epost`/`passord`/…. New codes go in `core/feilkoder.py` and `frontend/lib/meldinger.ts` in the same commit. Logs record only route, method, status, duration and error code. Pydantic models in `api/skjema.py` are the source of truth, so regenerate `api-typer.ts` with `npm run typer`.

## UX & Interaction Patterns

- **Navigation (UX-DR6):** Under 700 px there is a fixed `bottom-tab-bar` at the bottom: 64 px tall, `surface` background, 2 px top border in `line-strong`, icon above label, tabs at least 44 px. The active tab gets the accent colour, a bold label and a rounded `canvas` surface (not colour alone). Logged out: **Analyse**, **Logg inn**. Logged in: **Analyse**, **Historikk**, **Mine data** (stories 4.4 and 4.6 add the last two). The tabs are a list of links, not ARIA tabs. Content gets a bottom margin. At 700 px and wider there is no tab bar, and the top bar holds the links instead. The menu shows «Logg inn» or «Logg ut».
- **Registration:** Heading «Dette lagrer vi». Text: «CV-er, stillingsannonser og resultater lagres kryptert, til du selv sletter dem. Når du ber om forslag, sendes teksten til språkmodellen. Du kan se alt som er lagret og slette det når som helst.» Checkbox: «Jeg har lest dette og samtykker.» Reached through «Logg inn» → «Opprett konto».
- **Login error:** «Feil e-post eller passord.» (always the same text)
- **Lagre:** Opens a dialog with a name field prefilled with the job title. Afterwards the screen shows «Lagret som «…»» for 3 s (e.g. «Lagret som «Trainee økonomi»»). A logged-out student who presses «Lagre» is sent to Registrer / logg inn and back to the analysis, which is still in the session.
- **Historikk:** One row per analysis with the date, name and score, and the actions «Åpne» and «Analyser lagret CV mot ny annonse». When empty: «Ingen lagrede analyser ennå. Gjør en analyse og trykk «Lagre»» with a link to Analyse (Mine data uses the same pattern). Gap list: «SQL: Ikke funnet i 3 av 5 analyser», largest first, labelled with the text from the newest analysis. With fewer than two analyses: «Gap som går igjen vises her når du har lagret to analyser.»
- **Delete confirmation:** A modal dialog, one level deep, with focus on «Avbryt» when it opens. Esc acts as «Avbryt». It uses the card style over a translucent `ink` scrim, with no shadow. Analysis: «Slette analysen «Trainee økonomi»? Det kan ikke angres.» with the buttons «Slett» / «Avbryt». Account: «Slette kontoen og alt som er lagret? Alle CV-er og analyser forsvinner for godt. Det kan ikke angres.» with the buttons «Slett alt» / «Avbryt».
- **Not found / not yours:** «Fant ikke dette.» It must never reveal whether the item exists.

## Cross-Story Dependencies

- Epic 4 starts only once Epic 3 is finished. It reuses the `core` analysis, `nokkelord_token` (`services/analyse.py`), `sitatkontroll` and `AnalyseKontekst` from Epics 1–3.
- 4.1 sets up the storage adapter and konto table → 4.2 auth dependency → 4.3 adds the LAGRET_CV/ANALYSE tables and the save path → 4.4/4.5/4.6 read and delete through it → 4.7 tests across all of them → 4.8 seeds the demo account through the 4.3 save path and needs 4.5 so that a gap recurs.
- The README (Story 1.11) must be updated with the demo login and the note on registering in demo mode.
