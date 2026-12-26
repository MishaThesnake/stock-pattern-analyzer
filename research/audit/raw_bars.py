import pandas as pd
d=pd.read_parquet('data/cache/us_all.parquet')
for s,a,b in(('LXRX','2020-11-30','2021-01-04'),('VKTX','2024-02-01','2024-02-29'),('LEU','2025-05-19','2025-06-16')):
    g=d[d.ticker==s].set_index('date'); g['dvM']=(g.close*g.volume/1e6).round(1); g['dv20M']=g.dvM.rolling(20).mean().round(1); print(s); print(g[a:b].to_string())
