"""Unit and end-to-end tests for the Biotech News Automation multi-agent pipeline."""

from __future__ import annotations

from datetime import datetime
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from agents.communicator import Communicator
from agents.news_fetcher import NewsFetcher, _clean_text
from agents.summarizer import Summarizer
from agents.workflow import BiotechNewsWorkflow
from utils.config import get_api_key_for_provider, load_config


SAMPLE_GOOGLE_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
  <item>
    <title>CRISPR Therapy Shows Breakthrough Results</title>
    <link>https://example.com/crispr-breakthrough</link>
    <description>&lt;p&gt;Clinical trial demonstrates 90% efficacy in sickle cell patients.&lt;/p&gt;</description>
    <pubDate>Tue, 01 Dec 2026 12:00:00 GMT</pubDate>
  </item>
</channel></rss>
"""

SAMPLE_ARXIV_ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <title>Base Editing Optimization for Primary T Cells</title>
    <id>https://arxiv.org/abs/2612.00001</id>
    <link href="https://arxiv.org/abs/2612.00001" rel="alternate" type="text/html"/>
    <summary>We present a high-precision CRISPR base editor with reduced off-target edits.</summary>
    <published>2026-12-03T10:00:00Z</published>
  </entry>
</feed>
"""

SAMPLE_PUBMED_SEARCH = {"esearchresult": {"idlist": ["39000001"]}}
SAMPLE_PUBMED_SUMMARY = {
    "result": {
        "uids": ["39000001"],
        "39000001": {
            "title": "Next-generation CRISPR delivery nanoparticles.",
            "fulljournalname": "Nature Biotechnology",
            "pubdate": "2027 Dec",
            "epubdate": "2026 Dec 02",
            "authors": [{"name": "Smith J"}, {"name": "Doe A"}],
        },
    }
}
SAMPLE_PUBMED_EFETCH = """<?xml version="1.0" encoding="UTF-8"?>
<PubmedArticleSet>
  <PubmedArticle>
    <MedlineCitation>
      <PMID>39000001</PMID>
      <Article>
        <Abstract>
          <AbstractText>Lipid nanoparticles achieved 92% gene editing efficiency at 10<sup>5</sup> cells (p &lt; 0.05 and fold-change &gt; 2).</AbstractText>
        </Abstract>
      </Article>
    </MedlineCitation>
  </PubmedArticle>
</PubmedArticleSet>
"""


def _mock_response(text: str = "", json_data=None):
    resp = MagicMock()
    resp.text = text
    resp.json.return_value = json_data
    resp.raise_for_status.return_value = None
    return resp


def test_clean_text_strips_html_and_truncates():
    cleaned = _clean_text("<b>Hello</b> &amp;   <i>world</i>!", max_len=50)
    assert cleaned == "Hello & world!"
    long_cleaned = _clean_text("a" * 100, max_len=20)
    assert len(long_cleaned) <= 20
    assert long_cleaned.endswith("...")


def test_news_fetcher_all_three_sources_and_sorting():
    def fake_get(url, **kwargs):
        if "news.google.com" in url:
            assert "+" in url or "%20" in url  # URL-encoded query
            return _mock_response(text=SAMPLE_GOOGLE_RSS)
        if "esearch.fcgi" in url:
            assert kwargs["params"]["sort"] == "pub date"
            return _mock_response(json_data=SAMPLE_PUBMED_SEARCH)
        if "esummary.fcgi" in url:
            return _mock_response(json_data=SAMPLE_PUBMED_SUMMARY)
        if "efetch.fcgi" in url:
            return _mock_response(text=SAMPLE_PUBMED_EFETCH)
        if "arxiv.org" in url:
            return _mock_response(text=SAMPLE_ARXIV_ATOM)
        raise AssertionError(f"Unexpected URL: {url}")

    fetcher = NewsFetcher(timeout=5)
    with patch("agents.news_fetcher.requests.get", side_effect=fake_get):
        articles = fetcher.fetch_news("CRISPR gene editing", max_articles=5)

    assert len(articles) == 3
    sources = {a["source"] for a in articles}
    assert sources == {"Google News", "PubMed", "arXiv"}
    # Sorted newest first: arXiv (Dec 3) -> PubMed (Dec 2) -> Google News (Dec 1)
    assert [a["source"] for a in articles] == ["arXiv", "PubMed", "Google News"]
    assert "<p>" not in articles[2]["description"]
    assert articles[1]["url"] == "https://pubmed.ncbi.nlm.nih.gov/39000001/"
    assert "92% gene editing efficiency" in articles[1]["description"]
    assert "10^5 cells" in articles[1]["description"]
    assert "p < 0.05 and fold-change > 2" in articles[1]["description"]


