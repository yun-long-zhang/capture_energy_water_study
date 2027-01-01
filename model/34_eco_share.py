# -*- coding: utf-8 -*-
"""Step 34 -- how much water coal power and its CCS retrofit leave for ecosystems.

Consumption basis, prefecture level (step 32).  For each city

    e = 1 - (cons_other + C_coal) / (R + T)

the share of the city's available freshwater (local renewable water R plus
inflow allocated by transfers, T) left unconsumed, i.e. for ecosystems, where C_coal is the cooling consumption of the city's coal
plants (IECM, constant delivered electricity).  Instead of fixing an
environmental-flow reserve, e is reported as an outcome of

    u   utilisation (generation hours x u; u = 1 is today, 4,330 h fleet capacity-weighted mean)
    s   CCS retrofit share of fleet capacity, plants retrofitted in order of
        full-chain cost per t avoided (coal loop)
    energy source of capture: coal loop, or external energy (local consumption
        of the capture unit only; identical for every external source)

and the reserve phi enters only in the trade-off between the water kept for
ecosystems and deliverable abatement: for a reserve phi, a city can supply
V = (R + T)(1 - phi) - cons_other - C_coal,0 to CCS, allocated to its
injection-feasible plants in order of cost.  Seawater-cooled plants are
exempt from this allocation (their small freshwater need after capture,
0.004e8 m3 per GW, can be met by desalinating seawater on site; R2_SEA_EXEMPT=0
switches this off).

Generation hours are capped at HMAX = 8,000 h a year.  A plant whose hours
(today's hours x u, times the constant-service factor s_i for a coal-loop
retrofit) would exceed the cap runs at the cap: its water use and CO2 avoided
are scaled by kappa = HMAX / hours, and the output above the cap is lost
(reported as lost TWh in the surface sheet).

Plants in cities missing from the source table (0.7% of plants, 4 GW) are
left out.  Output: outputs/r2_eco_share.xlsx
"""
import os
import numpy as np
import pandas as pd

import _r2_config as C

c32 = __import__('importlib').import_module('32_city_water')
OUT = os.path.join(C.OUTDIR, 'r2_eco_share.xlsx')
EXT = 'PV + e-boiler'           # representative external option (same local water)
THRESH = [0.5, 0.37, 0.2, 0.0]
# Seawater-cooled plants (once-through seawater) need little freshwater after capture
# (0.004e8 m3 per GW); at the coast it can be desalinated, so they are not limited
# by the prefecture's freshwater in the deliverable-abatement allocation.
SEA_EXEMPT = os.environ.get('R2_SEA_EXEMPT', '1') == '1'
HMAX = 8000.0             # availability cap on annual generation hours


def kappa(q, u=1.0, energy=None, e=1.0):
    """Share of the uncapped hours a plant can run: today's hours x u (x the
    constant-service factor s_i, scaled with capture energy e, for a coal-loop
    retrofit), capped at HMAX."""
    h = q['H0'] * u
    if energy == 'coal':
        h = h * (1 + (q['s_svc'] - 1) * e)
    return np.minimum(1.0, HMAX / h)


def load():
    city = c32.load()
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    L, P = D['long'], D['plant']
    p = P.set_index('pid').copy()
    lc = L[L.option == 'Coal loop'].set_index('pid')
    lx = L[L.option == EXT].set_index('pid')
    p['C0'] = p['base_consumption_亿m3']
    p['dC_coal'] = lc['local_c_m3'] / 1e8
    p['dC_ext'] = lx['local_c_m3'] / 1e8
    p['av_coal'] = lc['avoided_t'] / 1e9
    p['av_ext'] = lx['avoided_t'] / 1e9
    p['cap_ext'] = lx['captured_t'] / 1e9
    m = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level').set_index('pid')
    p['H0'] = (m['gen_MWh'] / m['cap_MW']).reindex(p.index)
    p['s_svc'] = m['service_scale'].reindex(p.index).fillna(1.0)
    p['gen0_TWh'] = m['gen_MWh'].reindex(p.index) / 1e6
    p['usd_t'] = lc['cost_total'] / lc['avoided_t']
    p['usd_t'] = p['usd_t'].fillna(p['usd_t'].max())
    p['in_table'] = p['city'].isin(city.index)
    p = p.sort_values('usd_t')
    p['cum_share'] = p['cap_MW'].cumsum() / p['cap_MW'].sum()
    return city, p


