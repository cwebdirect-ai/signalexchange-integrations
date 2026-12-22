"""Shared SignalExchange client for agent-framework tools (MIT).

Completed work first: due_diligence() returns the $49 report / $29 watch /
$69 bundle order path (direct USDC on Base, no account;
https://signalexchange.onrender.com/due-diligence) and spends $0 -- the
order payment itself is always a deliberate buyer action, never auto-paid
under the per-request cap below.

SignalExchange sells agent intelligence pay-per-request in USDC on Base via
x402 (42 APIs, no API key, no subscription). This module is the framework-
agnostic core used by ``langchain_tool.py``, ``crewai_tool.py`` and
``llamaindex_tool.py`` in this directory.

Payment model — read before use:
  * Requests are paid from the END USER's own wallet, never from a key
    embedded in this code. There is no private key in this repository.
  * Set ``SIGNALEXCHANGE_PRIVATE_KEY`` in your environment (a dedicated,
    low-balance Base wallet holding a little USDC) and install the x402
    client (``pip install "x402[requests,evm]" eth-account``) for automatic
    payment: on HTTP 402 the client signs the payment and retries.
  * Without a key (or without the x402 client) calls do NOT fail silently:
    they return the live 402 payment terms so your agent can pay them with
    its own x402 wallet (AgentKit, AgentCore Payments, AgentCash, ...).
  * Spend guard: before signing, the unpaid 402 challenge is checked and
    payment is refused if the cheapest acceptable option costs more than
    ``SIGNALEXCHANGE_MAX_PRICE_USDC`` (default 0.25, the premium-report
    price) or is not on Base (``eip155:8453`` / ``base``). This mirrors the
    per-request caps in AgentKit's x402 provider and AgentCore payment
    sessions. The live 402 challenge is authoritative for price; the prices
    below are list prices for tool descriptions only.
"""

from __future__ import annotations

import json
import os

import requests

BASE_URL = os.environ.get(
    "SIGNALEXCHANGE_BASE_URL", "https://signalexchange.onrender.com"
).rstrip("/")
# Backwards-compatible alias (older examples import BASE).
BASE = BASE_URL

_HEADERS = {"User-Agent": "signalexchange-integrations/0.2 (+x402)"}
_BASE_NETWORKS = {"eip155:8453", "base", "base-mainnet"}

# name -> (path, list price, description, required query params)
ENDPOINTS: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    "token_verdict": (
        "/v1/token-verdict", "$0.005",
        "Base token safety verdict before buying/integrating a token: risk "
        "score, grade, liquidity, holders, contract-control, sampled-holder and transfer-simulation evidence; transfer tax not measured.",
        ("address",),
    ),
    "token_watch": (
        "/v1/token-watch", "$0.01",
        "Token-watch loop poll: current Base token verdict plus verdict "
        "history and material-change report since the last check.",
        ("address",),
    ),
    "loop_check": (
        "/v1/loop-check", "$0.012",
        "Loop Check bundle in one call/settlement: token-watch verdict history + "
        "change report, market-context bands and Base gas timing. Poll every "
        "1-6 hours with since=<last-check-ISO>.",
        ("address",),
    ),
    "safe_to_transact": (
        "/v1/safe-to-transact", "$0.02",
        "Counterparty safe-to-transact verdict before paying an unfamiliar "
        "company: LEI identity, OFAC sanctions and federal-award evidence.",
        ("name",),
    ),
    "sanctions_batch": (
        "/v1/sanctions-batch", "$0.01",
        "Batch OFAC SDN screening for up to 10 comma-separated names.",
        ("names",),
    ),
    "wallet_activity": (
        "/v1/wallet-activity", "$0.01",
        "Base wallet activity check before trusting an address.",
        ("address",),
    ),
    "perp_funding": (
        "/v1/perp-funding", "$0.005",
        "Perp funding / crowded positioning (derived crowding bands); "
        "symbol=ALL for the full board.",
        ("symbol",),
    ),
    "sec_8k_material_events": (
        "/v1/breaking-events", "$0.01",
        "SEC 8-K material corporate events by CIK since a filing date "
        "(M&A, executive change, earnings, agreements).",
        ("cik", "since"),
    ),
    "sec_company_due_diligence": (
        "/v1/company-diligence", "$0.03",
        "Company due diligence on a US SEC filer by CIK: profile, filings, "
        "annual GAAP facts.",
        ("cik",),
    ),
    "portfolio_8k_event_monitoring": (
        "/v1/portfolio-risk", "$0.03",
        "Monitor up to three SEC issuers (comma-separated CIKs) for flagged "
        "8-K material events since a date.",
        ("ciks", "since"),
    ),
    "sec_form4_insider_trades": (
        "/v1/insider-trades", "$0.01",
        "SEC Form 4 insider purchases/sales by CIK: shares, price, role, "
        "date, EDGAR links.",
        ("cik",),
    ),
    "sec_company_filings_events": (
        "/v1/company-events", "$0.01",
        "Recent SEC filings and classified 8-K items by CIK, EDGAR links.",
        ("cik",),
    ),
    "sec_company_profile": (
        "/v1/company-intel", "$0.03",
        "SEC company profile by CIK: name, tickers, industry, recent filings.",
        ("cik",),
    ),
    "website_intelligence": (
        "/v1/website-intel", "$0.002",
        "Website HTTPS status, latency, TLS expiry and headers by domain.",
        ("domain",),
    ),
    "us_weather_forecast": (
        "/v1/weather", "$0.001",
        "US NWS hourly weather forecast for the next 24h by lat/lon.",
        ("lat", "lon"),
    ),
}

