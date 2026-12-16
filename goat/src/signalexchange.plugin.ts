import { PluginBase } from "@goat-sdk/core";
import { SignalExchangeService, SignalExchangeServiceOptions } from "./signalexchange.service";

export type SignalExchangePluginOptions = SignalExchangeServiceOptions;

export class SignalExchangePlugin extends PluginBase {
    constructor(opts: SignalExchangePluginOptions = {}) {
        super("signalexchange", [new SignalExchangeService(opts)]);
    }

    // Payment settles in USDC on Base (eip155:8453) via x402, independent of
    // the agent wallet's chain, so the plugin supports every chain.
    supportsChain = () => true;
}

export function signalexchange(options: SignalExchangePluginOptions = {}) {
    return new SignalExchangePlugin(options);
}