def test_parse_date_compound_pubmed_and_unknown():
    fetcher = NewsFetcher()
    assert fetcher._parse_date("2015 Nov-Dec") == datetime(2015, 11, 1)
    assert fetcher._parse_date("2024 Winter") == datetime(2024, 1, 1)
    assert fetcher._parse_date("not-a-date") == datetime(1970, 1, 1)


def test_empty_sources_do_not_underfill():
    fetcher = NewsFetcher()
    pubmed_items = [
        {
            "title": f"Paper {i}",
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{i}/",
            "description": "Abstract",
            "date": datetime(2026, 12, i + 1),
            "source": "PubMed",
        }
        for i in range(6)
    ]
    with (
        patch.object(fetcher, "_fetch_google_news", return_value=[]),
        patch.object(fetcher, "_fetch_arxiv", return_value=[]),
        patch.object(fetcher, "_fetch_pubmed", side_effect=lambda _t, n: pubmed_items[:n]),
    ):
        articles = fetcher.fetch_news("rare biotech topic", max_articles=6)
    assert len(articles) == 6


def test_summarizer_demo_mode_and_bullet_parsing():
    summarizer = Summarizer(provider="demo")
    articles = [
        {
            "title": "CRISPR Therapy Approved",
            "description": "The FDA approved a new gene therapy. Analysts expect rapid adoption.",
            "source": "Google News",
            "url": "https://example.com/1",
            "date": datetime(2026, 12, 1),
        }
    ]
    summaries = summarizer.summarize_articles(articles)
    assert len(summaries) == 1
    assert 2 <= len(summaries[0]["bullets"]) <= 3

    parsed = Summarizer._parse_bullets("1. First insight\n- Second insight\n• Third insight")
    assert parsed == ["First insight", "Second insight", "Third insight"]


def test_summarizer_and_communicator_with_mocked_llm():
    mock_client = MagicMock()
    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="• Clinical trial reached primary endpoint.\n• Commercial launch expected in Q3."
                )
            )
        ]
    )

    summarizer = Summarizer(api_key="test-key", provider="openai", client=mock_client)
    summaries = summarizer.summarize_articles(
        [
            {
                "title": "CRISPR Trial Succeeds",
                "description": "Strong efficacy results.",
                "source": "PubMed",
                "url": "https://pubmed.ncbi.nlm.nih.gov/39000001/",
                "date": datetime(2026, 12, 2),
            }
        ]
    )
    assert summaries[0]["bullets"] == [
        "Clinical trial reached primary endpoint.",
        "Commercial launch expected in Q3.",
    ]

    mock_client.chat.completions.create.return_value = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content="Subject: Biotech Update\n\nDear Team,\n..."))]
    )
    communicator = Communicator(api_key="test-key", provider="openai", client=mock_client)
    email = communicator.generate_email("CRISPR", summaries)
    assert "Subject: Biotech Update" in email

    slack = communicator.generate_slack_message("CRISPR", summaries)
    assert "*Biotech News Update: CRISPR*" in slack
    assert "<https://pubmed.ncbi.nlm.nih.gov/39000001/|Read more>" in slack


def test_workflow_end_to_end_demo_mode():
    fetcher = MagicMock()
    fetcher.fetch_news.return_value = [
        {
            "title": "mRNA Cancer Vaccine Phase 2 Data",
            "description": "Trial reduced recurrence by 44%. Partnership announced.",
            "source": "Google News",
            "url": "https://example.com/mrna",
            "date": datetime(2026, 12, 4),
        }
    ]

    progress_events = []
    workflow = BiotechNewsWorkflow(provider="demo", news_fetcher=fetcher)
    result = workflow.run(
        topic="mRNA vaccines",
        max_articles=3,
        on_progress=lambda pct, msg: progress_events.append((pct, msg)),
    )

    assert len(result["articles"]) == 1
    assert len(result["summaries"]) == 1
    assert "Subject: Executive Biotech Briefing" in result["email_draft"]
    assert "*Biotech News Update: mRNA vaccines*" in result["slack_message"]
    assert progress_events[-1][0] == 100


def test_load_config_defaults(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("MAX_ARTICLES", raising=False)

    cfg = load_config(env_path=tmp_path / ".env")
    assert cfg["provider"] == "demo"
    assert cfg["max_articles_default"] == 5
    assert get_api_key_for_provider("demo", cfg) == ""
