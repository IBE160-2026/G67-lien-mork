# Review: versions and technology fit

- **Spine:** `../ARCHITECTURE-SPINE.md` (draft 2026-11-29)
- **Decision log:** `../.memlog.md`
- **Reviewed:** 2026-11-29
- **Lens:** Is each committed technology current and suitable? Was it checked against the registry, the web, or a real install, or only stated from memory? For a greenfield project: what does the starter actually set by default?

## Verdict

The version numbers are current. Every row in the Stack table matches npm or PyPI today, so the memlog's registry check holds. But checking versions one by one missed two real conflicts. **TypeScript 7.0.2 breaks `openapi-typescript` (AD-16).** **Next.js's 30-second proxy timeout is shorter than the backend's worst case for a language-model call (AD-2/AD-6).** The spine also takes no position on the defaults of the live Next.js starter. Fix the two HIGH findings before stories are written.

## How it was checked

| Method | What |
| --- | --- |
| `npm view` / PyPI JSON (2026-11-29) | All Stack rows, plus peer dependencies and `requires_python` |
| Real install in the scratchpad | `openapi-typescript@7.13.0` with `typescript@7.0.2`, with the `@typescript/typescript6` alias, and with `typescript@5.9.3`, run against an OpenAPI 3.1 document |
| Real build | `next@16.4.6` + `react@19.3.1` + `typescript@7.0.2` + `tailwindcss@4.3.5` (`@theme`) + `rewrites()` in `next.config.ts`, run with `next build`. A planted type error was used to confirm that type checking runs |
| Real scaffold | `create-next-app@16.4.6 --yes`, to see the live starter defaults |
| Package source | `next@16.4.6` `dist/server/lib/router-utils/proxy-request.js` and `config-shared.js` |
| Python resolve + introspection | The whole Python stack resolved together on CPython 3.12 (uv). Checked `anthropic==2.14.0` `messages.parse` signature, `ParsedMessage.parsed_output` and the `stop_reason` literals. Ran a `lingua` detection. Checked bcrypt 5 behaviour and FastAPI `UploadFile` without multipart |
| Web | Next.js docs (`rewrites`, lastUpdated 2026-09-28; `useTypeScriptCli`, 2026-08-03), the TypeScript 7.0 announcement, the Tailwind Next.js guide, the Node.js releases page |
| `claude-api` skill (cache 2026-11-03) | Model ID, pricing, effort/thinking defaults, structured outputs and refusal handling for `claude-haiku-5-5` |

## Findings

### F1 — HIGH — TypeScript 7.0.2 is incompatible with openapi-typescript 7.13.0 (AD-16, FR-28/SM-3)

- `openapi-typescript@7.13.0` declares `peerDependencies: { typescript: "^5.x" }`. With `typescript@7.0.2` in the same package, **`npm install` fails with ERESOLVE** (reproduced). The sensor's README step `npm install` would fail.
- Forcing it with `--legacy-peer-deps` installs, but `npm run typer` crashes. The error is `TypeError: Cannot read properties of undefined (reading 'createKeywordTypeNode')` at `openapi-typescript/dist/lib/ts.mjs:11`. The cause is that TS 7.0 ships no JavaScript compiler API: its `"."` export is just `lib/version.cjs`. Microsoft's 7.0 announcement confirms this and expects a new, different API in 7.1.
- The documented workaround, aliasing `typescript` to `npm:@typescript/typescript6`, also fails the `^5.x` peer (reproduced).
- With `typescript@5.9.3`, the run succeeds against an OpenAPI 3.1 schema: `anyOf [string, null]` becomes `string | null`, and an enum becomes a union.
- Next.js 16.4.6 itself is fine with TS 7: the build passed and the planted type error failed the build, because Next now uses the project-local `tsc` CLI by default. So the conflict is only between TS 7 and openapi-typescript.
- **Starter and preference both say TS 5.** `create-next-app@16.4.6` writes `"typescript": "^5"` (which resolves to 5.9.3), and `technology.md` says TypeScript 5.

**Fix:** In the Stack table, change TypeScript to **5.9.3** (or `^5.9`), and record in the memlog why it is not 7.x. If the group wants TS 7 anyway, keep `openapi-typescript` plus `typescript@5.9.3` only in the root `package.json`, and TS 7 only in `frontend/`. That works, but it is harder to explain, so it is not recommended for this group.

### F2 — HIGH — Next.js proxy times out at 30 s, but the backend may take longer (AD-2, AD-6, NFR-2/NFR-3, AD-15)

