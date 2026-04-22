import os
from datetime import datetime
from uuid import uuid4

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask import current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import Subject, Topic


syllabus_bp = Blueprint("syllabus", __name__, url_prefix="/syllabus")

ALLOWED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "txt", "md"}


def _allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def _save_upload(upload_file, user_id: int) -> str:
    filename = secure_filename(upload_file.filename)
    ext = filename.rsplit(".", 1)[1].lower()
    unique_name = f"{user_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}_{uuid4().hex[:8]}.{ext}"
    relative_path = f"uploads/{unique_name}"
    full_path = os.path.join(current_app.static_folder, relative_path)
    upload_file.save(full_path)
    return relative_path


@syllabus_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_syllabus():
    if request.method == "POST":
        form_type = request.form.get("form_type")

        if form_type == "subject":
            name = request.form.get("name", "").strip()
            if name:
                db.session.add(Subject(name=name, user_id=current_user.id))
                db.session.commit()
                flash("Subject added.", "success")

        if form_type == "topic":
            subject_id = request.form.get("subject_id", type=int)
            topic_name = request.form.get("topic_name", "").strip()
            difficulty = request.form.get("difficulty", "Medium")
            estimated_minutes = request.form.get("estimated_minutes", type=int) or 60
            resource_link = request.form.get("resource_link", "").strip()
            upload_file = request.files.get("resource_file")
            subject = Subject.query.filter_by(id=subject_id, user_id=current_user.id).first()
            if subject and topic_name:
                file_path = ""
                if upload_file and upload_file.filename:
                    if not _allowed_file(upload_file.filename):
                        flash("Invalid file type. Allowed: pdf, png, jpg, jpeg, txt, md.", "error")
                        return redirect(url_for("syllabus.manage_syllabus"))
                    file_path = _save_upload(upload_file, current_user.id)

                db.session.add(
                    Topic(
                        name=topic_name,
                        subject_id=subject.id,
                        difficulty=difficulty,
                        estimated_minutes=estimated_minutes,
                        resource_link=resource_link,
                        file_path=file_path,
                    )
                )
                db.session.commit()
                flash("Topic added.", "success")

        return redirect(url_for("syllabus.manage_syllabus"))

    subjects = Subject.query.filter_by(user_id=current_user.id).all()
    subject_progress = []

    for subject in subjects:
        total = len(subject.topics)
        done = sum(1 for t in subject.topics if t.completed)
        percent = int((done / total) * 100) if total else 0
        remaining_minutes = sum(t.estimated_minutes for t in subject.topics if not t.completed)
        subject_progress.append({"subject": subject, "percent": percent, "done": done, "total": total, "remaining_minutes": remaining_minutes})

    return render_template("syllabus.html", subject_progress=subject_progress)


@syllabus_bp.route("/toggle-topic/<int:topic_id>", methods=["POST"])
@login_required
def toggle_topic(topic_id: int):
    topic = (
        Topic.query.join(Subject, Topic.subject_id == Subject.id)
        .filter(Topic.id == topic_id, Subject.user_id == current_user.id)
        .first_or_404()
    )
    topic.completed = not topic.completed
    db.session.commit()
    flash("Topic status updated.", "success")
    return redirect(url_for("syllabus.manage_syllabus"))


@syllabus_bp.route("/upload-resource/<int:topic_id>", methods=["POST"])
@login_required
def upload_resource(topic_id: int):
    topic = (
        Topic.query.join(Subject, Topic.subject_id == Subject.id)
        .filter(Topic.id == topic_id, Subject.user_id == current_user.id)
        .first_or_404()
    )

    resource_link = request.form.get("resource_link", "").strip()
    upload_file = request.files.get("resource_file")

    if resource_link:
        topic.resource_link = resource_link

    if upload_file and upload_file.filename:
        if not _allowed_file(upload_file.filename):
            flash("Invalid file type. Allowed: pdf, png, jpg, jpeg, txt, md.", "error")
            return redirect(url_for("syllabus.manage_syllabus"))
        topic.file_path = _save_upload(upload_file, current_user.id)

    db.session.commit()
    flash("Resource updated.", "success")
    return redirect(url_for("syllabus.manage_syllabus"))


@syllabus_bp.route("/delete-subject/<int:subject_id>", methods=["POST"])
@login_required
def delete_subject(subject_id: int):
    subject = Subject.query.filter_by(id=subject_id, user_id=current_user.id).first_or_404()
    db.session.delete(subject)
    db.session.commit()
    flash("Subject deleted.", "success")
    return redirect(url_for("syllabus.manage_syllabus"))
