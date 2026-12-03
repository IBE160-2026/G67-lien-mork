"""Bygger små, gyldige PDF-er for hånd i testene, så ingen binærfiler må sjekkes inn.

`lag_pdf(linjer)` gir én A4-side med linjene som tekstlag (Helvetica, WinAnsi); uten
linjer blir siden tom, som et skannet bilde uten tekst. xref-tabellen og `startxref`
regnes ut, så pypdf åpner filen uten å reparere den.

Med `eierpassord` krypteres filen med standardhåndtereren (RC4, 40 bit, R2) og tomt
brukerpassord, slik PDF-er med bare «ikke rediger»-begrensning er laget.
"""

from __future__ import annotations

import hashlib
import struct

# Utfyllingen fra PDF-standarden (algoritme 2), for passord kortere enn 32 byte.
_UTFYLL = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
_ID = bytes.fromhex("00112233445566778899aabbccddeeff")
_TILGANG = -44  # skriv ut og kopier, ikke endre


def _rc4(nokkel: bytes, data: bytes) -> bytes:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + nokkel[i % len(nokkel)]) % 256
        s[i], s[j] = s[j], s[i]
    ut = bytearray()
    i = j = 0
    for byte in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        ut.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(ut)


def _utfylt(passord: str) -> bytes:
    return (passord.encode("latin-1") + _UTFYLL)[:32]


def _kryptering(eierpassord: str) -> tuple[bytes, bytes]:
    """(filnøkkel, `/Encrypt`-ordbok) for RC4 40 bit med tomt brukerpassord."""
    o = _rc4(hashlib.md5(_utfylt(eierpassord)).digest()[:5], _utfylt(""))
    nokkel = hashlib.md5(_utfylt("") + o + struct.pack("<i", _TILGANG) + _ID).digest()[:5]
    u = _rc4(nokkel, _UTFYLL)
    ordbok = b"<< /Filter /Standard /V 1 /R 2 /O <%s> /U <%s> /P %d >>" % (
        o.hex().encode(),
        u.hex().encode(),
        _TILGANG,
    )
    return nokkel, ordbok


def _objektnokkel(nokkel: bytes, nr: int) -> bytes:
    return hashlib.md5(nokkel + nr.to_bytes(3, "little") + bytes(2)).digest()[:10]


def _pdf_streng(tekst: str) -> bytes:
    rå = tekst.encode("cp1252")
    return b"(" + rå.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)") + b")"


def lag_pdf(linjer: list[str] | None = None, eierpassord: str | None = None) -> bytes:
    side = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842]"
    objekter = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    ]
    if linjer:
        side += b" /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>"
        innhold = b"BT /F1 12 Tf 16 TL 72 770 Td " + b" T* ".join(
            _pdf_streng(linje) + b" Tj" for linje in linjer
        ) + b" ET"
        if eierpassord is not None:
            innhold = _rc4(_objektnokkel(_kryptering(eierpassord)[0], 4), innhold)
        objekter += [
            side,
            b"<< /Length %d >>\nstream\n" % len(innhold) + innhold + b"\nendstream",
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        ]
    else:
        objekter.append(side + b" >>")

    ut = bytearray(b"%PDF-1.4\n")
    posisjoner = []
    for nr, objekt in enumerate(objekter, start=1):
        posisjoner.append(len(ut))
        ut += b"%d 0 obj\n" % nr + objekt + b"\nendobj\n"
    xref = len(ut)
    ut += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekter) + 1)
    for pos in posisjoner:
        ut += b"%010d 00000 n \n" % pos
    ekstra = b""
    if eierpassord is not None:
        ekstra = b" /Encrypt " + _kryptering(eierpassord)[1]
        ekstra += b" /ID [<%s> <%s>]" % (_ID.hex().encode(), _ID.hex().encode())
    ut += b"trailer\n<< /Size %d /Root 1 0 R%s >>\nstartxref\n%d\n%%%%EOF\n" % (
        len(objekter) + 1,
        ekstra,
        xref,
    )
    return bytes(ut)
