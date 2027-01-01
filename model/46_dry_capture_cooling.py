# -*- coding: utf-8 -*-
"""Step 46 -- dry cooling of the capture unit (simple estimate, Supplementary).

IECM cannot change how the amine capture unit is cooled: it shares the wet tower
of closed-loop plants, uses the once-through water of once-through plants, and
at air-cooled plants it adds an auxiliary wet tower (as in Zhai and Rubin,
2010, Energy Policy 38, 5653-5660, who note that a water-free cooling system
"would have to be designed for CCS applications").  This step estimates, outside
IECM, what a dry-cooled capture unit would change:

  water   the capture unit keeps only its process water (solvent make-up, wash
          water): IECM, wet-tower run of all units, 0.021 m3 consumed and
          0.071 m3 withdrawn per t captured (PROC_C, PROC_W);
  energy  capture energy rises by DELTA (fans of the dry coolers and warmer
          solvent and compressor intercoolers), central 10%, range 5-20%, and
          enters the energy-penalty loop like any other capture energy;
  cost    the dry cooler costs RATIO times the levelized cost of the auxiliary
          wet system it replaces, 0.035 USD (2007) per t of cooling water
          (Zhai and Rubin, 2010), escalated to 2025 USD with the US CPI (C.usd2025(2007));
          RATIO = 1.9 (their dry/wet levelized-cost ratio), range 1.6-2.5
          (1.6 at doubled water price; 2.5 = capital-cost ratio).  The extra
          fuel, capture and T&S follow the coal-loop costs of step 33.

Groups: air-cooled plants (DAC, IAC) and all evaporative freshwater plants
(CL, DAC, IAC).  Once-through and seawater plants are left as they are.

Output: outputs/r2_dry_capture_cooling.xlsx
"""
import importlib
import os
import numpy as np
import pandas as pd

import _r2_config as C

pl = importlib.import_module('16_penalty_loop')
c15 = importlib.import_module('15_unit_features')
c34 = importlib.import_module('34_eco_share')

OUT = os.path.join(C.OUTDIR, 'r2_dry_capture_cooling.xlsx')
PROC_C, PROC_W = 0.0211, 0.0710          # m3 per t captured, IECM process water
WET_AUX_USD_PER_T_WATER = 0.035 * C.usd2025(2007)   # Zhai and Rubin (2010), 2007 -> 2025 USD
DELTAS = [0.05, 0.10, 0.20]
RATIOS = [1.6, 1.9, 2.5]
GROUPS = {'air-cooled': ['DAC', 'IAC'], 'all evaporative': ['CL', 'DAC', 'IAC']}


def scenario(m, d, ws, base, sel, delta, ratio):
    """Per plant, coal loop with a dry-cooled capture unit at the selected plants."""
    c, e0 = C.CAPTURE_RATE, m['co2_Mt_yr'] * 1e6
    s = sel.astype(float)
    kap = d['k_iecm'] * (1 + delta * s)
    F = 1 / (1 - kap)
    cap = c * F * e0
    av = e0 - (1 - c) * F * e0
    lam_x = 1 + delta * s
    dC = np.where(sel, (ws['energy_consumption'] * lam_x + PROC_C) * cap,
                  (ws['energy_consumption'] + ws['unit_consumption']) * cap)
    dW = np.where(sel, (ws['energy_withdrawal'] * lam_x + PROC_W) * cap,
                  (ws['energy_withdrawal'] + ws['unit_withdrawal']) * cap)
    fuel = (F - 1) * m['fuel0_t'] * base['coal_usd_t']
    dry = np.where(sel, (ratio - 1) * WET_AUX_USD_PER_T_WATER * m['cooling_duty_tH2O_per_tCO2'] * cap, 0.0)
    cost = base['cap_nonfuel_usd_t'] * cap + fuel + base['ts'] * cap + dry
    return pd.DataFrame({'F': F, 'cap': cap, 'av': av, 'dC': dC, 'dW': dW, 'cost': cost, 'dry': dry},
                        index=m.index)


def eco_metrics(city, p, key):
    e_today = c34.eco(city, p)
    e = c34.eco(city, p, s=1.0, energy=key)
    q = p[p['in_table']]
    gw = q.groupby('city')['cap_MW'].sum() / 1e3
    drop = 100 * (e_today - e)
    out = {'cities_drop_gt5pp': int((drop > 5).sum()), 'GW_drop_gt5pp': gw[drop[drop > 5].index].sum(),
           'cities_drop_gt10pp': int((drop > 10).sum()),
           'median_e_after': c34.wmedian(e, gw.loc[e.index])}
    for phi in (0.2, 0.5, 0.7, 0.8):
        out[f'deliverable_Gt_phi{int(phi*100)}'] = c34.deliverable(city, p, phi, energy=key)['deliverable_Gt']
    grid = np.round(np.arange(0.30, 0.90, 0.005), 3)
    ok = [phi for phi in grid if c34.deliverable(city, p, phi, energy=key)['deliverable_Gt'] >= 1.0]
    out['max_reserve_for_1Gt'] = max(ok) if ok else np.nan
    return out


