"""Background monitor, meant to be started every 15 minutes by the Windows task "Falcon Peak monitor" (install_monitor.ps1). Research alerts only: it never places trades.
  python monitor.py            one pass
  python monitor.py status     what is running and what was sent
  python monitor.py test       send a clearly marked test message
  python monitor.py loop       a pass every 15 minutes until an alert goes out, then print it and stop (stand-in while the task is not installed)

CONFIRMED  a completed daily bar meets every rule (same code as scan.py).
WATCHLIST  close to a trigger, or through it on an unfinished bar.
MANAGE     something happened to an open paper trade.
Each alert has a key, so it is sent once."""
import json, os, pathlib, sys, time, traceback
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests
import rank, scan
from falcon import risk as riskmod
from falcon import build, chart, data, gold, journal, news, notify, trend
from falcon.engine import Book
from falcon.strategies import features
ROOT = pathlib.Path(__file__).resolve().parent; STATE = ROOT/'data/monitor.json'; LOG = ROOT/'data/monitor.log'; LOCK = ROOT/'data/monitor.lock'
NEAR, CHASE, REPEAT, GIVE_UP = .5, .5, 7, 6      # watch within 0.5 ATR; no chasing beyond 0.5R; repeat a watch alert after 7 days; retry for 6 hours
CLOSED = set(pd.to_datetime(['2026-12-25', '2027-01-01', '2027-01-18', '2027-02-15', '2027-03-26', '2027-05-31', '2027-06-18', '2027-07-05', '2027-09-06', '2027-11-25', '2027-12-24']))     # NYSE full-day holidays
TABLE = '''create table if not exists alerts(key text primary key, kind text, sym text, created real, title text, body text, chart text, desktop integer default 0, phone integer default 0, state text)'''
FOOT = 'You place every trade and choose your own size. Prices are from our data feed, so check the FTMO quote first.'
px = chart.fmt

def next_session(day):
    d = day + pd.Timedelta(days=1)
    while d.dayofweek > 4 or d in CLOSED: d += pd.Timedelta(days=1)
    return d

def us_open(day):
    """UTC time of the first US open after `day`."""
    return (next_session(day) + pd.Timedelta(hours=9.5)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None)

def log(t):
    if LOG.exists() and LOG.stat().st_size > 500000: LOG.replace(LOG.with_suffix('.old'))
    with open(LOG, 'a', encoding='utf-8') as f: f.write(f'{pd.Timestamp.now():%Y-%m-%d %H:%M:%S} {t}\n')

# ---------- alerts ----------
def add(con, key, kind, sym, title, body, pic=None, state='new'):
    con.execute(TABLE)
    if state == 'new' and title.startswith(('UNPROVEN BUY', 'CONFIRMED BUY')) and not con.execute('select 1 from alerts where key=?', (key,)).fetchone():
        try: h = news.lines(data.company(sym), sym)          # headlines are extra: a fault never holds back the alert
        except Exception: h = []; log('news failed: ' + traceback.format_exc(limit=1))
        if h: body = '\n'.join([x for x in body.split('\n') if not x.startswith('- News not checked')] + h)
    n = con.execute('insert or ignore into alerts(key,kind,sym,created,title,body,chart,state) values(?,?,?,?,?,?,?,?)', (key, kind, sym, time.time(), title, body, pic, state)).rowcount; con.commit(); return n > 0

def deliver(con, send=None, pop=None, ch=None):
    """An alert the phone service did not accept is retried each pass for 6 hours, then marked failed, never 'sent'."""
    send, pop, ch = send or notify.phone, pop or notify.desktop, ch or notify.channel(); con.execute(TABLE); n = 0
    for a in con.execute("select * from alerts where state='new' order by created").fetchall():
        d = a['desktop'] or int(pop(a['title'], a['body'])); p = int(send(a['title'], a['body'], a['chart'])) if ch else 0
        st = 'sent' if p else 'desktop only' if d and not ch else 'failed' if time.time() - a['created'] > GIVE_UP*3600 else 'new'
        con.execute('update alerts set desktop=?,phone=?,state=? where key=?', (d, p, st, a['key'])); con.commit(); n += st in ('sent', 'desktop only')
    return n

def picture(f, title, levels, key):
    try: return chart.draw(f, title, levels, ROOT/'data/charts'/(''.join(c if c.isalnum() else '-' for c in key) + '.png'))
    except Exception: log('chart failed: ' + traceback.format_exc(limit=1)); return None          # an alert without a picture beats no alert

