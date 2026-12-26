"""Risk per trade: a setting, change it to suit yourself. Grades D and F: no trade. Tests: research/stress/books.py and limits.py. It only informs and never places a trade."""
PCT, MAX_OPEN = .75, 5
RISK = dict.fromkeys(('A+', 'A', 'B', 'C'), PCT)

def line(grade, stop_dist=None, price=None):
    p = RISK.get(grade)
    if p is None: return 'Your risk: none, grade too low to trade'
    return f'Your risk: {p:g}% of the account' + (f', {100*p/stop_dist:.2f} shares per $10,000' if stop_dist else '')

def open_trades(con):
    """Shares and markets the owner has reported as open, in either list, each counted once."""
    import my_trades, positions
    my_trades.count(con); norm = lambda s: s.upper().replace('.', '-')          # count() makes the table
    return len({norm(r[0]) for r in con.execute("select sym from my_trades where status='open'")} | {norm(r['sym']) for r in positions.opened(con)})

def full(n): return n >= MAX_OPEN
def room(n):
    if full(n): return f'LIMIT REACHED: {n} trades open, your limit is {MAX_OPEN}. Skip this one unless a trade closes first'
    return f'Open trades you told me about: {n} of {MAX_OPEN}. If more signals come than places, take the strongest stock first'
