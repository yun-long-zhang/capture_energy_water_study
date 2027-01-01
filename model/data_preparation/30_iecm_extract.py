# -*- coding: utf-8 -*-
"""Step 30 -- tidy the raw IECM export (IECM数据导出-处理.xlsx).

The raw workbook holds one sheet of unit data (机组实际数据, 6,120 units in the
order of 组合序号) and six IECM runs of ALL units:

    AC / ONCE / WTC   = air-cooled condenser / once-through / wet cooling tower
    W-CCS / WO-CCS    = with / without amine CO2 capture

Each parameter was pasted in IECM's copy format: the parameter name in the top
row, two columns of summary statistics, and the unit values in the column to
the right of the 'Values:' label, in unit order.  This script keeps only the
unit values, gives the parameters short names, and writes

    IECM数据导出-整理.xlsx
        units           unit data (real and IECM rating, cooling, steam ...)
        <scenario> x 6  one row per unit, one column per parameter
        matched_CCS / matched_base
                        each unit's row taken from the scenario of its real
                        cooling technology (closed_loop -> WTC, DAC/IAC -> AC,
                        once through / seawater -> ONCE); operating units
                        only (unit_no 1-5442; 5443+ are planned units)
        params          short name <-> original IECM label, per scenario
        checks          consistency checks of the raw export
"""
import os
import numpy as np
import pandas as pd

import _r2_config as C

R2 = C.R2
RAW = os.path.join(R2, 'IECM数据导出-处理.xlsx')
OUT = os.path.join(R2, 'IECM数据导出-整理.xlsx')

SHORT = {
    'Regenerator Heat Requirement (kJ/kg CO2):': 'regen_heat_kJ_per_kg',
    'Heat-to-Electricity Efficiency (%):': 'heat_to_elec_pct',
    'Capture System Cooling Duty (t H2O/t CO2):': 'cooling_duty_tH2O_per_tCO2',
    'CO2 Removed: Value (tonne/yr):': 'co2_removed_t_yr',
    'Flue Gas Fan Use: Value (MW):': 'fan_MW',
    'Sorbent Pump Use: Value (MW):': 'pump_MW',
    'CO2 Compression Use: Value (MW):': 'compression_MW',
    'Auxiliary Power Produced: Value (MW):': 'aux_power_MW',
    'Sorbent Regen. Equiv. Energy: Value (MW):': 'regen_equiv_MW',
    'Makeup Water for Aux. Cooling: Value (tonne/yr):': 'aux_cool_makeup_t_yr',
    'Net Electrical Output: Value (MW):': 'net_MW',
    'Primary Fuel Input: Value (GJ/yr):': 'fuel_GJ_yr',
    'Gross Plant Heat Rate, HHV: Value (kJ/kWh):': 'gross_heat_rate_kJ_per_kWh',
    'Net Plant Efficiency, HHV: Value (%):': 'net_eff_pct',
    'Gross Electrical Output: Value (MWg):': 'gross_MW',
    'Water Consumption (tonne/yr):': 'cons_total_t_yr',
    'FGD (tonne/yr):': 'cons_fgd_t_yr',
    'Wet Tower (tonne/yr):': 'cons_wet_tower_t_yr',
    'CCS (tonne/yr):': 'cons_ccs_t_yr',
    'Plant Inlet (tonne/yr):': 'makeup_plant_inlet_t_yr',
    'FGD Makeup (tonne/yr):': 'makeup_fgd_t_yr',
    'CCS Proc. Makeup (tonne/yr):': 'makeup_ccs_proc_t_yr',
    'CCS Cool. Makeup (tonne/yr):': 'makeup_ccs_cool_t_yr',
    'Water Withdrawal (l/MWh):': 'withdrawal_l_per_MWh',
    'Water Consumption (l/MWh):': 'consumption_l_per_MWh',
}
UNIT_COLS = {'组合序号': 'unit_no', '机组功率MW': 'cap_MW', 'IECM计算使用': 'iecm_MW',
             '发电小时': 'hours', '设计年发电量 MWH': 'gen_MWh', 'province': 'prov_en',
             '所在省/市': 'province', '投产时间': 'year', '蒸汽压力参数': 'steam',
             '(汽)轮机冷却方式': 'cooling', '经度': 'lon', '纬度': 'lat',
             '煤价 $2019/GJ': 'coal_usd_per_GJ', '煤价 $/ton (20.929GJ/t)': 'coal_usd_per_t',
             '标杆电价': 'tariff'}
