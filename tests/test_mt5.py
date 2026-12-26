import pathlib, re
import pandas as pd
from falcon import mt5
from falcon.engine import Book
from falcon.strategies import features
from test_engine import fake

def test_checks_agree_with_the_backtest_signal():
    seen = 0
    for cls in ('metal', 'crypto'):
        for seed in range(4):
            f = features(fake(seed=seed, drift=.002), cls)
            for i in range(200, len(f)): ok = all(v for _, v in mt5.checks('trend', f, cls, i)); assert ok == bool(f.trend.iloc[i]), (cls, seed, i); seen += ok
    d = fake(seed=3, drift=.002); f = features(d, 'stock', pd.Series(.9, d.index))
    for i in range(200, len(f)): ok = all(v for _, v in mt5.checks('rsi2dip', f, 'stock', i)); assert ok == bool(f.rsi2dip.iloc[i]); seen += ok
    assert seen > 30

def test_file_has_six_columns_and_short_lines(tmp_path):
    b = {s: Book(s, 'metal', features(fake(seed=i, drift=.002), 'metal')) for i, s in enumerate(('XAUUSD', 'XAGUSD'))}; p = tmp_path/'levels.tsv'
    row = dict(sym='XAUUSD', strat='trend', grade='A+', plan_entry=100., plan_stop=95., _m=True); assert mt5.write(b, [row], ['XAGUSD'], path=p) == 2
    R = [x.split('\t') for x in p.read_text().splitlines()]; assert [len(r) for r in R] == [6, 6] and [r[2] for r in R] == ['SIGNAL', 'OLD'] and R[0][3:5] == ['100', '95']
    assert all(len(x) <= 60 for r in R for x in r[5].split('|'))

def test_indicator_cannot_trade():
    s = pathlib.Path('mt5/FalconPeak.mq5').read_text(); assert not re.search(r'OrderSend|CTrade|PositionClose|WebRequest|#import|#include', s)
