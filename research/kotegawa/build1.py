"""Build period only: data is cut at 2022-06-30 before anything is computed."""
from lib import *
BUILD_END = T('2022-06-30')
def books(p, n=20, sdm=2., entry='bb', regime=0, rank='rel30', exit='ma20', k=2.5, maxb=60, short=False, sexit='ma10', srank='rel30', sregime=100):
    c = p.c; m20 = p.ma(n); sd = sdm/2*c.rolling(n).std(ddof=0); hh = lambda n: p.h.shift().rolling(n).max(); ll = lambda n: p.l.shift().rolling(n).min(); T1 = pd.DataFrame(True, p.days, p.syms)
    x = lambda a, b: (a > b) & (a.shift() <= b.shift()); wid = (4*sd/m20)
    E = {'bb': lambda: x(c, m20 + 2*sd), 'don20': lambda: c > hh(20), 'don50': lambda: c > hh(50), 'don10': lambda: c > hh(10), 'bbsq': lambda: x(c, m20 + 2*sd) & (wid.shift() < wid.shift().rolling(100).median())}
    L = {'ma20': lambda n=1: c < m20, 'ma10': lambda: c < p.ma(10), 'll10': lambda: c < ll(10), 'never': lambda: ~T1}
    def S(r):
        if r == 'vol': return p.dv/p.dv.shift().rolling(20).mean()
        if r == 'liq': return p.dv.rolling(20).mean()
        if r == 'len': return sum((c > hh(n)).astype(float) for n in (10, 20, 50, 100)) + p.rel(30).rank(axis=1, pct=True)/10
        return p.rel(int(r[3:]))
    en = E[entry]()
    if regime: en = en.mul(p.up(regime), axis=0).astype(bool)
    B = [(en, S(rank), 1, k, L[exit]().to_numpy(bool), maxb)]
    if short:
        down = p.btc < p.btc.rolling(sregime).mean(); se = {'don20': c < ll(20), 'don10': c < ll(10), 'bb': x(m20 - 2*sd, c)}[short].mul(down, axis=0).astype(bool)
        sl = {'ma10': c > p.ma(10), 'ma20': c > m20, 'hh10': c > hh(10)}[sexit]; B.append((se, -p.rel(int(srank[3:])), -1, k, sl.to_numpy(bool), maxb))
    return B
def run(p, name, cap={}, a=START, b=BUILD_END, **kw):
    B = books(p, **kw); t = pick(p, B, a, b, **cap); return dict(config=name, **stats(t, a, b)), t
def log(rows):
    f = pathlib.Path('research/kotegawa/configs.csv'); d = pd.DataFrame(rows)
    if f.exists(): d = pd.concat([pd.read_csv(f), d])
    d.drop_duplicates('config', keep='last').to_csv(f, index=False)
def go(p, C):
    R = []
    for kw in C:
        cap = kw.pop('cap', {}); name = ' '.join(f'{k}={v}' for k, v in {**kw, **cap}.items()); R.append(run(p, name, cap, **kw)[0])
    log(R); d = pd.DataFrame(R); pd.set_option('display.width', 330, 'display.max_columns', 40, 'display.max_colwidth', 140); print(d.drop(columns=['longs', 'min_year', 'days_held']).to_string(index=False)); return d
if __name__ == '__main__':
    _, w = load(BUILD_END); p = Panel(w)
    free = dict(week=99, day=99)
    go(p, [dict(entry='bb', cap=free), dict(entry='don20', exit='ll10', k=2, cap=free),                  # uncapped, to compare with the survey
           dict(entry='bb', rank='rel30'), dict(entry='bb', rank='vol'), dict(entry='bb', rank='len'), dict(entry='bb', rank='rel90'), dict(entry='bb', rank='liq'),
           dict(entry='don20', rank='rel30'), dict(entry='don20', rank='vol'), dict(entry='don20', rank='rel90'),
           dict(entry='bb', rank='rel30', regime=50), dict(entry='bb', rank='rel30', regime=100), dict(entry='bb', rank='rel30', regime=200), dict(entry='bb', rank='vol', regime=100), dict(entry='don20', rank='rel30', regime=100)])
