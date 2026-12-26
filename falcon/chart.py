"""One alert picture: daily bars, the two averages the rules use, and the plan's price levels."""
import pathlib
import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
INK, GREY, GRID, BLUE, ORANGE, RED, GREEN = '#191919', '#666666', '#e7e7e7', '#257de0', '#f47230', '#dc3c3d', '#006c10'
fmt = lambda v: f'{v:,.2f}' if v >= 10 else f'{v:.5g}'
LOOK = dict(entry=(INK, '-'), stop=(RED, '--'), target=(GREEN, '--'), watch=(INK, ':'))

def draw(f, title, levels, path, bars=120):
    """levels: [(name, price, 'entry'|'stop'|'target'|'watch')]"""
    f = f.iloc[-bars:]; n = len(f); x = np.arange(n); fig, ax = plt.subplots(figsize=(10, 5.6), dpi=130); up = (f.close >= f.open).to_numpy()
    v = [p for _, p, _ in levels]; a, b = min([f.low.min(), *v]), max([f.high.max(), *v]); ax.set_ylim(a - .05*(b - a), b + .06*(b - a))
    ax.vlines(x, f.low, f.high, color=GREY, lw=.9); lo, hi = np.minimum(f.open, f.close), np.maximum(f.open, f.close)
    ax.bar(x, np.maximum(hi - lo, .0015*(b - a)), .62, bottom=lo, color=np.where(up, '#ffffff', GREY), edgecolor=GREY, lw=.9)
    ax.plot(x, f.ma50, color=BLUE, lw=2, label='50-day average'); ax.plot(x, f.ma200, color=ORANGE, lw=2, label='200-day average')
    last = -np.inf
    for name, p, kind in sorted(levels, key=lambda z: z[1]):
        c, s = LOOK[kind]; ax.plot([n*.6, n + 1], [p, p], color=c, ls=s, lw=1.6); y = last = max(p, last + .05*(b - a))          # push labels apart
        ax.annotate(f'{name} {fmt(p)}', (n + 1, p), (n + 2.5, y), va='center', color=INK, fontsize=10, annotation_clip=False, arrowprops=dict(arrowstyle='-', color=c, lw=.8))
    ax.set_xlim(-1, n + 1); t = np.linspace(0, n - 1, 6).astype(int); ax.set_xticks(t, [f'{f.index[i]:%d %b}' for i in t]); ax.tick_params(colors=GREY, length=0)
    ax.yaxis.set_major_formatter(lambda v, _: fmt(v)); ax.grid(axis='y', color=GRID, lw=.8); ax.set_axisbelow(True)
    for s in ax.spines.values(): s.set_visible(False)
    ax.set_title(title, loc='left', color=INK, fontsize=13, pad=26); ax.legend(loc='lower left', bbox_to_anchor=(0, 1), ncol=2, frameon=False, labelcolor=GREY, fontsize=9, borderaxespad=0)
    ax.text(0, -.12, f'Daily bars to {f.index[-1]:%d %b %Y}. Data feed prices, not FTMO quotes.', transform=ax.transAxes, color=GREY, fontsize=8)
    path = pathlib.Path(path); path.parent.mkdir(parents=True, exist_ok=True); fig.savefig(path, bbox_inches='tight'); plt.close(fig); return str(path)
