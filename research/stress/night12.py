"""Night study part S, terms in PROTOCOL_night.md."""
s = open('research/stress/night11.py', encoding='utf-8').read(); exec(s[:s.index("T, *_ = full()")])
for name, day, t2 in (('OLD 5% daily, 5% second target', 5., 5.), ('NEW 3% daily, 6% second target', 3., 6.)):
    print(name, '| passed/failed edge 100, then 75')
    for k in (2, 3, 4, 5):
        T, *_ = base_account(k, '2005-02-01', '2026-03-11'); M = marks(T); f, l = np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126); m = T.R.mean(); row = []
        for r in (.5, .6, .75, 1., 1.25):
            q = [run_(*M, f, l, P0, B, r, (1 - e)*m, day, t2, True, False)[:, 0] for e in (1, .75)]; row.append(f'{r}% ' + ' '.join(f'{100*(o == 1).mean():.0f}/{100*(o == 0).mean():.0f}' for o in q))
        print(f'  {k} places ({len(T)} trades): ' + ' | '.join(row), flush=True)
