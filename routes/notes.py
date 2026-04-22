from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from extensions import db
from models import Note


notes_bp = Blueprint("notes", __name__, url_prefix="/notes")


@notes_bp.route("/", methods=["GET", "POST"])
@login_required
def manage_notes():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        subject = request.form.get("subject", "General").strip() or "General"
        content = request.form.get("content", "").strip()
        tags = request.form.get("tags", "").strip()

        if not title or not content:
            flash("Title and content are required.", "error")
            return redirect(url_for("notes.manage_notes"))

        db.session.add(Note(title=title, subject=subject, content=content, tags=tags, user_id=current_user.id))
        db.session.commit()
        flash("Note saved.", "success")
        return redirect(url_for("notes.manage_notes"))

    q = request.args.get("q", "").strip()
    tag = request.args.get("tag", "").strip().lower()
    notes_query = Note.query.filter_by(user_id=current_user.id).order_by(Note.updated_at.desc())
    if q:
        notes_query = notes_query.filter((Note.title.ilike(f"%{q}%")) | (Note.subject.ilike(f"%{q}%")))
    if tag:
        notes_query = notes_query.filter(Note.tags.ilike(f"%{tag}%"))

    notes = notes_query.all()
    available_tags = sorted({item.strip() for note in Note.query.filter_by(user_id=current_user.id).all() for item in (note.tags or "").split(",") if item.strip()})
    return render_template("notes.html", notes=notes, search=q, selected_tag=tag, available_tags=available_tags)


@notes_bp.route("/edit/<int:note_id>", methods=["POST"])
@login_required
def edit_note(note_id: int):
    note = Note.query.filter_by(id=note_id, user_id=current_user.id).first_or_404()
    note.title = request.form.get("title", note.title).strip()
    note.subject = request.form.get("subject", note.subject).strip() or "General"
    note.content = request.form.get("content", note.content).strip()
    note.tags = request.form.get("tags", note.tags).strip()
    db.session.commit()
    flash("Note updated.", "success")
    return redirect(url_for("notes.manage_notes"))


@notes_bp.route("/delete/<int:note_id>", methods=["POST"])
@login_required
def delete_note(note_id: int):
    note = Note.query.filter_by(id=note_id, user_id=current_user.id).first_or_404()
    db.session.delete(note)
    db.session.commit()
    flash("Note deleted.", "success")
    return redirect(url_for("notes.manage_notes"))
