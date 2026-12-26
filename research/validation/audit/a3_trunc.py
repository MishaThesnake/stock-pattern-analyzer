"""Attack 1: cut the raw price files at past dates, rebuild every panel and signal from the cut files, and compare with the signals from the full files. Usage: a3_trunc.py YYYY-MM-DD"""
from common import *
import os, tempfile; os.chdir(ROOT)
import lib, run as r2, run3, paper_r2, world, signals as X
from falcon import data
cut = T(sys.argv[1]); keepL, readp, stq = data.stocks_long, pd.read_parquet, data.stooq
def signals():
    """All signals of A1, T1-T5 from lib.panel in its current state, plus A2/B1 metals."""
    S = {}; W, line, _ = world.load('stock')
    for s, d in W.items(): sig, p = X.orders('A1', d, 'stock', d.rs, (10, 2.5, 5)); k = np.flatnonzero(sig & d.elig.to_numpy()); S |= {('A1', s, d.index[i]): (round(float(p['lim'].iloc[i]/d.close.iloc[i]), 6), round(float(p['sdist'].iloc[i]/d.close.iloc[i]), 6), round(float(d['rank'].iloc[i]), 5)) for i in k}
    b = run3.bench('G2'); F = dict(b.F); F['mok'] = b.F['mok'].astype(bool)
    for key, fam in (('T1', 'F1'), ('T2', 'F3'), ('T3', 'F4'), ('T4', 'F8'), ('T5', 'G2')):
        sc, kw = run3.rule(b.F, fam, (.1, -99, 20, 1)) if fam == 'G2' else r2.rule(F, fam, paper_r2.CFG[fam]); v = sc.stack().dropna(); atr = b.F['atr']/b.F['close']; S |= {(key, s, d): (round(float(x), 5), round(float(atr.at[d, s]), 6), 0) for (d, s), x in v.items()}
    M, _, _ = world.load('metal')
    for st, g in (('A2', (20, 2., 50)), ('B1', (20, 1., 1.))):
        for s, d in M.items(): sig, p = X.orders(st, d, 'metal', d.rs, g); q = p.get('sabs', d.close.to_numpy() - np.asarray(p.get('sdist', np.nan)) if 'sdist' in p else None); S |= {(st, s, d.index[i]): (round(float(np.asarray(q)[i]), 4), 0, 0) for i in np.flatnonzero(sig)}
    return S
full = signals(); tmp = pathlib.Path(tempfile.mkdtemp(prefix='falcon_audit_'))
def cutread(p, *a, **k):
    d = readp(p, *a, **k); return d[d['date'] <= cut] if 'us_all' in str(p) else d
def cutearn(p, *a, **k):
    d = cutread(p, *a, **k); return d[pd.to_datetime(d.announced_at, utc=True) <= cut.tz_localize('UTC') + pd.Timedelta(days=1)] if 'earnings.parquet' in str(p) else d
pd.read_parquet = cutearn; data.stocks_long = lambda: {t: x.loc[:cut] for t, x in keepL().items() if len(x.loc[:cut])}; data.stooq = lambda *a, **k: {s: x.loc[:cut] for s, x in stq(*a, **k).items()}
lib.CACHE = tmp; world.OUT = tmp; part = signals()
rows = []
for key in ('A1', 'A2', 'B1', 'T1', 'T2', 'T3', 'T4', 'T5'):
    a = {k: v for k, v in full.items() if k[0] == key and k[2] <= cut}; b = {k: v for k, v in part.items() if k[0] == key}; both = a.keys() & b.keys(); diff = [k for k in both if max(abs(x - y) for x, y in zip(a[k], b[k])) > 1e-4*max(1, abs(a[k][0]))]
    rows.append(dict(cut=str(cut.date()), id=key, full=len(a), cut_file=len(b), same=len(both), only_full=len(a.keys() - b.keys()), only_cut=len(b.keys() - a.keys()), other_numbers=len(diff), example=str(sorted(a.keys() ^ b.keys(), key=str)[:2])[:120]))
D = pd.DataFrame(rows); show(D); p = pathlib.Path(__file__).parent/'out_trunc.csv'; D.to_csv(p, mode='a', header=not p.exists(), index=False)
import shutil; shutil.rmtree(tmp)
