import json
import os
import re
import xml.etree.ElementTree as ET
from html import unescape
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

DEFAULT_FEED_SOURCES: list[tuple[str, str]] = [
    ("Investor.gov", "https://www.investor.gov/rss/alerts.xml"),
    ("Federal Reserve Education", "https://www.federalreserveeducation.org/"),
]

HOW_TO_GUIDES: list[dict[str, str]] = [
    {
        "title": "How to Build a Practical Budget (Federal Reserve Education)",
        "contents": (
            "List your after-tax income, separate fixed needs from flexible wants, and set "
            "spending limits you can review weekly and monthly."
        ),
        "full_contents": (
            "Step 1: List your monthly take-home pay and every recurring expense (housing, "
            "utilities, groceries, transportation, insurance).\n"
            "Step 2: Group remaining spending into clear categories and set a realistic limit "
            "for each period (Weekly, Monthly, or Yearly).\n"
            "Step 3: Check remaining balances mid-period so you can trim discretionary "
            "spending before hitting 100%.\n"
            "Tip: Keep a small buffer for irregular bills so one expense does not throw off "
            "your whole month."
        ),
        "source": "Federal Reserve Education",
        "url": "https://www.federalreserveeducation.org/teaching-resources/personal-finance/spending-budgeting/budgeting-101",
    },
    {
        "title": "How Compound Interest & Saving Work Together (Federal Reserve Education)",
        "contents": (
            "Saving early lets interest earn interest over time—making consistent deposits "
            "and clear goal deadlines much more effective than waiting."
        ),
        "full_contents": (
            "Step 1: Define a specific savings goal with a target dollar amount and deadline.\n"
            "Step 2: Compare the trade-off between spending now and saving for your goal so "
            "contributions happen consistently.\n"
            "Step 3: Let compound interest build on both your principal and prior interest "
            "over time.\n"
            "Tip: Even modest, regular additions compound noticeably when started early and "
            "paired with an emergency cushion."
        ),
        "source": "Federal Reserve Education",
        "url": "https://www.federalreserveeducation.org/teaching-resources/personal-finance/saving/keys-spending-and-saving",
    },
    {
        "title": "How to Vet Financial Offers & Avoid Scams (Investor.gov)",
        "contents": (
            "Pause on unsolicited or 'guaranteed return' offers, verify registration, and "
            "never rush into transferring funds or sharing sensitive details."
        ),
        "full_contents": (
            "Step 1: Slow down whenever an offer pressures you to act fast, promises "
            "guaranteed or unusually high returns, or starts unexpectedly on social media or "
            "messaging apps.\n"
            "Step 2: Verify whether the firm or individual is properly registered using "
            "official tools such as SEC/Investor.gov resources and FINRA BrokerCheck.\n"
            "Step 3: Never move money or share account/login details before independently "
            "confirming who you are dealing with.\n"
            "Tip: If an opportunity sounds too good to be true or bypasses normal checks, "
            "walk away and document the details."
        ),
        "source": "Investor.gov",
        "url": "https://www.investor.gov/introduction-investing/general-resources/news-alerts/alerts-bulletins",
    },
    {
        "title": "How to Make Personal Finance Decisions Step-by-Step (Federal Reserve Education)",
        "contents": (
            "Clarify the problem, list realistic alternatives, weigh trade-offs, pick an "
            "option, and review the outcome after trying it."
        ),
        "full_contents": (
            "Step 1: Define the financial choice or goal clearly.\n"
            "Step 2: List realistic options (for example: pay cash, save up first, or adjust "
            "a category limit).\n"
            "Step 3: Compare costs, benefits, and deadlines across each option.\n"
            "Step 4: Choose the option that fits your cash flow and long-term plans, then "
            "check how it worked out in practice."
        ),
        "source": "Federal Reserve Education",
        "url": "https://www.federalreserveeducation.org/teaching-resources/personal-finance/curriculum/making-personal-finance-decisions-curriculum",
    },
]


def _strip_html(raw_html: str) -> str:
    text = unescape(raw_html or "")
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _make_summary(text: str, max_len: int = 155) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) <= max_len:
        return cleaned
    return f"{cleaned[:max_len].rsplit(' ', 1)[0].rstrip('.,;')}..."


class KnowledgeService:
    """Provides Investor.gov & Federal Reserve Education guides, tips, and feed items."""

    def __init__(
        self,
        feed_sources: list[tuple[str, str]] | None = None,
        timeout_seconds: float = 4.0,
        max_per_source: int = 4,
        guides: list[dict[str, str]] | None = None,
    ):
        env_urls = (
            os.getenv("FIN_KNOWLEDGE_FEED_URLS")
            or os.getenv("FIN_KNOWLEDGE_API_URL")
            or ""
        ).strip()

        if feed_sources is not None:
            self.feed_sources = feed_sources
        elif env_urls:
            parsed: list[tuple[str, str]] = []
            for idx, part in enumerate(env_urls.split(","), start=1):
                url = part.strip()
                if url:
                    if "investor.gov" in url:
                        label = "Investor.gov"
                    elif "federalreserveeducation" in url:
                        label = "Federal Reserve Education"
                    else:
                        label = f"Source {idx}"
                    parsed.append((label, url))
            self.feed_sources = parsed or DEFAULT_FEED_SOURCES
        else:
            self.feed_sources = DEFAULT_FEED_SOURCES

        self.timeout_seconds = timeout_seconds
        self.max_per_source = max_per_source
        self.guides = guides or HOW_TO_GUIDES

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
                full_text = f"Guidance and alert published by {source_label}."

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

    def _fetch_feed_if_xml(self, source_label: str, url: str) -> list[dict[str, str]]:
        req = Request(
            url,
            headers={
                "Accept": "application/rss+xml, application/xml, text/xml",
                "User-Agent": "FIN-App/1.0",
            },
        )
        with urlopen(req, timeout=self.timeout_seconds) as resp:
            raw_body = resp.read().decode("utf-8", errors="replace").strip()

        if not raw_body or not raw_body.lstrip().startswith("<"):
            return []
        try:
            return self._parse_xml_feed(raw_body, source_label)
        except ET.ParseError:
            return []

    def getArticles(self, query: str = "") -> dict[str, Any]:
        cleaned_q = (query or "").strip().lower()
        combined: list[dict[str, str]] = [
            {
                "title": g["title"],
                "contents": g["contents"],
                "full_contents": g["full_contents"],
                "source": g["source"],
                "url": g.get("url", ""),
            }
            for g in self.guides
        ]

        live_added = False
        for source_label, url in self.feed_sources:
            try:
                fetched = self._fetch_feed_if_xml(source_label, url)
            except (URLError, TimeoutError, OSError, ValueError):
                continue

            for item in fetched:
                if item["title"].lower() not in {x["title"].lower() for x in combined}:
                    combined.append(item)
                    live_added = True

        if cleaned_q:
            combined = [
                a
                for a in combined
                if cleaned_q in a["title"].lower()
                or cleaned_q in a["full_contents"].lower()
                or cleaned_q in a["source"].lower()
            ]

        return {
            "source_mode": "hybrid_live" if live_added else "guides_and_tips",
            "articles": combined,
        }