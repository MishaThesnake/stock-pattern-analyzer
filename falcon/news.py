"""Latest headlines for a buy alert, from Google News' public feed (free, no key). Headlines only: they never change a signal, a grade or a level.
A failed lookup says so; it is never shown as "no news"."""
import re, time, xml.etree.ElementTree as ET
import pandas as pd, requests
DAYS, SHOW = 4, 4
RISK = re.compile(r"\b(lawsuit|sued|sues|probe|investigat\w*|downgrad\w*|fraud|recall\w*|antitrust|miss(?:es|ed)|cuts?|slash\w*|warn\w*|plunge\w*|tumbl\w*|sinks?|slump\w*|bankrupt\w*|resign\w*|halt\w*|tariff\w*|ban(?:s|ned)?|breach\w*|hack\w*|offering)\b", re.I)
STOCKPAGE = re.compile(r'stock quote|price and forecast|stock price today|share price \|', re.I)
COMMON = {'visa', 'meta', 'target', 'gap', 'snap', 'block', 'unity', 'shell', 'ferrari', 'zoom', 'apple', 'gold', 'silver'}          # also everyday words: the headline must be about markets too
MARKET = re.compile(r"\b(stocks?|shares?|earnings|revenue|profit|analysts?|investors?|dividend|price|forecast|valuation|payments?|mastercard|antitrust|market|rating|ounce|XAU\w*|XAG\w*)\b", re.I)
WARN = 'Read the latest headlines yourself before buying'

def parse(xml, name, sym, now):
    """Newest first: headlines of the past DAYS days that name the company or its ticker, once each."""
    first = re.sub(r'\W.*', '', name) or sym; hit = re.compile(rf'\b{re.escape(first)}\b|\(({re.escape(sym)}|\w+:\s?{re.escape(sym)})\)', re.I); out = []; seen = set()
    for i in ET.fromstring(xml).iter('item'):
        src = (i.findtext('source') or 'unknown source').strip(); t = (i.findtext('title') or '').strip(); t = t.removesuffix(f' - {src}').strip(); d = pd.to_datetime(i.findtext('pubDate'), utc=True, errors='coerce')
        if pd.isna(d) or not t or STOCKPAGE.search(t) or not hit.search(t) or (first.lower() in COMMON and not MARKET.search(t) and not re.search(rf'\({re.escape(sym)}\)|:\s?{re.escape(sym)}\b', t)): continue
        d = d.tz_localize(None); k = re.sub(r'\W', '', t.lower())[:60]
        if k in seen or not now - pd.Timedelta(days=DAYS) <= d <= now + pd.Timedelta(hours=1): continue
        seen.add(k); out.append((d, t, src))
    return sorted(out, reverse=True)

def lines(name, sym, now=None):
    """Lines for the message: a '# News' section. Headlines with a risk word come first and are marked."""
    name = name.split(' vs ')[0]; now = now or pd.Timestamp.now('UTC').tz_localize(None)
    for k in range(3):
        try:
            r = requests.get('https://news.google.com/rss/search', timeout=12, params=dict(q=f'"{name}" {sym} when:{DAYS}d', hl='en-US', gl='US', ceid='US:en')); r.raise_for_status(); H = parse(r.content, name, sym, now); break
        except (requests.RequestException, ET.ParseError):
            if k == 2: return ['# News', '- Headlines could not be loaded', f'- {WARN}']
            time.sleep(2)
    if not H: return ['# News', f'- No headline naming it found in the past {DAYS} days', f'- {WARN}']
    bad = [h for h in H if RISK.search(h[1])]; pick = (bad[:2] + [h for h in H if h not in bad])[:SHOW]
    return ['# News', *(f"- {'⚠️ ' if h in bad else ''}{h[1][:140]} ({h[2]}, {h[0]:%d %b})" for h in pick), f'- {len(H)} headlines in {DAYS} days, {len(bad)} with a risk word. Picked by keyword, not judged. {WARN}']
