"""Official Python client for the ProwlPay API. Stdlib only."""
import hashlib, hmac, json, time, uuid
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

DEFAULT_BASE_URL = "https://api.prowlpay.co.ke/v1"
SANDBOX_BASE_URL = "https://sandbox-api.prowlpay.co.ke/v1"

class ProwlPayError(Exception):
    def __init__(self, message, status=None, code=None, body=None):
        super().__init__(message); self.status = status; self.code = code; self.body = body

def verify_webhook_signature(payload, signature, secret):
    if not signature or not secret or payload is None: return False
    raw = payload if isinstance(payload, bytes) else str(payload).encode()
    supplied = str(signature).strip().lower().removeprefix("sha256=")
    expected = hmac.new(str(secret).encode(), raw, hashlib.sha256).hexdigest()
    return hmac.compare_digest(supplied, expected)

class _Payments:
    def __init__(self, c): self._c = c
    def stk_push(self, data=None): return self._c.request("/stk-push", method="POST", body=data or {})
    def status(self, id): return self._c.request(f"/stk-push/{quote(str(id), safe='')}/status", method="GET")

class _Channels:
    def __init__(self, c): self._c = c
    def banks(self): return self._c.request("/payment-channels/banks", method="GET")
    def list(self): return self._c.request("/payment-channels", method="GET")
    def get(self, id): return self._c.request(f"/payment-channels/{quote(str(id), safe='')}", method="GET")
    def create(self, data=None): return self._c.request("/payment-channels", method="POST", body=data or {})
    def update(self, id, data=None): return self._c.request(f"/payment-channels/{quote(str(id), safe='')}", method="PATCH", body=data or {})
    def favorite(self, id): return self._c.request(f"/payment-channels/{quote(str(id), safe='')}/favorite", method="PUT", body={})
    def remove(self, id): return self._c.request(f"/payment-channels/{quote(str(id), safe='')}", method="DELETE")

class _Links:
    def __init__(self, c): self._c = c
    def list(self, params=None): return self._c.request("/payment-links", method="GET", params=params)
    def create(self, data=None): return self._c.request("/payment-links", method="POST", body=data or {})
    def get(self, id): return self._c.request(f"/payment-links/{quote(str(id), safe='')}", method="GET")
    def update(self, id, data=None): return self._c.request(f"/payment-links/{quote(str(id), safe='')}", method="PUT", body=data or {})
    def remove(self, id): return self._c.request(f"/payment-links/{quote(str(id), safe='')}", method="DELETE")
    def analytics(self, id): return self._c.request(f"/payment-links/{quote(str(id), safe='')}/analytics", method="GET")
    def transactions(self, id, params=None): return self._c.request(f"/payment-links/{quote(str(id), safe='')}/transactions", method="GET", params=params)
    def qr(self, id): return self._c.request(f"/payment-links/{quote(str(id), safe='')}/qr", method="GET")

class _Invoices:
    def __init__(self, c): self._c = c
    def list(self, params=None): return self._c.request("/invoices", method="GET", params=params)
    def create(self, data=None): return self._c.request("/invoices", method="POST", body=data or {})
    def get(self, id): return self._c.request(f"/invoices/{quote(str(id), safe='')}", method="GET")
    def update(self, id, data=None): return self._c.request(f"/invoices/{quote(str(id), safe='')}", method="PUT", body=data or {})
    def remove(self, id): return self._c.request(f"/invoices/{quote(str(id), safe='')}", method="DELETE")
    def send(self, id, data=None): return self._c.request(f"/invoices/{quote(str(id), safe='')}/send", method="POST", body=data or {})
    def cancel(self, id): return self._c.request(f"/invoices/{quote(str(id), safe='')}/cancel", method="POST", body={})
    def mark_paid(self, id): return self._c.request(f"/invoices/{quote(str(id), safe='')}/mark-paid", method="POST", body={})

