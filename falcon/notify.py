"""Delivers alerts to the owner. Keys live in .env (gitignored): TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID, or NTFY_TOPIC. The PC pop-up needs no setup."""
import base64, html, os, pathlib, subprocess, requests
ROOT = pathlib.Path(__file__).resolve().parent.parent
TOAST = r'''
$ErrorActionPreference='Stop'
[void][Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime]
$x=[Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02)
$t=$x.GetElementsByTagName('text'); [void]$t.Item(0).AppendChild($x.CreateTextNode($env:FP_TITLE)); [void]$t.Item(1).AppendChild($x.CreateTextNode($env:FP_BODY))
$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
$n=[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id)
if ($n.Setting -ne 'Enabled') { exit 3 }
$n.Show([Windows.UI.Notifications.ToastNotification]::new($x)); Start-Sleep -Milliseconds 500
'''

def settings(path=None):
    p = path or ROOT/'.env'; out = {}
    if p.exists():
        for line in p.read_text(encoding='utf-8-sig').splitlines():
            if '=' in line and not line.lstrip().startswith('#'): k, v = line.split('=', 1); out[k.strip()] = v.strip().strip('"\'')
    return out

def channel(s=None):
    s = settings() if s is None else s
    return 'telegram' if s.get('TELEGRAM_BOT_TOKEN') and s.get('TELEGRAM_CHAT_ID') else 'ntfy' if s.get('NTFY_TOPIC') else None

HEAD = {'CONFIRMED BUY': '🟢', 'UNPROVEN BUY': '🟡', 'WATCHLIST': '👀', 'SELL HALF': '🟠', 'TP': '💰', 'STOP TOUCHED': '🛑', 'STOP AND TARGET': '🛑', 'TARGET TOUCHED': '💰', 'BREAKEVEN TOUCHED': '🛡️', 'SELL': '🔴', 'MOVE STOP': '🛡️', 'SIGNAL WITHDRAWN': '🚫', 'MONITOR PROBLEM': '🔧', 'TEST': '🧪', 'SAMPLE': '🧪'}
SECTION = {'News': '📰', 'Order': '📋', 'Plan': '🎯', 'Risk': '⚖️', 'Why': '💡', 'Why it fired': '💡', 'Tested 2005-2026': '📊', 'Check first': '⚠️', 'What to do': '👉', 'Details': '📊'}
def table(rows):
    """Aligned columns: words to the left, numbers to the right. Kept under 34 characters so a phone does not wrap it."""
    w = [max(len(r[k]) for r in rows) for k in range(len(rows[0]))]; return '\n'.join('  '.join(v.ljust(w[k]) if k == 0 else v.rjust(w[k]) for k, v in enumerate(r)).rstrip() for r in rows)
def blocks(body):
    """A message body is plain lines: "~ subtitle", "# section", "| table | row", "- point", "Label: text"; anything else is a note."""
    out = []; rows = []
    for x in body.split('\n') + ['']:
        if x.startswith('| '): rows.append([v.strip() for v in x[2:].split('|')]); continue
        if rows: out.append(('table', table(rows))); rows = []
        k, _, v = x.partition(': '); kind = next((n for m, n in (('~ ', 'sub'), ('# ', 'section'), ('- ', 'point')) if x.startswith(m)), None)
        if kind: out.append((kind, x[2:]))
        elif k == 'Do' and v: out += [('section', 'What to do'), ('text', v[0].upper() + v[1:])]
        elif v and len(k) < 24: out.append(('label', (k, v)))
        elif x: out.append(('note', x))
    return out
