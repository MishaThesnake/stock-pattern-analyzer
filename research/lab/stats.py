"""Validation statistics. M = DataFrame of weekly R, one column per configuration (0 in weeks without a trade)."""
from itertools import combinations
import numpy as np, pandas as pd
from scipy.stats import norm

def weekly(trades, names, start, end, by='cfg'):
    """Sum of R per week, booked at the exit."""
    w = pd.period_range(start, end, freq='W'); return trades.groupby([trades.exit_date.dt.to_period('W'), by], observed=True).R.sum().unstack().reindex(index=w, columns=names).fillna(0.)

def sharpe(x): s = np.std(x, axis=0, ddof=1); return np.where(s > 0, np.mean(x, axis=0)/np.where(s > 0, s, 1), 0.)

def month_ci(t, n=2000, seed=0, q=(5, 95)):
    g = t.groupby(t.entry_date.dt.to_period('M')).R.agg(['sum', 'count']).to_numpy(); r = np.random.default_rng(seed); x = g[r.integers(0, len(g), (n, len(g)))].sum(axis=1); return np.percentile(x[:, 0]/x[:, 1], q)

def psr(x, sr0=0.):
    """Probability that the true Sharpe ratio is above sr0, allowing for skew and fat tails (Bailey and Lopez de Prado 2012)."""
    x = np.asarray(x, float); s = sharpe(x); z = (x - x.mean())/x.std(); g3, g4 = (z**3).mean(), (z**4).mean(); return float(norm.cdf((s - sr0)*np.sqrt(len(x) - 1)/np.sqrt(1 - g3*s + (g4 - 1)/4*s*s)))

def min_weeks(x, conf=.95):
    """Minimum track record: weeks needed before this Sharpe is above zero with the given confidence."""
    x = np.asarray(x, float); s = float(sharpe(x)); z = (x - x.mean())/x.std(); g3, g4 = (z**3).mean(), (z**4).mean(); return 1 + (1 - g3*s + (g4 - 1)/4*s*s)*(norm.ppf(conf)/s)**2 if s > 0 else np.inf

def dsr(x, trial_sharpes, trials):
    """Deflated Sharpe: PSR against the best Sharpe expected from `trials` worthless attempts (Bailey and Lopez de Prado 2014)."""
    e = .5772156649; v = np.std(trial_sharpes, ddof=1); sr0 = v*((1 - e)*norm.ppf(1 - 1/trials) + e*norm.ppf(1 - 1/(trials*np.e))); return psr(x, sr0), sr0

def _blocks(M, S): X = np.asarray(M, float); X = X[:len(X)//S*S].reshape(S, -1, X.shape[1]); return X.sum(1), (X**2).sum(1), X.shape[1]

def _sh(a, b, n): m = a/n; v = np.maximum(b/n - m*m, 0)*n/(n - 1); return np.where(v > 1e-18, m/np.sqrt(np.where(v > 1e-18, v, 1)), 0.)

def pbo(M, S=16):
    """Combinatorially symmetric cross-validation: how often the best half-sample configuration lands in the bottom half on the other half."""
    a, b, n = _blocks(M, S); A, B = a.sum(0), b.sum(0); out = []
    for c in combinations(range(S), S//2):
        c = list(c); i, j = a[c].sum(0), b[c].sum(0); k = int(np.argmax(_sh(i, j, n*S//2))); o = _sh(A - i, B - j, n*S//2); w = ((o < o[k]).sum() + .5*((o == o[k]).sum() + 1))/(len(o) + 1); out.append((np.log(w/(1 - w)), (A - i)[k]))
    out = np.array(out); return dict(pbo=float((out[:, 0] <= 0).mean()), prob_loss=float((out[:, 1] <= 0).mean()))

def cpcv(M, groups=10, test=2, purge=1):
    """Combinatorial purged cross-validation. Chooses the best configuration on the training groups (weeks next to a test group removed) and records it on the test groups. Returns total R of each complete path."""
    X = np.asarray(M, float); g = np.array_split(np.arange(len(X)), groups); res = {i: [] for i in range(groups)}
    for c in combinations(range(groups), test):
        bad = np.zeros(len(X), bool)
        for i in c: bad[max(0, g[i][0] - purge):g[i][-1] + 1 + purge] = True
        k = int(np.argmax(sharpe(X[~bad])))
        for i in c: res[i].append(X[g[i], k].sum())
    return np.array([res[i] for i in range(groups)]).sum(0)

def _stationary(T, B, block, rng):
    new = rng.random((B, T)) < 1/block; st = rng.integers(0, T, (B, T)); ix = np.empty((B, T), int); ix[:, 0] = st[:, 0]
    for t in range(1, T): ix[:, t] = np.where(new[:, t], st[:, t], (ix[:, t-1] + 1) % T)
    return ix

def spa(M, B=2000, block=4, seed=0):
    """p-values that the BEST configuration is no better than doing nothing: White's Reality Check and Hansen's SPA (consistent version)."""
    X = np.asarray(M, float); X = X[:, X.std(0) > 0]; T = len(X); m = X.mean(0); ix = _stationary(T, B, block, np.random.default_rng(seed)); bm = np.stack([X[i].mean(0) for i in ix]); w = np.maximum(np.sqrt(T)*bm.std(0), 1e-12); rt = np.sqrt(T)
    white = float(((rt*(bm - m)).max(1) >= rt*m.max()).mean()); t = max(0., (rt*m/w).max()); c = np.where(rt*m/w >= -np.sqrt(2*np.log(np.log(T))), m, 0.); return white, float((np.maximum((rt*(bm - c)/w).max(1), 0) >= t).mean())

def walk(M, trades, train, anchored, first=5, by='cfg'):
    """Each year: choose the configuration with the best weekly Sharpe on the past (`train` years, or everything), then take its trades for that year."""
    Y = M.index.year; out, picks = [], {}
    for y in range(Y.min() + first, Y.max() + 1):
        p = M[(Y < y) & ((Y >= y - train) | anchored)]; k = M.columns[int(np.argmax(sharpe(p.to_numpy())))]; picks[y] = k; out.append(trades[(trades[by] == k) & (trades.entry_date.dt.year == y)])
    return pd.concat(out), picks

def drawdowns(R, n=5000, block=10, risk=.005, seed=0):
    """Monte Carlo: trade results drawn in blocks of consecutive trades. Percentiles of the worst drawdown, % of the account at 0.5% risk (illustration only)."""
    R = np.asarray(R, float); r = np.random.default_rng(seed); k = -(-len(R)//block); ix = (r.integers(0, len(R), (n, k))[:, :, None] + np.arange(block)).reshape(n, -1)[:, :len(R)] % len(R); e = np.cumprod(1 + risk*R[ix], axis=1); dd = (e/np.maximum.accumulate(np.maximum(e, 1), axis=1) - 1).min(1); return 100*np.percentile(dd, [50, 5]), float((e[:, -1] < 1).mean())
