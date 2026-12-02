"""`GET /api/demo/testpar`: testparene for demoskjermen, uten fasit (AD-8)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.avhengigheter import hent_testsett
from app.api.skjema import TestparSvar
from app.services.demo import TestsettKilde, liste_testpar

router = APIRouter(prefix="/api/demo")


@router.get("/testpar", response_model=list[TestparSvar])
def hent_testpar(
    testsett: Annotated[TestsettKilde | None, Depends(hent_testsett)],
) -> list[TestparSvar]:
    return [
        TestparSvar(
            id=par.id,
            fagfelt=par.fagfelt,
            stillingstittel=par.stillingstittel,
            sprak=par.sprak,  # type: ignore[arg-type]
            cv=par.cv,
            annonse=par.annonse,
        )
        for par in liste_testpar(testsett)
    ]
