# -*- coding: utf-8 -*-
"""The energy-penalty loop: why CCS needs more water than its abatement suggests.

Capture costs output (W_PENALTY = 0.267 MWh per t captured).  Keeping net
output at its baseline means burning more coal, whose flue gas passes through
the same capture unit and costs more output again.  Per t of baseline CO2 the
loop is a geometric series with ratio

    k_i = CAPTURE_RATE * ef_i * p_i,    p_i = 3.6 W_PENALTY / eta_i  (GJ coal / t captured)

where ef_i is the plant's CO2 per GJ of coal.  Coal burned and CO2 generated
rise by F_i = 1 / (1 - k_i); CO2 captured is CAPTURE_RATE * F_i * E0, the
residual (1 - CAPTURE_RATE) * F_i * E0, and the net abatement shrinks to
E0 * (1 - (1 - CAPTURE_RATE) * F_i).

Water.  The CCS-added water of each plant (IECM, service basis) is turned into
an intensity per t captured and re-applied to the captured volume of three
cases, everything else (storage feasibility, A1) held fixed:

    no loop       capture without any energy penalty: captured = 0.9 E0
    this study    the penalty loop with the parameters above
    IECM          the plant-level IECM penalty used in the main results

Energy source.  The CCS-added water splits into a CAPTURE-UNIT part (solvent,
flue-gas and compression cooling: the regeneration heat is rejected in the
capture unit whatever its source) and an ENERGY-SUPPLY part (here: the plant's
own water per MWh times the output lost, W_PENALTY).  `energy_sources`
re-supplies the capture energy from elsewhere -- gas, grid or renewable power --
which breaks the coal loop (captured = 0.9 E0) and moves the energy-supply water
out of the plant's basin.  Only the capture-unit water then counts against the
local water limit; the off-site water is reported separately.

Outputs
    outputs/r2_penalty_loop.xlsx
"""
import importlib, os
import numpy as np
import pandas as pd

import _r2_config as C

c14 = importlib.import_module('14_cost_feasibility')
c15 = importlib.import_module('15_unit_features')

CASES = ['no loop', 'this study', 'IECM']


def w_penalty(q_steam):
    """Output lost per t captured (MWh/t) for regeneration heat q_steam GJ/t."""
    return q_steam * C.STEAM_TO_POWER / 3.6 + C.Q_ELEC


def loop(m, w=None):
    """Per-plant loop terms under the companion-study parameters."""
    w = C.W_PENALTY if w is None else w
    c = C.CAPTURE_RATE
    e0 = m['co2_Mt_yr']
    fuel_gj = m['fuel0_t'] * m['coal_cv_GJ_per_t']
    d = pd.DataFrame(index=m.index)
    d['ef_t_per_GJ'] = e0 * 1e6 / fuel_gj
    d['p_GJ_per_t'] = 3.6 * w / (m['eta0_pct'] / 100)
    d['k'] = c * d['ef_t_per_GJ'] * d['p_GJ_per_t']
    d['F'] = 1 / (1 - d['k'])
    d['F_IECM'] = m['fuel1_t'] / m['fuel0_t'] * m['service_scale']
    # the capture energy implied by IECM: the extra fuel at constant output,
    # as electricity-equivalent per t captured, and the matching loop factor
    d['k_iecm'] = 1 - 1 / d['F_IECM']
    d['lam_iecm'] = (m['gen_MWh'] * (d['F_IECM'] - 1)
                     / (c * e0 * 1e6 * d['F_IECM']))
    for case, f in [('no loop', 1.0), ('this study', d['F']), ('IECM', None)]:
        if case == 'IECM':
            cap, av = m['captured_svc_Mt'], m['avoided_Mt']
            coal = d['F_IECM']
        else:
            cap = c * f * e0
            av = e0 * (1 - (1 - c) * f)
            coal = f * np.ones(len(m))
        d[f'captured_Mt | {case}'] = cap
        d[f'avoided_Mt | {case}'] = av
        d[f'coal_x | {case}'] = coal
    return d


