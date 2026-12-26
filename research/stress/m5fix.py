import sys; sys.argv = ['x', 'none5']; exec(open('research/stress/ten.py', encoding='utf-8').read().split("if __name__ == '__main__'")[0])
def redo(i):
    F = prep(scramble(W0, np.random.default_rng(1000 + i))); P, A = px(F), F['atr'].to_numpy(float); return [('scramble', i, r, k, go(P, A, make(F, 40000 + 100*r + k, 0)).R.mean()) for r, k in S]
if __name__ == '__main__':
    with Pool(9, init) as p: r = p.map(redo, range(100), chunksize=2)
    W = pd.read_csv('research/stress/worlds.csv'); W = W[W.kind != 'scramble']; pd.concat([W, pd.DataFrame([y for x in r for y in x], columns=W.columns)]).to_csv('research/stress/worlds.csv', index=False); print('done')
