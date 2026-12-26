"""Live paper test of the four round 2 stock strategies (F1 market dip, F3 breakout, F4 gap up, F8 smooth leaders). No orders: it fills the table paper_r2 in data/journal.db, and monitor.py sends the ftmo book's signals to Telegram marked UNPROVEN (the owner's choice, 2026-12-20).
  python paper_r2.py            report, signals for the next US open, and exits that are due (monitor.py updates it whenever a new stock file arrives)

RULES: the chosen settings in reports/round2_summary.csv, run by the same code as the backtest (research/round2). Do not change them: a new rule needs a new table and a new start date.
FIRST SIGNAL DAY: Friday 2026-12-18, so the first entries are at Monday's open, 2026-12-21. Written before that open.
TWO BOOKS (paper_g2.py adds a third, `g2`, with its own rule and start): `ftmo` = the signals on shares FTMO lists (the one that counts). `all` = every signal in the 50 most traded, as in the backtest, for comparison only.
WHAT COUNTS: trades logged before their entry open. Later ones are marked late (PC or data was off) and left out of the averages. A signal that a data revision removes stays in the table as 'revised'.
REVIEW at 60 closed on-time trades in the ftmo book: go on only if the average is above 0 AND above random buys on the same days. At 30 closed trades, stop if the average is under -0.3R.
60 trades cannot prove an edge this small. They can show that live results are clearly worse than the test.
DIFFERENCES FROM THE BACKTEST: the market line uses about 500 large US companies instead of every liquid US stock; costs are still assumed."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, 'research/round2')
import lib, run
from falcon import data, journal
START = pd.Timestamp('2026-12-18'); FAM = {'F1': 'market dip', 'F3': 'breakout', 'F4': 'gap up', 'F8': 'smooth leaders'}; REVIEW, EARLY = 60, 30; OHLCV = ['open', 'high', 'low', 'close', 'volume']
CFG = {'F1': (10, 6, 5, 1), 'F3': (20, 3, 'ma50', 1), 'F4': (.05, 60, 3, 1), 'F8': (3, 20, 0, 1)}
TABLE = '''create table if not exists paper_r2(book text, fam text, sym text, signal text, logged_at text, late integer, status text, entry_at text, entry real, stop real, exit_at text, exit real, R real, due text, primary key(book, fam, sym, signal))'''          # ready() adds ref, dist, why
CHECK = {'F1': 'T1', 'F3': 'T2', 'F4': 'T3', 'F8': 'T4', 'G2': 'T5'}          # ids in reports/validation/final.csv
VERDICT = {'PAPER TEST': 'PAPER TEST. Passed the independent review, not proven', 'WATCH ONLY': 'WATCH ONLY. The independent review found no real edge'}
REVIEW_WHY = {'T1': 'beat random strong stocks bought on the same days, and also worked on less traded shares', 'T4': 'beat random leaders bought on the same days, but did no better than holding the Nasdaq 100',
    'T2': 'its profit came mostly from the Nasdaq rising and a few big winners', 'T3': 'ten trades made 92% of its profit', 'T5': 'buying any 2% rise after a report did almost as well'}
def record(fam):
    """The tested record and the review's verdict, from reports/validation/final.csv (2026-12-21)."""
    try: v = pd.read_csv('reports/validation/final.csv').set_index('id').loc[CHECK[fam]]
    except Exception: return []
    return ['# Tested 2005-2026', f'- {int(v.trades):,} trades, {v.win:.0f}% won, {v.R:+.2f}R average after costs (90% range {v.lo90:+.2f} to {v.hi90:+.2f}R)', f'- Worst drop at 1% risk: {v.maxdd:.0f}%. Longest losing run: {int(v.losing_run)} trades',
        f"- Verdict: {VERDICT.get(v.final, v.final)}", f"- Review note: {REVIEW_WHY.get(CHECK[fam], '')}"]
def next_report(sym, day):
    try: d = pd.read_parquet(data.RAW/'nasdaq_earnings.parquet'); d = pd.to_datetime(d[d.sym == sym].date); d = d[d >= pd.Timestamp(day)].min()
    except Exception: return '- Next earnings date: unknown'
    if pd.isna(d): return '- Next earnings date: unknown'
    n = (d - pd.Timestamp(day)).days; return f"- Next earnings report: {d:%a %d %b} ({n} days away){'. Inside the holding time: a report can jump past the stop' if n <= 30 else ''}"
