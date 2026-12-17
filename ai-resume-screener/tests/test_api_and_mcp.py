import asyncio
import io

import pytest
from fastapi.testclient import TestClient
from mcp import Client
from reportlab.pdfgen import canvas

import api
import mcp_server


def pdf_bytes(text="Built APIs with FastAPI."):
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer)
    page.drawString(60, 780, text)
    page.save()
    return buffer.getvalue()


@pytest.fixture
def llm(fake_llm):
    return fake_llm([("FastAPI", "must")], [("R1", "matched", "FastAPI")])


@pytest.fixture
def client(llm, monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    api.app.dependency_overrides[api.get_llm] = lambda: llm
    yield TestClient(api.app)
    api.app.dependency_overrides.clear()


def post(client, data=None, job="job", headers=None):
    return client.post("/check", files={"cv": ("cv.pdf", data or pdf_bytes(), "application/pdf")},
                       data={"job": job}, headers=headers or {})


def test_check_returns_report(client):
    response = post(client)
    assert response.status_code == 200 and response.json()["score"] == 100


def test_bad_file_and_too_large_file(client):
    assert post(client, b"not a pdf").status_code == 422
    assert post(client, b"x" * (api.MAX_UPLOAD_BYTES + 1)).status_code == 413


def test_api_key_is_enforced(client, monkeypatch):
    monkeypatch.setenv("API_KEY", "secret")
    assert post(client).status_code == 401
    assert post(client, headers={"X-API-Key": "secret"}).status_code == 200


def test_lambda_without_api_key_is_closed(client, monkeypatch):
    monkeypatch.setenv("AWS_LAMBDA_FUNCTION_NAME", "fn")
    assert post(client).status_code == 503


def test_mcp_tool(llm, monkeypatch, tmp_path):
    monkeypatch.setattr(mcp_server, "get_llm", lambda: llm)
    cv = tmp_path / "cv.pdf"
    cv.write_bytes(pdf_bytes())

    async def run():
        async with Client(mcp_server.server) as client:
            names = [t.name for t in (await client.list_tools()).tools]
            good = await client.call_tool("check_cv_fit", {"cv_path": str(cv), "job_advert": "j"})
            bad = await client.call_tool("check_cv_fit", {"cv_path": "/etc/passwd", "job_advert": "j"})
            return names, good, bad

    names, good, bad = asyncio.run(run())
    assert names == ["check_cv_fit"]
    assert not good.is_error and '"score": 100' in good.content[0].text
    assert bad.is_error
