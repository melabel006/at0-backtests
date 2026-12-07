"""Signal functions for the strategies tested on the channel. Each returns +1 / 0 / None per bar (see backtest.py)."""
from . import indicators as ind


def macd_cross(fast=12, slow=26, signal=9):
    """Long when MACD crosses above its signal line, flat when it crosses back below."""
    def f(c):
        line, sig, _ = ind.macd(c.close, fast, slow, signal)
        out = [None] * len(c)
        for i in range(1, len(c)):
            if ind.crossed_above(line, sig, i):
                out[i] = 1
            elif ind.crossed_below(line, sig, i):
                out[i] = 0
        return out
    return f


def rsi_rule(n=14, buy_below=30, sell_above=70):
    """Long when RSI closes below `buy_below`, flat when it closes above `sell_above`."""
    def f(c):
        r = ind.rsi(c.close, n)
        return [None if v is None else (1 if v < buy_below else (0 if v > sell_above else None)) for v in r]
    return f


def bollinger_reversion(n=20, k=2.0, exit_at="middle"):
    """Long when the close drops below the lower band; flat at the middle band (or the upper band)."""
    def f(c):
        mid, up, lo = ind.bollinger(c.close, n, k)
        out = [None] * len(c)
        for i, px in enumerate(c.close):
            if lo[i] is None:
                continue
            target = mid[i] if exit_at == "middle" else up[i]
            out[i] = 1 if px < lo[i] else (0 if px > target else None)
        return out
    return f


def golden_cross(fast=50, slow=200):
    """Long while the fast simple average is above the slow one."""
    def f(c):
        a, b = ind.sma(c.close, fast), ind.sma(c.close, slow)
        return [None if b[i] is None else (1 if a[i] > b[i] else 0) for i in range(len(c))]
    return f


def buy_the_dip(drop=0.10, lookback=30, hold_days=30):
    """Buy after the close falls `drop` below its `lookback`-day high; sell `hold_days` later."""
    def f(c):
        out, until = [None] * len(c), -1
        for i in range(lookback, len(c)):
            hi = max(c.close[i - lookback:i + 1])
            if i == until:
                out[i] = 0
            if i > until and c.close[i] <= hi * (1 - drop):
                out[i], until = 1, i + hold_days
        return out
    return f
