"""SignalExchange tools for CrewAI (MIT).

Install:
    pip install crewai requests
    pip install "x402[requests,evm]" eth-account   # only to auto-pay

Usage:
    from crewai import Agent
    from crewai_tool import get_tools
    agent = Agent(role="analyst", goal="...", backstory="...",
                  tools=get_tools(["token_verdict", "safe_to_transact"]))

Payment: set SIGNALEXCHANGE_PRIVATE_KEY to your own dedicated low-balance
Base wallet (USDC) to auto-pay per request — token verdict $0.005, weather
$0.001, safe-to-transact $0.02. Without it, tools return the live HTTP 402
terms instead of data; no API key either way. Optional cap:
SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25).
Completed $49 due-diligence report / $29 watch / $69 bundle (direct USDC,
no account): signalexchange_tools.due_diligence() returns order steps and
spends $0; https://signalexchange.onrender.com/due-diligence
Keep this file next to signalexchange_tools.py (same directory on sys.path).
"""

from __future__ import annotations

from signalexchange_tools import ENDPOINTS, args_model, call, tool_description


def get_tools(names: list[str] | None = None):
    """Return CrewAI BaseTool instances for the named SignalExchange APIs."""
    try:
        from crewai.tools import BaseTool
    except ImportError:  # older CrewAI splits tools into crewai_tools
        from crewai_tools import BaseTool  # type: ignore[no-redef]

    selected = names or list(ENDPOINTS)
    tools = []
    for name in selected:
        def _run(self, _name: str = name, **kwargs) -> str:
            return call(_name, **kwargs)

        tool_cls = type(
            f"SignalExchange_{name}",
            (BaseTool,),
            {
                "name": name,
                "description": tool_description(name),
                "args_schema": args_model(name),
                "_run": _run,
            },
        )
        tools.append(tool_cls())
    return tools


# Ready-made single tools for the common loop primitives.
def token_verdict_tool():
    """Base token safety verdict, $0.005/request via x402."""
    return get_tools(["token_verdict"])[0]


def safe_to_transact_tool():
    """Counterparty safe-to-transact verdict, $0.02/request via x402."""
    return get_tools(["safe_to_transact"])[0]


if __name__ == "__main__":  # unpaid smoke check: prints 402 terms, spends $0
    tool = get_tools(["us_weather_forecast"])[0]
    print(tool.name, "-", tool.description)
    print(tool.run(lat="39.53", lon="-76.35")[:500])