def main():
    m = c15.load()
    d = pl.loop(m)
    ws = pl.water_split(d, m)
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    P = D['plant'].set_index('pid').loc[m['pid']].reset_index()
    P.index = m.index
    base = pd.DataFrame({'coal_usd_t': P['coal_usd_t'], 'cap_nonfuel_usd_t': P['cap_nonfuel_usd_t'],
                         'ts': P['ts_usd_t'].fillna(0.0)}, index=m.index)
    has_ts = P['ts_src'] != 'none'
    ref = scenario(m, d, ws, base, pd.Series(False, index=m.index), 0.0, 1.0)
    # consumption saved by air cooling against wet cooling, as in Fig. 2 (Note S11)
    AIR_SAVING_1E8M3 = float(c15.clawback(m)[0].set_index('basis').loc['consumption', 'saved_by_air_1e8m3'])

    city, p = c34.load()
    pid = m['pid']
    rows = []
    for g, cools in GROUPS.items():
        sel = m['cool'].isin(cools)
        for delta in DELTAS:
            for ratio in RATIOS:
                if delta != 0.10 and ratio != 1.9:
                    continue                      # one-at-a-time ranges around the central case
                x = scenario(m, d, ws, base, sel, delta, ratio)
                air = m['cool'].isin(['DAC', 'IAC'])
                saved_c = (ref['dC'] - x['dC'])[sel].sum() / 1e8
                saved_w = (ref['dW'] - x['dW'])[sel].sum() / 1e8
                dcost = (x['cost'] - ref['cost'])[sel & has_ts].sum()
                saved_c_ts = (ref['dC'] - x['dC'])[sel & has_ts].sum()
                r = {'group': g, 'delta_energy': delta, 'dry_wet_cost_ratio': ratio,
                     'GW': m.loc[sel, 'cap_MW'].sum() / 1e3,
                     'saved_consumption_1e8m3': saved_c, 'saved_withdrawal_1e8m3': saved_w,
                     'added_consumption_air_1e8m3': x['dC'][air].sum() / 1e8,
                     'added_consumption_air_ref_1e8m3': ref['dC'][air].sum() / 1e8,
                     'extra_captured_Mt': (x['cap'] - ref['cap'])[sel].sum() / 1e6,
                     'avoided_change_Mt': (x['av'] - ref['av'])[sel].sum() / 1e6,
                     'coal_x_sel_ref': np.average(ref['F'][sel], weights=m.loc[sel, 'co2_Mt_yr']),
                     'coal_x_sel_dry': np.average(x['F'][sel], weights=m.loc[sel, 'co2_Mt_yr']),
                     'usd_per_t_avoided_ref': ref['cost'][sel & has_ts].sum() / ref['av'][sel & has_ts].sum(),
                     'usd_per_t_avoided_dry': x['cost'][sel & has_ts].sum() / x['av'][sel & has_ts].sum(),
                     'dry_cooler_usd_per_t_captured': x['dry'][sel].sum() / x['cap'][sel].sum(),
                     'usd_per_m3_saved': dcost / saved_c_ts}
                r['clawback_pct'] = 100 * r['added_consumption_air_1e8m3'] / AIR_SAVING_1E8M3
                r['clawback_ref_pct'] = 100 * r['added_consumption_air_ref_1e8m3'] / AIR_SAVING_1E8M3
                # ecological water and deliverable abatement (coal loop, 250 km)
                key = 'dry'
                p['dC_dry'] = p.index.map(pd.Series((x['dC'] / 1e8).values, index=pid))
                p['av_dry'] = p.index.map(pd.Series((x['av'] / 1e9).values, index=pid))
                sto = pl.storage_ok_need(m, x['F'], ('dry', g, delta), 250)
                p['storage_ok_dry_250'] = p.index.map(pd.Series(sto.values, index=pid)).astype(bool)
                r.update(eco_metrics(city, p, key))
                rows.append(r)
    ref_eco = eco_metrics(city, p, 'coal')
    res = pd.DataFrame(rows)
    ref_row = pd.DataFrame([dict(group='reference (wet capture cooling)', **ref_eco)])
    with pd.ExcelWriter(OUT) as xw:
        pd.concat([ref_row, res], ignore_index=True).to_excel(xw, sheet_name='scenarios', index=False)
        pd.DataFrame({'parameter': ['PROC_C', 'PROC_W', 'WET_AUX_USD_PER_T_WATER', 'AIR_SAVING_1E8M3'],
                      'value': [PROC_C, PROC_W, WET_AUX_USD_PER_T_WATER, AIR_SAVING_1E8M3]}
                     ).to_excel(xw, sheet_name='parameters', index=False)
    pd.set_option('display.width', 250)
    print(pd.concat([ref_row, res], ignore_index=True).round(3).T.to_string())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
