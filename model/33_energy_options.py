# -*- coding: utf-8 -*-
"""Step 33 -- capture energy options, plant by plant.

Per plant and option (coal loop = the plant's own steam and power; natural gas;
grid; wind or PV with an electrode boiler or a high-temperature heat pump), per
year: CO2 captured and avoided, local and off-site water withdrawal and
consumption, purchased electricity, and the full-chain cost

    capture non-fuel cost x captured + purchased energy
    + annualised capex and O&M of the external heat supply + T&S x captured

Capture energy is plant-specific (IECM, see 16_penalty_loop.energy_sources).
Equipment data: Danish Energy Agency, Technology Data for Industrial Process
Heat (2026), EUR2025 at the 2025 rate (C.USD_PER_EUR), 8% discount rate.  Heat-pump COP 2.5
(central value of Table S3; env HP_COP for the alternatives, e.g. 2.2 from the DEA
data for an 80 K lift with steam generation, 3.4 for MVR).  T&S from the 250 km matching, or from the 800 km run for
plants without sinks within 250 km; 46 plants without any sink within 800 km
have no T&S cost.

Storage feasibility flags: coal loop (stores c*E0*F) and external energy
(stores c*E0), each at 250 and 500 km (16_penalty_loop.storage_ok_need).

Output: outputs/r2_energy_options.xlsx (+ .pkl for the next steps)
"""
import importlib, os, sys
import numpy as np
import pandas as pd

import _r2_config as C
pl = importlib.import_module('16_penalty_loop')
c14 = importlib.import_module('14_cost_feasibility')
c15 = importlib.import_module('15_unit_features')

# sensitivity runs: HP_COP=3.4 R2_OPT_OUT=sensitivity/sens_mvr ; HP_CAPEX=0.9 R2_OPT_OUT=sensitivity/sens_capex
OUT = os.path.join(C.OUTDIR, os.environ.get('R2_OPT_OUT', 'r2_energy_options'))

# DEA Technology Data for Industrial Process Heat (2026), EUR2025 x C.USD_PER_EUR
import os as _os
EUR = C.eur_to_usd(2025)
crf = lambda r, n: r / (1 - (1 + r) ** -n)
HP_COP = float(_os.environ.get('HP_COP', C.ENERGY_CASES['central']['hp_cop']))   # 2.5, as Figure 1 / Table S3
HP_CAPEX = float(_os.environ.get('HP_CAPEX', 1.40))   # M EUR / MWth (1.20 + 0.20 steam add-on)
EQ = {  # capex USD/kWth, life yr, fixed O&M USD/kWth/yr, variable O&M USD/MWh_th
    'eboiler':   (110 * EUR, 25, 1.298 * EUR, 0.61 * EUR),
    'heatpump':  (HP_CAPEX * 1000 * EUR, 20, 2.494 * EUR, 3.6 * EUR),
    'gasboiler': (90 * EUR, 25, 2.0 * EUR, 1.23 * EUR)}
# Biomass (CNY2017 -> 2025 USD with C.cny_to_usd(2017)):
#   steam boiler  242.86 CNY/kWth total investment (1.70 M CNY for 10 t/h,
#                 7 MWth), 15 years; LBNL-1003860 / Shen et al. (2017)
#   power plant   304 M CNY for 30 MW = 10,133 CNY/kW_e, 20 years; operation
#                 cost 29.7 M CNY/yr (Zhu et al. 2022, Table 3)
#   the boiler's operation cost takes the same share of investment as the
#   power plant's, 29.7 / 304 = 9.8% per year
_K = C.cny_to_usd(2017)
BIO_OM = 29.7 / 304
BIO_BOILER = (242.86 * _K, 15)        # USD/kWth, years
BIO_POWER = (304e6 / 30e3 * _K, 20)   # USD/kWe, years
def bio_cost(mw_th, mw_e):
    (cb, lb), (cp, lp) = BIO_BOILER, BIO_POWER
    return (mw_th * 1e3 * cb * (crf(0.08, lb) + BIO_OM)
            + mw_e * 1e3 * cp * (crf(0.08, lp) + BIO_OM))
