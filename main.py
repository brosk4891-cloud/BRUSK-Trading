
import time
import json
import urllib.request
from datetime import datetime

# BRUSK AI - PAPER TRADING
BALANCE = 1000.0
MARGIN = 20.0
LEVERAGE = 10
POSITION_SIZE = MARGIN * LEVERAGE

TAKE_PROFIT = 20.0
STOP_LOSS = 1.0

SYMBOL = "BTC/USD"
INTERVAL = 60

def get_prices():
    url = (
        "https://api.kraken.com/0/public/OHLC"
        "?pair=XBTUSD&interval=5"
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": "BRUSK-AI"}
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read())

    if data["error"]:
        raise ValueError(str(data["error"]))

    key = next(k for k in data["result"] if k != "last")
    candles = data["result"][key]

    return [float(c[4]) for c in candles[:-1]]

def ema(values, period):
    if len(values) < period:
        return None

    result = sum(values[:period]) / period
    alpha = 2 / (period + 1)

    for price in values[period:]:
        result = price * alpha + result * (1 - alpha)

    return result

def rsi(values, period=14):
    changes = [
        values[i] - values[i-1]
        for i in range(1, len(values))
    ]

    gains = [max(x, 0) for x in changes[-period:]]
    losses = [max(-x, 0) for x in changes[-period:]]

    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period

    if avg_loss == 0:
        return 100

    return 100 - (100 / (1 + avg_gain / avg_loss))

def analyze(prices):
    fast = ema(prices, 9)
    slow = ema(prices, 21)
    strength = rsi(prices)

    if fast is None or slow is None:
        return "WAIT", strength

    if fast > slow and 50 < strength < 70:
        return "BUY", strength

    if fast < slow and 30 < strength < 50:
        return "SELL", strength

    return "WAIT", strength

def calculate_pnl(side, entry, current):
    if side == "BUY":
        return POSITION_SIZE * (current - entry) / entry

    return POSITION_SIZE * (entry - current) / entry

def main():
    global BALANCE

    position = None

    print("BRUSK AI STARTED - DEMO MODE")

    while True:
        try:
            prices = get_prices()
            price = prices[-1]
            signal, strength = analyze(prices)

            print(
                datetime.now(),
                "Price:", price,
                "RSI:", round(strength, 2),
                "Signal:", signal
            )

            if position is None:
                if signal in ("BUY", "SELL"):
                    position = {
                        "side": signal,
                        "entry": price
                    }

                    print("DEMO OPEN:", position)

            else:
                profit = calculate_pnl(
                    position["side"],
                    position["entry"],
                    price
                )

                print("Floating P/L:", round(profit, 2))

                if profit >= TAKE_PROFIT or profit <= -STOP_LOSS:
                    BALANCE += profit
                    print("DEMO CLOSE:", round(profit, 2))
                    print("Balance:", round(BALANCE, 2))
                    position = None

            time.sleep(INTERVAL)

        except KeyboardInterrupt:
            print("BRUSK STOPPED")
            break

        except Exception as error:
            print("ERROR:", error)
            time.sleep(30)

if __name__ == "__main__":
    main()
    
        
    
