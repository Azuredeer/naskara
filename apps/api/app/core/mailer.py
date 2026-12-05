"""Pengiriman email transaksional (reset password, dsb.).

Backend dipilih lewat MAIL_BACKEND:
- console: isi email ditulis ke log (development). Jangan dipakai di produksi (tautan reset bocor ke log).
- smtp: kirim lewat server SMTP (STARTTLS/SSL).
- disabled: tidak mengirim apa pun; fitur yang butuh email dinonaktifkan.

Pengiriman dipanggil lewat BackgroundTasks setelah transaksi DB di-commit, sehingga kegagalan SMTP tidak
membatalkan perubahan data dan tidak memperlambat/menandai respons (mencegah enumerasi akun lewat waktu respons).
"""

import logging
import smtplib
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid

from app.core.config import Settings

log = logging.getLogger("usk.mail")

# Saat ENVIRONMENT=test, backend console juga menyimpan email di sini agar isinya dapat diperiksa test.
OUTBOX: list["Mail"] = []


@dataclass(frozen=True)
class Mail:
    to: str
    subject: str
    text: str


def email_enabled(settings: Settings) -> bool:
    return settings.mail_backend != "disabled"


def send(settings: Settings, mail: Mail) -> None:
    """Kirim satu email. Tidak melempar error: kegagalan dicatat di log (dijalankan di tugas latar)."""
    try:
        if settings.mail_backend == "disabled":
            return
        if settings.mail_backend == "console":
            if settings.environment == "test":
                OUTBOX.append(mail)
            log.warning("EMAIL (console, tidak dikirim) ke=%s subjek=%s\n%s", mail.to, mail.subject, mail.text)
            return
        _send_smtp(settings, mail)
    except Exception:  # noqa: BLE001
        log.exception("gagal mengirim email ke %s (%s)", mail.to, mail.subject)


def _send_smtp(settings: Settings, mail: Mail) -> None:
    msg = EmailMessage()
    msg["From"] = settings.mail_from
    msg["To"] = mail.to
    msg["Subject"] = mail.subject
    msg["Message-ID"] = make_msgid(domain=settings.mail_from.rsplit("@", 1)[-1].rstrip(">") or None)
    msg.set_content(mail.text)
    host, port, timeout = settings.smtp_host or "", settings.smtp_port, settings.smtp_timeout_s
    context = ssl.create_default_context()
    if settings.smtp_security == "ssl":
        server: smtplib.SMTP = smtplib.SMTP_SSL(host, port, timeout=timeout, context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=timeout)
    with server:
        if settings.smtp_security == "starttls":
            server.starttls(context=context)
        if settings.smtp_username:
            server.login(settings.smtp_username, settings.smtp_password or "")
        server.send_message(msg)
