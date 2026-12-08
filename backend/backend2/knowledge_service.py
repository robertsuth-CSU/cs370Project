import json
import os
import re
import xml.etree.ElementTree as ET
from html import unescape
from typing import Any
from urllib.error import URLError
from urllib.parse import quote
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
            "a single repair or medical copay does not force high-interest debt."
        ),
        "full_contents": (
            "Keep a dedicated savings buffer in a high-yield or separate savings account for "
            "unexpected bills, car repairs, or medical copays so a single surprise does not "
            "force high-interest credit card debt. Start with a clear target (such as $500 "
            "to $1,000, then build toward 1–3 months of essential expenses) and automate a "
            "small transfer right after payday so saving happens before discretionary spending."
        ),
        "source": "FIN Guide",
    },
    {
        "title": "Track Spending by Period, Not Just Day-to-Day",
        "contents": (
            "Comparing expenses against Weekly, Monthly, and Yearly budget limits helps you "
            "catch category creep early and adjust before hitting 100%."
        ),
        "full_contents": (
            "Comparing expenses against Weekly, Monthly, and Yearly budget limits helps you "
            "catch category creep early. Weekly windows work well for groceries, gas, and "
            "dining out, while Monthly and Yearly budgets keep rent, insurance, and annual "
            "renewals in view. Check remaining balances mid-period so you can trim spending "
            "before crossing your limit."
        ),
        "source": "FIN Guide",
    },
    {
        "title": "Separate Cash Flow from Long-Term Goals",
        "contents": (
            "Track income and expenses to see your true monthly net cash flow, and pair that "
            "with specific target amounts and deadlines for your financial goals."
        ),
        "full_contents": (
            "Your monthly net cash flow (income minus expenses) shows how much surplus you "
            "actually generate each month. Pair that surplus with concrete savings goals—each "
            "with a target dollar amount, current saved balance, and deadline—so you can "
            "measure progress clearly and avoid overcommitting money you need for bills."
        ),
        "source": "FIN Guide",
    },
]


def _strip_html(raw_html: str) -> str:
    text = unescape(raw_html or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _make_summary(text: str, max_len: int = 160) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[:max_len].rsplit(' ', 1)[0].rstrip('.,;')}..."


class KnowledgeService:
    """Fetches financial articles from CFPB/FDIC feeds and full-article search."""

    def __init__(
        self,
        feed_sources: list[tuple[str, str]] | None = None,
        timeout_seconds: float = 4.5,
        max_per_source: int = 5,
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
                    label = (
                        "CFPB"
                        if "consumerfinance.gov" in url
                        else ("FDIC" if "fdic.gov" in url else f"Feed {idx}")
                    )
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
            link_el = item.find("link")
            url_val = ""
            if link_el is not None:
                url_val = (link_el.text or link_el.attrib.get("href") or "").strip()

            title = _strip_html(title_el.text if title_el is not None and title_el.text else "")
            full_text = _strip_html(desc_el.text if desc_el is not None and desc_el.text else "")
            if not full_text and title:
                full_text = f"Official update published by {source_label}."

            if title and full_text:
                articles.append({
                    "title": title,
                    "contents": _make_summary(full_text),
                    "full_contents": full_text,
                    "source": source_label,
                    "url": url_val,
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
        return self._parse_xml_feed(raw_body, source_label)

    def searchFullArticles(self, query: str, limit: int = 4) -> list[dict[str, str]]:
        """Searches full-length finance/economics articles via Wikimedia API."""
        cleaned = (query or "").strip()
        if not cleaned:
            return []

        search_term = quote(f"{cleaned} finance OR budget OR savings OR banking")
        api_url = (
            "https://en.wikipedia.org/w/api.php?action=query&format=json"
            f"&prop=extracts&explaintext=1&exlimit={limit}&generator=search"
            f"&gsrsearch={search_term}&gsrlimit={limit}"
        )
        try:
            req = Request(
                api_url,
                headers={"Accept": "application/json", "User-Agent": "FIN-App/1.0 (student project)"},
            )
            with urlopen(req, timeout=self.timeout_seconds) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except (URLError, TimeoutError, json.JSONDecodeError, OSError):
            return []

        pages = (data.get("query") or {}).get("pages") or {}
        results: list[dict[str, str]] = []
        for page in pages.values():
            if not isinstance(page, dict):
                continue
            title = str(page.get("title") or "").strip()
            extract = re.sub(r"\s+", " ", str(page.get("extract") or "")).strip()
            if title and extract:
                results.append({
                    "title": title,
                    "contents": _make_summary(extract, max_len=170),
                    "full_contents": extract[:2200] + ("..." if len(extract) > 2200 else ""),
                    "source": "Encyclopedia (Full Article)",
                    "url": f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}",
                })
        return results

    def getArticles(self, query: str = "") -> dict[str, Any]:
        cleaned_q = (query or "").strip().lower()
        collected: list[dict[str, str]] = []
        source_mode = "fallback"

        for source_label, url in self.feed_sources:
            try:
                collected.extend(self._fetch_source(source_label, url))
            except (URLError, TimeoutError, ET.ParseError, OSError, ValueError):
                continue

        if collected:
            source_mode = "external_api"
        else:
            collected = [
                {
                    "title": item["title"],
                    "contents": item["contents"],
                    "full_contents": item.get("full_contents") or item["contents"],
                    "source": item["source"],
                    "url": item.get("url", ""),
                }
                for item in self.fallback_articles
            ]

        if cleaned_q:
            matched = [
                a
                for a in collected
                if cleaned_q in a["title"].lower()
                or cleaned_q in a["full_contents"].lower()
                or cleaned_q in a["source"].lower()
            ]
            full_matches = self.searchFullArticles(query)
            combined = matched + [
                item
                for item in full_matches
                if item["title"].lower() not in {m["title"].lower() for m in matched}
            ]
            return {
                "source_mode": "search_full" if full_matches else source_mode,
                "articles": combined,
            }

        return {
            "source_mode": source_mode,
            "articles": collected,
        }