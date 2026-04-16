from __future__ import annotations

from dataclasses import asdict

import streamlit as st

from mailpilot.agent import build_mail_workflow, build_services
from mailpilot.settings import AppConfig


def _email_rows(result_state: dict) -> list[dict]:
    rows = []
    for item in result_state.get("processed_emails", []):
        rows.append(
            {
                "id": item.message.id,
                "from": item.message.sender,
                "subject": item.message.subject,
                "labels": ", ".join(item.labels),
                "urgency": item.urgency.label if item.urgency else "unknown",
                "urgency_score": round(item.urgency.score, 3) if item.urgency else None,
                "schedule_items": len(item.schedule_items),
                "has_reply": item.reply_draft is not None,
            }
        )
    return rows


def _schedule_rows(result_state: dict) -> list[dict]:
    return [asdict(item) for item in result_state.get("schedule_items", [])]


def _reply_rows(result_state: dict) -> list[dict]:
    return [asdict(item) for item in result_state.get("reply_drafts", [])]


def main() -> None:
    config = AppConfig.from_env()
    default_query = "" if config.default_provider == "mock" else config.gmail_query

    st.set_page_config(page_title="MailPilot", layout="wide")
    st.title("MailPilot")
    st.caption("Extensible email processing agent built with LangGraph and Streamlit")

    with st.sidebar:
        st.subheader("Run settings")
        provider = st.selectbox(
            "Mail provider",
            ["mock", "gmail"],
            index=0 if config.default_provider == "mock" else 1,
        )
        query = st.text_input("Query", value=default_query)
        limit = st.slider("Email limit", min_value=1, max_value=30, value=config.default_limit)
        urgency_backend = st.selectbox(
            "Urgency backend",
            ["keyword", "transformers"],
            index=0 if config.urgency_backend == "keyword" else 1,
        )
        model_name = st.text_input(
            "Urgency model",
            value=config.urgency_model_name,
            help="Use a local model path or a Hugging Face model id in transformers mode.",
        )
        run = st.button("Run agent", type="primary", use_container_width=True)

    if run:
        effective_query = ""
        if provider == "gmail":
            effective_query = query
        elif query.strip() and query != config.gmail_query:
            effective_query = query

        with st.spinner("Running mail workflow..."):
            services = build_services(
                config,
                provider_name=provider,
                urgency_backend=urgency_backend,
                model_name=model_name,
            )
            workflow = build_mail_workflow(services)
            result = workflow.invoke(
                {
                    "query": effective_query,
                    "limit": limit,
                    "activity_log": [],
                }
            )
            st.session_state["mailpilot_result"] = result

    result = st.session_state.get("mailpilot_result")
    if not result:
        st.info("Run the workflow from the sidebar to inspect labels, urgency, schedule items, and reply drafts.")
        return

    summary = result.get("summary", {})
    metric_1, metric_2, metric_3, metric_4 = st.columns(4)
    metric_1.metric("Emails", summary.get("email_count", 0))
    metric_2.metric("Schedule items", summary.get("schedule_count", 0))
    metric_3.metric("Reply drafts", summary.get("reply_count", 0))
    metric_4.metric("High urgency", summary.get("urgency_breakdown", {}).get("high", 0))

    overview_tab, email_tab, schedule_tab, reply_tab, log_tab = st.tabs(
        ["Overview", "Emails", "Schedule", "Replies", "Logs"]
    )

    with overview_tab:
        st.subheader("Label breakdown")
        st.json(summary.get("label_breakdown", {}))
        st.subheader("Urgency breakdown")
        st.json(summary.get("urgency_breakdown", {}))

    with email_tab:
        st.subheader("Processed emails")
        st.dataframe(_email_rows(result), use_container_width=True)

    with schedule_tab:
        st.subheader("Extracted schedule items")
        schedule_rows = _schedule_rows(result)
        if schedule_rows:
            st.dataframe(schedule_rows, use_container_width=True)
        else:
            st.caption("No schedule item was extracted in this run.")

    with reply_tab:
        st.subheader("Reply drafts")
        reply_rows = _reply_rows(result)
        if reply_rows:
            st.dataframe(reply_rows, use_container_width=True)
        else:
            st.caption("No reply draft was generated in this run.")

    with log_tab:
        st.subheader("Workflow log")
        for item in result.get("activity_log", []):
            st.write(f"- {item}")


if __name__ == "__main__":
    main()
