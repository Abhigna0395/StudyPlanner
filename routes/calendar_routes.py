import calendar
from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Reminder


calendar_bp = Blueprint("calendar", __name__, url_prefix="/calendar")


@calendar_bp.route("/", methods=["GET", "POST"])
@login_required
def monthly_calendar():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        event_date_str = request.form.get("event_date", "")
        event_type = request.form.get("event_type", "Reminder")

        if title and event_date_str:
            event_date = datetime.strptime(event_date_str, "%Y-%m-%d").date()
            reminder = Reminder(title=title, event_date=event_date, event_type=event_type, user_id=current_user.id)
            db.session.add(reminder)
            db.session.commit()
            flash("Reminder added.", "success")

        return redirect(url_for("calendar.monthly_calendar"))

    today = date.today()
    year = request.args.get("year", default=today.year, type=int)
    month = request.args.get("month", default=today.month, type=int)

    month_matrix = calendar.Calendar(firstweekday=0).monthdatescalendar(year, month)

    reminders = Reminder.query.filter_by(user_id=current_user.id).all()
    reminder_map = {}
    for reminder in reminders:
        reminder_map.setdefault(reminder.event_date.isoformat(), []).append(reminder)

    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    next_month = month + 1 if month < 12 else 1
    next_year = year if month < 12 else year + 1

    return render_template(
        "calendar.html",
        month_matrix=month_matrix,
        year=year,
        month=month,
        month_name=calendar.month_name[month],
        today=today,
        reminder_map=reminder_map,
        prev_month=prev_month,
        prev_year=prev_year,
        next_month=next_month,
        next_year=next_year,
    )


@calendar_bp.route("/delete/<int:reminder_id>", methods=["POST"])
@login_required
def delete_reminder(reminder_id: int):
    reminder = Reminder.query.filter_by(id=reminder_id, user_id=current_user.id).first_or_404()
    db.session.delete(reminder)
    db.session.commit()
    flash("Reminder deleted.", "success")
    return redirect(url_for("calendar.monthly_calendar"))
