# Biotech News Automation System

A modular **3-agent workflow** with a **Streamlit UI** that fetches the latest biotech news from **Google News**, **PubMed**, and **arXiv**, summarizes articles into executive-friendly bullet points, and drafts ready-to-send **executive emails** and **Slack messages**.

## Architecture

1. **Agent 1 — News Fetcher (`agents/news_fetcher.py`)**
   - Queries **Google News RSS**, **PubMed (NCBI E-utilities)**, and **arXiv API**
   - Cleans HTML, normalizes dates, deduplicates titles, and interleaves sources
2. **Agent 2 — Summarizer (`agents/summarizer.py`)**
   - Condenses each article into 2–3 concise, executive-friendly bullet points
   - Supports **Demo Mode (free, no API key)**, **OpenAI**, **Google Gemini (free tier)**, and **Groq / LLaMA (free tier)**
3. **Agent 3 — Communicator (`agents/communicator.py`)**
   - Generates a polished **executive email draft** (downloadable as `.txt` or `.md`)
   - Generates a formatted **Slack update** ready to copy/paste or download
4. **Orchestrator (`agents/workflow.py`) & UI (`app.py`)**
   - Coordinates all 3 agents with live progress updates and persists results in Streamlit session state so downloads never reset the screen

## Quick Start

```bash
cd biotech-news-automation
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Configure API Key (Optional)

You can run immediately in **Demo Mode (Free, No API Key)**, or use a free-tier LLM key:
- **Google Gemini (free tier):** create a key at [Google AI Studio](https://aistudio.google.com/apikey) and set `GEMINI_API_KEY`
- **Groq / LLaMA (free tier):** create a key at [Groq Console](https://console.groq.com/keys) and set `GROQ_API_KEY`
- **OpenAI:** set `OPENAI_API_KEY`

Copy `.env.example` to `.env` (never commit `.env`):
```bash
cp .env.example .env
```

### Run the App

```bash
streamlit run app.py
```

Then open `http://localhost:8501`, enter a topic (e.g., `CRISPR gene editing` or `cancer immunotherapy`), and click **Fetch & Process News**.

## Running Tests

```bash
cd biotech-news-automation
python -m py_compile app.py agents/*.py utils/*.py
python -m pytest -v
```

## Project Structure

```text
biotech-news-automation/
├── app.py                  # Streamlit web interface
├── requirements.txt        # Python dependencies
├── .env.example            # Safe environment variable template
├── agents/
│   ├── __init__.py
│   ├── news_fetcher.py     # Agent 1: Google News, PubMed, arXiv fetcher
│   ├── summarizer.py       # Agent 2: Executive bullet-point summarizer
│   ├── communicator.py     # Agent 3: Executive email & Slack drafter
│   └── workflow.py         # Multi-agent pipeline orchestrator
├── utils/
│   ├── __init__.py
│   └── config.py           # Environment & LLM provider configuration
└── tests/
    └── test_pipeline.py    # Unit & end-to-end pipeline tests
```
