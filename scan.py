"""Daily scan. Alerts only, never places trades. Usage: python scan.py [--offline]"""
import sys, pathlib, pandas as pd
import direction
from falcon import build, data, journal, mt5, trend
from falcon.engine import order
from falcon.grades import table
NAME = dict(trend='Minervini trend breakout', rsi2dip='RSI-2 dip', kote='Kotegawa dip'); RANK = ['A+', 'A', 'B', 'C', 'D', 'F']

def why(st, f, g):
    if st == 'trend': x = f"20-day-high close in a full uptrend, {100*(f.close/f.ma50-1):.0f}% above its 50-day MA"
    elif st == 'rsi2dip': x = f"RSI-2 at {f.rsi2:.0f} in an uptrend, top {max(1, round(100*(1-f.rs)))}% relative strength"      # only stocks have a strength rank
    else: x = f"{100*(1-f.close/f.ma25):.0f}% below its 25-day MA"
    return f"{x}. History: {g['win']:.0f}% wins, {g['avgR']:+.2f}R over {g['n']} trades"

def find(B, now=None):
    """Signals on each book's last completed bar. Returns (rows, left out because of grade, too old to scan)."""
    now = now or pd.Timestamp.now('UTC').tz_localize(None).normalize(); age = lambda b: (now - b.f.index[-1]).days
    us = B['AAPL'].f.index[-1] if 'AAPL' in B else None      # a stock that is behind Apple's last bar would give a late signal
    stale = sorted(s for s, b in B.items() if b.cls in build.LIVE and (age(b) > (2 if b.cls == 'crypto' else 4) or b.cls == 'stock' and us is not None and b.f.index[-1] < us)); G = table(); rows, skipped = [], []
    for s, b in B.items():
        if s in stale or b.cls not in build.LIVE: continue
        f = b.f.iloc[-1]
        for st in build.LIVE[b.cls]:
            if not f[st]: continue
            g = G[st, b.cls]
            if RANK.index(g['grade']) > 3: skipped.append(f"{s} {NAME[st]} ({g['grade']}, {g['avgR']:+.2f}R)"); continue
            if not trend.ok(f, b.cls): skipped.append(f"{s} {NAME[st]} (market trend is down: needs {trend.WORDS[b.cls]})"); continue
            lim, dist = order(st, f); e = lim or f.close
            rows.append(dict(signal_date=str(b.f.index[-1].date()), sym=s, cls=b.cls, strat=st, grade=g['grade'], plan_entry=e, plan_stop=e - dist(e), _w=why(st, f, g), _m=lim is None))
    rows.sort(key=lambda r: (RANK.index(r['grade']), r['sym'])); return rows, skipped, stale

def main(offline=False):
    notes = []
    if not offline:
        try: data.refresh_stocks()
        except Exception as e: notes.append(f'Stock download failed ({type(e).__name__}); using the saved file.')
    bad, gone = [], []; B = build.books(refresh=not offline, failed=bad, extra=True, dropped=gone); now = pd.Timestamp.now('UTC').tz_localize(None).normalize()
    if bad: notes.append(f"Live price download failed for {', '.join(bad)}; using saved prices.")
    if gone: notes.append(f"Not scanned, a huge price jump may be an unadjusted split: {', '.join(gone)}.")
    rows, skipped, stale = find(B, now)
    con = journal.connect(); journal.update(con, B); L = [f"# Falcon Peak scan, {pd.Timestamp.now():%Y-%m-%d %H:%M}", '']
    px = lambda v: f'{v:,.2f}' if v >= 10 else f'{v:.5g}'
    if rows:
        L += ['| Grade | Symbol | Setup | Entry | Stop | Why |', '|---|---|---|---|---|---|']
        for r in rows:
            L.append(f"| {r['grade']} | {r['sym']} | {NAME[r['strat']]} | {'next open, about ' if r['_m'] else 'buy limit '}{px(r['plan_entry'])} | {px(r['plan_stop'])} | {r['_w']} |"); journal.log(con, {k: v for k, v in r.items() if k[0] != '_'})
    else: L.append('**No trades today.** Nothing met the rules.')
    below = {s: B[s].f.close.iloc[-1] < B[s].f.ma200.iloc[-1] for s in ('XAUUSD', 'BTCUSD')}
    L += ['', f"- Regime: gold {'below' if below['XAUUSD'] else 'above'} and Bitcoin {'below' if below['BTCUSD'] else 'above'} their 200-day MA." + (' Do not start a new challenge.' if all(below.values()) else '')]
    L.append('- Market trend rule: ' + '; '.join(f"{trend.WORDS[c]}: {'yes, buys allowed' if trend.ok(B[s].f.iloc[-1], c) else 'NO, buys blocked'}" for c, s in (('stock', 'AAPL'), ('crypto', 'BTCUSD')) if s in B) + '. Metals have no such rule.')
    if skipped: L.append(f"- Left out, because the setup loses money there or the market trend is down: {'; '.join(skipped)}.")
    if stale: L.append(f"- Not scanned, data too old: {', '.join(stale)}.")
    L += ['- '+n for n in notes] + ['- Grades rate how the setup tested on that market, not the odds of this one trade. Prices are data-feed prices, not FTMO quotes.']
    try: mt5.write(B, rows, stale, con)
    except Exception as e: L.append(f'- MT5 chart file failed ({type(e).__name__}: {e}).')
    try: L += [''] + direction.report(con)
    except Exception as e: L += ['', f'- Direction forecast failed ({type(e).__name__}: {e}).']      # never block the trade scan
    out = '\n'.join(L); p = pathlib.Path(f'reports/scan-{pd.Timestamp.now():%Y-%m-%d}.md'); p.write_text(out, encoding='utf-8'); print(out); print('\nsaved', p)
if __name__ == '__main__': main('--offline' in sys.argv)