- In `next@16.4.6`, `proxy-request.js` sets `proxyTimeout: proxyTimeout === null ? undefined : proxyTimeout || 30000`. This applies to external `rewrites`, which is how AD-2 forwards `/api/*`. The value is configurable through `experimental.proxyTimeout` (present in `config-shared.js`).
- AD-6 sets the Anthropic `timeout=30`, and NFR-2/AD-11 allow one more attempt in services. So the worst case for trinn 2 is over 60 s, plus PDF parsing and `sitatkontroll`.
- After 30 s, Next drops the connection. The browser then gets a generic 500 / "socket hang up" instead of the `{"feil": {"kode": ...}}` contract. That breaks AD-15 and the EXPERIENCE timeout message, and the retry in services happens with no one waiting for the answer.

**Fix:** Add a rule to AD-2: set `experimental: { proxyTimeout: <ms> }` in `next.config.ts` above the backend's worst case (for example `120_000`). Alternatively, budget the language-model call so that two attempts plus overhead fit inside the proxy timeout, and name a single total time budget for NFR-3. Add a test that simulates a slow `generer` through the proxy.

### F3 — MEDIUM — The defaults of the live Next.js starter are not captured (greenfield)

`create-next-app@16.4.6 --yes` (scaffolded today) produces several defaults the spine does not mention:

- `next.config.ts` turns on **`cacheComponents: true`** and **`partialPrefetching: true`**. Cache Components changes the rendering model: uncached dynamic data must sit under `<Suspense>`. The spine assumes a client-state-driven app (`AnalyseKontekst` in the root layout, `/api/konto/meg` fetched by the client). That probably works, but a beginner group would meet unfamiliar build errors and would have to explain the setting.
- Tailwind is wired through the **`@tailwindcss/turbopack`** loader under `turbopack.rules`, not `@tailwindcss/postcss` + `postcss.config.mjs`. The Tailwind docs still show the PostCSS route. Both work: the PostCSS route was built here and passed.
- The starter writes `"typescript": "^5"`, `@types/node: ^20`, ESLint 9 with `eslint-config-next`, and React 19.3.0 (not 19.3.1).
- It writes a `frontend/AGENTS.md` block (`nextjs-agent-rules`) that **`next dev` re-adds** if it is removed. This interacts with the group's own AGENTS.md / `bmad-project-context` setup.

**Fix:** Add one line to the Structural Seed: "Frontend scaffolded with `npx create-next-app@16.4.6 frontend --yes` (no `src/`, App Router, Turbopack)". Make a decision on `cacheComponents`; the recommendation is to set it to `false` in v1 unless a story needs it. In the Stack table, name the Tailwind integration package (`@tailwindcss/turbopack` 4.3.5 as the starter sets it, or `@tailwindcss/postcss` 4.3.5). Decide whether `frontend/AGENTS.md` is committed.

### F4 — MEDIUM — Haiku 5.5 thinks by default, and that affects `max_tokens` and time (AD-6, NFR-2/NFR-3)

These points were verified in the `claude-api` skill:
- `claude-haiku-5-5` is the current Haiku.
- Pricing is $0.10 / $0.50 per MTok when the prompt is 100K tokens or fewer, and $0.50 / $2.50 above that.
- Structured outputs carry over to Haiku 5.5.
- There is **no server-side fallback** on refusal. The spine already handles refusal on the client side, which fits.

What the spine misses:
- **Adaptive thinking is on by default** and **effort defaults to `medium`**. Thinking tokens count toward `max_tokens`. If `max_tokens` is sized only for the JSON answer, the reply ends with `stop_reason: "max_tokens"`. AD-6 treats that as an NFR-2 failure, so the call is retried, which costs time and money.
- Thinking at `medium` also uses up part of the 30-second timeout (see F2).
- AD-6 does not set `max_tokens` or `effort`. `effort=low` is only in Deferred as an assumption, for keyword extraction only.
- Verified in SDK 2.14.0: `stop_reason` also includes `model_context_window_exceeded`.

**Fix:** Add to AD-6: an explicit `output_config={"effort": "low"}` for `hent_nokkelord`, an explicit effort for `generer`, and `max_tokens` per operation with room for thinking (for example ≥ 4–8K for trinn 2). Treat `model_context_window_exceeded` the same as `max_tokens`. On the SDK: `client.messages.parse(output_format=<Model>)` → `.parsed_output` was confirmed by inspecting the installed `anthropic==2.14.0`. `output_format=Model` is the supported helper argument. Only a raw `output_format={...}` dict on `create()` is deprecated in favour of `output_config.format`.

