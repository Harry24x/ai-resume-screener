"""Streamlit page. It only collects input and shows the report."""

import io
import logging
import uuid
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import streamlit as st

import browser_history
import page_parts
from screener import usage_limits
from screener.layout_checks import analyse
from screener.read_cv_file import extract_text
from screener.errors import ScreenerError
from screener.api_key import groq_key
from screener.groq_client import GroqLLM
from screener.fit_check import check_fit
from screener.wording_suggestions import candidates, suggest
from screener.data_models import Report, Result
from screener.cv_sections import section_of

HERE = Path(__file__).parent
STYLE = (HERE / "layout.css").read_text(encoding="utf-8")
state = st.session_state
log = logging.getLogger(__name__)


def get_api_key() -> str:
    try:
        return st.secrets["GROQ_API_KEY"]
    except Exception:
        return groq_key()


def find(entry_id: str | None) -> dict | None:
    return next((e for e in browser_history.entries() if e["id"] == entry_id), None)


def new_llm() -> GroqLLM:
    """A client for one click, counted against the usage usage_limits."""
    key = get_api_key()
    if not key:
        raise ScreenerError("GROQ_API_KEY is not set. See the README.")
    usage_limits.take(state.setdefault("recent_uses", []))
    return GroqLLM(key)


@contextmanager
def shown_errors():
    """Turns a failure into a message on the page, without internal details."""
    try:
        yield
    except ScreenerError as exc:
        state.error = str(exc)
    except Exception as exc:
        log.error("Unexpected error: %s", type(exc).__name__)  # no CV text in logs
        state.error = "Something went wrong. Please try again."


# --- actions -----------------------------------------------------------------

def read_cv() -> None:
    """Reads a new upload once, locally, and keeps it while the views change."""
    upload = state[f"upload{state.get('upload_round', 0)}"]
    state.pop("cv", None)
    state.pop("error", None)
    if upload is None:
        return
    data = upload.getvalue()
    try:
        text = extract_text(io.BytesIO(data), upload.name)
    except ScreenerError as exc:
        # Size and page limits keep their own wording.
        specific = "more than" in str(exc) or "too large" in str(exc)
        state.error = str(exc) if specific else page_parts.UNREADABLE
        state.upload_round = state.get("upload_round", 0) + 1
        return
    try:
        info = analyse(io.BytesIO(data), upload.name, text)
    except Exception as exc:
        log.warning("Layout checks failed: %s", type(exc).__name__)
        info = {"pages": None, "checks": []}
    state.cv = {"name": upload.name, "size": len(data), "text": text, "ats": info}


def remove_cv() -> None:
    state.pop("cv", None)
    state.upload_round = state.get("upload_round", 0) + 1


def keep_job() -> None:
    state.job_text = state.job_widget


def keep_name() -> None:
    state.name_text = state.name_widget


def new_comparison() -> None:
    for key in ("current", "job_text", "error"):
        state.pop(key, None)
    state.view = "Input"


def open_entry(entry_id: str) -> None:
    state.current = entry_id
    state.view = "Report"
    state.pop("error", None)


def clear_history() -> None:
    state.history = []
    state.pop("current", None)


def start_check() -> None:
    state.running = True
    state.pop("error", None)


def run_check() -> None:
    cv = state.cv
    try:
        with shown_errors():
            if not state.get("job_text", "").strip():
                raise ScreenerError("Please paste the job ad.")
            report = check_fit(cv["text"], state.job_text, new_llm(), name=state.get("name_text", ""))
            for result in report.results:
                if result.quote:
                    result.found_in = section_of(result.quote, cv["text"])
            entry = {"id": uuid.uuid4().hex[:8], "date": date.today().strftime("%d %b %Y"),
                     "title": report.title or "Untitled role", "company": report.company,
                     "report": report.model_dump(), "ats": cv["ats"], "rewrites": None,
                     "wording": [r.model_dump() for r in candidates(report, cv["text"])]}
            browser_history.add(entry)
            state.current = entry["id"]
            state.next_view = "Report"
    finally:
        state.running = False


def make_suggestions(entry_id: str) -> None:
    entry = find(entry_id)
    state.pop("error", None)
    with shown_errors():
        items = [Result.model_validate(w) for w in entry["wording"]]
        entry["rewrites"] = suggest(items, new_llm())


def decide(entry_id: str, index: int, choice: str) -> None:
    find(entry_id)["rewrites"][index]["state"] = choice


# --- page --------------------------------------------------------------------

def sidebar() -> None:
    entries = browser_history.entries()
    with st.sidebar:
        st.html(page_parts.wordmark())
        st.toggle("Dark mode", key="dark")
        st.html(page_parts.tiles(entries))
        st.html(page_parts.label("Recent matches"))
        if not entries:
            st.html('<p class="hint">Your comparisons appear here. They stay in this browser.</p>')
        badges = []
        for e in entries:
            key = f"h_{e['id']}"
            title = page_parts.plain_label(e["title"]) or "Untitled role"
            sub = " · ".join(filter(None, [page_parts.plain_label(e["company"]), page_parts.plain_label(e["date"])]))
            st.button(f"**{title}**  \n{sub}", key=key, width="stretch", on_click=open_entry,
                      args=(e["id"],), type="primary" if e["id"] == state.get("current") else "secondary")
            badges.append(f'.st-key-{key} button::after {{ content: "{int(e["report"]["score"])}%"; }}')
        if badges:
            st.html(f"<style>{''.join(badges)}</style>")
        if entries:
            st.button("Clear history", key="clear", type="tertiary", on_click=clear_history)
        st.button("+ New Comparison", key="new", width="stretch", on_click=new_comparison)


