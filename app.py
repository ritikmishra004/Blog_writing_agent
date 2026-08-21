import json
import re
from datetime import date
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st

from backend.graph import app


BASE_DIR = Path(__file__).resolve().parent
BLOGS_DIR = BASE_DIR / "generated_blogs"
BLOGS_DIR.mkdir(exist_ok=True)


def safe_slug(title: str) -> str:
    value = title.strip().lower()
    value = re.sub(r"[^a-z0-9 _-]+", "", value)
    value = re.sub(r"\s+", "_", value).strip("_")
    return value or "blog"


def extract_title_from_md(md: str, fallback: str) -> str:
    for line in md.splitlines():
        if line.startswith("# "):
            return line[2:].strip() or fallback
    return fallback


def save_blog(title: str, markdown: str) -> Path:
    path = BLOGS_DIR / f"{safe_slug(title)}.md"
    path.write_text(markdown, encoding="utf-8")
    return path


def list_past_blogs() -> List[Path]:
    files = [p for p in BLOGS_DIR.glob("*.md") if p.is_file()]
    return sorted(files, key=lambda p: p.stat().st_mtime, reverse=True)


def initialize_state() -> None:
    if "last_out" not in st.session_state:
        st.session_state["last_out"] = None
    if "logs" not in st.session_state:
        st.session_state["logs"] = []


def run_graph(inputs: Dict[str, Any], status, progress_area):
    current_state: Dict[str, Any] = {}

    for step in app.stream(inputs, stream_mode="values"):
        if isinstance(step, dict):
            current_state = step

            summary = {
                "mode": current_state.get("mode"),
                "needs_research": current_state.get("needs_research"),
                "queries": current_state.get("queries", [])[:5],
                "evidence_count": len(current_state.get("evidence", []) or []),
                "tasks": len(
                    (current_state.get("plan") or {}).get("tasks", [])
                )
                if isinstance(current_state.get("plan"), dict)
                else None,
                "sections_done": len(current_state.get("sections", []) or []),
            }
            progress_area.json(summary)

    status.update(
        label="✅ Blog generated successfully",
        state="complete",
        expanded=False,
    )
    return current_state


st.set_page_config(
    page_title="Blog Writing Agent",
    page_icon="✍️",
    layout="wide",
)

initialize_state()

st.title("✍️ Blog Writing Agent")
st.caption("LangGraph + Gemini + Tavily")

with st.sidebar:
    st.header("Generate New Blog")

    topic = st.text_area(
        "Topic",
        height=120,
        placeholder="e.g. How RAG works with LangGraph",
    )

    as_of = st.date_input("As-of date", value=date.today())

    run_btn = st.button(
        "🚀 Generate Blog",
        type="primary",
        use_container_width=True,
    )

    st.divider()
    st.subheader("Past Blogs")

    past_files = list_past_blogs()

    if not past_files:
        st.caption("No saved blogs yet.")
    else:
        labels = {}
        for p in past_files[:50]:
            try:
                title = extract_title_from_md(
                    p.read_text(encoding="utf-8"),
                    p.stem,
                )
            except Exception:
                title = p.stem
            labels[f"{title} · {p.name}"] = p

        selected_label = st.radio(
            "Select a blog",
            options=list(labels.keys()),
            label_visibility="collapsed",
        )

        if st.button("📂 Load Selected Blog", use_container_width=True):
            selected = labels[selected_label]
            st.session_state["last_out"] = {
                "plan": None,
                "evidence": [],
                "final": selected.read_text(
                    encoding="utf-8",
                    errors="replace",
                ),
            }

tab_plan, tab_evidence, tab_preview, tab_logs = st.tabs(
    ["🧩 Plan", "🔎 Evidence", "📝 Markdown Preview", "🧾 Logs"]
)

