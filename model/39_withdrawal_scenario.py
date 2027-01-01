# -*- coding: utf-8 -*-
"""Step 39 -- withdrawal-based scenario (supplementary to the consumption basis).

Same prefecture budgets as step 34, with withdrawal in place of consumption.
The bulletin's total withdrawal (`use`) includes thermal-power withdrawal, so
the withdrawal of all other users is

    U_w,j = max(use_j - sum_i W0_i, cons_j)

(the coal plants' own IECM withdrawal removed; floored at the prefecture's
non-cooling consumption where IECM withdrawal exceeds the statistic, 4
prefectures).  `use` comes from the ten-year compilation or, for 35 prefectures,
the 2021 bulletins (step 32); where still missing (4 XPCC cities and Sansha),
U_w = cons / r with r the median of cons / U_w over prefectures with data.  Indicators:

    withdrawal-to-availability  WTA_j = (U_w,j + sum_i W_i) / (R_j + T_j)
    share left un-withdrawn     1 - WTA_j
    deliverable abatement for a reserve phi, added withdrawal allocated as in
    step 34 with V_w = (R + T)(1 - phi) - U_w - sum W0

WTA thresholds 0.2 and 0.4 follow the common water-stress classes.
Output: outputs/r2_withdrawal_scenario.xlsx
"""
import importlib
import os
import numpy as np
import pandas as pd

import _r2_config as C

c34 = importlib.import_module('34_eco_share')
OUT = os.path.join(C.OUTDIR, 'r2_withdrawal_scenario.xlsx')


def load():
    city, p = c34.load()
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    L = D['long']
    lc = L[L.option == 'Coal loop'].set_index('pid')
    lx = L[L.option == c34.EXT].set_index('pid')
    p['W0'] = p['base_withdrawal_亿m3']
    p['dW_coal'] = lc['local_w_m3'] / 1e8
    p['dW_ext'] = lx['local_w_m3'] / 1e8
    q = p[p['in_table']]
    w0 = q.groupby('city')['W0'].sum().reindex(city.index).fillna(0.0)
    other = (city['use'] - w0)
    floored = other < city['cons']
    other = other.where(~floored, city['cons'])
    r = float(np.nanmedian(city['cons'] / other))
    city['U_w'] = other.fillna(city['cons'] / r)
    city['U_w_flag'] = np.where(city['use'].isna(), 'estimated', np.where(floored, 'floored', ''))
    return city, p, r


def wta(city, p, s=0.0, energy='coal', u=1.0):
    q = p[p['in_table']]
    retro = q['cum_share'] <= s + 1e-9
    ww = ((q['W0'] + np.where(retro, q[f'dW_{energy}'], 0.0)) * u).groupby(q['city']).sum()
    cs = city.loc[ww.index]
    return (cs['U_w'] + ww) / (cs['R'] + cs['T'])


def deliverable(city, p, phi, energy='coal', radius=250):
    q = p[p['in_table']]
    sto = q[f'storage_ok_{energy}_{radius}'].astype(bool)
    sea = (q['cool'] == 'SEA') if c34.SEA_EXEMPT else pd.Series(False, index=q.index)
    ok = sto & sea                  # seawater plants exempt, as in 34_eco_share
    for name, g in q.groupby('city'):
        cs = city.loc[name]
        V = (cs['R'] + cs['T']) * (1 - phi) - cs['U_w'] - g['W0'].sum()
        g = g[sto[g.index] & ~sea[g.index]]
        if V <= 0 or g.empty:
            continue
        ok[g.index[g[f'dW_{energy}'].cumsum() <= V]] = True
    av = q[f'av_{energy}']
    return dict(deliverable_Gt=av[ok].sum(), storage_only_Gt=av[sto].sum(), potential_Gt=av.sum())


def main():
    city, p, r = load()
    q = p[p['in_table']]
    gw = q.groupby('city')['cap_MW'].sum() / 1e3
    st = {'today': wta(city, p), 'CCS coal loop': wta(city, p, s=1.0),
          'CCS external': wta(city, p, s=1.0, energy='ext')}
    E = pd.DataFrame(st).join(gw.rename('GW')).join(city[['R', 'T', 'use', 'U_w', 'U_w_flag']])
    head = {'ratio_cons_to_other_withdrawal': r,
            'added_withdrawal_coal_1e8m3': q['dW_coal'].sum(),
            'added_withdrawal_ext_1e8m3': q['dW_ext'].sum(),
            'added_withdrawal_OT_share_pct': 100 * q.loc[q.cool == 'OT', 'dW_coal'].sum() / q['dW_coal'].sum()}
    for k, v in st.items():
        o = np.argsort(v.values)
        cw = np.cumsum(gw.loc[v.index].values[o]) / gw.sum()
        head[f'median_WTA_{k}'] = float(np.interp(0.5, cw, v.values[o]))
        for th in (0.2, 0.4, 1.0):
            head[f'GW_WTA_gt_{th}_{k}'] = gw.loc[v.index][v > th].sum()
    for th in (0.4, 1.0):
        for k in ('CCS coal loop', 'CCS external'):
            cr = (st['today'] <= th) & (st[k] > th)
            head[f'GW_pushed_above_{th}_{k}'] = gw.loc[cr.index][cr].sum()
            head[f'cities_pushed_above_{th}_{k}'] = int(cr.sum())
    rows = []
    for phi in np.round(np.arange(0, 0.91, 0.05), 2):
        for en in ('coal', 'ext'):
            rows.append(dict(phi=phi, energy=en, **deliverable(city, p, phi, en)))
    trade = pd.DataFrame(rows)
    for en in ('coal', 'ext'):
        t = trade[trade.energy == en].sort_values('phi')
        lo = t.loc[t['deliverable_Gt'] >= 1.0, 'phi'].max()      # refine on a 0.01 grid
        fine = np.round(np.arange(lo, min(lo + 0.051, 0.91), 0.01), 2)
        dv = np.array([deliverable(city, p, ph, en)['deliverable_Gt'] for ph in fine])
        head[f'phi_at_1.0Gt_{en}'] = float(np.interp(-1.0, -dv, fine))
    # by cooling: added withdrawal and consumption
    cool = q.groupby('cool').agg(GW=('cap_MW', lambda s: s.sum() / 1e3), W0=('W0', 'sum'),
                                 dW=('dW_coal', 'sum'), C0=('C0', 'sum'), dC=('dC_coal', 'sum'))
    with pd.ExcelWriter(OUT) as xw:
        pd.DataFrame(head, index=['value']).T.to_excel(xw, sheet_name='headline')
        E.reset_index().rename(columns={'index': 'city'}).to_excel(xw, sheet_name='city', index=False)
        trade.to_excel(xw, sheet_name='tradeoff', index=False)
        cool.to_excel(xw, sheet_name='by_cooling')
    for k, v in head.items():
        print(f'{k:45s} {v:10.3f}' if isinstance(v, float) else f'{k:45s} {v}')
    print(trade.pivot(index='phi', columns='energy', values='deliverable_Gt').iloc[::2].round(2).T.to_string())
    print(cool.round(1).to_string())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
