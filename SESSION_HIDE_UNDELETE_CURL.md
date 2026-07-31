# Session Hide / Unhide / Delete — cURL Examples

Production base URL:

```text
https://api.quantummindapp.com/api/sessions
```

Replace:
- `<ACCESS_TOKEN>` with the user's JWT access token
- `<SESSION_ID>` with the actual session ID

---

## Hide a Session

Hides a session from `GET /api/sessions/` list. The session data is preserved.

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/<SESSION_ID>/hide/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Example:

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/48/hide/ \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

Response:

```json
{
  "ok": true,
  "is_hidden": true
}
```

---

## Unhide a Session

Restores a hidden session so it appears again in the list.

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/<SESSION_ID>/unhide/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Example:

```bash
curl -X POST https://api.quantummindapp.com/api/sessions/48/unhide/ \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

Response:

```json
{
  "ok": true,
  "is_hidden": false
}
```

---

## Delete a Session Permanently

Permanently deletes the session and its audio asset.

```bash
curl -X DELETE https://api.quantummindapp.com/api/sessions/<SESSION_ID>/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

Example:

```bash
curl -X DELETE https://api.quantummindapp.com/api/sessions/48/ \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..."
```

Response:

```json
{
  "ok": true,
  "detail": "Session deleted."
}
```

---

## List Sessions (excluding hidden)

```bash
curl -X GET https://api.quantummindapp.com/api/sessions/ \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```

## List Sessions (including hidden)

```bash
curl -X GET "https://api.quantummindapp.com/api/sessions/?include_hidden=true" \
  -H "Authorization: Bearer <ACCESS_TOKEN>"
```
