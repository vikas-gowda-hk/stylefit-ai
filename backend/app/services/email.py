"""Transactional email. Development writes messages to `var/outbox` instead of sending them."""

from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.core.config import BACKEND_ROOT, get_settings
from app.core.security import utcnow

logger = logging.getLogger("stylefit.email")
OUTBOX = BACKEND_ROOT / "var" / "outbox"


def send_email(to: str, subject: str, body: str) -> None:
    """Send one plain-text email. Failures are logged, never raised into the request."""
    settings = get_settings()
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.email_from, to, subject
    message.set_content(body)
    if settings.email_backend == "outbox":
        OUTBOX.mkdir(parents=True, exist_ok=True)
        path = OUTBOX / f"{utcnow():%Y%m%d-%H%M%S-%f}.txt"
        path.write_text(f"To: {to}\nSubject: {subject}\n\n{body}", encoding="utf-8")
        logger.info("Email to %s saved to %s", to, path)
        return
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
            if settings.smtp_starttls:
                server.starttls()
            if settings.smtp_username:
                server.login(settings.smtp_username, settings.smtp_password.get_secret_value())
            server.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Could not send '%s' email", subject)


def send_verification(to: str, name: str, token: str) -> None:
    settings = get_settings()
    send_email(
        to,
        "Verify your StyleFit AI email",
        (
            f"Hi {name},\n\nConfirm this address to finish setting up your account:\n\n"
            f"{settings.frontend_url}/verify-email?token={token}\n\nThe link works for {settings.email_token_hours} hours. "
            "If you did not create an account, you can ignore this email.\n"
        ),
    )


def send_password_reset(to: str, name: str, token: str) -> None:
    settings = get_settings()
    send_email(
        to,
        "Reset your StyleFit AI password",
        (
            f"Hi {name},\n\nChoose a new password here:\n\n{settings.frontend_url}/reset-password?token={token}\n\n"
            f"The link works once, for {settings.password_reset_minutes} minutes. If you did not ask for this, your password is unchanged.\n"
        ),
    )
