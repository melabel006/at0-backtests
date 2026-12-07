"""Unit tests on synthetic candles (no network, no data files). Run: python -m pytest -q  (or python -m unittest)."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from at0bt import backtest as bt, indicators as ind, metrics, strategies as st, validation as val  # noqa: E402
from at0bt.data import Candles  # noqa: E402


def candles(closes, gap_open=None):
    t = [i * 86_400_000 for i in range(len(closes))]
    opens = [closes[0]] + closes[:-1] if gap_open is None else gap_open
    return Candles(t, opens, [x * 1.01 for x in closes], [x * 0.99 for x in closes], list(closes), [1.0] * len(closes))


def walk(n=800, seed=1, drift=0.0005, vol=0.03):
    rng, px = random.Random(seed), [100.0]
    for _ in range(n - 1):
        px.append(px[-1] * math.exp(drift + vol * rng.gauss(0, 1)))
    return px


class Indicators(unittest.TestCase):
    def test_sma_ema(self):
        self.assertEqual(ind.sma([1, 2, 3, 4], 2), [None, 1.5, 2.5, 3.5])
        e = ind.ema([10, 10, 10], 3)
        self.assertEqual(e, [10.0, 10.0, 10.0])

    def test_rsi_bounds_and_trend(self):
        up = ind.rsi(list(range(1, 40)), 14)
        self.assertEqual(up[14], 100.0)
        r = ind.rsi(walk(300), 14)
        self.assertTrue(all(v is None or 0 <= v <= 100 for v in r))

    def test_bollinger_contains_mid(self):
        m, u, l = ind.bollinger(walk(100), 20, 2)
        self.assertTrue(all(l[i] <= m[i] <= u[i] for i in range(19, 100)))


class Backtester(unittest.TestCase):
    def test_always_long_matches_buy_and_hold_without_costs(self):
        c = candles(walk(300))
        res = bt.run(c, [1] * len(c), start=10, cost=0.0, fill="close")
        self.assertAlmostEqual(res.equity[-1], c.close[-1] / c.close[11], places=9)   # first decision: bar start+1

    def test_costs_charged_per_side(self):
        c = candles([100.0] * 10)
        sig = [None, 1, None, None, 0, None, None, None, None, None]
        res = bt.run(c, sig, start=0, cost=0.01, fill="close")
        self.assertEqual(len(res.trades), 1)
        self.assertAlmostEqual(res.trades[0].ret, 0.99 ** 2 - 1)
        self.assertAlmostEqual(res.equity[-1], 0.99 ** 2)

    def test_next_open_fill_uses_the_next_bar(self):
        closes = [100, 100, 110, 120, 120]
        opens = [100, 100, 105, 118, 121]
        c = candles(closes, gap_open=opens)
        sig = [None, 1, None, 0, None]
        res = bt.run(c, sig, start=0, cost=0.0, fill="next_open")
        self.assertEqual((res.trades[0].entry_px, res.trades[0].exit_px), (105, 121))
        self.assertAlmostEqual(res.trades[0].ret, 121 / 105 - 1)

    def test_signal_on_last_bar_does_not_fill(self):
        c = candles([100, 101, 102])
        res = bt.run(c, [None, None, 1], start=0, cost=0.0)
        self.assertEqual(res.trades, [])
        self.assertIsNone(res.open_trade)


class Metrics(unittest.TestCase):
    def test_drawdown_and_returns(self):
        self.assertAlmostEqual(metrics.max_drawdown([1, 2, 1, 1.5]), -0.5)
        self.assertAlmostEqual(metrics.total_return([1, 1.2]), 0.2)

    def test_deflated_is_below_probabilistic(self):
        r = metrics.returns(walk(1000, seed=3, drift=0.001))
        psr = metrics.probabilistic_sharpe(r)
        dsr = metrics.deflated_sharpe(r, n_trials=100, var_trial_sharpes=0.001)
        self.assertTrue(0 <= dsr < psr <= 1)
        self.assertGreater(metrics.expected_max_sharpe(1000, 0.001), metrics.expected_max_sharpe(10, 0.001))


class Validation(unittest.TestCase):
    def test_shuffled_calendar_and_coin_flips(self):
        c = candles(walk(600, seed=5))
        res = bt.run(c, st.macd_cross(), start=60, cost=0.0, fill="close")
        p, draws = val.shuffled_calendar(c, res.trades, 60, draws=300)
        self.assertTrue(0 <= p <= 1 and len(draws) == 300)
        flips = val.coin_flips(c, n=10, start=60, hold=5)
        self.assertEqual(len(flips), 10)

    def test_tuning_trap_shape(self):
        c = candles(walk(700, seed=9))
        grid = [(f, s, 9) for f in (8, 12) for s in (26, 35)]
        t = val.tuning_trap(c, lambda p: st.macd_cross(*p), grid, start=60)
        self.assertIn(t["best_in_sample"], grid)
        self.assertTrue(1 <= t["oos_rank"] <= len(grid))

    def test_strategies_emit_valid_signals(self):
        c = candles(walk(400, seed=2))
        for f in (st.macd_cross(), st.rsi_rule(), st.bollinger_reversion(), st.golden_cross(), st.buy_the_dip()):
            sig = f(c)
            self.assertEqual(len(sig), len(c))
            self.assertTrue(all(v in (None, 0, 1) for v in sig))


if __name__ == "__main__":
    unittest.main()
