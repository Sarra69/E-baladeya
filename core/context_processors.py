from .i18n import get_language, get_translations
from .models import Notification, Profile


def platform_context(request):
    lang = get_language(request)
    translations = get_translations(lang)

    user = getattr(request, "user", None)
    is_authenticated = bool(user and user.is_authenticated)
    profile = getattr(user, "profile", None) if is_authenticated else None

    is_employee_user = False
    is_admin_user = False
    unread_notifications_count = 0

    if is_authenticated:
        if user.is_superuser:
            is_employee_user = True
            is_admin_user = True
        elif profile is not None:
            is_employee_user = profile.role in (
                Profile.Role.EMPLOYEE,
                Profile.Role.ADMINISTRATOR,
            )
            is_admin_user = profile.role == Profile.Role.ADMINISTRATOR

        unread_notifications_count = Notification.objects.filter(
            recipient=user,
            is_read=False,
        ).count()

    return {
        "current_lang": lang,
        "is_rtl": lang == "ar",
        "t": translations,
        "is_employee_user": is_employee_user,
        "is_admin_user": is_admin_user,
        "unread_notifications_count": unread_notifications_count,
    }
