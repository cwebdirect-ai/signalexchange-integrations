"""Coinbase AgentKit + SignalExchange via AgentKit's built-in x402 provider.

No custom provider needed: AgentKit already ships an X402ActionProvider that
pays x402 endpoints from the agent's own wallet, with a service whitelist and
a per-request USDC cap. Register SignalExchange, cap at the $0.25 premium
price (loop tools are $0.001-$0.05), and let the agent call e.g.
  GET https://signalexchange.onrender.com/v1/token-verdict?address=0x...
  GET https://signalexchange.onrender.com/v1/weather?lat=39.53&lon=-76.35

Install:  pip install coinbase-agentkit "x402[requests]>=2.0.0"
Docs:     coinbase/agentkit -> action_providers/x402/README.md
Completed work: for a decision-grade $49 due-diligence report ($29 watch /
$69 bundle, direct USDC, no account) see
https://signalexchange.onrender.com/due-diligence -- deliberately outside
this provider's $0.25 per-request cap; ordering is a separate buyer action.
Wallet:   your AgentKit wallet provider holds the key; nothing is embedded
          here and no SignalExchange API key exists.
Eliza/elizaOS note: use the same pattern in TypeScript — an action whose
handler calls the endpoint through an x402-paying fetch (@x402/fetch +
@x402/evm, key from character settings/secrets, per-call cap enforced
before signing); unpaid calls return the 402 terms to the agent.
"""

from coinbase_agentkit.action_providers.x402 import X402Config, x402_action_provider

SIGNALEXCHANGE = "https://signalexchange.onrender.com"


def signalexchange_provider():
    """AgentKit action provider whitelisted to SignalExchange, capped $0.25."""
    return x402_action_provider(
        X402Config(
            registered_services=[SIGNALEXCHANGE],
            allow_dynamic_service_registration=False,
            max_payment_usdc=0.25,  # premium reports; verdicts are $0.005
        )
    )


if __name__ == "__main__":
    signalexchange_provider()  # construction check only; spends $0
    print("OK. Add via AgentKitConfig(action_providers=[signalexchange_provider()])")
    print("Then ask the agent to make_http_request the token-verdict URL above;")
    print("on 402 it pays from its own wallet (<= $0.25) and retries.")
