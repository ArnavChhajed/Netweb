"""Configuration and LLM provider registry for the Biotech News Automation System."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict

from dotenv import load_dotenv

LLM_PROVIDERS: Dict[str, Dict[str, Any]] = {
    "demo": {
        "label": "Demo Mode (Free, No API Key)",
        "base_url": None,
        "default_model": "extractive-local",
        "env_var": None,
    },
    "openai": {
        "label": "OpenAI (GPT)",
        "base_url": "https://api.openai.com/v1",
        "default_model": "gpt-4o-mini",
        "env_var": "OPENAI_API_KEY",
    },
    "gemini": {
        "label": "Google Gemini (Free Tier)",
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "default_model": "gemini-2.0-flash",
        "env_var": "GEMINI_API_KEY",
    },
    "groq": {
        "label": "Groq / LLaMA (Free Tier)",
        "base_url": "https://api.groq.com/openai/v1",
        "default_model": "llama-3.3-70b-versatile",
        "env_var": "GROQ_API_KEY",
    },
}


def load_config(env_path: str | Path | None = None) -> Dict[str, Any]:
    """Load configuration from .env and environment variables."""
    if env_path is None:
        env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=env_path)

    provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    if provider not in LLM_PROVIDERS:
        if os.getenv("OPENAI_API_KEY"):
            provider = "openai"
        elif os.getenv("GEMINI_API_KEY"):
            provider = "gemini"
        elif os.getenv("GROQ_API_KEY"):
            provider = "groq"
        else:
            provider = "demo"

    max_articles_raw = os.getenv("MAX_ARTICLES", "5")
    try:
        max_articles = max(1, min(20, int(max_articles_raw)))
    except ValueError:
        max_articles = 5

    return {
        "provider": provider,
        "model": os.getenv("LLM_MODEL") or LLM_PROVIDERS[provider]["default_model"],
        "openai_api_key": os.getenv("OPENAI_API_KEY", ""),
        "gemini_api_key": os.getenv("GEMINI_API_KEY", ""),
        "groq_api_key": os.getenv("GROQ_API_KEY", ""),
        "max_articles_default": max_articles,
        "debug": os.getenv("DEBUG", "False").lower() == "true",
    }


def get_api_key_for_provider(provider: str, config: Dict[str, Any]) -> str:
    """Return the configured API key for a given provider name."""
    key_map = {
        "openai": config.get("openai_api_key", ""),
        "gemini": config.get("gemini_api_key", ""),
        "groq": config.get("groq_api_key", ""),
        "demo": "",
    }
    return key_map.get(provider, "")