def rounds(d, m, n=5, key='k_iecm'):
    """Captured CO2 per t of baseline CO2, round by round (fleet, E0-weighted)."""
    c, w, k = C.CAPTURE_RATE, m['co2_Mt_yr'], d[key]
    rows = [{'round': i, 'captured_t_per_t_E0':
             np.average(c * k ** i, weights=w)} for i in range(n)]
    rows.append({'round': f'{n}+', 'captured_t_per_t_E0':
                 np.average(c * k ** n / (1 - k), weights=w)})
    return pd.DataFrame(rows)


def water_cases(d, m):
    """Fleet water, stress and deliverable abatement in the three cases."""
    a1 = m[f'A1_EFR{int(round(C.EFR * 100)):02d}_亿m3']
    has = m['R_亿m3'] > 0
    dW = m['ccs_withdrawal_亿m3'] - m['base_withdrawal_亿m3']
    dC = m['ccs_consumption_亿m3'] - m['base_consumption_亿m3']
    rows = []
    for case in CASES:
        f = d[f'captured_Mt | {case}'] / m['captured_svc_Mt']
        W = m['base_withdrawal_亿m3'] + dW * f
        stressed = has & ((a1 <= 0) | (W > a1))
        av = d[f'avoided_Mt | {case}']
        cap = d[f'captured_Mt | {case}']
        # storage rematched to the CO2 each case must store (IECM = main case)
        sto = (m['storage_ok'] if case == 'IECM'
               else storage_ok_need(m, cap / (C.CAPTURE_RATE * m['co2_Mt_yr']), ('case', case)))
        rows.append({
            'case': case,
            'coal_burned_x': np.average(d[f'coal_x | {case}'], weights=m['co2_Mt_yr']),
            'captured_Gt': cap.sum() / 1e3,
            'avoided_Gt': av.sum() / 1e3,
            'captured_per_t_avoided': cap.sum() / av.sum(),
            'added_withdrawal_1e8m3': (dW * f).sum(),
            'added_consumption_1e8m3': (dC * f).sum(),
            'withdrawal_rise_pct': 100 * (dW * f).sum() / m['base_withdrawal_亿m3'].sum(),
            'water_stressed_GW': m.loc[stressed, 'cap_MW'].sum() / 1e3,
            'water_stressed_cap_pct': 100 * m.loc[stressed, 'cap_MW'].sum() / m['cap_MW'].sum(),
            'deliverable_Gt': av[sto & ~stressed].sum() / 1e3,
        })
    return pd.DataFrame(rows)


def cap_energy(d, P):
    """Per plant: capture energy lambda (MWh-e/t captured) and loop factor
    kappa for one parameter set (see C.ENERGY_CASES)."""
    if P['energy'] == 'ref':
        lam = pd.Series(C.W_PENALTY, index=d.index)
        kap = d['k']
    else:
        lam = d['lam_iecm'] * P['energy_scale']
        kap = d['k_iecm'] * P['energy_scale']
    return lam, kap


def water_split(d, m, lam=None):
    """Per plant, m3 per t captured: capture-unit vs energy-supply water.

    IECM holds the gross output of the retrofitted unit and burns more coal to
    raise the reboiler steam, so the condenser duty is unchanged and the water
    the retrofit adds at the SAME hours is the capture unit's (cooling of the
    regeneration heat, flue gas and compressor; process make-up) plus the FGD
    water of the extra coal.  At those hours the unit captures C/s.  Hence

        omega = (W_ccs/s - W0) / (C/s) = (W_ccs - s W0) / C      capture unit
        energy supply = (s - 1) W0 / C                            extra output

    where W_ccs is the constant-service volume (intensity x generation) and
    W0 the baseline: the coal loop's own water is the baseline water of the
    extra running needed to restore delivered electricity; the capture unit
    handles all the CO2 captured, including that of the extra coal.  The
    split is made at the IECM lambda; for another lambda both parts scale
    with it."""
    lam = d['lam_iecm'] if lam is None else lam
    s = m['service_scale']
    C = m['captured_svc_Mt'] * 1e6
    out = pd.DataFrame(index=m.index)
    for k in ['withdrawal', 'consumption']:
        W1, W0 = m[f'ccs_{k}_亿m3'] * 1e8, m[f'base_{k}_亿m3'] * 1e8
        unit0 = ((W1 - s * W0) / C).clip(lower=0)
        energy0 = (W1 - W0) / C - unit0
        out[f'energy_{k}'] = energy0 * lam / d['lam_iecm']
        out[f'unit_{k}'] = unit0 * lam / d['lam_iecm']
    return out


