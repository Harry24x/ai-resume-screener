"""The one place the Groq key is read. It stays on the server and is never shown."""

import os
from pathlib import Path

from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def groq_key() -> str:
    """From the environment, or from the .env file next to the app. Empty if unset."""
    load_dotenv(ENV_FILE)  # never overrides a variable that is already set
    return os.getenv("GROQ_API_KEY", "")
