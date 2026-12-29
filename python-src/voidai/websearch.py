"""Keyless web search across free engines, so a query never spends credit.

Three sources, no API key on any of them: Wikipedia's search API, the Internet
Archive's metadata search (public-domain scans), and DuckDuckGo's HTML result
page. Each parser is a pure function over the response text, so the tests run
without a network.

The engines run with a timeout and a small page cap. A failure in one engine
returns that engine's error and leaves the others untouched; nothing retries in
a loop, because an unbounded retry against a free endpoint is how a shared IP
gets blocked.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Callable

USER_AGENT = "VOIDASI/0.7 (+https://github.com/jvoidial/void-ai-apk)"
TIMEOUT = 12
FREE_ONLY = (
    "Every engine here is keyless. None of them bills per query, so a search "
    "cannot draw on a paid balance."
)


@dataclass
class Result:
    title: str
    url: str
    snippet: str = ""
    engine: str = ""


def _get(url: str, timeout: int = TIMEOUT) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8", "replace")


def wikipedia_url(query: str, limit: int = 5) -> str:
    params = urllib.parse.urlencode(
        {"action": "query", "list": "search", "srsearch": query,
         "srlimit": limit, "format": "json", "utf8": 1})
    return "https://en.wikipedia.org/w/api.php?" + params


def parse_wikipedia(text: str) -> list[Result]:
    results = []
    for item in json.loads(text).get("query", {}).get("search", []):
        title = item.get("title", "")
        results.append(Result(
            title=title,
            url="https://en.wikipedia.org/wiki/" + urllib.parse.quote(title.replace(" ", "_")),
            snippet=re.sub(r"<[^>]+>", "", item.get("snippet", "")).strip(),
            engine="wikipedia"))
    return results


def archive_url(query: str, limit: int = 5) -> str:
    params = [
        ("q", query), ("rows", str(limit)), ("page", "1"), ("output", "json"),
        ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "year"), ("fl[]", "mediatype"),
    ]
    return "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params)


def parse_archive(text: str) -> list[Result]:
    results = []
    for doc in json.loads(text).get("response", {}).get("docs", []):
        identifier = doc.get("identifier", "")
        title = doc.get("title") or identifier
        if isinstance(title, list):
            title = title[0] if title else identifier
        results.append(Result(
            title=str(title),
            url="https://archive.org/details/" + urllib.parse.quote(identifier),
            snippet=str(doc.get("year") or doc.get("mediatype") or ""),
            engine="archive"))
    return results


def duckduckgo_url(query: str) -> str:
    return "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})


_RESULT_LINK = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>', re.S)
_RESULT_SNIPPET = re.compile(r'class="result__snippet"[^>]*>(?P<body>.*?)</a>', re.S)


def parse_duckduckgo(text: str) -> list[Result]:
    snippets = [re.sub(r"<[^>]+>", "", m.group("body")).strip()
                for m in _RESULT_SNIPPET.finditer(text)]
    results = []
    for index, match in enumerate(_RESULT_LINK.finditer(text)):
        href = match.group("href")
        if href.startswith("//duckduckgo.com/l/?uddg="):
            href = urllib.parse.unquote(href.split("uddg=", 1)[1].split("&", 1)[0])
        results.append(Result(
            title=re.sub(r"<[^>]+>", "", match.group("title")).strip(),
            url=href,
            snippet=snippets[index] if index < len(snippets) else "",
            engine="duckduckgo"))
    return results


ENGINES: dict[str, tuple[Callable[[str, int], str], Callable[[str], list[Result]]]] = {
    "wikipedia": (wikipedia_url, parse_wikipedia),
    "archive": (archive_url, parse_archive),
    "duckduckgo": (lambda query, limit=5: duckduckgo_url(query), parse_duckduckgo),
}


def search(query: str, engines: tuple[str, ...] = ("wikipedia", "archive", "duckduckgo"),
           limit: int = 5, timeout: int = TIMEOUT) -> tuple[list[Result], dict[str, str]]:
    """Merged results by engine order, deduplicated by URL, plus per-engine errors."""
    seen: set[str] = set()
    merged: list[Result] = []
    errors: dict[str, str] = {}
    for name in engines:
        build, parse = ENGINES[name]
        try:
            for result in parse(_get(build(query, limit), timeout))[:limit]:
                if result.url in seen:
                    continue
                seen.add(result.url)
                merged.append(result)
        except Exception as error:  # a blocked or slow engine must not stop the rest
            errors[name] = "%s: %s" % (type(error).__name__, error)
    return merged, errors
