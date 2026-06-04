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
