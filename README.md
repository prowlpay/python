# prowlpay (Python)

Official Python client for the ProwlPay API (`https://api.prowlpay.co.ke/v1`). Zero runtime dependencies.

## Install

```sh
pip install prowlpay
```

## Quick start

```python
import os
from prowlpay import ProwlPay
pp = ProwlPay(os.environ["PROWLPAY_API_KEY"])
res = pp.payments.stk_push({"phone": "254712345678", "amount": 500, "reference": "ORDER-1001"})
status = pp.payments.status(res["data"]["provider_reference"])
link = pp.links.create({"title": "Invoice 1042", "amount": 1500})
pp.payouts.send({"phone": "254712345678", "amount": 1000, "remarks": "Supplier"})
```

Use a `pwp_test_` key with the sandbox base (`https://sandbox-api.prowlpay.co.ke/v1`) while integrating and a `pwp_live_` key for live payments. Never expose keys in browser code or public repositories. An accepted STK request is **pending**, not paid — confirm via webhook or status check. Do not auto-retry an uncertain STK request; reconcile status first (references are unique, duplicates return 409).

## Coverage

`payments` (STK push/status) · `channels` (till/paybill/bank + banks) · `links` · `invoices` · `payouts` (single/bulk/list/fees) · `scheduledPayouts` · `contacts` · `wallet` · `transactions` (Money In; Money Out is `payouts.list`) · `credits` (Service Tokens) · `messaging` (SMS/WhatsApp) · `webhooks` · `apiKeys`.

Payouts/withdrawals/scheduled payouts require KYC approval; scheduled payouts and withdrawals also require the wallet PIN. Payout, bulk, withdrawal and messaging calls carry an `Idempotency-Key` (generated if not supplied). Per-key permissions may restrict endpoints (`403 API_KEY_PERMISSION_DENIED`).

## Webhooks

Verify `X-ProwlPay-Signature: sha256=<hex HMAC-SHA256(raw body, whsec_ secret)>` over the **raw bytes** before parsing JSON, check `X-ProwlPay-Timestamp` freshness, and dedupe on payload `id`. Events: `payment.success`, `payment.failed`, `payment.pending`, `link.created`, `link.disabled`, `sms.submitted`, `sms.failed`.

Errors throw/raise `ProwlPayError` with `status`, `code`, `body`.
