# AI Resume Screener

A small web app I built to check how well a CV fits a job description. You upload a CV as a PDF, paste the job ad, and the app gives back:

- a match score from 0 to 100 %
- the skills from the job ad that the CV already covers
- the skills that are missing
- a short recommendation on what to improve

## How it works

1. The PDF is read with **pdfplumber** and turned into plain text.
2. The CV text and the job description are sent to **LLaMA 3.3 (70B)** through the **Groq API**, with a prompt that asks for a strict JSON answer.
3. The app parses the JSON, keeps the score between 0 and 100, and shows the result in a **Streamlit** interface.

The model's answer is escaped before it is shown on the page, so text inside an uploaded CV can't inject HTML into the results.

## Tech stack

Python · Streamlit · Groq API · LLaMA 3.3 · pdfplumber · python-dotenv

## Run it locally

You need Python 3.10+ and a free Groq API key from [console.groq.com](https://console.groq.com).

```bash
git clone https://github.com/Harry24x/ai-resume-screener.git
cd ai-resume-screener/ai-resume-screener
pip install -r requirements.txt
cp .env.example .env          # then put your GROQ_API_KEY in .env
streamlit run app.py
```

The app opens at http://localhost:8501.

On Streamlit Cloud, the key goes into the app's **Secrets** as `GROQ_API_KEY` instead of a `.env` file.

## Limitations

- Scanned PDFs (images without a text layer) can't be read.
- Long CVs and job descriptions are shortened before they are sent to the model.
- The score comes from a language model, so it's a helpful estimate, not an exact measurement.

## Project structure

```
ai-resume-screener/
├── app.py             # Streamlit UI, PDF parsing and the Groq call
├── requirements.txt
└── .env.example       # template for the API key
```
