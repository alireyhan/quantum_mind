from apps.credits.services import CreditService


def grant_free_minutes(user, minutes: int, reason: str, admin_user):
    """
    Grant free minutes to a user as an admin donation / bonus.
    Uses the existing CreditService so the ledger and balance update atomically.
    """
    credit_service = CreditService()
    admin_label = getattr(admin_user, 'email', 'admin')
    description = f'Admin grant by {admin_label}: {reason}' if reason else f'Admin grant by {admin_label}'
    credit_service.add_credits(user, minutes, 'bonus', description)
