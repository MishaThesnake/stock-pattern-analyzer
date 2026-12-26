"""Live paper test of round 3's G2 (growth surprise drift). No orders: it fills book 'g2' of table paper_r2 and table paper_g2 in data/journal.db. monitor.py sends its signals to Telegram marked UNPROVEN (the owner's yes, 2026-12-20), except those whose growth is known to be too weak.
  python paper_g2.py            update and report (monitor.py updates it whenever a new stock file arrives)

RULE (research/round3/PROTOCOL.md, G2 as chosen in reports/round3_summary.csv): first session after an earnings report closes 2%+ up -> buy the next open; stop 3 ATR; sell at the next open after 20 sessions or a close under the 50-day. G2 itself also needs EPS growth of at least 25% and revenue growth of at least 10%.
WHAT IS LOGGED: every such rise after a report, on FTMO shares in the 50 most traded, with the growth numbers beside it. G2 = the rows whose growth passes. The others are a hindsight comparison, not a tested pass.
GROWTH comes from the SEC filing (10-Q/10-K), which can be days after the press release. Until then it is 'unknown'; the backtest assumed it was known on the day. So a live G2 signal may need the owner to read the press release.
MARKET TREND (the owner, 2026-12-21, before the first signal): Telegram buys only when the market line was above its 200-day average on the signal day (reports/market_trend.csv: +0.24R with it, +0.17R without, blocked trades -0.03R). Blocked signals are still logged with mkt=0.
REPORT TIMES: SEC 8-K item 2.02 acceptance times, free. Same choice of first session as the backtest file.
FIRST SIGNAL DAY: Friday 2026-12-18. Trades logged after their entry open are late and do not count. REVIEW at 30 closed G2 trades (about two years) or 60 of all rises, whichever is first: go on only if above 0."""
import json, pathlib, time
import numpy as np, pandas as pd, requests
import paper_r2 as r2
from falcon import data, journal
START = pd.Timestamp('2026-12-18'); KW = dict(k=3., hold=20, ma='ma50'); EPS, REV = .25, .10; DIR = pathlib.Path('data/raw/sec'); EARN = 'data/raw/earnings/earnings.parquet'
TABLE = 'create table if not exists paper_g2(sym text, signal text, reported text, rev real, eps real, known_at text, primary key(sym, signal))'
TAGS = ('RevenueFromContractWithCustomerExcludingAssessedTax', 'Revenues', 'RevenuesNetOfInterestExpense', 'SalesRevenueNet', 'RevenueFromContractWithCustomerIncludingAssessedTax')

def ready(con):
    con.execute(TABLE)
    if 'mkt' not in {r[1] for r in con.execute('pragma table_info(paper_g2)')}: con.execute('alter table paper_g2 add column mkt integer')

def get(url, path, hours):
    """SEC file, kept for `hours`. The SEC asks for at most 10 requests a second."""
    if path.exists() and time.time() - path.stat().st_mtime < hours*3600: return json.loads(path.read_text(encoding='utf-8'))
    r = requests.get(url, headers={'User-Agent': 'research-client'}, timeout=30); time.sleep(.15)
    if r.status_code == 404: return None
    r.raise_for_status(); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(r.text, encoding='utf-8'); return r.json()

def ciks(names):
    d = pd.read_parquet(EARN, columns=['ticker', 'cik', 'announced_at']).dropna(); d = d[d.ticker.isin(names)].sort_values('announced_at').drop_duplicates('ticker', keep='last'); return dict(zip(d.ticker, d.cik))

def session(t, days):
    """First session that could trade a report accepted at UTC time t; None if it is after the last bar. Same choice as the backtest file: before 16:00 New York = that day, later = the next."""
    n = pd.Timestamp(t).tz_convert('America/New_York'); d = pd.Timestamp(n.date()) + pd.Timedelta(days=int(n.hour >= 16)); k = days.searchsorted(d); return days[k] if k < len(days) else None

def releases(sub):
    """Acceptance times (UTC) of 8-K filings with item 2.02."""
    f = sub['filings']['recent']; return [pd.Timestamp(a) for a, form, it in zip(f['acceptanceDateTime'], f['form'], f['items']) if form == '8-K' and '2.02' in it.split(',')]

