"""Do RSI2 and/or GAP lift the 70%-win account to one trade a week? Written before running (26 Dec 2026).

Account: as win70_acct.py (FTMO's shares, long only, 5 places, most traded first, one trade per share).
Base: DIP (.3, 2/3, 3 ATR trail) + STOCH (.3, 2/3, no trail), fixed earlier.
Added exits (x R target, share sold, trail), picked from the 2005-15 rows of win70.csv only:
  R1 RSI2 (.5, .5, 3)   highest average R with 70% wins     R2 RSI2 (.3, 2/3, 3)  highest win rate
  G1 GAP  (.5, .5, 3)   highest average R with 70% wins     G2 GAP  (.3, .5, 3)   highest R at the highest win rate
Combinations, 9 in all: base; +R1; +R2; +G1; +G2; +R1+G1; +R1+G2; +R2+G1; +R2+G2.
PASS MARK, in 2005-15 AND in 2016-26: 1.0 trade a week or more, 70.0% wins or more, average R above zero.
CHOICE: among combinations passing in 2005-15, the highest total R a year in 2005-15. 2016-26 does not change it.
"""
s = open('research/stress/win70_acct.py', encoding='utf-8').read(); exec(s[:s.rindex("if __name__ == '__main__':")])
R1, R2, G1, G2 = ('RSI2', (.5, .5, 3., False)), ('RSI2', (.3, 2/3, 3., False)), ('GAP', (.5, .5, 3., False)), ('GAP', (.3, .5, 3., False))
BASE = [('DIP', DIPV), ('STOCH', PULV)]
COMBOS = [('base', []), ('+R1', [R1]), ('+R2', [R2]), ('+G1', [G1]), ('+G2', [G2]), ('+R1+G1', [R1, G1]), ('+R1+G2', [R1, G2]), ('+R2+G1', [R2, G1]), ('+R2+G2', [R2, G2])]
def stats(rules, a, z):
    t = account(rules, a, z); days = W.days[(W.days >= a) & (W.days < z)]; allw = days.to_period('W').unique()
    used = W.days[np.minimum(t.s.to_numpy() + 1, len(W.days) - 1)].to_period('W').unique()      # week of the buy
    wk = (pd.Timestamp(z) - pd.Timestamp(a)).days/7; empty = ~allw.isin(used); run = best = 0
    for e in empty: run = run + 1 if e else 0; best = max(best, run)
    c = t.sort_values('z').R.cumsum()
    return dict(n=len(t), pw=len(t)/wk, win=100*(t.R > 0).mean(), R=t.R.mean(), yr=t.R.sum()/wk*52.18, empty=100*empty.mean(), gap=best, run2=100*(t.RR >= 2).mean(), dd=(c.cummax().clip(lower=0) - c).max())
ok = lambda q: q['pw'] >= 1 and q['win'] >= 70 and q['R'] > 0
res = {(lab, p): stats(BASE + add, a, z) for lab, add in COMBOS for p, a, z in (('05-15', A, B), ('16-26', B, Z))}
for (lab, p), q in res.items():
    print(f"{lab:8s}{p} n {q['n']:4d} {q['pw']:.2f}/wk win {q['win']:.1f}% R {q['R']:+.3f} {q['yr']:+.1f}R/yr empty weeks {q['empty']:.0f}% longest {q['gap']} runner2R+ {q['run2']:.1f}% drop {q['dd']:.1f}R")
good = [lab for lab, _ in COMBOS if ok(res[lab, '05-15'])]
pick = max(good, key=lambda l: res[l, '05-15']['yr']) if good else None
print('pass 2005-15:', good, '| chosen:', pick, '| pass both:', [l for l in good if ok(res[l, '16-26'])])
