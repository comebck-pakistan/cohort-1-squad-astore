from __future__ import annotations

import json

from .analytics_service import PerformanceAnalytics


MAX_CONTEXT_CHARACTERS = 6000


def build_student_context(analytics: PerformanceAnalytics) -> str:
    """Build a compact, PII-free snapshot from already calculated metrics."""
    data = analytics.as_dict()
    overall = data["overall"]
    if overall["tests_taken"] == 0 or overall["total_answered"] == 0:
        return (
            "Student has not completed enough tests yet to infer weak areas. "
            "Do not invent performance, strengths, or weaknesses."
        )

    reliable_subjects = [item for item in data["subjects"] if item["attempted"] >= 3]
    strongest_subject = (
        max(reliable_subjects, key=lambda item: (item["accuracy"], item["attempted"]))
        if reliable_subjects
        else None
    )
    weakest_subject = (
        min(reliable_subjects, key=lambda item: (item["accuracy"], -item["attempted"]))
        if reliable_subjects
        else None
    )
    snapshot = {
        "data_scope": "Authenticated student's deterministic quiz analytics only",
        "overall_question_performance": overall,
        "subject_performance": data["subjects"][:10],
        "strongest_subject_if_reliable": strongest_subject,
        "weakest_subject_if_reliable": weakest_subject,
        "reliable_weak_topics": data["weak_topics"],
        "low_sample_topics": data["insufficient_data_topics"][:5],
        "recent_performance": data["recent_performance"],
        "rules": {
            "weak_topic_minimum_answered": 3,
            "weak_topic_accuracy_below_percent": 70,
            "low_sample_topics_are_not_confirmed_weaknesses": True,
        },
    }
    serialized = json.dumps(snapshot, default=str, separators=(",", ":"))
    return serialized[:MAX_CONTEXT_CHARACTERS]
