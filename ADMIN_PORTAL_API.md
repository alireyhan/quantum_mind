# Admin Portal API Guide

This backend-only admin portal exposes every piece of client information, donation/free-minute grants, and analytics. The frontend team consumes these endpoints.

> **Auth requirement:** All `/api/admin/*` endpoints require a valid JWT `Bearer` token for a user with `is_staff=True` (Django admin user).

---

## 1. Authentication

### 1.1 Login and get tokens

```bash
curl -X POST http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "admin@example.com",
    "password": "your-admin-password"
  }'
```

Response:

```json
{
  "access": "<jwt-access-token>",
  "refresh": "<jwt-refresh-token>"
}
```

Use `access` in every admin request:

```bash
export TOKEN="<jwt-access-token>"
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/admin/users/
```

### 1.2 Refresh token

```bash
curl -X POST http://localhost:8000/api/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{"refresh": "<jwt-refresh-token>"}'
```

### 1.3 Create an admin user (one-time setup)

```bash
python manage.py createsuperuser --email admin@example.com
```

Or from shell:

```bash
python manage.py shell -c "
from apps.users.models import User
u = User.objects.create_user('admin@example.com', 'StrongPassword123', is_staff=True, is_superuser=True)
print(u.id)
"
```

---

## 2. Response format

Lists are paginated with DRF defaults (`page_size=20`):

```json
{
  "count": 150,
  "next": "http://localhost:8000/api/admin/users/?page=2",
  "previous": null,
  "results": [...]
}
```

Errors are normalised by the existing exception handler:

```json
{
  "error": true,
  "status_code": 403,
  "detail": "You do not have permission to perform this action."
}
```

---

## 3. Clients (users)

There is no separate `Client` model — users are the clients.

### 3.1 List all users

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/users/?search=john&is_active=true&is_premium=false&ordering=-date_joined"
```

Query params:

- `search` — searches `email`, `first_name`, `last_name`.
- `is_active` — `true` / `false`.
- `is_premium` — `true` / `false`.
- `ordering` — `date_joined`, `-date_joined`, `last_login`, `-last_login`, `email`, `purchased_credits`.

### 3.2 Get full client profile

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/
```

Returns the user plus nested sessions, intakes, credit ledger, mood entries, feedback, therapeutic profile, program enrollments, and Apple IAP transactions.

### 3.3 Activate a user

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/users/42/activate/
```

### 3.4 Deactivate a user

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/users/42/deactivate/
```

---

## 4. Grant free minutes (donation)

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/users/42/grant-credits/ \
  -d '{
    "minutes": 30,
    "reason": "Support ticket refund - free minutes donation"
  }'
```

Response:

```json
{
  "ok": true,
  "minutes_granted": 30,
  "user_id": 42,
  "email": "user@example.com"
}
```

This creates a `CreditTransaction` of type `bonus` and adds the minutes to the user's `purchased_credits` atomically.

---

## 5. Per-client drill-down endpoints

All return the full records owned by the user.

### 5.1 Sessions

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/sessions/
```

### 5.2 Intake responses

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/intakes/
```

### 5.3 Credit ledger

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/credits/
```

### 5.4 Mood entries

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/mood/
```

### 5.5 Session feedback

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/feedback/
```

### 5.6 Therapeutic profile

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/profile/
```

### 5.7 Program enrollments

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/programs/
```

### 5.8 Apple IAP transactions

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/users/42/apple-iap/
```

---

## 6. Session management

### 6.1 List all sessions

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/sessions/?status=completed&problem_category=anxiety&is_hidden=false&user_email=john@example.com"
```

Query params: `status`, `problem_category`, `is_hidden`, `user_email`, `search`, `ordering`.

### 6.2 Get session details

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/sessions/123/
```

### 6.3 Hide a session

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/sessions/123/hide/
```

### 6.4 Unhide a session

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/sessions/123/unhide/
```

### 6.5 Refund session credits

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/sessions/123/refund/ \
  -d '{"reason": "Audio generation failed - admin refund"}'
```