def provincial_factors(m):
    """Per plant: grid CO2 factor and water intensity of its province.

    average   MEE 2022 provincial factor; grid water = fossil share
              (EF_prov / EF_fossil) x the province's coal-fleet water per MWh
    marginal  the extra load is met by the province's own coal fleet
    NGCC water follows the province's cooling mix: NGCC_WC x (provincial /
    national coal-fleet water per MWh)."""
    g = m.groupby('province')
    coal_wc = (g['base_consumption_亿m3'].sum() * 1e8 / g['gen_MWh'].sum())
    coal_ef = g['co2_Mt_yr'].sum() * 1e6 / g['gen_MWh'].sum()
    nat_wc = m['base_consumption_亿m3'].sum() * 1e8 / m['gen_MWh'].sum()
    ef = pd.Series(C.GRID_EF_PROV).reindex(coal_wc.index).fillna(C.GRID_EF_NATIONAL)
    t = pd.DataFrame({'grid_ef_avg': ef,
                      'fossil_share': (ef / C.GRID_EF_FOSSIL).clip(upper=1.0),
                      'coal_ef': coal_ef, 'coal_wc': coal_wc})
    t['grid_wc_avg'] = t['fossil_share'] * t['coal_wc']
    t['ngcc_wc'] = C.NGCC_WC * t['coal_wc'] / nat_wc
    # withdrawal: same construction on the coal fleet's withdrawal per MWh;
    # gas power takes the province's withdrawal/consumption ratio
    t['coal_ww'] = g['base_withdrawal_亿m3'].sum() * 1e8 / g['gen_MWh'].sum()
    t['grid_ww_avg'] = t['fossil_share'] * t['coal_ww']
    t['ngcc_ww'] = t['ngcc_wc'] * t['coal_ww'] / t['coal_wc']
    # biomass power: steam cycle, BIO_WC scaled in the same way
    t['bio_wc'] = C.BIO_WC * t['coal_wc'] / nat_wc
    t['bio_ww'] = t['bio_wc'] * t['coal_ww'] / t['coal_wc']
    t['GW'] = g['cap_MW'].sum() / 1e3
    return t


SOURCES = ['Coal, integrated (today)', 'Natural gas', 'Grid power',
           'Wind power', 'Solar PV', 'Wind power + heat pump', 'Solar PV + heat pump',
           'Biomass']


def biomass_price(m):
    """Delivered residue price per plant, USD/GJ (step 48: purchase + transport
    from the nearest cells that cover the fuel of boiler and power plant)."""
    b = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_biomass_supply.pkl'))['plant']
    return m['pid'].map(b.set_index('pid')['usd_per_GJ'])


def biomass_fuel(q, q_el, P):
    """Residue fuel, GJ per t captured: steam boiler for the regeneration heat
    q (GJ/t) and a biomass power plant for the capture electricity q_el."""
    return q / P['bio_boiler_eff'] + q_el * 3.6 / P['bio_power_eff']


