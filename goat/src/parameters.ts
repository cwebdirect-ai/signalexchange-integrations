import { createToolParameters } from "@goat-sdk/core";
import { z } from "zod";

export class TokenVerdictParameters extends createToolParameters(
    z.object({
        address: z
            .string()
            .regex(/^0x[0-9a-fA-F]{40}$/)
            .describe("Base (eip155:8453) ERC-20 contract address to check before buying/trading/accepting it."),
    }),
) {}

export class SafeToTransactParameters extends createToolParameters(
    z.object({
        name: z
            .string()
            .min(1)
            .describe("Company/counterparty name to check before paying or signing with them, e.g. 'Apple Inc'."),
    }),
) {}

export class LoopCheckParameters extends createToolParameters(
    z.object({
        address: z
            .string()
            .regex(/^0x[0-9a-fA-F]{40}$/)
            .describe("Base (eip155:8453) ERC-20 contract address being held or watched."),
        since: z
            .string()
            .optional()
            .describe(
                "ISO timestamp of the last check, e.g. 2026-12-14T00:00:00Z. The change report covers verdict history since this time (history accumulates from 2026-12-14).",
            ),
    }),
) {}
