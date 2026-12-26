"""Is it skill or luck? Checks any list of closed trades, from any strategy, market or platform. Needs only pandas and numpy.

  python check_trades.py examples/market_dip_trades.csv
  python check_trades.py examples/lucky_coin_trades.csv --tried 40      the best of 40 strategies you tried
  python check_trades.py my_trades.csv --risk 0.5 1 2 --target 10 5 --daily 5 --total 10 --months 24

The file needs a closing date (date, exit_date or close_date) and the result: R (profit divided by the amount risked),
or profit and risk in money. Results should already include costs.
It reads one file, sends nothing and places nothing. It cannot see hindsight: if you chose the rules after seeing these trades, the truth is worse."""
import argparse, math, sys
import numpy as np, pandas as pd

DATES, DAYS = ('date', 'exit_date', 'close_date', 'closed'), 23          # DAYS: most weekdays in a month

def load(path):
    d = pd.read_csv(path); d.columns = [str(c).strip().lower() for c in d.columns]
    day = next((c for c in DATES if c in d), None)
    if day is None: raise ValueError(f'no closing date column. Name it one of: {", ".join(DATES)}. Found: {", ".join(d.columns)}')
    if 'r' in d: r = pd.to_numeric(d.r, errors='coerce')
    elif {'profit', 'risk'} <= set(d): r = pd.to_numeric(d.profit, errors='coerce')/pd.to_numeric(d.risk, errors='coerce').where(lambda x: x > 0)
    else: raise ValueError('no result column. Give R, or both profit and risk (the money lost if the stop is hit)')
    t = pd.DataFrame(dict(date=pd.to_datetime(d[day], errors='coerce'), R=r)); bad = int((t.isna().any(axis=1) | ~np.isfinite(t.R)).sum())
    if bad: raise ValueError(f'{bad} rows have no readable date or result. Fix or remove them first: skipping them could hide losses')
    if len(t) < 20: raise ValueError(f'only {len(t)} trades. At least 20 are needed, and a few hundred for a real answer')
    if t.date.dt.tz is not None: t['date'] = t.date.dt.tz_localize(None)
    return t.sort_values('date', kind='stable').reset_index(drop=True)

def months(t):
    """Month number of each trade, counted from the first month. Empty months stay in, so quiet times are not hidden."""
    m = t.date.dt.year*12 + t.date.dt.month; return (m - m.min()).to_numpy(), int(m.max() - m.min() + 1)

def t_tail(t, df):
    """Chance that a Student t value is above t (t >= 0). Written out so that scipy is not needed."""
    x = np.linspace(0, np.arctan(t/math.sqrt(df)), 4001); y = np.cos(x)**(df - 1); area = float(((y[1:] + y[:-1])/2*np.diff(x)).sum())
    return min(max(.5 - area*math.exp(math.lgamma((df + 1)/2) - math.lgamma(df/2))/math.sqrt(math.pi), 0.), .5)

def luck(t):
    """Two tests of 'the true average is zero', and the less flattering one counts: every trade on its own, and whole months together,
    because trades of the same month often win or lose together. The second alone is too kind to short histories."""
    r = t.R.to_numpy(); n, mean = len(r), t.R.mean(); m, k = months(t); u = np.bincount(m, r - mean, k)[np.bincount(m, minlength=k) > 0]; g = len(u); W = [(r.std(ddof=1)/math.sqrt(n), n - 1)]
    if g > 2: W.append((math.sqrt((u**2).sum()*g/(g - 1))/n, g - 1))
    out = []
    for se, df in W:
        if se < 1e-12: out.append((0. if mean > 0 else 1., 0.)); continue
        p = t_tail(abs(mean)/se, df); lo, hi = 0., 60.
        for _ in range(40): q = (lo + hi)/2; lo, hi = (q, hi) if t_tail(q, df) > .05 else (lo, q)
        out.append((p if mean > 0 else 1 - p, hi*se))
    return dict(noedge=max(x[0] for x in out), low=mean - max(x[1] for x in out), high=mean + max(x[1] for x in out))

def odds(t, risk, target=(10, 5), daily=5, total=10, span=24, shrink=0., n=5000, seed=2):
    """Share of redrawn histories that pass every step, and that break a limit. Closed trades only, fixed risk in % of the starting balance."""
    m, k = months(t); r = (t.R - shrink*max(t.R.mean(), 0)).to_numpy(); d = np.minimum(np.busday_count(t.date.dt.to_period('M').dt.start_time.to_numpy('datetime64[D]'), t.date.to_numpy('datetime64[D]')), DAYS - 1)
    G = np.zeros((k, DAYS)); np.add.at(G, (m, d), r*risk); X = G[np.random.default_rng(seed).integers(0, k, (n, span))].reshape(n, -1)
    bal, step, state = np.zeros(n), np.zeros(n, int), np.zeros(n, int); goal = np.array([*target, np.inf])
    for x in X.T:
        on = state == 0; bal[on] += x[on]; state[on & ((x <= -daily) | (bal <= -total))] = -1
        up = (state == 0) & (bal >= goal[step]); step[up] += 1; bal[up] = 0; state[up & (step == len(target))] = 1
    return float((state == 1).mean()), float((state == -1).mean())