def reports(names, days, hours=6):
    """date x name True on the first session after a report, for the last 300 days; also {(name, session): time} and the names that failed."""
    C = ciks(names); R = pd.DataFrame(False, days, names); at = {}; bad = [n for n in names if n not in C]
    for s, c in C.items():
        try: sub = get(f'https://data.sec.gov/submissions/CIK{c}.json', DIR/f'sub_{c}.json', hours)
        except (requests.RequestException, ValueError): bad.append(s); continue
        for t in sorted(releases(sub)) if sub else []:
            if t >= pd.Timestamp(days[-1], tz='UTC') - pd.Timedelta(days=300) and (d := session(t, days)) is not None: R.at[d, s] = True; at.setdefault((s, d), t)
    return R, at, bad

def change(facts, accn, end, days):
    """(value in this filing / value a year earlier in the same filing) - 1, for the period that ends on `end` and lasts about `days`."""
    x = [(pd.Timestamp(v['start']), pd.Timestamp(v['end']), v['val']) for v in facts if v.get('accn') == accn and 'start' in v]; x = [v for v in x if abs((v[1] - v[0]).days - days) <= 20]
    now = [v for v in x if v[1] == end]; old = [v for v in x if abs((end - v[1]).days - 365) <= 12]; return (now[-1][2] - old[-1][2])/abs(old[-1][2]) if now and old and old[-1][2] else None

def growth(cik, t, hours=12):
    """(revenue growth, EPS growth, filing time) from the first 10-Q/10-K accepted within 60 days after the report at t (or up to 1 day before it); None while there is no filing."""
    f = get(f'https://data.sec.gov/submissions/CIK{cik}.json', DIR/f'sub_{cik}.json', hours)['filings']['recent']
    hit = sorted((pd.Timestamp(a), n, e, form) for a, n, e, form in zip(f['acceptanceDateTime'], f['accessionNumber'], f['reportDate'], f['form']) if form in ('10-Q', '10-K') and -1 <= (pd.Timestamp(a) - t).total_seconds()/86400 <= 60)
    if not hit: return None
    a, n, e, form = hit[0]; e = pd.Timestamp(e); span = 91 if form == '10-Q' else 365; out = []
    for tags, unit in ((TAGS, 'USD'), (('EarningsPerShareDiluted',), 'USD/shares')):
        v = None
        for tag in tags:
            j = get(f'https://data.sec.gov/api/xbrl/companyconcept/CIK{cik}/us-gaap/{tag}.json', DIR/f'{tag}_{cik}.json', hours); v = change((j or {}).get('units', {}).get(unit, []), n, e, span)
            if v is not None: break
        out.append(v)
    return (*out, a) if None not in out else None          # the numbers can reach the SEC's data a little after the filing

def rule(F, rep):
    """run3.rule G2 without the growth test, on the same columns."""
    c = F['close']; return F['raw'].where(rep.reindex(index=c.index, columns=c.columns, fill_value=False) & F['elig'] & (c >= 1.02*c.shift()) & F['raw'].notna())

def replay(b, rep, start, only):
    F = {k: v.iloc[:b.real+1] for k, v in b.F.items()}; return r2.replay(b, 'G2', start, only, sig=(rule(F, rep).reindex(b.days), dict(KW)))

def update(con, b, now=None, rep=None):
    now = now or pd.Timestamp.now('UTC').tz_localize(None); ready(con); only = sorted(r2.listed() & set(b.names)); days = b.days[:b.real+1]; at, bad = {}, []
    if rep is None: rep, at, bad = reports(only, days)
    if len(bad) > len(only)/2: raise RuntimeError(f'SEC report times missing for {len(bad)} of {len(only)} shares')
    if bad:          # an unread share must not look like a withdrawn signal
        for s, d in con.execute("select sym, signal from paper_r2 where book='g2' and status in ('pending','open','standby')").fetchall() if con.execute("select 1 from sqlite_master where name='paper_r2'").fetchone() else []:
            if s in bad and pd.Timestamp(d) in rep.index: rep.at[pd.Timestamp(d), s] = True
    rows = replay(b, rep, START, only); r2.save(con, 'g2', rows, now); C = ciks([x['sym'] for x in rows])
    for x in rows:
        con.execute('insert or ignore into paper_g2(sym,signal,reported) values(?,?,?)', (x['sym'], x['signal'], str(at.get((x['sym'], pd.Timestamp(x['signal'])), ''))[:19]))
        t = con.execute('select reported, rev from paper_g2 where sym=? and signal=?', (x['sym'], x['signal'])).fetchone()
        if t[1] is None and t[0] and (g := growth(C[x['sym']], pd.Timestamp(t[0], tz='UTC'))): con.execute('update paper_g2 set rev=?, eps=?, known_at=? where sym=? and signal=?', (g[0], g[1], str(g[2])[:19], x['sym'], x['signal']))
        con.execute('update paper_g2 set mkt=? where sym=? and signal=?', (int(b.F['mok'].at[pd.Timestamp(x['signal'])] == 1), x['sym'], x['signal']))
    con.commit(); return bad