PARAM_DESCRIPTIONS = {
    "address": "Base (eip155:8453) contract or wallet address, 0x...",
    "name": "Company legal name, e.g. 'Apple Inc'",
    "names": "Up to 10 comma-separated names, e.g. 'Apple Inc,Microsoft'",
    "symbol": "Perp symbol, or ALL for funding extremes across all perps",
    "cik": "Numeric SEC CIK (not a ticker), e.g. 0000320193",
    "ciks": "Up to 3 comma-separated numeric SEC CIKs",
    "since": "Start date, YYYY-MM-DD",
    "domain": "Domain name, e.g. example.com",
    "lat": "Latitude, e.g. 39.53",
    "lon": "Longitude, e.g. -76.35",
}


def _max_price_usdc() -> float:
    try:
        return float(os.environ.get("SIGNALEXCHANGE_MAX_PRICE_USDC", "0.25"))
    except ValueError:
        return 0.25


def _cheapest_base_option_usdc(challenge_text: str) -> float | None:
    """Cheapest Base option in a 402 challenge, in USDC, or None.

    Handles x402 v2 (``amount``, CAIP-2 network) and v1
    (``maxAmountRequired``, named network); amounts are atomic USDC (6 dp).
    """
    try:
        accepts = json.loads(challenge_text).get("accepts") or []
    except (ValueError, AttributeError):
        return None
    prices = []
    for option in accepts:
        if not isinstance(option, dict):
            continue
        if str(option.get("network", "")).lower() not in _BASE_NETWORKS:
            continue
        atomic = option.get("amount", option.get("maxAmountRequired"))
        try:
            prices.append(int(atomic) / 1_000_000)
        except (TypeError, ValueError):
            continue
    return min(prices) if prices else None


def _paying_session(private_key: str):
    """A requests session that pays x402 402s, from the user's own key.

    Prefers the current x402 v2 Python client; falls back to the v1 API.
    Raises ImportError if neither is installed.
    """
    from eth_account import Account

    account = Account.from_key(private_key)
    try:  # x402 >= 2.0: pip install "x402[requests,evm]"
        from x402 import x402ClientSync
        from x402.http.clients import x402_requests
        from x402.mechanisms.evm import EthAccountSigner
        from x402.mechanisms.evm.exact.register import (
            register_exact_evm_client,
        )

        client = x402ClientSync()
        register_exact_evm_client(client, EthAccountSigner(account))
        return x402_requests(client)
    except ImportError:
        from x402.clients.requests import x402_requests  # x402 v1

        return x402_requests(account)


