from build1 import *
from concurrent.futures import ProcessPoolExecutor
N = dict(entry='bb', rank='rel30', regime=100, sregime=100, short='bb', exit='ma20', sexit='ma20', k=2.5); C4 = dict(week=4, day=2)
V = [dict(cap=dict(week=4, day=2, slots=8)), dict(cap=dict(week=5, day=2, slots=8)), dict(cap=dict(week=5, day=2, slots=10)), dict(cap=dict(week=5, day=3)), dict(cap=dict(week=3, day=2)), dict(cap=dict(week=99, day=99)),
     dict(regime=50, sregime=50, n=20, cap=dict(week=5, day=2, slots=10)), dict(regime=150, sregime=150), dict(regime=200, sregime=200), dict(k=2.), dict(k=3.), dict(n=15), dict(n=30), dict(sdm=1.5), dict(sdm=2.5), dict(rank='rel90', srank='rel90'), dict(rank='rel14', srank='rel14'), dict(rank='vol')]
def init():
    global P; _, w = load(BUILD_END); P = Panel(w)
def one(v):
    kw = {**N, **v}; cap = kw.pop('cap', C4); return run(P, ' '.join(f'{k}={x}' for k, x in {**kw, **cap}.items()), cap, **kw)[0]
if __name__ == '__main__':
    with ProcessPoolExecutor(3, initializer=init) as ex: R = list(ex.map(one, V))
    log(R); d = pd.DataFrame(R); d['config'] = [str(v) for v in V]; pd.set_option('display.width', 330, 'display.max_columns', 40, 'display.max_colwidth', 140); print(d.drop(columns=['longs', 'days_held']).to_string(index=False))
