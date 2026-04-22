from __future__ import annotations

from datetime import date, datetime, timedelta

from extensions import db
from models import RevisionItem, Subject, Topic


def sync_revision_items(user_id: int) -> None:
    """Ensure each topic owned by the user has a revision queue item."""
    topics = Topic.query.join(Subject, Topic.subject_id == Subject.id).filter(Subject.user_id == user_id).all()
    existing_topic_ids = {item.topic_id for item in RevisionItem.query.filter_by(user_id=user_id).all()}

    for topic in topics:
        if topic.id not in existing_topic_ids:
            db.session.add(
                RevisionItem(
                    user_id=user_id,
                    topic_id=topic.id,
                    next_review_date=date.today(),
                    interval_days=1,
                    repetitions=0,
                )
            )


def get_due_revision_items(user_id: int, limit: int = 8) -> list[RevisionItem]:
    sync_revision_items(user_id)
    db.session.flush()

    return (
        RevisionItem.query.filter_by(user_id=user_id)
        .filter(RevisionItem.next_review_date <= date.today())
        .order_by(RevisionItem.next_review_date.asc(), RevisionItem.interval_days.asc())
        .limit(limit)
        .all()
    )


def review_item(item: RevisionItem, success: bool) -> None:
    """Update spaced-repetition interval using a simple doubling strategy."""
    if success:
        item.repetitions += 1
        item.interval_days = min(30, max(1, item.interval_days * 2))
    else:
        item.interval_days = 1

    item.last_reviewed_at = datetime.utcnow()
    item.next_review_date = date.today() + timedelta(days=item.interval_days)
    db.session.add(item)