def plant_prices(m, re_price='mean'):
    """Per-plant energy prices: electricity USD/MWh (wind, PV, grid), gas USD/GJ,
    coal USD/t.  re_price picks 'min' / 'mean' / 'max' of the 2025 and 2026
    mechanism prices.  See C.PRICE_DIR and the notes in _r2_config."""
    import os
    sheet = {'coal_benchmark_tariff.csv': 'price_coal_benchmark', 'gas_citygate_2019.csv': 'price_gas_citygate',
             'renewable_mechanism_price_2025_2026.csv': 'price_renewable_mechanism'}
    rd = lambda f: (C.read_input(sheet[f]) if C.INPUT_XLSX else pd.read_csv(os.path.join(C.PRICE_DIR, f)))
    cb = rd('coal_benchmark_tariff.csv').set_index('province')['price_cny_per_kwh']
    gs = rd('gas_citygate_2019.csv').set_index('province')['price_cny_per_m3']
    re = rd('renewable_mechanism_price_2025_2026.csv').set_index('region')
    alias = {'福建': '福建其它', '安徽': '安徽统一'}

    def region(prov, city):
        if prov == '河北':
            return '冀北电网' if city in C.JIBEI else '河北南网'
        return alias.get(prov, prov)

    k = 1000 / C.CNY_PER_USD                     # CNY/kWh -> USD/MWh
    out = pd.DataFrame(index=m.index)
    out['grid_usd_mwh'] = m['province'].map(cb) * k
    reg = [region(p, c) for p, c in zip(m['province'], m['city'])]
    for name in ['wind', 'pv']:
        yrs = re[[f'{name}_2025', f'{name}_2026']]
        v = getattr(yrs, re_price)(axis=1, skipna=False)
        price = pd.Series(reg, index=m.index).map(v) * k
        out[f'{name}_usd_mwh'] = price.fillna(out['grid_usd_mwh'])     # no price -> coal benchmark
        out[f'{name}_has_price'] = price.notna()
    out['gas_usd_gj'] = m['province'].map(gs) / C.GAS_GJ_PER_M3 / C.CNY_PER_USD
    out['coal_usd_t'] = m['coal_usd_per_t']
    assert out.notna().all().all(), out[out.isna().any(axis=1)].head()
    return out


_EXT_STORAGE = {}


def storage_ok_need(m, factor, key, radius=None):
    """Injection feasibility when each plant must store c*E0*factor_i
    (factor = F for on-site coal, 1 for external energy).  The source-sink
    matching of step 13 is rerun with this need; cached by key."""
    radius = radius or C.MAIN_RADIUS
    if (key, radius) not in _EXT_STORAGE:
        c13 = importlib.import_module('13_source_sink')
        sinks, crs, _ = c13.load_sinks()
        p = c13.load_plants(crs)
        f = pd.Series(np.asarray(factor, float), index=m['pid'].values)
        p['need_inj'] = p['co2_Mt_yr'] * C.CAPTURE_RATE * p['pid'].map(f).fillna(1.0)
        r = c13.match(p, sinks, radius, 'cost')
        _EXT_STORAGE[(key, radius)] = r['feasible']
    return m['pid'].map(_EXT_STORAGE[(key, radius)]).fillna(False).astype(bool)


def storage_ok_external(m, radius=None):
    """External capture energy: no extra fuel, each plant stores c*E0."""
    return storage_ok_need(m, np.ones(len(m)), 'external', radius)


