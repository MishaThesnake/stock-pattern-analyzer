"""Builds the validation report from the saved results. -> reports/validation/report.html"""
import json, pickle, re, html
import numpy as np, pandas as pd
R = 'reports/validation/'; D = pd.read_csv(R + 'final.csv'); J = pickle.load(open('data/cache/val/judged.pkl', 'rb')); TG = pickle.load(open('data/cache/val/together.pkl', 'rb')); G = pd.read_csv(R + 'together.csv'); CH = pd.read_csv(R + 'changes.csv'); TE = pd.read_csv(R + 'two_engines.csv'); Y = pd.read_csv(R + 'years.csv')
ds = pd.read_csv('research/validation/audit/out_stats.csv').set_index(['id', 'cls']).dsr_luck_only
CL = dict(stock='US stocks', metal='Metals', index='Indices', crypto='Crypto', fx='Gold + forex', wide='US stocks', btc='Bitcoin'); CL6 = lambda i, c: 'Gold' if i == 'T6' else CL[c]
D['full'] = [f'{i} {n.replace(" (team)", "")}' for i, n in zip(D.id, D.name)]; D['mk'] = [CL6(i, c) for i, c in zip(D.id, D.cls)]; esc = lambda s: html.escape(str(s))
def num(v, d=2, s='', plus=False): return '–' if v is None or v != v or v in (np.inf, -np.inf) else f'{v:{"+" if plus else ""}.{d}f}{s}'
def table(head, rows, cls=''): return f'<div class="scroll"><table class="{cls}"><thead><tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</tbody></table></div>'
def more(title, body): return f'<details><summary>{title}</summary>{body}</details>'
TAG = {'PAPER TEST': 'pt', 'WATCH ONLY': 'wo', 'REJECTED': 're', 'TOO FEW': 'tf'}; LAB = {'PAPER TEST': 'Paper test', 'WATCH ONLY': 'Watch only', 'REJECTED': 'Rejected', 'TOO FEW': 'Too few trades'}; tag = lambda v: f'<span class="tag {TAG[v]}">{LAB[v]}</span>'
CAND = D[D.final.isin(['PAPER TEST', 'WATCH ONLY']) | ((D.id == 'B1') & (D.cls == 'metal'))]; r_ = lambda v: num(v, 2, 'R', True)
def both(head, f): return table(head, [f(r) for r in CAND.itertuples()]) + more(f'All {len(D)} strategy and market pairs', table(head, [f(r) for r in D.itertuples()]))
nm = lambda r: f'<b>{esc(r.full)}</b><br><small>{r.mk}</small>'
WORD = dict(m1='90% range reaches below zero', m2='loses at double costs', m3='fails on years it had not seen', m4='unstable across CPCV paths', m5='likely overfitted (PBO)', m7='loses at nearby settings', m8='no better than random buys', m9='profit comes from 5 trades', m10='loses in two or more market types')

# 1 and 2: the inventory, as written
def md(t):
    out, L, i = [], t.split('\n'), 0; f = lambda s: re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', re.sub(r'`(.+?)`', r'<code>\1</code>', esc(s)))
    while i < len(L):
        if L[i].startswith('|'):
            q = []
            while i < len(L) and L[i].startswith('|'): q.append([f(c.strip()) for c in L[i].strip('|').split('|')]); i += 1
            out.append(table(q[0], q[2:], 'text')); continue
        if L[i].startswith('## '): out.append(f'<h3>{f(L[i][3:])}</h3>')
        elif L[i].strip() and not L[i].startswith('# '): out.append(f'<p>{f(L[i])}</p>')
        i += 1
    return ''.join(out)
inv = open('research/validation/INVENTORY.md', encoding='utf-8').read().replace("the owner's manual", 'Your manual').replace('by the owner or his source', 'by you or your source').replace('Rule from the owner', 'Your rule').replace('the owner', 'you')

