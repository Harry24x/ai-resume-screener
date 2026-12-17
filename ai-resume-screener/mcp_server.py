"""MCP server: lets an assistant such as an MCP-capable desktop app run a fit check.

It runs on your own computer over stdio. See the README for the configuration."""

from pathlib import Path

from mcp.server import MCPServer

from screener.read_cv_file import SUPPORTED, extract_text
from screener.errors import ScreenerError
from screener.api_key import groq_key
from screener.groq_client import GroqLLM
from screener.fit_check import check_fit

server = MCPServer("cv-pro-ai")


def get_llm() -> GroqLLM:
    key = groq_key()
    if not key:
        raise ScreenerError("GROQ_API_KEY is not set.")
    return GroqLLM(key)


def read_cv(cv_path: str) -> str:
    path = Path(cv_path).expanduser()
    # The caller is a model, so only CV file types can be opened.
    if path.suffix.lower() not in SUPPORTED or not path.is_file():
        raise ScreenerError("cv_path must be an existing PDF or .docx file.")
    return extract_text(path, path.name)


@server.tool()
def check_cv_fit(cv_path: str, job_advert: str, name: str = "") -> dict:
    """Check which requirements of a job advert a CV (PDF or .docx file) shows.

    Returns a score and, per requirement, a status and the quoted CV line.
    Personal details are removed from the CV before it is sent to Groq."""
    return check_fit(read_cv(cv_path), job_advert, get_llm(), name=name).model_dump()


if __name__ == "__main__":
    server.run()