def energy_sources(d, m, case='central'):
    """Fleet outcome when the capture energy (IECM-based, see cap_energy) comes from
    different sources, with provincial grid / gas factors and one of the
    C.ENERGY_CASES parameter sets.  A1 is held fixed; storage feasibility is
    rematched for external sources (see storage_ok_external)."""
    P = C.ENERGY_CASES[case] if isinstance(case, str) else case
    case = case if isinstance(case, str) else P.get('name', 'custom')
    lam, kap = cap_energy(d, P)
    F = 1 / (1 - kap)
    # plant-level IECM regeneration heat (GJ/t) and capture + compression
    # electricity (MWh/t), scaled with the capture energy of the case
    scale = lam / d['lam_iecm']
    q = m['q_regen_GJ_per_t'] * scale          # regeneration heat, GJ/t
    q_el = m['e_capture_MWh_per_t'] * scale    # electricity, MWh/t
    c = C.CAPTURE_RATE
    e0 = m['co2_Mt_yr']
    ws = water_split(d, m, lam)
    pf = provincial_factors(m).reindex(m['province']).set_index(m.index)
    if P['grid'] == 'average':
        grid_ef, grid_wc, grid_ww = pf['grid_ef_avg'], pf['grid_wc_avg'], pf['grid_ww_avg']
    else:
        grid_ef, grid_wc, grid_ww = pf['coal_ef'], pf['coal_wc'], pf['coal_ww']
    a1 = m[f'A1_EFR{int(round(C.EFR * 100)):02d}_亿m3']
    has = m['R_亿m3'] > 0
    sto_ext = storage_ok_external(m)
    # on-site coal stores c*E0*F; F depends on the capture energy of the case
    sto_coal = (m['storage_ok'] if P['energy_scale'] == 1.0 and P['energy'] == 'iecm'
                else storage_ok_need(m, F, ('coal', P['energy'], P['energy_scale'])))
    heat_mwh = q / 3.6
    pr = plant_prices(m, P['re_price'])
    rows = []
    for src in SOURCES:
        if src.startswith('Coal'):
            cap = c * F * e0
            extra_co2 = 0.0
            local = {k: (ws[f'unit_{k}'] + ws[f'energy_{k}']) * cap * 1e6
                     for k in ['withdrawal', 'consumption']}
            offsite = offsite_w = 0.0
            energy = (F - 1) * m['fuel0_t'] * m['coal_cv_GJ_per_t'] / 1e9
            unit = 'EJ coal'
            cost = (F - 1) * m['fuel0_t'] * pr['coal_usd_t']          # USD/yr
        else:
            cap = c * e0
            if src == 'Biomass':
                # biogenic CO2 counted as zero.  The boiler's steam is condensed
                # in the capture unit; the power plant's cooling water (BIO_WC,
                # scaled to the province's cooling mix) is off-site, as NGCC
                fuel_t = biomass_fuel(q, q_el, P)
                co2_t = 0.0
                wc_t, ww_t = q_el * pf['bio_wc'], q_el * pf['bio_ww']
                energy = fuel_t * cap * 1e6 / 1e9
                unit = 'EJ biomass'
                cost = fuel_t * biomass_price(m) * cap * 1e6
            elif src == 'Natural gas':
                co2_t = q / P['ng_eff'] * C.NG_EF + q_el * P['ngcc_ef']
                wc_t = q_el * pf['ngcc_wc'] * P['ngcc_wscale']
                ww_t = q_el * pf['ngcc_ww'] * P['ngcc_wscale']
                gj_t = q / P['ng_eff'] + q_el * C.NGCC_GJ_PER_MWH
                energy = gj_t * cap * 1e6 / 1e9
                unit = 'EJ gas'
                cost = gj_t * pr['gas_usd_gj'] * cap * 1e6
            else:
                cop = P['hp_cop'] if 'heat pump' in src else C.EBOILER_COP
                mwh_t = heat_mwh / cop + q_el
                if src == 'Grid power':
                    ef, wc, ww, price = grid_ef, grid_wc, grid_ww, pr['grid_usd_mwh']
                elif src.startswith('Wind'):
                    ef, wc, ww, price = 0.0, C.WIND_WC, C.WIND_WC, pr['wind_usd_mwh']
                else:   # panel-cleaning water is withdrawn and consumed
                    ef, wc, ww, price = 0.0, P['pv_wc'], P['pv_wc'], pr['pv_usd_mwh']
                co2_t, wc_t, ww_t = mwh_t * ef, mwh_t * wc, mwh_t * ww
                energy = mwh_t * cap * 1e6 / 1e6
                unit = 'TWh power'
                cost = mwh_t * price * cap * 1e6
            extra_co2 = co2_t * cap
            local = {k: ws[f'unit_{k}'] * cap * 1e6 for k in ['withdrawal', 'consumption']}
            offsite = wc_t * cap * 1e6
            offsite_w = ww_t * cap * 1e6
        avoided = e0 - (1 - c) * (cap / c) - extra_co2
        # spread across plants of the total consumption per t avoided (local +
        # energy supply elsewhere), 5th-95th percentiles weighted by avoided CO2;
        # plants whose capture energy emits more than capture avoids are left out
        wpt = (local['consumption'] + offsite) / (avoided * 1e6)
        okp = avoided > 0
        xs, ws_ = np.asarray(wpt[okp], float), np.asarray(avoided[okp], float)
        o_ = np.argsort(xs)
        cw_ = (np.cumsum(ws_[o_]) - 0.5 * ws_[o_]) / ws_.sum()
        pq = lambda qq: float(np.interp(qq, cw_, xs[o_]))
        W = m['base_withdrawal_亿m3'] + local['withdrawal'] / 1e8
        stressed = has & ((a1 <= 0) | (W > a1))
        rows.append({
            'source': src, 'case': case,
            'captured_Gt': cap.sum() / 1e3,
            'avoided_Gt': avoided.sum() / 1e3,
            'avoided_per_t_captured': avoided.sum() / cap.sum(),
            'energy': float(np.sum(energy)), 'energy_unit': unit,
            'local_withdrawal_1e8m3': local['withdrawal'].sum() / 1e8,
            'local_consumption_1e8m3': local['consumption'].sum() / 1e8,
            'offsite_consumption_1e8m3': float(np.sum(offsite)) / 1e8,
            'offsite_withdrawal_1e8m3': float(np.sum(offsite_w)) / 1e8,
            'unit_withdrawal_1e8m3': (ws['unit_withdrawal'] * cap * 1e6).sum() / 1e8,
            'unit_consumption_1e8m3': (ws['unit_consumption'] * cap * 1e6).sum() / 1e8,
            'local_consumption_m3_per_t_avoided': local['consumption'].sum() / (avoided.sum() * 1e6),
            'total_consumption_m3_per_t_avoided': (local['consumption'].sum() + np.sum(offsite))
                                                  / (avoided.sum() * 1e6),
            'total_consumption_m3_per_t_avoided_p5': pq(0.05),
            'total_consumption_m3_per_t_avoided_p95': pq(0.95),
            'water_stressed_GW': m.loc[stressed, 'cap_MW'].sum() / 1e3,
            'water_stressed_cap_pct': 100 * m.loc[stressed, 'cap_MW'].sum() / m['cap_MW'].sum(),
            # storage: the main-case matching for the integrated case, a
            # rematch on c*E0 for external sources (less CO2 to store)
            'injection_feasible_cap_pct': 100 * m.loc[(sto_coal if src.startswith('Coal')
                                                       else sto_ext), 'cap_MW'].sum() / m['cap_MW'].sum(),
            'deliverable_Gt': avoided[(sto_coal if src.startswith('Coal') else sto_ext)
                                      & ~stressed].sum() / 1e3,
            'energy_cost_bn_usd': float(np.sum(cost)) / 1e9,
            # undefined when the source emits more than capture avoids
            'energy_cost_usd_per_t_avoided': (float(np.sum(cost)) / (avoided.sum() * 1e6)
                                              if avoided.sum() > 0 else np.nan),
        })
    return pd.DataFrame(rows), ws


