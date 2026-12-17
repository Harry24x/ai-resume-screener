"""Settings in one place, so a model change is a one-line edit."""

import os

# Groq retired llama-3.3-70b-versatile for free accounts on 16.08.2026.
PRIMARY_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
FALLBACK_MODEL = os.getenv("GROQ_FALLBACK_MODEL", "openai/gpt-oss-20b")

# Longer input is rejected with a message. It is never cut silently.
# The limits keep one request inside the free plan's tokens-per-minute limit.
MAX_CV_CHARS = 12_000
MAX_JOB_CHARS = 8_000

MAX_REQUIREMENTS = 15
MAX_OUTPUT_TOKENS = 3_000