def best_of(p, tried):
    """Chance that the best of several no-edge strategies looks this good. Treats them as unrelated; similar ones need less correction."""
    return 1 - (1 - p)**tried

def streak(r):
    best = now = 0
    for x in r: now = now + 1 if x < 0 else 0; best = max(best, now)
    return best

def verdict(mean, L, n, tried=1):
    if mean <= 0: return 'LOSES MONEY on average. No position size fixes that.'
    p = best_of(L['noedge'], tried)
    if p > .10: return f'COULD EASILY BE LUCK: ' + (f'the best of {tried} strategies with no edge looks' if tried > 1 else 'a strategy with no edge looks') + f' this good {p:.0%} of the time.'
    if p > .01 or n < 200: return 'PROMISING, NOT PROVEN. Paper trade it with the rules fixed before you rely on it.'
    return 'HARD TO EXPLAIN BY LUCK ALONE. It can still be hindsight or missing costs, so test it on new trades.'

def report(t, risks=(.5, 1, 2), tried=1, **k):
    r = t.R; mean, L = r.mean(), luck(t); half = len(r)//2; top = r.nlargest(10).sum(); weeks = max((t.date.iloc[-1] - t.date.iloc[0]).days/7, 1); loss = -r[r < 0].sum()
    o = [verdict(mean, L, len(r), tried), '',
         f'Trades            {len(r)}, {t.date.iloc[0]:%d %b %Y} to {t.date.iloc[-1]:%d %b %Y}, {len(r)/weeks:.1f} a week',
         f'Win rate          {(r > 0).mean():.0%}. It means little without the next line',
         f'Average           {mean:+.3f}R a trade. Likely true value: {L["low"]:+.3f}R to {L["high"]:+.3f}R (90% range)',
         f'Luck              a strategy with no edge does this well {L["noedge"]:.1%} of the time' + (f'; the best of {tried} does {best_of(L["noedge"], tried):.0%} of the time' if tried > 1 else '. Tried several? Add --tried'),
         f'First, second half {r[:half].mean():+.3f}R, {r[half:].mean():+.3f}R. If the second is much worse, the edge may be fading',
         f'Profit factor     {r[r > 0].sum()/loss:.2f}' if loss else 'Profit factor     no losing trades: check that losses are in the file',
         f'Best 10 trades    ' + (f'{top/r.sum():.0%} of all profit' if r.sum() > 0 else 'the total is a loss'),
         f'Longest losing run {streak(r)} trades. Expect a longer one some day', '']
    tg, dl, tl, sp = k.get('target', (10, 5)), k.get('daily', 5), k.get('total', 10), k.get('span', 24)
    o += [f'Prop challenge: {" then ".join(f"+{x:g}%" for x in tg)}, {dl:g}% daily and {tl:g}% total loss limit, within {sp} months', f'{"Risk":>6} {"Pass":>6} {"Fail":>6} {"Running":>8}   with a quarter less edge']
    for x in risks:
        p, f = odds(t, x, tg, dl, tl, sp); q, g = odds(t, x, tg, dl, tl, sp, shrink=.25); o.append(f'{x:>5g}% {p:>6.0%} {f:>6.0%} {1 - p - f:>8.0%}   {q:.0%} pass, {g:.0%} fail')
    return '\n'.join(o + ['Only closed trades are counted. Open losses, gaps and several stops at once make the real failure rate higher.', 'Information, not financial advice. You choose the risk.'])

def main(a=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('file')
    p.add_argument('--risk', type=float, nargs='+', default=[.5, 1, 2], help='percent of the account a trade'); p.add_argument('--target', type=float, nargs='+', default=[10, 5], help='profit target of each step, percent')
    p.add_argument('--tried', type=int, default=1, help='how many strategies or settings you tried before choosing this one'); p.add_argument('--daily', type=float, default=5); p.add_argument('--total', type=float, default=10); p.add_argument('--months', type=int, default=24); a = p.parse_args(a)
    if min(*a.risk, *a.target, a.daily, a.total, a.months, a.tried) <= 0: sys.exit('Risk, targets, limits, months and tried must be above 0')
    try: t = load(a.file)
    except (OSError, ValueError) as e: sys.exit(f'Cannot check this file: {e}')
    print(report(t, a.risk, a.tried, target=tuple(a.target), daily=a.daily, total=a.total, span=a.months))
if __name__ == '__main__': main()
