"""Fingeravtrykk (AD-18). Eneste sted i `backend/app` som bruker `hashlib`."""

import hashlib
import json


def fingeravtrykk(*deler: str) -> str:
    """Hex SHA-256 av den kompakte JSON-listen av delene, kodet som UTF-8."""
    data = json.dumps(list(deler), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
