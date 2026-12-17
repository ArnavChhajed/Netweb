"""Streamlit UI for the Multi-Agent Biotech News Automation System."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Dict, List

import streamlit as st

from agents.workflow import BiotechNewsWorkflow
from utils.config import LLM_PROVIDERS, get_api_key_for_provider, load_config

st.set_page_config(
    page_title="Biotech News Automation",
    page_icon="🧬",
    layout="wide",
)


def _safe_filename(topic: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", topic.strip()).strip("_").lower()
    return slug or "biotech_news"


def _render_results(results: Dict[str, Any]) -> None:
    """Display fetched articles, bullet summaries, executive email draft, and Slack message."""
    topic = results["topic"]
    articles = results["articles"]
    summaries = results["summaries"]
    email_draft = results["email_draft"]
    slack_message = results["slack_message"]

    st.success(f"Found and processed {len(articles)} articles for **{topic}**.")

    tab_articles, tab_summaries, tab_email, tab_slack = st.tabs(
        [
            f"📰 Fetched Articles ({len(articles)})",
            f"📋 Executive Summaries ({len(summaries)})",
            "✉️ Executive Email Draft",
            "💬 Slack Message",
        ]
    )

    with tab_articles:
        for i, article in enumerate(articles, 1):
            date_val = article.get("date")
            date_str = date_val.strftime("%Y-%m-%d") if isinstance(date_val, datetime) else str(date_val)
            with st.expander(f"{i}. {article['title']}  —  {article['source']} ({date_str})"):
                st.write(f"**Source:** {article['source']}")
                st.write(f"**Date:** {date_str}")
                st.write(f"**URL:** {article['url']}")
                if article.get("description"):
                    st.write(f"**Description:** {article['description']}")

    with tab_summaries:
        for i, summary in enumerate(summaries, 1):
            st.markdown(f"**{i}. {summary['title']}** *({summary['source']})*")
            for bullet in summary.get("bullets", []):
                st.write(f"• {bullet}")
            if summary.get("url"):
                st.markdown(f"[Read full article]({summary['url']})")
            st.divider()

    with tab_email:
        st.text_area(
            "Ready-to-Send Executive Email:",
            value=email_draft,
            height=380,
            key="email_draft_preview",
        )
        slug = _safe_filename(topic)
        col_txt, col_md = st.columns(2)
        with col_txt:
            st.download_button(
                label="📥 Download Email (.txt)",
                data=email_draft,
                file_name=f"biotech_news_{slug}.txt",
                mime="text/plain",
                use_container_width=True,
            )
        with col_md:
            st.download_button(
                label="📥 Download Email (.md)",
                data=email_draft,
                file_name=f"biotech_news_{slug}.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with tab_slack:
        st.caption("Copy and paste directly into Slack:")
        st.code(slack_message, language="markdown")
        st.download_button(
            label="📥 Download Slack Update (.txt)",
            data=slack_message,
            file_name=f"biotech_slack_{_safe_filename(topic)}.txt",
            mime="text/plain",
        )


def main() -> None:
    st.title("🧬 Biotech News Automation System")
    st.markdown(
        "Multi-agent workflow (**News Fetcher → Summarizer → Communicator**) "
        "for automated biotech intelligence."
    )

    config = load_config()

    # Sidebar configuration
    with st.sidebar:
        st.header("⚙️ Configuration")

        provider_keys = list(LLM_PROVIDERS.keys())
        default_idx = provider_keys.index(config["provider"]) if config["provider"] in provider_keys else 0
        provider = st.selectbox(
            "LLM Provider",
            options=provider_keys,
            index=default_idx,
            format_func=lambda key: LLM_PROVIDERS[key]["label"],
            help="Use Demo Mode to run for free with no API key, or choose OpenAI, Gemini, or Groq.",
        )

        api_key = ""
        model = LLM_PROVIDERS[provider]["default_model"]
        if provider == "demo":
            st.info("Demo Mode uses local extractive summaries and a built-in executive email template — no API key needed.")
        else:
            env_key = get_api_key_for_provider(provider, config)
            entered_key = st.text_input(
                f"{LLM_PROVIDERS[provider]['label']} API Key",
                type="password",
                value="",
                placeholder="Using server .env key (leave blank) or enter your own" if env_key else "Enter API key",
                help=f"Set {LLM_PROVIDERS[provider]['env_var']} in .env or enter a key here. Server keys are never sent to the browser.",
            )
            api_key = entered_key.strip() or env_key
            model = st.text_input(
                "Model",
                value=config["model"] if provider == config["provider"] else LLM_PROVIDERS[provider]["default_model"],
            )

        st.subheader("News Sources")
        use_google = st.checkbox("Google News", value=True)
        use_pubmed = st.checkbox("PubMed", value=True)
        use_arxiv = st.checkbox("arXiv", value=True)
        selected_sources: List[str] = []
        if use_google:
            selected_sources.append("google_news")
        if use_pubmed:
            selected_sources.append("pubmed")
        if use_arxiv:
            selected_sources.append("arxiv")

        max_articles = st.slider(
            "Max Articles to Fetch",
            min_value=3,
            max_value=10,
            value=max(3, min(10, config["max_articles_default"])),
        )

    # Main input controls
    col_input, col_refresh = st.columns([4, 1])
    with col_input:
        topic = st.text_input(
            "Enter Biotech Topic or Keyword:",
            placeholder="e.g., CRISPR gene editing, cancer immunotherapy, mRNA vaccines",
            value=st.session_state.get("last_topic", "CRISPR gene editing"),
        )
    with col_refresh:
        st.write("")
        st.write("")
        refresh_clicked = st.button("🔄 Refresh News", use_container_width=True)

    run_clicked = st.button("🚀 Fetch & Process News", type="primary")

    if run_clicked or refresh_clicked:
        if not topic.strip():
            st.warning("Please enter a biotech topic or keyword.")
        elif not selected_sources:
            st.warning("Please select at least one news source in the sidebar.")
        elif provider != "demo" and not api_key.strip():
            st.error(
                f"Please enter your {LLM_PROVIDERS[provider]['label']} API key in the sidebar, "
                "or switch to **Demo Mode (Free, No API Key)**."
            )
        else:
            progress_bar = st.progress(0)
            status_text = st.empty()

            def _on_progress(pct: int, msg: str) -> None:
                progress_bar.progress(pct)
                status_text.text(msg)

            try:
                workflow = BiotechNewsWorkflow(
                    api_key=api_key,
                    provider=provider,
                    model=model,
                )
                results = workflow.run(
                    topic=topic.strip(),
                    max_articles=max_articles,
                    sources=selected_sources,
                    on_progress=_on_progress,
                )
                st.session_state["last_topic"] = topic.strip()
                if not results["articles"]:
                    st.warning("No articles found for this topic. Try a broader keyword.")
                    st.session_state.pop("last_results", None)
                else:
                    st.session_state["last_results"] = results
            except Exception as exc:
                st.error(f"An error occurred: {exc}")

    # Persist results across Streamlit reruns (e.g., when clicking Download buttons)
    if "last_results" in st.session_state:
        _render_results(st.session_state["last_results"])


if __name__ == "__main__":
    main()
