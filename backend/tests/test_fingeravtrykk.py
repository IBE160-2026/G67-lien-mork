"""Fingeravtrykk (AD-18)."""

import hashlib
import re

from app.core.fingeravtrykk import fingeravtrykk


def test_stabilt_og_64_tegn_hex():
    a = fingeravtrykk("nokkelord", "1", "abc")
    assert a == fingeravtrykk("nokkelord", "1", "abc")
    assert re.fullmatch(r"[0-9a-f]{64}", a)


def test_ulik_inndata_gir_ulikt_fingeravtrykk():
    assert fingeravtrykk("nokkelord", "1", "abc") != fingeravtrykk("nokkelord", "1", "abd")


def test_kjent_verdi():
    forventet = hashlib.sha256('["nokkelord","1","abc"]'.encode("utf-8")).hexdigest()
    assert fingeravtrykk("nokkelord", "1", "abc") == forventet


def test_ikke_ascii_kodes_som_utf8_uten_escape():
    forventet = hashlib.sha256('["grense","pårørende"]'.encode("utf-8")).hexdigest()
    assert fingeravtrykk("grense", "pårørende") == forventet


def test_delene_kan_ikke_flyte_sammen():
    assert fingeravtrykk("ab", "c") != fingeravtrykk("a", "bc")
