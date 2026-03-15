"""Async wrapper around arXiv API for searching and downloading papers.

Adapted from ARIS arxiv_fetch.py — uses stdlib urllib (sync) wrapped with asyncio.to_thread.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

logger = logging.getLogger(__name__)

_ATOM_NS = "http://www.w3.org/2005/Atom"
_API_BASE = "http://export.arxiv.org/api/query"
_USER_AGENT = "research-idea-engine/1.0"
_MIN_PDF_BYTES = 10_240
_NEW_STYLE_ID_RE = re.compile(r"^\d{4}\.\d{4,5}(v\d+)?$")
_OLD_STYLE_ID_RE = re.compile(r"^[A-Za-z.-]+/\d{7}(v\d+)?$")


def _normalize_id(arxiv_id: str) -> str:
    value = arxiv_id.strip()
    if "/abs/" in value:
        value = value.split("/abs/", 1)[1]
    if value.startswith("id:"):
        value = value[3:]
    if "v" in value.split(".")[-1]:
        value = value.rsplit("v", 1)[0]
    return value


def _looks_like_arxiv_id(value: str) -> bool:
    value = value.strip()
    return bool(_NEW_STYLE_ID_RE.match(value) or _OLD_STYLE_ID_RE.match(value))


def _api_url(query: str, max_results: int, start: int) -> str:
    query = query.strip()
    if query.startswith("id:") or _looks_like_arxiv_id(query):
        params = {"id_list": _normalize_id(query)}
    else:
        params = {
            "search_query": query,
            "start": start,
            "max_results": max_results,
            "sortBy": "relevance",
            "sortOrder": "descending",
        }
    return f"{_API_BASE}?{urllib.parse.urlencode(params)}"


def _fetch_atom(url: str) -> ET.Element:
    req = urllib.request.Request(url, headers={"User-Agent": _USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return ET.fromstring(resp.read())


def _parse_entry(entry: ET.Element) -> dict:
    raw_id = entry.findtext(f"{{{_ATOM_NS}}}id", "")
    arxiv_id = _normalize_id(raw_id)
    title = (entry.findtext(f"{{{_ATOM_NS}}}title", "") or "").strip().replace("\n", " ")
    abstract = (entry.findtext(f"{{{_ATOM_NS}}}summary", "") or "").strip().replace("\n", " ")
    published = (entry.findtext(f"{{{_ATOM_NS}}}published", "") or "")[:10]
    authors = [
        author.findtext(f"{{{_ATOM_NS}}}name", "")
        for author in entry.findall(f"{{{_ATOM_NS}}}author")
    ]
    categories = [
        cat.get("term", "")
        for cat in entry.findall(f"{{{_ATOM_NS}}}category")
        if cat.get("term")
    ]
    return {
        "id": arxiv_id,
        "title": title,
        "authors": authors,
        "abstract": abstract,
        "published": published,
        "categories": categories,
        "pdf_url": f"https://arxiv.org/pdf/{arxiv_id}.pdf",
        "abs_url": f"https://arxiv.org/abs/{arxiv_id}",
    }


def _search_sync(query: str, max_results: int = 10, start: int = 0) -> list[dict]:
    url = _api_url(query, max_results=max_results, start=start)
    root = _fetch_atom(url)
    return [_parse_entry(e) for e in root.findall(f"{{{_ATOM_NS}}}entry")]


def _download_sync(arxiv_id: str, output_dir: str = "papers") -> dict:
    clean_id = _normalize_id(arxiv_id)
    safe_id = clean_id.replace("/", "_")
    dest_dir = Path(output_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / f"{safe_id}.pdf"

    if dest.exists():
        return {"id": clean_id, "path": str(dest), "size_kb": dest.stat().st_size // 1024, "skipped": True}

    pdf_url = f"https://arxiv.org/pdf/{clean_id}.pdf"
    req = urllib.request.Request(pdf_url, headers={"User-Agent": _USER_AGENT})
    for attempt in (1, 2):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = resp.read()
            break
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 1:
                time.sleep(5)
                continue
            raise
    else:
        raise RuntimeError(f"Failed to download {pdf_url} after retries")

    if len(data) < _MIN_PDF_BYTES:
        raise ValueError(f"Downloaded file too small ({len(data)} bytes), likely an error page")

    dest.write_bytes(data)
    return {"id": clean_id, "path": str(dest), "size_kb": len(data) // 1024, "skipped": False}


async def search_arxiv(query: str, max_results: int = 10) -> list[dict]:
    """Search arXiv API asynchronously. Returns list of paper metadata dicts."""
    try:
        return await asyncio.to_thread(_search_sync, query, max_results)
    except Exception as e:
        logger.warning(f"arXiv search failed for '{query}': {e}")
        return []


async def download_arxiv_pdf(arxiv_id: str, output_dir: str = "papers") -> dict | None:
    """Download a paper PDF by arXiv ID. Returns metadata dict or None on failure."""
    try:
        return await asyncio.to_thread(_download_sync, arxiv_id, output_dir)
    except Exception as e:
        logger.warning(f"arXiv download failed for '{arxiv_id}': {e}")
        return None
