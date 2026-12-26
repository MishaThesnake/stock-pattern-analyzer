"""Pass mark 6 of PROTOCOL_win70.md: one account, 5 places, FTMO's shares, most traded share first, one trade per share."""
s = open('research/stress/win70.py', encoding='utf-8').read(); exec(s[:s.index("if __name__ == '__main__':")])
W = World(lib.panel('stock')); ft = W.nm.isin(list(paper_r2.listed())); A, B, Z = '2005-02-01', '2016-01-01', '2026-03-11'
DIPV, PULV = (.3, 2/3, 3., False), (.3, 2/3, 0., False)
def account(rules, a, z, cap=5):
    X = pd.concat([W.table(n, v, a, z, ft) for n, v in rules]).sort_values(['s', 'raw'], ascending=[True, False]); held = []; out = []
    for r in X.itertuples():
        held = [h for h in held if h[0] >= r.s + 1]
        if len(held) >= cap or any(h[1] == r.j for h in held): continue
        held.append((r.z, r.j)); out.append(r)
    return pd.DataFrame(out)
if __name__ == '__main__':
    for lab, rules in (('DIP 70', [('DIP', DIPV)]), ('PULLBACK 70', [('STOCH', PULV)]), ('both 70', [('DIP', DIPV), ('STOCH', PULV)]), ('both, own exits', [('DIP', None), ('STOCH', None)])):
        for a, z in ((A, B), (B, Z)):
            t = account(rules, a, z); wk = (pd.Timestamp(z) - pd.Timestamp(a)).days/7; days_ = t.s.nunique(); c = t.sort_values('z').R.cumsum(); hold = (t.z - t.s).mean()
            w = t.R[t.R > 0].mean(); l = t.R[t.R <= 0].mean(); weeks = pd.DatetimeIndex(t.day).to_period('W').nunique()
            print(f'{lab:16s}{a[:4]}-{z[:4]} {len(t):4d} trades, {len(t)/wk:.2f} a week, weeks with a trade {100*weeks/wk:.0f}%, {100*(t.R > 0).mean():.1f}% wins, {t.R.mean():+.3f}R (win {w:+.2f} / loss {l:+.2f}), runner 2R+ {100*(t.RR >= 2).mean():.1f}%, whole trade 1R+ {100*(t.R >= 1).mean():.1f}%, best {t.R.max():+.1f}R, {t.R.sum()/wk*52.18:+.1f}R a year, worst drop {(c.cummax().clip(lower=0) - c).max():.1f}R, held {hold:.0f} days')
