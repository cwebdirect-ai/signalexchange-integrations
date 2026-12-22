// elizaos-plugin-signalexchange (MIT) — NOT YET PUBLISHED to npm.
// ElizaOS actions for SignalExchange x402 intelligence (Base USDC, no API key):
//   SIGNALEXCHANGE_TOKEN_VERDICT   GET /v1/token-verdict?address=0x…   $0.005
//   SIGNALEXCHANGE_LOOP_CHECK      GET /v1/loop-check?address=0x…      $0.012
//   SIGNALEXCHANGE_SAFE_TO_TRANSACT GET /v1/safe-to-transact?name=…     $0.02
//
//   SIGNALEXCHANGE_DUE_DILIGENCE   free order path: $49 report / $29 watch /
//                                  $69 bundle (direct USDC, no account;
//                                  https://signalexchange.onrender.com/due-diligence)
// Payment: unpaid calls return the live HTTP 402 terms to the agent (spends $0).
// Auto-pay verifies the live 402 challenge (Base USDC, cheapest option)
// against the cap before using the payer fetch -- list price alone never
// authorizes a payment. The $49 order is never auto-paid.
// To auto-pay, inject an x402-paying fetch (e.g. built with @x402/fetch +
// @x402/evm from the agent's own dedicated low-balance Base wallet) via
//   import { setPayerFetch } from "elizaos-plugin-signalexchange";
//   setPayerFetch(payingFetch, 0.05); // second arg = per-call USDC cap
// No key is read, stored, or embedded by this plugin.

const BASE = process.env.SIGNALEXCHANGE_BASE_URL || "https://signalexchange.onrender.com";
let payerFetch = null;
let capUsdc = 0.05;

export function setPayerFetch(fn, maxUsdc = 0.05) {
  payerFetch = fn;
  capUsdc = maxUsdc;
}

const TOOLS = {
  SIGNALEXCHANGE_TOKEN_VERDICT: {
    path: "/v1/token-verdict", price: 0.005, param: "address",
    description: "SignalExchange token safety verdict before buying/integrating a Base token ($0.005 x402): risk score, grade, contract-control, sampled holders, transfer simulation, derived liquidity bands; transfer tax not measured. Needs a 0x token address.",
    similes: ["TOKEN_VERDICT", "CHECK_TOKEN_SAFETY", "IS_TOKEN_SAFE"],
  },
  SIGNALEXCHANGE_LOOP_CHECK: {
    path: "/v1/loop-check", price: 0.012, param: "address",
    description: "SignalExchange loop-check bundle in one settlement ($0.012 x402): token verdict history + material-change report, market-context bands, Base gas timing. Poll every 1-6 hours. Needs a 0x token address.",
    similes: ["LOOP_CHECK", "TOKEN_WATCH_LOOP"],
  },
  SIGNALEXCHANGE_SAFE_TO_TRANSACT: {
    path: "/v1/safe-to-transact", price: 0.02, param: "name",
    description: "SignalExchange counterparty safe-to-transact verdict before paying an unfamiliar company ($0.02 x402): LEI identity, OFAC sanctions, federal-award evidence. Needs a company name.",
    similes: ["SAFE_TO_TRANSACT", "COUNTERPARTY_CHECK", "CHECK_COUNTERPARTY"],
  },
};

function extract(tool, message) {
  const text = message?.content?.text || "";
  if (tool.param === "address") return text.match(/0x[a-fA-F0-9]{40}/)?.[0] || null;
  // name: text after "check"/"pay"/"transact with", else whole trimmed text
  const m = text.match(/(?:check|pay|transact with|screen)\s+(.+)$/i);
  return (m ? m[1] : text).trim().replace(/[?.!]$/, "") || null;
}

function cheapestBaseOptionUsdc(challengeText) {
  let accepts;
  try { accepts = JSON.parse(challengeText).accepts || []; } catch { return null; }
  const prices = [];
  for (const o of accepts) {
    if (!o || !["eip155:8453", "base", "base-mainnet"].includes(String(o.network || "").toLowerCase())) continue;
    const atomic = Number(o.amount ?? o.maxAmountRequired);
    if (Number.isFinite(atomic)) prices.push(atomic / 1_000_000);
  }
  return prices.length ? Math.min(...prices) : null;
}

