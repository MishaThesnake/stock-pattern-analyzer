import telegram_setup as t
from falcon import notify

def test_only_the_private_chat_with_the_code_is_linked(monkeypatch):
    msg = lambda i, text, kind, chat: dict(update_id=i, message=dict(text=text, chat=dict(id=chat, type=kind)))
    monkeypatch.setattr(t, 'call', lambda *a, **k: dict(ok=True, result=[msg(1, '/start', 'private', 5), msg(2, '123456', 'group', 6), msg(3, '123456', 'private', 7)])); assert t.find_chat('x', '123456') == 7

def test_save_replaces_old_keys_and_keeps_the_rest(tmp_path):
    p = tmp_path/'.env'; p.write_text('A=1\nTELEGRAM_CHAT_ID=9\n'); t.save(p, TELEGRAM_BOT_TOKEN='k', TELEGRAM_CHAT_ID=7); s = notify.settings(p)
    assert s == dict(A='1', TELEGRAM_BOT_TOKEN='k', TELEGRAM_CHAT_ID='7') and notify.channel(s) == 'telegram'

def test_bad_key_saves_nothing_and_is_not_printed(monkeypatch, tmp_path, capsys):
    k = '123456789:' + 'A'*35; monkeypatch.setattr(t, 'ENV', tmp_path/'.env'); monkeypatch.setattr(t.getpass, 'getpass', lambda *_: k); monkeypatch.setattr(t, 'call', lambda *a, **q: dict(ok=False, description='Unauthorized')); t.main()
    assert not (tmp_path/'.env').exists() and k not in capsys.readouterr().out
