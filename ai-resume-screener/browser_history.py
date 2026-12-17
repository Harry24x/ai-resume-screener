"""Past comparisons, kept in the visitor's own browser (localStorage).

The server keeps them only for the running session, so one visitor never sees
another visitor's history."""

import json

import streamlit as st
import streamlit.components.v2 as components

LIMIT = 20

_STORE = components.component(
    "cvpro_history",
    html="<span></span>",
    js="""
    export default function({ data, setStateValue }) {
      const key = "cvpro.history.v1";
      try {
        if (data.entries === null) setStateValue("stored", localStorage.getItem(key) || "[]");
        else localStorage.setItem(key, data.entries);
      } catch (e) {
        if (data.entries === null) setStateValue("stored", "[]");
      }
    }
    """,
)


def entries() -> list[dict]:
    return st.session_state.setdefault("history", [])


def sync() -> None:
    """Loads once, afterwards saves. Call once per run, after all changes."""
    loaded = st.session_state.get("history_loaded", False)
    result = _STORE(
        data={"entries": json.dumps(entries()) if loaded else None},
        key="history_store", on_stored_change=lambda: None, height=1,
    )
    if not loaded and result.stored is not None:
        try:
            old = [e for e in json.loads(result.stored) if isinstance(e, dict) and "report" in e]
        except (ValueError, TypeError):
            old = []
        st.session_state.history = (entries() + old)[:LIMIT]
        st.session_state.history_loaded = True
        st.rerun()


def add(entry: dict) -> None:
    st.session_state.history = [entry, *entries()][:LIMIT]
