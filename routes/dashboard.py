from datetime import date, timedelta, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Task, StudySession, Subject, PomodoroSession, Topic, RevisionItem
from utils import (
    build_analytics_data,
    build_weekly_insights,
    compute_focus_score,
    generate_recommendations,
    generate_daily_plan,
    get_due_revision_items,
    review_item,
    build_weekly_story,
)


dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/dashboard")


@dashboard_bp.route("/")
@login_required
def home():
    today = date.today()
    now = datetime.utcnow()
    week_start = today - timedelta(days=today.weekday())

    todays_tasks = (
        Task.query.filter_by(user_id=current_user.id, completed=False)
        .filter(Task.deadline.isnot(None), db.func.date(Task.deadline) == today)
        .all()
    )
    upcoming_deadlines = (
        Task.query.filter_by(user_id=current_user.id, completed=False)
        .filter(Task.deadline.isnot(None), Task.deadline >= now)
        .order_by(Task.deadline.asc())
        .limit(5)
        .all()
    )

    sessions_today = StudySession.query.filter_by(user_id=current_user.id, session_date=today).all()
    sessions_week = StudySession.query.filter_by(user_id=current_user.id).filter(StudySession.session_date >= week_start).all()
    study_today_minutes = sum(s.duration_minutes for s in sessions_today)
    study_week_minutes = sum(s.duration_minutes for s in sessions_week)
    pomodoro_sessions_week = PomodoroSession.query.filter_by(user_id=current_user.id).filter(PomodoroSession.completed_at >= week_start).count()

    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    recent_resources = (
        Topic.query.join(Subject, Topic.subject_id == Subject.id)
        .filter(Subject.user_id == current_user.id)
        .filter((Topic.resource_link != "") | (Topic.file_path != ""))
        .order_by(Topic.id.desc())
        .limit(6)
        .all()
    )
    completed_topics = 0
    total_topics = 0
    for subject in subjects:
        total_topics += len(subject.topics)
        completed_topics += sum(1 for topic in subject.topics if topic.completed)

    progress_percent = int((completed_topics / total_topics) * 100) if total_topics else 0

    quote = "Small progress each day adds up to big results."
    analytics_data = build_analytics_data(current_user.id)
    focus_score = compute_focus_score(current_user.id, analytics_data)
    recommendations = generate_recommendations(current_user.id)
    weekly_insights = build_weekly_insights(current_user.id)
    plan_minutes = request.args.get("plan_minutes", default=120, type=int)
    smart_plan = generate_daily_plan(current_user.id, plan_minutes)
    due_revision_items = get_due_revision_items(current_user.id)
    weekly_story = build_weekly_story(current_user.id)

    return render_template(
        "dashboard.html",
        todays_tasks=todays_tasks,
        upcoming_deadlines=upcoming_deadlines,
        study_today_minutes=study_today_minutes,
        study_week_minutes=study_week_minutes,
        pomodoro_sessions_week=pomodoro_sessions_week,
        progress_percent=progress_percent,
        quote=quote,
        analytics_data=analytics_data,
        focus_score=focus_score,
        recommendations=recommendations,
        weekly_insights=weekly_insights,
        recent_resources=recent_resources,
        smart_plan=smart_plan,
        due_revision_items=due_revision_items,
        weekly_story=weekly_story,
        plan_minutes=plan_minutes,
    )


@dashboard_bp.route("/revision/<int:item_id>/<string:result>", methods=["POST"])
@login_required
def review_revision(item_id: int, result: str):
    revision_item = RevisionItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    review_item(revision_item, success=result == "done")
    db.session.commit()
    flash("Revision queue updated.", "success")
    return redirect(url_for("dashboard.home"))