def eco(city, p, u=1.0, s=0.0, energy='coal'):
    q = p[p['in_table']]
    retro = q['cum_share'] <= s + 1e-9
    k0, kr = kappa(q, u), kappa(q, u, energy)
    cc = np.where(retro, (q['C0'] + q[f'dC_{energy}']) * u * kr, q['C0'] * u * k0)
    cc = pd.Series(cc, index=q.index).groupby(q['city']).sum()
    cs = city.loc[cc.index]
    return 1 - (cs['cons'] + cc) / (cs['R'] + cs['T'])


def deliverable(city, p, phi, energy='coal', radius=250, wscale=1.0, u=1.0):
    q = p[p['in_table']].copy()
    k0, kr = kappa(q, u), kappa(q, u, energy)
    tot = (q['C0'] + q[f'dC_{energy}'] * wscale) * u * kr      # retrofitted, hours capped
    q['C0'] = q['C0'] * u * k0
    q[f'dC_{energy}'] = tot - q['C0']
    q[f'av_{energy}'] = q[f'av_{energy}'] * kr
    sto = q[f'storage_ok_{energy}_{radius}'].astype(bool)
    sea = (q['cool'] == 'SEA') if SEA_EXEMPT else pd.Series(False, index=q.index)
    ok = sto & sea                  # seawater plants: make-up water desalinated on site
    for name, g in q.groupby('city'):
        cs = city.loc[name]
        V = (cs['R'] + cs['T']) * (1 - phi) - cs['cons'] - g['C0'].sum()
        g = g[sto[g.index] & ~sea[g.index]]
        if V <= 0 or g.empty:
            continue
        ok[g.index[g[f'dC_{energy}'].cumsum() <= V]] = True
    av = q[f'av_{energy}']
    return dict(deliverable_Gt=av[ok].sum(), storage_only_Gt=av[sto].sum(),
                potential_Gt=av.sum(), water_stressed_GW=q.loc[sto & ~ok, 'cap_MW'].sum() / 1e3)


def wmedian(x, w):
    o = np.argsort(x.values)
    cw = np.cumsum(w.values[o]) / w.sum()
    return float(np.interp(0.5, cw, x.values[o]))


