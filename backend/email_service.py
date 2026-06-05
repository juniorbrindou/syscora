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


def _smtp_configured() -> bool:
    return bool(SMTP_USER and SMTP_PASSWORD)


def _frontend_link(path: str, token: str) -> str:
    return f"{FRONTEND_URL}{path}?token={token}"


def _send_multipart(to_email: str, subject: str, text: str, html: str) -> None:
    if not _smtp_configured():
        # Ne jamais journaliser le corps : tokens, mots de passe temporaires, etc.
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


def send_welcome_email(to_email: str, full_name: str, password: str) -> None:
    """Email de bienvenue avec identifiants (création manuelle admin)."""
    text = f"""Bonjour {full_name},

Votre compte Syscora a été créé avec succès.
Voici vos identifiants pour vous connecter :

Email : {to_email}
Mot de passe : {password}

Nous vous recommandons de modifier ce mot de passe dès votre première connexion.

L'équipe Syscora
"""
    html = f"""<html><body>
<p>Bonjour <strong>{full_name}</strong>,</p>
<p>Votre compte Syscora a été créé avec succès.</p>
<ul>
  <li><strong>Email :</strong> {to_email}</li>
  <li><strong>Mot de passe :</strong> {password}</li>
</ul>
<p><em>Modifiez ce mot de passe dès votre première connexion.</em></p>
<p>L'équipe Syscora</p>
</body></html>"""
    _send_multipart(to_email, "Bienvenue sur Syscora - Vos accès", text, html)


def send_verification_email(
    to_email: str,
    full_name: str,
    token: str,
    temp_password: str | None = None,
) -> None:
    """Email d'activation de compte."""
    verify_url = _frontend_link("/verify-email", token)

    credentials_text = ""
    credentials_html = ""
    if temp_password:
        credentials_text = f"\nEmail : {to_email}\nMot de passe temporaire : {temp_password}\n"
        credentials_html = f"""<p>Vos identifiants :</p>
<ul>
  <li><strong>Email :</strong> {to_email}</li>
  <li><strong>Mot de passe temporaire :</strong> {temp_password}</li>
</ul>"""

    text = f"""Bonjour {full_name},

Activez votre compte Syscora en ouvrant ce lien :

{verify_url}

Ce lien est valable 48 heures.
{credentials_text}
L'équipe Syscora
"""
    html = f"""<html><body>
<p>Bonjour <strong>{full_name}</strong>,</p>
<p>Activez votre compte :</p>
<p><a href="{verify_url}">{verify_url}</a></p>
<p><em>Ce lien est valable 48 heures.</em></p>
{credentials_html}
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