# charts
def curve(r):
    e = (1 + r).cumprod(); d = 100*(e/e.cummax().clip(lower=1) - 1); w = pd.DataFrame(dict(e=100*(e - 1), d=d)).resample('ME').agg({'e': 'last', 'd': 'min'}).dropna(); return dict(t=[f'{x:%Y-%m}' for x in w.index], e=w.e.round(1).tolist(), d=w.d.round(1).tolist())
P = [dict(name=r.full, mk=r.mk, v=LAB[r.final], dd=round(r.maxdd, 1), tot=round(r.total), **curve(J[r.id, r.cls]['r'])) for r in CAND.itertuples()]; T8 = TG['checked', 8]; H = np.histogram(np.clip(T8['dd'], -59.9, 0), bins=np.arange(-60, 1, 4)); hist = [dict(lo=int(a), n=int(n)) for a, n in zip(H[1][:-1], H[0])]
F = [dict(n=r.full, mk=r.mk, v=r.final, R=round(r.R, 3), lo=round(r.lo90, 3), hi=round(r.hi90, 3), k=int(r.trades)) for r in D[D.trades >= 100].itertuples()]
M = pd.concat({r.full.split()[0]: (1 + J[r.id, r.cls]['r']).resample('ME').prod() - 1 for r in CAND.itertuples()}, axis=1)['2005':].corr(); M.round(2).to_csv(R + 'correlation.csv')
c8 = G[(G.set == 'checked') & (G.places == 8)].iloc[0]; odds = [c for c in G if c.startswith('pass/fail')]

