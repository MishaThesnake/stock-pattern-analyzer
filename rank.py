"""Rank every market by how its current rule count has performed in the past.
python rank.py build            test each rule count, writes reports/rank_table.csv
python rank.py crypto|metal|stock   ranked list from the saved prices (run scan.py first for fresh ones)
A market with k rules passed is graded on past trades opened on days with exactly k rules passed, same stop and exit, after costs.
Order: grade, then rules passed, then distance to the trigger (20-day high, or RSI-2 for stocks)."""
import sys
import numpy as np, pandas as pd
from falcon.build import LIVE, books
from falcon.engine import order, run
from falcon.grades import grade, table
from falcon import trend
T = pd.Timestamp; TABLE = 'reports/rank_table.csv'; END = T('2026-12-18'); ORDER = ['A+', 'A', 'B', 'C', 'D', 'F']
START = {'stock': ('2011-01-03', '2018-12-31'), 'metal': ('2006-01-01', '2016-06-30'), 'crypto': ('2018-01-01', '2022-06-30')}     # same splits as research/early/verdict.py

def rules(strat, f, cls):
    """The setup's conditions, one column each. Rows without enough history are dropped."""
    c = f.close
    if strat == 'rsi2dip': r = {'above 50-day': c > f.ma50, '50 above 200-day': f.ma50 > f.ma200, 'RSI-2 under 10': f.rsi2 < 10, 'top 20% strength': f.rs >= .8}
    else:
        r = {'above 50-day': c > f.ma50, '50 above 150-day': f.ma50 > f.ma150, '150 above 200-day': f.ma150 > f.ma200, '200-day rising': f.ma200 > f.ma200.shift(22), 'near 1-year high': c >= .75*f.high.rolling(252).max()}
        if cls == 'crypto': r['30% off 1-year low'] = c >= 1.3*f.low.rolling(252).min()
        r['20-day breakout'] = c > f.high.shift().rolling(20).max()
    return pd.DataFrame(r)[f.low.rolling(252).min().notna() & f.ma200.shift(22).notna()]

def build():
    import stocks17y
    from backtest import load
    from stocks17y import ci
    world = load(); rows = []
    for cls, (st,) in LIVE.items():
        B = stocks17y.pickle.load(open(stocks17y.PK, 'rb'))[0] if cls == 'stock' else {k: b for k, b in world.items() if b.cls == cls}
        if cls == 'stock':          # the long-history file keeps only signal columns, so rebuild the few features needed
            from falcon import data; from falcon.strategies import features, rs_rank
            raw = data.stocks_long(); rs = rs_rank(pd.DataFrame({t: d.close for t, d in raw.items()})); R = {t: rules(st, features(raw[t], 'stock', rs[t]), cls) for t in B}
        else: R = {s: rules(st, b.f, cls) for s, b in B.items()}
        k_of = {s: r.sum(axis=1) for s, r in R.items()}; n_rules = next(iter(R.values())).shape[1]; a, mid = START[cls]
        for k in range(n_rules + 1):
            sig = {}
            for s, v in k_of.items():
                for d in v.index[v == k]: sig.setdefault(d, []).append((0., s, st, B[s].idx[d]))
            _, t = run(B, sig, T(a), END, max_open=99999, risk=1e-6)
            if len(t) < 30: continue
            lo, hi = ci(t); e = t[t.entry_date <= mid].R.mean(); l = t[t.entry_date > mid].R.mean(); m = t.R.mean(); se = (hi - lo)/3.29
            rows.append(dict(market=cls, strat=st, passed=k, of=n_rules, trades=len(t), win=100*(t.R > 0).mean(), avgR=m, lo90=lo, hi90=hi, half1=e, half2=l, grade=grade(m, se, np.nan_to_num(e), np.nan_to_num(l))))
    for x in rows:      # a full pass is the live setup: keep the scanner's grade when it is stricter
        g = table()[x['strat'], x['market']]
        if x['passed'] == x['of'] and ORDER.index(g['grade']) > ORDER.index(x['grade']): x.update(grade=g['grade'], win=g['win'], avgR=g['avgR'], trades=g['n'], lo90=np.nan, hi90=np.nan, half1=np.nan, half2=np.nan)
    d = pd.DataFrame(rows).round(3); d.to_csv(TABLE, index=False); print(d.to_string(index=False))

def ranked(cls, B):
    t = pd.read_csv(TABLE); t = t[t.market == cls].set_index('passed'); st = LIVE[cls][0]; now = pd.Timestamp.now('UTC').tz_localize(None).normalize(); out, old = [], []
    for s, b in B.items():
        if b.cls != cls: continue
        if (now - b.f.index[-1]).days > (2 if cls == 'crypto' else 4): old.append(s); continue
        r = rules(st, b.f, cls)
        if r.empty or r.index[-1] != b.f.index[-1]: old.append(s); continue
        x = r.iloc[-1]; k = int(x.sum()); f = b.f.iloc[-1]; lim, dist = order(st, f); e = lim or f.close; h = t.loc[k] if k in t.index else None
        g = h.grade if h is not None else '-'; mk = trend.ok(f, cls); g = g if mk or g not in ('A+', 'A', 'B', 'C') else 'F'; ok = g in ('A+', 'A', 'B', 'C')       # D and F lost money: no entry is offered
        gap = f.rsi2 if st == 'rsi2dip' else 100*(b.f.high.iloc[-21:-1].max()/f.close - 1)       # tie-break only, not tested
        out.append(dict(sym=s, grade=g, passed=f'{k}/{len(x)}', k=k, gap=gap, entry=e if ok else np.nan, stop=e - dist(e) if ok else np.nan, win=h.win if h is not None else np.nan, avgR=h.avgR if h is not None else np.nan,
                        trades=h.trades if h is not None else 0, has=', '.join(x.index[x]), lacks=', '.join(x.index[~x]), market='up' if mk and cls != 'metal' else 'no rule' if cls == 'metal' else 'DOWN, no buys', bar=str(b.f.index[-1].date())))
    d = pd.DataFrame(out)
    if d.empty: return d, old
    d['o'] = d.grade.map({g: i for i, g in enumerate(ORDER)}).fillna(9); return d.sort_values(['o', 'k', 'gap', 'sym'], ascending=[True, False, True, True]).drop(columns=['o', 'k']).reset_index(drop=True), old

if __name__ == '__main__':
    if sys.argv[1:] == ['build']: build()
    else:
        d, old = ranked(sys.argv[1], books(extra=sys.argv[1] == 'stock')); d.index += 1; pd.set_option('display.width', 260, 'display.max_colwidth', 110); print(d.to_string()); print('not ranked, old or short data:', old)
