"""Multi-agent workflow orchestrator connecting NewsFetcher -> Summarizer -> Communicator."""

from __future__ import annotations

from typing import Any, Callable, Dict, Optional, Sequence

from agents.communicator import Communicator
from agents.news_fetcher import DEFAULT_SOURCES, NewsFetcher
from agents.summarizer import Summarizer

ProgressCallback = Callable[[int, str], None]


class BiotechNewsWorkflow:
    """Coordinates Agent 1 (Fetcher), Agent 2 (Summarizer), and Agent 3 (Communicator)."""

    def __init__(
        self,
        api_key: str = "",
        provider: str = "demo",
        model: Optional[str] = None,
        news_fetcher: Optional[NewsFetcher] = None,
        summarizer: Optional[Summarizer] = None,
        communicator: Optional[Communicator] = None,
    ):
        self.news_fetcher = news_fetcher or NewsFetcher()
        self.summarizer = summarizer or Summarizer(api_key=api_key, provider=provider, model=model)
        self.communicator = communicator or Communicator(api_key=api_key, provider=provider, model=model)

    def run(
        self,
        topic: str,
        max_articles: int = 5,
        sources: Optional[Sequence[str]] = None,
        on_progress: Optional[ProgressCallback] = None,
    ) -> Dict[str, Any]:
        """Run all 3 agents in sequence and return articles, summaries, email_draft, and slack_message."""
        notify = on_progress or (lambda _pct, _msg: None)

        notify(20, "🔍 Agent 1 (News Fetcher): Fetching latest biotech news...")
        articles = self.news_fetcher.fetch_news(
            topic=topic,
            max_articles=max_articles,
            sources=sources or DEFAULT_SOURCES,
        )
        if not articles:
            notify(100, "No articles found.")
            return {
                "topic": topic,
                "articles": [],
                "summaries": [],
                "email_draft": "",
                "slack_message": "",
            }

        notify(55, "📝 Agent 2 (Summarizer): Creating executive bullet summaries...")
        summaries = self.summarizer.summarize_articles(articles)

        notify(85, "✉️ Agent 3 (Communicator): Drafting executive email & Slack update...")
        email_draft = self.communicator.generate_email(topic, summaries)
        slack_message = self.communicator.generate_slack_message(topic, summaries)

        notify(100, "✅ Processing complete!")
        return {
            "topic": topic,
            "articles": articles,
            "summaries": summaries,
            "email_draft": email_draft,
            "slack_message": slack_message,
        }
