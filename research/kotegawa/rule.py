"""FINAL RULE (Kotegawa desk). Usage: python research/kotegawa/rule.py build | holdout
Universe: the 30 coins with the highest 20-day average dollar volume at the signal close, delisted coins included.
Long:  close crosses above the 20-day average + 2 sd while Bitcoin is above its 100-day average.
Short: close crosses below the 20-day average - 2 sd while Bitcoin is below its 100-day average.
Rank:  30-day return against Bitcoin (longs strongest first, shorts weakest first). At most 3 new trades a day and 5 a calendar week, one per coin.
Entry next open. Stop 2.5 x ATR20. Exit at the open after a close back across the 20-day average, or after 60 days."""
from build1 import *
KW = dict(entry='bb', rank='rel30', regime=100, sregime=100, short='bb', exit='ma20', sexit='ma20', srank='rel30', k=2.5); CAP = dict(week=5, day=3)
def wide(until):
    """Secondary check on the project's loader, which drops coins with under 300 bars and everything after a 5-day gap: here both stay, as separate coins."""
    import json, survey_check as S; from falcon import data
    out = {}; alias = {data.CRYPTO_ALIAS.get(r['symbol'][:-3], r['symbol'][:-3]) for r in data.ftmo() if r['class'] == 'Crypto'}
    for x in json.load(open('data/cache/exinfo.json'))['symbols']:
        n = x['baseAsset']; f = data.CACHE/f'{n}USDT.csv'
        if x['quoteAsset'] != 'USDT' or n in S.SKIP or not n.isascii() or (n.endswith(('UP', 'DOWN', 'BULL', 'BEAR')) and len(n) > 4 and n != 'SYRUP') or not f.exists(): continue
        d = pd.read_csv(f, index_col=0, parse_dates=True)[:until]
        for i, g in d.groupby((d.index.to_series().diff().dt.days > 5).cumsum()):
            if len(g) > 30 and ((g.high - g.low)/g.close).median() > .01: out[(n + 'USD' if n == 'BTC' else n) + (f'#{i}' if i else '')] = g
    return out
def pools(p):
    """Random baselines. any: every day in the universe. strict: also the same Bitcoin regime and the exit not already true."""
    T1 = pd.DataFrame(True, p.days, p.syms); m = p.ma(20); up = p.up(100); dn = p.btc < p.btc.rolling(100).mean()
    return dict(any={1: T1, -1: T1}, strict={1: (p.c > m).mul(up, axis=0).astype(bool), -1: (p.c < m).mul(dn, axis=0).astype(bool)})
def full(p, a, b, mid, old):
    B = books(p, **KW); t = pick(p, B, a, b, **CAP); out = dict(rule=stats(t, a, b, mid))
    for n, q in pools(p).items():
        r = rand(p, t, B, q); out['rule'][f'random_{n}'] = round(r.mean(), 3); out['rule'][f'random_{n}_max_of_20'] = round(r.max(), 3)
        for s, g in t.groupby('side'): out['rule'][f'random_{n}_{"long" if s > 0 else "short"}'] = round(rand(p, g, B, q).mean(), 3)
    for s, n in ((1, 'longs only'), (-1, 'shorts only')): out[n] = stats(t[t.side == s], a, b, mid)
    out['trades in coins FTMO lists'] = stats(t[t.sym.isin(old)], a, b, mid)
    keep = p.member; p.member = p.c.notna() & pd.DataFrame({s: s in old for s in p.syms}, index=p.days); out['rule run on FTMO list (hindsight)'] = stats(pick(p, B, a, b, **CAP), a, b, mid); p.member = keep
    return t, pd.DataFrame(out).T
if __name__ == '__main__':
    mode = sys.argv[1]; f = pathlib.Path('research/kotegawa/trades.csv'); pd.set_option('display.width', 300, 'display.max_rows', 99, 'display.max_colwidth', 90)
    if mode == 'holdout' and f.exists(): print(pd.read_csv('research/kotegawa/holdout.csv', index_col=0).T.to_string()); sys.exit('The hold-out has been used. Saved result shown; it is not run again.')
    a, b, mid = (START, BUILD_END, None) if mode == 'build' else (HOLD, END, None); old, w = load(b); t, s = full(Panel(w), a, b, mid, old)
    q = Panel(wide(b)); s.loc['rule, wider loader'] = pd.Series(stats(pick(q, books(q, **KW), a, b, **CAP), a, b, mid)); print(s.T.to_string())
    s.to_csv(f'research/kotegawa/{mode}.csv')
    if mode == 'holdout': t.assign(side=t.side.map({1: 'long', -1: 'short'})).to_csv(f, index=False)