def confirmed(con, B, rows, price, now):
    """One alert per new signal. Entries that are already gone are stored as 'missed' and not sent."""
    G = scan.table(); con.execute(TABLE); mine = riskmod.open_trades(con)
    for r in rows:
        sym, st, cls, day = r['sym'], r['strat'], r['cls'], r['signal_date']; key = f'confirmed|{sym}|{st}|{day}'
        if con.execute('select 1 from alerts where key=?', (key,)).fetchone(): continue
        new = journal.log(con, {k: v for k, v in r.items() if k[0] != '_'})
        if not new and not con.execute('select 1 from signals where sym=? and strat=? and signal_date=?', (sym, st, day)).fetchone(): continue     # a paper trade on this symbol is already open
        f = B[sym].f; x = f.iloc[-1]; e, s = r['plan_entry'], r['plan_stop']; risk = e - s; p = price.get(sym); ru = rank.rules(st, f, cls).iloc[-1]; g = G[st, cls]; gone = None
        if cls == 'stock': gone = 'the US session had already opened' if now >= us_open(f.index[-1]) else None
        elif p is None: gone = 'no live price to check the entry'
        elif p <= s: gone = 'price is already at or below the stop'
        elif p > e + CHASE*risk: gone = f'price is already {(p - e)/risk:.1f}R above the entry'
        if st == 'trend':
            t = e + 3*risk; entry = 'at market' + (f' (now {px(p)})' if p else ''); take = f'sell half at {px(t)}; the rest runs until a close below the 50-day average (now {px(x.ma50)})'; rr = '1:3 to the first target'
            bad = f"price falls to {px(s)}. If it is already above {px(e + CHASE*risk)}, skip it: don't chase"; lv = [('Entry', e, 'entry'), ('Stop', s, 'stop'), ('Sell half', t, 'target')]
        else:
            t = x.ma5; entry = 'buy limit, next US session only'; take = f'no fixed target: sell at the open after a close above the 5-day average (now {px(t)}), or after 10 days'; rr = f'about 1:{(t - e)/risk:.1f} to the 5-day average'
            bad = f'price falls to {px(s)}. If the limit does not fill that day, cancel it'; lv = [('Buy limit', e, 'entry'), ('Stop', s, 'stop'), ('5-day average', t, 'target')]
        head = f"CONFIRMED BUY: {sym} (grade {r['grade']})" + (' (limit reached)' if riskmod.full(mine) else ''); weak = ' (unproven, could be luck)' if r['grade'] == 'C' else ''
        body = '\n'.join([f'~ {data.company(sym)}', f'~ Strategy: {scan.NAME[st]}', '# Order', 'Direction: BUY', f'Entry: {entry}', '| Level | Price | Distance', f'| Entry | {px(e)} |', f'| Stop loss | {px(s)} | {-100*risk/e:+.1f}%', f"| {'Target' if st == 'trend' else '5-day avg'} | {px(t)} | {100*(t/e - 1):+.1f}%", '# Plan', riskmod.line(r['grade'], risk), riskmod.room(mine), f'Take profit: {take}', f'Risk to reward: {rr}', '# Why', f"Score: {int(ru.sum())} of {len(ru)} rules, grade {r['grade']}{weak}", f"Reason: {r['_w']}",
                          '# Check first', f'Invalid if: {bad}', FOOT])
        if gone: add(con, key, 'confirmed', sym, head, f'Not sent: {gone}.\n{body}', None, 'missed')
        else: add(con, key, 'confirmed', sym, head, body, picture(f, f'{sym}: confirmed buy, {scan.NAME[st]}', lv, key))

