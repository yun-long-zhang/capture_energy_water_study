# -*- coding: utf-8 -*-
"""Step 49 -- biomass price when only the plants that choose biomass draw on
the residues (Fig. 5b,c).

Step 33 prices biomass for every plant as if the whole fleet burned biomass
(step 48, all plants competing for residues), which suits Fig. 5a, where each
option supplies the whole fleet.  When each plant picks its cheapest option
(Fig. 5b,c), only the plants that pick biomass compete.  For each water price
pw, choices and prices are iterated:

    1. each plant picks the option of least cost + pw x local consumption;
    2. the plants picking biomass share the residues (nearest pair first,
       import top-up, step 48); every other plant is priced at what it would
       pay joining them (the residues they leave, then imports);
    3. repeat until the set of biomass plants no longer changes.

Plants without a T&S cost are left out, as in Fig. 5.
Output: outputs/r2_biomass_equilibrium.pkl (+ .xlsx): per pw, pid, choice,
biomass USD/GJ; summary of iterations.
"""
import importlib, os
import numpy as np
import pandas as pd

import _r2_config as C

c48 = importlib.import_module('48_biomass_supply')
OUT = os.path.join(C.OUTDIR, 'r2_biomass_equilibrium')
PW = [0, 0.25, 0.5, 1, 2, 4, 8, 16]
MAXIT = 12


def load():
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    L, P = D['long'], D['plant']
    L = L[L.pid.isin(P.loc[P.ts_src != 'none', 'pid'])].copy()
    B = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_biomass_supply.pkl'))['plant'].set_index('pid')
    return L, B


def bio_cost_t(L, B, price):
    """Biomass USD per t avoided at a per-plant price (USD/GJ)."""
    lb = L[L.option == 'Biomass'].set_index('pid')
    p_old = B.loc[lb.index, 'usd_per_GJ']
    new = lb['cost_total'] - lb['cost_energy'] + lb['cost_energy'] * price.reindex(lb.index) / p_old
    return new / lb['avoided_t']


def main():
    L, B = load()
    L['usd_t'] = L.cost_total / L.avoided_t
    L['c_t'] = L.local_c_m3 / L.avoided_t
    W = L.pivot(index='pid', columns='option', values='usd_t')
    Wc = L.pivot(index='pid', columns='option', values='c_t')
    m = B.loc[W.index].reset_index()               # plants of Fig. 5, in W order
    need = m['fuel_GJ'].values
    cells, crs = c48.load_cells()
    res, summ = {}, []
    price = B.loc[W.index, 'usd_per_GJ']           # start: whole fleet on biomass
    for pw in PW:
        S_prev = None
        hist = []
        for it in range(MAXIT):
            Wb = W.copy()
            Wb['Biomass'] = bio_cost_t(L, B, price)
            ch = (Wb + pw * Wc).idxmin(axis=1)
            S = (ch == 'Biomass').values
            hist.append(int(S.sum()))
            if S_prev is not None and (S == S_prev).all():
                break
            a, _ = c48.allocate(m, need, cells, crs, priority=S)
            price = pd.Series(a['usd_per_GJ'].values, index=W.index)
            S_prev = S
        sel = S
        res[pw] = pd.DataFrame({'pid': W.index, 'choice': ch.values, 'bio_usd_gj': price.values,
                                'bio_usd_t': Wb['Biomass'].values})
        d = dict(pw=pw, iterations=it + 1, converged=it + 1 < MAXIT, n_bio_hist=str(hist),
                 bio_GW=m.loc[sel, 'cap_MW'].sum() / 1e3,
                 bio_need_EJ=need[sel].sum() / 1e9,
                 bio_import_EJ=a['imp_GJ'].values[sel].sum() / 1e9 if sel.any() else 0.0,
                 bio_usd_gj_mean=(np.average(price.values[sel], weights=need[sel]) if sel.any() else np.nan))
        summ.append(d)
        print(d)
    summ = pd.DataFrame(summ)
    pd.to_pickle({'choice': res, 'summary': summ}, OUT + '.pkl')
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        summ.to_excel(xw, sheet_name='summary', index=False)
        for pw, r in res.items():
            r.to_excel(xw, sheet_name=f'pw_{pw}', index=False)
    print('wrote', OUT + '.xlsx')


if __name__ == '__main__':
    main()
