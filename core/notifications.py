import logging

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Notification

logger = logging.getLogger(__name__)


def _absolute_url(path_or_url):
    if not path_or_url:
        return ""
    if path_or_url.startswith(("http://", "https://")):
        return path_or_url
    base = (getattr(settings, "PUBLIC_BASE_URL", "") or "http://127.0.0.1:8000").rstrip("/")
    return f"{base}/{path_or_url.lstrip('/')}"


def send_templated_email(recipient_email, subject, template_base, context):
    """
    Send a plain-text + HTML email without attaching sensitive citizen files.
    Logs failures explicitly instead of crashing user requests.
    """
    if not recipient_email:
        return False

    merged_context = {
        "site_name": "E-Baladiya",
        **context,
    }
    text_body = render_to_string(f"emails/{template_base}.txt", merged_context)
    html_body = render_to_string(f"emails/{template_base}.html", merged_context)

    message = EmailMultiAlternatives(
        subject=f"[E-Baladiya] {subject}",
        body=text_body,
        from_email=getattr(
            settings,
            "DEFAULT_FROM_EMAIL",
            "E-Baladiya <no-reply@example.com>",
        ),
        to=[recipient_email],
    )
    message.attach_alternative(html_body, "text/html")

    try:
        sent_count = message.send(fail_silently=False)
        return sent_count > 0
    except Exception:
        logger.exception(
            "Failed to send notification email.",
            extra={
                "template_base": template_base,
                "recipient_domain": recipient_email.split("@")[-1],
            },
        )
        return False


def notify_citizen(
    recipient,
    notification_type,
    title,
    body,
    application=None,
    send_email=True,
    action_url="",
    extra_context=None,
):
    """
    Create an in-platform Notification and optionally send an email update.
    Returns (notification, email_sent).
    """
    notification = Notification.objects.create(
        recipient=recipient,
        application=application,
        notification_type=notification_type,
        title=title[:200],
        body=body,
    )

    email_sent = False
    if send_email and getattr(recipient, "email", ""):
        context = {
            "recipient": recipient,
            "application": application,
            "title": title,
            "body": body,
            "action_url": _absolute_url(action_url),
            "notification_type": notification_type,
            **(extra_context or {}),
        }
        email_sent = send_templated_email(
            recipient_email=recipient.email,
            subject=title,
            template_base="status_notification",
            context=context,
        )

    return notification, email_sent


def send_welcome_email(user):
    """Send a welcome email when a new citizen registers."""
    if not getattr(user, "email", ""):
        return False
    return send_templated_email(
        recipient_email=user.email,
        subject="Welcome to E-Baladiya",
        template_base="welcome",
        context={
            "recipient": user,
            "login_url": _absolute_url("/login/"),
            "services_url": _absolute_url("/services/"),
        },
    )


def mark_notification_read(user, notification_id):
    """Mark a single notification belonging to `user` as read."""
    updated = Notification.objects.filter(
        pk=notification_id,
        recipient=user,
        is_read=False,
    ).update(is_read=True, read_at=timezone.now())
    return updated > 0


def mark_all_notifications_read(user):
    """Mark all unread notifications belonging to `user` as read."""
    return Notification.objects.filter(
        recipient=user,
        is_read=False,
    ).update(is_read=True, read_at=timezone.now())
