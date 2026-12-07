"""Indicators on plain Python lists (no numpy). Each returns a list as long as its input; warm-up values are None
where the indicator is undefined."""
import math


def sma(x, n):
    out, s = [None] * len(x), 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def ema(x, n):
    """Exponential moving average seeded with the first value (the common charting convention)."""
    if not x:
        return []
    k, out = 2 / (n + 1), [float(x[0])]
    for v in x[1:]:
        out.append(out[-1] + k * (v - out[-1]))
    return out


def macd(close, fast=12, slow=26, signal=9):
    """-> (macd line, signal line, histogram)."""
    line = [a - b for a, b in zip(ema(close, fast), ema(close, slow))]
    sig = ema(line, signal)
    return line, sig, [a - b for a, b in zip(line, sig)]


def rsi(close, n=14):
    """Wilder's RSI."""
    out = [None] * len(close)
    if len(close) <= n:
        return out
    gains = [max(close[i] - close[i - 1], 0.0) for i in range(1, n + 1)]
    losses = [max(close[i - 1] - close[i], 0.0) for i in range(1, n + 1)]
    ag, al = sum(gains) / n, sum(losses) / n
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n + 1, len(close)):
        ch = close[i] - close[i - 1]
        ag = (ag * (n - 1) + max(ch, 0.0)) / n
        al = (al * (n - 1) + max(-ch, 0.0)) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def bollinger(close, n=20, k=2.0):
    """-> (middle, upper, lower) with a population standard deviation over n bars."""
    mid, up, lo = sma(close, n), [None] * len(close), [None] * len(close)
    for i in range(n - 1, len(close)):
        w = close[i - n + 1:i + 1]
        sd = math.sqrt(sum((v - mid[i]) ** 2 for v in w) / n)
        up[i], lo[i] = mid[i] + k * sd, mid[i] - k * sd
    return mid, up, lo


def crossed_above(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i] > b[i] and a[i - 1] <= b[i - 1]


def crossed_below(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i] < b[i] and a[i - 1] >= b[i - 1]
