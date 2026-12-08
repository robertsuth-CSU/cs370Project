import json
import os
import re
import xml.etree.ElementTree as ET
from html import unescape
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_FEED_SOURCES: list[tuple[str, str]] = [
    ("CFPB", "https://www.consumerfinance.gov/about-us/newsroom/feed/"),
    ("FDIC", "https://www.fdic.gov/rss.xml"),
]

FALLBACK_ARTICLES: list[dict[str, str]] = [
    {
        "title": "Build a Starter Emergency Cushion",
        "contents": (
            "Keep a dedicated savings buffer for unexpected bills and irregular expenses so "
            "a single repair or medical copay does not force high-interest debt. Start with "
            "a clear dollar target and automate small transfers right after payday."
        ),
        "source": "FIN Guide",
    },
    {
        "title": "Track Spending by Period, Not Just Day-to-Day",
        "contents": (
            "Comparing expenses against Weekly, Monthly, and Yearly budget limits helps you "
            "catch category creep early. Review remaining balances mid-period so you can adjust "
            "discretionary categories before hitting 100%."
        ),
        "source": "FIN Guide",
    },
    {
        "title": "Separate Cash Flow from Long-Term Goals",
        "contents": (
            "Track income and expenses to see your true monthly net cash flow, and pair that "
            "with specific target amounts and deadlines for goals like a car, travel, or "
            "emergency reserves so progress stays measurable."
        ),
        "source": "FIN Guide",
    },
]


def _strip_html(raw_html: str) -> str:
    text = unescape(raw_html or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


class KnowledgeService:
    """Fetches financial articles from CFPB/FDIC RSS/XML or JSON feeds, with fallback."""

    def __init__(
        self,
        feed_sources: list[tuple[str, str]] | None = None,
        timeout_seconds: float = 4.0,
        max_per_source: int = 4,
        fallback_articles: list[dict[str, str]] | None = None,
    ):
        env_urls = (
            os.getenv("FIN_KNOWLEDGE_FEED_URLS")
            or os.getenv("FIN_KNOWLEDGE_API_URL")
            or ""
        ).strip()

        if feed_sources is not None:
            self.feed_sources = feed_sources
        elif env_urls:
            parsed_sources: list[tuple[str, str]] = []
            for idx, part in enumerate(env_urls.split(","), start=1):
                url = part.strip()
                if url:
                    label = "CFPB" if "consumerfinance.gov" in url else ("FDIC" if "fdic.gov" in url else f"Feed {idx}")
                    parsed_sources.append((label, url))
            self.feed_sources = parsed_sources or DEFAULT_FEED_SOURCES
        else:
            self.feed_sources = DEFAULT_FEED_SOURCES

        self.timeout_seconds = timeout_seconds
        self.max_per_source = max_per_source
        self.fallback_articles = fallback_articles or FALLBACK_ARTICLES

    def _parse_xml_feed(self, xml_text: str, source_label: str) -> list[dict[str, str]]:
        root = ET.fromstring(xml_text)
        articles: list[dict[str, str]] = []

        # Standard RSS 2.0 (<channel><item>...) and Atom (<entry>...)
        items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
        for item in items:
            title_el = (
                item.find("title")
                if item.find("title") is not None
                else item.find("{http://www.w3.org/2005/Atom}title")
            )
            desc_el = (
                item.find("description")
                if item.find("description") is not None
                else (
                    item.find("summary")
                    if item.find("summary") is not None
                    else item.find("{http://www.w3.org/2005/Atom}summary")
                )
            )
            title = _strip_html(title_el.text if title_el is not None and title_el.text else "")
            contents = _strip_html(desc_el.text if desc_el is not None and desc_el.text else "")
            if not contents and title:
                contents = f"Official update published by {source_label}."

            if title and contents:
                articles.append({
                    "title": title,
                    "contents": contents[:450] + ("..." if len(contents) > 450 else ""),
                    "source": source_label,
                })
            if len(articles) >= self.max_per_source:
                break

        return articles

    def _parse_json_feed(self, json_text: str, source_label: str) -> list[dict[str, str]]:
        parsed: Any = json.loads(json_text)
        if isinstance(parsed, list):
            raw_items = parsed
        elif isinstance(parsed, dict):
            for key in ("articles", "items", "results", "data"):
                if isinstance(parsed.get(key), list):
                    raw_items = parsed[key]
                    break
            else:
                raw_items = []
        else:
            raw_items = []

        articles: list[dict[str, str]] = []
        for entry in raw_items:
            if not isinstance(entry, dict):
                continue
            title = _strip_html(str(entry.get("title") or entry.get("name") or ""))
            contents = _strip_html(
                str(
                    entry.get("contents")
                    or entry.get("content")
                    or entry.get("description")
                    or entry.get("summary")
                    or ""
                )
            )
            source = _strip_html(str(entry.get("source") or source_label))
            if title and contents:
                articles.append({
                    "title": title,
                    "contents": contents[:450] + ("..." if len(contents) > 450 else ""),
                    "source": source,
                })
            if len(articles) >= self.max_per_source:
                break
        return articles

    def _fetch_source(self, source_label: str, url: str) -> list[dict[str, str]]:
        req = Request(
            url,
            headers={
                "Accept": "application/rss+xml, application/xml, text/xml, application/json",
                "User-Agent": "FIN-App/1.0",
            },
        )
        with urlopen(req, timeout=self.timeout_seconds) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace").strip()

        if not raw_body:
            return []

        if raw_body.startswith(("{", "[")):
            return self._parse_json_feed(raw_body, source_label)
        return self._parse_xml_feed(raw_body, source_label)

    def getArticles(self) -> dict[str, Any]:
        collected: list[dict[str, str]] = []
        for source_label, url in self.feed_sources:
            try:
                collected.extend(self._fetch_source(source_label, url))
            except (URLError, TimeoutError, ET.ParseError, json.JSONDecodeError, OSError, ValueError):
                continue

        if collected:
            return {
                "source_mode": "external_api",
                "articles": collected,
            }

        return {
            "source_mode": "fallback",
            "articles": list(self.fallback_articles),
        }