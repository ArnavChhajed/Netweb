"""Agent 2 (Summarizer): Summarizes biotech articles into executive-friendly bullet points."""

from __future__ import annotations

import re
from typing import Dict, List, Optional

from openai import OpenAI

from utils.config import LLM_PROVIDERS

_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[•\-\*]|\d+[\.\)])\s*")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


class Summarizer:
    """Agent 2: Summarizes articles into 2-3 executive-friendly bullet points."""

    def __init__(
        self,
        api_key: str = "",
        provider: str = "openai",
        model: Optional[str] = None,
        client: Optional[OpenAI] = None,
    ):
        self.provider = provider if provider in LLM_PROVIDERS else "demo"
        self.model = model or LLM_PROVIDERS[self.provider]["default_model"]
        self.api_key = api_key.strip()

        if client is not None:
            self.client: Optional[OpenAI] = client
        elif self.provider != "demo" and self.api_key:
            base_url = LLM_PROVIDERS[self.provider]["base_url"]
            self.client = OpenAI(api_key=self.api_key, base_url=base_url, timeout=60.0)
        else:
            self.provider = "demo"
            self.client = None

    def summarize_articles(self, articles: List[Dict]) -> List[Dict]:
        """Summarize each article into 2-3 concise bullet points."""
        return [self._summarize_single_article(article) for article in articles]

    def _summarize_single_article(self, article: Dict) -> Dict:
        """Summarize a single article using the configured LLM or local Demo Mode."""
        if self.client is None or self.provider == "demo":
            return self._demo_summarize(article)

        try:
            content = (
                f"Title: {article['title']}\n\n"
                f"Source: {article.get('source', 'Unknown')}\n"
                f"Description: {article.get('description', 'No description available')}"
            )
            prompt = (
                "Summarize the following biotech news article into 2-3 concise bullet points "
                "suitable for executives.\n\n"
                f"{content}\n\n"
                "Requirements:\n"
                "- Each bullet point should be one clear, actionable insight\n"
                "- Focus on business, clinical, or R&D implications\n"
                "- Keep each bullet under 25 words\n"
                "- Use professional, executive-friendly language\n"
                "- Format as bullet points starting with •"
            )

            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=220,
                temperature=0.3,
            )
            summary_text = (response.choices[0].message.content or "").strip()
            bullets = self._parse_bullets(summary_text)
            if not bullets:
                bullets = self._demo_summarize(article)["bullets"]

            return {
                "title": article["title"],
                "bullets": bullets[:3],
                "source": article["source"],
                "url": article["url"],
            }
        except Exception as exc:
            print(f"Error summarizing article: {exc}")
            return {
                "title": article["title"],
                "bullets": [f"Summary unavailable: {exc}"],
                "source": article["source"],
                "url": article["url"],
            }

    @staticmethod
    def _parse_bullets(text: str) -> List[str]:
        """Extract clean bullet lines regardless of whether the model used •, -, *, or 1."""
        bullets: List[str] = []
        for raw_line in text.splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if _BULLET_PREFIX_RE.match(line):
                cleaned = _BULLET_PREFIX_RE.sub("", line).strip()
                if cleaned:
                    bullets.append(cleaned)
        if not bullets:
            bullets = [line.strip() for line in text.splitlines() if line.strip()]
        return bullets

    @staticmethod
    def _demo_summarize(article: Dict) -> Dict:
        """Deterministic extractive fallback so the pipeline runs end-to-end without an API key."""
        title = article.get("title", "Untitled article").strip()
        desc = (article.get("description") or "").strip()
        source = article.get("source", "News")

        bullets: List[str] = [f"Key development ({source}): {title}."]
        if desc and desc.lower() != title.lower():
            sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(desc) if s.strip()]
            for sent in sentences[:2]:
                if sent.lower() not in title.lower():
                    bullets.append(sent if sent.endswith((".", "!", "?")) else f"{sent}.")

        if len(bullets) < 2:
            bullets.append(f"Review the full {source} report to evaluate R&D and strategic impact.")

        return {
            "title": title,
            "bullets": bullets[:3],
            "source": source,
            "url": article.get("url", ""),
        }
