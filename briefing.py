"""Earnings and news briefing for every FTMO share, to Telegram and reports/briefing_<date>.md. Facts and history only: no signals, no sizes.
  python briefing.py           write the report and show the messages
  python briefing.py send      also send them to Telegram, each once
Run scripts/fetch_calendar.py and earnings_history.py first. News and company-stated dates are typed in by hand with their source in briefs/<date>.json."""
import html, json, pathlib, sys, time
import pandas as pd
from falcon import data, journal, notify
e = html.escape; LIMIT = 3900; usd = lambda v: f"{'-' if v < 0 else ''}${abs(v):.2f}"
WHEN = {'pre-market': 'before the open', 'after-hours': 'after the close'}
def load(day):
    J = json.loads(pathlib.Path(f'briefs/{day}.json').read_text(encoding='utf-8')); N = pd.read_parquet('data/raw/nasdaq_earnings.parquet'); past = {s: sorted(x.date) for s, x in N[N.date <= day].groupby('sym')}; N = N[N.date > day].sort_values('date').drop_duplicates('sym').set_index('sym'); N.attrs = dict(past=past, day=pd.Timestamp(day)); S = pd.read_csv('reports/earnings_stats.csv').set_index('sym'); C = [r['symbol'] for r in data.ftmo() if r['class'] == 'Equities']; return J, N, S, C
def history(s, S):
    """Sentences from this share's own past reports."""
    k = s.replace('.', '-')
    if k not in S.index or S.n[k] < 4: return None
    x = S.loc[k]; parts = [f'usual move {100*x.usual:.1f}% up or down', f'rose after {int(x.up)} of {int(x.n)}']; b = []
    if x.beats: b.append(f'after a beat: up {int(x.beat_up)} of {int(x.beats)}')
    if x.misses: b.append(f'after a miss: up {int(x.miss_up)} of {int(x.misses)}')
    return parts, b, f'best {100*x.best:+.0f}%, worst {100*x.worst:+.0f}%'
def rows(J, N, C):
    """(date or None, symbol, when, sure, forecast, last year) for every share."""
    out = []
    for s in C:
        o = J['dates'].get(s); n = N.loc[s] if s in N.index else None
        if o: out.append((pd.Timestamp(o['date']) if o.get('date') else None, s, o['note'], n)); continue
        if n is not None: out.append((n.date, s, WHEN.get(n.time, ''), n)); continue
        A = N.attrs['past'].get(s, []); near = [d for d in A if pd.Timedelta(days=0) < d + pd.Timedelta(days=364) - N.attrs['day'] < pd.Timedelta(days=110)]; out.append((near[0] + pd.Timedelta(days=364), s, 'our estimate from last year', None) if near else (None, s, 'no date found', None))
    return sorted(out, key=lambda r: (r[0] is None, r[0] or 0, r[1]))
def card(r, S, names):
    d, s, when, n = r; t = [f"<b>{e(s)}</b> {e(names[s])} · {f'{d:%a %d %b}' if d is not None else 'date unknown'}, {e(when)}".rstrip(', ')]
    if n is not None and n.forecast == n.forecast: t.append(f'🎯 Forecast {usd(n.forecast)} a share' + (f', last year {usd(n.last_eps)}' if n.last_eps == n.last_eps else ''))
    h = history(s, S)
    if h: t += [f"📏 {h[0][0]}, {h[0][1]} reports", f"🔀 {' · '.join(h[1])}" if h[1] else '', f'↕️ {h[2]}']
    else: t.append('📏 No past moves measured')
    return '\n'.join(x for x in t if x)
def pages(head, cards):
    """Join cards into messages under Telegram's limit."""
    out, cur = [], head
    for c in cards:
        if len(cur) + len(c) + 2 > LIMIT: out.append(cur); cur = head + ' (more)'
        cur += '\n\n' + c
    return out + [cur]
def build(day):
    J, N, S, C = load(day); names = {r['symbol']: J['names'].get(r['symbol'], r['name'].split(',')[0]) for r in data.ftmo() if r['class'] == 'Equities'}; R = rows(J, N, C); b = lambda L: '\n'.join(e(x) for x in L); P = []
    P += pages('🗓️ <b>THE WEEK AHEAD</b>', [f"<b>{e(x['title'])}</b>\n{b(x['lines'])}" for x in J['week']])
    for sec in J['news']: P += pages(f"📰 <b>{e(sec['title'])}</b>", [f"<b>{e(x['sym'])}</b> {e(x['fact'])}\n🔮 {e(x['could'])}" for x in sec['items']])
    soon = [r for r in R if r[0] is not None]; P += pages('📊 <b>EARNINGS DATES AND PAST MOVES</b>\nMost dates are Nasdaq estimates and can change.', [card(r, S, names) for r in soon]); none = [r for r in R if r[0] is None]
    if none: P += pages('❔ <b>NO DATE YET</b>', [card(r, S, names) for r in none])
    P.append('🧠 <b>HOW TO USE THIS</b>\n\n' + '\n\n'.join(e(x) for x in J['lessons'])); return P, J
def plain(p): return html.unescape(p.replace('<b>', '').replace('</b>', ''))
def send(P, day, con, post=None):
    """Each page once. Stops at the first refusal so the order stays right; run again to go on."""
    import monitor; con.execute(monitor.TABLE); post = post or notify.page; n = 0
    for i, p in enumerate(P):
        k = f'brief|{day}|{i}'
        if con.execute("select 1 from alerts where key=? and state='sent'", (k,)).fetchone(): continue
        if not post(p, quiet=i > 0): break
        con.execute("insert or replace into alerts(key,kind,sym,created,title,body,state) values(?,?,?,?,?,?,'sent')", (k, 'brief', '', time.time(), 'Briefing', plain(p))); con.commit(); n += 1
    return n
if __name__ == '__main__':
    day = next((a for a in sys.argv[1:] if a != 'send'), str(pd.Timestamp.now().date())); P, J = build(day); out = pathlib.Path(f'reports/briefing_{day}.md')
    out.write_text('\n\n---\n\n'.join(p.replace('<b>', '**').replace('</b>', '**').replace('\n', '  \n') for p in P).replace('&amp;', '&').replace('&#x27;', "'") + '\n\n---\n\n**Sources**\n\n' + '\n'.join(f'- [{t}]({u})' for t, u in J['sources']), encoding='utf-8'); print(len(P), 'messages,', sum(map(len, P)), 'characters, longest', max(map(len, P)))
    if 'send' in sys.argv: n = send(P, day, journal.connect()); print('sent', n, 'of', len(P))
    else: print('\n\n=====\n\n'.join(map(plain, P)))