if run_btn:
    if not topic.strip():
        st.warning("Please enter a topic.")
        st.stop()

    inputs: Dict[str, Any] = {
        "topic": topic.strip(),
        "mode": "",
        "needs_research": False,
        "queries": [],
        "evidence": [],
        "plan": None,
        "as_of": as_of.isoformat(),
        "recency_days": 7,
        "sections": [],
        "merged_md": "",
        "final": "",
    }

    status = st.status("Running Blog Writing Agent…", expanded=True)
    progress_area = st.empty()

    try:
        out = run_graph(inputs, status, progress_area)
        st.session_state["last_out"] = out
        st.session_state["logs"].append(
            f"Generated blog for topic: {topic.strip()}"
        )

        plan = out.get("plan")
        final_md = out.get("final") or ""

        if plan and final_md:
            if hasattr(plan, "blog_title"):
                title = plan.blog_title
            elif isinstance(plan, dict):
                title = plan.get("blog_title", "blog")
            else:
                title = "blog"

            saved_path = save_blog(title, final_md)
            st.session_state["logs"].append(
                f"Saved: {saved_path.name}"
            )

    except Exception as exc:
        status.update(
            label="❌ Generation failed",
            state="error",
            expanded=True,
        )
        st.exception(exc)

out = st.session_state.get("last_out")

if out:
    with tab_plan:
        st.subheader("Plan")

        plan_obj = out.get("plan")

        if not plan_obj:
            st.info("No plan found for this saved blog.")
        else:
            if hasattr(plan_obj, "model_dump"):
                plan_dict = plan_obj.model_dump()
            elif isinstance(plan_obj, dict):
                plan_dict = plan_obj
            else:
                plan_dict = json.loads(
                    json.dumps(plan_obj, default=str)
                )

            st.write("**Title:**", plan_dict.get("blog_title"))

            cols = st.columns(3)
            cols[0].write(
                "**Audience:** "
                + str(plan_dict.get("audience"))
            )
            cols[1].write(
                "**Tone:** "
                + str(plan_dict.get("tone"))
            )
            cols[2].write(
                "**Blog kind:** "
                + str(plan_dict.get("blog_kind", ""))
            )

            tasks = plan_dict.get("tasks", [])

            if tasks:
                df = pd.DataFrame(
                    [
                        {
                            "id": task.get("id"),
                            "title": task.get("title"),
                            "target_words": task.get("target_words"),
                            "requires_research": task.get(
                                "requires_research"
                            ),
                            "requires_citations": task.get(
                                "requires_citations"
                            ),
                            "requires_code": task.get(
                                "requires_code"
                            ),
                            "tags": ", ".join(
                                task.get("tags") or []
                            ),
                        }
                        for task in tasks
                    ]
                ).sort_values("id")

                st.dataframe(
                    df,
                    use_container_width=True,
                    hide_index=True,
                )

                with st.expander("Task Details"):
                    st.json(tasks)

    with tab_evidence:
        st.subheader("Evidence")

        evidence = out.get("evidence") or []

        if not evidence:
            st.info(
                "No evidence returned. This can happen in "
                "closed-book mode or when Tavily is unavailable."
            )
        else:
            rows = []

            for item in evidence:
                if hasattr(item, "model_dump"):
                    item = item.model_dump()

                rows.append(
                    {
                        "title": item.get("title"),
                        "published_at": item.get("published_at"),
                        "source": item.get("source"),
                        "url": item.get("url"),
                    }
                )

            st.dataframe(
                pd.DataFrame(rows),
                use_container_width=True,
                hide_index=True,
            )

    with tab_preview:
        st.subheader("Markdown Preview")

        final_md = out.get("final") or ""

        if not final_md:
            st.warning("No final markdown found.")
        else:
            st.markdown(final_md)

            plan_obj = out.get("plan")

            if hasattr(plan_obj, "blog_title"):
                blog_title = plan_obj.blog_title
            elif isinstance(plan_obj, dict):
                blog_title = plan_obj.get("blog_title", "blog")
            else:
                blog_title = extract_title_from_md(
                    final_md,
                    "blog",
                )

            st.download_button(
                "⬇️ Download Markdown",
                data=final_md.encode("utf-8"),
                file_name=f"{safe_slug(blog_title)}.md",
                mime="text/markdown",
            )

    with tab_logs:
        st.subheader("Logs")

        if st.session_state["logs"]:
            st.text_area(
                "Event Log",
                value="\n\n".join(
                    st.session_state["logs"][-80:]
                ),
                height=520,
            )
        else:
            st.info("No logs yet.")
else:
    with tab_preview:
        st.info("Enter a topic and click Generate Blog.")
