from __future__ import annotations

from datetime import date, timedelta

from extensions import db
from models import PomodoroSession, StudySession, Task, User


ACHIEVEMENTS = {
    "streak_7": "7-day streak",
    "tasks_50": "50 tasks completed",
    "pomodoro_10": "10 Pomodoro sessions",
}


def _day_before(day: date) -> date:
    return day - timedelta(days=1)


def refresh_user_streak_and_achievements(user: User) -> None:
    today = date.today()

    session_days = {
        record.session_date
        for record in StudySession.query.filter_by(user_id=user.id)
        .filter(StudySession.session_date <= today)
        .all()
    }

    if not session_days:
        user.streak_days = 0
    else:
        cursor = max(session_days)
        streak = 1
        cursor = _day_before(cursor)
        while cursor in session_days:
            streak += 1
            cursor = _day_before(cursor)
        user.streak_days = streak

    achievements = set(user.get_achievements())

    completed_tasks = Task.query.filter_by(user_id=user.id, completed=True).count()
    pomodoro_count = PomodoroSession.query.filter_by(user_id=user.id).count()

    if user.streak_days >= 7:
        achievements.add(ACHIEVEMENTS["streak_7"])
    if completed_tasks >= 50:
        achievements.add(ACHIEVEMENTS["tasks_50"])
    if pomodoro_count >= 10:
        achievements.add(ACHIEVEMENTS["pomodoro_10"])

    user.set_achievements(list(achievements))


def apply_task_completion_rewards(user: User, just_completed: bool) -> None:
    if just_completed:
        user.xp_points = (user.xp_points or 0) + 10

    refresh_user_streak_and_achievements(user)
    db.session.add(user)


def apply_study_session_rewards(user: User) -> None:
    user.xp_points = (user.xp_points or 0) + 20
    refresh_user_streak_and_achievements(user)
    db.session.add(user)
