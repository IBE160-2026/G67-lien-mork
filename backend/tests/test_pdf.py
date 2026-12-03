"""PDF-utlesing (AD-22, FR-2): `services/pdf.py`, `adapters/pdf.py` og `POST /api/cv/pdf`.

PDF-ene bygges for hånd i testene (`tests/pdf_bygger.py`); kanttilfellet med en tom side
leses fra testsettet gjennom `adapters/testsett.py`.
"""

from __future__ import annotations

import io
import logging

import pytest
from fastapi.testclient import TestClient
from starlette.formparsers import MultiPartParser

from app.adapters.pdf import PypdfLeser
from app.adapters.testsett import Testsett
from app.api.cv import MAKS_KROPP
from app.config import Innstillinger
from app.core.feilkoder import AppFeil, Feilkode
from app.logg import LOGGER_NAVN
from app.main import lag_app
from app.services.pdf import BIT, MAKS_PDF, PdfService, les_inn
from tests.pdf_bygger import lag_pdf

LINJER = [
    "Ingrid Solberg",
    "Bachelor i økonomi og administrasjon (siste år), Bergen",
    "Excel, SQL og Power BI",
]
FILNAVN = "MARKOR-FILNAVN-Ingrid-CV.pdf"


@pytest.fixture(scope="module")
def tekst_pdf() -> bytes:
    return lag_pdf(LINJER)


@pytest.fixture(scope="module")
def tom_pdf() -> bytes:
    return Testsett().les_kanttilfelle_pdf("pdf-uten-tekst", "cv-uten-tekst.pdf")


@pytest.fixture
def service() -> PdfService:
    return PdfService(PypdfLeser())


def _feilkode(feil: pytest.ExceptionInfo[AppFeil]) -> tuple[Feilkode, str | None]:
    return feil.value.kode, feil.value.felt


class TellendeStrom:
    """En strøm som teller hvor mye som er lest, og gir data uten ende."""

    def __init__(self, start: bytes = b"%PDF-1.4\n", fyll: int = 0x20) -> None:
        self.start = start
        self.fyll = fyll
        self.lest = 0
        self.kall = 0

    def read(self, n: int = -1, /) -> bytes:
        assert n > 0, "skal alltid lese i biter"
        self.kall += 1
        del_ = (self.start + bytes([self.fyll]) * n)[:n] if self.lest == 0 else bytes([self.fyll]) * n
        self.lest += len(del_)
        return del_


class FastLeser:
    """En PDF-leser som alltid gir samme tekst."""

    def __init__(self, tekst: str) -> None:
        self.tekst = tekst

    def les_tekst(self, data: bytes) -> str:
        return self.tekst


# --- Tjenesten ---


def test_tekst_pdf_gir_kanonisk_tekst(service: PdfService, tekst_pdf: bytes):
    tekst = service.les_cv(io.BytesIO(tekst_pdf))
    assert tekst == "\n".join(LINJER)


def test_teksten_kanoniseres(tekst_pdf: bytes):
    leser = FastLeser("﻿\r\n  \r\nLinje en med tekst   \r\nLinje to med mer tekst\r\n\r\n")
    assert PdfService(leser).les_cv(io.BytesIO(tekst_pdf)) == (
        "Linje en med tekst\nLinje to med mer tekst"
    )


@pytest.mark.parametrize(
    "tekst",
    [
        "�" * 40 + "abc",  # erstatningstegn teller ikke
        "\x01\x02\x03\x07" * 10 + "abc",  # kontrolltegn teller ikke
        "​‎" * 20 + "abc",  # usynlige formattegn teller ikke
    ],
)
def test_bare_synlige_tegn_teller(tekst_pdf: bytes, tekst: str):
    with pytest.raises(AppFeil) as feil:
        PdfService(FastLeser(tekst)).les_cv(io.BytesIO(tekst_pdf))
    assert _feilkode(feil) == (Feilkode.PDF_UTEN_TEKST, "pdf")