class _Payouts:
    def __init__(self, c): self._c = c
    def send(self, data=None, idempotency_key=None): return self._c.request("/transfers", method="POST", body=data or {}, idempotency_key=idempotency_key)
    def bulk(self, data=None, idempotency_key=None): return self._c.request("/transfers/bulk", method="POST", body=data or {}, idempotency_key=idempotency_key)
    def list(self, params=None): return self._c.request("/transfers", method="GET", params=params)
    def status(self, id): return self._c.request(f"/transfers/{quote(str(id), safe='')}/status", method="GET")
    def fees(self, params=None): return self._c.request("/transfers/fees", method="GET", params=params)

class _ScheduledPayouts:
    def __init__(self, c): self._c = c
    def list(self): return self._c.request("/b2c/scheduled", method="GET")
    def create(self, data=None): return self._c.request("/b2c/scheduled", method="POST", body=data or {})
    def update(self, id, data=None): return self._c.request(f"/b2c/scheduled/{quote(str(id), safe='')}", method="PUT", body=data or {})
    def runs(self, id): return self._c.request(f"/b2c/scheduled/{quote(str(id), safe='')}/runs", method="GET")
    def pause(self, id): return self._c.request(f"/b2c/scheduled/{quote(str(id), safe='')}/pause", method="POST", body={})
    def cancel(self, id): return self._c.request(f"/b2c/scheduled/{quote(str(id), safe='')}/cancel", method="POST", body={})
    def resume(self, id, data=None): return self._c.request(f"/b2c/scheduled/{quote(str(id), safe='')}/resume", method="POST", body=data or {})

class _Contacts:
    def __init__(self, c): self._c = c
    def list(self, params=None): return self._c.request("/b2c/contacts", method="GET", params=params)
    def groups(self): return self._c.request("/b2c/contacts/groups", method="GET")
    def create(self, data=None): return self._c.request("/b2c/contacts", method="POST", body=data or {})
    def import_contacts(self, data=None): return self._c.request("/b2c/contacts/import", method="POST", body=data or {})
    def update(self, id, data=None): return self._c.request(f"/b2c/contacts/{quote(str(id), safe='')}", method="PUT", body=data or {})
    def remove(self, id): return self._c.request(f"/b2c/contacts/{quote(str(id), safe='')}", method="DELETE")

class _Wallet:
    def __init__(self, c): self._c = c
    def get(self, params=None): return self._c.request("/wallet", method="GET", params=params)
    def b2c(self): return self._c.request("/wallet/b2c", method="GET")
    def topup(self, data=None): return self._c.request("/wallet/topup", method="POST", body=data or {})
    def topup_status(self, id): return self._c.request(f"/wallet/topup/status/{quote(str(id), safe='')}", method="GET")
    def withdraw(self, data=None, idempotency_key=None): return self._c.request("/wallet/b2c/withdraw", method="POST", body=data or {}, idempotency_key=idempotency_key)

class _Transactions:
    def __init__(self, c): self._c = c
    def list(self, params=None): return self._c.request("/transactions", method="GET", params=params)
    def get(self, id): return self._c.request(f"/transactions/{quote(str(id), safe='')}", method="GET")
    def stats(self): return self._c.request("/transactions/stats", method="GET")
    def retry(self, id): return self._c.request(f"/transactions/{quote(str(id), safe='')}/retry", method="POST", body={})

class _Credits:
    def __init__(self, c): self._c = c
    def balance(self): return self._c.request("/credits", method="GET")
    def usage(self, params=None): return self._c.request("/credits/usage", method="GET", params=params)
    def topup(self, data=None): return self._c.request("/credits/topup", method="POST", body=data or {})
    def topup_status(self, id): return self._c.request(f"/credits/topup/status/{quote(str(id), safe='')}", method="GET")
    def claim_promo(self, data=None): return self._c.request("/credits/promo-code/claim", method="POST", body=data or {})

