#!/usr/bin/env node
// SignalExchange MCP server (stdio, zero dependencies).
// Completed work first: the free due_diligence_report tool returns the exact
// order path for the $49 due-diligence report / $29 30-day watch / $69 bundle
// (direct USDC on Base, no account; https://signalexchange.onrender.com/due-diligence)
// and spends $0 -- ordering is a deliberate buyer action, never auto-paid.
// Per-request tools: if the user sets SIGNALEXCHANGE_PRIVATE_KEY and installs
// @x402/fetch + @x402/evm, calls are paid automatically from the USER's wallet
// only after the live 402 challenge is verified (Base USDC, cheapest option)
// at or below SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25). Without a key,
// tools return the live 402 terms to pay through your own x402 client.
// Never hardcode a key. MIT.
import { createInterface } from 'node:readline';

const BASE = process.env.SIGNALEXCHANGE_BASE_URL || 'https://signalexchange.onrender.com';
const TOOLS = [
  ['sec_8k_material_events', '/v1/breaking-events', '$0.01', 'SEC 8-K material corporate events by CIK since a filing date (M&A, executive change, earnings, agreements).', ['cik', 'since']],
  ['sec_company_due_diligence', '/v1/company-diligence', '$0.03', 'Company due diligence on a US SEC filer by CIK: profile, filings, annual GAAP facts.', ['cik']],
  ['portfolio_8k_event_monitoring', '/v1/portfolio-risk', '$0.03', 'Monitor up to three SEC issuers for flagged 8-K material events since a date.', ['ciks', 'since']],
  ['sec_form4_insider_trades', '/v1/insider-trades', '$0.01', 'SEC Form 4 insider purchases/sales by CIK: shares, price, role, date, EDGAR links.', ['cik']],
  ['sec_company_filings_events', '/v1/company-events', '$0.01', 'Recent SEC filings and classified 8-K items by CIK with EDGAR links.', ['cik']],
  ['sec_company_profile', '/v1/company-intel', '$0.03', 'SEC company profile by CIK: name, tickers, industry, recent filings.', ['cik']],
  ['website_intelligence', '/v1/website-intel', '$0.002', 'Website HTTPS status, latency, TLS expiry, headers by domain.', ['domain']],
  ['token_watch', '/v1/token-watch', '$0.01', 'Token Watch loop: current Base token verdict + proprietary verdict history since 2026-12-14 + material-change report since last check (since=ISO timestamp). Poll every 1-6 hours.', ['address']],
  ['loop_check', '/v1/loop-check', '$0.012', 'Loop Check bundle in one call/settlement: token-watch verdict history + change report (since=ISO timestamp), market-context bands and Base gas timing. Poll every 1-6 hours.', ['address']],
  ['token_verdict', '/v1/token-verdict', '$0.005', 'Base token safety verdict: risk score, grade, contract-control, sampled holders, transfer simulation, derived liquidity bands; transfer tax not measured.', ['address']],
  ['safe_to_transact', '/v1/safe-to-transact', '$0.02', 'Counterparty safe-to-transact verdict before paying an unfamiliar company (LEI + OFAC + federal awards). Payee-check job: add wallet_activity for $0.03/run PAY/REVIEW/DO_NOT_PAY.', ['name']],
  ['sanctions_batch', '/v1/sanctions-batch', '$0.01', 'Batch OFAC SDN screening, up to 10 names comma-separated.', ['names']],
  ['perp_funding', '/v1/perp-funding', '$0.005', 'Perp funding extremes / crowded positioning (GMX-derived bands); symbol=ALL or e.g. BTC.', ['symbol']],
  ['token_price', '/v1/token-price', '$0.002', 'Base token price/liquidity/volume loop primitive.', ['address']],
  ['whale_transfers', '/v1/whale-transfers', '$0.01', 'Large USDC whale flow on Base above min USD.', ['min']],
  ['gas_network', '/v1/gas-network', '$0.002', 'Gas/base-fee timing before a transaction; chain=base.', ['chain']],
  ['wallet_activity', '/v1/wallet-activity', '$0.01', 'Wallet balances/activity before trusting an address.', ['address']],
  ['us_weather_forecast', '/v1/weather', '$0.001', 'US NWS hourly weather forecast next 24h by latitude/longitude.', ['lat', 'lon']],
];

const MAX_PRICE_USDC = (() => {
  const v = Number(process.env.SIGNALEXCHANGE_MAX_PRICE_USDC ?? '0.25');
  return Number.isFinite(v) && v >= 0 ? v : 0.25;
})();
const BASE_NETWORKS = new Set(['eip155:8453', 'base', 'base-mainnet']);

function cheapestBaseOptionUsdc(challengeText) {
  let accepts;
  try { accepts = JSON.parse(challengeText).accepts || []; } catch { return null; }
  const prices = [];
  for (const o of accepts) {
    if (!o || !BASE_NETWORKS.has(String(o.network || '').toLowerCase())) continue;
    const atomic = Number(o.amount ?? o.maxAmountRequired);
    if (Number.isFinite(atomic)) prices.push(atomic / 1_000_000);
  }
  return prices.length ? Math.min(...prices) : null;
}

