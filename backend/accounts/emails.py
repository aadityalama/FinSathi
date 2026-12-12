import email.policy

from django.conf import settings
from django.core.mail import EmailMessage

# RFC 5322 allows lines of up to 998 characters in an email body.
MAX_EMAIL_LINE_LENGTH = 998


class ReadableTextEmail(EmailMessage):
    """A plain-text email whose links stay readable in the raw message.

    Python's email library switches the body to "quoted-printable" encoding
    whenever a line is longer than 78 characters. Reset links are always
    longer than that, so the link was printed (and stored) as
    ``uid=3D...&token=3D...`` with the token wrapped onto a second line, which
    breaks it when copied from the console email backend.

    Here the body is sent as plain 8-bit text instead, which is what Django
    did before 6.0 and is valid as long as no line exceeds 998 characters.
    If a line is ever longer, we keep Python's default encoding.
    """

    def message(self, *, policy=email.policy.default):
        msg = super().message(policy=policy)
        lines = self.body.splitlines() or [""]
        if max(len(line.encode("utf-8")) for line in lines) <= MAX_EMAIL_LINE_LENGTH:
            msg.set_content(self.body, subtype="plain", charset="utf-8", cte="8bit")
        return msg


def send_password_reset_email(user, uid, token):
    """Email a reset link. Locally, Django prints it in the terminal."""
    base_url = settings.FRONTEND_URL.rstrip("/")
    reset_url = f"{base_url}/reset-password?uid={uid}&token={token}"
    minutes = settings.PASSWORD_RESET_TIMEOUT // 60

    subject = "Reset your FinSathi password"
    message = (
        f"Hello {user.first_name or user.email},\n\n"
        "Someone requested a password reset for your FinSathi account.\n"
        f"Open this link to choose a new password:\n\n{reset_url}\n\n"
        f"The link expires in {minutes} minutes and can be used only once.\n"
        "If you did not request this, you can safely ignore this email.\n"
    )

    ReadableTextEmail(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[user.email],
    ).send()