FP_TEST = {'F3': ('sell', 'breakouts with a selling footprint within 0.5R above did worse: +0.06R against +0.20R'),
           'F1': ('buy', 'market-dip buys with a buying footprint within 0.5R below did better: +0.14R against +0.07R'),
           'F8': ('buy', 'smooth-leader buys with a buying footprint within 0.5R below did better: +0.21R against +0.11R')}

def footprints(b, fam, z, j, px, r):
    """Selling footprint above and buying footprint below, from daily price and volume (falcon/footprint.py)."""
    from falcon import footprint as fp
    d = pd.DataFrame({k: b.F[k].iloc[:z+1, j] for k in ('open', 'high', 'low', 'close', 'volume')}).dropna(); n = fp.near(d, len(d) - 1, px, r); L = []; t = FP_TEST.get(fam)
    for k, word, side in (('sell', 'Selling footprint above', 'sell_R'), ('buy', 'Buying footprint below', 'buy_R')):
        x = n[k]
        if x is None: L.append(f"{word}: none in the past year"); continue
        L.append(f"{word}: ${x['lo']:,.2f}-${x['hi']:,.2f}, heavy volume ({x['vol']:.1f}x) on {x['date']:%d %b %Y}, {n[side]:.1f}R away" + (f" (tested: {t[1]})" if t and t[0] == k and n[side] <= .5 else ''))
    return L

def reasons(b, fam, z, j, r=None):
    """Why the rule fired, with the numbers from the signal day's close."""
    F = b.F; c = F['close'].iloc[:, j]; v = lambda k: float(F[k].iat[z, j]); px = float(c.iat[z]); top = lambda k: f"top {max(1, round(100*(1 - v(k))))}%"; mk = 'above' if bool(F['mok'].iat[z]) else 'below'; m50 = v('ma50'); six = 100*(px/float(c.iat[z - 126]) - 1) if z >= 126 else float('nan')
    L = [f'Closed at ${px:,.2f}, {100*(px/m50 - 1):+.1f}% from its 50-day average (${m50:,.2f})']
    if fam == 'F3': hi = float(c.iloc[z - CFG['F3'][0]:z].max()); L += [f"Broke out: closed above its {CFG['F3'][0]}-day closing high of ${hi:,.2f}", f"Strength: {top('rs')} of the 50 most traded US stocks (rule: top 30%)", f'6-month move: {six:+.0f}%']
    if fam == 'F8': sm = F['smooth'].iloc[z].where(F['elig'].iloc[z]); L += [f'Smoothest steady rise: number {int(sm.rank(ascending=False).iat[j])} of the 50 most traded this week (the rule buys the top {CFG["F8"][0]})', f'6-month move: {six:+.0f}% with small daily swings', f"Strength: {top('rs')} of the 50 most traded"]
    if fam == 'F1': L += [f"US market's 2-day RSI fell to {float(F['mrsi'].iat[z]):.0f} (rule: under {CFG['F1'][0]}): a sharp market dip", f"This share is one of the {CFG['F1'][1]} strongest of the 50 most traded ({top('rs')})"]
    if fam == 'F4': g = 100*(float(F['open'].iat[z, j])/float(c.iat[z - 1]) - 1); L += [f"Gapped up {g:.1f}% at the open (rule: 5%+) and closed at or above the open", f"Volume {v('vx'):.1f} times its 50-day average (rule: 2x+)"]
    h = F['high'].iloc[max(0, z - 250):z - 5, j]; up = h[h > px]
    if len(up): d = 100*(float(up.max())/px - 1); q = f', {(float(up.max()) - px)/r:.1f}R' if r else ''; L += [f"Earlier high above: ${float(up.max()):,.2f} on {up.idxmax():%d %b %Y}, {d:+.1f}% away{q}" + (" (tested: smooth-leader trades with an old high within 0.5R did worse, +0.04R against +0.16R for the rest)" if fam == 'F8' and r and float(up.max()) - px <= .5*r else '')]
    else: L += ['No earlier high above in the past year: price is at a 1-year high']
    if r: L += footprints(b, fam, z, j, px, r)
    return L + [f'US market {mk} its 200-day average' + (' (rule met)' if mk == 'above' else '')]
def listed(): return {r['symbol'].replace('.', '-') for r in data.ftmo() if r['class'] == 'Equities'} - {'SAN'}

