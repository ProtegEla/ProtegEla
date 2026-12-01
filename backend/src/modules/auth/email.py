import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from src.core.config import settings


def _send_password_reset_email(recipient: str, token: str) -> None:
    if not all((settings.SMTP_HOST, settings.SMTP_FROM_EMAIL)):
        raise RuntimeError("Configuração SMTP incompleta (SMTP_HOST ou SMTP_FROM_EMAIL ausente).")

    message = EmailMessage()
    message["Subject"] = "Redefinição de senha | ProtegEla"
    message["From"] = settings.SMTP_FROM_EMAIL
    message["To"] = recipient
    message.set_content(
        "Você solicitou a redefinição da sua senha no ProtegEla.\n\n"
        f"Use o código abaixo no aplicativo para criar uma nova senha:\n\n"
        f"    {token}\n\n"
        "O código expira em 15 minutos e pode ser usado uma vez.\n"
        "Se você não solicitou a redefinição, ignore este e-mail.\n"
    )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=10) as smtp:
        if settings.SMTP_STARTTLS:
            smtp.starttls(context=ssl.create_default_context())
        if settings.SMTP_USERNAME:
            smtp.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
        smtp.send_message(message)


async def send_password_reset_email(recipient: str, token: str) -> None:
    await asyncio.to_thread(_send_password_reset_email, recipient, token)
