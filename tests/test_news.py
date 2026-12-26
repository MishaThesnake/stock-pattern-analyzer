import pandas as pd, pytest, requests
from falcon import journal, news
import monitor
REAL = news.lines; NOW = pd.Timestamp('2026-12-23 12:00')
item = lambda t, d, s='Reuters': f'<item><title>{t} - {s}</title><pubDate>{d}</pubDate><source url="x">{s}</source></item>'
XML = ('<rss><channel>' + item('Visa raises dividend', 'Tue, 22 Dec 2026 10:00:00 GMT') + item('Visa raises dividend', 'Tue, 22 Dec 2026 09:00:00 GMT', 'CNN') + item('Visa faces antitrust probe', 'Mon, 21 Dec 2026 10:00:00 GMT')
       + item('Embassy halts visa fraud cases', 'Tue, 22 Dec 2026 10:00:00 GMT') + item('Markets rally', 'Tue, 22 Dec 2026 10:00:00 GMT') + item('Visa old story', 'Tue, 01 Dec 2026 10:00:00 GMT') + '</channel></rss>').encode()
class R:
    content = XML
    def raise_for_status(self): pass

def test_only_recent_named_headlines_once_and_risk_first(monkeypatch):
    monkeypatch.setattr(requests, 'get', lambda *a, **k: R()); L = REAL('Visa', 'V', NOW)
    assert L[0] == '# News' and L[1].startswith('- ⚠️ Visa faces antitrust probe (Reuters') and 'raises dividend' in L[2] and len(L) == 4 and '2 headlines' in L[3]

def test_a_failed_lookup_says_so(monkeypatch):
    def bad(*a, **k): raise requests.ConnectionError
    monkeypatch.setattr(news.time, 'sleep', lambda s: None); monkeypatch.setattr(requests, 'get', bad); assert 'could not be loaded' in REAL('Visa', 'V', NOW)[1]

def test_news_joins_new_buys_once(tmp_path, monkeypatch):
    n = []; monkeypatch.setattr(news, 'lines', lambda *a, **k: n.append(1) or ['# News', '- hello']); con = journal.connect(tmp_path/'j.db')
    for _ in range(2): monitor.add(con, 'a', 'r2', 'V', 'UNPROVEN BUY: V', 'x\n- News not checked: read the latest headlines first\ny')
    monitor.add(con, 'b', 'r2', 'V', 'SELL: V', 'x'); monitor.add(con, 'c', 'r2', 'V', 'UNPROVEN BUY: V', 'x', state='missed')
    b = {r['key']: r['body'] for r in con.execute('select key, body from alerts')}; assert len(n) == 1 and b == {'a': 'x\ny\n# News\n- hello', 'b': 'x', 'c': 'x'}