async function payingFetch(url, key) {
  const { wrapFetchWithPayment, x402Client } = await import('@x402/fetch');
  const { ExactEvmScheme } = await import('@x402/evm');
  const { privateKeyToAccount } = await import('viem/accounts');
  const client = new x402Client().register('eip155:8453', new ExactEvmScheme(privateKeyToAccount(key)));
  return wrapFetchWithPayment(fetch, client)(url);
}

const DD_PLANS = { report: 49, watch: 29, bundle: 69 };
function dueDiligence(plan = 'report') {
  const price = DD_PLANS[plan];
  if (!price) return `Unknown plan '${plan}'. Plans: report $49, watch $29 (30-day monitoring, prepaid renewal, no auto-charge), bundle $69. Order: ${BASE}/due-diligence`;
  return [
    `SignalExchange completed due-diligence '${plan}' plan: $${price} USDC on Base, no account. This call spent $0 and placed no order.`,
    `1. Send ${price} USDC on Base to 0x2E97409112Fee700B9EDD3C4F75Ea1eB369e7273.`,
    `2. GET ${BASE}/orders/challenge?txHash=<tx>&plan=${plan} for the exact signing message.`,
    `3. POST ${BASE}/orders with JSON {txHash, plan, subject_type, subject, chain, signature, timestamp}; signature is the payer wallet's EIP-191 signature of 'SignalExchange order <txHash> ${plan} <timestamp>' (ms, within 24h).`,
    '4. Receive a signed report URL immediately (HTML + JSON, PROCEED / REVIEW / DO_NOT_PAY verdict, source links, explicit limitations). Subjects: token/wallet (0x or Solana), counterparty (legal name), website (hostname/URL). Chains: base, ethereum, arbitrum, polygon, bnb, solana.',
    `Details/free sample shapes: ${BASE}/due-diligence and ${BASE}/sample. Evidence-based assessment, not investment advice or a compliance determination.`,
  ].join('\n');
}

async function callTool(name, args = {}) {
  if (name === 'due_diligence_report') return dueDiligence(args.plan || 'report');
  const tool = TOOLS.find(t => t[0] === name);
  if (!tool) throw new Error(`Unknown tool ${name}`);
  const url = `${BASE}${tool[1]}?${new URLSearchParams(Object.fromEntries(Object.entries(args).map(([k, v]) => [k, String(v)])))}`;
  const unpaid = await fetch(url);
  const text = await unpaid.text();
  if (unpaid.status !== 402) return text;
  const key = process.env.SIGNALEXCHANGE_PRIVATE_KEY;
  if (!key) {
    return `Payment required (${tool[2]} USDC on Base via x402). No payment was made. Set SIGNALEXCHANGE_PRIVATE_KEY (your own wallet) with @x402/fetch installed for automatic payment up to SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25), or pay these terms with your x402 client:\n${text}`;
  }
  // Spend guard: verify the live challenge before signing anything.
  const price = cheapestBaseOptionUsdc(text);
  if (price === null) return `Refusing to auto-pay: could not verify a Base USDC price in the 402 challenge. No payment was made. Terms:\n${text}`;
  if (price > MAX_PRICE_USDC) return `Refusing to auto-pay: live price $${price} USDC exceeds SIGNALEXCHANGE_MAX_PRICE_USDC=$${MAX_PRICE_USDC}. No payment was made. Raise the cap explicitly if this purchase is intended.`;
  try {
    const paid = await payingFetch(url, key);
    const paidText = await paid.text();
    if (paid.status === 402) return `Payment was attempted but the endpoint still returned 402 (check wallet USDC balance on Base). Terms:\n${paidText}`;
    return paidText;
  } catch (e) {
    return `Payment client unavailable (${e.message}). No payment was made. Install @x402/fetch @x402/evm viem, or pay these 402 terms with your own x402 client:\n${text}`;
  }
}

const rl = createInterface({ input: process.stdin });
rl.on('line', async (line) => {
  let msg; try { msg = JSON.parse(line); } catch { return; }
  const reply = (result) => process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, result }) + '\n');
  try {
    if (msg.method === 'initialize') reply({ protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'signalexchange', version: '0.1.2' } });
    else if (msg.method === 'tools/list') reply({ tools: [
      { name: 'due_diligence_report', description: 'Completed token/counterparty due-diligence report $49, 30-day monitoring watch $29, report+watch bundle $69 (direct USDC on Base, no account, signed report URL, PROCEED/REVIEW/DO_NOT_PAY). Free to call: returns exact order steps, spends $0, never auto-pays. Order page: https://signalexchange.onrender.com/due-diligence', inputSchema: { type: 'object', properties: { plan: { type: 'string', enum: ['report', 'watch', 'bundle'] } } } },
      ...TOOLS.map(([name, , price, description, params]) => ({ name, description: `${description} Price ${price} USDC/request (x402, Base); auto-pay capped by SIGNALEXCHANGE_MAX_PRICE_USDC (default 0.25).`, inputSchema: { type: 'object', properties: Object.fromEntries(params.map(p => [p, { type: 'string' }])), required: params } })),
    ] });
    else if (msg.method === 'tools/call') reply({ content: [{ type: 'text', text: await callTool(msg.params.name, msg.params.arguments) }] });
    else if (msg.id !== undefined) process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, error: { code: -32601, message: 'Method not found' } }) + '\n');
  } catch (e) {
    process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, error: { code: -32000, message: e.message } }) + '\n');
  }
});
