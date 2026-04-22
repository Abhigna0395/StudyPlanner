from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from models import StudySession, Task


def build_weekly_story(user_id: int) -> dict:
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    sessions = StudySession.query.filter_by(user_id=user_id).filter(StudySession.session_date >= week_start).all()
    study_minutes = sum(session.duration_minutes for session in sessions)

    day_minutes = defaultdict(int)
    for session in sessions:
        day_minutes[session.session_date.strftime("%A")] += session.duration_minutes

    best_day = max(day_minutes, key=day_minutes.get) if day_minutes else "No data"

    weekly_tasks = (
        Task.query.filter_by(user_id=user_id)
        .filter(Task.created_at >= week_start)
        .all()
    )
    completed_tasks = sum(1 for task in weekly_tasks if task.completed)
    completion_rate = round((completed_tasks / len(weekly_tasks)) * 100, 1) if weekly_tasks else 0

    highlights = [
        f"You studied {round(study_minutes / 60, 1)} hour(s) this week.",
        f"Most productive day: {best_day}.",
        f"Task completion this week: {completion_rate}%.",
    ]

    if study_minutes >= 600:
        highlights.append("Big win: you crossed 10+ focused hours.")
    elif study_minutes >= 300:
        highlights.append("Steady growth: you crossed 5+ focused hours.")
    else:
        highlights.append("Momentum tip: add one extra 25-minute focus block tomorrow.")

    return {
        "title": "Weekly Story",
        "subtitle": f"{week_start.strftime('%d %b')} - {today.strftime('%d %b')}",
        "metrics": {
            "study_hours": round(study_minutes / 60, 1),
            "best_day": best_day,
            "task_completion": completion_rate,
        },
        "highlights": highlights,
    }
