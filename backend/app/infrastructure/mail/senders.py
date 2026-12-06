import logging
import smtplib
from email.message import EmailMessage
from email.utils import formataddr

from app.domain.entities import Mail

log = logging.getLogger(__name__)
APP_NAME = "Repository Analyzer"


class SmtpMailer:
    """Надсилає листи через SMTP (STARTTLS на 587, SSL на 465). Помилки лише логуються: лист не повинен ламати запит."""

    def __init__(self, host: str, port: int, user: str, password: str, from_addr: str = "", timeout: int = 15):
        self.host, self.port, self.user, self.password = host, port, user, password
        self.from_addr = from_addr or user
        self.timeout = timeout

    def send(self, mail: Mail) -> None:
        msg = EmailMessage()
        msg["From"] = formataddr((APP_NAME, self.from_addr))
        msg["To"] = mail.to
        msg["Subject"] = mail.subject
        msg.set_content(mail.body)
        try:
            if self.port == 465:
                with smtplib.SMTP_SSL(self.host, self.port, timeout=self.timeout) as s:
                    self._deliver(s, msg)
            else:
                with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as s:
                    s.starttls()
                    self._deliver(s, msg)
        except Exception:  # noqa: BLE001 — відправка у фоні: ніколи не піднімаємо виняток нагору
            log.exception("Не вдалося надіслати лист «%s» на %s", mail.subject, mail.to)

    def _deliver(self, s: smtplib.SMTP, msg: EmailMessage) -> None:
        if self.user:
            s.login(self.user, self.password)
        s.send_message(msg)
        log.info("Лист «%s» надіслано на %s", msg["Subject"], msg["To"])


class ConsoleMailer:
    """SMTP не налаштовано: лист виводиться в лог разом з посиланням (лише для розробки!)."""

    def send(self, mail: Mail) -> None:
        log.warning("SMTP не налаштовано — лист не надіслано, а виведено тут.\nTo: %s\nSubject: %s\n\n%s",
                    mail.to, mail.subject, mail.body)