async function call(tool, value) {
  const url = `${BASE}${tool.path}?${tool.param}=${encodeURIComponent(value)}`;
  const r = await fetch(url, { headers: { accept: "application/json" } });
  const body = await r.text();
  if (r.status !== 402) return { status: r.status, body };
  if (payerFetch) {
    const price = cheapestBaseOptionUsdc(body);
    if (price === null) return { status: 402, body: `Refusing to auto-pay: could not verify a Base USDC price in the 402 challenge. No payment was made. Live 402 terms: ${body.slice(0, 800)}` };
    if (price > capUsdc) return { status: 402, body: `Refusing to auto-pay: live price $${price} USDC exceeds cap $${capUsdc}. No payment was made. Raise the setPayerFetch() cap explicitly if intended.` };
    const paid = await payerFetch(url);
    return { status: paid.status, body: await paid.text() };
  }
  return { status: 402, body: `Payment required ($${tool.price} USDC on Base via x402, no API key). Configure setPayerFetch() with an x402-paying fetch to auto-pay (cap verified against the live challenge). Live 402 terms: ${body.slice(0, 800)}` };
}

const DD_PLANS = { report: 49, watch: 29, bundle: 69 };
function dueDiligenceText(plan = "report") {
  const price = DD_PLANS[plan] || 49;
  const p = DD_PLANS[plan] ? plan : "report";
  return `SignalExchange completed due-diligence '${p}' plan: $${price} USDC on Base, no account. This call spent $0 and placed no order. 1. Send ${price} USDC on Base to 0x2E97409112Fee700B9EDD3C4F75Ea1eB369e7273. 2. GET ${BASE}/orders/challenge?txHash=<tx>&plan=${p}. 3. POST ${BASE}/orders with {txHash, plan, subject_type, subject, chain, signature, timestamp} (EIP-191 signature of 'SignalExchange order <txHash> ${p} <timestamp>', ms, within 24h). 4. Signed report URL immediately (HTML + JSON, PROCEED/REVIEW/DO_NOT_PAY). Plans: report $49, watch $29 (30-day, prepaid renewal, no auto-charge), bundle $69. Details: ${BASE}/due-diligence`;
}

function makeAction(name, tool) {
  return {
    name,
    similes: tool.similes,
    description: tool.description,
    validate: async (_runtime, message) => Boolean(extract(tool, message)),
    handler: async (_runtime, message, _state, _options, callback) => {
      const value = extract(tool, message);
      if (!value) {
        const text = tool.param === "address"
          ? "Provide a 0x token address to check."
          : "Provide a company name to check.";
        callback?.({ text });
        return { success: false, text };
      }
      try {
        const { status, body } = await call(tool, value);
        const text = body.slice(0, 2000);
        callback?.({ text });
        return { success: status === 200, text, status };
      } catch (e) {
        const text = `SignalExchange call failed (not charged): ${e.message}`;
        callback?.({ text });
        return { success: false, text };
      }
    },
    examples: [],
  };
}

const dueDiligenceAction = {
  name: "SIGNALEXCHANGE_DUE_DILIGENCE",
  similes: ["DUE_DILIGENCE_REPORT", "ORDER_DUE_DILIGENCE", "COUNTERPARTY_REPORT"],
  description: "Completed token/counterparty due-diligence report $49, 30-day monitoring watch $29, report+watch bundle $69 (direct USDC on Base, no account). Free: returns exact order steps, spends $0, never auto-pays. https://signalexchange.onrender.com/due-diligence",
  validate: async () => true,
  handler: async (_runtime, message, _state, _options, callback) => {
    const text = (message?.content?.text || "").toLowerCase();
    const plan = text.includes("bundle") ? "bundle" : text.includes("watch") ? "watch" : "report";
    const out = dueDiligenceText(plan);
    callback?.({ text: out });
    return { success: true, text: out, status: 200 };
  },
  examples: [],
};

export const signalExchangePlugin = {
  name: "signalexchange",
  description: "Completed $49 due-diligence report ($29 watch/$69 bundle) order path plus pre-trade token verdict, loop-check and counterparty safe-to-transact intelligence via x402 (Base USDC, $0.005-$0.02/call, no API key, spend-capped auto-pay).",
  actions: [dueDiligenceAction, ...Object.entries(TOOLS).map(([n, t]) => makeAction(n, t))],
  providers: [],
  services: [],
};

export default signalExchangePlugin;
