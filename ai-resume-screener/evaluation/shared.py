"""Shared by the two measurement scripts."""

import sys
from pathlib import Path

from screener.api_key import groq_key
from screener.groq_client import GroqLLM
from screener.data_models import ExtractedRequirement

HERE = Path(__file__).parent


def make_llm() -> GroqLLM:
    key = groq_key()
    if not key:
        sys.exit("GROQ_API_KEY is not set.")
    return GroqLLM(key)


def numbered(texts) -> dict:
    return {
        f"R{i}": ExtractedRequirement(text=t, kind="must", category="skill") for i, t in enumerate(texts, start=1)
    }
