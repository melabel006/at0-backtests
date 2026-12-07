"""Performance and overfitting statistics.

Sharpe is annualised from per-bar returns. The probabilistic and deflated Sharpe ratios follow
Bailey & Lopez de Prado, "The Deflated Sharpe Ratio" (2014): how likely the true Sharpe is above a benchmark once you
account for the sample length, fat tails and HOW MANY variants you tried before keeping this one.
"""
import math
from statistics import NormalDist

N01 = NormalDist()
EULER = 0.5772156649015329


def returns(equity):
    return [equity[i] / equity[i - 1] - 1 for i in range(1, len(equity))]


def total_return(equity):
    return equity[-1] / equity[0] - 1


def cagr(equity, bars_per_year=365):
    years = (len(equity) - 1) / bars_per_year
    return (equity[-1] / equity[0]) ** (1 / years) - 1 if years > 0 and equity[-1] > 0 else float("nan")


def max_drawdown(equity):
    peak, worst = equity[0], 0.0
    for v in equity:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst


def _moments(r):
    n = len(r)
    mu = sum(r) / n
    var = sum((x - mu) ** 2 for x in r) / (n - 1) if n > 1 else 0.0
    sd = math.sqrt(var)
    if sd == 0:
        return mu, 0.0, 0.0, 3.0
    skew = sum(((x - mu) / sd) ** 3 for x in r) / n
    kurt = sum(((x - mu) / sd) ** 4 for x in r) / n
    return mu, sd, skew, kurt


def sharpe(equity_or_returns, bars_per_year=365, is_returns=False):
    r = equity_or_returns if is_returns else returns(equity_or_returns)
    mu, sd, _, _ = _moments(r)
    return 0.0 if sd == 0 else mu / sd * math.sqrt(bars_per_year)


def win_rate(trades):
    return sum(1 for t in trades if t.ret > 0) / len(trades) if trades else float("nan")


def probabilistic_sharpe(r, sr_benchmark_per_bar=0.0):
    """P(true per-bar Sharpe > benchmark) given n bars, skewness and (non-excess) kurtosis of the returns."""
    n = len(r)
    mu, sd, skew, kurt = _moments(r)
    if sd == 0 or n < 3:
        return float("nan")
    sr = mu / sd
    denom = math.sqrt(max(1e-12, 1 - skew * sr + (kurt - 1) / 4 * sr ** 2))
    return N01.cdf((sr - sr_benchmark_per_bar) * math.sqrt(n - 1) / denom)


def expected_max_sharpe(n_trials, var_trial_sharpes):
    """Expected best per-bar Sharpe among n_trials skill-less variants whose Sharpes have this variance."""
    if n_trials < 2:
        return 0.0
    z1 = N01.inv_cdf(1 - 1 / n_trials)
    z2 = N01.inv_cdf(1 - 1 / (n_trials * math.e))
    return math.sqrt(var_trial_sharpes) * ((1 - EULER) * z1 + EULER * z2)


def deflated_sharpe(r, n_trials, var_trial_sharpes, mean_trial_sharpe=0.0):
    """Probabilistic Sharpe against the best per-bar Sharpe luck alone would produce over n_trials variants.
    `mean_trial_sharpe` shifts the benchmark when every variant shares a drift (e.g. long-only on a rising market)."""
    return probabilistic_sharpe(r, mean_trial_sharpe + expected_max_sharpe(n_trials, var_trial_sharpes))


def summary(res, bh=None, bars_per_year=365):
    out = {"total_return": total_return(res.equity), "cagr": cagr(res.equity, bars_per_year),
           "max_drawdown": max_drawdown(res.equity), "sharpe": sharpe(res.equity, bars_per_year),
           "trades": len(res.trades), "win_rate": win_rate(res.trades), "exposure": res.exposure}
    if bh is not None:
        out.update({"buy_hold_return": total_return(bh), "buy_hold_max_drawdown": max_drawdown(bh)})
    return out