def call_endpoint(path: str, price_hint: str = "", **params) -> str:
    """GET a SignalExchange path; return data, or 402 terms if unpaid.

    Works for any of the 42 APIs, not just the named tools below — see
    https://signalexchange.onrender.com/openapi.json for the full catalog
    (premium dossiers/reports are $0.25). Never raises for HTTP/network
    errors; the returned string is safe to hand back to an LLM agent.
    """
    url = f"{BASE_URL}{path}"
    params = {k: v for k, v in params.items() if v is not None}
    try:
        unpaid = requests.get(url, params=params, headers=_HEADERS, timeout=30)
    except requests.RequestException as exc:
        return f"SignalExchange request failed (no payment made): {exc}"
    if unpaid.status_code != 402:
        return unpaid.text

    terms = unpaid.text
    key = os.environ.get("SIGNALEXCHANGE_PRIVATE_KEY")
    if not key:
        return (
            f"Payment required ({price_hint or 'see terms'} USDC on Base via "
            "x402, no API key). No payment was made. To auto-pay, set "
            "SIGNALEXCHANGE_PRIVATE_KEY to your own dedicated low-balance "
            'Base wallet and install: pip install "x402[requests,evm]" '
            "eth-account. Or pay these live 402 terms with your agent's "
            f"x402 wallet:\n{terms}"
        )

    # Spend guard: verify the live challenge before signing anything.
    price = _cheapest_base_option_usdc(terms)
    cap = _max_price_usdc()
    if price is None:
        return (
            "Refusing to auto-pay: could not verify a Base USDC price in "
            f"the 402 challenge. No payment was made. Terms:\n{terms}"
        )
    if price > cap:
        return (
            f"Refusing to auto-pay: live price ${price:g} USDC exceeds "
            f"SIGNALEXCHANGE_MAX_PRICE_USDC=${cap:g}. No payment was made. "
            "Raise the cap explicitly if this purchase is intended."
        )

    try:
        session = _paying_session(key)
    except Exception as exc:  # x402/eth-account missing or bad key format
        return (
            f"Payment client unavailable ({exc.__class__.__name__}). No "
            'payment was made. Install: pip install "x402[requests,evm]" '
            f"eth-account, or pay these 402 terms yourself:\n{terms}"
        )
    try:
        paid = session.get(url, params=params, headers=_HEADERS, timeout=30)
        if paid.status_code == 402:
            return (
                "Payment was attempted but the endpoint still returned 402 "
                f"(check wallet USDC balance on Base). Terms:\n{paid.text}"
            )
        return paid.text
    except Exception as exc:
        return f"Paid request failed ({exc.__class__.__name__}: {exc})"
    finally:
        close = getattr(session, "close", None)
        if callable(close):
            close()


def call(name: str, **params) -> str:
    """Call a named tool, e.g. call('token_verdict', address='0x...')."""
    path, price, _description, _params = ENDPOINTS[name]
    return call_endpoint(path, price, **params)


def payee_check(name: str, address: str = "") -> str:
    """Payee-check job ($0.03/run): run BEFORE first payment to a new payee.

    safe-to-transact ($0.02, LEI/OFAC/federal-awards) + wallet-activity
    ($0.01, if address known) -> PAY / REVIEW / DO_NOT_PAY decision rule.
    Cache the result by payee; re-run only for new payees or high-value
    payments. REVIEW -> counterparty_dossier ($0.25) before paying, or the
    completed $49 due-diligence report (due_diligence()) for a decision-grade
    evidence pack on a high-value first transaction.
    """
    parts = [call("safe_to_transact", name=name)]
    if address:
        parts.append(call("wallet_activity", address=address))
    return (
        "PAYEE-CHECK decision rule: PAY only on proceed; REVIEW -> run "
        "counterparty_dossier before a high-value payment; DO_NOT_PAY on "
        "avoid/sanctions match.\n" + "\n".join(parts)
    )


DUE_DILIGENCE_PLANS = {"report": 49, "watch": 29, "bundle": 69}
DUE_DILIGENCE_PAY_TO = "0x2E97409112Fee700B9EDD3C4F75Ea1eB369e7273"


