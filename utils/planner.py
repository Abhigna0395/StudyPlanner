from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timedelta

from models import StudySession, Subject, Task
from utils.revision import get_due_revision_items


def _priority_weight(priority: str) -> int:
    return {"High": 3, "Medium": 2, "Low": 1}.get(priority, 1)


def generate_daily_plan(user_id: int, available_minutes: int = 120) -> list[dict]:
    """Build a practical day plan from tasks, weak subjects, and revision due items."""
    available_minutes = max(30, available_minutes)
    today = date.today()
    now = datetime.utcnow()
    plan: list[dict] = []

    # 1) Include urgent tasks first.
    pending_tasks = (
        Task.query.filter_by(user_id=user_id, completed=False)
        .filter(Task.deadline.isnot(None))
        .order_by(Task.deadline.asc())
        .all()
    )

    weighted_tasks = sorted(
        pending_tasks,
        key=lambda task: (
            task.deadline,
            -_priority_weight(task.priority),
        ),
    )

    budget = available_minutes
    for task in weighted_tasks:
        if budget < 20:
            break

        # Give near deadlines more time.
        deadline_gap_hours = ((task.deadline - now).total_seconds() / 3600.0) if task.deadline else 999
        estimate = 45 if deadline_gap_hours <= 24 else 30
        estimate = min(estimate, budget)

        plan.append(
            {
                "kind": "task",
                "title": f"Finish task: {task.title}",
                "minutes": estimate,
                "reason": "High urgency" if deadline_gap_hours <= 24 else "Keeps deadlines safe",
            }
        )
        budget -= estimate

    # 2) Add revision blocks from spaced repetition queue.
    due_items = get_due_revision_items(user_id, limit=6)
    for item in due_items:
        if budget < 15:
            break
        estimate = min(20, budget)
        plan.append(
            {
                "kind": "revision",
                "title": f"Revise: {item.topic.name}",
                "minutes": estimate,
                "reason": "Due for spaced revision today",
            }
        )
        budget -= estimate

    # 3) Add weak-subject boost blocks based on this-week study time.
    week_start = today - timedelta(days=today.weekday())
    sessions = StudySession.query.filter_by(user_id=user_id).filter(StudySession.session_date >= week_start).all()
    subject_minutes = defaultdict(int)
    for session in sessions:
        subject_minutes[session.subject.lower()] += session.duration_minutes

    weak_subjects: list[str] = []
    for subject in Subject.query.filter_by(user_id=user_id).all():
        studied = subject_minutes.get(subject.name.lower(), 0)
        if studied < 90:
            weak_subjects.append(subject.name)

    for subject_name in weak_subjects:
        if budget < 15:
            break
        estimate = min(25, budget)
        plan.append(
            {
                "kind": "focus",
                "title": f"Focus block: {subject_name}",
                "minutes": estimate,
                "reason": "Low study coverage this week",
            }
        )
        budget -= estimate

    if not plan:
        plan.append(
            {
                "kind": "recovery",
                "title": "Light 30-min review session",
                "minutes": min(30, available_minutes),
                "reason": "No urgent backlog. Keep your streak alive.",
            }
        )

    return plan