def watch(con, f, sym, cls, now, live=True, up=True):
    """live: f ends with today's unfinished bar (metals, crypto). Otherwise it ends with the last completed bar (stocks). up: the market trend rule allows buys."""
    if not up: return
    st = build.LIVE[cls][0]; g = scan.table()[st, cls]['grade']; ru = rank.rules(st, f, cls)
    if ru.empty or ru.index[-1] != f.index[-1] or scan.RANK.index(g) > 3: return
    if con.execute("select 1 from signals where sym=? and status in ('pending','open')", (sym,)).fetchone(): return
    x, r = f.iloc[-1], ru.iloc[-1]; lack = list(r.index[~r])
    if st == 'trend':
        hi = f.high.iloc[-21:-1].max()
        if not lack: stage, t = 'through', f'above its 20-day high of {px(hi)}, but the day is not finished'
        elif lack == ['20-day breakout'] and (hi - x.close)/f.atr.iloc[-2] <= NEAR: stage, t = 'near', f'{100*(hi/x.close - 1):.1f}% below its 20-day high; every other rule passes'
        else: return
        need = f'a daily close above {px(hi)}'; bad = 'the day closes below that level, or any trend rule breaks'; lv = [('Now', x.close, 'entry'), ('Trigger', hi, 'watch')]
    else:
        if live or lack != ['RSI-2 under 10'] or x.rsi2 >= 15: return
        stage, t = 'near', f'RSI-2 at {x.rsi2:.0f} in a strong uptrend'; need = 'another weak close that takes RSI-2 under 10'; bad = f'it closes below its 50-day average, {px(x.ma50)}'; lv = [('Last close', x.close, 'entry')]
    con.execute(TABLE)
    if con.execute('select 1 from alerts where key like ? and created>?', (f'watch|{sym}|{st}|{stage}|%', time.time() - REPEAT*86400)).fetchone(): return
    key = f'watch|{sym}|{st}|{stage}|{now:%Y-%m-%d}'
    body = '\n'.join([f'~ {data.company(sym)}', f'~ Strategy: {scan.NAME[st]} (would be a BUY)', '~ NOT a trade yet. Do not enter on this message.', '# Details', f'Price: {px(x.close)}, {t}', f"Score: {int(r.sum())} of {len(r)} rules{' so far today' if live else ''}, setup grade {g}", '# Check first', f'Needs: {need}', f'Dropped if: {bad}', 'You get a separate CONFIRMED message if it qualifies.'])
    add(con, key, 'watch', sym, f'WATCHLIST: {sym}', body, picture(f, f'{sym}: watchlist, not confirmed', lv, key))

def manage(con, B):
    """Follows open paper trades with the backtest's own exit code. Call before journal.update, which closes them."""
    for s in con.execute("select * from signals where status in ('pending','open')").fetchall():
        sym = s['sym']
        if sym not in B or s['strat'] not in build.LIVE.get(s['cls'], ()): continue
        r, p = journal.follow(B[sym], s['strat'], s['signal_date'], True)
        if p is None: continue
        def say(event, title, t): add(con, f"manage|{s['id']}|{event}", 'manage', sym, title, f"~ {data.company(sym)}\n~ Strategy: {scan.NAME[s['strat']]}\nResult: {r['R']:+.2f}R. Paper trade from {s['signal_date']}, entry {px(p.entry)}\nDo: {t}\nIgnore this if you did not take the trade.")
        if p.done: say('done', f"CLOSED: {sym} {r['R']:+.2f}R", f"check that your own trade is closed too. Ours closed on {r['exit_date']} at {px(r['exit'])} ({r['why']})"); continue
        if p.leave: say('leave', f'SELL (exit): {sym}', f'sell everything at the next open. Exit rule met: {p.leave}')
        elif p.half: say('half', f'SELL HALF: {sym}', f'sell half and keep the stop at your entry price. The first target, {px(p.entry + 3*p.r)}, was reached')
        elif p.stop >= p.entry: say('even', f'MOVE STOP: {sym}', f'move the stop up to your entry, {px(p.entry)}. The trade reached +2R')

# ---------- markets ----------
def forming(cls, pair):
    """Today's unfinished bar, or None."""
    u = 'https://fapi.binance.com/fapi/v1/klines' if cls == 'metal' else 'https://data-api.binance.vision/api/v3/klines'
    for wait in (2, 0):
        try:
            r = requests.get(u, timeout=20, params=dict(symbol=pair, interval='1d', limit=1)); r.raise_for_status(); k = r.json()[-1]
            return pd.DataFrame([[float(v) for v in k[1:6]]], columns=data.COLS, index=pd.to_datetime([k[0]], unit='ms')) if k[6] > time.time()*1000 else None
        except (requests.RequestException, IndexError, ValueError): time.sleep(wait)
    if pair == data.LIVE['XAUUSD']:          # Binance refused: gold's backup (falcon/gold.py)
        d, _ = data.futures(pair, False); b = gold.days(d) if d is not None else None; today = pd.Timestamp.now('UTC').tz_localize(None).normalize()
        if b is not None and b.index[-1] == today: return b.iloc[[-1]]

