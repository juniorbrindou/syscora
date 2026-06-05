import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Charge explicitement si on n'a pas déjà loadé (par sécurité)
from dotenv import load_dotenv
load_dotenv()

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.mailtrap.io")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
MAIL_FROM = os.getenv("MAIL_FROM", "noreply@syscora.local")

def send_welcome_email(to_email: str, full_name: str, password: str):
    """
    Fonction synchrone d'envoi d'email à exécuter en BackgroundTask
    pour ne pas bloquer la réponse de l'API.
    """
    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"⚠️ Simulation d'envoi d'email (identifiants SMTP manquants) -> À: {to_email}")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "Bienvenue sur Syscora - Vos accès"
    message["From"] = MAIL_FROM
    message["To"] = to_email

    text = f"""
    Bonjour {full_name},

    Votre compte Syscora a été créé avec succès.
    Voici vos identifiants pour vous connecter :
    
    Email : {to_email}
    Mot de passe : {password}
    
    Nous vous recommandons de modifier ce mot de passe dès votre première connexion.
    
    L'équipe Syscora
    """

    html = f"""
    <html>
      <body>
        <p>Bonjour <strong>{full_name}</strong>,</p>
        <p>Votre compte Syscora a été créé avec succès.</p>
        <p>Voici vos identifiants pour vous connecter :</p>
        <ul>
            <li><strong>Email :</strong> {to_email}</li>
            <li><strong>Mot de passe :</strong> {password}</li>
        </ul>
        <p><em>Nous vous recommandons de modifier ce mot de passe dès votre première connexion.</em></p>
        <p>L'équipe Syscora</p>
      </body>
    </html>
    """

    part1 = MIMEText(text, "plain")
    part2 = MIMEText(html, "html")

    message.attach(part1)
    message.attach(part2)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(MAIL_FROM, to_email, message.as_string())
            print(f"📧 Email de bienvenue envoyé à {to_email}")
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de l'email à {to_email}: {e}")


def send_verification_email(to_email: str, full_name: str, token: str, temp_password: str = None):
    """
    Envoie un email de vérification d'adresse email.
    Inclut optionnellement le mot de passe temporaire si fourni (premier accès).
    """
    verify_url = f"https://syscora.brindoujunior.com/verify-email?token={token}"

    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"⚠️ Simulation d'envoi d'email de vérification -> À: {to_email}")
        print(f"🔗 Lien : {verify_url}")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "Syscora — Activez votre compte"
    message["From"] = MAIL_FROM
    message["To"] = to_email

    credentials_block_text = f"\n    Email      : {to_email}\n    Mot de passe : {temp_password}\n" if temp_password else ""
    credentials_block_html = f"""
        <p>Vos identifiants de connexion :</p>
        <ul>
            <li><strong>Email :</strong> {to_email}</li>
            <li><strong>Mot de passe temporaire :</strong> {temp_password}</li>
        </ul>
        <p><em>Modifiez ce mot de passe dès votre première connexion.</em></p>
    """ if temp_password else ""

    text = f"""
    Bonjour {full_name},

    Votre compte Syscora a été créé. Veuillez cliquer sur le lien ci-dessous pour activer votre compte :

    {verify_url}

    Ce lien est valable pendant 48 heures.
    {credentials_block_text}
    L'équipe Syscora
    """

    html = f"""
    <html>
      <body>
        <p>Bonjour <strong>{full_name}</strong>,</p>
        <p>Votre compte Syscora a été créé. Veuillez activer votre compte en cliquant sur le bouton ci-dessous :</p>
        <p style="margin: 20px 0;">
          <a href="{verify_url}" style="background-color: #4F46E5; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Activer mon compte</a>
        </p>
        <p>Ou copiez ce lien dans votre navigateur :</p>
        <p><a href="{verify_url}">{verify_url}</a></p>
        <p><em>Ce lien est valable pendant 48 heures.</em></p>
        {credentials_block_html}
        <p>L'équipe Syscora</p>
      </body>
    </html>
    """

    part1 = MIMEText(text, "plain")
    part2 = MIMEText(html, "html")
    message.attach(part1)
    message.attach(part2)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(MAIL_FROM, to_email, message.as_string())
            print(f"📧 Email de vérification envoyé à {to_email}")
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de l'email de vérification à {to_email}: {e}")


def send_password_reset_email(to_email: str, full_name: str, token: str):
    """
    Fonction synchrone d'envoi de lien de réinitialisation de mot de passe.
    """
    reset_url = f"https://syscora.brindoujunior.com/reset-password?token={token}"

    if not SMTP_USER or not SMTP_PASSWORD:
        print(f"⚠️ Simulation d'envoi d'email de réinitialisation -> À: {to_email}")
        print(f"🔗 Lien : {reset_url}")
        return

    message = MIMEMultipart("alternative")
    message["Subject"] = "Syscora - Reinitialisation de votre mot de passe"
    message["From"] = MAIL_FROM
    message["To"] = to_email

    text = f"""
    Bonjour {full_name},

    Vous avez demandé la réinitialisation de votre mot de passe Syscora.
    Veuillez cliquer sur le lien ci-dessous pour choisir un nouveau mot de passe :

    {reset_url}

    Ce lien est valable pendant 30 minutes. Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet e-mail.

    L'équipe Syscora
    """

    html = f"""
    <html>
      <body>
        <p>Bonjour <strong>{full_name}</strong>,</p>
        <p>Vous avez demandé la réinitialisation de votre mot de passe Syscora.</p>
        <p>Veuillez cliquer sur le bouton ou le lien ci-dessous pour choisir un nouveau mot de passe :</p>
        <p style="margin: 20px 0;">
          <a href="{reset_url}" style="background-color: #4F46E5; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; font-weight: bold; display: inline-block;">Réinitialiser mon mot de passe</a>
        </p>
        <p>Ou copiez/collez le lien suivant dans votre navigateur :</p>
        <p><a href="{reset_url}">{reset_url}</a></p>
        <p><em>Ce lien est valable pendant 30 minutes. Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet e-mail.</em></p>
        <br>
        <p>L'équipe Syscora</p>
      </body>
    </html>
    """

    part1 = MIMEText(text, "plain")
    part2 = MIMEText(html, "html")

    message.attach(part1)
    message.attach(part2)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USER, SMTP_PASSWORD)
            server.sendmail(MAIL_FROM, to_email, message.as_string())
            print(f"📧 Email de réinitialisation envoyé à {to_email}")
    except Exception as e:
        print(f"❌ Erreur lors de l'envoi de l'email de réinitialisation à {to_email}: {e}")