def top_bar(entry: dict | None) -> str:
    with st.container(key="topbar"):
        left, middle, right = st.columns([1, 1, 1], vertical_alignment="center")
        if entry:
            left.html(page_parts.title_block(entry["title"], "Saved in this browser"))
        else:
            left.html(page_parts.title_block("New comparison", "Not saved yet"))
        view = middle.segmented_control("View", ["Input", "Report"], key="view",
                                        required=True, label_visibility="collapsed")
        if view == "Report" and entry:
            right.download_button("Export", page_parts.export_text(entry), file_name="cv-pro-ai-report.txt",
                                  key="export", on_click="ignore")
        else:
            right.button("Compare Match", key="compare", type="primary", on_click=start_check,
                         disabled=state.get("running", False) or "cv" not in state)
    return view


def input_view() -> None:
    with st.container(key="split"):
        left, right = st.columns(2)
        with left:
            text = state.get("job_text", "")
            words = len(text.split())
            st.html(page_parts.pane_head("Job Description", f"{words} words" if words else ""))
            st.text_area("Job description", value=text, key="job_widget", on_change=keep_job,
                         placeholder="Paste the job ad here.", label_visibility="collapsed")
        with right:
            st.html(page_parts.pane_head("Your CV", "PDF or Word"))
            cv = state.get("cv")
            if cv:
                st.html(page_parts.file_card(cv["name"], cv["size"], cv["ats"]["pages"]))
                st.button("Remove", key="remove", on_click=remove_cv)
            else:
                st.file_uploader("Drop PDF CV here", type=["pdf", "docx"], on_change=read_cv,
                                 key=f"upload{state.get('upload_round', 0)}",
                                 label_visibility="collapsed")
            st.text_input("Name, optional", value=state.get("name_text", ""), key="name_widget",
                          on_change=keep_name, placeholder="Removed before sending")


def diff_view(entry: dict) -> None:
    if entry["rewrites"] is None:
        if not entry["wording"]:
            st.html(page_parts.message("Nothing to rephrase. Missing skills and lower levels cannot be "
                               "fixed by wording."))
            return
        st.button("Suggest wording", key="suggest", type="primary",
                  on_click=make_suggestions, args=(entry["id"],))
        return
    for i, rewrite in enumerate(entry["rewrites"]):
        choice = rewrite.get("state")
        if choice == "dismissed":
            continue
        with st.container(key=f"diff_{i}"):
            st.html(page_parts.diff_card(rewrite))
            if choice == "accepted":
                st.caption("Accepted. Copy it into your CV.")
                st.code(rewrite["suggestion"], language=None, wrap_lines=True)
            elif rewrite["suggestion"]:
                with st.container(horizontal=True):
                    st.button("Accept", key=f"yes{i}", on_click=decide, args=(entry["id"], i, "accepted"))
                    st.button("Dismiss", key=f"no{i}", on_click=decide, args=(entry["id"], i, "dismissed"))
    if all(w.get("state") == "dismissed" for w in entry["rewrites"]):
        st.html(page_parts.message("All suggestions dismissed."))


def report_view(entry: dict) -> None:
    report = Report.model_validate(entry["report"])
    with st.container(key="report"):
        st.html(page_parts.hero(report))
        tab = st.segmented_control("Section", ["Overview", "Inline Diff", "ATS Integrity"],
                                   default="Overview", key="tab", required=True,
                                   label_visibility="collapsed")
        if tab == "Overview":
            st.html(page_parts.overview(report))
        elif tab == "Inline Diff":
            diff_view(entry)
        else:
            st.html(page_parts.ats_grid(entry["ats"]))
        st.html(page_parts.footnote(report))


def main() -> None:
    st.set_page_config(page_title="CV PRO Ai", page_icon=str(HERE / "static" / "icon.png"),
                       layout="wide", initial_sidebar_state="expanded")
    dark = "dark" if state.get("dark") else "light"
    st.html(f"<style>{STYLE}{(HERE / ('theme_' + dark + '.css')).read_text(encoding='utf-8')}</style>")
    state.setdefault("view", "Input")
    if "next_view" in state:
        state.view = state.pop("next_view")

    sidebar()
    entry = find(state.get("current"))
    view = top_bar(entry)

    if "error" in state:
        st.html(page_parts.message(state.error, "error"))
    if state.get("running"):
        st.html(page_parts.checking())
        run_check()
        st.rerun()
    elif view == "Input":
        input_view()
    elif entry:
        report_view(entry)
    else:
        st.html(page_parts.message("No report yet. Add a job ad and your CV, then press Compare Match."))

    browser_history.sync()


main()
