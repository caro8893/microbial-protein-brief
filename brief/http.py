"""One small helper for asking websites for data (shared by every source).

Why a helper? So every database call behaves the same way: it waits a sensible time,
identifies itself politely, and returns None (instead of crashing) when something
is missing, so the brief can report a gap instead of breaking.
"""

import time

import requests

HEADERS = {"User-Agent": "microbial-protein-brief/1.0 (free educational tool)"}
TIMEOUT_SECONDS = 15
RETRY_STATUSES = {429, 500, 502, 503, 504}  # "too busy" or "temporarily broken": worth one retry


class SourceError(Exception):
    """A database could not be reached (down, slow, or blocked)."""


def get_json(url: str, params: dict | None = None, not_found: tuple = (404,)):
    """Fetch a URL and return its JSON, or None if the thing simply doesn't exist.

    `not_found` lists the answers that mean "we have nothing for that" (usually 404).
    Some databases answer 400 instead, for example STRING for a species it does not cover.
    """
    for attempt in (1, 2):
        try:
            response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT_SECONDS)
        except requests.RequestException as error:
            if attempt == 2:
                raise SourceError("the website did not answer in time") from error
            time.sleep(2)
            continue
        if response.status_code in RETRY_STATUSES and attempt == 1:
            time.sleep(2)  # be polite: wait a moment before asking again
            continue
        break

    if response.status_code in not_found:
        return None
    if response.status_code == 204 or not response.content:
        return None
    if response.status_code != 200:
        raise SourceError(f"the website answered with error {response.status_code}")
    try:
        return response.json()
    except ValueError as error:
        raise SourceError("the website sent back something we could not read") from error
