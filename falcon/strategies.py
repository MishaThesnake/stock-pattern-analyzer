"""Signals. Everything on row t uses bars up to and including t; orders go in for the NEXT bar."""
import numpy as np, pandas as pd

def rsi(c, n):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100/(1 + up/dn.replace(0, 1e-12))

def rs_rank(closes):
    """Cross-sectional 0-1 relative-strength rank, weighted toward the last quarter."""
    r = lambda n: closes.pct_change(n, fill_method=None)
    return (.4*r(63) + .2*r(126) + .2*r(189) + .2*r(252)).rank(axis=1, pct=True)

def features(d, cls, rs=None, regime=None):
    f = d.copy(); c = f.close; pc = c.shift()
    for n in (5, 10, 25, 50, 150, 200): f[f'ma{n}'] = c.rolling(n).mean()
    f['atr'] = pd.concat([f.high-f.low, (f.high-pc).abs(), (f.low-pc).abs()], axis=1).max(axis=1).rolling(14).mean()
    f['rsi2'] = rsi(c, 2)
    f['rs'] = rs.reindex(f.index) if rs is not None else np.nan
    hi, lo = f.high.rolling(252).max(), f.low.rolling(252).min()
    f['template'] = ((c > f.ma50) & (f.ma50 > f.ma150) & (f.ma150 > f.ma200) & (f.ma200 > f.ma200.shift(22))
                     & (c >= 1.3*lo if cls in ('stock', 'crypto') else True) & (c >= .75*hi) & lo.notna())
    if rs is not None: f['template'] &= f.rs >= .7
    f['trend'] = f.template & (c > f.high.shift().rolling(20).max())
    f['rsi2dip'] = (c > f.ma50) & (f.ma50 > f.ma200) & (f.rsi2 < 10) & (f.rs >= .8)     # stocks only: needs an RS rank
    f['kote'] = c < .9*f.ma25
    if cls != 'crypto': f['kote'] &= f.ma200.notna()
    reg = regime.reindex(f.index, method='ffill') if regime is not None else pd.Series(False, f.index)
    reg = reg.astype('boolean').fillna(False).astype(bool)
    volx = (f.volume/f.volume.shift().rolling(50).mean()).replace([np.inf], np.nan).fillna(1)
    risk = np.minimum(.08, 2*f.atr/c)
    rs_pts = (20*((f.rs-.7)/.3).clip(0, 1)) if rs is not None else 10
    f['g_trend'] = 40 + rs_pts + 10*(volx > 1.5) + 10*(risk < .05) + 10*(c < 1.15*f.ma50) + 10*reg
    f['g_rsi2dip'] = 40 + 1.5*rs_pts + 10*(f.rsi2 < 5) + 10*(c > 1.05*f.ma50) + 10*reg
    f['g_kote'] = 40 + 15*(c < .85*f.ma25) + 15*(c > f.ma200) + 10*(f.rsi2 < 5) + 20*reg
    return f

def letter(p):
    return next(g for lim, g in ((90, 'A+'), (80, 'A'), (70, 'B'), (60, 'C'), (50, 'D'), (-1, 'F')) if p >= lim)
