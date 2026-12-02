// Lager lib/api-typer.ts fra lib/openapi.json med openapi-typescript (AD-16).
// Kjøres av `npm run typer` i repo-roten etter at backend har skrevet openapi.json.
import { readFile, writeFile } from "node:fs/promises";
import openapiTS, { astToString } from "openapi-typescript";

const LIB = new URL("../lib/", import.meta.url);
const KILDE = new URL("openapi.json", LIB);
const MAL = new URL("api-typer.ts", LIB);

const HODE =
  "// Generert — ikke rediger.\n" +
  "// Lages av `npm run typer` (repo-roten) fra Pydantic-modellene i backend/app/api/skjema.py.\n\n";

const skjema = JSON.parse(await readFile(KILDE, "utf8"));
const typer = astToString(await openapiTS(skjema));
await writeFile(MAL, HODE + typer.replace(/\r\n/g, "\n"), "utf8");
console.log("Skrev frontend/lib/api-typer.ts");