RANGE_COLS = ['avoided_Gt', 'energy', 'local_consumption_1e8m3',
              'offsite_consumption_1e8m3', 'unit_consumption_1e8m3',
              'water_stressed_cap_pct', 'deliverable_Gt',
              'energy_cost_bn_usd', 'energy_cost_usd_per_t_avoided']


def energy_range(d, m, cases=None):
    """Central result plus the low/high bounds of every column over a set of
    parameter cases (default: the capture-energy scenarios)."""
    cases = C.ENERGY_CASES if cases is None else cases
    out = {k: energy_sources(d, m, dict(P, name=k))[0].set_index('source')
           for k, P in cases.items()}
    es = out['central'].copy()
    for col in RANGE_COLS + ['total_water', 'total_withdrawal']:
        if col in ('total_water', 'total_withdrawal'):
            kind = 'consumption' if col == 'total_water' else 'withdrawal'
            v = {k: t[f'local_{kind}_1e8m3'] + t[f'offsite_{kind}_1e8m3']
                 for k, t in out.items()}
            es[col] = v['central']
        else:
            v = {k: t[col] for k, t in out.items()}
        both = pd.concat(v, axis=1)
        es[f'{col}_lo'] = both.min(axis=1)
        es[f'{col}_hi'] = both.max(axis=1)
    return es.reset_index(), pd.concat(out.values()).reset_index()