class _Messaging:
    def __init__(self, c): self._c = c
    def sms_health(self): return self._c.request("/sms/health", method="GET")
    def send_sms(self, data=None, idempotency_key=None): return self._c.request("/sms/send", method="POST", body=data or {}, idempotency_key=idempotency_key)
    def sms_messages(self, params=None): return self._c.request("/sms/messages", method="GET", params=params)
    def whatsapp_health(self): return self._c.request("/whatsapp/health", method="GET")
    def send_whatsapp(self, data=None, idempotency_key=None): return self._c.request("/whatsapp/messages", method="POST", body=data or {}, idempotency_key=idempotency_key)

class _Webhooks:
    def __init__(self, c): self._c = c
    def list(self, params=None): return self._c.request("/webhooks", method="GET", params=params)
    def create(self, data=None): return self._c.request("/webhooks", method="POST", body=data or {})
    def update(self, id, data=None): return self._c.request(f"/webhooks/{quote(str(id), safe='')}", method="PUT", body=data or {})
    def remove(self, id): return self._c.request(f"/webhooks/{quote(str(id), safe='')}", method="DELETE")
    def events(self): return self._c.request("/webhooks/events", method="GET")
    def deliveries(self, id, params=None): return self._c.request(f"/webhooks/{quote(str(id), safe='')}/deliveries", method="GET", params=params)
    def retry_delivery(self, id, id2): return self._c.request(f"/webhooks/{quote(str(id), safe='')}/deliveries/{quote(str(id2), safe='')}/retry", method="POST", body={})
    def rotate_secret(self, id): return self._c.request(f"/webhooks/{quote(str(id), safe='')}/rotate-secret", method="POST", body={})

class _ApiKeys:
    def __init__(self, c): self._c = c
    def list(self): return self._c.request("/keys", method="GET")

class ProwlPay:
    def __init__(self, api_key, base_url=DEFAULT_BASE_URL, timeout=30, opener=None):
        if not api_key: raise ValueError("ProwlPay requires an api_key")
        self.api_key = api_key; self.base_url = base_url.rstrip("/")
        self.timeout = timeout; self._opener = opener or urlopen
        self.payments = _Payments(self)
        self.channels = _Channels(self)
        self.links = _Links(self)
        self.invoices = _Invoices(self)
        self.payouts = _Payouts(self)
        self.scheduled_payouts = _ScheduledPayouts(self)
        self.contacts = _Contacts(self)
        self.wallet = _Wallet(self)
        self.transactions = _Transactions(self)
        self.credits = _Credits(self)
        self.messaging = _Messaging(self)
        self.webhooks = _Webhooks(self)
        self.api_keys = _ApiKeys(self)
    def request(self, path, method="GET", body=None, params=None, idempotency_key=None):
        url = self.base_url + path
        if params:
            q = urlencode({k: v for k, v in params.items() if v not in (None, "")})
            if q: url += "?" + q
        headers = {"Accept": "application/json", "Authorization": f"Bearer {self.api_key}"}
        data = None
        if body is not None:
            headers["Content-Type"] = "application/json"; data = json.dumps(body).encode()
        if idempotency_key is not None or method == "POST" and path in ("/transfers", "/transfers/bulk", "/wallet/b2c/withdraw", "/sms/send", "/whatsapp/messages"):
            headers["Idempotency-Key"] = idempotency_key or str(uuid.uuid4())
        req = Request(url, data=data, headers=headers, method=method)
        try:
            with self._opener(req, timeout=self.timeout) as resp:
                text = resp.read().decode(); status = resp.status
        except HTTPError as e:
            text = e.read().decode(); status = e.code
        except URLError as e:
            raise ProwlPayError("Could not reach the ProwlPay API") from e
        try: parsed = json.loads(text) if text else None
        except ValueError: parsed = {"message": text}
        if status >= 300 or (isinstance(parsed, dict) and parsed.get("success") is False):
            raise ProwlPayError((parsed or {}).get("message") or f"ProwlPay request failed ({status})",
                                status=status, code=(parsed or {}).get("code"), body=parsed)
        return parsed
