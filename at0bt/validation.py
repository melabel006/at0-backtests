"""Validation checks used in the videos: is the result skill, luck or tuning?

  shuffled_calendar  keep the strategy's trade count, trade lengths and gaps, shuffle their order: how often does a
                     random calendar that is in the market exactly as much do as well? (the "luck check")
  coin_flips         N strategies that go long or flat on a coin flip each bar: how good is the luckiest one?
  tuning_trap        pick the best parameter set on the first half, then see where it ranks on the second half
  block_bootstrap    resample blocks of returns to get a spread for any statistic
"""
import random

from . import backtest as bt
from . import metrics


def shuffled_calendar(c, trades, start, draws=20000, seed=42):
    """-> (share of shuffled calendars with a total return >= the strategy's hold-only return, list of draws).
    Uses close-to-close holding periods of the given trades (no costs), so compare it with a cost-free chart run."""
    if not trades:
        return float("nan"), []
    end = len(c) - 1
    segs = [t.exit_i - t.entry_i for t in trades]
    gaps = [trades[0].entry_i - start] + [trades[k + 1].entry_i - trades[k].exit_i for k in range(len(trades) - 1)]
    actual = 1.0
    for t in trades:
        actual *= c.close[t.exit_i] / c.close[t.entry_i]
    rng, out = random.Random(seed), []
    for _ in range(draws):
        s, g = segs[:], gaps[:]
        rng.shuffle(s)
        rng.shuffle(g)
        i, eq = start, 1.0
        for k in range(len(s)):
            i += g[k]
            if i >= end:
                break
            j = min(i + s[k], end)
            eq *= c.close[j] / c.close[i]
            i = j
        out.append(eq)
    return sum(1 for x in out if x >= actual) / draws, out


def coin_flips(c, n=200, start=0, cost=0.0015, p_long=0.5, hold=1, seed=7):
    """n random long/flat strategies (decided every `hold` bars). -> list of backtest Results, one per strategy."""
    rng, results = random.Random(seed), []
    for _ in range(n):
        sig, cur = [None] * len(c), 0
        for i in range(len(c)):
            if (i - start) % hold == 0:
                cur = 1 if rng.random() < p_long else 0
            sig[i] = cur
        results.append(bt.run(c, sig, start=start, cost=cost))
    return results


def tuning_trap(c, make_signals, grid, start, cost=0.0015, fill="next_open"):
    """make_signals(params) -> signals function. Splits start..end at the midpoint.
    -> dict: best params in-sample, its in/out-of-sample returns, its out-of-sample rank (1 = best) and all results."""
    end = len(c) - 1
    mid = start + (end - start) // 2
    ins = {p: metrics.total_return(bt.run(c, make_signals(p), start, mid, cost, fill).equity) for p in grid}
    oos = {p: metrics.total_return(bt.run(c, make_signals(p), mid, end, cost, fill).equity) for p in grid}
    best = max(ins, key=ins.get)
    order = sorted(oos, key=oos.get, reverse=True)
    return {"split_index": mid, "best_in_sample": best, "in_sample": ins[best], "out_of_sample": oos[best],
            "oos_rank": order.index(best) + 1, "n": len(grid), "all_in": ins, "all_out": oos,
            "buy_hold_in": c.close[mid] / c.close[start] - 1, "buy_hold_out": c.close[end] / c.close[mid] - 1}


def block_bootstrap(r, stat, n=2000, block=20, seed=11):
    """Resample `r` in contiguous blocks; -> sorted list of stat(resampled returns)."""
    rng, m, out = random.Random(seed), len(r), []
    for _ in range(n):
        s = []
        while len(s) < m:
            k = rng.randrange(0, max(1, m - block))
            s += r[k:k + block]
        out.append(stat(s[:m]))
    return sorted(out)
