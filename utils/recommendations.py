from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from models import StudySession, Subject, Task


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def generate_recommendations(user_id: int) -> list[str]:
    today = date.today()
    week_start = _week_start(today)

    sessions = (
        StudySession.query.filter_by(user_id=user_id)
        .filter(StudySession.session_date >= week_start)
        .all()
    )

    subject_minutes = defaultdict(int)
    for session in sessions:
        subject_minutes[session.subject.lower()] += session.duration_minutes

    recommendations: list[str] = []

    subjects = Subject.query.filter_by(user_id=user_id).all()
    for subject in subjects:
        total_topics = len(subject.topics)
        completed_topics = sum(1 for topic in subject.topics if topic.completed)
        completion = (completed_topics / total_topics) if total_topics else 0
        studied_minutes = subject_minutes.get(subject.name.lower(), 0)

        if studied_minutes < 90:
            recommendations.append(f"Focus on {subject.name}: low study time this week.")

        if total_topics and completion < 0.6:
            pending_topic = next((topic for topic in subject.topics if not topic.completed), None)
            if pending_topic:
                recommendations.append(f"Revise {pending_topic.name} in {subject.name}.")
            else:
                recommendations.append(f"Revise core topics in {subject.name}.")

    incomplete_high_priority = (
        Task.query.filter_by(user_id=user_id, completed=False, priority="High")
        .order_by(Task.deadline.asc().nullslast())
        .limit(2)
        .all()
    )
    for task in incomplete_high_priority:
        recommendations.append(f"Complete high-priority task: {task.title}.")

    if not recommendations:
        recommendations.append("Great momentum. Keep your current study rhythm.")

    # Keep cards concise and avoid overwhelming users.
    return recommendations[:6]
