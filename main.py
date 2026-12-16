
import time
import json
import urllib.request
from datetime import datetime

BALANCE = 1000.0
COIN = 0.0
ENTRY_PRICE = 0.0


def get_prices():
    url = "https://api.kraken.com/0/public/OHLC?pair=XBTUSD&interval=1"

    req = urllib.request.Request(
        url, headers={"User-Agent": "BRUSK-Trading"}
    )

    with urllib.request.urlopen(req, timeout=15) as response:
        data = json.loads(response.read())

    if data.get("error"):
        raise RuntimeError(str(data["error"]))

    result = data["result"]
    pair_key = next(k for k in result if k != "last")
    candles = result[pair_key]

    return [float(candle[4]) for candle in candles[-101:-1]]
    

def ema(values, period):
    result = values[0]
    multiplier = 2 / (period + 1)
    for price in values[1:]:
        result = price * multiplier + result * (1 - multiplier)
    return result

def rsi(values, period=14):
    changes = [values[i] - values[i-1]
               for i in range(1, len(values))]
    gains = [max(x, 0) for x in changes[-period:]]
    losses = [max(-x, 0) for x in changes[-period:]]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100
    return 100 - (100 / (1 + avg_gain / avg_loss))

print("BRUSK TRADING BOT STARTED")
print("DEMO MODE - NO REAL TRADES")

while True:
    try:
        prices = get_prices()
        price = prices[-1]
        fast = ema(prices, 9)
        slow = ema(prices, 21)
        strength = rsi(prices)

        print("\n", datetime.now())
        print("BTC:", price)
        print("EMA 9:", round(fast, 2))
        print("EMA 21:", round(slow, 2))
        print("RSI:", round(strength, 2))

        if COIN == 0 and fast > slow and 50 < strength < 70:
            investment = BALANCE * 0.20
            if investment > 0:
                COIN = investment / price
                BALANCE -= investment
                ENTRY_PRICE = price
                print("DEMO BUY SIGNAL")

        elif COIN > 0:
            change = (price - ENTRY_PRICE) / ENTRY_PRICE

            if change <= -0.015 or change >= 0.03 or fast < slow:
                BALANCE += COIN * price
                COIN = 0
                ENTRY_PRICE = 0
                print("DEMO SELL SIGNAL")

        total = BALANCE + COIN * price
        print("Cash:", round(BALANCE, 2))
        print("Total demo balance:", round(total, 2))

        time.sleep(60)

    except Exception as error:
        print("ERROR:", error)
        time.sleep(30)
        