def panel(D=None):
    """The backtest's panel, from the live daily file."""
    if D is None: s = data.stocks(); D = {**s, **data.extra_stocks(s['AAPL'].index, False)[0]}
    D = {t: x for t, x in D.items() if t not in lib.ETF and not t.endswith('-USD')}; W = {k: pd.DataFrame({t: x[k] for t, x in D.items()}).sort_index() for k in OHLCV}; W = {k: v[W['close'].notna().sum(axis=1) > 300] for k, v in W.items()}; c, v = W['close'], W['volume']
    W['volume'] = v = v.where(v > .05*v.rolling(50, min_periods=20).median())          # days filled from Binance carry futures volume, not US volume
    a = (c*v).rolling(250, min_periods=200).mean(); first = ~pd.Series(a.index.strftime('%Y%m'), a.index).duplicated(); el = (a[first].rank(axis=1, ascending=False) <= 50).reindex(a.index).ffill().fillna(False).astype(bool) & (c > 5)
    mk = c.pct_change(fill_method=None).clip(-.5, .5).where(a.shift() > 5e6).mean(axis=1).fillna(0).add(1).cumprod(); keep = el.columns[el.any()]; return {k: v[keep] for k, v in W.items()} | dict(elig=el[keep], mkt=mk)

def bench(W):
    """One empty row is added at the end, so trades that reach it are still open."""
    W = dict(W); i = W['close'].index; new = i.append(pd.DatetimeIndex([i[-1] + pd.Timedelta(days=1)])); b = lib.Bench.__new__(lib.Bench); F = lib.feats(W, 'stock'); b.real = len(i) - 1
    F = {k: v.reindex(new) if k != 'elig' else v.reindex(new, fill_value=False) for k, v in F.items()}; b.kind, b.F, b.days, b.names = 'stock', F, new, F['close'].columns; b.day = new.values.astype('datetime64[D]').astype(np.int64); b.day[-1] = b.day[-2]
    b.np = [np.ascontiguousarray(F[k].to_numpy(float)) for k in ('open', 'high', 'low', 'close', 'atr')]; b.off = np.full(F['close'].shape, np.nan); b.el = F['elig'].to_numpy(); b.side, b.night = (x/100 for x in lib.COST['stock']); return b

def signals(b, fam):
    F = {k: v.iloc[:b.real+1] for k, v in b.F.items()}; F['mok'] = F['mok'].astype(bool); sc, kw = run.rule(F, fam, CFG[fam]); return sc.reindex(b.days), kw

def replay(b, fam, start, only=None, sig=None):
    """Closed, open and pending trades of one strategy for signals from `start` on."""
    sc, kw = sig or signals(b, fam)
    if only is not None: sc = sc.where(pd.DataFrame(np.tile(sc.columns.isin(list(only)), (len(sc), 1)), sc.index, sc.columns))
    O, H, L, C, A = b.np; z = b.real; t = b.run(sc, start, b.days[z], **kw); out = []; held = {}; free = kw.get('slots', 8); d = lambda k: str(b.days[int(k)].date()); X = None if 'ma' not in kw else b.F[kw['ma']].to_numpy(float)
    for x in t.itertuples():
        a, q, j = int(x.t0), int(x.t1), int(x.j); e = O[a, j]; r = max(kw['k']*A[a-1, j], .005*e); row = dict(fam=fam, sym=b.names[j], signal=d(a - 1), entry_at=d(a), entry=float(e), stop=float(e - r), dist=float(r), R=float(x.R))
        if q <= z:
            px = (x.R*r + e + b.side*e + b.night*e*(b.day[q] - b.day[a]))/(1 - b.side); out.append(row | dict(status='closed', exit_at=d(q), exit=float(px), due=None)); continue
        bars = np.isfinite(C[a:z+1, j]).sum(); why = 'close under the 50-day average' if X is not None and C[z, j] < X[z, j] else f"held {kw.get('hold')} days" if bars >= kw.get('hold', 10**6) else None
        out.append(row | dict(status='open', due=why)); held[j] = why
    s = sc.iloc[z]; free -= sum(v is None for v in held.values()); n = 0
    if b.days[z] >= start:
        for j in np.argsort(-s.to_numpy(float), kind='stable'):
            if not np.isfinite(s.iloc[j]) or n >= kw.get('per', 3): break
            if kw['k']*A[z, j] >= .5*C[z, j]: continue
            busy = j in held and held[j] is None; go = not busy and free > 0; n += not busy; free -= go          # standby: enters only if an open trade gaps through its stop at that open
            out.append(dict(fam=fam, sym=b.names[j], signal=d(z), status='pending' if go else 'standby', ref=float(C[z, j]), dist=float(r := max(kw['k']*A[z, j], .005*C[z, j])), stop=float(C[z, j] - r), due=None, why='\n'.join(reasons(b, fam, z, j, r))))      # a guide stop from the close; the real one is set from the open
    return out