def pretty(title, body):
    """Telegram version. One emoji for the message and one per section; the words stay the same as in the saved alert."""
    e = html.escape; icon = ('✅' if ' +' in title else '❌') if title.startswith('CLOSED') else next((v for k, v in HEAD.items() if title.startswith(k)), '🔔'); out = [f"{icon} <b>{e(title.replace(': ', ' · ', 1))}</b>"]; last = 'sub'
    for kind, v in blocks(body):
        if kind in ('section', 'note') and last != kind or last == 'sub' and kind != 'sub': out.append('')
        out.append({'sub': lambda: e(v), 'section': lambda: f"{SECTION.get(v, '▪️')} <b>{e(v)}</b>", 'table': lambda: f'<pre>{e(v)}</pre>', 'point': lambda: f'• {e(v)}', 'text': lambda: e(v), 'label': lambda: f'<b>{e(v[0])}:</b> {e(v[1])}', 'note': lambda: f'<i>{e(v)}</i>'}[kind]()); last = kind
    return '\n'.join(out)
def simple(body):
    """The same message without layout, for pop-ups and for when Telegram refuses the layout."""
    return '\n'.join(v.upper() if k == 'section' else f'{v[0]}: {v[1]}' if k == 'label' else f'- {v}' if k == 'point' else v for k, v in blocks(body))

def phone(title, body, chart=None, s=None):
    """Send to the phone. True only when the service accepted the text. A picture that fails does not undo that."""
    s = settings() if s is None else s; c = channel(s); pic = pathlib.Path(chart) if chart and pathlib.Path(chart).exists() else None; ok = False
    if not c: return False
    try:
        if c == 'telegram':
            u = f"https://api.telegram.org/bot{s['TELEGRAM_BOT_TOKEN']}/"; say = lambda **k: requests.post(u + 'sendMessage', timeout=30, data=dict(chat_id=s['TELEGRAM_CHAT_ID'], **k)); r = say(text=pretty(title, body[:3700]), parse_mode='HTML')
            if r.status_code == 400: r = say(text=f'{title}\n\n{simple(body)}'[:4000])          # Telegram refused the layout: send plain text rather than nothing
            ok = r.ok and r.json().get('ok') is True
            if ok and pic: requests.post(u + 'sendPhoto', timeout=60, data=dict(chat_id=s['TELEGRAM_CHAT_ID'], caption=pretty(title[:900], '').strip(), parse_mode='HTML'), files=dict(photo=(pic.name, pic.read_bytes())))
        else:
            u = s.get('NTFY_SERVER', 'https://ntfy.sh').rstrip('/'); r = requests.post(u, timeout=30, json=dict(topic=s['NTFY_TOPIC'], title=title, message=simple(body)[:3900], priority=4)); ok = r.ok and bool(r.json().get('id'))
            if ok and pic: requests.put(f"{u}/{s['NTFY_TOPIC']}", timeout=60, data=pic.read_bytes(), headers=dict(Filename=pic.name, Title=title.encode('ascii', 'ignore').decode()))
    except (requests.RequestException, ValueError): pass          # no details: the address contains the token
    return ok

def page(text, s=None, quiet=False):
    """One ready-made HTML message to Telegram, without link previews; quiet = no sound. True only when Telegram accepted it."""
    s = settings() if s is None else s
    if channel(s) != 'telegram': return False
    try: r = requests.post(f"https://api.telegram.org/bot{s['TELEGRAM_BOT_TOKEN']}/sendMessage", timeout=30, data=dict(chat_id=s['TELEGRAM_CHAT_ID'], text=text, parse_mode='HTML', disable_web_page_preview='true', disable_notification=str(quiet).lower())); return r.ok and r.json().get('ok') is True
    except (requests.RequestException, ValueError): return False          # no details: the address contains the token

def toasts_on():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\PushNotifications') as k: return winreg.QueryValueEx(k, 'ToastEnabled')[0] != 0
    except OSError: return True          # Windows leaves the value out when pop-ups are on

def desktop(title, body):
    """Windows pop-up. True when Windows accepted it, which does not prove anyone saw it."""
    try:
        r = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand', base64.b64encode(TOAST.encode('utf-16-le')).decode()], env={**os.environ, 'FP_TITLE': title, 'FP_BODY': simple(body)[:300]},
                           capture_output=True, timeout=40, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)); return r.returncode == 0
    except (OSError, subprocess.SubprocessError): return False
