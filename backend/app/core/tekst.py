"""Kanonisk tekst (AD-18): all tekst leses likt på alle maskiner."""

import re
import unicodedata

_LINJESLUTT = re.compile(r"\r\n?")


def kanoniser(tekst: str) -> str:
    """Unicode NFC, CRLF og CR til LF, BOM og nulltegn fjernet, mellomrom på
    slutten av hver linje fjernet og tomme linjer først og sist fjernet. Idempotent."""
    # BOM og nulltegn fjernes før NFC; ellers kan et kombinerende tegn bli stående
    # unormalisert ved siden av grunntegnet, og funksjonen ville ikke vært idempotent.
    tekst = tekst.replace("\ufeff", "").replace("\x00", "")
    tekst = unicodedata.normalize("NFC", tekst)
    tekst = _LINJESLUTT.sub("\n", tekst)
    linjer = [linje.rstrip() for linje in tekst.split("\n")]
    while linjer and not linjer[0]:
        linjer.pop(0)
    while linjer and not linjer[-1]:
        linjer.pop()
    return "\n".join(linjer)
