"""The live paper tracker gives the same trades as the round 2 backtest, also when days arrive one by one."""
import sqlite3
import numpy as np, pandas as pd, pytest
import paper_r2 as p
lib, run = p.lib, p.run
def db(): c = sqlite3.connect(':memory:'); c.row_factory = sqlite3.Row; return c
def world(n=700, m=60, seed=4):
    r = np.random.default_rng(seed); i = pd.bdate_range('2024-07-01', periods=n); g = .09*(r.random((n, m)) < .02); c = pd.DataFrame(50*np.exp(np.cumsum(r.normal(0, .02, (n, m)) + .08*(r.random((n, m)) < .03) + r.normal(0, .012, (n, 1)) + g, 0)), i, [f'S{k}' for k in range(m)]); o = c.shift().fillna(50)*np.exp(r.normal(0, .02, (n, m)) + .8*g); h = np.maximum(o, c)*1.004; l = np.minimum(o, c)*.996
    return dict(open=o, high=h, low=l, close=c, volume=pd.DataFrame(r.lognormal(10, 1., (n, m))*(1 + 3*(g > 0)), i, c.columns), elig=c > 0, mkt=c.pct_change().mean(axis=1).fillna(0).add(1).cumprod())
W = world(); A = W['close'].index[420]; cut = lambda n: {k: v.iloc[:n] for k, v in W.items()}

@pytest.mark.parametrize('fam', list(p.FAM))
def test_same_trades_as_the_backtest(fam, monkeypatch):
    monkeypatch.setattr(lib, 'panel', lambda kind: W); b = lib.Bench('stock'); sc, kw = run.rule(b.F, fam, p.CFG[fam]); t = b.run(sc, A, b.days[-1], **kw); want = t[t.exit_date < b.days[-1]]
    got = pd.DataFrame(p.replay(p.bench(W), fam, A)); c = got[got.status == 'closed']; key = lambda s, e, r: {(a, str(pd.Timestamp(d).date())): x for a, d, x in zip(s, e, r)}; w, g = key(want.sym, want.entry_date, want.R), key(c.sym, c.entry_at, c.R)
    assert len(w) > 2 and set(w) <= set(g); np.testing.assert_allclose([g[k] for k in w], list(w.values())); a = W['open'].stack()
    for x in c.itertuples():          # the exit price shown is a real price of that day
        d = pd.Timestamp(x.exit_at); assert W['low'].at[d, x.sym] - 1e-6 <= x.exit <= W['high'].at[d, x.sym] + 1e-6
def test_settings_are_the_tested_ones():
    s = pd.read_csv('reports/round2_summary.csv').set_index('fam').cfg; assert all(str(p.CFG[f]) == s[f] for f in p.FAM)
def test_day_by_day_equals_one_look_back(monkeypatch):
    monkeypatch.setattr(p, 'START', A); monkeypatch.setattr(p, 'opens', lambda d: pd.Timestamp(d) + pd.offsets.BDay(1) + pd.Timedelta(hours=14)); con = db(); closed = {}; planned = {}
    for n in range(421, 520):
        b = p.bench(cut(n)); rows = [x for f in p.FAM for x in p.replay(b, f, A)]; p.save(con, 'all', rows, b.days[b.real] + pd.Timedelta(hours=23))
        for r in con.execute("select * from paper_r2 where status='closed'"): k = tuple(r)[:4]; assert closed.setdefault(k, tuple(r)) == tuple(r)
        new = {(x['fam'], x['sym'], x['signal']) for x in rows if x['status'] in ('open', 'closed')}; assert all(k in planned for k in new); planned |= {(x['fam'], x['sym'], x['signal']): 1 for x in rows if x['status'] in ('pending', 'standby')}
    assert len(closed) > 20 and con.execute('select max(late) from paper_r2').fetchone()[0] == 0; assert {(x['fam'], x['sym'], x['signal']) for x in rows if x['status'] == 'closed'} == {k[1:] for k in closed}
def test_late_revised_and_frozen(monkeypatch):
    con = db(); x = dict(fam='F3', sym='AMD', signal='2026-12-18', status='pending', stop=1., due=None); p.save(con, 'ftmo', [x], pd.Timestamp('2026-12-20')); p.save(con, 'ftmo', [x | dict(sym='PLTR')], pd.Timestamp('2026-12-21 15:00')); assert {r['sym']: (r['late'], r['status']) for r in con.execute('select * from paper_r2')} == {'AMD': (0, 'revised'), 'PLTR': (1, 'pending')}
