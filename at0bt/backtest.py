"""A long-only, one-position backtester with honest defaults.

A strategy is a function `signals(candles) -> list` of +1 (be long), 0 (be flat) or None (keep the current state),
one per bar, decided on that bar's CLOSE. Fills:
  * "next_open" (default): the order fills at the next bar's open - you cannot trade a close you have not seen yet;
  * "close": fills at the signal bar's close (the optimistic chart version; use it only to replicate a claim).
Costs are charged per side as a fraction (fee + slippage), on entry and on exit.
"""
from dataclasses import dataclass, field


@dataclass
class Trade:
    entry_i: int
    exit_i: int
    entry_px: float
    exit_px: float
    ret: float          # net of costs on both sides


@dataclass
class Result:
    equity: list                      # one value per bar from `start`, equity[0] = 1.0
    trades: list = field(default_factory=list)
    open_trade: object = None         # (entry_i, entry_px) if still long at the end (marked at the last close)
    exposure: float = 0.0             # share of bars spent long


def run(c, signals, start=0, end=None, cost=0.0015, fill="next_open"):
    """Backtest bars start..end (inclusive). `cost` per side (default 0.10% fee + 0.05% slippage)."""
    if fill not in ("next_open", "close"):
        raise ValueError("fill must be 'next_open' or 'close'")
    end = len(c) - 1 if end is None else end
    sig = signals(c) if callable(signals) else signals
    eq, curve, trades, pos, pend, long_bars = 1.0, [1.0], [], None, None, 0
    for i in range(start + 1, end + 1):
        if pend == "buy":                                     # fill at today's open, then ride to the close
            pos, pend = (i, c.open[i]), None
            eq *= (1 - cost) * c.close[i] / c.open[i]
        elif pend == "sell":
            eq *= c.open[i] / c.close[i - 1] * (1 - cost)
            trades.append(Trade(pos[0], i, pos[1], c.open[i], c.open[i] / pos[1] * (1 - cost) ** 2 - 1))
            pos = pend = None
        elif pos:
            eq *= c.close[i] / c.close[i - 1]
        want = sig[i]
        if want is not None:
            if fill == "close":
                if want > 0 and not pos:
                    eq *= 1 - cost
                    pos = (i, c.close[i])
                elif want <= 0 and pos:
                    eq *= 1 - cost
                    trades.append(Trade(pos[0], i, pos[1], c.close[i], c.close[i] / pos[1] * (1 - cost) ** 2 - 1))
                    pos = None
            elif i < end:
                if want > 0 and not pos and not pend:
                    pend = "buy"
                elif want <= 0 and pos:
                    pend = "sell"
        long_bars += 1 if pos else 0
        curve.append(eq)
    return Result(curve, trades, pos, long_bars / max(1, end - start))


def buy_and_hold(c, start=0, end=None):
    end = len(c) - 1 if end is None else end
    return [c.close[i] / c.close[start] for i in range(start, end + 1)]
