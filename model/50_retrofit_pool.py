# -*- coding: utf-8 -*-
"""Step 50 -- retrofit pool in 2035: the shared-resource results when only
units young enough to repay a retrofit are captured.

The main results retrofit the whole operating fleet, the bound at which the
resources the plants share -- prefecture water, injection capacity within
pipeline reach, biomass residues -- are scarcest.  Here a 2035 snapshot with a
40-year unit lifetime:

    operating in 2035   units commissioned in 1995 or later (age <= 40)
    retrofit pool       units commissioned in 2010 or later, i.e. at least
                        15 years of life left after a 2035 retrofit

Each plant is scaled by the capacity share of its units in each group
(s_op, s_ret; unit commissioning years, IECM unit table).  Per-tonne costs and
intensities are unchanged; captured, avoided and stored CO2, the capture
water and the biomass need scale with s_ret; the baseline cooling consumption
of the coal fleet scales with s_op.  Injection feasibility is rematched
(step 13) with the pool's storage need, and residues reallocated (step 48).

Output: outputs/r2_retrofit_pool.xlsx (+ .pkl)
"""
import importlib, os
import numpy as np
import pandas as pd

import _r2_config as C

c34 = importlib.import_module('34_eco_share')
pl = importlib.import_module('16_penalty_loop')
c48 = importlib.import_module('48_biomass_supply')
OUT = os.path.join(C.OUTDIR, 'r2_retrofit_pool')
YEAR, LIFE, MIN_LEFT = 2035, 40, 15
PHI = [0.2, 0.37, 0.5, 0.6, 0.7, 0.71, 0.8]


def shares():
    u = C.load_units()
    y = u['投产时间']
    g = u.groupby('pid')['cap_MW']
    tot = g.sum()
    s_op = u[y + LIFE >= YEAR].groupby('pid')['cap_MW'].sum().reindex(tot.index).fillna(0) / tot
    s_ret = u[y + LIFE >= YEAR + MIN_LEFT].groupby('pid')['cap_MW'].sum().reindex(tot.index).fillna(0) / tot
    return pd.DataFrame({'s_op': s_op, 's_ret': s_ret})


def scaled(p, s):
    q = p.copy()
    q['C0'] = q['C0'] * s['s_op'].reindex(q.index).fillna(0)
    for k in ['dC_coal', 'dC_ext', 'av_coal', 'av_ext']:
        q[k] = q[k] * s['s_ret'].reindex(q.index).fillna(0)
    q['cap_MW'] = q['cap_MW'] * s['s_ret'].reindex(q.index).fillna(0)
    return q


