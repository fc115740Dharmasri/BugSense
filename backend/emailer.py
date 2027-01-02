import logging
import re
import smtplib
from email.message import EmailMessage

from backend import config

log = logging.getLogger("bugsense.email")
_HEADER_CTRL_RE = re.compile(r"[\r\n\x00]+")


def _clean_header(value: str) -> str:
    """Strip CR/LF/NUL characters to prevent SMTP header injection."""
    return _HEADER_CTRL_RE.sub(" ", str(value or "")).strip()


def send_email(to: str, subject: str, body: str) -> None:
    safe_to = _clean_header(to)
    safe_subject = _clean_header(subject)
    safe_from = _clean_header(config.SMTP_FROM)
    if not config.SMTP_HOST:   # development mode
        print(f"\n----- EMAIL (not sent, SMTP_HOST is empty) -----\nTo: {safe_to}\n"
              f"Subject: {safe_subject}\n\n{body}\n------------------------------------------------\n", flush=True)
        return
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = safe_from, safe_to, safe_subject
    message.set_content(body)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()
        if config.SMTP_USER:
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(message)
