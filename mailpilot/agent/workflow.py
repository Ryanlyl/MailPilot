from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from dataclasses import replace

from mailpilot.agent.services import AgentServices
from mailpilot.agent.state import AgentState
from mailpilot.schemas import ProcessedEmail


class _SimpleCompiledWorkflow:
    def __init__(self, nodes: list[Callable[[AgentState], AgentState]]) -> None:
        self.nodes = nodes

    def invoke(self, state: AgentState) -> AgentState:
        current: AgentState = dict(state)
        activity_log = list(current.get("activity_log", []))

        for node in self.nodes:
            update = node(current)
            if not update:
                continue

            new_log_items = update.get("activity_log", [])
            activity_log.extend(new_log_items)

            for key, value in update.items():
                if key == "activity_log":
                    continue
                current[key] = value

            current["activity_log"] = activity_log

        return current


def build_mail_workflow(services: AgentServices):
    def fetch_emails(state: AgentState) -> AgentState:
        query = state.get("query", "")
        limit = state.get("limit", 10)
        emails = services.mail_provider.fetch_messages(query=query, limit=limit)
        return {
            "emails": emails,
            "activity_log": [f"Fetched {len(emails)} emails from provider."],
        }

    def classify_labels(state: AgentState) -> AgentState:
        processed: list[ProcessedEmail] = []
        for message in state.get("emails", []):
            processed.append(
                ProcessedEmail(
                    message=message,
                    labels=services.labeler.classify(message),
                )
            )
        return {
            "processed_emails": processed,
            "activity_log": ["Classified email labels."],
        }

    def analyze_urgency(state: AgentState) -> AgentState:
        updated: list[ProcessedEmail] = []
        for item in state.get("processed_emails", []):
            urgency = services.urgency_analyzer.predict(item.message)
            updated.append(replace(item, urgency=urgency))
        return {
            "processed_emails": updated,
            "activity_log": ["Scored urgency for all emails."],
        }

    def extract_schedule(state: AgentState) -> AgentState:
        updated: list[ProcessedEmail] = []
        schedule_items = []
        for item in state.get("processed_emails", []):
            extracted = services.schedule_extractor.extract(item.message)
            schedule_items.extend(extracted)
            updated.append(replace(item, schedule_items=extracted))
        return {
            "processed_emails": updated,
            "schedule_items": schedule_items,
            "activity_log": [f"Extracted {len(schedule_items)} schedule items."],
        }

    def generate_replies(state: AgentState) -> AgentState:
        updated: list[ProcessedEmail] = []
        drafts = []
        for item in state.get("processed_emails", []):
            draft = services.reply_generator.generate(
                item.message,
                item.labels,
                item.urgency,
                item.schedule_items,
            )
            if draft is not None:
                drafts.append(draft)
            updated.append(replace(item, reply_draft=draft))

        return {
            "processed_emails": updated,
            "reply_drafts": drafts,
            "activity_log": [f"Generated {len(drafts)} reply drafts."],
        }

    def summarize(state: AgentState) -> AgentState:
        label_counter = Counter()
        urgency_counter = Counter()
        for item in state.get("processed_emails", []):
            label_counter.update(item.labels)
            urgency_counter.update([item.urgency.label if item.urgency else "unknown"])

        summary = {
            "email_count": len(state.get("processed_emails", [])),
            "schedule_count": len(state.get("schedule_items", [])),
            "reply_count": len(state.get("reply_drafts", [])),
            "label_breakdown": dict(label_counter),
            "urgency_breakdown": dict(urgency_counter),
        }
        return {
            "summary": summary,
            "activity_log": ["Built summary dashboard metrics."],
        }

    nodes = [
        fetch_emails,
        classify_labels,
        analyze_urgency,
        extract_schedule,
        generate_replies,
        summarize,
    ]

    try:
        from langgraph.graph import END, START, StateGraph
    except ModuleNotFoundError:
        return _SimpleCompiledWorkflow(nodes)

    graph = StateGraph(AgentState)
    graph.add_node("fetch_emails", fetch_emails)
    graph.add_node("classify_labels", classify_labels)
    graph.add_node("analyze_urgency", analyze_urgency)
    graph.add_node("extract_schedule", extract_schedule)
    graph.add_node("generate_replies", generate_replies)
    graph.add_node("summarize", summarize)
    graph.add_edge(START, "fetch_emails")
    graph.add_edge("fetch_emails", "classify_labels")
    graph.add_edge("classify_labels", "analyze_urgency")
    graph.add_edge("analyze_urgency", "extract_schedule")
    graph.add_edge("extract_schedule", "generate_replies")
    graph.add_edge("generate_replies", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile()