# Gas-fired power for the capture electricity: 9H-class combined cycle, China
# (Feng et al. 2025, 电工技术学报 40(21): 7013-7028): dynamic unit
# investment 2,400-2,430 CNY/kW (mid 2,415), non-fuel variable cost 8.9 CNY/MWh
# (taken to cover O&M; no separate fixed O&M), price year taken as 2024;
# 25 years (DEA v0019 sheet 05).  The source's 6% pre-tax IRR is replaced by the
# model-wide 8% discount rate.
NGCC = (2415e3 * C.cny_to_usd(2024), 25, 0.0, 8.9 * C.cny_to_usd(2024))
def ngcc_cost(mw_e, mwh_e):
    capex, life, fom, vom = NGCC
    return mw_e * (capex * crf(0.08, life) + fom) + mwh_e * vom
def eq_cost(kind, heat_mw, heat_mwh):
    capex, life, fom, vom = EQ[kind]
    return heat_mw * 1e3 * (capex * crf(0.08, life) + fom) + heat_mwh * vom

m = c15.load()
d = pl.loop(m)
P = C.ENERGY_CASES['central']
lam, kap = pl.cap_energy(d, P)
F = 1 / (1 - kap)
scale = lam / d['lam_iecm']
q = m['q_regen_GJ_per_t'] * scale
q_el = m['e_capture_MWh_per_t'] * scale
c = C.CAPTURE_RATE
e0 = m['co2_Mt_yr'] * 1e6                    # t/yr
ws = pl.water_split(d, m, lam)
pf = pl.provincial_factors(m).reindex(m['province']).set_index(m.index)
pr = pl.plant_prices(m, P['re_price'])

# T&S: 250 km matching where feasible, otherwise the 800 km run (cost of reach)
ss = pd.read_excel(C.OUTDIR + '/r2_source_sink.xlsx', sheet_name='plant_level')
ss = ss[ss['order'] == 'cost']
ts800 = ss[ss['radius_km'] == max(C.SHARED_RADII)].set_index('pid')['ts_usd_t']
ts = m['ts_usd_t'].fillna(m['pid'].map(ts800))
ts_src = np.where(m['ts_usd_t'].notna(), '250', np.where(ts.notna(), '800', 'none'))

# capture cost per t captured includes extra fuel -> remove the fuel part
cap_c = c * F * e0
fuel_cost_c = (F - 1) * m['fuel0_t'] * pr['coal_usd_t']
cap_nonfuel = (m['capture_usd_per_t'] - fuel_cost_c / cap_c).clip(lower=0)

hours = m['hours']
rows = []
OPTS = ['Coal loop', 'Natural gas', 'Grid', 'Wind + e-boiler', 'PV + e-boiler',
        'Wind + heat pump', 'PV + heat pump', 'Biomass']
