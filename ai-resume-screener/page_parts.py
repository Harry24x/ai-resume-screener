"""HTML pieces of the page. Every text from a CV, a job ad or the model is escaped."""

import difflib
import re
from html import escape

from screener.data_models import Report

SECTIONS = (("skill", "Hard Skills"), ("experience", "Experience & Scope"),
            ("domain", "Domain Keywords"))
UNREADABLE = "No text found in this file. Upload a PDF with selectable text or a Word file."
# Drawn with CSS: st.html removes inline SVG.
_ICON = '<i class="mark" aria-hidden="true"><b></b><b></b></i>'


def esc(text: str) -> str:
    return escape(str(text), quote=True).replace("\n", "<br>")


def plain_label(text: str) -> str:
    """For button labels, which Streamlit reads as Markdown."""
    return " ".join(re.sub(r"[\[\]()*_`#!<>~:|\\]", " ", text).split())


def counts(report: Report) -> dict[str, int]:
    return {s: sum(r.status == s for r in report.results) for s in ("matched", "partial", "missing")}


def tone(score: int) -> str:
    return "matched" if score >= 80 else "partial" if score >= 50 else "missing"


def wordmark() -> str:
    return f'<div class="brand">{_ICON}<span>CV PRO Ai</span></div>'


def tiles(entries: list[dict]) -> str:
    strong = sum(e["report"]["score"] >= 80 for e in entries)
    drafts = sum(any(w.get("state") == "accepted" for w in e.get("rewrites") or []) for e in entries)
    cells = (("All", len(entries)), ("Strong 80%+", strong), ("Review", len(entries) - strong),
             ("Drafts", drafts))
    return ('<div class="tiles">' + "".join(
        f'<div class="tile"><b>{n}</b><span>{name}</span></div>' for name, n in cells) + "</div>")


def label(text: str) -> str:
    return f'<div class="label">{text}</div>'


def pane_head(title: str, note: str = "") -> str:
    return f'<div class="pane-head">{label(title)}<span>{esc(note)}</span></div>'


def title_block(title: str, sub: str) -> str:
    return f'<div class="page-title"><strong>{esc(title)}</strong><span>{esc(sub)}</span></div>'


def file_card(name: str, size: int, pages: int | None) -> str:
    details = [f"{max(1, round(size / 1024))} KB"]
    if pages:
        details.append(f"{pages} page" + ("s" if pages > 1 else ""))
    kind = "PDF" if name.lower().endswith(".pdf") else "DOCX"
    return (f'<div class="file"><span class="file-icon">{kind}</span><div><strong>{esc(name)}</strong>'
            f'<span>{" · ".join(details)}</span></div></div>')


def hero(report: Report) -> str:
    n = counts(report)
    stats = "".join(f'<div class="stat"><i class="dot {s}"></i><b>{n[s]}</b> {word}</div>'
                    for s, word in (("matched", "Matched"), ("partial", "Partial"), ("missing", "Missing")))
    note = ""
    if len(report.results) < 5:
        note = (f'<p class="hint">Only {len(report.results)} requirements were found, so treat the '
                "score with care and check that you pasted the full job ad.</p>")
    if report.dropped_requirements:
        note += (f'<p class="hint">{report.dropped_requirements} more requirements in the job ad '
                 "were not checked.</p>")
    return (f'<div class="hero"><div class="score"><span>{report.score}%</span>'
            f'<div class="track" role="img" aria-label="{report.score}% match">'
            f'<div class="{tone(report.score)}" style="width:{report.score}%"></div></div></div>'
            f'<div class="stats">{stats}</div></div>{note}')


def context(result) -> str:
    where = f"Found in {result.found_in}" if result.found_in else "Found in CV"
    return {"matched": where, "partial": "Partial", "missing": "Missing"}[result.status]


