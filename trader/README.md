# EGX / Thndr Workflow (EGP)

Workspace files live under `trader/`. Before using real money, set your real `budget` (in EGP) in `trader/config.json`, edit `trader/targets.json` to your own EGX tickers/weights, and switch `"paper": false` when ready for live tracking. (`max_order_usd` and `min_order_usd` keep their field names for script compatibility, but represent EGP amounts when `"currency": "EGP"`.)

## Daily Commands (PowerShell from `TRADER/`)

```powershell
$SKILLS = "$env:USERPROFILE\.gemini\config\skills"

# 1. EGX market clock (Cairo time, Sun-Thu 10:00-14:30) and live delayed Yahoo quotes (.CA)
python3 "$SKILLS\trader-alerts\alerts.py" clock
python3 "$SKILLS\trader-alerts\alerts.py" quote --holdings --write

# 2. Optional: screen your own EGX CSV/JSON fundamentals
python3 "$SKILLS\trader-screener\screen.py" my_egx_metrics.csv --rules trader/rules.json --prices trader/prices.json --out trader/shortlist.json

# 3. Size whole-share orders in EGP
python3 "$SKILLS\trader-budget\size.py" --write

# 4. Run pre-trade risk checks
python3 "$SKILLS\trader-risk\check.py"

# 5. Review manual Thndr tickets, approve one at a time, place in Thndr app, and record fill
python3 "$SKILLS\trader-broker\ticket.py" show
python3 "$SKILLS\trader-broker\ticket.py" approve --index 1 --reply "yes"
python3 "$SKILLS\trader-broker\ticket.py" result --index 1 --status placed --filled-qty <QTY> --filled-price <PRICE>

# 6. Portfolio drift & cost-basis P&L
python3 "$SKILLS\trader-rebalance\rebalance.py"
python3 "$SKILLS\trader-tax\lots.py" report --lots

# 7. Optional: Telegram alerts via your own BotFather bot (env vars only, never in chat/files)
setx TELEGRAM_BOT_TOKEN "YOUR_BOT_TOKEN"
# Open a new PowerShell window after messaging /start to your bot:
python3 trader/watch_telegram.py --find-chat-id
setx TELEGRAM_CHAT_ID "YOUR_CHAT_ID"
# Open a new PowerShell window, then test and watch:
python3 trader/watch_telegram.py --test
python3 trader/watch_telegram.py
```

Notes:
- `alerts.py` checks fixed Egyptian holidays and Sun-Thu hours; verify movable Islamic/Coptic holidays and Ramadan hours on `egx.com.eg`.
- `lots.py` tracks cost basis and realized/unrealized P&L in EGP; ignore US 1-year term and wash-sale messages for EGX tax rules.
- `trader-analyst`, `trader-copycat`, `trader-pelosi`, and `trader-news` are US/SEC-only and do not cover EGX.
