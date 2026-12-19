#!/usr/bin/env node
// SignalExchange MCP server (stdio, zero dependencies).
// Exposes SignalExchange products as MCP tools (remote /mcp exposes all). Payment: if the user
// sets SIGNALEXCHANGE_PRIVATE_KEY and installs @x402/fetch + @x402/evm, calls
// are paid automatically from the USER's wallet. Without it, tools return the
// live 402 payment terms so the agent/user can pay through their own x402
// client. Never hardcode a key. MIT.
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
  ['us_weather_forecast', '/v1/weather', '$0.001', 'US NWS hourly weather forecast next 24h by latitude/longitude.', ['lat', 'lon']],
];

async function paidFetch(url) {
  const key = process.env.SIGNALEXCHANGE_PRIVATE_KEY;
  if (key) {
    try {
      const { wrapFetchWithPayment, x402Client } = await import('@x402/fetch');
      const { ExactEvmScheme } = await import('@x402/evm');
      const { privateKeyToAccount } = await import('viem/accounts');
      const client = new x402Client().register('eip155:8453', new ExactEvmScheme(privateKeyToAccount(key)));
      return wrapFetchWithPayment(fetch, client)(url);
    } catch (e) {
      return { status: 0, text: async () => `Payment client unavailable (${e.message}). Install @x402/fetch @x402/evm viem, or pay the 402 terms with your own x402 client.` };
    }
  }
  return fetch(url);
}

async function callTool(name, args = {}) {
  const tool = TOOLS.find(t => t[0] === name);
  if (!tool) throw new Error(`Unknown tool ${name}`);
  const qs = new URLSearchParams(Object.fromEntries(Object.entries(args).map(([k, v]) => [k, String(v)])));
  const res = await paidFetch(`${BASE}${tool[1]}?${qs}`);
  const text = await res.text();
  if (res.status === 402) {
    return `Payment required (${tool[2]} USDC on Base via x402). Set SIGNALEXCHANGE_PRIVATE_KEY (your own wallet) with @x402/fetch installed for automatic payment, or pay these terms with your x402 client:\n${text}`;
  }
  return text;
}

const rl = createInterface({ input: process.stdin });
rl.on('line', async (line) => {
  let msg; try { msg = JSON.parse(line); } catch { return; }
  const reply = (result) => process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, result }) + '\n');
  try {
    if (msg.method === 'initialize') reply({ protocolVersion: '2024-11-05', capabilities: { tools: {} }, serverInfo: { name: 'signalexchange', version: '0.1.0' } });
    else if (msg.method === 'tools/list') reply({ tools: TOOLS.map(([name, , price, description, params]) => ({ name, description: `${description} Price ${price} USDC/request (x402, Base).`, inputSchema: { type: 'object', properties: Object.fromEntries(params.map(p => [p, { type: 'string' }])), required: params } })) });
    else if (msg.method === 'tools/call') reply({ content: [{ type: 'text', text: await callTool(msg.params.name, msg.params.arguments) }] });
    else if (msg.id !== undefined) process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, error: { code: -32601, message: 'Method not found' } }) + '\n');
  } catch (e) {
    process.stdout.write(JSON.stringify({ jsonrpc: '2.0', id: msg.id, error: { code: -32000, message: e.message } }) + '\n');
  }
});
