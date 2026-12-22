"""SignalExchange tools for LangChain / LangGraph (MIT).

Install:
    pip install langchain-core requests
    pip install "x402[requests,evm]" eth-account   # only to auto-pay

Usage:
    from langchain_tool import get_tools
    tools = get_tools()                 # all named tools
    tools = get_tools(["token_verdict", "safe_to_transact", "us_weather_forecast"])
    # bind to any LangChain/LangGraph agent, e.g. llm.bind_tools(tools)

Payment: set SIGNALEXCHANGE_PRIVATE_KEY to your own dedicated low-balance
Base wallet (USDC) to auto-pay per request — token verdict $0.005, weather
$0.001, safe-to-transact $0.02, premium reports $0.25 via call_endpoint.
Without it, tools return the live HTTP 402 terms instead of data; no API
key either way. Optional cap: SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25).
Completed $49 due-diligence report / $29 watch / $69 bundle (direct USDC,
no account): signalexchange_tools.due_diligence() returns order steps and
spends $0; https://signalexchange.onrender.com/due-diligence
Keep this file next to signalexchange_tools.py (same directory on sys.path).
"""

from __future__ import annotations

from signalexchange_tools import ENDPOINTS, args_model, call, tool_description


def get_tools(names: list[str] | None = None):
    """Return LangChain StructuredTools for the named SignalExchange APIs."""
    from langchain_core.tools import StructuredTool

    selected = names or list(ENDPOINTS)
    tools = []
    for name in selected:
        def _func(_name: str = name, **kwargs) -> str:
            return call(_name, **kwargs)

        tools.append(
            StructuredTool.from_function(
                func=_func,
                name=name,
                description=tool_description(name),
                args_schema=args_model(name),
            )
        )
    return tools


if __name__ == "__main__":  # unpaid smoke check: prints 402 terms, spends $0
    for tool in get_tools(["us_weather_forecast"]):
        print(tool.name, "-", tool.description)
        print(tool.invoke({"lat": "39.53", "lon": "-76.35"})[:500])
