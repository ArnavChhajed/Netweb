"""Agent 1 (News Fetcher): Fetches latest biotech news from Google News, PubMed, and arXiv."""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Dict, List, Optional, Sequence
from urllib.parse import quote_plus

import feedparser
import requests

_HTML_TAG_RE = re.compile(r"<[^>]+>")
_WHITESPACE_RE = re.compile(r"\s+")

DEFAULT_SOURCES = ("google_news", "pubmed", "arxiv")
REQUEST_TIMEOUT_S = 15
USER_AGENT = "BiotechNewsAutomation/1.0 (+https://github.com/ArnavChhajed/Netweb)"


def _extract_xml_text(element: ET.Element) -> str:
    """Extract text from a PubMed XML element while preserving superscripts (e.g., 10<sup>5</sup> -> 10^5)."""
    chunks: List[str] = []
    if element.text:
        chunks.append(element.text)
    for child in element:
        child_text = _extract_xml_text(child)
        tag = child.tag.lower().rsplit("}", 1)[-1]
        if tag == "sup" and child_text.strip():
            chunks.append(f"^{child_text.strip()}")
        else:
            chunks.append(child_text)
        if child.tail:
            chunks.append(child.tail)
    return "".join(chunks)


def _clean_text(raw: str, max_len: int = 350, strip_html: bool = True) -> str:
    """Optionally strip HTML tags, unescape entities, collapse whitespace, and truncate cleanly."""
    if not raw:
        return ""
    text = html.unescape(_HTML_TAG_RE.sub(" ", raw)) if strip_html else raw
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if strip_html:
        text = re.sub(r"\s+([.,!?;:])", r"\1", text)
    if len(text) > max_len:
        return text[: max_len - 3].rstrip() + "..."
    return text


