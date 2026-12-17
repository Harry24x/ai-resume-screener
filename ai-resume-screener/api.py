"""HTTP interface to the same logic as the page.

    uvicorn api:app --reload      then open http://127.0.0.1:8000/docs

If API_KEY is set, callers must send it in the X-API-Key header. Set it for any
public deployment, otherwise strangers can use up your Groq quota."""

import io
import logging
import os
import secrets

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile

from screener import usage_limits
from screener.read_cv_file import extract_text
from screener.errors import ScreenerError
from screener.api_key import groq_key
from screener.groq_client import GroqLLM
from screener.fit_check import check_fit
from screener.data_models import Report

groq_key()  # also loads API_KEY from .env
MAX_UPLOAD_BYTES = 4 * 1024 * 1024  # below the 6 MB request limit of a Lambda URL
log = logging.getLogger(__name__)

app = FastAPI(title="CV PRO Ai API", version="2.0")


def require_key(x_api_key: str = Header(default="")) -> None:
    expected = os.getenv("API_KEY", "")
    # On Lambda a missing key closes the API instead of opening it.
    if not expected and os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        raise HTTPException(503, "API_KEY is not configured.")
    if expected and not secrets.compare_digest(x_api_key.encode(), expected.encode()):
        raise HTTPException(401, "Wrong or missing API key.")


def get_llm() -> GroqLLM:
    key = groq_key()
    if not key:
        raise HTTPException(500, "GROQ_API_KEY is not set.")
    return GroqLLM(key)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/check", response_model=Report, dependencies=[Depends(require_key)])
def check(
    cv: UploadFile = File(description="CV as PDF or .docx"),
    job: str = Form(description="Job advert text"),
    name: str = Form(default="", max_length=100,
                     description="Your name, to remove it from the text"),
    llm: GroqLLM = Depends(get_llm),
) -> Report:
    data = cv.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "The file is larger than 4 MB.")
    try:
        usage_limits.take([])  # the per-server limit
        return check_fit(extract_text(io.BytesIO(data), cv.filename or ""), job, llm, name=name)
    except ScreenerError as exc:
        raise HTTPException(exc.status, str(exc)) from exc
    except Exception as exc:
        log.error("Unexpected error: %s", type(exc).__name__)
        raise HTTPException(500, "Something went wrong.") from exc