# tables
metrics = both(['Strategy', 'Trades', 'Total return', 'Profit factor', 'Win rate', 'Reward to risk', 'Average', '90% range', 'Sharpe', 'Sortino', 'Worst drop', 'Recovery', 'Trades a week', 'Days held', 'Losing run'], lambda r: (nm(r), num(r.trades, 0), num(r.total, 0, '%', True), num(r.pf), num(r.win, 0, '%'), num(r.rr), r_(r.R), f'{r_(r.lo90)} to {r_(r.hi90)}', num(r.sharpe), num(r.sortino), num(r.maxdd, 0, '%'), num(r.recovery, 1), num(r.per_week), num(r.days, 1), num(r.losing_run, 0)))
m9 = CH[CH.change == 'M9'].set_index(['id', 'cls']); ls = more('Long against short', '<p>Some rules trade both ways and some only one. “Upside down” is a buy rule turned into a short, tested as a modification.</p>' + table(['Strategy', 'Long trades', 'Long average', 'Short trades', 'Short average', 'Upside down, trades', 'Upside down, average'], [(nm(r), num(r.long_n, 0), r_(r.long_R), num(r.short_n, 0), r_(r.short_R), num(m9.n.get((r.id, r.cls)), 0), r_(m9.R.get((r.id, r.cls)))) for r in D.itertuples()]))
yr = sorted(int(y) for y in Y.entry_date.unique()); YP = Y.pivot_table(index=['id', 'cls'], columns='entry_date', values='sum'); yh = ['Strategy'] + [f"’{y % 100:02d}" for y in yr]
def yc(v): return '<span class="z">·</span>' if v != v else f'<span class="{"up" if v > 0 else "dn"}">{v:+.0f}</span>'
yrow = lambda r: (nm(r), *(yc(YP.loc[(r.id, r.cls), y]) for y in yr))
years = '<p>Total R per year, by entry date. Every year is shown, good and bad.</p>' + table(yh, [yrow(r) for r in CAND.itertuples()], 'tight') + more('All pairs, every year', table(yh, [yrow(r) for r in D.itertuples() if (r.id, r.cls) in YP.index], 'tight'))
s_ = lambda v: v if v == v else '–'
wf = both(['Strategy', 'Rolling: trades', 'Rolling: average', 'Rolling: Sharpe', 'Rolling: good years', 'Growing: average', 'Growing: Sharpe', 'Growing: good years'], lambda r: (nm(r), num(r.wf_roll_n, 0), r_(r.wf_roll_R), num(r.wf_roll_sharpe), s_(r.wf_roll_years), r_(r.wf_anch_R), num(r.wf_anch_sharpe), s_(r.wf_anch_years)))
cp = both(['Strategy', 'Paths above zero', 'Middle Sharpe', 'Worst path', 'Best path', 'Purge + embargo', 'PBO', 'DSR, as planned', 'DSR, luck only', 'SPA p'], lambda r: (nm(r), '–' if r.cpcv_up != r.cpcv_up else f'{r.cpcv_up:.0f} of 9', num(r.cpcv_sharpe), num(r.cpcv_lo), num(r.cpcv_hi), num(r.purge_weeks, 0, ' weeks'), num(r.pbo, 0, '%'), num(r.dsr, 0, '%'), num(100*ds[r.id, r.cls], 0, '%') if r.before_review == 'PAPER TEST' and (r.id, r.cls) in ds.index else '–', num(r.spa)))
mc = both(['Strategy', 'Middle worst drop', '1 in 20 worse than', '1 in 100 worse than', 'Ends in loss', 'Drops over 15%', 'Losing run, middle', 'Losing run, 1 in 20', 'Final return, 5% to 50%'], lambda r: (nm(r), num(r.mc_dd50, 0, '%'), num(r.mc_dd95, 0, '%'), num(r.mc_dd99, 0, '%'), num(r.mc_loss, 0, '%'), num(r.mc_dd15, 0, '%'), num(r.mc_run50, 0), num(r.mc_run95, 0), f'{num(r.mc_ret5, 0, "%", True)} to {num(r.mc_ret50, 0, "%", True)}'))
se = both(['Strategy', 'Settings tried', 'Above zero', 'Worst setting', 'Middle setting', 'Best setting', 'Original', 'At double costs', 'Without best 5 trades', 'Random buys, any day', 'Random sets as good, any day', 'Random sets as good, fair'], lambda r: (nm(r), num(r.settings, 0), num(r.grid_up, 0, '%'), r_(r.grid_min), r_(r.grid_med), r_(r.grid_max), r_(r.R), r_(r.R2x), r_(r.less5), r_(r.twin), num(r.twin_p, 1, '%'), num(r.fair_p, 1, '%')))
cell = lambda v, n: f'{r_(v)}<br><small>{num(n, 0)} trades</small>'
rg = both(['Strategy', 'Bull', 'Bear', 'Sideways', 'High volatility', 'Low volatility', 'Around Fed or jobs news', 'Other days'], lambda r: (nm(r), *(cell(getattr(r, k + '_R'), getattr(r, k + '_n')) for k in ('bull', 'bear', 'sideways', 'high_vol', 'low_vol', 'news', 'no_news'))))
MN = dict(M1='Only when the market is above its 200-day', M2='Only in calm markets', M3='Breakeven at +2R', M4='Sell thirds at 2, 4, 6R', M5='Out after 10 days', M6='Enter a day later', M7='Stop 1.5 times wider', M8='Trailing exit, 3 ATR', M9='Upside down (short)')
b = CH[CH.better == True]; good = b[(b.h1 > 0) & (b.h2 > 0)]
mo = table(['Change', 'Tests', 'Marked better', 'Better and above zero in both halves'], [(f'{k} {v}', int((CH.change == k).sum()), int((b.change == k).sum()), int((good.change == k).sum())) for k, v in MN.items()])
cr = lambda x: table(['Strategy', 'Change', 'Trades', 'Original, first / second half', 'Changed, first / second half', 'Changed, all', 'Better in redrawn months', 'Marked better'], [(f'<b>{esc(r.id)} {esc(r.name.replace(" (team)", ""))}</b><br><small>{CL6(r.id, r.cls)}</small>', MN[r.change], num(r.n, 0), f'{r_(r.base_h1)} / {r_(r.base_h2)}', f'{r_(r.h1)} / {r_(r.h2)}', r_(r.R), num(r.sure, 0, '%'), 'yes' if r.better == True else 'too few trades' if r.R != r.R else 'no') for r in x.rename(columns={'name': 'name'}).itertuples(index=False)])
mods = mo + f'<h3>The {len(good)} that were better and above zero in both halves</h3>' + cr(good) + more(f'Every change tried, failures included ({len(CH)})', cr(CH))
rej = table(['Strategy', 'Average', 'Marks passed', 'Why'], [(nm(r), r_(r.R), '–' if r.marks != r.marks else f'{r.marks:.0f} of 10', 'Fewer than 100 trades, so it cannot be judged.' if r.final == 'TOO FEW' else (lambda s: s[:1].upper() + s[1:] + '.')('; '.join(WORD[m] for m in str(r.failed).split() if m != 'm6'))) for r in D[D.final.isin(['REJECTED', 'TOO FEW'])].itertuples()], 'why')
rk = table(['Rank', 'Strategy', 'Verdict', 'Average', '90% range', 'Win rate', 'Trades a week', 'Sharpe', 'Unseen years', 'Fair random sets as good', 'Marks'], [(r.rank, nm(r), tag(r.final), r_(r.R), f'{r_(r.lo90)} to {r_(r.hi90)}', num(r.win, 0, '%'), num(r.per_week), num(r.sharpe), f'{r_(r.wf_roll_R)} / {r_(r.wf_anch_R)}', num(r.fair_p, 1, '%'), f'{r.marks:.0f} of 10') for r in D[D.final.isin(['PAPER TEST', 'WATCH ONLY'])].rename(columns={'rank': 'rank'}).itertuples()])
acc = table(['Risk per trade', '0.25%', '0.5%', '1%', '1.5%', '2%'], [(f'{int(x.places)} places: pass / fail', *(f'{x[c].split("/")[0]}% / {x[c].split("/")[1]}%' for c in odds)) for _, x in G[G.set == 'checked'].iterrows()])
eng = more('Two-engine check, pair by pair', '<p>Both engines ran the same rule on up to 40 markets per pair.</p>' + table(['Strategy', 'Trades, new engine', 'Trades, old engine', 'Same entry', 'Same result'], [(f'{r.id} {CL[r.cls]}', r.new, r.old, r.same_entry, r.same_R) for r in TE.itertuples()]))
aud = more('The reviewer’s full report', md('\n'.join(open('research/validation/audit/report.md', encoding='utf-8').read().split('\n')[2:])).replace('the owner', 'you'))
cor = table([''] + list(M.columns), [(f'<b>{i}</b>', *(num(v) for v in M.loc[i])) for i in M.index])
Q = dict(inventory=md(inv), metrics=metrics, ls=ls, years=years, eng=eng, wf=wf, cp=cp, mc=mc, se=se, rg=rg, mods=mods, rej=rej, rk=rk, acc=acc, aud=aud, cor=cor, data=json.dumps(dict(P=P, B=curve(T8['r']), hist=hist, F=F)), settings=f'{int(D.settings.sum()):,}', nmod=len(CH), nb=len(b),
    tpw=num(c8.per_week, 1), shp=num(c8.sharpe), cagr=num(c8.cagr, 0), dd=num(-c8.maxdd, 0), ddh=num(-c8.dd_half_risk, 0), pf=num(c8.pf), rr=r_(c8.R), mcd=num(-c8.mc_dd95, 0), nt=f'{int(c8.trades):,}')
t = open('research/validation/report_template.html', encoding='utf-8').read()
for k in set(re.findall(r'\{\{(\w+)\}\}', t)): t = t.replace('{{' + k + '}}', str(Q[k]))
open(R + 'report.html', 'w', encoding='utf-8', newline='\n').write(t); print(len(t)//1024, 'KB; settings', Q['settings'], '; changes', len(CH), len(b), len(good), '; T2-T4', round(M.loc['T2', 'T4'], 2), '; best unseen Sharpe', D[['wf_roll_sharpe', 'wf_anch_sharpe']].max().round(2).tolist())
