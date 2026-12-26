"""How much of each tested result comes from trades opened at the open of a day on which the previous trade in the same market was still open and closed later that day? That entry could not be known live.
The engine allowed it (free = k). Dropping every same-day re-entry also drops the harmless ones (closed at the open), so 'clean' is a careful figure. Writes reports/validation/same_day.csv."""
import glob, pickle, numpy as np, pandas as pd
from opposite import NIGHT
rows = []
for f in sorted(glob.glob('data/cache/val/AB_*.pkl') + glob.glob('data/cache/val/RS_*.pkl')):
    q = pickle.load(open(f, 'rb')); t = q['base']; cls = q['cls']
    if len(t) < 30: continue
    t = t[np.isfinite(t.R)].assign(a=lambda x: pd.to_datetime(x.entry_date), z=lambda x: pd.to_datetime(x.exit_date)).sort_values(['sym', 'd', 'a', 'z'], kind='stable'); prev = t.groupby(['sym', 'd']).z.shift(); bad = (t.a <= prev).to_numpy()
    n = (NIGHT[cls]/100*(t.z - t.a).dt.days.clip(lower=0)*t.e/t.r) if cls in NIGHT and {'e', 'r'} <= set(t) else 0*t.R; o = -t.R - 2*(t.cost + n)
    rows.append(dict(id=q['strategy'], cls=cls, trades=len(t), same_day=int(bad.sum()), R=t.R.mean(), clean_R=t.R[~bad].mean(), bad_R=t.R[bad].mean() if bad.any() else np.nan, opp_R=o.mean(), opp_clean=o[~bad].mean()))
D = pd.DataFrame(rows); D['change'] = D.clean_R - D.R; D = D.sort_values('change'); D.round(4).to_csv('reports/validation/same_day.csv', index=False); pd.set_option('display.width', 220); print(D.round(3).to_string(index=False)); print('opposite above 0 after cleaning:', D[D.opp_clean > 0][['id', 'cls', 'opp_clean']].round(3).values.tolist())
