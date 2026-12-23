import hashlib, hmac, io, json, sys, unittest
sys.path.insert(0, ".")
from prowlpay import ProwlPay, ProwlPayError, verify_webhook_signature
class Resp(io.BytesIO):
    status = 200
    def __enter__(self): return self
    def __exit__(self, *a): pass
def mock(body={"success": True, "data": {}}):
    calls = []
    def opener(req, timeout=None):
        calls.append(req); return Resp(json.dumps(body).encode())
    return calls, opener
class TestSdk(unittest.TestCase):
    def test_stk(self):
        calls, opener = mock()
        pp = ProwlPay("pwp_live_x", opener=opener)
        pp.payments.stk_push({"phone": "254712345678", "amount": 500, "reference": "ORDER-1"})
        self.assertEqual(calls[0].full_url, "https://api.prowlpay.co.ke/v1/stk-push")
        self.assertEqual(calls[0].headers["Authorization"], "Bearer pwp_live_x")
    def test_payout_idempotency(self):
        calls, opener = mock()
        ProwlPay("k", opener=opener).payouts.send({"phone": "2547", "amount": 100}, "pay-1")
        self.assertEqual(calls[0].headers["Idempotency-key"], "pay-1")
    def test_webhook(self):
        body = b'{"event":"payment.success"}'
        sig = "sha256=" + hmac.new(b"whsec_test", body, hashlib.sha256).hexdigest()
        self.assertTrue(verify_webhook_signature(body, sig, "whsec_test"))
        self.assertFalse(verify_webhook_signature(body, sig, "wrong"))
if __name__ == "__main__": unittest.main()
