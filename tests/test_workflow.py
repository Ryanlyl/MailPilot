from pathlib import Path

from mailpilot.agent.services import AgentServices
from mailpilot.agent.workflow import build_mail_workflow
from mailpilot.classifiers.labeling import RuleBasedLabelClassifier
from mailpilot.extractors.schedule import RegexScheduleExtractor
from mailpilot.providers.mock import MockMailProvider
from mailpilot.responders.reply import TemplateReplyGenerator
from mailpilot.urgency import KeywordUrgencyAnalyzer


def test_workflow_with_mock_data():
    services = AgentServices(
        mail_provider=MockMailProvider(Path("data/sample_emails.json")),
        labeler=RuleBasedLabelClassifier(),
        urgency_analyzer=KeywordUrgencyAnalyzer(),
        schedule_extractor=RegexScheduleExtractor(),
        reply_generator=TemplateReplyGenerator(),
    )
    workflow = build_mail_workflow(services)

    result = workflow.invoke({"query": "", "limit": 10, "activity_log": []})

    assert result["summary"]["email_count"] == 5
    assert result["summary"]["reply_count"] >= 3
    assert result["summary"]["schedule_count"] >= 2
    assert result["summary"]["urgency_breakdown"]["high"] >= 1