def test_ensomme_surrogater_gir_ikke_feil(tekst_pdf: bytes):
    leser = FastLeser("Ingrid \ud800Solberg, Bergen og Oslo")
    tekst = PdfService(leser).les_cv(io.BytesIO(tekst_pdf))
    assert tekst == "Ingrid ?Solberg, Bergen og Oslo"
    tekst.encode("utf-8")


def test_pdf_med_bare_eierpassord_leses(service: PdfService):
    """«Ikke rediger»-PDF-er er kryptert med tomt brukerpassord; de skal kunne leses."""
    data = lag_pdf(LINJER, eierpassord="hemmelig")
    assert b"/Encrypt" in data and b"Ingrid" not in data
    assert service.les_cv(io.BytesIO(data)) == "\n".join(LINJER)


def test_tom_side_fra_testsettet_gir_pdf_uten_tekst(service: PdfService, tom_pdf: bytes):
    assert tom_pdf.startswith(b"%PDF-")
    # Kanttilfellet er en gyldig PDF som pypdf åpner; den har bare ingen tekst.
    assert PypdfLeser().les_tekst(tom_pdf) == ""
    with pytest.raises(AppFeil) as feil:
        service.les_cv(io.BytesIO(tom_pdf))
    assert _feilkode(feil) == (Feilkode.PDF_UTEN_TEKST, "pdf")


@pytest.mark.parametrize(
    ("linjer", "kode"),
    [
        (["1234567890123456789"], Feilkode.PDF_UTEN_TEKST),  # 19 ikke-blanke tegn
        (["1 2 3 4 5 6 7 8 9 0", "1 2 3 4 5 6 7 8 9"], Feilkode.PDF_UTEN_TEKST),
        (["12345678901234567890"], None),  # akkurat 20 er nok
    ],
)
def test_grensen_er_20_ikke_blanke_tegn(service: PdfService, linjer, kode):
    data = lag_pdf(linjer)
    if kode is None:
        assert service.les_cv(io.BytesIO(data)) == "12345678901234567890"
        return
    with pytest.raises(AppFeil) as feil:
        service.les_cv(io.BytesIO(data))
    assert _feilkode(feil) == (kode, "pdf")


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"Dette er en vanlig tekstfil, ikke en PDF.\n" * 3,
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 100,
        b" %PDF-1.4\n",  # må starte med %PDF-
        b"%PDF",
    ],
)
def test_ikke_pdf_gir_pdf_ugyldig(service: PdfService, data: bytes):
    with pytest.raises(AppFeil) as feil:
        service.les_cv(io.BytesIO(data))
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")


def test_ikke_pdf_kaller_ikke_adapteren():
    class Leser:
        kall = 0

        def les_tekst(self, data: bytes) -> str:
            Leser.kall += 1
            return "x" * 100

    with pytest.raises(AppFeil):
        PdfService(Leser()).les_cv(io.BytesIO(b"hei"))
    assert Leser.kall == 0


@pytest.mark.parametrize(
    "data",
    [
        b"%PDF-1.4\n" + b"x" * 1000,
        b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n%%EOF\n",
        lag_pdf(LINJER)[:-60],  # avkuttet
    ],
)
def test_odelagt_pdf_gir_pdf_ugyldig(service: PdfService, data: bytes):
    with pytest.raises(AppFeil) as feil:
        service.les_cv(io.BytesIO(data))
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")


def test_kryptert_pdf_gir_pdf_ugyldig(service: PdfService):
    """En PDF med brukerpassord (ukjent for oss) kan ikke leses."""
    data = lag_pdf(LINJER)
    o = "<" + "41" * 32 + ">"
    u = "<" + "42" * 32 + ">"
    kryptert = data.replace(
        b"/Root 1 0 R >>",
        b"/Root 1 0 R /Encrypt << /Filter /Standard /V 1 /R 2 /O "
        + o.encode()
        + b" /U "
        + u.encode()
        + b" /P -4 >> /ID [<00112233445566778899aabbccddeeff> <00112233445566778899aabbccddeeff>] >>",
    )
    assert kryptert != data
    with pytest.raises(AppFeil) as feil:
        service.les_cv(io.BytesIO(kryptert))
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")


