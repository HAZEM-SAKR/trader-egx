#!/usr/bin/env python3
"""Self-check for EGX / Thndr (EGP) adaptations across trader-* skill scripts."""

import datetime
import importlib.util
import os
import sys

SKILLS = os.path.join(os.path.expanduser("~"), ".gemini", "config", "skills")


def load(rel):
    path = os.path.join(SKILLS, rel)
    spec = importlib.util.spec_from_file_location(os.path.basename(rel)[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


alerts = load(os.path.join("trader-alerts", "alerts.py"))
size = load(os.path.join("trader-budget", "size.py"))
check = load(os.path.join("trader-risk", "check.py"))
rebalance = load(os.path.join("trader-rebalance", "rebalance.py"))
ticket = load(os.path.join("trader-broker", "ticket.py"))
screen = load(os.path.join("trader-screener", "screen.py"))
lots = load(os.path.join("trader-tax", "lots.py"))

# 1. Yahoo URL preserves .CA while mapping 1-letter share classes like BRK.B -> BRK-B
assert alerts.yahoo_url("COMI.CA").endswith("/COMI.CA?range=1d&interval=1d")
assert alerts.yahoo_url("BRK.B").endswith("/BRK-B?range=1d&interval=1d")

# 2. EGX clock (Cairo Sun-Thu 10:00-14:30) + Egypt DST + NYSE regression
fri = datetime.datetime(2026, 12, 11, 10, 0)
st_fri = alerts.market_status(fri, "egx")
assert not st_fri["open"] and st_fri["reason"] == "weekend"

sun_open = datetime.datetime(2026, 12, 13, 9, 0)  # 11:00 Cairo winter (UTC+2)
st_open = alerts.market_status(sun_open, "egx")
assert st_open["open"] and st_open["reason"] == "regular session"

sun_closed = datetime.datetime(2026, 12, 13, 13, 0)  # 15:00 Cairo winter (UTC+2)
st_closed = alerts.market_status(sun_closed, "egx")
assert not st_closed["open"] and st_closed["reason"] == "after the close"

summer_open = datetime.datetime(2026, 7, 5, 7, 30)  # 10:30 Cairo summer DST (UTC+3)
assert alerts.market_status(summer_open, "egx")["open"]

nyse_open = datetime.datetime(2026, 12, 14, 15, 0)  # Mon 10:00 NY EST
assert alerts.market_status(nyse_open, "nyse")["open"]

# 3. Screener strips EGP prefix
assert screen.to_number("EGP 95.50") == 95.5

# 4. Ticket parse_yes supports 8-char .CA symbols and rejects wrong symbols
order_ekhoa = {"symbol": "EKHOA.CA", "side": "buy", "qty": "10", "type": "market", "time_in_force": "day"}
assert ticket.parse_yes("yes buy EKHOA.CA", order_ekhoa, ["EKHOA.CA", "COMI.CA"])[0] is True
assert ticket.parse_yes("yes buy COMI.CA", order_ekhoa, ["EKHOA.CA", "COMI.CA"])[0] is False

# 5. End-to-end EGP sizing, risk, rebalance, ticket rendering, and tax formatting
cfg = {
    "market": "egx", "currency": "EGP", "broker": "thndr",
    "budget": 50000, "cash_buffer_pct": 10, "max_position_pct": 25,
    "max_order_usd": 20000, "min_order_usd": 500, "max_orders_per_day": 10,
    "rebalance_band_pct": 5, "fractional": False, "paper": True, "blocked": [],
}
weights = [{"ticker": "COMI.CA", "name": "CIB", "weight": 50.0}, {"ticker": "TMGH.CA", "name": "TMG", "weight": 50.0}]
prices = {"COMI.CA": 100.0, "TMGH.CA": 60.0}

sized = size.size(weights, cfg, prices=prices, whole=True)
assert sized["currency"] == "EGP"
orders = size.orders_from(sized)
assert all("qty" in o and "notional" not in o for o in orders)
assert "EGP " in size.report(sized, orders)

risk_res = check.check(orders, cfg, prices=prices, today="2026-12-08")
assert risk_res["pass"] == 2 and risk_res["block"] == 0 and risk_res["currency"] == "EGP"
assert "EGP " in check.report(risk_res)

text, ready = ticket.render(orders[0], 1, len(orders), cfg, risk_res, {"orders": []}, "2026-12-08")
assert ready and "Thndr (manual)" in text and "place_stock_order" not in text

pf = {"cash": 40000.0, "positions": [{"ticker": "COMI.CA", "shares": 100, "lots": [{"id": "COMI.CA-1", "date": "2026-12-08", "shares": 100, "cost": 10000.0}]}]}
reb = rebalance.plan(pf, prices, {"COMI.CA": 50.0, "TMGH.CA": 50.0}, cfg)
assert reb["currency"] == "EGP" and any(o["symbol"] == "TMGH.CA" for o in reb["orders"])
assert "EGP " in rebalance.report(reb)
assert lots.money(1250.5, "EGP") == "EGP 1,250.50"

# 6. Telegram watcher helpers
tg_spec = importlib.util.spec_from_file_location("watch_telegram", os.path.join(os.path.dirname(__file__), "watch_telegram.py"))
tg = importlib.util.module_from_spec(tg_spec)
tg_spec.loader.exec_module(tg)

import json as _json
assert _json.loads(tg.build_send_payload("123456789", "COMI hit 122.30").decode("utf-8")) == {"chat_id": "123456789", "text": "COMI hit 122.30"}
assert tg.extract_chat_ids({"ok": True, "result": [{"message": {"chat": {"id": 987654321, "username": "hazem"}}}]}) == [("987654321", "hazem")]
assert tg.format_rings({"rings": []}) is None
msg = tg.format_rings({"rings": [{"message": "COMI.CA last EGP 122.00 is at or below your below EGP 122.30."}]})
assert "COMI.CA" in msg and "Thndr" in msg

print("ALL EGX SELF-CHECKS PASSED")
