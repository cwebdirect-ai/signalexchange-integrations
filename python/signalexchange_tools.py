"""SignalExchange tools for LangChain / LangGraph / CrewAI / OpenAI Agents SDK.

Free to install (MIT). Intelligence requests are pay-per-request USDC on Base
via x402, paid from the END USER agent's wallet. Set SIGNALEXCHANGE_PRIVATE_KEY
and install the `x402` Python client for automatic payment; without it, calls
return the live 402 payment terms instead of data. No API key/subscription.
"""
import os

BASE = os.environ.get("SIGNALEXCHANGE_BASE_URL", "https://signalexchange.onrender.com")

ENDPOINTS = {
    "sec_8k_material_events": ("/v1/breaking-events", "$0.01"),
    "sec_company_due_diligence": ("/v1/company-diligence", "$0.03"),
    "portfolio_8k_event_monitoring": ("/v1/portfolio-risk", "$0.03"),
    "sec_form4_insider_trades": ("/v1/insider-trades", "$0.01"),
    "sec_company_filings_events": ("/v1/company-events", "$0.01"),
    "sec_company_profile": ("/v1/company-intel", "$0.03"),
    "website_intelligence": ("/v1/website-intel", "$0.03"),
    "us_weather_forecast": ("/v1/weather", "$0.005"),
}


def call(name: str, **params) -> str:
    """Call a SignalExchange endpoint; returns JSON text or 402 payment terms."""
    import requests

    path, price = ENDPOINTS[name]
    url = f"{BASE}{path}"
    key = os.environ.get("SIGNALEXCHANGE_PRIVATE_KEY")
    if key:
        try:
            from x402.clients.requests import x402_requests
            from eth_account import Account

            session = x402_requests(Account.from_key(key))
            return session.get(url, params=params, timeout=30).text
        except Exception as e:  # payment client missing/misconfigured
            return f"Payment client unavailable ({e}). Install x402 + eth-account, or pay the 402 terms with your own x402 client."
    r = requests.get(url, params=params, timeout=30)
    if r.status_code == 402:
        return f"Payment required ({price} USDC on Base via x402). Set SIGNALEXCHANGE_PRIVATE_KEY (your own wallet) with the x402 client installed, or pay these terms:\n{r.text}"
    return r.text


def langchain_tools():
    """LangChain/LangGraph StructuredTools (requires langchain-core)."""
    from langchain_core.tools import StructuredTool
    from pydantic import BaseModel, Field

    class Cik(BaseModel):
        cik: str = Field(description="Numeric SEC CIK, e.g. 0000320193")

    class CikSince(BaseModel):
        cik: str
        since: str = Field(description="YYYY-MM-DD")

    class Portfolio(BaseModel):
        ciks: str = Field(description="Up to 3 comma-separated CIKs")
        since: str

    class Domain(BaseModel):
        domain: str

    class LatLon(BaseModel):
        lat: str
        lon: str

    schemas = {
        "sec_8k_material_events": CikSince, "sec_company_due_diligence": Cik,
        "portfolio_8k_event_monitoring": Portfolio, "sec_form4_insider_trades": Cik,
        "sec_company_filings_events": Cik, "sec_company_profile": Cik,
        "website_intelligence": Domain, "us_weather_forecast": LatLon,
    }
    return [
        StructuredTool.from_function(
            func=lambda _n=name, **kw: call(_n, **kw), name=name,
            description=f"SignalExchange {name} ({price} USDC/request, x402 Base, no API key)",
            args_schema=schemas[name],
        )
        for name, (_, price) in ENDPOINTS.items()
    ]


# CrewAI: wrap with crewai.tools.BaseTool subclass calling `call(...)`.
# OpenAI Agents SDK: wrap with @function_tool calling `call(...)`.
# Examples in ../examples/.
