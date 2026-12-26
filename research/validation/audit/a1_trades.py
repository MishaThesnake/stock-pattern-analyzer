"""Attacks 4, 5, 7 and part of 8 from the saved trades: years, concentration, costs, markets, FTMO names, market-relative results."""
from common import *
from falcon import data
PAN = pd.read_pickle(ROOT/'data/cache/r2/stock.pkl'); C, O, E = PAN['close'], PAN['open'], PAN['elig']
FT = {r['symbol'].replace('.', '-') for r in data.ftmo() if r['class'] == 'Equities'}
ew = (C.pct_change(fill_method=None).where(E.shift().fillna(False).astype(bool))).mean(axis=1).fillna(0); EW = (1 + ew).cumprod()
rows, cost, conc, mk, ft, rel = [], [], [], [], [], []
for i, c in CAND + NEAR:
    t = trades(i, c); y = t.entry_date.dt.year; n = len(t); R = t.R.to_numpy(); s = np.sort(R)[::-1]; tot = R.sum(); lo, hi, p = mci(t)
    loy = {a: t.R[y != a].mean() for a in sorted(y.unique())}; worst = min(loy, key=loy.get)
    blocks = [(2005, 2009), (2010, 2014), (2015, 2019), (2020, 2026)]; inb = [t.R[(y >= a) & (y <= b)] for a, b in blocks]; outb = [t.R[~((y >= a) & (y <= b))].mean() for a, b in blocks]
    a16, a21 = t[y >= 2016], t[y >= 2021]
    rows.append(dict(id=i, cls=c, n=n, R=t.R.mean(), lo90=lo, hi90=hi, p0=p, worst_year_out=worst, R_without=loy[worst], **{f'{a}-{b%100}': (x.mean() if len(x) else np.nan) for (a, b), x in zip(blocks, inb)}, min_block_out=np.nanmin(outb), R16=a16.R.mean(), n16=len(a16), lo90_16=mci(a16)[0], R21=a21.R.mean(), n21=len(a21), lo90_21=mci(a21)[0], up_years=f"{(t.groupby(y).R.sum() > 0).sum()}/{y.nunique()}"))
    conc.append(dict(id=i, cls=c, totalR=tot, top5=s[:5].sum()/tot, top10=s[:10].sum()/tot, R_less10=s[10:].mean(), R_less1pct=s[max(1, n//100):].mean(), best_names=dict(t.groupby('sym').R.sum().nlargest(4).round(1)), R_less_best3names=t[~t.sym.isin(t.groupby('sym').R.sum().nlargest(3).index)].R.mean(), R_less_best10names=t[~t.sym.isin(t.groupby('sym').R.sum().nlargest(10).index)].R.mean() if t.sym.nunique() > 12 else np.nan, names=t.sym.nunique(), names_up=(t.groupby('sym').R.sum() > 0).mean()))
    if c in NIGHT:
        # A2 sells a part at 3R; financing here is on the full size, so slightly too high for it
        atr = t.r/dict(A1=2.5, A2=2., B1=np.nan, T1=2.5, T2=3., T3=3., T4=3., T5=3., A3=2.5).get(i, np.nan); stop = t.gross <= -.98; f = (atr/t.r).fillna(.5) ; sl = lambda k: (t.R - stop*k*f).mean()
        cost.append(dict(id=i, cls=c, R=t.R.mean(), gross=t.gross.mean(), cost_R=t.cost.mean(), swap_R=t.swap.mean(), stopped=stop.mean(), be_spread_x=1 + t.R.mean()/t.cost.mean(), be_side_pct=100*SIDE[c]*(1 + t.R.mean()/t.cost.mean()), be_swap_x=1 + t.R.mean()/t.swap.mean(), stop_slip_10=sl(.1), stop_slip_25=sl(.25), swap_x2=(t.R - t.swap).mean(), hard=(t.R - t.cost - t.swap - stop*.1*f).mean()))
    for s_, x in t.groupby('sym') if c in ('metal', 'index', 'fx') else []: mk.append(dict(id=i, cls=c, market=s_, n=len(x), R=x.R.mean(), R16=x[x.entry_date.dt.year >= 2016].R.mean(), before16=x[x.entry_date.dt.year < 2016].R.mean(), total=x.R.sum(), lo90=mci(x)[0] if len(x) > 15 else np.nan))
    if c == 'stock':
        a, b = t[t.sym.isin(FT)], t[~t.sym.isin(FT)]; ft.append(dict(id=i, ftmo_n=len(a), ftmo_R=a.R.mean(), ftmo_lo90=mci(a)[0], rest_n=len(b), rest_R=b.R.mean(), rest_lo90=mci(b)[0], ftmo16=a[a.entry_date.dt.year >= 2016].R.mean(), rest16=b[b.entry_date.dt.year >= 2016].R.mean()))
        px = ndx().reindex(C.index).ffill(); d0, d1 = t.entry_date, t.exit_date
        m = px.open.reindex(d1).to_numpy()/px.open.reindex(d0).to_numpy() - 1; g = EW.reindex(d1).to_numpy()/EW.shift().reindex(d0).to_numpy() - 1; k = (t.e/t.r).to_numpy()
        x = t.assign(vs_ndx=t.gross - m*k, vs_ew=t.gross - g*k, ndx=m*k, ew=g*k); b_ = np.polyfit(m*k, t.gross, 1); lo1, _, p1 = mci(x, 'vs_ndx'); lo2, _, p2 = mci(x, 'vs_ew'); rel.append(dict(id=i, n=n, gross=t.gross.mean(), ndx_same_days=np.nanmean(m*k), members_same_days=np.nanmean(g*k), minus_ndx=x.vs_ndx.mean(), lo90=lo1, p=p1, minus_members=x.vs_ew.mean(), lo90m=lo2, pm=p2, beta=b_[0], alpha_R=b_[1]))
for nm, v in (('YEARS', rows), ('CONCENTRATION', conc), ('COSTS', cost), ('MARKETS', mk), ('FTMO', ft), ('VERSUS THE MARKET (same days, same money)', rel)): print('\n' + nm); show(pd.DataFrame(v)); pd.DataFrame(v).round(4).to_csv(pathlib.Path(__file__).parent/f"out_{nm.split()[0].lower()}.csv", index=False)
print('\nFTMO swaps', [(r['symbol'], r['swap_long'], r['swap_type'], r['commission']) for r in data.ftmo() if r['class'] == 'Metals' or r['symbol'] in ('NVDA', 'AAPL', 'TSLA', 'MSFT')])
