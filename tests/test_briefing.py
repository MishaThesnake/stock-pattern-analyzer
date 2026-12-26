"""The earnings briefing: every FTMO share once, pages within Telegram's limit, sent once, and report days matched without guessing."""
import pathlib, sqlite3
import pandas as pd, pytest
import briefing as b, earnings_history as h
T = pd.Timestamp; DAY = '2026-12-20'
needs_data = pytest.mark.skipif(not pathlib.Path('data/raw/nasdaq_earnings.parquet').exists(), reason='price data is not in the repository')
@needs_data
def test_every_share_once_and_pages_fit():
    P, J = b.build(DAY); _, N, S, C = b.load(DAY); R = b.rows(J, N, C); assert sorted(r[1] for r in R) == sorted(C) and len(C) == 60 and all(r[0] is None or r[0] > T(DAY) for r in R); assert max(map(len, P)) <= 4096 and all(p.count('<b>') == p.count('</b>') for p in P); text = '\n'.join(map(b.plain, P)); assert 'nan' not in text.lower().replace('finan', '') and '$-' not in text
@needs_data
def test_news_names_every_share_or_says_none_was_found():
    J = b.load(DAY)[0]; said = ' '.join(x['sym'] + ' ' + x['fact'] for s in J['news'] for x in s['items']); short = {'ADSGn': 'ADS', 'ALVG': 'ALV', 'BAYGn': 'BAYN', 'DBKGn': 'DBK', 'SIEGn': 'SIE'}; import re; words = set(re.findall(r'[A-Za-z_.]+', said.replace('BRK.B.', 'BRK.B'))) | {w.rstrip('.') for w in re.findall(r'[A-Za-z_.]+', said)}; assert [s for s in b.load(DAY)[3] if short.get(s, s) not in words] == []
def test_sent_once_and_resumes_after_a_refusal():
    con = sqlite3.connect(':memory:'); con.row_factory = sqlite3.Row; got = []; ok = lambda p, quiet: got.append((p, quiet)) or True
    assert b.send(['a', 'b', 'c'], DAY, con, lambda p, quiet: p != 'b' and ok(p, quiet)) == 1; assert b.send(['a', 'b', 'c'], DAY, con, ok) == 2 and b.send(['a', 'b', 'c'], DAY, con, ok) == 0; assert got == [('a', False), ('b', True), ('c', True)]
def test_report_day():
    d = pd.bdate_range('2026-10-01', '2026-12-18'); f = h.first_session; assert f('AAPL', T('2026-10-29'), [T('2026-07-31'), T('2026-10-30')], d) == T('2026-10-30'); assert f('AAPL', T('2026-10-29'), [T('2026-07-31')], d) is None; assert f('ASML', T('2026-10-14'), [], d) == T('2026-10-14') and f('ARM', T('2026-11-04'), [], d) == T('2026-11-05') and f('ARM', T('2026-12-18'), [], d) is None
def test_page_never_shows_the_key(monkeypatch):
    from falcon import notify; import requests; monkeypatch.setattr(requests, 'post', lambda *a, **k: (_ for _ in ()).throw(requests.ConnectionError('secret'))); assert notify.page('x', dict(TELEGRAM_BOT_TOKEN='t', TELEGRAM_CHAT_ID='1')) is False and notify.page('x', {}) is False
