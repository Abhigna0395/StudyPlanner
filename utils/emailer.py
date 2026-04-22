from flask import current_app, render_template
from flask_mail import Message

from extensions import mail


def send_email(to: str, subject: str, body: str) -> None:
    """Send a plain-text and HTML email to a single recipient."""
    sender = current_app.config.get("MAIL_DEFAULT_SENDER")
    html_body = render_template("emails/reminder.html", body=body)

    message = Message(
        subject=subject,
        recipients=[to],
        body=body,
        html=html_body,
        sender=sender,
    )
    mail.send(message)
