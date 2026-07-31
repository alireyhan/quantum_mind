# API cURL Examples

Replace `<ACCESS_TOKEN>` with a valid JWT access token.

Base URL for production:

```text
https://api.quantummindapp.com/api
```

For local development:

```text
http://localhost:8000/api
```

---

## 1. Authentication

### Register

```bash
curl -X POST https://api.quantummindapp.com/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

### Login

```bash
curl -X POST https://api.quantummindapp.com/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123"
  }'
```

Response:

```json
{
  "access": "eyJhbGciOiJIUzI1NiIs...",
  "refresh": "eyJhbGciOiJIUzI1NiIs..."
}
```

### Refresh Token

```bash
curl -X POST https://api.quantummindapp.com/api/auth/refresh/ \
  -H "Content-Type: application/json" \
  -d '{
    "refresh": "eyJhbGciOiJIUzI1NiIs..."
  }'
```

### User Profile

```bash
curl -X GET https://api.quantummindapp.com/api/users/profile/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## 2. Intake

### Create Intake

```bash
curl -X POST https://api.quantummindapp.com/api/intake/create/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "main_issue": "I have trouble falling asleep due to work anxiety.",
    "session_duration_minutes": 20,
    "mood_before": 4,
    "has_inner_conflict": true,
    "problem_category": "insomnia_anxiety"
  }'
```

### List Intakes

```bash
curl -X GET https://api.quantummindapp.com/api/intake/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Get Intake Detail

```bash
curl -X GET https://api.quantummindapp.com/api/intake/1/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## 3. Sessions

### Create Session

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/create/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "intake_id": 1,
    "duration_minutes": 20,
    "language": "en"
  }'
```

### List Sessions

```bash
curl -X GET https://api.quantummindapp.com/api/sessions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### List Completed Sessions Only

```bash
curl -X GET "https://api.quantummindapp.com/api/sessions/?status=completed" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### List Including Hidden Sessions

```bash
curl -X GET "https://api.quantummindapp.com/api/sessions/?include_hidden=true" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Get Session Details

```bash
curl -X GET https://api.quantummindapp.com/api/sessions/48/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Hide a Session

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/48/hide/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Unhide a Session

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/48/unhide/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Delete a Session Permanently

```bash
curl -X DELETE https://api.quantummindapp.com/api/sessions/48/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## 4. Credits

### Get Credit Balance

```bash
curl -X GET https://api.quantummindapp.com/api/credits/balance/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### List Credit Transactions

```bash
curl -X GET https://api.quantummindapp.com/api/credits/transactions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### List Credit Packages

```bash
curl -X GET https://api.quantummindapp.com/api/credits/packages/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Verify Stripe Payment (Android / Web)

```bash
curl -X POST https://api.quantummindapp.com/api/credits/verify-payment/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "stripe_session_id": "cs_test_a1b2c3d4...",
    "package_id": 1
  }'
```

### Verify Apple In-App Purchase (iOS)

```bash
curl -X POST https://api.quantummindapp.com/api/credits/verify-apple-purchase/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "receipt_data": "MIIT8gYJKoZIhvcNAQc...",
    "package_id": 1
  }'
```

---

## 5. Feedback

### Create Mood Entry (Before Session)

```bash
curl -X POST https://api.quantummindapp.com/api/feedback/mood/create/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "session_id": 48,
    "mood_before": 4,
    "notes": "Feeling anxious before the meeting."
  }'
```

### Update Mood After Session

```bash
curl -X PATCH https://api.quantummindapp.com/api/feedback/mood/3/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "mood_after": 8
  }'
```

### Submit Session Feedback

```bash
curl -X POST https://api.quantummindapp.com/api/feedback/session/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "session_id": 48,
    "effectiveness_rating": 5,
    "techniques_resonated": ["Timeline Therapy", "Visual Anchoring"],
    "techniques_to_adjust": ["Pacing"],
    "general_notes": "The beach visual anchor helped a lot."
  }'
```

### Get Therapeutic Profile

```bash
curl -X GET https://api.quantummindapp.com/api/feedback/profile/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

---

## 6. Programs

### List Programs

```bash
curl -X GET https://api.quantummindapp.com/api/programs/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Get Program Details

```bash
curl -X GET https://api.quantummindapp.com/api/programs/1/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Enroll in Program

```bash
curl -X POST https://api.quantummindapp.com/api/programs/enroll/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <ACCESS_TOKEN>" \
  -d '{
    "program_id": 1
  }'
```

### List My Enrollments

```bash
curl -X GET https://api.quantummindapp.com/api/programs/my-enrollments/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

### Mark Program Day Complete

```bash
curl -X POST https://api.quantummindapp.com/api/programs/enrollments/1/advance/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```
