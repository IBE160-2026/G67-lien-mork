"""Kryptering av innholdsfelter med Fernet og `ENCRYPTION_KEY` (AD-12).

Brukes av lagringsadapteren før innhold (CV-tekst, stillingsannonse, analysenavn, score,
analyseresultat og tekst fra trinn 2) skrives til databasen, og når det leses. Story 4.1
lager bare hjelperen; tabellene med innhold kommer i story 4.3.
"""

from __future__ import annotations

from cryptography.fernet import Fernet


class Kryptering:
    def __init__(self, nokkel: str) -> None:
        # Nøkkelen er sjekket i `config.py`; en ugyldig nøkkel gir `ValueError` her.
        self._fernet = Fernet(nokkel.encode("ascii"))

    def krypter(self, tekst: str) -> str:
        """Fernet-token (ASCII) for teksten. Samme tekst gir ulikt token hver gang."""
        return self._fernet.encrypt(tekst.encode("utf-8")).decode("ascii")

    def dekrypter(self, token: str) -> str:
        """Teksten bak tokenet. Feil nøkkel eller endret token gir `cryptography.fernet.InvalidToken`."""
        return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
