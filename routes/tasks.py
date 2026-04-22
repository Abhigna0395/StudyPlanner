from datetime import datetime, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Task
from utils import apply_task_completion_rewards


tasks_bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _build_reminder_time(deadline: datetime | None, amount: int | None, unit: str) -> datetime | None:
    if deadline is None:
        return None

    amount = amount or 1
    if amount < 1:
        amount = 1

    delta = timedelta(hours=amount) if unit == "hours" else timedelta(minutes=amount)
    reminder_time = deadline - delta
    return reminder_time if reminder_time > datetime.utcnow() else datetime.utcnow()


def _default_reminder_for(task: Task) -> tuple[int, str]:
    if task.deadline is None or task.reminder_time is None:
        return 1, "hours"

    delta = task.deadline - task.reminder_time
    total_minutes = int(max(1, delta.total_seconds() // 60))
    if total_minutes % 60 == 0:
        return max(1, total_minutes // 60), "hours"
    return total_minutes, "minutes"


@tasks_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_tasks():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        priority = request.form.get("priority", "Medium")
        deadline_str = request.form.get("deadline", "")
        reminder_amount = request.form.get("reminder_amount", type=int)
        reminder_unit = request.form.get("reminder_unit", "hours")

        if not title:
            flash("Task title is required.", "error")
            return redirect(url_for("tasks.manage_tasks"))

        deadline = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M") if deadline_str else None
        reminder_time = _build_reminder_time(deadline, reminder_amount, reminder_unit)

        task = Task(
            title=title,
            description=description,
            priority=priority,
            deadline=deadline,
            reminder_time=reminder_time,
            email_sent=False,
            user_id=current_user.id,
        )
        db.session.add(task)
        db.session.commit()
        flash("Task added.", "success")
        return redirect(url_for("tasks.manage_tasks"))

    q = request.args.get("q", "").strip()
    tasks_query = Task.query.filter_by(user_id=current_user.id).order_by(Task.deadline.asc().nullslast(), Task.created_at.desc())
    if q:
        tasks_query = tasks_query.filter(Task.title.ilike(f"%{q}%"))
    tasks = tasks_query.all()
    task_reminder_defaults = {task.id: _default_reminder_for(task) for task in tasks}

    return render_template("tasks.html", tasks=tasks, search=q, task_reminder_defaults=task_reminder_defaults)


@tasks_bp.route("/toggle/<int:task_id>", methods=["POST"])
@login_required
def toggle_task(task_id: int):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    was_completed = task.completed
    task.completed = not task.completed
    if not was_completed and task.completed:
        apply_task_completion_rewards(current_user, True)
    db.session.commit()
    flash("Task updated.", "success")
    return redirect(url_for("tasks.manage_tasks"))


@tasks_bp.route("/edit/<int:task_id>", methods=["POST"])
@login_required
def edit_task(task_id: int):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.title = request.form.get("title", task.title).strip()
    task.description = request.form.get("description", task.description).strip()
    task.priority = request.form.get("priority", task.priority)
    deadline_str = request.form.get("deadline", "")
    reminder_amount = request.form.get("reminder_amount", type=int)
    reminder_unit = request.form.get("reminder_unit", "hours")
    task.deadline = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M") if deadline_str else None
    task.reminder_time = _build_reminder_time(task.deadline, reminder_amount, reminder_unit)
    if task.reminder_time is not None:
        task.email_sent = False
    db.session.commit()
    flash("Task edited.", "success")
    return redirect(url_for("tasks.manage_tasks"))


@tasks_bp.route("/delete/<int:task_id>", methods=["POST"])
@login_required
def delete_task(task_id: int):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    flash("Task deleted.", "success")
    return redirect(url_for("tasks.manage_tasks"))
