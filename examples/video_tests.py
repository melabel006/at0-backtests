"""Re-run the tests from the ALGO TRADER ZERO videos on fresh public data.

  python examples/video_tests.py macd          # TradingLab's "86% win rate" MACD title vs the plain crossover
  python examples/video_tests.py rsi           # the textbook RSI 30/70 rule
  python examples/video_tests.py bollinger     # the "70% win rate" Bollinger mean-reversion claim
  python examples/video_tests.py golden-cross  # 50/200 golden cross vs holding
  python examples/video_tests.py dip           # buying every 10% dip
  python examples/video_tests.py coin-flips    # 200 coin-flip strategies: how lucky is the luckiest?
  python examples/video_tests.py all [--inst ETH-USDT]

Numbers will differ slightly from a video: the data runs to today and each video froze its own copy on its date.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from at0bt import backtest as bt, data, metrics, strategies as st, validation as val  # noqa: E402

WARMUP = 200          # bars kept back so every indicator is defined before the first trade
COST = 0.0015         # per side: 0.10% taker fee + 0.05% slippage


def pct(x):
    return f"{x * 100:+.1f}%"


def report(name, c, sig_fn, chart_check=True):
    start = WARMUP
    chart = bt.run(c, sig_fn, start, cost=0.0, fill="close")
    honest = bt.run(c, sig_fn, start, cost=COST, fill="next_open")
    bh = bt.buy_and_hold(c, start)
    s = metrics.summary(honest, bh)
    print(f"\n== {name}  ({len(c) - start} daily bars after warm-up)")
    print(f"chart version (close fills, no costs): {pct(metrics.total_return(chart.equity))}, "
          f"{len(chart.trades)} trades, win rate {metrics.win_rate(chart.trades) * 100:.1f}%")
    print(f"honest version (next-open fills, {COST * 100:.2f}% per side): {pct(s['total_return'])}, "
          f"{s['trades']} trades, win rate {s['win_rate'] * 100:.1f}%, max drawdown {pct(s['max_drawdown'])}, "
          f"in the market {s['exposure'] * 100:.0f}% of days")
    print(f"buy and hold: {pct(s['buy_hold_return'])}, max drawdown {pct(s['buy_hold_max_drawdown'])}")
    if chart_check and chart.trades:
        p, _ = val.shuffled_calendar(c, chart.trades, start, draws=5000)
        print(f"luck check: {p * 100:.1f}% of 5,000 shuffled calendars (same trades, lengths, gaps) did as well")
    return honest


def macd(c):
    report("MACD 12/26/9 crossover", c, st.macd_cross())
    grid = [(f, s, g) for f in (5, 8, 12, 16, 19) for s in (26, 35, 50) for g in (5, 9, 13)]
    t = val.tuning_trap(c, lambda p: st.macd_cross(*p), grid, WARMUP, COST)
    print(f"tuning trap: best of {t['n']} settings on the first half = {t['best_in_sample']} "
          f"({pct(t['in_sample'])}); second half {pct(t['out_of_sample'])}, rank {t['oos_rank']} of {t['n']}; "
          f"buy and hold second half {pct(t['buy_hold_out'])}")


def coin_flips(c):
    runs = val.coin_flips(c, n=200, start=WARMUP, cost=COST, hold=5)
    tot = sorted((metrics.total_return(r.equity), k) for k, r in enumerate(runs))
    bh = c.close[-1] / c.close[WARMUP] - 1
    print(f"\n== 200 coin-flip strategies (re-flip every 5 days, {COST * 100:.2f}% per side)")
    print(f"luckiest {pct(tot[-1][0])}, median {pct(tot[len(tot) // 2][0])}, unluckiest {pct(tot[0][0])}; "
          f"buy and hold {pct(bh)}; {sum(1 for x, _ in tot if x > bh)} of 200 beat holding")
    srs = [metrics.sharpe(r.equity, bars_per_year=1) for r in runs]          # per-bar Sharpe of each try
    mu = sum(srs) / len(srs)
    var = sum((x - mu) ** 2 for x in srs) / (len(srs) - 1)
    best = metrics.returns(runs[tot[-1][1]].equity)
    print(f"luckiest try: probabilistic Sharpe {metrics.probabilistic_sharpe(best):.2f}, deflated Sharpe over 200 "
          f"tries {metrics.deflated_sharpe(best, 200, var, mu):.2f} (low = no better than the luckiest of 200 coin flips)")


TESTS = {
    "macd": macd,
    "rsi": lambda c: report("RSI(14) buy below 30, sell above 70", c, st.rsi_rule()),
    "bollinger": lambda c: report("Bollinger(20, 2) buy below the lower band, sell at the middle", c, st.bollinger_reversion()),
    "golden-cross": lambda c: report("50/200 golden cross", c, st.golden_cross()),
    "dip": lambda c: report("buy a 10% dip from the 30-day high, hold 30 days", c, st.buy_the_dip()),
    "coin-flips": coin_flips,
}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("test", choices=list(TESTS) + ["all"])
    ap.add_argument("--inst", default="BTC-USDT", help="any OKX spot instrument, e.g. ETH-USDT")
    ap.add_argument("--refresh", action="store_true", help="download the candles again")
    a = ap.parse_args(argv)
    c = data.load(a.inst, refresh=a.refresh)
    for name in (TESTS if a.test == "all" else [a.test]):
        TESTS[name](c)


if __name__ == "__main__":
    main()