def test_uventet_unntak_i_pypdf_blir_pdf_ugyldig(monkeypatch, tekst_pdf: bytes):
    import app.adapters.pdf as pdf_adapter

    def feiler(*args, **kwargs):
        raise RecursionError("innhold fra filen")

    monkeypatch.setattr(pdf_adapter, "PdfReader", feiler)
    with pytest.raises(AppFeil) as feil:
        PypdfLeser().les_tekst(tekst_pdf)
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")
    assert feil.value.__cause__ is None
    assert "innhold" not in str(feil.value)


def test_akkurat_5_mb_leses_inn():
    data = b"%PDF-" + b"x" * (MAKS_PDF - 5)
    assert len(les_inn(io.BytesIO(data))) == MAKS_PDF


def test_over_5_mb_avbrytes_uten_a_lese_videre():
    strom = TellendeStrom()
    with pytest.raises(AppFeil) as feil:
        les_inn(strom)
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")
    # Avbrutt i biten som gikk over grensen: aldri mer enn én bit over.
    assert MAKS_PDF < strom.lest <= MAKS_PDF + BIT
    assert strom.kall == MAKS_PDF // BIT + 1


def test_5_mb_pluss_1_gir_pdf_ugyldig_og_kaller_ikke_adapteren():
    class Leser:
        kall = 0

        def les_tekst(self, data: bytes) -> str:
            Leser.kall += 1
            return "x" * 100

    data = b"%PDF-" + b"x" * (MAKS_PDF - 4)
    assert len(data) == MAKS_PDF + 1
    with pytest.raises(AppFeil) as feil:
        PdfService(Leser()).les_cv(io.BytesIO(data))
    assert _feilkode(feil) == (Feilkode.PDF_UGYLDIG, "pdf")
    assert Leser.kall == 0


# --- Testsettet ---


@pytest.mark.parametrize(
    ("navn", "fil"),
    [
        ("pdf-uten-tekst", "finnes-ikke.pdf"),
        ("finnes-ikke", "cv-uten-tekst.pdf"),
        ("..", "cv-uten-tekst.pdf"),
        ("pdf-uten-tekst", "../pdf-uten-tekst/cv-uten-tekst.pdf"),
        ("pdf-uten-tekst", "forventet.md"),
    ],
)
def test_les_kanttilfelle_pdf_ugyldig_gir_keyerror(navn: str, fil: str):
    with pytest.raises(KeyError):
        Testsett().les_kanttilfelle_pdf(navn, fil)


# --- Ruten ---


def _last_opp(klient: TestClient, data: bytes, navn: str = FILNAVN, type_: str = "application/pdf"):
    return klient.post("/api/cv/pdf", files={"fil": (navn, data, type_)})


def _feil(svar, status: int, kode: str, felt: str | None) -> None:
    assert svar.status_code == status
    assert svar.json() == {"feil": [{"kode": kode, "felt": felt, "detaljer": None}]}


class SpionService:
    """Står i stedet for `PdfService` og husker om ruten kom så langt."""

    def __init__(self) -> None:
        self.kall = 0

    def les_cv(self, fil) -> str:
        self.kall += 1
        return "ok"


def test_rute_gir_teksten(klient: TestClient, tekst_pdf: bytes):
    svar = _last_opp(klient, tekst_pdf)
    assert svar.status_code == 200
    assert svar.json() == {"cv": "\n".join(LINJER)}


def test_rute_virker_i_normal_modus(gyldig_miljo, tom_env_fil, tekst_pdf: bytes):
    from app.config import les_innstillinger

    app = lag_app(les_innstillinger(miljo=gyldig_miljo, env_fil=tom_env_fil))
    svar = _last_opp(TestClient(app, raise_server_exceptions=False), tekst_pdf)
    assert svar.status_code == 200
    assert svar.json()["cv"].startswith("Ingrid Solberg")


