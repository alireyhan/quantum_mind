# Mobile Payment Integration Guide

This guide explains how to integrate payments into the Quantum Mind mobile apps.

- **Android** → Stripe
- **iOS** → Apple In-App Purchase (IAP)

Both platforms use the same Django backend but different verification endpoints.

---

## Quick Overview

```
┌─────────────┐      GET /api/credits/packages/      ┌─────────────────┐
│ Mobile App  │ ───────────────────────────────────▶ │  Django Backend │
│             │                                      │                 │
│             │  Android: create Stripe PaymentIntent│                 │
│             │      or Checkout Session             │                 │
│             │                                      │                 │
│             │  iOS: buy via StoreKit               │                 │
│             │                                      │                 │
│             │  POST /api/credits/verify-payment/   │                 │
│             │  POST /api/credits/verify-apple-purchase/              │
│             │ ───────────────────────────────────▶ │                 │
│             │                                      │  Verifies with  │
│             │  Response: { minutes_added: 30 }     │  Stripe / Apple │
│             │ ◀─────────────────────────────────── │                 │
└─────────────┘                                      └─────────────────┘
```

---

## Current Credit Packages

Configured in Django Admin at `/admin/credits/creditpackage/`:

| Plan | Minutes | Price | Apple Product ID (example) |
|------|---------|-------|----------------------------|
| Silver | 30 | $9.99 | `com.quantummind.credits.silver` |
| Gold | 70 | $19.99 | `com.quantummind.credits.gold` |
| Platinum | 130 | $34.99 | `com.quantummind.credits.platinum` |

> **Note:** Apple product IDs must be set in Django Admin for iOS purchases to work.

---

## 1. Get Available Packages

Call this on both platforms before showing the purchase screen.

### Request

```http
GET /api/credits/packages/
Authorization: Bearer <ACCESS_TOKEN>
```

### Response

```json
[
  {
    "id": 1,
    "name": "Silver",
    "minutes": 30,
    "price_cents": 999,
    "price_dollars": 9.99,
    "apple_product_id": "com.quantummind.credits.silver",
    "sort_order": 1
  },
  {
    "id": 2,
    "name": "Gold",
    "minutes": 70,
    "price_cents": 1999,
    "price_dollars": 19.99,
    "apple_product_id": "com.quantummind.credits.gold",
    "sort_order": 2
  },
  {
    "id": 3,
    "name": "Platinum",
    "minutes": 130,
    "price_cents": 3499,
    "price_dollars": 34.99,
    "apple_product_id": "com.quantummind.credits.platinum",
    "sort_order": 3
  }
]
```

Use `price_dollars` to display prices. Use `apple_product_id` for iOS StoreKit purchase.

---

## 2. Android — Stripe Integration

### Flow

1. User selects a package.
2. Your Android app creates a Stripe PaymentIntent or Checkout Session.
3. User completes payment with Stripe SDK.
4. Your app sends the `stripe_session_id` (for Checkout) or `payment_intent_id` (for PaymentIntent) to the backend.
5. Backend verifies with Stripe and adds credits.

### Request

```http
POST /api/credits/verify-payment/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "stripe_session_id": "cs_test_a1b2c3d4...",
  "package_id": 1
}
```

For PaymentIntent:

```json
{
  "stripe_session_id": "pi_a1b2c3d4...",
  "package_id": 1
}
```

> The backend accepts both `cs_*` (Checkout Session) and `pi_*` (PaymentIntent) IDs.

### Success Response

```json
{
  "ok": true,
  "minutes_added": 30
}
```

### Error Response

```json
{
  "error": true,
  "detail": "Payment not completed."
}
```

---

## 3. iOS — Apple In-App Purchase Integration

### Why Apple IAP?

Apple requires digital purchases inside iOS apps to use Apple In-App Purchase. Using Stripe directly in the iOS app will likely cause App Store rejection.

### Flow

1. User selects a package.
2. Your iOS app initiates a StoreKit purchase using `package.apple_product_id`.
3. User completes purchase with Apple.
4. Your app reads `appStoreReceiptURL`, base64-encodes the receipt, and sends it to backend.
5. Backend verifies the receipt with Apple and adds credits.

