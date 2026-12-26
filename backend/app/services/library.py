"""Documents of the Reading Room, the library of the project.

The list is read from the website once an hour. Without internet the last list,
or the list stored in library_documents.json, is used.
"""
import html
import json
import logging
import re
import threading
import time
from pathlib import Path

import requests

logger = logging.getLogger("app.library")

LIBRARY_HOST = "reading-room-12229.web.app"
LIBRARY_URL = f"https://{LIBRARY_HOST}/"
KEEP_SECONDS = 3600
TRY_AGAIN_SECONDS = 300
MAX_DOCUMENTS = 1000
MAX_PAGE_BYTES = 3_000_000
STORED = Path(__file__).with_name("library_documents.json")

# <a href="/d/name.html">Title</a> ... Category · 12 pages
_ENTRY = re.compile(r'<a\b[^>]*?href="(?:https://' + re.escape(LIBRARY_HOST) + r')?/?(?:d/)?([\w-]+\.html)"[^>]*>(.*?)</a>(.*?)(?=<a\b|</ul>|</main>|</body>|$)', re.S | re.I)
_DETAILS = re.compile(r"([^·|]{1,60}?)\s*[·|]\s*(\d+)\s*pages?\b", re.I)
_lock = threading.Lock()
_cache: dict = {"documents": None, "until": 0.0, "live": False}


def forget() -> None:
    _cache.update(documents=None, until=0.0, live=False)


def _text(part: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", part))).strip()


def read_list(page: str) -> list[dict]:
    """Documents in the page "All documents". Entries without category and pages are links to other pages."""
    found: dict[str, dict] = {}
    for name, inside, after in _ENTRY.findall(page):
        inside, after = _text(inside), _text(after)
        details = _DETAILS.search(after) or _DETAILS.search(inside)
        if not details:
            continue
        title = inside[:details.start()].strip() if details.string is inside else inside
        if title:
            found[name] = {"title": title[:200], "category": details[1].strip()[:60], "pages": int(details[2]), "url": f"{LIBRARY_URL}d/{name}"}
    return list(found.values())[:MAX_DOCUMENTS]


def documents(get=requests.get) -> tuple[list[dict], bool]:
    """(documents, live). live is False when the website could not be read."""
    with _lock:
        if _cache["documents"] is not None and time.monotonic() < _cache["until"]:
            return _cache["documents"], _cache["live"]
        try:
            answer = get(f"{LIBRARY_URL}d/", timeout=8)
            answer.raise_for_status()
            found = read_list(answer.content[:MAX_PAGE_BYTES].decode("utf-8", "replace"))
            if not found:
                raise ValueError("no documents in the page")
            _cache.update(documents=found, live=True, until=time.monotonic() + KEEP_SECONDS)
        except (requests.RequestException, ValueError) as exc:
            logger.warning("The library list was not read: %s", type(exc).__name__)
            old = _cache["documents"] or json.loads(STORED.read_text(encoding="utf-8"))
            _cache.update(documents=old, live=False, until=time.monotonic() + TRY_AGAIN_SECONDS)
        return _cache["documents"], _cache["live"]
