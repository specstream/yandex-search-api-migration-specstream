"""Yandex Search API v2 web search, answered by SpecStream. Standard library only, Python 3.9+.

The one line that moves: BASE. Yandex's path, JSON body, Api-Key header and base64 XML reply stay as they are.

    export SPECSTREAM_API_KEY=your_key
    python python/yandex_search.py "best ski resorts in Kazakhstan"
"""
from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from xml.etree import ElementTree as ET

BASE = os.environ.get("YANDEX_BASE_URL", "https://api.specstream.ai/yandex")  # was https://searchapi.api.cloud.yandex.net


class YandexError(RuntimeError):
    def __init__(self, status: int, code: int, message: str):
        super().__init__(f"HTTP {status} (code {code}): {message}")
        self.status, self.code, self.message = status, code, message


def web_search(text: str, search_type: str = "SEARCH_TYPE_COM", page: int = 0, groups_on_page: int = 10,
               key: str | None = None, **more) -> bytes:
    """POST /v2/web/search with Yandex's body. Returns the XML document that rawData holds."""
    key = key if key is not None else os.environ.get("SPECSTREAM_API_KEY", "")
    body = {
        "query": {"searchType": search_type, "queryText": text, "page": page},
        "groupSpec": {"groupMode": "GROUP_MODE_DEEP", "groupsOnPage": groups_on_page, "docsInGroup": 1},
        "responseFormat": "FORMAT_XML",
        **more,
    }
    request = urllib.request.Request(
        f"{BASE}/v2/web/search", data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Api-Key {key}", "Content-Type": "application/json", "User-Agent": "yandex-migration-example/1.0"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as reply:
            return base64.b64decode(json.load(reply).get("rawData") or "")
    except urllib.error.HTTPError as error:
        try:
            detail = json.load(error)
        except ValueError:
            detail = {}
        finally:
            error.close()
        raise YandexError(error.code, int(detail.get("code") or 0), str(detail.get("message") or error.reason)) from None


def _text(node) -> str:
    """The text of an element with its <hlword> highlights, or empty when the element is missing."""
    return "".join(node.itertext()).strip() if node is not None else ""


def documents(xml: bytes) -> tuple[list[dict], dict]:
    """The XML's docs as (url, domain, title, passage, modtime), and the response's error (code 15: no results)."""
    if not xml:
        return [], {}
    root = ET.fromstring(xml)
    error = root.find("response/error")
    docs = [
        {
            "url": _text(doc.find("url")),
            "domain": _text(doc.find("domain")),
            "title": _text(doc.find("title")),
            "passage": " ".join(_text(p) for p in doc.findall("passages/passage")).strip(),
            "modtime": _text(doc.find("modtime")),
        }
        for doc in root.iterfind("response/results/grouping/group/doc")
    ]
    return docs, ({"code": error.get("code"), "text": _text(error)} if error is not None else {})


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    try:
        docs, error = documents(web_search(" ".join(argv)))
    except YandexError as error:
        print(error, file=sys.stderr)
        return 1
    if error:
        print(f"Yandex error {error['code']}: {error['text']}")
    for n, d in enumerate(docs, 1):
        print(f"{n:>2}. {d['title']}\n    {d['url']}\n    {d['passage'][:200]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
