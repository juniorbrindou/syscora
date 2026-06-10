import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

SMTP_HOST = os.getenv("SMTP_HOST", "localhost")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
SMTP_FROM = os.getenv("SMTP_FROM") or os.getenv("MAIL_FROM", "noreply@syscora.local")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:4200").rstrip("/")


class EmailSendError(Exception):
    """Échec d'envoi SMTP (configuration absente ou erreur serveur)."""


def _smtp_configured() -> bool:
    return bool(SMTP_USER and SMTP_PASSWORD)


def smtp_configured() -> bool:
    return _smtp_configured()


def send_email(to_email: str, subject: str, body: str) -> None:
    """Envoi générique texte brut. Lève EmailSendError en cas d'échec."""
    if not _smtp_configured():
        raise EmailSendError("SMTP non configuré")

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = SMTP_FROM
    message["To"] = to_email
    message.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, to_email, message.as_string())
        logger.info("Email envoyé à %s — %s", to_email, subject)
    except Exception as exc:
        logger.exception("Erreur envoi email à %s", to_email)
        raise EmailSendError(str(exc)) from exc


def _frontend_link(path: str, token: str) -> str:
    return f"{FRONTEND_URL}{path}?token={token}"


def _send_multipart(to_email: str, subject: str, text: str, html: str) -> None:
    if not _smtp_configured():
        logger.warning(
            "SMTP non configuré — simulation d'envoi à %s | sujet: %s (corps non journalisé)",
            to_email,
            subject,
        )
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = SMTP_FROM
    message["To"] = to_email
    message.attach(MIMEText(text, "plain"))
    message.attach(MIMEText(html, "html"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(SMTP_FROM, to_email, message.as_string())
        logger.info("Email envoyé à %s — %s", to_email, subject)
    except Exception:
        logger.exception("Erreur envoi email à %s", to_email)


def send_welcome_email(to_email: str, full_name: str) -> None:
    """Email de bienvenue sans identifiants — l'utilisateur active son compte via lien."""
    text = f"""Bonjour {full_name},

Votre compte Syscora a été créé.
Ouvrez le lien d'activation reçu par email pour définir votre mot de passe et accéder à la plateforme.

L'équipe Syscora
"""
    html = f"""<html><body>
<p>Bonjour <strong>{full_name}</strong>,</p>
<p>Votre compte Syscora a été créé.</p>
<p>Ouvrez le <strong>lien d'activation</strong> reçu par email pour définir votre mot de passe.</p>
<p>L'équipe Syscora</p>
</body></html>"""
    _send_multipart(to_email, "Bienvenue sur Syscora", text, html)


def send_verification_email(
    to_email: str,
    full_name: str,
    token: str,
) -> None:
    """Email d'activation de compte — aucun secret en clair."""
    verify_url = _frontend_link("/verify-email", token)

    text = f"""Bonjour {full_name},

Activez votre compte Syscora et définissez votre mot de passe en ouvrant ce lien :

{verify_url}

Ce lien est valable 48 heures.

L'équipe Syscora
"""
    html = f"""<html><body>
<p>Bonjour <strong>{full_name}</strong>,</p>
<p>Activez votre compte et choisissez votre mot de passe :</p>
<p><a href="{verify_url}">{verify_url}</a></p>
<p><em>Ce lien est valable 48 heures.</em></p>
<p>L'équipe Syscora</p>
</body></html>"""
    _send_multipart(to_email, "Syscora — Activez votre compte", text, html)


def send_password_reset_email(to_email: str, full_name: str, token: str) -> None:
    """Email de réinitialisation de mot de passe."""
    reset_url = _frontend_link("/reset-password", token)

    text = f"""Bonjour {full_name},

Réinitialisez votre mot de passe Syscora :

{reset_url}

Ce lien est valable 30 minutes. Ignorez cet email si vous n'êtes pas à l'origine de la demande.

L'équipe Syscora
"""
    html = f"""<html><body>
<p>Bonjour <strong>{full_name}</strong>,</p>
<p><a href="{reset_url}">Réinitialiser mon mot de passe</a></p>
<p>Ou copiez ce lien : <a href="{reset_url}">{reset_url}</a></p>
<p><em>Valable 30 minutes.</em></p>
<p>L'équipe Syscora</p>
</body></html>"""
    _send_multipart(to_email, "Syscora — Réinitialisation de mot de passe", text, html)
