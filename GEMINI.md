# TRADER Workspace Rules (EGX / Thndr EGP)

- **Always use the `trader-*` skills** (`trader-alerts`, `trader-screener`, `trader-budget`, `trader-risk`, `trader-broker`, `trader-rebalance`, `trader-tax`) under `C:\Users\HAZEM_SAKR\.gemini\config\skills\trader-*` for any market clock, quote, alert, screening, position sizing, risk check, order ticket, rebalancing, or lot/P&L task in this workspace.
- **Read each relevant `SKILL.md` before running it**, and store all config, targets, prices, portfolio, orders, and state files under `trader/` (`trader/config.json` defaults to `market: "egx"`, `currency: "EGP"`, `broker: "thndr"`, `fractional: false`).
- **Enforce all order safety gates**: every proposed order must pass `trader-risk` (`check.py`) today and receive an explicit per-order `"yes"` via `trader-broker` (`ticket.py approve`) before manual entry in Thndr. Never invent prices, fills, or financial/tax advice.
- **Skip US/SEC-only skills** (`trader-analyst`, `trader-copycat`, `trader-pelosi`, `trader-news`) for EGX `.CA` stocks unless the user explicitly asks about US-listed stocks.
- **EGX caveats**: `trader-alerts` EGX clock omits movable Islamic/Coptic holidays and Ramadan shortened hours (verify on `egx.com.eg`), and `trader-tax` (`lots.py`) performs EGP cost-basis/P&L arithmetic only—ignore US 1-year term and wash-sale rules for EGX taxes.
