import re
from falcon import notify
S = dict(TELEGRAM_BOT_TOKEN='k', TELEGRAM_CHAT_ID='1')
class R:
    def __init__(s, code): s.status_code, s.ok = code, code == 200
    def json(s): return dict(ok=s.ok)
def test_layout_keeps_every_word_and_is_valid_html():
    b = '~ Strategy: a <b> & c\n# Order\n| Level | Price\n| Stop | 1.00\n- Buy <now>\nReason: x\nDo: sell\nYou place every trade.'; t = notify.pretty('UNPROVEN BUY: X', b); assert t.startswith('🟡 <b>UNPROVEN BUY · X</b>') and '<pre>Level  Price\nStop    1.00</pre>' in t and 'a &lt;b&gt; &amp; c' in t and '• Buy &lt;now&gt;' in t and '<b>What to do</b>\nSell' in t
    for tag in ('b', 'i', 'pre'): assert len(re.findall(f'<{tag}>', t)) == len(re.findall(f'</{tag}>', t))
    plain = notify.simple(b); assert all(w in plain for w in ('a <b> & c', 'ORDER', 'Stop    1.00', 'Buy <now>', 'Reason: x', 'WHAT TO DO', 'Sell', 'You place every trade.')) and not re.search(r'^[#~|]', plain, re.M)
def test_tables_fit_a_phone():
    assert max(map(len, notify.table([['Level', 'From entry', 'Guide $'], ['Stop', '-1,108.68', '10,404.16'], ['TP3', '+6,652.08', '11,164.92']]).split('\n'))) <= 34
def test_win_loss_and_sell_icons():
    assert [notify.pretty(t, '')[0] for t in ('CLOSED: X +1.00R', 'CLOSED: X -1.00R', 'SELL: X', 'CONFIRMED BUY: X')] == ['✅', '❌', '🔴', '🟢']
def test_plain_text_is_sent_when_the_layout_is_refused(monkeypatch):
    sent = []; monkeypatch.setattr(notify.requests, 'post', lambda u, **k: sent.append(k['data']) or R(400 if 'parse_mode' in k['data'] else 200)); assert notify.phone('T', 'Stop: 1', s=S) and len(sent) == 2 and sent[1]['text'] == 'T\n\nStop: 1'
def test_one_message_when_accepted(monkeypatch):
    sent = []; monkeypatch.setattr(notify.requests, 'post', lambda u, **k: sent.append(k['data']) or R(200)); assert notify.phone('T', 'b', s=S) and len(sent) == 1