def opens(day):
    """First US open after that day, UTC."""
    from monitor import us_open; return us_open(pd.Timestamp(day))

def ready(con):
    con.execute(TABLE); have = {r[1] for r in con.execute('pragma table_info(paper_r2)')}
    for c, k in (('ref', 'real'), ('dist', 'real'), ('why', 'text')):
        if c not in have: con.execute(f'alter table paper_r2 add column {c} {k}')

def save(con, book, rows, now):
    """Closed rows never change again."""
    ready(con); key = lambda x: (book, x['fam'], x['sym'], x['signal'])
    for x in rows:
        con.execute('insert or ignore into paper_r2(book,fam,sym,signal,logged_at,late,status) values(?,?,?,?,?,?,?)', (*key(x), str(now)[:19], int(now >= opens(x['signal'])), 'pending')); v = {k: y for k, y in x.items() if k not in ('fam', 'sym', 'signal')}
        con.execute(f"update paper_r2 set {','.join(k + '=?' for k in v)} where book=? and fam=? and sym=? and signal=? and status!='closed'", (*v.values(), *key(x)))
    live = {key(x) for x in rows}
    for r in con.execute("select book,fam,sym,signal from paper_r2 where book=? and status in ('pending','open','standby')", (book,)).fetchall():
        if tuple(r) not in live: con.execute("update paper_r2 set status=case status when 'standby' then 'unfilled' else 'revised' end, due=null where book=? and fam=? and sym=? and signal=?", tuple(r))
    con.commit()

def update(con, now=None, D=None):
    now = now or pd.Timestamp.now('UTC').tz_localize(None); b = bench(panel(D)); F = listed()
    for book, only in (('ftmo', F), ('all', None)): save(con, book, [x for f in FAM for x in replay(b, f, START, only)], now)
    return b

EXIT = {'F1': 'at the open after 5 trading days', 'F3': 'at the next open after a close below the 50-day average', 'F4': 'at the open after 60 trading days', 'F8': 'at the open after 20 trading days'}
from falcon import risk

def messages(con, now, mine=0, book='ftmo', names=FAM, exits=EXIT, note=None):
    """(key, kind, symbol, title, text, state) for one book; note(row) can add lines to a buy message, or return None to leave the row out. The caller drops keys it has already sent. falcon/notify.py gives the lines their layout."""
    ready(con); T = [dict(r) for r in con.execute("select * from paper_r2 where book=? and late=0 order by signal, fam, sym", (book,))]; out = []; up = [r for r in T if r['status'] == 'open']; m = lambda v: f'{v:,.2f}'
    for r in T:
        k = f"r2|{r['fam']}|{r['sym']}|{r['signal']}|"; nm = names[r['fam']]; s = r['sym']; more = note(r) if note else []; day = lambda d: f'{pd.Timestamp(d):%a %d %b}'; skip = 'Ignore this if you did not take the trade.'
        add = lambda what, title, *t, state='new': out.append((k + what, 'r2', s, title, '\n'.join(t), state))
        if more is None: continue
        if r['status'] == 'pending' and r['dist']:
            at = opens(r['signal']); same = [names[x['fam']] for x in up if x['sym'] == s]
            c, d = r['ref'], r['dist']; t = [f'~ {data.company(s)}', f'~ Strategy: {nm}', *(['# Why it fired', *(f'- {x}' for x in r['why'].split('\n'))] if r.get('why') else []), *record(r['fam']), '# Order', f'- Buy at the US open: {at + pd.Timedelta(0):%a %d %b, %H:%M} UTC', '| Level | From entry | Guide $', f'| Buy | | {m(c)}', f'| Stop | -{m(d)} | {m(c - d)}', *(f'| TP{k} | +{m(2*k*d)} | {m(c + 2*k*d)}' for k in (1, 2, 3)), f"- Guide prices use the {day(r['signal'])} close. Set your real levels from your own entry price.",
                '# Plan', '- TP1: sell a third and move the stop to your entry', '- TP2: sell another third', '- TP3: sell the rest', f"- Before that, sell everything {exits[r['fam']]}", '# Risk', f'- Stop is {100*d/c:.0f}% away', '- ' + risk.line('C', d), '- ' + risk.room(mine), '# Check first', *(f'- {x}' for x in more)]
            if same: t.append(f"- {s} is already open through {', '.join(same)}. A second trade doubles that risk")
            add('buy', f'UNPROVEN BUY: {s}' + (' (limit reached)' if risk.full(mine) else ''), *t, next_report(s, r['signal']), '- Read the latest news' if note else '- News not checked: read the latest headlines first', '- Tested on past data only, not proven live', 'You place every trade.', state='missed' if now >= at else 'new')
        elif r['status'] == 'open' and r['due']: add('sell', f'SELL: {s}', f'~ {data.company(s)}', f'~ Strategy: {nm} (unproven)', f"Reason: {r['due']}", f"Result: {r['R']:+.2f}R so far. Bought {day(r['entry_at'])} at ${m(r['entry'])}", 'Do: sell everything at the next US open', skip)
        elif r['status'] == 'closed': add('closed', f"CLOSED: {s} {r['R']:+.2f}R", f'~ {data.company(s)}', f'~ Strategy: {nm} (unproven)', f"Result: ${m(r['entry'])} to ${m(r['exit'])} on {day(r['exit_at'])}", 'Do: check that your own trade is closed too', skip)
        elif r['status'] == 'revised': add('cancel', f'SIGNAL WITHDRAWN: {s}', f'~ {data.company(s)}', f'~ Strategy: {nm} (unproven)', f"Reason: the prices for {day(r['signal'])} were corrected and the signal is gone", 'Do: not bought yet? Skip it. Already bought? Keep your stop, the tracker no longer follows it')
    return out

