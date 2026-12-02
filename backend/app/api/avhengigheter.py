"""Avhengigheter for rutene. Rutene får tilstand fra `app.state` bare herfra (AD-3)."""

from fastapi import Request

from app.config import Innstillinger


def hent_innstillinger(request: Request) -> Innstillinger:
    return request.app.state.innstillinger


def hent_prompt_versjon(request: Request) -> str:
    return request.app.state.prompt_versjon
