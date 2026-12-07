"""One small helper for asking websites for data (shared by every source).

Why a helper? So every database call behaves the same way: it waits a sensible time,
identifies itself politely, and returns None (instead of crashing) when something
is missing, so the brief can report a gap instead of breaking.
"""

import requests

HEADERS = {"User-Agent": "microbial-protein-brief/0.1 (educational tool)"}
TIMEOUT_SECONDS = 30


class SourceError(Exception):
    """A database could not be reached (down, slow, or blocked)."""


def get_json(url: str, params: dict | None = None):
    """Fetch a URL and return its JSON, or None if the thing simply doesn't exist (404)."""
    try:
        response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT_SECONDS)
    except requests.RequestException as error:
        raise SourceError(f"Could not reach {url}: {error}") from error

    if response.status_code == 404:
        return None
    if response.status_code == 204 or not response.content:
        return None
    if response.status_code != 200:
        raise SourceError(f"{url} answered with status {response.status_code}")
    return response.json()