class NewsFetcher:
    """Agent 1: Fetches biotech news from Google News RSS, PubMed E-utilities, and arXiv API."""

    def __init__(self, timeout: int = REQUEST_TIMEOUT_S):
        self.timeout = timeout
        self.headers = {"User-Agent": USER_AGENT}
        self.sources = {
            "google_news": "https://news.google.com/rss/search?q={query}&hl=en-US&gl=US&ceid=US:en",
            "pubmed_esearch": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            "pubmed_esummary": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
            "pubmed_efetch": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi",
            "arxiv": "https://export.arxiv.org/api/query",
        }

    def fetch_news(
        self,
        topic: str,
        max_articles: int = 5,
        sources: Optional[Sequence[str]] = None,
    ) -> List[Dict]:
        """Fetch, deduplicate, and sort biotech articles across selected sources."""
        topic = topic.strip()
        if not topic:
            return []

        active_sources = [s for s in (sources or DEFAULT_SOURCES) if s in DEFAULT_SOURCES]
        if not active_sources:
            active_sources = list(DEFAULT_SOURCES)

        # Request up to max_articles per source so empty sources never leave briefings underfilled;
        # round-robin interleaving below still balances all active sources before slicing.
        per_source = max(1, max_articles)

        fetchers = {
            "google_news": self._fetch_google_news,
            "pubmed": self._fetch_pubmed,
            "arxiv": self._fetch_arxiv,
        }

        buckets: List[List[Dict]] = []
        for src in active_sources:
            buckets.append(fetchers[src](topic, per_source))

        # Round-robin interleave so all active sources are represented before truncating.
        interleaved: List[Dict] = []
        seen_keys: set[str] = set()
        max_bucket_len = max((len(b) for b in buckets), default=0)

        for idx in range(max_bucket_len):
            for bucket in buckets:
                if idx < len(bucket):
                    article = bucket[idx]
                    dedup_key = article["title"].strip().lower()
                    if dedup_key and dedup_key not in seen_keys:
                        seen_keys.add(dedup_key)
                        interleaved.append(article)

        selected = interleaved[:max_articles]
        selected.sort(key=lambda x: x["date"], reverse=True)
        return selected

    def _fetch_google_news(self, topic: str, max_articles: int) -> List[Dict]:
        """Fetch biotech news articles from Google News RSS."""
        try:
            enhanced_query = f"{topic} (biotech OR biotechnology OR pharmaceutical)"
            url = self.sources["google_news"].format(query=quote_plus(enhanced_query))
            response = requests.get(url, headers=self.headers, timeout=self.timeout)
            response.raise_for_status()

            feed = feedparser.parse(response.text)
            articles: List[Dict] = []
            for entry in feed.entries[:max_articles]:
                title = _clean_text(getattr(entry, "title", ""), max_len=250)
                if not title:
                    continue
                articles.append(
                    {
                        "title": title,
                        "url": getattr(entry, "link", ""),
                        "description": _clean_text(getattr(entry, "summary", "")),
                        "date": self._parse_date(getattr(entry, "published", "")),
                        "source": "Google News",
                    }
                )
            return articles
        except Exception as exc:
            print(f"Error fetching Google News: {exc}")
            return []

    def _fetch_pubmed(self, topic: str, max_articles: int) -> List[Dict]:
        """Fetch recent biomedical research articles from PubMed (NCBI E-utilities)."""
        try:
            search_params = {
                "db": "pubmed",
                "term": f"{topic}",
                "retmax": max_articles,
                "sort": "pub date",
                "retmode": "json",
            }
            search_resp = requests.get(
                self.sources["pubmed_esearch"],
                params=search_params,
                headers=self.headers,
                timeout=self.timeout,
            )
            search_resp.raise_for_status()
            id_list = search_resp.json().get("esearchresult", {}).get("idlist", [])
            if not id_list:
                return []

            summary_params = {
                "db": "pubmed",
                "id": ",".join(id_list),
                "retmode": "json",
            }
            summary_resp = requests.get(
                self.sources["pubmed_esummary"],
                params=summary_params,
                headers=self.headers,
                timeout=self.timeout,
            )
            summary_resp.raise_for_status()
            result_map = summary_resp.json().get("result", {})
            abstracts = self._fetch_pubmed_abstracts(id_list)

            articles: List[Dict] = []
            for pmid in id_list:
                item = result_map.get(pmid)
                if not isinstance(item, dict):
                    continue
                title = _clean_text(item.get("title", ""), max_len=250)
                if not title:
                    continue
                journal = item.get("fulljournalname") or item.get("source") or "PubMed"
                authors = [a.get("name", "") for a in item.get("authors", [])[:3] if a.get("name")]
                author_str = ", ".join(authors) + (" et al." if len(item.get("authors", [])) > 3 else "")
                pubdate = item.get("pubdate", "")
                epubdate = item.get("epubdate", "")
                effective_date_str = epubdate or pubdate
                desc_parts = [f"Published in {journal}"]
                if author_str:
                    desc_parts.append(f"by {author_str}")
                if effective_date_str:
                    desc_parts.append(f"({effective_date_str})")
                citation = " ".join(desc_parts) + "."
                abstract = abstracts.get(pmid, "")
                description = f"{abstract} ({citation})" if abstract else citation

                articles.append(
                    {
                        "title": title,
                        "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                        "description": _clean_text(description, max_len=600, strip_html=False),
                        "date": self._parse_date(effective_date_str),
                        "source": "PubMed",
                    }
                )
            return articles
        except Exception as exc:
            print(f"Error fetching PubMed: {exc}")
            return []

    def _fetch_pubmed_abstracts(self, pmids: List[str]) -> Dict[str, str]:
        """Fetch PubMed abstracts in one batched efetch XML call."""
        if not pmids:
            return {}
        try:
            resp = requests.get(
                self.sources["pubmed_efetch"],
                params={"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"},
                headers=self.headers,
                timeout=self.timeout,
            )
            resp.raise_for_status()
            root = ET.fromstring(resp.text)
            abstracts: Dict[str, str] = {}
            for article_el in root.findall(".//PubmedArticle"):
                pmid_el = article_el.find(".//MedlineCitation/PMID")
                if pmid_el is None or not pmid_el.text:
                    continue
                parts = [
                    _extract_xml_text(ab).strip()
                    for ab in article_el.findall(".//Abstract/AbstractText")
                    if _extract_xml_text(ab).strip()
                ]
                if parts:
                    abstracts[pmid_el.text.strip()] = _clean_text(
                        " ".join(parts), max_len=500, strip_html=False
                    )
            return abstracts
        except Exception:
            return {}

    def _fetch_arxiv(self, topic: str, max_articles: int) -> List[Dict]:
        """Fetch recent quantitative biology / biophysics preprints from arXiv API."""
        try:
            terms = [f"all:{tok}" for tok in re.findall(r"[A-Za-z0-9\-]+", topic)]
            topic_expr = " AND ".join(terms) if terms else f'all:"{topic}"'
            query = f"({topic_expr}) AND (cat:q-bio* OR cat:physics.bio-ph)"
            params = {
                "search_query": query,
                "start": 0,
                "max_results": max_articles,
                "sortBy": "submittedDate",
                "sortOrder": "descending",
            }
            response = requests.get(
                self.sources["arxiv"],
                params=params,
                headers=self.headers,
                timeout=self.timeout,
            )
            response.raise_for_status()

            feed = feedparser.parse(response.text)
            articles: List[Dict] = []
            for entry in feed.entries[:max_articles]:
                title = _clean_text(getattr(entry, "title", ""), max_len=250)
                if not title:
                    continue
                articles.append(
                    {
                        "title": title,
                        "url": getattr(entry, "link", ""),
                        "description": _clean_text(getattr(entry, "summary", "")),
                        "date": self._parse_date(getattr(entry, "published", "")),
                        "source": "arXiv",
                    }
                )
            return articles
        except Exception as exc:
            print(f"Error fetching arXiv: {exc}")
            return []

    def _parse_date(self, date_str: str) -> datetime:
        """Parse varied RSS/API date strings into a naive UTC datetime for safe sorting."""
        if not date_str:
            return datetime(1970, 1, 1)

        raw = date_str.strip()

        # RFC 2822 dates (Google News RSS)
        try:
            dt = parsedate_to_datetime(raw)
            if dt.tzinfo is not None:
                dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
            return dt
        except Exception:
            pass

        # ISO 8601 and standard date variants
        formats = (
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%d",
            "%Y %b %d",
            "%Y %b",
            "%Y",
        )
        for fmt in formats:
            try:
                dt = datetime.strptime(raw[:25], fmt)
                if dt.tzinfo is not None:
                    dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
                return dt
            except ValueError:
                continue

        # Compound PubMed issue dates such as "2015 Nov-Dec", "2023 May 1-15", "2024 Winter"
        m = re.match(r"^(\d{4})(?:\s+([A-Za-z]{3})[A-Za-z\-]*(?:\s+(\d{1,2}))?)?", raw)
        if m:
            year = int(m.group(1))
            month_abbr = m.group(2)
            day = int(m.group(3)) if m.group(3) else 1
            if month_abbr:
                try:
                    month = datetime.strptime(month_abbr, "%b").month
                    return datetime(year, month, min(day, 28))
                except ValueError:
                    pass
            return datetime(year, 1, 1)

        return datetime(1970, 1, 1)