def randoms(b, only, sets=100):
    """Average R of random shares from the same list on the same signal days, same exits."""
    b.el = b.el & b.names.isin(list(only)); m = []
    for s in range(sets):
        g = np.random.default_rng(s); t = pd.concat([b.random(sc.where(pd.DataFrame(np.tile(b.names.isin(list(only)), (len(sc), 1)), sc.index, sc.columns)), START, b.days[b.real], g, True, **kw) for sc, kw in (signals(b, f) for f in FAM)]); t = t[t.t1 <= b.real]; m += [t.R.mean()] if len(t) else []
    return np.array(m)

def report(con, b=None):
    ready(con); T = pd.read_sql('select * from paper_r2 order by signal, fam, sym', con); L = ['PAPER ONLY, unproven. Signals since 2026-12-18.']
    for book in ('ftmo', 'all'):
        t = T[T.book == book]; ok = t[t.late == 0]; c = ok[ok.status == 'closed']; n = len(c); L.append(f"{'FTMO shares' if book == 'ftmo' else 'All 50 (comparison)'}: closed {n}{f' of {REVIEW} for the review' if book == 'ftmo' else ''}, open {(t.status == 'open').sum()}, waiting {(t.status == 'pending').sum()}, late {int(t.late.fillna(0).sum())}, revised {(t.status == 'revised').sum()}." + (f' {100*(c.R > 0).mean():.0f}% wins, {c.R.mean():+.2f}R average, {c.R.sum():+.1f}R total after costs.' if n else ''))
        if book == 'ftmo' and n >= 20 and b is not None: m = randoms(b, listed()); L.append(f'Random buys on the same days: {m.mean():+.2f}R; the strategies beat {100*(c.R.mean() > m).mean():.0f}%.')
        if book == 'ftmo' and n >= EARLY and c.R.mean() < -.3: L.append('STOP RULE MET: average under -0.3R.')
        if book == 'ftmo' and n >= REVIEW: L.append('REVIEW DUE: go on only if above 0 and above random buys.')
    for nm, q in (('For the next US open', T.status == 'pending'), ('Exits due at the next US open', (T.status == 'open') & T.due.notna())):
        x = T[q]; L.append(f'{nm}: ' + ('none' if x.empty else '\n' + x[['book', 'fam', 'sym', 'signal', 'stop', 'R', 'due', 'late']].round(2).to_string(index=False)))
    return '\n'.join(L)

if __name__ == '__main__':
    con = journal.connect(); b = update(con); print('bars to', b.days[b.real].date()); print(report(con, b))