def fast(con, st, now):
    """Metals and crypto: a live look every pass, and a full check once after each UTC day ends (00:00 UTC)."""
    today = now.normalize(); new = st.get('fast_day') != str(today.date()); bad = []; raw, pair, cls, scale = {}, {}, {}, {}
    for s, d in data.stooq().items():
        if s not in data.METALS: continue
        x, ok = data.futures(data.LIVE[s], new); raw[s] = data.splice(d, x) if x is not None else d; pair[s], cls[s] = data.LIVE[s], 'metal'
        if x is not None: scale[s] = (d.close/x.close).dropna().iloc[-5:].median()
        if not ok: bad.append(s)
    for s, d in data.crypto(new, bad).items(): raw[s], cls[s], pair[s] = d, 'crypto', data.CRYPTO_ALIAS.get(s[:-3], s[:-3]) + 'USDT'
    B = trend.mark({s: Book(s, cls[s], features(d, cls[s])) for s, d in raw.items()}); want = [s for s in B if (today - raw[s].index[-1]).days <= (2 if cls[s] == 'crypto' else 4)]; price, live = {}, {}
    with ThreadPoolExecutor(6) as ex: got = dict(zip(want, ex.map(lambda s: forming(cls[s], pair[s]), want)))
    for s, k in got.items():
        if k is None: bad.append(s); continue
        k[data.COLS[:4]] *= scale.get(s, 1); price[s] = float(k.close.iloc[-1])
        if k.index[-1] > raw[s].index[-1] and (cls[s] == 'crypto' or k.index[-1].dayofweek < 5): live[s] = features(pd.concat([raw[s], k]), cls[s])
    if new:
        manage(con, B); journal.update(con, B); rows, _, stale = scan.find(B, today); last = {s: today - pd.Timedelta(days=1) for s in B}
        for s in B:
            while cls[s] == 'metal' and last[s].dayofweek > 4: last[s] -= pd.Timedelta(days=1)
        confirmed(con, B, [r for r in rows if pd.Timestamp(r['signal_date']) >= last[r['sym']]], price, now); st['stale'] = stale
        if not [s for s in want if B[s].f.index[-1] < last[s]]: st['fast_day'] = str(today.date())          # otherwise try the full check again next pass
    btc = live['BTCUSD'] if 'BTCUSD' in live else B['BTCUSD'].f if 'BTCUSD' in B else None; up = btc is not None and bool(trend.up('crypto', btc.close).iloc[-1])
    for s, f in live.items(): watch(con, f, s, cls[s], now, up=up or cls[s] == 'metal')
    return len(price), sorted(set(bad))

def slow(con, st, now):
    """Stocks: checked when the source publishes a new file (about every 4 hours)."""
    at = data.fetch('https://huggingface.co/api/datasets/stratos-org/ohlcv-750').json()['lastModified']
    if st.get('stock_file') == at: return
    data.refresh_stocks(); B = {s: b for s, b in build.books(refresh=True, extra=True).items() if b.cls == 'stock'}; manage(con, B); journal.update(con, B); rows, _, stale = scan.find(B, now.normalize()); confirmed(con, B, rows, {}, now)
    for s, b in B.items():
        if s not in stale and now < us_open(b.f.index[-1]): watch(con, b.f, s, 'stock', now, False, trend.ok(b.f.iloc[-1], 'stock'))
    st.update(stock_file=at, stock_n=len(B) - len(stale), stock_bar=str(B['AAPL'].f.index[-1].date()), stock_stale=stale)

def paper(con, st, now):
    """Silent gold paper trades (paper_gold.py), checked once an hour. A fault here never stops the alerts."""
    bar = str(now.floor('h'))
    if st.get('gold_hour') == bar: return
    try: import paper_gold; f = paper_gold.update(con); st.update(gold_hour=bar, gold_bar=str(f.d.index[-1]), gold_error=None)
    except Exception as e: st['gold_error'] = type(e).__name__; log('gold paper trades: ' + traceback.format_exc())

def send_signals(con, M):
    import my_trades
    for key, kind, sym, title, text, state in M:
        if key.endswith('|cancel') and not con.execute("select 1 from alerts where key=? and state!='missed'", (key[:-6] + 'buy',)).fetchone(): continue          # never announced, so nothing to withdraw
        if key.endswith(('|sell', '|closed')) and my_trades.known(con, *key.split('|')[1:4]): continue          # the owner's own trade has its own messages
        add(con, key, kind, sym, title, text, None, state)

