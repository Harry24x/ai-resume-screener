# CV PRO Ai

**[Live demo](https://ai-resume-screener-qs5gy9qzpq3thvquzxnj5u.streamlit.app/)** (it may take a moment to wake up)

Check your own CV against a job advert, in English or German. For each requirement the app says
whether your CV shows it, partly shows it or does not show it, and keeps the CV line that proves it.

It is a self-check for applicants. It is not built to rank or filter candidates.

## What you get

- A match score with each requirement marked as matched, partial or missing.
- Suggested wording for partly shown items, with the changed words highlighted.
- Simple layout checks on your file (selectable text, headings, dates, tables, columns).
- Past comparisons kept in your own browser, a text export and dark mode.

## How it works

```
CV (PDF/DOCX) ─> text ───────────────────────────────┐
job advert ──> 1. list requirements ──> 2. mask CV, find evidence ──> 3. check quotes ──> 4. score
                  (model, never sees the CV)      (code, then model)            (code)          (code)
```

- **Privacy:** email, phone, links, address, personal data lines and the name are removed
  from the CV before it is sent (pattern based, can miss things).
- **Structured output:** Groq strict JSON schema, checked again with Pydantic.
- **No invented evidence:** a quote that is not in the CV counts as missing.
- **Score in code:** required items count twice; shown = 1, partly shown = 0.5.
- **Code checks:** language levels and learning-only skills can only lower a status.
- **Wording help:** a LangGraph loop drafts a clearer line, checks it in code and retries.
- **Fallback:** retries an unusable answer, then switches to a smaller model.

Models: `openai/gpt-oss-120b`, fallback `openai/gpt-oss-20b`, on Groq's free plan.

## Run it

Python 3.10+ and a free key from [console.groq.com](https://console.groq.com).

```bash
git clone https://github.com/Harry24x/ai-resume-screener.git
cd ai-resume-screener/ai-resume-screener
pip install -r requirements.txt
cp .env.example .env          # put your GROQ_API_KEY in .env
streamlit run app.py
```

On Streamlit Cloud, put `GROQ_API_KEY` in the app's **Secrets**.

## Tests

No API key needed; the model is replaced by a fake. GitHub Actions runs them on every push.

```bash
pip install -r requirements-dev.txt
pytest
```

## Measuring quality

**Accuracy.** `evaluation/labels.csv` holds 30 requirement/CV pairs (made-up CVs, English and
German). Write `matched`, `partial` or `missing` in each row, then:

```bash
python -m evaluation.accuracy_check
```

**Bias.** The same CV with five different names, genders and nationalities, with masking off and on:

```bash
python -m evaluation.bias_check
```

No results are published here yet.

## API

```bash
pip install -r requirements.txt -r requirements-api.txt
uvicorn api:app --reload
```

Open `http://127.0.0.1:8000/docs`. `POST /check` takes a PDF or .docx and the advert text.
Set `API_KEY` to require an `X-API-Key` header.

## MCP server

Lets an MCP-capable assistant run a check on a CV file on your computer.

```bash
pip install -r requirements.txt -r requirements-mcp.txt
```

Add to the assistant's MCP configuration (use your own full path):

```json
{
  "mcpServers": {
    "cv-pro-ai": {
      "command": "python",
      "args": ["C:/full/path/to/ai-resume-screener/mcp_server.py"]
    }
  }
}
```

## Deployment

A `Dockerfile` and SAM `template.yaml` for AWS Lambda are included; see
[DEPLOY.md](ai-resume-screener/DEPLOY.md). Not deployed yet.

## Security and privacy

- The Groq key is read on the server only (`.env` locally, **Secrets** when hosted) and is never committed.
- Logs record the type of an error, not CV text. Visitors never see tracebacks.
- Each visitor gets 10 uses per hour, and the whole server 60.

## Limits

- The advert and the masked CV text are sent to Groq.
- The quote check proves a line exists, not that it really proves the requirement.
- PDF and Word (.docx) only. Scanned files and text inside Word text boxes are not read. Unusual layouts can cause a real quote to be rejected.
- CV up to 12,000 characters and 10 pages, job advert up to 8,000 characters.
  The free plan limits how many checks can run.

## Project structure

```
ai-resume-screener/
├── app.py                    # the web page: start here
├── page_parts.py             # HTML pieces of the page, all text escaped
├── browser_history.py        # past comparisons, kept in the browser
├── layout.css                # page styling
├── theme_light.css  theme_dark.css
├── api.py                    # the same check as a web API (FastAPI)
├── mcp_server.py             # the same check as a tool for AI assistants
├── lambda_handler.py         # runs the API on AWS Lambda
├── screener/                 # the logic, independent of the page
│   ├── fit_check.py          # the main steps, from job ad to score
│   ├── read_cv_file.py       # PDF or Word to text
│   ├── privacy_masking.py    # removes personal details
│   ├── groq_client.py        # calls the model, with retry and fallback
│   ├── prompts.py            # the instructions sent to the model
│   ├── data_models.py        # the shape of every answer (Pydantic)
│   ├── quote_check.py        # is the quoted line really in the CV?
│   ├── status_rules.py       # language levels and learning-only skills
│   ├── scoring.py            # the score, as plain arithmetic
│   ├── wording_suggestions.py  # LangGraph loop for safer wording
│   ├── cv_sections.py        # which CV section a line comes from
│   ├── quote_location.py     # where a quoted line sits in the CV
│   ├── layout_checks.py      # simple tests of the file layout
│   ├── usage_limits.py       # hourly limits
│   ├── api_key.py            # the only place the key is read
│   └── settings.py  errors.py
├── evaluation/               # accuracy and bias measurement
├── tests/
├── static/                   # self-hosted Inter font (SIL OFL) and tab icon
├── Dockerfile
└── template.yaml
```
