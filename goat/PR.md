# GOAT SDK PR — prepared files (fork blocked, see below)

Intended PR to [goat-sdk/goat](https://github.com/goat-sdk/goat):

1. Copy this directory to `typescript/packages/plugins/signalexchange/`
   (excluding this `PR.md`), i.e. `package.json`, `tsconfig.json`,
   `tsup.config.ts`, `README.md`, `src/{index,parameters,signalexchange.plugin,signalexchange.service}.ts`.
   Structure mirrors `typescript/packages/plugins/allora` and
   `typescript/docs/3-create-a-plugin.md`.
2. Add changeset `typescript/.changeset/signalexchange-plugin.md`:

   ```md
   ---
   "@goat-sdk/plugin-signalexchange": minor
   ---

   Add SignalExchange plugin: pay-per-request token/counterparty safety
   verdicts (token_verdict $0.005, safe_to_transact $0.05, loop_check $0.012)
   settled in USDC on Base via x402, no API key; prepaid credit tokens also
   supported.
   ```

3. Add root `README.md` plugin-table row (alphabetically, after Rugcheck /
   before SNS):

   ```md
   | SignalExchange | Token/counterparty safety verdicts, pay-per-request via x402 (USDC on Base) | [@goat-sdk/plugin-signalexchange](https://github.com/goat-sdk/goat/tree/main/typescript/packages/plugins/signalexchange) |
   ```

4. Run `pnpm install` in `typescript/` to update the lockfile for the new
   workspace package and its `@x402/*` dependencies, then build/test the
   package.

## Blocker (2026-12-16)

Forking `goat-sdk/goat` via the GitHub MCP connector as `cwebdirect-ai`
failed: `POST https://api.github.com/repos/goat-sdk/goat/forks: 403 Resource
not accessible by integration`. The Muse GitHub App installation does not
cover fork creation on that repo, and no `cwebdirect-ai/goat` fork exists, so
no branch/PR could be opened from this environment. The plugin is published
here under `goat/` ready to copy into a fork; opening the PR only needs a
fork (one click at https://github.com/goat-sdk/goat/fork) plus the steps
above. No endpoint was paid during preparation — only unpaid HTTP 402
challenges were verified ($0.005 / $0.05 / $0.012, USDC on Base
`eip155:8453`).