### F5 — MEDIUM — Python dependencies are missing, and bcrypt 5 behaves differently

- **`python-multipart`** is needed for `UploadFile`, which the PDF upload in FR-2 uses. With plain `fastapi==0.165.0`, defining an `UploadFile` route fails ("pip install python-multipart") (reproduced). It is not in the Stack table and not in AD-1. Add **python-multipart 0.0.34**. Avoid `fastapi[standard]`, which pulls in OpenTelemetry, fastapi-cli and more.
- **`httpx`** (0.29.0) is needed by FastAPI's `TestClient`, which the pytest tests of `api/` will use. Add it as a dev dependency. Note that AD-3 forbids `httpx` in `core/`; the `anthropic` 2.x SDK may use `httpx2`, so consider listing that too.
- **bcrypt 5.0.0** raises `ValueError: password cannot be longer than 72 bytes` (reproduced). Older versions truncated silently. `services/konto` should check the password length in UTF-8 bytes and return a feilkode, otherwise registration gives a 500.
- If the Pydantic schemas use `EmailStr`, `email-validator` (2.4.0) is also needed.

### F6 — LOW — Tool versions are pinned to the local machine, not the latest release

- **uv 0.12** is the local version (0.12.7). The latest is **0.13.10**. This is harmless, but the table reads as "current", and it isn't. Write "uv ≥ 0.12 (tested 0.12.7)" or upgrade.
- **Node.js 26** is LTS: the latest is 26.13.1, while 26.7.0 is installed locally. Next 16.4.6 needs `>=20.9.0`, so it is supported. For the sensor (SM-3), consider writing "Node ≥ 24 LTS (tested 26)" so that someone on 24 LTS isn't blocked. Optionally add `engines` to the root `package.json`.
- **Python 3.12** is correct and is the minimum, because `lingua-language-detector` 2.2.0 needs `>=3.12` (cp312 win_amd64/arm64 wheels exist; detection was verified). Pin `requires-python = ">=3.12"` plus `.python-version` = `3.12` so that `uv sync` does not pick something else.

## Confirmed OK (no action)

| Item | Evidence |
| --- | --- |
| next 16.4.6, react/react-dom 19.3.1, tailwindcss 4.3.5, concurrently 10.0.7, @playwright/test 1.65.1, openapi-typescript 7.13.0 | `npm view` = latest. React satisfies the Next peer `^19.0.0`. Playwright satisfies the Next peer `^1.51.1` |
| fastapi 0.165.0, uvicorn 0.55.0, pydantic 2.14.4, sqlalchemy 2.1.9, anthropic 2.14.0, pypdf 7.2.0, lingua 2.2.0, cryptography 50.0.2, bcrypt 5.0.0, pyjwt 2.15.1, pytest 9.2.0 | PyPI = latest. All `requires_python` values are satisfied by 3.12, and everything resolves together on 3.12 |
| `rewrites()` in `next.config.ts` for proxying to `http://127.0.0.1:8000` | Current docs (2026-09-28). The config loaded in a real 16.4.6 build. (`proxyClientMaxBodySize` applies only to `proxy.ts`, which is not used) |
| Tailwind 4 CSS-first (`@import "tailwindcss"` + `@theme` tokens, no `tailwind.config.js`) | Built and the token class was emitted. This matches the "CSS-variabler i Tailwind 4" convention |
| openapi-typescript and FastAPI's OpenAPI 3.1 | Generated correctly with TS 5.9.3 (nullable `anyOf`, enums) |
| `anthropic` 2.x `messages.parse(output_format=...)`, `parsed_output`, `stop_reason` `refusal` / `max_tokens` | Inspected in the installed 2.14.0 |
| `claude-haiku-5-5` model ID and price | `claude-api` skill (cached 2026-11-03); consistent with the memlog |
| Node 26 with Next 16.4.6 | `engines.node >=20.9.0`; Node 26 listed as LTS on nodejs.org |

## Gaps not confirmed

- Real Anthropic latency and thinking-token use for Haiku 5.5 at `low` / `medium` effort on this workload. No key was used; measure this in the first trinn-2 story (it is needed for F2/F4).
- Whether `cacheComponents: true` actually breaks the planned frontend. This was not tested; it is a decision to make, not a known defect.
