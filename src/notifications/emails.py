from email.message import EmailMessage
from pathlib import Path

import aiosmtplib
from jinja2 import Environment, FileSystemLoader, select_autoescape

from config.settings import settings
from notifications.interface import EmailSenderInterface

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
JINJA_ENVIRONMENT = Environment(
    loader=FileSystemLoader(TEMPLATE_DIR), autoescape=select_autoescape(["html", "xml"])
)


class EmailSender(EmailSenderInterface):
    def __init__(self) -> None:
        self.host = settings.MAILPIT_HOST
        self.port = settings.MAILPIT_PORT
        self.start_tls = settings.MAILPIT_START_TLS
        self.username = settings.MAILPIT_USERNAME or None
        self.password = settings.MAILPIT_PASSWORD or None
        self.from_email = settings.MAILPIT_FROM_EMAIL

    async def _send_message(self, msg: EmailMessage) -> None:
        await aiosmtplib.send(
            msg,
            hostname=self.host,
            port=self.port,
            username=self.username,
            password=self.password,
            start_tls=self.start_tls,
        )

    async def _send_email(
        self, subject: str, to_email: str, plain_text: str, html_content: str
    ) -> None:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self.from_email
        message["To"] = to_email

        message.set_content(plain_text)

        message.add_alternative(html_content, subtype="html")

        await self._send_message(message)

    async def send_activation_email_request(
        self, to_email: str, activation_link: str
    ) -> None:
        template = JINJA_ENVIRONMENT.get_template("activation_request.html")
        html_template = template.render(email=to_email, activation_link=activation_link)

        await self._send_email(
            subject="Activation link",
            to_email=to_email,
            plain_text=(
                "Online Cinema\n"
                "Confirm your email address\n\n"
                f"Hello {to_email},\n\n"
                "Thank you for registering! "
                "Please open the link below to activate your account "
                "and start watching:\n"
                f"{activation_link}\n\n"
                "If you didn't create an account, you can safely ignore this email.\n\n"
                "© 2026 Online Cinema. All rights reserved."
            ),
            html_content=html_template,
        )

    async def send_activation_email_completed(
        self, to_email: str, login_link: str
    ) -> None:
        template = JINJA_ENVIRONMENT.get_template("activation_complete.html")
        html_template = template.render(email=to_email, login_link=login_link)

        await self._send_email(
            subject="Activation completed",
            to_email=to_email,
            plain_text=(
                "Online Cinema\n"
                "Your account is now active!\n\n"
                f"Hello {to_email},\n\n"
                "Your email address has been successfully verified. "
                "You can now sign in and enjoy full access "
                "to our movie library.\n\n"
                f"Go to Login: {login_link}\n\n"
                "Welcome aboard and enjoy your movies!\n\n"
                "© 2026 Online Cinema. All rights reserved."
            ),
            html_content=html_template,
        )

    async def send_password_reset_request(self, to_email: str, reset_link: str) -> None:
        template = JINJA_ENVIRONMENT.get_template("password_reset_request.html")
        html_template = template.render(email=to_email, reset_link=reset_link)

        await self._send_email(
            subject="Reset password link",
            to_email=to_email,
            plain_text=(
                "Online Cinema\n"
                "Password reset request\n\n"
                f"Hello {to_email},\n\n"
                "We received a request to reset the password for your account. "
                "Open the link below "
                "to choose a new password:\n"
                f"{reset_link}\n\n"
                "If you did not request a password reset, "
                "no action is required—your password remains "
                "unchanged.\n\n"
                "© 2026 Online Cinema. All rights reserved."
            ),
            html_content=html_template,
        )

    async def send_password_reset_completed(
        self, to_email: str, login_link: str
    ) -> None:
        template = JINJA_ENVIRONMENT.get_template("password_reset_complete.html")
        html_template = template.render(email=to_email, login_link=login_link)

        await self._send_email(
            subject="Reset password completed",
            to_email=to_email,
            plain_text=(
                "Online Cinema\n"
                "Password updated\n\n"
                f"Hello {to_email},\n\n"
                "This is a confirmation that the password "
                "for your account has been successfully changed. "
                "You can now sign in with your new password.\n\n"
                f"Sign In: {login_link}\n\n"
                "If you did not make this change, "
                "please contact our support team immediately.\n\n"
                "© 2026 Online Cinema. All rights reserved."
            ),
            html_content=html_template,
        )


email_sender = EmailSender()
