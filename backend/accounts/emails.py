from django.conf import settings
from django.core.mail import send_mail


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

    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
    )
