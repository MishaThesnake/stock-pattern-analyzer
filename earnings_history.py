"""How FTMO's shares moved on their own past earnings reports: the first session's close against the close before it. History only, not a forecast.
  python earnings_history.py            -> reports/earnings_moves.csv (one row per report), reports/earnings_stats.csv (one row per share)
Dates, forecasts and reported EPS: Nasdaq's public calendar (scripts/fetch_calendar.py). First session: SEC acceptance time where the company files 8-Ks, else the rule in AFTER. Prices: our daily files."""
import numpy as np, pandas as pd
import paper_g2 as g
from falcon import data
AFTER = {'ARM', 'MSTR'}          # used when no SEC time is near: these two report after the US close; XOM and the foreign companies before the open
EU = {'SAN'}             # home listing in euros, reports before the open
def prices():
    s = data.stocks(); D = {**s, **data.extra_stocks(s['AAPL'].index, False)[0]}; L = data.stocks_long(); out = {}
    for r in data.ftmo():
        t = r['symbol'].replace('.', '-')
        if r['class'] != 'Equities': continue
        a, b = L.get(t), D.get(t)
        if t in EU: out[t] = data.eu_stocks()[t]; continue
        if a is not None and b is not None and b.index[0] > a.index[0]:
            k = a.index.intersection(b.index); f = (b.close[k]/a.close[k]).iloc[:60].median(); x = a.loc[:b.index[0] - pd.Timedelta(days=1), data.COLS[:4]]*f; b = pd.concat([x, b[data.COLS[:4]]])
        if b is not None or a is not None: out[t] = b if b is not None else a
    return out
def sessions(t, days):
    """First sessions after the company's own earnings filings, from the history file and the live SEC list."""
    d = pd.read_parquet(g.EARN, columns=['ticker', 'first_tradeable_session']); S = set(pd.to_datetime(d[d.ticker == t.replace('-B', '.A')].first_tradeable_session)); c = g.ciks([t]).get(t)
    if c:
        try: S |= {s for a in g.releases(g.get(f'https://data.sec.gov/submissions/CIK{c}.json', g.DIR/f'sub_{c}.json', 24)) if (s := g.session(a, days)) is not None}
        except Exception as e: print(t, 'SEC list not read:', type(e).__name__)
    return sorted(S)
def first_session(t, date, S, days):
    """The filing's session nearest to Nasdaq's date (0 to 1 weekdays later, or up to 3 days off), else by rule."""
    near = [s for s in S if -3 <= (s - date).days <= 4]
    if near: return min(near, key=lambda s: (abs((s - date).days - .5), s))
    if S and t not in ('BRK-B', 'XOM', 'ARM', 'MSTR'): return None
    k = days.searchsorted(date + pd.Timedelta(days=int(t in AFTER))); return days[k] if k < len(days) else None
def moves():
    N = pd.read_parquet('data/raw/nasdaq_earnings.parquet'); N['sym'] = N.sym.str.replace('.', '-'); P = prices(); out = []; lost = {}
    for t, x in P.items():
        r = N[(N.sym == t) & (N.date <= x.index[-1])].sort_values('date'); S = sessions(t, x.index); c = x.close
        for q in r.itertuples():
            s = first_session(t, q.date, S, x.index)
            if s is None or s not in x.index or x.index.get_loc(s) < 1: lost[t] = lost.get(t, 0) + 1; continue
            i = x.index.get_loc(s); later = c.iloc[i+20]/c.iloc[i] - 1 if i + 20 < len(c) else np.nan; gap = np.nan if q.forecast != q.forecast or q.eps != q.eps else q.eps - q.forecast
            out.append(dict(sym=t, listed=q.date, session=s, move=c.iloc[i]/c.iloc[i-1] - 1, gap=x.open.iloc[i]/c.iloc[i-1] - 1, later=later, forecast=q.forecast, eps=q.eps, surprise='' if gap != gap else 'beat' if gap > .004 else 'miss' if gap < -.004 else 'in line'))
    M = pd.DataFrame(out).drop_duplicates(['sym', 'session']); return M, lost, P
def stats(M):
    rows = []
    for t, x in M.groupby('sym'):
        b, m = x[x.surprise == 'beat'], x[x.surprise == 'miss']; rows.append(dict(sym=t, n=len(x), usual=x.move.abs().median(), up=int((x.move > 0).sum()), best=x.move.max(), worst=x.move.min(), beats=len(b), beat_up=int((b.move > 0).sum()), misses=len(m), miss_up=int((m.move > 0).sum()), last=x.move.iloc[-1], last_session=x.session.iloc[-1]))
    return pd.DataFrame(rows)
if __name__ == '__main__':
    M, lost, P = moves(); M.to_csv('reports/earnings_moves.csv', index=False); S = stats(M); S.to_csv('reports/earnings_stats.csv', index=False); pd.set_option('display.width', 250, 'display.max_rows', 99); print(S.round(3).to_string(index=False)); print('reports without a matching session', lost, '| no prices', sorted({r['symbol'].replace('.', '-') for r in data.ftmo() if r['class'] == 'Equities'} - set(P))); print('newest price', {t: str(x.index[-1].date()) for t, x in P.items() if x.index[-1] < pd.Timestamp('2026-12-18')})
    f = lambda x: f'{len(x)} reports, up {100*(x.move > 0).mean():.0f}%, average {100*x.move.mean():+.1f}%, usual size {100*x.move.abs().median():.1f}%'
    for k in ('beat', 'in line', 'miss'): print(k, f(M[M.surprise == k]))
    L = M.dropna(subset=['later']); base = np.concatenate([(x.close.shift(-20)/x.close - 1).loc['2022-11':].dropna() for t, x in P.items() if t in set(M.sym)]).mean()
    for nm, x in (('rose 2%+', L[L.move >= .02]), ('fell 2%+', L[L.move <= -.02]), ('small move', L[L.move.abs() < .02])): print('next 20 days after it', nm, len(x), f'{100*x.later.mean():+.1f}%, up {100*(x.later > 0).mean():.0f}%')
    print(f'any 20 days: {100*base:+.1f}%'); h = M.assign(k=M.groupby('sym').cumcount(), n=M.groupby('sym').sym.transform('size')); a, b = (h[z].groupby('sym').move.apply(lambda v: (v > 0).mean()) for z in (h.k < h.n/2, h.k >= h.n/2)); print('does a share that rose on past reports rise on later ones? correlation', round(a.corr(b), 2)); a, b = (h[z].groupby('sym').move.apply(lambda v: v.abs().median()) for z in (h.k < h.n/2, h.k >= h.n/2)); print('does the size of the move repeat? correlation', round(a.corr(b), 2))
