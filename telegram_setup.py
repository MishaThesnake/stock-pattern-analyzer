"""Connects Falcon Peak to the owner's Telegram. Run it on the PC: python telegram_setup.py --window
Asks for the bot key with hidden typing, saves it only in .env (gitignored), links the one chat that sends the code shown, then sends a test."""
import getpass, pathlib, re, secrets, sys, time
import requests
from falcon import notify
ENV = notify.ROOT/'.env'

def save(path, **new):
    keep = [l for l in (path.read_text(encoding='utf-8-sig').splitlines() if path.exists() else []) if l.split('=', 1)[0].strip() not in new]
    path.write_text('\n'.join(keep + [f'{k}={v}' for k, v in new.items()]) + '\n', encoding='utf-8')

def call(token, method, **kw):
    """Errors are reported without the address, because it contains the key."""
    try: r = requests.get(f'https://api.telegram.org/bot{token}/{method}', params=kw, timeout=40); return r.json() if r.status_code in (200, 400, 401, 404, 409) else dict(ok=False, description=f'HTTP {r.status_code}')
    except (requests.RequestException, ValueError) as e: return dict(ok=False, description=f'no connection ({type(e).__name__}), is the internet on?')

def find_chat(token, code, wait=300):
    """The private chat that sent exactly this code, so a stranger who finds the bot cannot get the alerts."""
    end, nxt = time.time() + wait, None
    while time.time() < end:
        u = call(token, 'getUpdates', timeout=20, **({'offset': nxt} if nxt else {}))
        if not u.get('ok'): print('Telegram says:', u.get('description')); time.sleep(5); continue
        for x in u['result']:
            nxt = x['update_id'] + 1; m = x.get('message') or {}
            if (m.get('text') or '').strip() == code and m['chat']['type'] == 'private': return m['chat']['id']

def connect(token, say):
    """Returns True once the phone has received the test message."""
    if not re.fullmatch(r'\d{6,}:[\w-]{30,}', token): say('That does not look like a bot key. Nothing was saved. Copy the whole key from BotFather and try again.'); return False
    me = call(token, 'getMe')
    if not me.get('ok'): say(f"Not accepted: {me.get('description')}. Nothing was saved."); return False
    code = f'{secrets.randbelow(10**6):06d}'; say(f"Key accepted.\nOn your phone, open @{me['result']['username']}, press Start, then send this code:\n\n{code}\n\nWaiting up to 5 minutes...")
    chat = find_chat(token, code)
    if chat is None: say('No code arrived, so nothing was saved. Try again.'); return False
    save(ENV, TELEGRAM_BOT_TOKEN=token, TELEGRAM_CHAT_ID=chat); ok = notify.phone('TEST from Falcon Peak', 'Alerts will arrive here. This is not a trade.')
    say('CONNECTED. Check your phone for the test message. You can close this window.' if ok else 'Saved, but the test message failed. Tell Claude.'); return ok

def main(): connect(getpass.getpass('Paste the bot key from BotFather and press Enter (nothing will show): ').strip(), print)

def window():
    import queue, threading, tkinter as tk
    w = tk.Tk(); w.title('Falcon Peak: connect Telegram'); w.geometry('560x330'); w.attributes('-topmost', True); q = queue.Queue(); F = ('Segoe UI', 11)
    tk.Label(w, text='Paste the bot key from BotFather (you will see dots):', font=F).pack(pady=(18, 6)); box = tk.Entry(w, show='\u2022', width=52, font=F); box.pack(ipady=4); row = tk.Frame(w); row.pack(pady=10)
    msg = tk.Label(w, text='', font=F, wraplength=520, justify='center'); msg.pack(pady=4)
    def paste():
        try: box.delete(0, 'end'); box.insert(0, w.clipboard_get().strip())
        except tk.TclError: msg['text'] = 'Nothing to paste. Copy the key first.'
    def go(*_):
        if str(b['state']) == 'disabled': return
        b['state'] = 'disabled'; msg['text'] = 'Checking...'; k = box.get().strip()
        def work():
            try: ok = connect(k, lambda t: q.put(('say', t)))
            except Exception as e: q.put(('say', f'Something went wrong ({type(e).__name__}). Tell Claude.')); ok = False
            q.put(('end', ok))
        threading.Thread(target=work, daemon=True).start()
    def poll():
        while not q.empty():
            a, v = q.get()
            if a == 'say': msg['text'] = v
            elif not v: b['state'] = 'normal'
            else: box.delete(0, 'end')
        w.after(200, poll)
    tk.Button(row, text='Paste', font=F, width=10, command=paste).pack(side='left', padx=6); b = tk.Button(row, text='Connect', font=F, width=10, command=go); b.pack(side='left', padx=6); box.bind('<Return>', go); box.focus_force(); poll(); w.mainloop()

if __name__ == '__main__': window() if '--window' in sys.argv else main()