def growth_of(con, sym, signal):
    t = con.execute('select rev, eps from paper_g2 where sym=? and signal=?', (sym, signal)).fetchone(); return ('unknown', None, None) if t is None or t[0] is None else ('strong' if t[0] >= REV and t[1] >= EPS else 'weak', t[0], t[1])

def refresh(con):
    """Look again for growth numbers of waiting and open trades whose filing was not in yet."""
    r2.ready(con); ready(con); T = con.execute("select g.sym, g.signal, g.reported from paper_g2 g join paper_r2 p on p.book='g2' and p.sym=g.sym and p.signal=g.signal where g.rev is null and g.reported!='' and p.status in ('pending','open')").fetchall(); C = ciks([t[0] for t in T]) if T else {}
    for s, d, at in T:
        if g := growth(C[s], pd.Timestamp(at, tz='UTC'), 1): con.execute('update paper_g2 set rev=?, eps=?, known_at=? where sym=? and signal=?', (g[0], g[1], str(g[2])[:19], s, d))
    con.commit()

def messages(con, now, mine=0):
    """As paper_r2.messages. Weak growth: no messages, and a buy already sent while the growth was unknown is withdrawn."""
    r2.ready(con); ready(con)
    def note(r):
        k, a, b = growth_of(con, r['sym'], r['signal']); m = con.execute('select mkt from paper_g2 where sym=? and signal=?', (r['sym'], r['signal'])).fetchone()
        return None if k == 'weak' or not (m and m[0]) else [f'Growth is strong enough: sales {a:+.0%}, profit per share {b:+.0%} on a year ago'] if k == 'strong' else [f'Growth is not in the official filing yet. Check the press release: sales up {REV:.0%}+ and profit per share up {EPS:.0%}+ on a year ago. If not, skip it']
    out = r2.messages(con, now, mine, 'g2', {'G2': 'growth after earnings'}, {'G2': 'at the open after 20 trading days, or after a close below the 50-day average'}, note)
    for s, d in con.execute("select sym, signal from paper_r2 where book='g2' and late=0 and status in ('pending','open')").fetchall():
        k, a, b = growth_of(con, s, d)
        if k == 'weak': out.append((f'r2|G2|{s}|{d}|cancel', 'r2', s, f'SIGNAL WITHDRAWN: {s}', f'~ {data.company(s)}\n~ Strategy: growth after earnings (unproven)\nReason: the filing shows sales {a:+.0%} and profit per share {b:+.0%}, too little for this rule\nDo: not bought yet? Skip it. Already bought? Keep your stop, it is your call', 'new'))
    return out

def report(con):
    r2.ready(con); ready(con); T = pd.read_sql("select p.*, g.reported, g.rev, g.eps, g.mkt from paper_r2 p left join paper_g2 g on g.sym=p.sym and g.signal=p.signal where p.book='g2' order by p.signal", con); T['growth'] = np.where(T.rev.isna(), 'unknown', np.where((T.rev >= REV) & (T.eps >= EPS), 'strong', 'weak')); L = ['Growth after reports (G2), PAPER ONLY, unproven. Signals since 2026-12-18.']
    for nm, t in (('G2, strong growth, market trend up (sent to you)', T[(T.growth == 'strong') & (T.mkt == 1)]), ('G2, strong growth', T[T.growth == 'strong']), ('All rises after a report (comparison)', T)):
        c = t[(t.late == 0) & (t.status == 'closed')]; L.append(f"{nm}: closed {len(c)}, open {(t.status == 'open').sum()}, waiting {(t.status == 'pending').sum()}, late {int(t.late.fillna(0).sum())}." + (f' {100*(c.R > 0).mean():.0f}% wins, {c.R.mean():+.2f}R average.' if len(c) else ''))
    x = T[T.status.isin(['pending', 'open'])]; return '\n'.join(L + ([x[['sym', 'signal', 'status', 'growth', 'rev', 'eps', 'stop', 'R', 'due', 'late']].round(2).to_string(index=False)] if len(x) else []))

if __name__ == '__main__':
    con = journal.connect(); b = r2.bench(r2.panel()); bad = update(con, b); print('bars to', b.days[b.real].date(), '| no SEC report times for', bad or 'none'); print(report(con))
