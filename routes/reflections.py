from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Reflection


reflections_bp = Blueprint("reflections", __name__, url_prefix="/reflections")


def get_week_start(today: date) -> date:
    return today - timedelta(days=today.weekday())


@reflections_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_reflections():
    if request.method == "POST":
        went_well = request.form.get("went_well", "").strip()
        not_well = request.form.get("not_well", "").strip()
        improvements = request.form.get("improvements", "").strip()
        week_start = get_week_start(date.today())

        if not went_well or not not_well or not improvements:
            flash("Please fill all reflection fields.", "error")
            return redirect(url_for("reflections.manage_reflections"))

        existing = Reflection.query.filter_by(user_id=current_user.id, week_start=week_start).first()
        if existing:
            existing.went_well = went_well
            existing.not_well = not_well
            existing.improvements = improvements
            flash("This week's reflection was updated.", "success")
        else:
            db.session.add(
                Reflection(
                    week_start=week_start,
                    went_well=went_well,
                    not_well=not_well,
                    improvements=improvements,
                    user_id=current_user.id,
                )
            )
            flash("Weekly reflection saved.", "success")

        db.session.commit()
        return redirect(url_for("reflections.manage_reflections"))

    reflections = Reflection.query.filter_by(user_id=current_user.id).order_by(Reflection.week_start.desc()).all()
    return render_template("reflections.html", reflections=reflections)
