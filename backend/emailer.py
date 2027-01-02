import logging
import smtplib
from email.message import EmailMessage

from backend import config

log = logging.getLogger("bugsense.email")


def send_email(to: str, subject: str, body: str) -> None:
    if not config.SMTP_HOST:   # development mode
        print(f"\n----- EMAIL (not sent, SMTP_HOST is empty) -----\nTo: {to}\n"
              f"Subject: {subject}\n\n{body}\n------------------------------------------------\n", flush=True)
        return
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = config.SMTP_FROM, to, subject
    message.set_content(body)
    with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as smtp:
        smtp.starttls()
        if config.SMTP_USER:
            smtp.login(config.SMTP_USER, config.SMTP_PASSWORD)
        smtp.send_message(message)
