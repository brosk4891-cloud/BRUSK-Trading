
import json
import os
import time
import urllib.request
from datetime import datetime, date

STATE_FILE = "state.json"
START_BALANCE = 100.0
MAX_TRADES = 10
TRADE_SIZE = 20.0
STOP_LOSS = 0.02
TAKE_PROFIT = 0.07
FEE_RATE = 0.001

def load_state():
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {
        "balance": START_BALANCE,
        "coin": 0.0,
        "entry": 0.0,
        "trades": 0,
        "wins": 0,
        "losses": 0,
        "day": str(date.today()),
        "daily_start": START_BALANCE,
        "history": []
    }

state = load_state()

def save():
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2)

def get_prices():
    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1"
    req = urllib.request.Request(url, headers={"User-Agent": "BRUSK"})
    with urllib.request.urlopen(req, timeout=15) as r:
        data = json.loads(r.read())
    if data["error"]:
        raise RuntimeError(str(data["error"]))
    key = next(k for k in data["result"] if k != "last")
    return [float(x[4]) for x in data["result"][key][-101:-1]]

def ema(values, period):
    result = values[0]
    multiplier = 2 / (period + 1)
    for p in values[1:]:
        result = p * multiplier + result * (1 - multiplier)
    return result

def rsi(values, period=14):
    changes = [values[i] - values[i-1] for i in range(1, len(values))]
    gains = [max(x, 0) for x in changes[-period:]]
    losses = [max(-x, 0) for x in changes[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100
    if avg_gain == 0:
        return 0
    return 100 - 100 / (1 + avg_gain / avg_loss)

def close_trade(price):
    quantity = state["coin"]
    gross = quantity * price
    fee = gross * FEE_RATE
    proceeds = gross - fee
    cost = state["entry_cost"]
    profit = proceeds - cost

    state["balance"] += proceeds
    state["coin"] = 0
    state["entry"] = 0
    state["entry_cost"] = 0

    if profit > 0:
        state["wins"] += 1
    else:
        state["losses"] += 1

    state["history"].append({
        "time": str(datetime.utcnow()),
        "sell": price,
        "profit": round(profit, 2)
    })
    print("CLOSED | Profit:", round(profit, 2))

def run():
    if state["day"] != str(date.today()):
        state["day"] = str(date.today())
        state["daily_start"] = state["balance"]
        state["trades"] = 0

    prices = get_prices()
    price = prices[-1]
    fast = ema(prices, 9)
    slow = ema(prices, 21)
    strength = rsi(prices)

    equity = state["balance"] + state["coin"] * price
    daily_loss = (state["daily_start"] - equity) / state["daily_start"]

    print("\nBRUSK |", datetime.utcnow())
    print("BTC:", price, "RSI:", round(strength, 2))
    print("Equity:", round(equity, 2))
    print("Trades:", state["trades"], "/", MAX_TRADES)

    if daily_loss >= 0.05:
        print("DAILY LOSS LIMIT - STOPPING")
        save()
        return False

    if state["coin"] > 0:
        change = price / state["entry"] - 1
        if change <= -STOP_LOSS or change >= TAKE_PROFIT or fast < slow:
            close_trade(price)

    elif state["trades"] < MAX_TRADES:
        if fast > slow and 50 < strength < 70:
            investment = min(TRADE_SIZE, state["balance"])
            if investment > 0:
                fee = investment * FEE_RATE
                quantity = (investment - fee) / price
                state["balance"] -= investment
                state["coin"] = quantity
                state["entry"] = price
                state["entry_cost"] = investment
                state["trades"] += 1
                print("DEMO BUY:", price)

    save()
    return True

print("BRUSK TRADING - DEMO ONLY")

while True:
    try:
        if not run():
            break
        time.sleep(60)
    except Exception as e:
        print("ERROR:", e)
        time.sleep(30)
    