def by_group(d, m, key):
    g = m[[key, 'cap_MW']].join(d[['F', 'p_GJ_per_t']])
    g['cap_per_av'] = d['captured_Mt | this study'] / d['avoided_Mt | this study']
    g['eta0_pct'] = m['eta0_pct']
    out = g.groupby(key).apply(lambda s: pd.Series({
        'GW': s['cap_MW'].sum() / 1e3,
        'eta0_pct': np.average(s['eta0_pct'], weights=s['cap_MW']),
        'p_GJ_per_t': np.average(s['p_GJ_per_t'], weights=s['cap_MW']),
        'F': np.average(s['F'], weights=s['cap_MW']),
        'captured_per_t_avoided': np.average(s['cap_per_av'], weights=s['cap_MW'])}),
        include_groups=False)
    return out.sort_values('F', ascending=False).reset_index()


def main():
    m = c15.load()
    d = loop(m)
    rd = rounds(d, m)
    wc = water_cases(d, m)
    cool = by_group(d, m.assign(cool=m['cool']), 'cool')
    steam = by_group(d, m, 'steam')
    es, ws = energy_sources(d, m)
    rng, allcases = energy_range(d, m)
    rng_ext, ext_cases = energy_range(d, m, C.EXTERNAL_CASES)
    pf = provincial_factors(m)
    split = m[['cool', 'cap_MW']].join(ws).groupby('cool').apply(
        lambda g: pd.Series({k: np.average(g[k], weights=g['cap_MW']) for k in ws.columns}),
        include_groups=False).reset_index()

    with pd.ExcelWriter(C.OUTDIR + '/r2_penalty_loop.xlsx') as xw:
        wc.to_excel(xw, sheet_name='cases', index=False)
        rd.to_excel(xw, sheet_name='rounds', index=False)
        cool.to_excel(xw, sheet_name='by_cooling', index=False)
        steam.to_excel(xw, sheet_name='by_steam', index=False)
        es.to_excel(xw, sheet_name='energy_sources', index=False)
        rng.to_excel(xw, sheet_name='energy_sources_range', index=False)
        allcases.to_excel(xw, sheet_name='energy_sources_cases', index=False)
        rng_ext.to_excel(xw, sheet_name='energy_sources_ext_range', index=False)
        ext_cases.to_excel(xw, sheet_name='energy_sources_ext_cases', index=False)
        pf.reset_index().to_excel(xw, sheet_name='provincial_factors', index=False)
        split.to_excel(xw, sheet_name='water_split_by_cooling', index=False)
        m[['pid', 'cool', 'steam', 'cap_MW', 'eta0_pct']].join(d).to_excel(
            xw, sheet_name='plant_level', index=False)

    pd.set_option('display.width', 250)
    print(f'W_PENALTY = {C.W_PENALTY:.3f} MWh/t captured')
    for title, t in [('CASES', wc), ('ROUNDS (t captured per t baseline CO2)', rd),
                     ('BY COOLING', cool), ('BY STEAM CLASS', steam),
                     ('WATER SPLIT, m3 per t captured', split),
                     ('ENERGY SOURCE FOR CAPTURE', es),
                     ('PROVINCIAL FACTORS', pf.reset_index()),
                     ('EXTERNAL-PARAMETER CASES', ext_cases[['source', 'case', 'avoided_Gt',
                       'deliverable_Gt', 'energy_cost_usd_per_t_avoided']]),
                     ('RANGE (capture energy low / central / high)',
                      rng[['source'] + [c + s for c in ['avoided_Gt', 'total_water', 'deliverable_Gt']
                                        for s in ['', '_lo', '_hi']]])]:
        print('\n' + title)
        print(t.round(3).to_string(index=False))
    print('\nwrote r2_penalty_loop.xlsx')


if __name__ == '__main__':
    main()
