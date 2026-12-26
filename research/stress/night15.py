"""Night study part W, terms in PROTOCOL_night.md."""
s = open('research/stress/night11.py', encoding='utf-8').read(); exec(s[:s.index("T, *_ = full()")])
import paper_r2; mask = F['close'].columns.isin(list(paper_r2.listed())); yrs = 21.1
for lab, mk, only in (('all, best three', None, ('RSI2', 'DIP', 'STOCH')), ('FTMO, best three', mask, ('RSI2', 'DIP', 'STOCH')), ('FTMO, without pullback', mask, ('RSI2', 'DIP'))):
    T, *_ = base_account(5, '2005-02-01', '2026-03-11', mk, only=only); M = marks(T); f, l = np.searchsorted(M[0], B), np.searchsorted(M[0], B + 126); m = T.R.mean(); y = days[T.a].year
    print(f'{lab}: {len(T)} trades, {len(T)/yrs/52.18:.1f} a week (2016 on {(y > 2015).sum()/10.2/52.18:.1f}), {m:+.3f}R ({T.R[y <= 2015].mean():+.3f} / {T.R[y > 2015].mean():+.3f})')
    for name, day, t2 in (('5% daily', 5., 5.), ('3% daily', 3., 6.)):
        print('  ', name, ' | '.join(f'{r}%: ' + ' '.join(f'{100*(o == 1).mean():.0f}/{100*(o == 0).mean():.0f}' for o in (run_(*M, f, l, P0, B, r, (1 - e)*m, day, t2, True, False)[:, 0] for e in (1, .75))) for r in (.5, .6, .75)), flush=True)
