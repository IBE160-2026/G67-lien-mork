"""PDF-adapteren (AD-22): eneste kode som importerer `pypdf`.

Leser teksten fra en PDF som ligger i minnet. Alle feil fra pypdf (ødelagt eller
kryptert fil, og uventede unntak på merkelige filer) blir `PDF_UGYLDIG`. pypdfs egen
logger slås av, slik at ingenting fra filen kan havne i loggen (AD-17).
"""

from __future__ import annotations

import io
import logging

from pypdf import PdfReader

from app.core.feilkoder import AppFeil, Feilkode

_pypdf_logg = logging.getLogger("pypdf")
_pypdf_logg.addHandler(logging.NullHandler())
_pypdf_logg.propagate = False
_pypdf_logg.setLevel(logging.CRITICAL + 1)


class PypdfLeser:
    """Implementerer `services.pdf.PdfLeser` med pypdf."""

    def les_tekst(self, data: bytes) -> str:
        try:
            leser = PdfReader(io.BytesIO(data))
            # Bare eierpassord (tom brukerpassord) kan leses; ellers er filen låst.
            if leser.is_encrypted and not leser.decrypt(""):
                raise AppFeil(Feilkode.PDF_UGYLDIG, felt="pdf")
            sider = [side.extract_text() or "" for side in leser.pages]
        except AppFeil:
            raise
        except Exception:  # noqa: BLE001 - unntaksteksten kan inneholde innhold fra filen
            raise AppFeil(Feilkode.PDF_UGYLDIG, felt="pdf") from None
        return "\n\n".join(sider)