def test_rute_tom_side_gir_pdf_uten_tekst(klient: TestClient, tom_pdf: bytes):
    _feil(_last_opp(klient, tom_pdf), 422, "PDF_UTEN_TEKST", "pdf")


def test_rute_tekstfil_gir_pdf_ugyldig(klient: TestClient):
    svar = _last_opp(klient, b"Ingrid Solberg\nCV som tekst\n", "cv.txt", "text/plain")
    _feil(svar, 400, "PDF_UGYLDIG", "pdf")


def test_rute_5_mb_pluss_1_gir_pdf_ugyldig(klient: TestClient):
    data = b"%PDF-" + b"x" * (MAKS_PDF - 4)
    _feil(_last_opp(klient, data), 400, "PDF_UGYLDIG", "pdf")


def test_rute_avviser_for_stor_kropp_pa_content_length(klient: TestClient):
    svar = klient.post(
        "/api/cv/pdf",
        content=b"x" * 10,
        headers={
            "content-type": "multipart/form-data; boundary=grense",
            "content-length": str(MAKS_KROPP + 1),
        },
    )
    _feil(svar, 400, "PDF_UGYLDIG", "pdf")


def _asgi_post(app, hoder: list[tuple[bytes, bytes]], kropp: bytes) -> tuple[int, dict]:
    """Kaller appen direkte over ASGI, så hodebytene kommer fram uendret (TestClient koder om)."""
    import json

    import anyio

    meldinger: list[dict] = []
    sendt = False

    async def receive() -> dict:
        nonlocal sendt
        if sendt:
            return {"type": "http.disconnect"}
        sendt = True
        return {"type": "http.request", "body": kropp, "more_body": False}

    async def send(melding: dict) -> None:
        meldinger.append(melding)

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/cv/pdf",
        "raw_path": b"/api/cv/pdf",
        "root_path": "",
        "query_string": b"",
        "headers": hoder,
        "server": ("test", 80),
        "client": ("127.0.0.1", 1234),
    }
    anyio.run(app, scope, receive, send)
    status = next(m["status"] for m in meldinger if m["type"] == "http.response.start")
    innhold = b"".join(m.get("body", b"") for m in meldinger if m["type"] == "http.response.body")
    return status, json.loads(innhold)


@pytest.mark.parametrize("lengde", [b"\xb2", b"\xb9\xb2", b"1e3", b"+10", b"-1", b"0x10"])
def test_rute_avviser_content_length_som_ikke_er_ascii_sifre(
    demo_innstillinger: Innstillinger, lengde: bytes
):
    """Hodet leses som latin-1, og `str.isdigit`/`int` godtar «²» og «¹²»; bare ASCII-sifre
    er en gyldig lengde."""
    app = lag_app(demo_innstillinger)
    status, kropp = _asgi_post(
        app,
        [(b"content-type", b"multipart/form-data; boundary=grense"), (b"content-length", lengde)],
        b"x",
    )
    assert (status, kropp) == (400, {"feil": [{"kode": "PDF_UGYLDIG", "felt": "pdf", "detaljer": None}]})


def _multipart(fyll: int):
    yield b'--grense\r\nContent-Disposition: form-data; name="fil"; filename="a.pdf"\r\n'
    yield b"Content-Type: application/pdf\r\n\r\n%PDF-1.4\n"
    for _ in range(fyll):
        yield b"x" * BIT
    yield b"\r\n--grense--\r\n"