Fails if the session was already refunded or has no credits used.

---

## 7. Global credit & IAP management

### 7.1 All credit transactions

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/credits/transactions/?transaction_type=bonus&user_email=jane@example.com"
```

Query params: `transaction_type` (`purchase`, `bonus`, `refund`, `free_allocation`, `session_use`), `user_email`, `search`, `ordering`.

### 7.2 List credit packages

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/credits/packages/
```

### 7.3 Create a credit package

```bash
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/credits/packages/create/ \
  -d '{
    "name": "Gold Pack",
    "minutes": 120,
    "price_cents": 1999,
    "apple_product_id": "com.quantummind.credits.gold",
    "sort_order": 3
  }'
```

### 7.4 Update a credit package

```bash
curl -X PATCH -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  http://localhost:8000/api/admin/credits/packages/1/ \
  -d '{"price_cents": 1799, "is_active": true}'
```

### 7.5 List Apple IAP transactions

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/apple-iap/?user_email=jane@example.com"
```

---

## 8. Intakes, mood, and feedback

### 8.1 All intake responses

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/intakes/?user_email=jane@example.com"
```

### 8.2 All mood entries

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/mood/?user_email=jane@example.com"
```

### 8.3 All session feedback

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/feedback/?user_email=jane@example.com"
```

---

## 9. Programs

### 9.1 All program enrollments

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/programs/enrollments/?status=active&user_email=jane@example.com"
```

Query params: `status` (`active`, `completed`, `paused`), `user_email`, `search`, `ordering`.

---

## 10. Therapeutic profiles

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/api/admin/profiles/?user_email=jane@example.com"
```

---

## 11. Analytics dashboard

```bash
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8000/api/admin/analytics/
```

Returns a single snapshot of the business:

```json
{
  "generated_at": "2026-07-31T19:40:00Z",
  "users": {
    "total": 150,
    "active": 142,
    "premium": 12,
    "new_today": 3,
    "new_this_week": 14,
    "new_this_month": 45
  },
  "sessions": {
    "total": 820,
    "today": 12,
    "this_week": 78,
    "this_month": 210,
    "completed": 760,
    "failed": 30,
    "pending": 10,
    "generating": 20,
    "minutes_consumed": 24500,
    "top_problem_categories": [
      {"problem_category": "anxiety", "count": 310},
      {"problem_category": "sleep", "count": 180}
    ]
  },
  "credits": {
    "total_purchased_minutes": 15000,
    "total_bonus_minutes": 4200,
    "total_refunded_minutes": 800,
    "total_used_minutes": 24500,
    "packages": [...]
  },
  "programs": {
    "total_enrollments": 95,
    "enrollment_statuses": [
      {"status": "active", "count": 70},
      {"status": "completed", "count": 20},
      {"status": "paused", "count": 5}
    ]
  },
  "mood": {
    "total_entries": 620,
    "average_mood_before": 4.5,
    "average_mood_after": 7.2
  }
}
```

---

## 12. Frontend integration checklist

1. Store the `access` token after admin login.
2. Send `Authorization: Bearer <access>` on every admin request.
3. Handle `403` / `401` by redirecting to the admin login screen.
4. Use the paginated `next`/`previous` URLs for infinite scroll or table pagination.
5. Build the dashboard around `/api/admin/analytics/` and the user list at `/api/admin/users/`.
6. Use `/api/admin/users/<id>/` for a single client's full record.
7. Use `/api/admin/users/<id>/grant-credits/` for the "donate free minutes" action.

---

## 13. Notes

- No existing models or endpoints were changed; only `apps.admin_portal` was added and wired into `INSTALLED_APPS` and `config/urls.py`.
- All credit mutations go through the existing `CreditService`, so the ledger remains immutable and consistent.
- Session hide/unhide/refund actions reuse the same model logic as the user-facing app, but allow admins to act on any user's session.