def overview(report: Report) -> str:
    out = []
    for key, heading in SECTIONS:
        rows = [r for r in report.results if r.category == key]
        if not rows:
            continue
        out.append(label(heading))
        for r in sorted(rows, key=lambda r: (r.kind != "must", r.status != "missing")):
            tip = r.quote or r.note
            optional = "<em>nice to have</em>" if r.kind == "nice" else ""
            why = f'<span class="why">{esc(r.note)}</span>' if r.status != "matched" else ""
            out.append(f'<div class="item" title="{esc(tip)}"><i class="dot {r.status}"></i>'
                       f'<span class="name">{esc(r.requirement)}</span>{optional}{why}'
                       f'<span class="ctx">{esc(context(r))}</span></div>')
    return "".join(out)


def diff(old: str, new: str) -> tuple[str, str]:
    """The old line with removed words struck through, the new one with added words tinted."""
    a, b = old.split(), new.split()
    before, after = [], []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        left, right = esc(" ".join(a[i1:i2])), esc(" ".join(b[j1:j2]))
        if op == "equal":
            before.append(left)
            after.append(right)
            continue
        if left:
            before.append(f"<del>{left}</del>")
        if right:
            after.append(f"<ins>{right}</ins>")
    return " ".join(before), " ".join(after)


def diff_card(rewrite: dict) -> str:
    head = label(esc(rewrite["requirement"]))
    if not rewrite["suggestion"]:
        return (f'<div class="diff">{head}<p>{esc(rewrite["line"])}</p>'
                '<p class="hint">No safe rewrite found. Keep your line.</p></div>')
    before, after = diff(rewrite["line"], rewrite["suggestion"])
    return (f'<div class="diff">{head}<div class="sides"><div><span>Original</span><p>{before}</p></div>'
            f"<div><span>Suggested</span><p>{after}</p></div></div></div>")


def ats_grid(info: dict) -> str:
    cells = "".join(
        f'<div class="check"><b class="{"ok" if c["ok"] else "warn"}">{"✓" if c["ok"] else "!"}</b>'
        f'<div><strong>{esc(c["label"])}</strong><span>{esc(c["detail"])}</span></div></div>'
        for c in info["checks"])
    return (f'<div class="checks">{cells}</div><p class="hint">These test the layout of your file. '
            "Real applicant tracking systems differ.</p>")


def footnote(report: Report) -> str:
    text = ("Required items count twice, partly shown counts half. Language levels and learning-only "
            "skills are also checked by code. The score is an estimate, not a hiring decision. "
            "Your CV text and the job ad are sent to Groq. ")
    if report.masked:
        removed = ", ".join(f"{n} {kind.lower()}" for kind, n in report.masked.items())
        text += f"Removed from the CV before sending: {removed}."
    else:
        text += "No contact details were detected, so nothing was removed."
    return (f'<p class="foot">{esc(text)} Built by <a href="https://www.linkedin.com/in/bhanguharman" '
            'target="_blank" rel="noopener">Harman Bhangu</a>.</p>')


def export_text(entry: dict) -> str:
    report = Report.model_validate(entry["report"])
    lines = [f"CV PRO Ai report: {entry['title']} {entry['company']}".strip(), entry["date"],
             f"Match: {report.score}%", ""]
    for key, heading in SECTIONS:
        rows = [r for r in report.results if r.category == key]
        if rows:
            lines.append(heading.upper())
            lines += [f"- {r.requirement}: {r.status}" + (f" ({r.note})" if r.note else "") for r in rows]
            lines.append("")
    accepted = [w for w in entry.get("rewrites") or [] if w.get("state") == "accepted"]
    if accepted:
        lines += ["ACCEPTED WORDING"] + [f"- {w['suggestion']}" for w in accepted]
    return "\n".join(lines)


def message(text: str, kind: str = "plain") -> str:
    return f'<div class="msg {kind}" role="status">{esc(text)}</div>'


def checking() -> str:
    return ('<div class="msg plain checking" role="status"><span class="spin"></span>'
            "Checking your CV...</div>")