def test_rute_avviser_for_stor_kropp_uten_content_length(demo_innstillinger: Innstillinger):
    """Uten `Content-Length` (chunked) telles kroppen mens den leses, og den avvises før
    tjenesten kalles. Kroppen er en fullstendig multipart-forespørsel, så uten grensen
    ville tjenesten fått filen."""
    app = lag_app(demo_innstillinger)
    spion = SpionService()
    app.state.pdf = spion
    tk = TestClient(app, raise_server_exceptions=False)
    hoder = {"content-type": "multipart/form-data; boundary=grense"}

    svar = tk.post("/api/cv/pdf", content=_multipart(MAKS_KROPP // BIT + 10), headers=hoder)
    _feil(svar, 400, "PDF_UGYLDIG", "pdf")
    assert spion.kall == 0

    # Kontroll: samme form under grensen når tjenesten.
    svar = tk.post("/api/cv/pdf", content=_multipart(1), headers=hoder)
    assert svar.status_code == 200
    assert spion.kall == 1


def test_rute_uten_fil_gir_ugyldig_foresporsel(klient: TestClient):
    svar = klient.post("/api/cv/pdf", data={"annet": "x"})
    assert svar.status_code == 400
    assert [f["kode"] for f in svar.json()["feil"]] == ["UGYLDIG_FORESPORSEL"]
    svar = klient.post("/api/cv/pdf", json={"fil": "x"})
    assert svar.status_code == 400
    assert [f["kode"] for f in svar.json()["feil"]] == ["UGYLDIG_FORESPORSEL"]


def test_opplastingen_skrives_aldri_til_disk(demo_innstillinger: Innstillinger):
    """Starlette legger opplastinger over `spool_max_size` i en midlertidig fil; grensen er hevet."""
    assert MultiPartParser.spool_max_size >= MAKS_KROPP
    sett: dict[str, object] = {}

    class Spion:
        def les_cv(self, fil) -> str:
            sett["rullet"] = getattr(fil, "_rolled", None)
            sett["storrelse"] = len(fil.read())
            return "ok"

    app = lag_app(demo_innstillinger)
    app.state.pdf = Spion()
    data = b"%PDF-" + b"x" * (MAKS_PDF - 5)
    svar = _last_opp(TestClient(app, raise_server_exceptions=False), data)
    assert svar.status_code == 200
    assert sett == {"rullet": False, "storrelse": MAKS_PDF}


def test_analyse_tar_ikke_imot_pdf(klient: TestClient, tekst_pdf: bytes):
    svar = klient.post("/api/analyse", files={"fil": (FILNAVN, tekst_pdf, "application/pdf")})
    assert svar.status_code == 400
    assert svar.json()["feil"][0]["kode"] == "UGYLDIG_FORESPORSEL"


def test_logg_har_ingen_tekst_eller_filnavn(
    demo_innstillinger: Innstillinger, tekst_pdf: bytes, tom_pdf: bytes, caplog, capsys
):
    app = lag_app(demo_innstillinger)
    tk = TestClient(app, raise_server_exceptions=False)
    with caplog.at_level(logging.DEBUG):
        ok = _last_opp(tk, tekst_pdf)
        tom = _last_opp(tk, tom_pdf)
        odelagt = _last_opp(tk, b"%PDF-1.4\nIngrid Solberg odelagt" + b"x" * 500)
        tekstfil = _last_opp(tk, "\n".join(LINJER).encode(), "MARKOR-FILNAVN.txt", "text/plain")

    assert [s.status_code for s in (ok, tom, odelagt, tekstfil)] == [200, 422, 400, 400]
    utskrift = capsys.readouterr()
    appens_logg = "\n".join(
        f"{r.name} {r.getMessage()} {r.exc_text or ''}"
        for r in caplog.records
        if not r.name.startswith("httpx")
    )
    alt = appens_logg + utskrift.out + utskrift.err
    for bit in [*LINJER, "Ingrid", "Solberg", "MARKOR-FILNAVN", ".pdf", ".txt"]:
        assert bit not in alt, bit
    assert not any(r.exc_info for r in caplog.records)

    linjer = [r.getMessage() for r in caplog.records if r.name == LOGGER_NAVN]
    assert any("rute=/api/cv/pdf status=200" in linje for linje in linjer)
    assert any("status=422" in linje and "feilkode=PDF_UTEN_TEKST" in linje for linje in linjer)
    assert sum("feilkode=PDF_UGYLDIG" in linje for linje in linjer) == 2