def main():
    s = shares()
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    L, P = D['long'], D['plant']
    sr = P['pid'].map(s['s_ret']).fillna(0).values
    city, p = c34.load()
    q = scaled(p, s)
    # injection feasibility with the pool's need
    for r in (250, 500):
        ok_c = pl.storage_ok_need(P, P['F'].values * sr, ('pool_coal', YEAR), r)
        ok_x = pl.storage_ok_need(P, sr, ('pool_ext', YEAR), r)
        q[f'storage_ok_coal_{r}'] = pd.Series(ok_c.values, index=P['pid']).reindex(q.index).values
        q[f'storage_ok_ext_{r}'] = pd.Series(ok_x.values, index=P['pid']).reindex(q.index).values
    q.loc[q['cap_MW'] <= 0, [c for c in q.columns if c.startswith('storage_ok_')]] = False

    # fleet totals
    lc = L[L.option == 'Coal loop'].set_index('pid')
    lx = L[L.option == 'PV + e-boiler'].set_index('pid')
    w = pd.Series(sr, index=P['pid'])
    tot = {}
    for name, f in [('fleet', pd.Series(1.0, index=w.index)), ('pool', w)]:
        tot[name] = {
            'GW': (P.set_index('pid')['cap_MW'] * f).sum() / 1e3,
            'operating_GW_2035': (P.set_index('pid')['cap_MW'] * P['pid'].map(s['s_op']).fillna(0).values).sum() / 1e3,
            'captured_coal_Gt': (lc['captured_t'] * f).sum() / 1e9,
            'avoided_coal_Gt': (lc['avoided_t'] * f).sum() / 1e9,
            'captured_ext_Gt': (lx['captured_t'] * f).sum() / 1e9,
            'added_cons_coal_1e8m3': (lc['local_c_m3'] * f).sum() / 1e8,
            'added_cons_ext_1e8m3': (lx['local_c_m3'] * f).sum() / 1e8}
    T = pd.DataFrame(tot)

    # ecological water and deliverable abatement
    rows = []
    for name, qq in [('fleet', p), ('pool', q)]:
        e0 = c34.eco(city, qq)
        for en, lab in [('coal', 'CCS coal loop'), ('ext', 'CCS external')]:
            e1 = c34.eco(city, qq, s=1.0, energy=en)
            drop = 100 * (e0 - e1)
            gw = qq[qq['in_table']].groupby('city')['cap_MW'].sum() / 1e3
            rows.append(dict(case=name, energy=en, cities_drop_gt5pp=int((drop > 5).sum()),
                             cities_drop_gt10pp=int((drop > 10).sum()),
                             max_drop_pp=float(drop.max())))
        for phi in PHI:
            for en in ['coal', 'ext']:
                d = c34.deliverable(city, qq, phi, energy=en)
                rows.append(dict(case=name, energy=en, phi=phi, **d))
    E = pd.DataFrame(rows)
    # largest reserve that still allows 0.7 / 1.0 Gt (policy reference range)
    thr = []
    grid = np.round(np.arange(0.0, 0.951, 0.01), 2)
    for name, qq in [('fleet', p), ('pool', q)]:
        for en in ['coal', 'ext']:
            dv = np.array([c34.deliverable(city, qq, ph, energy=en)['deliverable_Gt'] for ph in grid])
            for g in (0.7, 1.0):
                okp = grid[dv >= g]
                thr.append(dict(case=name, energy=en, target_Gt=g,
                                max_reserve=float(okp.max()) if len(okp) else np.nan))
    TH = pd.DataFrame(thr)

    # biomass: the whole pool on biomass
    B = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_biomass_supply.pkl'))['plant']
    cells, crs = c48.load_cells()
    m = B.copy()
    need = m['fuel_GJ'].values * m['pid'].map(s['s_ret']).fillna(0).values
    a, _ = c48.allocate(m, need, cells, crs)
    bio = pd.Series({'need_EJ': need.sum() / 1e9, 'domestic_EJ': a['dom_GJ'].sum() / 1e9,
                     'import_EJ': a['imp_GJ'].sum() / 1e9,
                     'import_Mt': a['imp_GJ'].sum() / c48.IMPORT_LHV / 1e6,
                     'import_share_pct': 100 * a['imp_GJ'].sum() / max(need.sum(), 1),
                     'usd_per_GJ': (a['purchase_usd'] + a['transport_usd'] + a['import_usd']).sum() / need.sum(),
                     'resource_EJ': cells['GJ'].sum() / 1e9})

    plant = P[['pid', 'province', 'city', 'cap_MW', 'cool']].copy()
    plant['s_op'] = plant['pid'].map(s['s_op']).values
    plant['s_ret'] = sr
    pd.to_pickle({'totals': T, 'water_storage': E, 'thresholds': TH, 'biomass': bio, 'plant': plant}, OUT + '.pkl')
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        T.to_excel(xw, sheet_name='totals')
        E.to_excel(xw, sheet_name='water_storage', index=False)
        TH.to_excel(xw, sheet_name='thresholds', index=False)
        bio.rename('value').to_frame().to_excel(xw, sheet_name='biomass')
        plant.to_excel(xw, sheet_name='plant', index=False)
    print(T.round(2).to_string()); print(E.round(3).to_string()); print(bio.round(2).to_string()); print(TH.to_string())
    print('wrote', OUT + '.xlsx')


if __name__ == '__main__':
    main()
