"""Offline tests for the shared client. No network, no wallet, spends $0.

Run:  python -m pytest test_signalexchange_tools.py   (or plain unittest)
"""

import json
import os
import unittest
from unittest import mock

import signalexchange_tools as st

CHALLENGE_V2 = json.dumps(
    {"accepts": [{"scheme": "exact", "network": "eip155:8453",
                  "amount": "5000", "asset": "0xUSDC", "payTo": "0xSeller"}]}
)
CHALLENGE_EXPENSIVE = json.dumps(
    {"accepts": [{"scheme": "exact", "network": "eip155:8453",
                  "amount": "1000000", "asset": "0xUSDC", "payTo": "0xSeller"}]}
)


class FakeResponse:
    def __init__(self, status_code, text):
        self.status_code = status_code
        self.text = text


class TestClient(unittest.TestCase):
    def setUp(self):
        self.env = mock.patch.dict(os.environ, {}, clear=False)
        self.env.start()
        os.environ.pop("SIGNALEXCHANGE_PRIVATE_KEY", None)
        os.environ.pop("SIGNALEXCHANGE_MAX_PRICE_USDC", None)

    def tearDown(self):
        self.env.stop()

    def test_list_prices(self):
        self.assertEqual(st.ENDPOINTS["token_verdict"][1], "$0.005")
        self.assertEqual(st.ENDPOINTS["us_weather_forecast"][1], "$0.001")
        self.assertEqual(st.ENDPOINTS["safe_to_transact"][1], "$0.02")
        self.assertEqual(st.ENDPOINTS["loop_check"][1], "$0.012")
        self.assertEqual(st.ENDPOINTS["website_intelligence"][1], "$0.002")

    def test_unpaid_returns_402_terms(self):
        with mock.patch.object(
            st.requests, "get", return_value=FakeResponse(402, CHALLENGE_V2)
        ):
            out = st.call("token_verdict", address="0xabc")
        self.assertIn("Payment required ($0.005", out)
        self.assertIn("No payment was made", out)
        self.assertIn("eip155:8453", out)

    def test_free_200_passthrough(self):
        with mock.patch.object(
            st.requests, "get", return_value=FakeResponse(200, '{"ok": true}')
        ):
            self.assertEqual(st.call("us_weather_forecast", lat="1", lon="2"),
                             '{"ok": true}')

    def test_spend_cap_refuses_before_signing(self):
        os.environ["SIGNALEXCHANGE_PRIVATE_KEY"] = "not-a-real-key"
        with mock.patch.object(
            st.requests, "get",
            return_value=FakeResponse(402, CHALLENGE_EXPENSIVE),
        ), mock.patch.object(st, "_paying_session") as paying:
            out = st.call("token_verdict", address="0xabc")
        paying.assert_not_called()
        self.assertIn("Refusing to auto-pay", out)
        self.assertIn("exceeds", out)

    def test_unverifiable_challenge_refuses(self):
        os.environ["SIGNALEXCHANGE_PRIVATE_KEY"] = "not-a-real-key"
        with mock.patch.object(
            st.requests, "get", return_value=FakeResponse(402, "not json")
        ), mock.patch.object(st, "_paying_session") as paying:
            out = st.call("token_verdict", address="0xabc")
        paying.assert_not_called()
        self.assertIn("could not verify", out)

    def test_paid_path_uses_paying_session(self):
        os.environ["SIGNALEXCHANGE_PRIVATE_KEY"] = "not-a-real-key"
        session = mock.Mock()
        session.get.return_value = FakeResponse(200, '{"grade": "A"}')
        with mock.patch.object(
            st.requests, "get", return_value=FakeResponse(402, CHALLENGE_V2)
        ), mock.patch.object(st, "_paying_session", return_value=session):
            out = st.call("token_verdict", address="0xabc")
        self.assertEqual(out, '{"grade": "A"}')
        session.close.assert_called_once()

    def test_due_diligence_order_path_spends_nothing(self):
        with mock.patch.object(st.requests, "get") as get:
            out = st.due_diligence("report")
            bundle = st.due_diligence("bundle")
            bad = st.due_diligence("nope")
        get.assert_not_called()  # free instructions, no network, no payment
        self.assertIn("$49", out)
        self.assertIn("/due-diligence", out)
        self.assertIn("/orders/challenge", out)
        self.assertIn("spent $0", out)
        self.assertIn("$69", bundle)
        self.assertIn("Unknown plan", bad)

    def test_challenge_parser_v1_and_v2(self):
        self.assertEqual(st._cheapest_base_option_usdc(CHALLENGE_V2), 0.005)
        v1 = json.dumps({"accepts": [{"network": "base",
                                       "maxAmountRequired": "1000"}]})
        self.assertEqual(st._cheapest_base_option_usdc(v1), 0.001)
        other_chain = json.dumps(
            {"accepts": [{"network": "eip155:1", "amount": "1000"}]})
        self.assertIsNone(st._cheapest_base_option_usdc(other_chain))


if __name__ == "__main__":
    unittest.main()
