from datetime import date, timedelta
from datetime import datetime
import os
from flask import Flask
from extensions import db, login_manager, mail
from models import User
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.tasks import tasks_bp
from routes.syllabus import syllabus_bp
from routes.calendar_routes import calendar_bp
from routes.notes import notes_bp
from routes.sessions import sessions_bp
from routes.reflections import reflections_bp
from routes.analytics import analytics_bp
from apscheduler.schedulers.background import BackgroundScheduler
from utils.emailer import send_email


SCHEDULER = BackgroundScheduler(daemon=True)


def _ensure_sqlite_columns(app: Flask) -> None:
    """Add missing columns for existing SQLite databases without requiring a manual migration."""
    if not app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        return

    table_columns = {
        "user": {
            "xp_points": "INTEGER NOT NULL DEFAULT 0",
            "streak_days": "INTEGER NOT NULL DEFAULT 0",
            "achievements": "TEXT NOT NULL DEFAULT '[]'",
        },
        "note": {
            "tags": "VARCHAR(255) NOT NULL DEFAULT ''",
        },
        "topic": {
            "difficulty": "VARCHAR(20) NOT NULL DEFAULT 'Medium'",
            "estimated_minutes": "INTEGER NOT NULL DEFAULT 60",
            "resource_link": "VARCHAR(500) NOT NULL DEFAULT ''",
            "file_path": "VARCHAR(500) NOT NULL DEFAULT ''",
        },
        "task": {
            "reminder_time": "DATETIME",
            "email_sent": "BOOLEAN NOT NULL DEFAULT 0",
        },
    }

    with db.engine.begin() as connection:
        for table_name, columns in table_columns.items():
            result = connection.exec_driver_sql(f"PRAGMA table_info({table_name})")
            existing = {row[1] for row in result.fetchall()}
            for column_name, ddl in columns.items():
                if column_name not in existing:
                    connection.exec_driver_sql(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {ddl}")


def _collect_reminders() -> None:
    from extensions import db
    from models import Reminder, StudySession, Task, User

    with SCHEDULER.app.app_context():
        today = date.today()
        tomorrow = today + timedelta(days=1)

        for user in User.query.all():
            existing_deadline = Reminder.query.filter_by(
                user_id=user.id,
                event_date=tomorrow,
                event_type="Deadline",
            ).first()
            if existing_deadline is None:
                upcoming_task = (
                    Task.query.filter_by(user_id=user.id, completed=False)
                    .filter(Task.deadline.isnot(None), db.func.date(Task.deadline) == tomorrow)
                    .order_by(Task.deadline.asc())
                    .first()
                )
                if upcoming_task is not None:
                    db.session.add(
                        Reminder(
                            title=f"Deadline tomorrow: {upcoming_task.title}",
                            event_date=tomorrow,
                            event_type="Deadline",
                            user_id=user.id,
                        )
                    )

            yesterday = today - timedelta(days=1)
            had_recent_session = (
                StudySession.query.filter_by(user_id=user.id)
                .filter(StudySession.session_date >= yesterday)
                .first()
                is not None
            )
            missed_streak_reminder = Reminder.query.filter_by(
                user_id=user.id,
                event_date=today,
                event_type="Study Reminder",
            ).first()
            if not had_recent_session and missed_streak_reminder is None:
                db.session.add(
                    Reminder(
                        title="You missed a study day. Schedule a short session today.",
                        event_date=today,
                        event_type="Study Reminder",
                        user_id=user.id,
                    )
                )

        db.session.commit()


def _send_deadline_email_reminders() -> None:
    from models import Task, User

    with SCHEDULER.app.app_context():
        now = datetime.utcnow()
        due_tasks = (
            Task.query.filter_by(email_sent=False)
            .filter(Task.reminder_time.isnot(None), Task.reminder_time <= now, Task.completed.is_(False))
            .all()
        )

        for task in due_tasks:
            user = User.query.filter_by(id=task.user_id).first()
            if user is None:
                continue

            deadline_text = task.deadline.strftime("%d %b %Y %H:%M") if task.deadline else "No deadline"
            body = f"Reminder: '{task.title}' is due on {deadline_text}."
            send_email(user.email, f"Task Reminder: {task.title}", body)
            task.email_sent = True

        db.session.commit()


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = "dev-secret-key-change-me"
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///study_planner.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["JSON_SORT_KEYS"] = False
    app.config["UPLOAD_FOLDER"] = os.path.join(app.static_folder, "uploads")
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

    # SMTP configuration can be overridden via environment variables.
    app.config["MAIL_SERVER"] = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    app.config["MAIL_PORT"] = int(os.getenv("MAIL_PORT", "587"))
    app.config["MAIL_USE_TLS"] = os.getenv("MAIL_USE_TLS", "true").lower() == "true"
    app.config["MAIL_USE_SSL"] = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
    app.config["MAIL_USERNAME"] = os.getenv("MAIL_USERNAME")
    app.config["MAIL_PASSWORD"] = os.getenv("MAIL_PASSWORD")
    app.config["MAIL_DEFAULT_SENDER"] = os.getenv("MAIL_DEFAULT_SENDER", os.getenv("MAIL_USERNAME", "noreply@studyflow.local"))

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    SCHEDULER.configure(timezone="UTC")
    SCHEDULER.app = app

    @login_manager.user_loader
    def load_user(user_id: str):
        return User.query.get(int(user_id))

    # Register each module as a separate Blueprint for modular architecture.
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(tasks_bp)
    app.register_blueprint(syllabus_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(notes_bp)
    app.register_blueprint(sessions_bp)
    app.register_blueprint(reflections_bp)
    app.register_blueprint(analytics_bp)

    with app.app_context():
        db.create_all()
        _ensure_sqlite_columns(app)
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
        if not SCHEDULER.running:
            SCHEDULER.add_job(_collect_reminders, "interval", hours=24, id="studyflow-reminders", replace_existing=True)
            SCHEDULER.add_job(
                _send_deadline_email_reminders,
                "interval",
                minutes=1,
                id="studyflow-email-reminders",
                replace_existing=True,
            )
            SCHEDULER.start()

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