N_OPERATING = 5442   # unit_no 1-5442 operate; 5443+ are planned (out of scope)
COOL_TO_RUN = {'closed_loop': 'WTC', 'DAC': 'AC', 'IAC': 'AC',
               'once through': 'ONCE', 'seawater cooling': 'ONCE'}


def short(label):
    for k, v in SHORT.items():
        if label.endswith(k):
            return v
    raise KeyError(label)


def parse_sheet(d, n):
    """{short name: values} from one raw scenario sheet; n = number of units."""
    heads = [j for j, v in d.iloc[0].items() if isinstance(v, str)] + [d.shape[1]]
    cols, labels, skipped = {}, {}, []
    for a, b in zip(heads[:-1], heads[1:]):
        label = d.iat[0, a].strip()
        blk = d.iloc[:60, a:b]
        hit = [(i, j) for j in blk.columns for i in blk.index if blk.at[i, j] == 'Values:']
        if not hit:                     # scalar result (e.g. aux power = 0)
            skipped.append(label)
            continue
        i, j = hit[0]
        v = pd.to_numeric(d.iloc[i + 1:i + 1 + n, j + 1], errors='coerce').to_numpy()
        name = short(label)
        if name in cols:                # pasted twice
            if np.allclose(cols[name], v, equal_nan=True):
                skipped.append(label + ' (duplicate)')
                continue
            name += '_2'
        cols[name], labels[name] = v, label
    return pd.DataFrame(cols), labels, skipped


def main():
    raw = pd.read_excel(RAW, sheet_name=None, header=None)
    u = pd.read_excel(RAW, sheet_name='机组实际数据').rename(columns=UNIT_COLS)
    n = len(u)
    assert (u['unit_no'].to_numpy() == np.arange(1, n + 1)).all()
    u['run'] = u['cooling'].map(COOL_TO_RUN)
    u['operating'] = u['unit_no'] <= N_OPERATING

    runs, prow, checks = {}, [], []
    for s, d in raw.items():
        if s == '机组实际数据':
            continue
        t, labels, skipped = parse_sheet(d, n)
        t.insert(0, 'unit_no', u['unit_no'])
        runs[s] = t
        prow += [{'scenario': s, 'column': k, 'IECM label': v} for k, v in labels.items()]
        prow += [{'scenario': s, 'column': '(not kept)', 'IECM label': v} for v in skipped]
        checks.append({'scenario': s, 'parameters': len(labels), 'units': n,
                       'missing values': int(t.drop(columns='unit_no').isna().sum().sum()),
                       'gross/IECM rating (median)': float(np.median(t['gross_MW'] / u['iecm_MW']))})

    # identical scenario sheets = paste error
    keys = list(runs)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            common = [c for c in runs[a] if c in runs[b] and c != 'unit_no']
            if common and all(np.allclose(runs[a][c], runs[b][c]) for c in common):
                checks.append({'scenario': f'{a} = {b}',
                               'note': 'all common parameters identical (paste error?)'})

    matched = {}
    for kind, tag in [('CCS', 'W-CCS'), ('base', 'WO-CCS')]:
        cols = sorted(set().union(*[runs[f'{r}-{tag}'].columns for r in ('AC', 'ONCE', 'WTC')]),
                      key=lambda c: list(SHORT.values()).index(c) if c in SHORT.values() else -1)
        m = pd.DataFrame(index=u.index, columns=cols, dtype=float)
        for r in ('AC', 'ONCE', 'WTC'):
            sel = u['run'] == r
            t = runs[f'{r}-{tag}']
            m.loc[sel, t.columns] = t.loc[sel].to_numpy()
        m['unit_no'] = u['unit_no']
        m.insert(1, 'run', u['run'])
        matched[kind] = m[u['operating']]

    with pd.ExcelWriter(OUT) as xw:
        u.to_excel(xw, sheet_name='units', index=False)
        for s, t in runs.items():
            t.to_excel(xw, sheet_name=s, index=False)
        matched['CCS'].to_excel(xw, sheet_name='matched_CCS', index=False)
        matched['base'].to_excel(xw, sheet_name='matched_base', index=False)
        pd.DataFrame(prow).to_excel(xw, sheet_name='params', index=False)
        pd.DataFrame(checks).to_excel(xw, sheet_name='checks', index=False)
    print('wrote', OUT)
    print(pd.DataFrame(checks).to_string(index=False))
    print(u.loc[u['operating'], 'run'].value_counts().to_string())


if __name__ == '__main__':
    main()
