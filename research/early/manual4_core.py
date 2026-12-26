"""Answers the manual's comparison questions from every configuration pooled. Usage: python research/early/manual4_core.py -> reports/manual4_core.csv, manual4_regime.csv, manual4_filters.csv
Pooled trades overlap heavily, so ranges resample whole months. These are descriptions of ALL variants, not trading rules."""
import sys; sys.path.insert(0, '.')          # run from the project folder
import numpy as np, pandas as pd
from falcon import fx
from manual4 import OUT, KEY, SYMS, SPLIT
from stocks17y import ci

def load():
    d = pd.read_parquet(OUT); d[KEY] = d[KEY].fillna(''); d['side'] = np.where(d.short, 'short', 'long'); d['period'] = np.where(d.entry_date < SPLIT, '2005-2016', '2017-2026'); d['entry_type'] = np.where(d.strategy == 'Trend pullback', d.a, d.entry); R = []
    for s in SYMS:          # regimes known at the close of the day before entry
        D = fx.bars(fx.hourly(s), 'D'); ax, _ = fx.adx(D); m = D.close.rolling(200).mean(); v = (fx.atr(D)/D.close); q = v.rolling(500, min_periods=250).median()
        g = pd.DataFrame(dict(strength=np.select([ax < 20, ax > 25], ['range (ADX<20)', 'trend (ADX>25)'], 'between'), up=(D.close > m).where(m.notna()).astype(float), vol=np.where(q.isna(), '', np.where(v > q, 'high volatility', 'low volatility'))), D.index).reset_index(names='k')
        x = d[d.sym == s].sort_values('entry_date'); x['before'] = x.entry_date - pd.Timedelta(hours=4); R.append(pd.merge_asof(x, g, left_on='before', right_on='k'))
    d = pd.concat(R); d['with200'] = np.where(d.up.isna(), '', np.where((d.up == 1) != d.short, 'with 200-day trend', 'against 200-day trend')); return d

def pool(d, by):
    out = []
    for k, t in d.groupby(by):
        if len(t) < 100: continue
        n = t.groupby(KEY).ngroups; lo, hi = ci(t, 1000); out.append(dict(zip(by, k)) | dict(configs=n, trades_each=round(len(t)/n), win=100*(t.R > 0).mean(), avgR=t.R.mean(), lo90=lo, hi90=hi, before_costs=(t.R + t.cost).mean()))
    return pd.DataFrame(out)

if __name__ == '__main__':
    pd.set_option('display.width', 220, 'display.max_rows', 300); d = load(); d['all'] = 'all'
    A = pd.concat([pool(d, ['strategy', 'entry_type', 'period']), pool(d, ['strategy', 'entry_type', 'all']).rename(columns={'all': 'period'})]).sort_values(['strategy', 'entry_type', 'period']); A.round(3).to_csv('reports/manual4_core.csv', index=False); print(A.round(3).to_string(index=False))
    B = pd.concat([pool(d[d[c] != ''], ['strategy', c, 'period']).rename(columns={c: 'regime'}) for c in ('strength', 'vol', 'with200', 'side')] + [pool(d, ['strategy', 'sym', 'side', 'period']).assign(regime=lambda x: x.sym + ' ' + x.side).drop(columns=['sym', 'side'])]); B.round(3).to_csv('reports/manual4_regime.csv', index=False); print(B.round(3).to_string(index=False))
    C = pd.concat([pool(d, ['strategy', c, 'period']).rename(columns={c: 'value'}).assign(setting=c) for c in ('entry', 'a', 'b', 'c', 'exit', 'tf')]); C.round(3).to_csv('reports/manual4_filters.csv', index=False)
    s = pd.read_csv('reports/manual4_all.csv').fillna({c: '' for c in KEY}); w = s[s.trades >= 40].pivot_table(index=['sym', *KEY], columns='period', values=['avgR', 't']).dropna(); g = w.groupby(level=['strategy', 'sym'])
    print(pd.DataFrame(dict(tested=g.size(), up_both=g.apply(lambda x: ((x['avgR'] > 0).all(axis=1)).sum()), rank_corr=g.apply(lambda x: x['avgR'].corr(method='spearman').iloc[0, 1]))).round(2).to_string())