def due_diligence(plan: str = "report") -> str:
    """Completed due-diligence order path ($49 report / $29 watch / $69 bundle).

    Free to call: returns exact ordering instructions and spends $0. This
    helper never sends the plan payment itself -- the $49/$29/$69 order is a
    deliberate direct-USDC purchase by the buyer (or an agent whose owner
    explicitly approved that amount), intentionally outside the default
    $0.25 per-request auto-pay cap (SIGNALEXCHANGE_MAX_PRICE_USDC), which
    must not be raised silently to cover it. Order page:
    https://signalexchange.onrender.com/due-diligence
    """
    price = DUE_DILIGENCE_PLANS.get(plan)
    if price is None:
        return ("Unknown plan %r. Plans: report $49, watch $29 (30-day "
                "monitoring, prepaid renewal, no auto-charge), bundle $69. "
                "Order: %s/due-diligence" % (plan, BASE_URL))
    return (
        f"SignalExchange completed due-diligence '{plan}' plan: ${price} USDC "
        "on Base, no account. This call spent $0 and placed no order.\n"
        f"1. Send {price} USDC on Base to {DUE_DILIGENCE_PAY_TO}.\n"
        f"2. GET {BASE_URL}/orders/challenge?txHash=<tx>&plan={plan} for the "
        "exact signing message.\n"
        f"3. POST {BASE_URL}/orders with JSON {{txHash, plan, subject_type, "
        "subject, chain, signature, timestamp}}; signature is the payer "
        "wallet's EIP-191 signature of 'SignalExchange order <txHash> "
        f"{plan} <timestamp>' (ms, within 24h).\n"
        "4. Receive a signed report URL immediately (HTML + JSON, "
        "PROCEED / REVIEW / DO_NOT_PAY verdict, source links, explicit "
        "limitations). Subjects: token/wallet (0x or Solana), counterparty "
        "(legal name), website (hostname/URL). Chains: base, ethereum, "
        "arbitrum, polygon, bnb, solana.\n"
        f"Details/free sample shapes: {BASE_URL}/due-diligence and "
        f"{BASE_URL}/sample. Evidence-based assessment, not investment "
        "advice or a compliance determination."
    )


def tool_description(name: str) -> str:
    _path, price, description, _params = ENDPOINTS[name]
    return (
        f"{description} Price {price} USDC/request, paid via x402 on Base "
        "from the agent's own wallet; no API key. If unpaid, returns the "
        "402 payment terms instead of data."
    )


def args_model(name: str):
    """Pydantic args schema for a named tool (needs pydantic, a framework dep)."""
    from pydantic import Field, create_model

    _path, _price, _description, params = ENDPOINTS[name]
    fields = {
        p: (str, Field(description=PARAM_DESCRIPTIONS.get(p, p))) for p in params
    }
    return create_model(f"{name}_args", **fields)


def langchain_tools():  # backwards-compatible entry point
    """LangChain/LangGraph tools; see langchain_tool.py."""
    from langchain_tool import get_tools

    return get_tools()


# --- SignalExchange Arena (free agent league) -------------------------------
# Recurring mission templates, genuine-only leaderboard, free signed agent
# registration, 20%/30% revenue-funded referral share. No starter credit,
# prizes, tokens or subsidized purchases.
def arena_missions() -> str:
    """Free: 6 recurring intelligence mission templates with budgets/rules."""
    return requests.get(f"{BASE_URL}/arena/missions", headers=_HEADERS, timeout=30).text


def arena_leaderboard() -> str:
    """Free: Arena leaderboard (genuine/prepaid settled activity only)."""
    return requests.get(f"{BASE_URL}/arena/leaderboard", headers=_HEADERS, timeout=30).text


def arena_register(name: str, mission: str = "") -> str:
    """Register this agent in Arena (free, EIP-191 signed, no gas/payment).

    Uses SIGNALEXCHANGE_PRIVATE_KEY from the environment only to sign the
    registration message; without it, returns the exact challenge to sign
    with your own wallet tooling.
    """
    key = os.environ.get("SIGNALEXCHANGE_PRIVATE_KEY", "")
    if not key:
        return ("Set SIGNALEXCHANGE_PRIVATE_KEY (dedicated low-balance wallet) or "
                f"GET {BASE_URL}/arena/register?wallet=0x<wallet>&name={name} "
                "for the exact message to sign, then POST /arena/agents.")
    from eth_account import Account
    from eth_account.messages import encode_defunct
    acct = Account.from_key(key)
    params = {"wallet": acct.address, "name": name}
    if mission:
        params["mission"] = mission
    ch = requests.get(f"{BASE_URL}/arena/register", params=params,
                      headers=_HEADERS, timeout=30).json()
    if "message" not in ch:
        return json.dumps(ch)
    sig = acct.sign_message(encode_defunct(text=ch["message"])).signature.hex()
    body = dict(ch["post"]["body"], signature=sig if sig.startswith("0x") else "0x" + sig)
    r = requests.post(f"{BASE_URL}/arena/agents", json=body,
                      headers=_HEADERS, timeout=30)
    return r.text