def paper_stocks(con, st):
    """Paper trades of the four round 2 stock strategies (paper_r2.py), once per new stock file, and their messages, marked UNPROVEN. A fault here never stops the other alerts."""
    if not st.get('stock_file'): return
    try:
        import paper_r2
        if st.get('r2_file') != st['stock_file']: b = paper_r2.update(con); st.update(r2_file=st['stock_file'], r2_bar=str(b.days[b.real].date()))
        send_signals(con, paper_r2.messages(con, pd.Timestamp.now('UTC').tz_localize(None), riskmod.open_trades(con)))
        st['r2_error'] = None
    except Exception as e: st['r2_error'] = type(e).__name__; log('stock paper trades: ' + traceback.format_exc())

def paper_pullback(con, st):
    """Silent paper trades of the strong-stock pullback (paper_pull.py), once per new stock file. A fault here never stops the alerts."""
    if not st.get('stock_file') or st.get('pull_file') == st['stock_file']: return
    try: import paper_pull; W = paper_pull.update(con); st.update(pull_file=st['stock_file'], pull_bar=str(W['close'].index[-1].date()), pull_error=None)
    except Exception as e: st['pull_error'] = type(e).__name__; log('pullback paper trades: ' + traceback.format_exc())

def paper_win70(con, st):
    """Silent paper trades of the 70% win rate version (paper_win70.py), once per new stock file. A fault here never stops the alerts."""
    if not st.get('stock_file') or st.get('win70_file') == st['stock_file']: return
    try: import paper_win70 as p; W = p.update(con); st.update(win70_file=st['stock_file'], win70_bar=str(W['close'].index[-1].date()), win70_error=None)
    except Exception as e: st['win70_error'] = type(e).__name__; log('70% paper trades: ' + traceback.format_exc())

def paper_growth(con, st):
    """Paper trades of round 3's G2 (paper_g2.py), once per new stock file, and their messages, marked UNPROVEN. Its faults stay here."""
    if not st.get('stock_file'): return
    try:
        import paper_g2, paper_r2
        if st.get('g2_file') != st['stock_file']: st.update(g2_bad=paper_g2.update(con, paper_r2.bench(paper_r2.panel())), g2_file=st['stock_file'])
        else: paper_g2.refresh(con)
        send_signals(con, paper_g2.messages(con, pd.Timestamp.now('UTC').tz_localize(None), riskmod.open_trades(con))); st['g2_error'] = None
    except Exception as e: st['g2_error'] = type(e).__name__; log('growth paper trades: ' + traceback.format_exc())

def mine(con, st, now):
    """Reminders for the trades the owner reported (my_trades.py): targets, breakeven, stop and sell rule."""
    try:
        import my_trades
        if not my_trades.count(con): st.update(mine_ok=time.time(), mine_error=None); return
        new = st.get('mine_file') != st.get('stock_file'); daily = None
        if new: s = data.stocks(); daily = {**s, **data.extra_stocks(s['AAPL'].index, False)[0]}
        out, bad = my_trades.update(con, now, daily)
        for key, sym, title, lines in out: add(con, key, 'mine', sym, title, '\n'.join([*lines, 'Your own trade. Live prices are a copy, not the FTMO quote: check MT5.']))
        st['mine_file'] = st.get('stock_file'); st['mine_error'] = f'no live price: {bad}' if bad else None
        if not bad: st['mine_ok'] = time.time()
    except Exception as e: st['mine_error'] = type(e).__name__; log('my trades: ' + traceback.format_exc())
    if st.get('mine_error') and time.time() - st.setdefault('mine_ok', time.time()) > 3600: add(con, f'trouble|mine|{now:%Y-%m-%d}', 'trouble', '', 'MONITOR PROBLEM: your open trades', 'Your real trades have had no working price check for over an hour. Watch them in MT5 yourself.')

def own(con, st, now):
    """Stops and targets of the positions the owner reported (positions.py), long or short. Its faults stay here."""
    try:
        import my_trades, positions
        P = positions.opened(con)
        if not P: st['own_error'] = None; return
        daily = data.stocks() if st.get('own_file') != st.get('stock_file') else None; live = {}
        if my_trades.session(now) is not None: live = positions.quotes([r['sym'] for r in P]); st['own_live'] = sorted(live)
        for key, sym, title, lines in positions.update(con, now, daily, live): add(con, key, 'mine', sym, title, '\n'.join([*lines, 'Prices are from our feed, not your platform.']))
        st['own_file'] = st.get('stock_file'); st['own_error'] = None
    except Exception as e: st['own_error'] = type(e).__name__; log('own positions: ' + traceback.format_exc())

