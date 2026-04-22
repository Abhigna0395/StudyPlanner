from datetime import datetime, date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, jsonify
from flask_login import login_required, current_user
from extensions import db
from models import StudySession, PomodoroSession
from utils import apply_study_session_rewards, refresh_user_streak_and_achievements


sessions_bp = Blueprint("sessions", __name__, url_prefix="/sessions")


@sessions_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_sessions():
    if request.method == "POST":
        subject = request.form.get("subject", "").strip()
        duration_minutes = request.form.get("duration_minutes", type=int)
        session_date_str = request.form.get("session_date", "")

        if not subject or not duration_minutes:
            flash("Subject and duration are required.", "error")
            return redirect(url_for("sessions.manage_sessions"))

        session_date = datetime.strptime(session_date_str, "%Y-%m-%d").date() if session_date_str else date.today()
        db.session.add(
            StudySession(
                subject=subject,
                duration_minutes=duration_minutes,
                session_date=session_date,
                user_id=current_user.id,
            )
        )
        apply_study_session_rewards(current_user)
        db.session.commit()
        flash("Study session added.", "success")
        return redirect(url_for("sessions.manage_sessions"))

    sessions = (
        StudySession.query.filter_by(user_id=current_user.id)
        .order_by(StudySession.session_date.desc(), StudySession.created_at.desc())
        .all()
    )

    today = date.today()
    last_7_days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    daily_map = {d.isoformat(): 0 for d in last_7_days}
    for entry in StudySession.query.filter_by(user_id=current_user.id).filter(StudySession.session_date >= last_7_days[0]).all():
        daily_map[entry.session_date.isoformat()] += entry.duration_minutes

    chart_labels = [d.strftime("%a") for d in last_7_days]
    chart_values = [round(daily_map[d.isoformat()] / 60, 2) for d in last_7_days]

    return render_template(
        "sessions.html",
        sessions=sessions,
        chart_labels=chart_labels,
        chart_values=chart_values,
    )


@sessions_bp.route("/start", methods=["POST"])
@login_required
def start_session_timer():
    subject = request.form.get("subject", "Focus Study").strip() or "Focus Study"
    session["study_timer_start"] = datetime.utcnow().isoformat()
    session["study_timer_subject"] = subject
    flash("Study timer started.", "success")
    return redirect(url_for("sessions.manage_sessions"))


@sessions_bp.route("/stop", methods=["POST"])
@login_required
def stop_session_timer():
    started_at_str = session.get("study_timer_start")
    if not started_at_str:
        flash("No running session found.", "error")
        return redirect(url_for("sessions.manage_sessions"))

    started_at = datetime.fromisoformat(started_at_str)
    delta = datetime.utcnow() - started_at
    minutes = max(1, int(delta.total_seconds() // 60))

    db.session.add(
        StudySession(
            subject=session.get("study_timer_subject", "Focus Study"),
            duration_minutes=minutes,
            session_date=date.today(),
            user_id=current_user.id,
        )
    )
    apply_study_session_rewards(current_user)
    db.session.commit()

    session.pop("study_timer_start", None)
    session.pop("study_timer_subject", None)
    flash(f"Study timer stopped. Saved {minutes} minutes.", "success")
    return redirect(url_for("sessions.manage_sessions"))


@sessions_bp.route("/pomodoro-complete", methods=["POST"])
@login_required
def pomodoro_complete():
    db.session.add(PomodoroSession(user_id=current_user.id))
    refresh_user_streak_and_achievements(current_user)
    db.session.commit()
    return jsonify({"status": "ok"})


@sessions_bp.route("/delete/<int:session_id>", methods=["POST"])
@login_required
def delete_session(session_id: int):
    study_session = StudySession.query.filter_by(id=session_id, user_id=current_user.id).first_or_404()
    db.session.delete(study_session)
    db.session.commit()
    flash("Session deleted.", "success")
    return redirect(url_for("sessions.manage_sessions"))