### Request

```http
POST /api/credits/verify-apple-purchase/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "receipt_data": "MIIT8gYJKoZIhvcNAQc...",
  "package_id": 1
}
```

### How to get receipt_data in Swift

```swift
import StoreKit

func getReceiptData() -> String? {
    guard let receiptURL = Bundle.main.appStoreReceiptURL,
          let receipt = try? Data(contentsOf: receiptURL) else {
        return nil
    }
    return receipt.base64EncodedString()
}
```

### Success Response

```json
{
  "ok": true,
  "minutes_added": 30,
  "product_id": "com.quantummind.credits.silver"
}
```

### Error Responses

Invalid or missing product in receipt:

```json
{
  "error": true,
  "detail": "No purchase found for product ID com.quantummind.credits.silver."
}
```

Duplicate transaction:

```json
{
  "error": true,
  "detail": "This purchase has already been credited."
}
```

Package not configured for Apple IAP:

```json
{
  "error": true,
  "detail": "This package is not configured for Apple In-App Purchase."
}
```

---

## 4. Check Credit Balance

After any successful purchase, refresh the user's balance:

```http
GET /api/credits/balance/
Authorization: Bearer <ACCESS_TOKEN>
```

### Response

```json
{
  "free_minutes_total": 10,
  "free_minutes_used": 0,
  "free_minutes_remaining": 10,
  "purchased_credits": 30,
  "total_available": 40
}
```

---

## 5. App Store Connect Setup (iOS)

1. Open [App Store Connect](https://appstoreconnect.apple.com/).
2. Go to **Your App → Monetization → In-App Purchases**.
3. Create 3 **Consumable** products with these exact product IDs:
   - `com.quantummind.credits.silver`
   - `com.quantummind.credits.gold`
   - `com.quantummind.credits.platinum`
4. Set pricing and localization.
5. Copy the product IDs into Django Admin:
   - `https://api.quantummindapp.com/admin/credits/creditpackage/`
   - Edit each package and paste the matching **Apple Product ID**.

---

## 6. Stripe Setup (Android)

1. Create products/prices in [Stripe Dashboard](https://dashboard.stripe.com/).
2. Use Stripe's mobile SDK or your backend to create a PaymentIntent/Checkout Session.
3. Use the resulting `client_secret` or `session_id` to complete payment.
4. Send the `stripe_session_id` or `payment_intent_id` to `/api/credits/verify-payment/`.

---

## 7. Testing

### Android

- Use Stripe test keys (`sk_test_...`).
- Use Stripe test cards.

### iOS

- Use a sandbox Apple ID.
- Receipts sent from sandbox are automatically verified against Apple's sandbox servers by the backend.
- If you see status `21007`, the backend automatically retries with the sandbox URL.

---

## 8. Important Notes

- **1 credit = 1 minute** of session audio.
- Every new user gets **10 free minutes**.
- Backend prevents duplicate credit grants for the same Apple `original_transaction_id`.
- For iOS, always use StoreKit for digital goods. Do not use Stripe inside the iOS app.
- The `apple_product_id` field in the package response will be empty until an admin fills it in Django Admin.

---

## 9. Backend Endpoints Summary

| Endpoint | Method | Platform | Purpose |
|----------|--------|----------|---------|
| `/api/credits/packages/` | GET | Both | List available packages |
| `/api/credits/balance/` | GET | Both | Get user's credit balance |
| `/api/credits/verify-payment/` | POST | Android / Web | Verify Stripe payment |
| `/api/credits/verify-apple-purchase/` | POST | iOS | Verify Apple IAP receipt |

---

## 10. Need Help?

- Backend repo: `https://github.com/alireyhan/quantum_mind`
- Django Admin packages: `https://api.quantummindapp.com/admin/credits/creditpackage/`
- Django Admin Apple transactions: `https://api.quantummindapp.com/admin/credits/appleiaptransaction/`
