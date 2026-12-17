# Netweb — Biotech News Automation

Multi-agent biotech intelligence system built with Python and Streamlit.

- **Agent 1 (News Fetcher):** Fetches recent biotech articles from **Google News**, **PubMed**, and **arXiv**.
- **Agent 2 (Summarizer):** Produces 2–3 concise, executive-friendly bullet points per article.
- **Agent 3 (Communicator):** Generates a polished **executive email draft** (`.txt` / `.md` download) and a **Slack update**.
- **Free & Keyless Ready:** Includes a built-in **Demo Mode** (no API key needed) plus support for **Google Gemini (free tier)**, **Groq / LLaMA (free tier)**, and **OpenAI**.

## Run Locally

```bash
cd biotech-news-automation
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

## Run Tests

```bash
cd biotech-news-automation
python -m py_compile app.py agents/*.py utils/*.py
python -m pytest -v
```

See [`biotech-news-automation/readme.md`](biotech-news-automation/readme.md) for full architecture, configuration (`.env.example`), and free API key instructions.