def once():
    try: os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL))
    except FileExistsError:
        if time.time() - LOCK.stat().st_mtime < 900: return
        LOCK.touch()          # left behind by a run that was killed
    try:
        st = json.loads(STATE.read_text()) if STATE.exists() else {}; con = journal.connect(); now = pd.Timestamp.now('UTC').tz_localize(None); t0 = time.time(); err = []
        try:
            n, bad = fast(con, st, now); st.update(fast_n=n, fast_bad=bad)
            if n >= 16: st['fast_ok'] = time.time()
        except Exception as e: err.append(f'metals and crypto: {type(e).__name__}'); log(traceback.format_exc())
        try: slow(con, st, now); st['stock_ok'] = time.time()
        except Exception as e: err.append(f'stocks: {type(e).__name__}'); log(traceback.format_exc())
        paper(con, st, now); paper_stocks(con, st); mine(con, st, now); own(con, st, now); paper_growth(con, st); paper_pullback(con, st); paper_win70(con, st)
        for part, name in (('fast_ok', 'metals and crypto'), ('stock_ok', 'stocks')):
            h = (time.time() - st.setdefault(part, time.time()))/3600
            if h > 6: add(con, f'trouble|{part}|{now:%Y-%m-%d}', 'trouble', '', f'MONITOR PROBLEM: {name}', f'No usable {name} data for {h:.0f} hours, so these markets are NOT being watched. The connection or the data source may be down.')
        n = deliver(con); st.update(last_error='; '.join(err), last_done=time.time()); tmp = STATE.with_suffix('.tmp'); tmp.write_text(json.dumps(st, indent=1)); tmp.replace(STATE)
        log(f"pass done in {time.time() - t0:.0f}s, live prices {st.get('fast_n')}, stocks {st.get('stock_n')}, delivered {n}" + (f', problems: {err}' if err else ''))
    finally: LOCK.unlink(missing_ok=True)

def status():
    st = json.loads(STATE.read_text()) if STATE.exists() else {}; con = journal.connect(); con.execute(TABLE); m = (time.time() - st.get('last_done', 0))/60
    print('Monitor:', f'last finished {m:.0f} minutes ago' + ('' if m < 40 else ', NOT RUNNING ON TIME') if st else 'never ran'); print('Phone messages:', notify.channel() or 'NOT SET UP', '| PC pop-ups:', 'on' if notify.toasts_on() else 'OFF in Windows settings')
    print(f"Metals and crypto with live prices: {st.get('fast_n')}; problems: {st.get('fast_bad')}; too old: {st.get('stale')}\nStocks: {st.get('stock_n')} checked to {st.get('stock_bar')}; too old: {st.get('stock_stale')}\nGold paper trades: bars to {st.get('gold_bar')} (New York + 7h); problem: {st.get('gold_error') or 'none'}\nStock paper trades: bars to {st.get('r2_bar')}; problem: {st.get('r2_error') or 'none'}\nGrowth paper trades: problem: {st.get('g2_error') or 'none'}\nYour own trades: problem: {st.get('mine_error') or 'none'}\nLast error: {st.get('last_error') or 'none'}")
    for a in con.execute('select * from alerts order by created desc limit 10'): print(f"{pd.Timestamp.fromtimestamp(a['created']):%d %b %H:%M} | {a['state']} | {a['title']}")

def loop():
    con = journal.connect(); con.execute(TABLE); t = time.time()
    while True:
        once(); new = con.execute("select * from alerts where created>? and state in ('new','sent','desktop only')", (t,)).fetchall()
        if new:
            con.execute("update alerts set state='shown in session' where state='new' and created>?", (t,)); con.commit(); [print(f"{a['title']} [{a['state']}]\n{a['body']}\nchart: {a['chart']}\n", flush=True) for a in new]; return
        time.sleep(900 - time.time() % 900)

if __name__ == '__main__':
    os.chdir(ROOT); a = sys.argv[1:]
    if a == ['status']: status()
    elif a == ['test']: print('phone:', notify.phone('TEST from Falcon Peak', 'This is a test, not a trade.') if notify.channel() else 'not set up', '| PC pop-up:', notify.desktop('TEST from Falcon Peak', 'This is a test, not a trade.'))
    elif a == ['loop']: loop()
    else: once()
