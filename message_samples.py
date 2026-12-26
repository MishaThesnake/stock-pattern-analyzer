"""Every kind of message, built by the real code from made-up or past trades. `python message_samples.py` prints them; `python message_samples.py send` sends three marked SAMPLE."""
import sys, sqlite3
import pandas as pd
import monitor, my_trades, paper_g2, paper_r2 as p
from falcon import build, notify
def samples():
    now = pd.Timestamp('2026-12-20'); out = []; x = dict(fam='F3', sym='AMD', signal='2026-12-18', status='pending', ref=512.84, dist=108.68, stop=404.16, due=None)
    def run(**k): con = sqlite3.connect(':memory:'); con.row_factory = sqlite3.Row; p.save(con, 'ftmo', [x | k], now); return [m[3:5] for m in p.messages(con, now)]
    op = dict(status='open', entry_at='2026-12-21', entry=515., stop=406.32, R=.5); out += run() + run(**op, due='close under the 50-day average') + run(**op | dict(status='closed', exit_at='2027-01-15', exit=569.34)) + run(status='revised')
    t = dict(sym='AMD', entry=515., stop=406.32, shares=3., left=3., hit1=None, hit2=None, hit3=None, tp1=732.36, tp2=949.72, tp3=1167.08); B = lambda h, l: pd.DataFrame([dict(high=h, low=l, close=l)], index=[now])
    out += [(e[1], '\n'.join([*e[2], my_trades_foot])) for b in (B(735., 700.), B(500., 405.)) for e in my_trades.check(t, b, now)[0]]
    return out
my_trades_foot = 'Your own trade. Live prices are a copy, not the FTMO quote: check MT5.'
if __name__ == '__main__':
    S = samples()
    for title, body in S: print(notify.pretty(title, body) + '\n' + '-'*40)
    if sys.argv[1:] == ['send']:
        pick = [S[0], next(s for s in S if s[0].startswith('TP1')), next(s for s in S if s[0].startswith('SELL'))]
        print('accepted:', [notify.phone('SAMPLE, not a signal: ' + t, b) for t, b in pick])