bio_usd_gj = pl.biomass_price(m)
for s in OPTS:
    if s == 'Coal loop':
        cap = cap_c
        extra = 0.0
        locw = (ws['unit_withdrawal'] + ws['energy_withdrawal']) * cap
        locc = (ws['unit_consumption'] + ws['energy_consumption']) * cap
        offw = offc = 0.0
        energy_cost = fuel_cost_c
        capex = 0.0
        elec_twh = 0.0
    else:
        cap = c * e0
        locw = ws['unit_withdrawal'] * cap
        locc = ws['unit_consumption'] * cap
        heat_mw = q * cap / 3.6 / hours          # MWth average
        if s == 'Biomass':
            fuel_t = pl.biomass_fuel(q, q_el, P)
            co2_t = 0.0
            offc, offw = q_el * pf['bio_wc'] * cap, q_el * pf['bio_ww'] * cap
            energy_cost = fuel_t * bio_usd_gj * cap
            capex = bio_cost(heat_mw, q_el * cap / hours)
            elec_twh = 0.0
        elif s == 'Natural gas':
            co2_t = q / P['ng_eff'] * C.NG_EF + q_el * P['ngcc_ef']
            offc = q_el * pf['ngcc_wc'] * cap
            offw = q_el * pf['ngcc_ww'] * cap
            gj_t = q / P['ng_eff'] + q_el * C.NGCC_GJ_PER_MWH
            energy_cost = gj_t * pr['gas_usd_gj'] * cap
            capex = eq_cost('gasboiler', heat_mw, q * cap / 3.6) + ngcc_cost(q_el * cap / hours, q_el * cap)
            elec_twh = 0.0
        else:
            hp = 'heat pump' in s
            cop = HP_COP if hp else C.EBOILER_COP
            mwh_t = q / 3.6 / cop + q_el
            if s == 'Grid':
                ef, wc, ww, price = pf['grid_ef_avg'], pf['grid_wc_avg'], pf['grid_ww_avg'], pr['grid_usd_mwh']
            elif s.startswith('Wind'):
                ef, wc, ww, price = 0.0, C.WIND_WC, C.WIND_WC, pr['wind_usd_mwh']
            else:
                ef, wc, ww, price = 0.0, P['pv_wc'], P['pv_wc'], pr['pv_usd_mwh']
            co2_t = mwh_t * ef
            offc, offw = mwh_t * wc * cap, mwh_t * ww * cap
            energy_cost = mwh_t * price * cap
            capex = eq_cost('heatpump' if hp else 'eboiler', heat_mw, q * cap / 3.6)
            elec_twh = mwh_t * cap / 1e6
        extra = co2_t * cap
    av = e0 - (1 - c) * (cap / c) - extra
    cost = cap_nonfuel * cap + energy_cost + capex + ts * cap
    rows.append(pd.DataFrame({
        'pid': m['pid'], 'option': s, 'captured_t': cap, 'avoided_t': av,
        'local_w_m3': locw, 'local_c_m3': locc, 'off_w_m3': offw, 'off_c_m3': offc,
        'cost_capture_nonfuel': cap_nonfuel * cap, 'cost_energy': energy_cost,
        'cost_capex': capex, 'cost_ts': ts * cap, 'cost_total': cost, 'elec_TWh': elec_twh}))
long = pd.concat(rows, ignore_index=True)
plant = m[['pid', 'province', 'city', 'lon', 'lat', 'cap_MW', 'cool', 'co2_Mt_yr', 'R_亿m3',
           'U_comp_亿m3', 'A1_亿m3', 'water_stressed', 'storage_ok', 'base_withdrawal_亿m3',
           'base_consumption_亿m3', 'capture_usd_per_t']].copy()
plant['ts_usd_t'] = ts.values
plant['ts_src'] = ts_src
plant['cap_nonfuel_usd_t'] = cap_nonfuel.values
plant['grid_ef'] = pf['grid_ef_avg'].values
plant['coal_usd_t'] = pr['coal_usd_t'].values
plant['gas_usd_gj'] = pr['gas_usd_gj'].values
plant['grid_usd_mwh'] = pr['grid_usd_mwh'].values
plant['wind_usd_mwh'] = pr['wind_usd_mwh'].values
plant['pv_usd_mwh'] = pr['pv_usd_mwh'].values
plant['F'] = F.values
plant['storage_ok_coal_250'] = m['storage_ok'].values
plant['storage_ok_ext_250'] = pl.storage_ok_need(m, np.ones(len(m)), 'external', 250).values
plant['storage_ok_coal_500'] = pl.storage_ok_need(m, F, ('coal', 'iecm', 1.0), 500).values
plant['storage_ok_ext_500'] = pl.storage_ok_need(m, np.ones(len(m)), 'external', 500).values
plant['avoided_coal_t'] = long.loc[long.option == 'Coal loop', 'avoided_t'].values
pd.to_pickle({'long': long, 'plant': plant}, OUT + '.pkl')
fleet = long[plant.set_index('pid').loc[long.pid, 'ts_src'].values != 'none'].groupby('option')[
    ['captured_t', 'avoided_t', 'local_w_m3', 'local_c_m3', 'off_w_m3', 'off_c_m3', 'elec_TWh',
     'cost_capture_nonfuel', 'cost_energy', 'cost_capex', 'cost_ts', 'cost_total']].sum()
fleet['usd_per_t_avoided'] = fleet['cost_total'] / fleet['avoided_t']
with pd.ExcelWriter(OUT + '.xlsx') as xw:
    fleet.reset_index().to_excel(xw, sheet_name='fleet', index=False)
    long.to_excel(xw, sheet_name='plant_by_option', index=False)
    plant.to_excel(xw, sheet_name='plant', index=False)
print(fleet[['avoided_t', 'local_c_m3', 'usd_per_t_avoided']].round(2).to_string())
print('wrote', OUT + '.xlsx')