def test_messages_once_each_and_only_for_the_ftmo_book(monkeypatch):
    import monitor; con = db(); con.execute(monitor.TABLE); x = dict(fam='F3', sym='AMD', signal='2026-12-18', status='pending', ref=500., dist=100., stop=400., due=None); early = pd.Timestamp('2026-12-20'); st = dict(stock_file='a', r2_file='a')
    p.save(con, 'ftmo', [x, x | dict(sym='V', status='standby')], early); p.save(con, 'all', [x | dict(sym='PANW')], early); M = p.messages(con, early); assert [m[0] for m in M] == ['r2|F3|AMD|2026-12-18|buy'] and M[0][5] == 'new' and '0.75 shares per $10,000' in M[0][4] and '| Stop | -100.00 | 400.00' in M[0][4] and '| TP3 | +600.00 | 1,100.00' in M[0][4] and 'told me about: 0 of 5' in M[0][4] and 'Mon 21 Dec, 14:30 UTC' in M[0][4] and 'UNPROVEN' in M[0][3]
    assert p.messages(con, pd.Timestamp('2026-12-21 14:30'))[0][5] == 'missed'          # 09:30 New York
    for a in M*2: monitor.add(con, *a[:5], None, a[5])
    assert con.execute('select count(*) from alerts').fetchone()[0] == 1
    y = x | dict(status='open', entry_at='2026-12-21', entry=505., stop=405., R=.5); p.save(con, 'ftmo', [y], early); assert p.messages(con, early) == []
    p.save(con, 'ftmo', [y | dict(due='close under the 50-day average')], early); m = p.messages(con, early); assert len(m) == 1 and m[0][3].startswith('SELL: AMD')
    p.save(con, 'ftmo', [y | dict(status='closed', exit_at='2026-12-28', exit=405., R=-1.)], early); m = p.messages(con, early); assert len(m) == 1 and m[0][3].startswith('CLOSED: AMD -1.00R')
def test_a_withdrawn_signal_is_announced_only_if_it_was_sent(monkeypatch):
    import monitor; con = db(); con.execute(monitor.TABLE); x = dict(fam='F3', sym='AMD', signal='2026-12-18', status='pending', ref=500., dist=100., stop=400., due=None); now = pd.Timestamp('2026-12-20'); p.save(con, 'ftmo', [x, x | dict(sym='V')], now); monitor.add(con, 'r2|F3|AMD|2026-12-18|buy', 'r2', 'AMD', '', ''); p.save(con, 'ftmo', [], now)
    monitor.paper_stocks(con, dict(stock_file='a', r2_file='a')); assert [r['sym'] for r in con.execute("select sym from alerts where key like '%cancel'")] == ['AMD']
def test_no_orders_and_sending_is_left_to_the_monitor():
    s = open(p.__file__, encoding='utf-8').read(); assert 'import notify' not in s and 'notify.phone' not in s and 'order_send' not in s and 'requests' not in s
def test_a_fault_never_stops_the_monitor_and_runs_once_per_file(monkeypatch):
    import monitor; monkeypatch.setattr(monitor, 'log', lambda t: None); st = dict(stock_file='a'); n = []
    def bad(con): raise RuntimeError
    monkeypatch.setattr(p, 'messages', lambda con, now, mine=0: []); monkeypatch.setattr(p, 'update', bad); monitor.paper_stocks(db(), st); assert st['r2_error'] == 'RuntimeError' and 'r2_file' not in st
    monkeypatch.setattr(p, 'update', lambda con: n.append(1) or p.bench(W)); monitor.paper_stocks(db(), st); monitor.paper_stocks(db(), st); assert len(n) == 1 and st['r2_error'] is None

def test_buy_message_explains_itself():
    import paper_r2 as P
    L = P.record('F8'); assert L[0].startswith('# Tested') and any('Verdict: PAPER TEST' in x for x in L) and any('WATCH ONLY' in x for x in P.record('F3'))
    assert P.next_report('ZZZZ', '2026-12-21') == '- Next earnings date: unknown'
