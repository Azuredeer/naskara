"""Pengiriman email transaksional (reset password, dsb.).

Backend dipilih lewat MAIL_BACKEND:
- console: isi email ditulis ke log (development). Jangan dipakai di produksi (tautan reset bocor ke log).
- file: tiap email ditulis sebagai berkas .eml di MAIL_FILE_DIR (development, e2e).
- smtp: kirim lewat server SMTP (STARTTLS/SSL).
- disabled: tidak mengirim apa pun; fitur yang butuh email dinonaktifkan.

Pengiriman dipanggil lewat BackgroundTasks setelah transaksi DB di-commit, sehingga kegagalan SMTP tidak
membatalkan perubahan data dan tidak memperlambat/menandai respons (mencegah enumerasi akun lewat waktu respons).
"""

import logging
import smtplib
import ssl
import time
import uuid
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import make_msgid
from pathlib import Path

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
        if settings.mail_backend == "file":
            _write_file(settings, mail)
            return
        _send_smtp(settings, mail)
    except Exception:  # noqa: BLE001
        log.exception("gagal mengirim email ke %s (%s)", mail.to, mail.subject)


def _message(settings: Settings, mail: Mail) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = settings.mail_from
    msg["To"] = mail.to
    msg["Subject"] = mail.subject
    msg["Message-ID"] = make_msgid(domain=settings.mail_from.rsplit("@", 1)[-1].rstrip(">") or None)
    msg.set_content(mail.text)
    return msg


def _write_file(settings: Settings, mail: Mail) -> None:
    folder = Path(settings.mail_file_dir)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.eml").write_bytes(bytes(_message(settings, mail)))


def _send_smtp(settings: Settings, mail: Mail) -> None:
    msg = _message(settings, mail)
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
