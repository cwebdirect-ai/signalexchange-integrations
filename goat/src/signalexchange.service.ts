import { Tool } from "@goat-sdk/core";
import { x402Client } from "@x402/core/client";
import { ExactEvmScheme } from "@x402/evm/exact/client";
import { wrapFetchWithPayment } from "@x402/fetch";
import { privateKeyToAccount } from "viem/accounts";
import { LoopCheckParameters, SafeToTransactParameters, TokenVerdictParameters } from "./parameters";

export interface SignalExchangeServiceOptions {
    /**
     * EVM private key (0x-prefixed) of a Base wallet holding USDC, used to pay
     * the x402 challenge per request. Defaults to process.env.EVM_PRIVATE_KEY.
     * Not needed when `creditToken` is set.
     */
    privateKey?: `0x${string}`;
    /**
     * Prepaid SignalExchange credit token (from https://signalexchange.onrender.com/checkout).
     * When set, requests redeem credits via the X-Credit-Token header instead of
     * signing an x402 payment.
     */
    creditToken?: string;
    /** API base URL. Defaults to https://signalexchange.onrender.com */
    baseUrl?: string;
}

const DEFAULT_BASE_URL = "https://signalexchange.onrender.com";
const BASE_NETWORK = "eip155:8453";

/**
 * SignalExchange tools: pay-per-request safety verdicts for autonomous agents.
 * No API key or subscription — each call settles in USDC on Base via x402 v2
 * (or redeems prepaid credits). Failed responses are not charged.
 */
export class SignalExchangeService {
    private readonly baseUrl: string;
    private readonly creditToken?: string;
    private readonly payFetch?: typeof fetch;

    constructor(opts: SignalExchangeServiceOptions = {}) {
        this.baseUrl = (opts.baseUrl ?? DEFAULT_BASE_URL).replace(/\/$/, "");
        this.creditToken = opts.creditToken;

        if (!this.creditToken) {
            const env = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process?.env;
            const privateKey = opts.privateKey ?? (env?.EVM_PRIVATE_KEY as `0x${string}` | undefined);
            if (!privateKey) {
                throw new Error(
                    "SignalExchange plugin: pass `privateKey` (Base wallet holding USDC), set EVM_PRIVATE_KEY, or pass a prepaid `creditToken`.",
                );
            }
            const client = new x402Client();
            client.register(BASE_NETWORK, new ExactEvmScheme(privateKeyToAccount(privateKey)));
            this.payFetch = wrapFetchWithPayment(fetch, client);
        }
    }

    private async get(path: string, query: Record<string, string | undefined>) {
        const url = new URL(`${this.baseUrl}${path}`);
        for (const [key, value] of Object.entries(query)) {
            if (value !== undefined) url.searchParams.set(key, value);
        }
        const response = this.creditToken
            ? await fetch(url, { headers: { "X-Credit-Token": this.creditToken } })
            : await this.payFetch!(url);
        const body = await response.json().catch(() => undefined);
        if (!response.ok) {
            throw new Error(`SignalExchange ${path} failed (${response.status}): ${JSON.stringify(body)}`);
        }
        return body;
    }

    @Tool({
        name: "token_verdict",
        description:
            "Check whether a Base ERC-20 token is safe to buy, trade or accept before transacting ($0.005 USDC on Base via x402, no API key). Returns a proceed/review/avoid verdict and risk score from on-chain evidence: mint/pause/blacklist/tax selectors, proxy/owner state, holder concentration, transfer simulation, and derived DEX liquidity/price/volume bands. Evidence only, not investment advice.",
    })
    async tokenVerdict(parameters: TokenVerdictParameters) {
        return this.get("/v1/token-verdict", { address: parameters.address });
    }

    @Tool({
        name: "safe_to_transact",
        description:
            "Check whether a company/counterparty is safe to pay before sending money or signing ($0.05 USDC on Base via x402, no API key). Returns a proceed/review/avoid recommendation and risk score from LEI identity, OFAC sanctions screening, and federal-awards evidence. Evidence only, not a compliance guarantee.",
    })
    async safeToTransact(parameters: SafeToTransactParameters) {
        return this.get("/v1/safe-to-transact", { name: parameters.name });
    }

    @Tool({
        name: "loop_check",
        description:
            "Check what changed on a held/watched Base token since the last check ($0.012 USDC on Base via x402, one settlement, no API key). Returns the current verdict plus a proprietary verdict-history change report, derived market-context bands, and Base gas timing. Poll every 1-6 hours while holding; alert on verdict changes, liquidity drops, or owner/mint/pause/blacklist/proxy flag flips.",
    })
    async loopCheck(parameters: LoopCheckParameters) {
        return this.get("/v1/loop-check", { address: parameters.address, since: parameters.since });
    }
}
