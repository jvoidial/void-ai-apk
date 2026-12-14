#!/usr/bin/env python3
"""Build the local VOIDAI knowledge-pack index.

The builder reads public catalog metadata and abstracts, not the full PDF or
Lean payloads. Every entry keeps its source URL, license, and commit so the
index stays auditable and does not imply that the bundled text is a proof.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import urllib.request
from collections import Counter
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pack_catalog import (  # noqa: E402
    paper_entries,
    patent_entries,
    pseudoscience_entries,
    science_entries,
)

DEFAULT_OUT = ROOT / "python-src" / "voidai" / "data" / "knowledge_packs.json"

MATH_REPO = "openai/math"
MATH_SHA = "0a7d702ba75db81ba09de7600adeefcd637588c1"
OSSU_REPO = "ossu/computer-science"
OSSU_SHA = "17275e47f3279992637d35383e6ac103f153d56e"

MATH_DISCLOSURE = (
    "Metadata and abstracts derived from the Apache-2.0 OpenAI Mathematics "
    "Manuscript Collection. PDFs and Lean artifacts are not bundled. Check the "
    "linked source. Some results are unformalized or may have issues; this index "
    "is not a proof, a verification, or a claim of omniscience."
)
OSSU_DISCLOSURE = (
    "Curriculum titles, links, and short descriptions derived from the MIT-licensed "
    "OSSU computer-science curriculum. Course content is hosted by the linked "
    "providers; this index is not a substitute for the courses."
)
SYMBOLIC_DISCLOSURE = (
    "User-supplied conceptual proposal, preserved as a labeled case study. It is "
    "not physics, engineering, medicine, or a validated result. No peer-reviewed "
    "mechanism, independent measurement, or replication is included. Do not "
    "present its equations as established laws or build hardware from it."
)


def _require_http_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("knowledge-pack URL must be absolute http(s)")
    return url


class _HttpRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _require_http_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_OPENER = urllib.request.build_opener(_HttpRedirectHandler())


def fetch_text(url: str, timeout: int = 60) -> str:
    url = _require_http_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": "VOIDAI-knowledge-pack-builder/1.0"})
    with _OPENER.open(request, timeout=timeout) as response:  # nosec B310 - URL validated above and in redirects
        return response.read().decode("utf-8")


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    url = _require_http_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": "VOIDAI-knowledge-pack-builder/1.0"})
    with _OPENER.open(request, timeout=timeout) as response:  # nosec B310 - URL validated above and in redirects
        return response.read()


def api_tree(repo: str, sha: str) -> list[dict[str, Any]]:
    url = _require_http_url("https://api.github.com/repos/%s/git/trees/%s?recursive=1" % (repo, sha))
    request = urllib.request.Request(url, headers={"User-Agent": "VOIDAI-knowledge-pack-builder/1.0"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", "Bearer " + token)
    with _OPENER.open(request, timeout=90) as response:  # nosec B310 - URL validated above and in redirects
        payload = json.loads(response.read().decode("utf-8"))
    return [item for item in payload.get("tree") or [] if item.get("type") == "blob"]


def tree_summary(tree: list[dict[str, Any]]) -> dict[str, Any]:
    extensions: Counter[str] = Counter()
    total = 0
    digest = hashlib.sha256()
    for item in sorted(tree, key=lambda row: row.get("path") or ""):
        path = str(item.get("path") or "")
        total += int(item.get("size") or 0)
        suffix = Path(path).suffix.lower() or "(none)"
        extensions[suffix] += 1
        digest.update(path.encode("utf-8"))
        digest.update(b"\0")
    return {
        "files": len(tree),
        "bytes": total,
        "extensions": dict(sorted(extensions.items())),
        "path_digest": digest.hexdigest(),
    }


def clean_html(text: str) -> str:
    text = re.sub(r"<a name=\"family-\d+\"></a>", "", text, flags=re.I)
    text = re.sub(r"<br\s*/?>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = text.replace("\u00a0", " ").replace("\u2003", " ").replace("\u2002", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def parse_math(contents: str, history: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    cells = re.findall(
        r"<tbody>\s*<tr>\s*<td>\s*(.*?)\s*</td>\s*</tr>\s*</tbody>",
        contents,
        re.S | re.I,
    )
    results: dict[str, dict[str, Any]] = {}
    manuscripts: list[dict[str, Any]] = []
    current = None
    family = None
    for cell in cells:
        anchor = re.search(r"family-(\d+)", cell)
        if anchor:
            family = anchor.group(1)
        text = clean_html(cell)
        result = re.match(r"\*\*(\d{3})\.\s*(.+?)\*\*\s*(.*)$", text, re.S)
        if result:
            result_id = result.group(1)
            title = result.group(2).strip().rstrip(".")
            summary = result.group(3).strip()
            results[result_id] = {
                "id": result_id,
                "title": title,
                "summary": summary,
                "family": family or result_id,
            }
            current = result_id
            continue
        link = re.search(r"&emsp;\[([^\]]+)\]\(([^)]+)\)", cell)
        if link and current:
            title = clean_html(link.group(1))
            relative = link.group(2).strip()
            abstract = clean_html(cell[link.end():])
            manuscripts.append({
                "id": "math-manuscript-%03d" % (len(manuscripts) + 1),
                "kind": "manuscript",
                "title": title,
                "summary": abstract,
                "url": "https://github.com/%s/blob/%s/%s" % (MATH_REPO, MATH_SHA, relative),
                "result": current,
                "result_title": results.get(current, {}).get("title", ""),
                "family": family or current,
            })

    result_entries = [
        {
            "id": "math-result-%s" % result_id,
            "kind": "result",
            "title": "%s. %s" % (result_id, item["title"]),
            "summary": item["summary"],
            "url": "https://github.com/%s/blob/%s/CONTENTS.md#family-%s"
            % (MATH_REPO, MATH_SHA, item["family"]),
            "family": item["family"],
        }
        for result_id, item in sorted(results.items())
    ]

    history_entries = []
    for match in re.finditer(r"^##\s+(.+?)\s*$", history, re.M):
        title = match.group(1).strip()
        if title.lower() == "history":
            continue
        body = history[match.end():]
        end = re.search(r"^##\s+", body, re.M)
        summary = clean_html(body[: end.start()] if end else body)
        if not summary:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        history_entries.append({
            "id": "math-history-%s" % slug,
            "kind": "history",
            "title": "OpenAI math update: %s" % title,
            "summary": summary,
            "url": "https://github.com/%s/blob/%s/history.md" % (MATH_REPO, MATH_SHA),
        })
    return result_entries, manuscripts, history_entries


def parse_ossu(readme: str) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    section = "OSSU curriculum"
    topics: list[str] = []
    collecting_topics = False
    for raw in readme.splitlines():
        line = raw.strip()
        heading = re.match(r"^#{2,4}\s+(.+?)\s*$", line)
        if heading:
            section = heading.group(1).strip()
            topics = []
            collecting_topics = False
            continue
        if line.startswith("**Topics covered**"):
            collecting_topics = True
            topics = []
            continue
        if collecting_topics:
            token = re.match(r"^`([^`]+)`$", line)
            if token:
                topics.append(token.group(1))
                continue
            if line:
                collecting_topics = False
        link = re.match(r"^\[([^\]]+)\]\(([^)]+)\)\s*\|", line)
        if not link:
            continue
        title = clean_html(link.group(1))
        url = link.group(2).strip()
        if not re.match(r"^https?://", url):
            url = "https://github.com/%s/blob/%s/%s" % (OSSU_REPO, OSSU_SHA, url)
        columns = [part.strip() for part in line.split("|")]
        summary = "Course in %s." % section
        if topics:
            summary += " Topics: %s." % ", ".join(topics[:8])
        entries.append({
            "id": "ossu-course-%03d" % (len(entries) + 1),
            "kind": "course",
            "title": title,
            "summary": summary,
            "url": url,
            "section": section,
            "duration": columns[1] if len(columns) > 1 else "",
            "effort": columns[2] if len(columns) > 2 else "",
            "prerequisites": columns[-2] if len(columns) > 4 else "",
            "topics": topics[:12],
        })
    return entries


def first_paragraph(text: str) -> str:
    cleaned = clean_html(text)
    for block in re.split(r"\n\s*\n", cleaned):
        block = block.strip()
        if block and not block.startswith("#") and not block.startswith("|"):
            return re.sub(r"\s+", " ", block)
    return ""


def document_entry(path: str, text: str, kind: str) -> dict[str, Any] | None:
    title_match = re.search(r"^#\s+(.+?)\s*$", text, re.M)
    title = title_match.group(1).strip() if title_match else Path(path).stem.replace("-", " ").title()
    summary = first_paragraph(text[title_match.end():] if title_match else text)
    if not summary:
        return None
    return {
        "id": "ossu-doc-%s" % re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-"),
        "kind": kind,
        "title": title,
        "summary": summary,
        "url": "https://github.com/%s/blob/%s/%s" % (OSSU_REPO, OSSU_SHA, path),
        "path": path,
    }


def symbolic_entries() -> list[dict[str, Any]]:
    common = {
        "kind": "unverified-proposal",
        "status": "unverified speculative proposal",
        "evidence": "No peer-reviewed mechanism, independent measurement, or replication is included.",
        "license": "User-supplied",
    }
    return [
        {
            **common,
            "id": "symbolic-bio-resonator-overview",
            "title": "Bio-Resonator Ignition and Boundary Cancellation (unverified proposal)",
            "summary": (
                "A user-supplied concept board claims a bio-resonator can reach self-sustained "
                "emission, cancel boundary stress, and produce zero net boundary work. The board "
                "mixes thermodynamic language with unverified device claims. Treat it as a "
                "symbolic/engineering hypothesis, not a measured result."
            ),
            "keywords": ["bio-resonator", "bio resonator", "boundary cancellation", "ignition", "zero boundary work", "newman"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
        {
            **common,
            "id": "symbolic-primal-triad",
            "title": "Primal Triad and Newmage-Newman Voltage (unverified proposal)",
            "summary": (
                "The board labels three nodes and a voltage integral V_NN. The notation is not a "
                "standard physics law, and the claimed membrane transduction range (25.88-50.82 mV) "
                "is not evidence of a self-powered device. Landauer's principle is a lower bound on "
                "dissipation, not a source of free energy."
            ),
            "keywords": ["primal triad", "newmage", "newman voltage", "vnn", "landauer", "membrane transduction"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
        {
            **common,
            "id": "symbolic-ness-corridor",
            "title": "NESS Breathing Corridor and Noise Recycling (unverified proposal)",
            "summary": (
                "The board claims a Kuramoto order parameter held in a 0.86-0.94 corridor at a "
                "0.10 Hz Mayer wave, with demon-ouroboros noise harvesting. These are conceptual "
                "control metaphors. No measured biological or physical device is presented."
            ),
            "keywords": ["ness", "kuramoto", "order parameter", "noise recycling", "mayer wave", "breathing corridor"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
        {
            **common,
            "id": "symbolic-acoustic-shear",
            "title": "6:5 Acoustic Shear and Boundary Stress Annihilation (unverified proposal)",
            "summary": (
                "The board mixes 528 Hz and 440 Hz carriers to claim an 88 Hz envelope and zero "
                "time-averaged normal stress. Beat frequencies are real; zero boundary work and "
                "stress-tensor nullification are not established by the diagram. The 6:5 ratio is a "
                "musical interval, not a validated cancellation mechanism."
            ),
            "keywords": ["528 hz", "440 hz", "88 hz", "acoustic shear", "cauchy stress", "boundary stress", "6:5"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
        {
            **common,
            "id": "symbolic-testbench",
            "title": "Bio-Resonator Testbench and Falsification Protocol (unverified proposal)",
            "summary": (
                "The proposed testbench lists microfluidics, a hydrophone, THz near-field spectroscopy, "
                "and a kinetic isotope effect benchmark with KIE values 8.0-10.2. Those instruments "
                "are real; the claimed device effect is not. The falsification switches are useful as "
                "a design discipline, not as evidence that the effect exists."
            ),
            "keywords": ["testbench", "microfluidics", "hydrophone", "thz", "kinetic isotope effect", "kie", "falsification"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
        {
            **common,
            "id": "symbolic-newman-law",
            "title": "Universal Newman's Law and Schur Complement Shield (unverified proposal)",
            "summary": (
                "The text presents Psi = chi * Omega - Delta as a universal keystone and claims "
                "invariant spectral gaps and boundary shielding. These are not standard results and "
                "the cited numbering is not a verifiable bibliography in the supplied material. Do "
                "not treat the equations as proven or as a physical law."
            ),
            "keywords": ["newman's law", "psi", "chi", "omega", "schur complement", "spectral gap", "boundary shield"],
            "boundary": SYMBOLIC_DISCLOSURE,
        },
    ]


def build(math_sha: str, ossu_sha: str) -> dict[str, Any]:
    math_contents = fetch_text("https://raw.githubusercontent.com/%s/%s/CONTENTS.md" % (MATH_REPO, math_sha))
    math_history = fetch_text("https://raw.githubusercontent.com/%s/%s/history.md" % (MATH_REPO, math_sha))
    math_readme = fetch_text("https://raw.githubusercontent.com/%s/%s/README.md" % (MATH_REPO, math_sha))
    math_results, math_manuscripts, math_updates = parse_math(math_contents, math_history)
    math_tree = tree_summary(api_tree(MATH_REPO, math_sha))

    ossu_readme = fetch_text("https://raw.githubusercontent.com/%s/%s/README.md" % (OSSU_REPO, ossu_sha))
    ossu_courses = parse_ossu(ossu_readme)
    ossu_tree = api_tree(OSSU_REPO, ossu_sha)
    ossu_documents = []
    for item in ossu_tree:
        path = str(item.get("path") or "")
        if not path.endswith(".md"):
            continue
        if path == "README.md" or path.startswith(".github/"):
            continue
        if not (path.startswith("coursepages/") or path.startswith("extras/") or path in {
            "FAQ.md", "CHANGELOG.md", "CONTRIBUTING.md", "CURRICULAR_GUIDELINES.md", "HELP.md",
        }):
            continue
        text = fetch_text("https://raw.githubusercontent.com/%s/%s/%s" % (OSSU_REPO, ossu_sha, path))
        kind = "course-page" if path.startswith("coursepages/") else "document"
        entry = document_entry(path, text, kind)
        if entry:
            ossu_documents.append(entry)

    science = science_entries()
    papers = paper_entries()
    patents = patent_entries()
    pseudoscience = pseudoscience_entries()

    return {
        "format": "voidai-knowledge-packs",
        "version": 1,
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "packs": {
            "openai-math": {
                "id": "openai-math",
                "title": "OpenAI Mathematics Manuscript Collection",
                "source": "https://github.com/%s" % MATH_REPO,
                "license": "Apache-2.0",
                "commit": math_sha,
                "disclosure": MATH_DISCLOSURE,
                "counts": {
                    "results": len(math_results),
                    "manuscripts": len(math_manuscripts),
                    "updates": len(math_updates),
                    "files": math_tree["files"],
                    "bytes": math_tree["bytes"],
                },
                "tree": math_tree,
                "entries": math_results + math_manuscripts + math_updates,
                "notes": math_readme.splitlines()[:12],
            },
            "ossu-cs": {
                "id": "ossu-cs",
                "title": "OSSU Computer Science Curriculum",
                "source": "https://github.com/%s" % OSSU_REPO,
                "license": "MIT",
                "commit": ossu_sha,
                "disclosure": OSSU_DISCLOSURE,
                "counts": {
                    "courses": len(ossu_courses),
                    "documents": len(ossu_documents),
                    "files": len(ossu_tree),
                    "bytes": sum(int(item.get("size") or 0) for item in ossu_tree),
                },
                "tree": tree_summary(ossu_tree),
                "entries": ossu_courses + ossu_documents,
            },
            "science": {
                "id": "science",
                "title": "Science and academic reference catalog",
                "source": "Curated public science, academic, and patent portals",
                "license": "See each source",
                "commit": "",
                "disclosure": (
                    "Curated catalog of public science and academic portals. It is "
                    "not a complete index of all science, and the linked source "
                    "controls its own data, terms, and accuracy."
                ),
                "counts": {"entries": len(science)},
                "entries": science,
            },
            "papers": {
                "id": "papers",
                "title": "Landmark papers across science and computing",
                "source": "Curated DOI, arXiv, and publisher links",
                "license": "See publisher",
                "commit": "",
                "disclosure": (
                    "Landmark-paper index with metadata and links only. It is not "
                    "a full-text archive, not a peer-review verdict, and not a "
                    "complete list of important papers."
                ),
                "counts": {"entries": len(papers)},
                "entries": papers,
            },
            "patents": {
                "id": "patents",
                "title": "Patent catalog and search portals",
                "source": "Public patent documents and patent search portals",
                "license": "Public patent documents; see each portal",
                "commit": "",
                "disclosure": (
                    "Patent documents record claims, not independent scientific "
                    "validation. Check jurisdiction, legal status, and current "
                    "terms before relying on a patent."
                ),
                "counts": {"entries": len(patents)},
                "entries": patents,
            },
            "pseudoscience": {
                "id": "pseudoscience",
                "title": "Pseudoscience and rejected-claim boundary catalog",
                "source": "Curated public science and health sources",
                "license": "See source",
                "commit": "",
                "disclosure": (
                    "Boundary catalog of claims that are pseudoscientific, rejected, "
                    "or contested. It is not medical advice and does not replace "
                    "professional care. Some entries are historical errors rather "
                    "than active claims."
                ),
                "counts": {"entries": len(pseudoscience)},
                "entries": pseudoscience,
            },
            "symbolic-research": {
                "id": "symbolic-research",
                "title": "Symbolic Bio-Resonator Proposal (labeled case study)",
                "source": "User-supplied images and notes",
                "license": "User-supplied",
                "commit": "",
                "disclosure": SYMBOLIC_DISCLOSURE,
                "counts": {"entries": 6},
                "entries": symbolic_entries(),
            },
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    parser.add_argument("--math-sha", default=MATH_SHA)
    parser.add_argument("--ossu-sha", default=OSSU_SHA)
    args = parser.parse_args(argv)

    data = build(args.math_sha, args.ossu_sha)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("wrote %s (%d bytes)" % (out, out.stat().st_size))
    for pack in data["packs"].values():
        print("- %s: %s" % (pack["id"], pack["counts"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
