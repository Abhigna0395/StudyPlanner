from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta

from models import PomodoroSession, StudySession, Subject, Task


def _week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def _hours(minutes: int) -> float:
    return round(minutes / 60.0, 2)


def build_analytics_data(user_id: int) -> dict:
    today = date.today()
    this_week_start = _week_start(today)
    previous_week_start = this_week_start - timedelta(days=7)

    # Last 7 calendar days for daily trend.
    last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    daily_map = {d.isoformat(): 0 for d in last_7_days}

    # Current week for weekly distribution.
    this_week_days = [this_week_start + timedelta(days=i) for i in range(7)]
    weekly_map = {d.isoformat(): 0 for d in this_week_days}

    recent_sessions = (
        StudySession.query.filter_by(user_id=user_id)
        .filter(StudySession.session_date >= previous_week_start)
        .all()
    )

    subject_minutes = defaultdict(int)
    weekly_minutes_total = 0
    for session in recent_sessions:
        subject_minutes[session.subject] += session.duration_minutes

        session_day = session.session_date.isoformat()
        if session_day in daily_map:
            daily_map[session_day] += session.duration_minutes
        if session_day in weekly_map:
            weekly_map[session_day] += session.duration_minutes
            weekly_minutes_total += session.duration_minutes

    tasks = Task.query.filter_by(user_id=user_id).all()
    completed_tasks = sum(1 for task in tasks if task.completed)
    pending_tasks = len(tasks) - completed_tasks

    pomodoro_week_count = (
        PomodoroSession.query.filter_by(user_id=user_id)
        .filter(PomodoroSession.completed_at >= this_week_start)
        .count()
    )

    return {
        "daily_hours": {
            "labels": [d.strftime("%a") for d in last_7_days],
            "values": [_hours(daily_map[d.isoformat()]) for d in last_7_days],
        },
        "weekly_hours": {
            "labels": [d.strftime("%a") for d in this_week_days],
            "values": [_hours(weekly_map[d.isoformat()]) for d in this_week_days],
        },
        "subject_distribution": {
            "labels": list(subject_minutes.keys()) or ["No Data"],
            "values": [
                _hours(minutes) for minutes in subject_minutes.values()
            ]
            or [0],
        },
        "task_completion": {
            "labels": ["Completed", "Pending"],
            "values": [completed_tasks, pending_tasks],
            "completion_rate": round((completed_tasks / len(tasks)) * 100, 2) if tasks else 0,
        },
        "pomodoro": {
            "weekly_completed": pomodoro_week_count,
        },
        "study_hours_week": _hours(weekly_minutes_total),
    }


def compute_focus_score(user_id: int, analytics_data: dict | None = None) -> dict:
    data = analytics_data or build_analytics_data(user_id)

    completion_rate = data["task_completion"]["completion_rate"]

    # Normalize study hours to a 0-100 scale where 14h/week is excellent.
    study_hours_raw = data["study_hours_week"]
    study_hours_score = min(100.0, (study_hours_raw / 14.0) * 100.0)

    # Normalize pomodoro sessions where 20/week is excellent.
    pomodoro_raw = data["pomodoro"]["weekly_completed"]
    pomodoro_score = min(100.0, (pomodoro_raw / 20.0) * 100.0)

    score = (completion_rate * 0.4) + (study_hours_score * 0.3) + (pomodoro_score * 0.3)
    score = round(max(0.0, min(score, 100.0)), 1)

    if score < 40:
        label = "Low"
    elif score < 75:
        label = "Moderate"
    else:
        label = "High"

    return {
        "score": score,
        "label": label,
        "components": {
            "task_completion_percent": round(completion_rate, 2),
            "study_hours_week": study_hours_raw,
            "pomodoro_sessions_week": pomodoro_raw,
        },
    }


def build_weekly_insights(user_id: int) -> list[str]:
    today = date.today()
    this_week_start = _week_start(today)
    previous_week_start = this_week_start - timedelta(days=7)

    this_week_sessions = (
        StudySession.query.filter_by(user_id=user_id)
        .filter(StudySession.session_date >= this_week_start)
        .all()
    )
    previous_week_sessions = (
        StudySession.query.filter_by(user_id=user_id)
        .filter(
            StudySession.session_date >= previous_week_start,
            StudySession.session_date < this_week_start,
        )
        .all()
    )

    this_minutes = sum(session.duration_minutes for session in this_week_sessions)
    previous_minutes = sum(session.duration_minutes for session in previous_week_sessions)

    insights: list[str] = []
    if previous_minutes > 0:
        delta = ((this_minutes - previous_minutes) / previous_minutes) * 100
        if delta >= 0:
            insights.append(f"You studied {delta:.0f}% more than last week.")
        else:
            insights.append(f"You studied {abs(delta):.0f}% less than last week.")
    elif this_minutes > 0:
        insights.append("Great start: no study time last week, but you are active this week.")
    else:
        insights.append("No study sessions logged this week yet. Start with one focused session today.")

    day_minutes = defaultdict(int)
    for session in this_week_sessions:
        day_minutes[session.session_date.strftime("%A")] += session.duration_minutes

    if day_minutes:
        best_day = max(day_minutes, key=day_minutes.get)
        insights.append(f"Most productive day: {best_day}.")
    else:
        insights.append("Most productive day: not enough data yet.")

    overdue_tasks = (
        Task.query.filter_by(user_id=user_id, completed=False)
        .filter(Task.deadline.isnot(None), Task.deadline < today)
        .count()
    )
    if overdue_tasks:
        insights.append(f"You have {overdue_tasks} overdue task(s). Prioritize clearing these first.")

    return insights