def main():
    city, p = load()
    q = p[p['in_table']]
    gw = (q.groupby('city')['cap_MW'].sum() / 1e3)
    e = {'no coal': eco(city, p, u=0.0), 'today': eco(city, p),
         'CCS coal loop': eco(city, p, s=1.0), 'CCS external': eco(city, p, s=1.0, energy='ext')}
    E = pd.DataFrame(e).join(gw.rename('GW')).join(city[['R', 'cons', 'T', 'yellow', 'snwd_mr', 'snwd_er', 'quota_in']])
    E['drop_pp_coal'] = 100 * (E['today'] - E['CCS coal loop'])
    E['drop_pp_ext'] = 100 * (E['today'] - E['CCS external'])
    E['eco_water_lost_coal'] = (E['today'] - E['CCS coal loop']) * (E['R'] + E['T'])
    E['eco_water_lost_ext'] = (E['today'] - E['CCS external']) * (E['R'] + E['T'])

    # headline numbers
    head = {'cities': len(E), 'GW': E['GW'].sum(),
            'added_consumption_coal_1e8m3': q['dC_coal'].sum(),
            'added_consumption_ext_1e8m3': q['dC_ext'].sum(),
            'loop_share_pct': 100 * (1 - q['dC_ext'].sum() / q['dC_coal'].sum()),
            'coal_consumption_today_1e8m3': q['C0'].sum()}
    for k in e:
        head[f'median_e_{k}'] = wmedian(E[k], E['GW'])
    for th in THRESH:
        for k in e:
            head[f'GW_below_{int(th*100)}_{k}'] = E.loc[E[k] < th, 'GW'].sum()
            head[f'cities_below_{int(th*100)}_{k}'] = int((E[k] < th).sum())
        for k in ['CCS coal loop', 'CCS external']:
            cr = (E['today'] >= th) & (E[k] < th)
            head[f'GW_pushed_below_{int(th*100)}_{k}'] = E.loc[cr, 'GW'].sum()
            head[f'cities_pushed_below_{int(th*100)}_{k}'] = int(cr.sum())
    for d in (5, 10):
        head[f'cities_drop_gt{d}pp'] = int((E['drop_pp_coal'] > d).sum())
        head[f'GW_drop_gt{d}pp'] = E.loc[E['drop_pp_coal'] > d, 'GW'].sum()

    # surface: utilisation x retrofit share
    rows = []
    for u in np.round(np.arange(0.6, 1.41, 0.1), 2):
        for s in np.round(np.arange(0, 1.01, 0.1), 2):
            for en in ['coal', 'ext']:
                x = eco(city, p, u=u, s=s, energy=en)
                w = gw.loc[x.index]
                kr = kappa(q, u, en)
                capped = (q['cum_share'] <= s + 1e-9) & (kr < 1)
                rows.append(dict(u=u, hours=round(4330 * u), retrofit=s, energy=en,
                                 GW_capped=q.loc[capped, 'cap_MW'].sum() / 1e3,
                                 lost_TWh=(q['gen0_TWh'] * u * (1 - kr))[capped].sum(),
                                 median_e=wmedian(x, w),
                                 **{f'GW_below_{int(t*100)}': w[x < t].sum() for t in THRESH},
                                 eco_water_lost_1e8m3=((e['today'] - x) * (city.loc[x.index, 'R'] + city.loc[x.index, 'T'])).sum()))
    surf = pd.DataFrame(rows)

    # trade-off: reserve kept for ecosystems vs deliverable abatement
    rows = []
    for phi in np.round(np.arange(0, 0.91, 0.05), 2):
        for en in ['coal', 'ext']:
            for r in (250, 500):
                rows.append(dict(phi=phi, energy=en, radius=r, **deliverable(city, p, phi, en, r)))
    trade = pd.DataFrame(rows)
    for en in ['coal', 'ext']:
        t = trade[(trade.energy == en) & (trade.radius == 250)].sort_values('phi')
        for target in (1.0, 0.7):
            # refine on a 0.01 grid inside the 0.05 bracket (linear interpolation on the coarse
            # grid overstates the threshold where deliverable abatement is convex in phi)
            lo = t.loc[t['deliverable_Gt'] >= target, 'phi'].max()
            fine = np.round(np.arange(lo, min(lo + 0.051, 0.91), 0.01), 2)
            dv = np.array([deliverable(city, p, ph, en, 250)['deliverable_Gt'] for ph in fine])
            head[f'phi_at_{target}Gt_{en}'] = float(np.interp(-target, -dv, fine))
    # robustness: one assumption at a time, coal loop, 250 km unless stated
    rows = []
    base = city.copy()
    variants = [('main', {}, base), ('external energy (wind or PV)', dict(energy='ext'), base),
                ('500 km pipelines', dict(radius=500), base),
                ('capture water +25%', dict(wscale=1.25), base),
                ('capture water -25%', dict(wscale=0.75), base),
                ('utilisation +20%', dict(u=1.2), base), ('utilisation -20%', dict(u=0.8), base),
                ('no Yellow River allocation', {}, base.assign(T=base['T'] - base['yellow'])),
                ('no transfers at all', {}, base.assign(T=0.0))]
    for name, kw, cty in variants:
        for phi in (0.2, 0.5, 0.7):
            r = deliverable(cty, p, phi, **kw)
            rows.append(dict(setting=name, phi=phi, **r))
    rob = pd.DataFrame(rows)
    print(rob.pivot(index='setting', columns='phi', values='deliverable_Gt').round(2).to_string())
    with pd.ExcelWriter(OUT) as xw:
        rob.to_excel(xw, sheet_name='robustness', index=False)
        pd.DataFrame(head, index=['value']).T.to_excel(xw, sheet_name='headline')
        E.reset_index().rename(columns={'index': 'city'}).to_excel(xw, sheet_name='city', index=False)
        surf.to_excel(xw, sheet_name='surface', index=False)
        trade.to_excel(xw, sheet_name='tradeoff', index=False)
    for k, v in head.items():
        print(f'{k:45s} {v:10.3f}' if isinstance(v, float) else f'{k:45s} {v}')
    print(trade[trade.radius == 250].pivot(index='phi', columns='energy', values='deliverable_Gt').round(2).to_string())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
