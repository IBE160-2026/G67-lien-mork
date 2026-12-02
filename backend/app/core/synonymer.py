"""Synonymlisten (AD-23): produktdata i `synonymer.json`, lest som pakkeressurs.

Ingen annen kode har synonympar. `.docs/testdata/synonymliste.md` er dokumentasjonen;
en test sjekker at parene er like.
"""

import json
from functools import cache
from importlib.resources import files


@cache
def hent_synonymer() -> dict[str, list[tuple[str, str]]]:
    """Synonymparene per språk (`nb`, `en`), lest én gang."""
    rad = json.loads(files(__package__).joinpath("synonymer.json").read_text(encoding="utf-8"))
    return {sprak: [(a, b) for a, b in par] for sprak, par in rad.items()}
