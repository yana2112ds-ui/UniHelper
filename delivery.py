"""Доставка обезличенных уведомлений из очереди через настроенный SMTP."""

import os
import smtplib
import ssl
from email.message import EmailMessage

SENT = "delivery_sent"
FAILED = "delivery_failed"
DELIVERY_ACTIONS = {SENT, FAILED}


def notify_staff(event):
    """Возвращает статус попытки, если включена доставка по почте."""
    recipient = os.environ.get("UNIHELPER_SMTP_TO", "").strip()
    if not recipient:
        return None

    try:
        host = os.environ["UNIHELPER_SMTP_HOST"].strip()
        sender = os.environ["UNIHELPER_SMTP_FROM"].strip()
        port = int(os.environ.get("UNIHELPER_SMTP_PORT", "587"))
        username = os.environ.get("UNIHELPER_SMTP_USER", "").strip()
        password = os.environ.get("UNIHELPER_SMTP_PASSWORD", "")
        if not host or not sender or bool(username) != bool(password):
            return FAILED

        message = EmailMessage()
        message["From"] = sender
        message["To"] = recipient
        message["Subject"] = f"UniHelper — обращение №{event['id']}"
        message.set_content(
            f"Номер: {event['id']}\nКатегория: {event['category']}\n"
            f"Время: {event['timestamp']}\nОткройте локальную очередь UniHelper для просмотра."
        )
        with smtplib.SMTP(host, port, timeout=5) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if username:
                smtp.login(username, password)
            smtp.send_message(message, from_addr=sender, to_addrs=[recipient])
        return SENT
    except (OSError, KeyError, ValueError):
        return FAILED
