# -*- coding: utf-8 -*-
"""Step 31 -- write the IECM 14 unit results into the analysis workbook.

The pipeline reads unit-level IECM results from sheet 机组数据 of
analysis/analysis data.xlsx (IECM 12 runs).  This script copies that workbook
to analysis/analysis data_v14.xlsx and overwrites, unit by unit, every column
that comes from IECM with the IECM 14 results tidied by step 30
(IECM数据导出-整理.xlsx, matched_CCS / matched_base: each unit taken from the
run of its real cooling technology; regeneration heat calculated by IECM).

Units are matched by order (机组编号 = 组合序号 1..5442); the script stops if
capacity, IECM rating, hours, cooling or steam class disagree.

Conventions kept from the IECM 12 sheet
    water totals (m3/yr)   intensity (L per net MWh) x design generation
                           (gen_MWh = capacity x hours) / 1000;
                           freshwater columns blank for seawater-cooled units
    generation (BkWh/yr)   net output x hours (IECM rating)
    fuel (t/yr)            primary fuel input (GJ/yr) / coal calorific value
Formula cells are written as values.  Not exported from IECM 14 and therefore kept from IECM 12: capital required,
fixed and variable O&M, fuel cost.

New columns (IECM 14, per unit, IECM rating)
    q_regen_GJ_per_t   regeneration heat requirement
    heat_to_elec       heat-to-electricity efficiency (fraction)
    co2_removed_t_yr   CO2 removed
    fan_MW, pump_MW, compression_MW, regen_equiv_MW
    cooling_duty_tH2O_per_tCO2
    gross0_MW, gross1_MW   gross output without / with capture (equal: IECM holds
                           gross output and burns more coal for the reboiler steam)
"""
import os
import numpy as np
import pandas as pd
import openpyxl

import _r2_config as C

SRC = os.path.join(C.R2, 'analysis', 'analysis data.xlsx')
DST = os.path.join(C.R2, 'analysis', 'analysis data_v14.xlsx')
TIDY = os.path.join(C.R2, 'IECM数据导出-整理.xlsx')
SHEET = '机组数据'


def main():
    u = pd.read_excel(TIDY, 'units')
    u = u[u['operating']].reset_index(drop=True)
    cc = pd.read_excel(TIDY, 'matched_CCS')
    bb = pd.read_excel(TIDY, 'matched_base')
    old = pd.read_excel(SRC, sheet_name=SHEET)
    n = len(old)
    assert n == len(u) == len(cc) == len(bb) == 5442
    num = lambda s: pd.to_numeric(s, errors='coerce')
    # ---- order check ------------------------------------------------------
    assert (num(old['机组编号']).to_numpy() == u['unit_no'].to_numpy()).all()
    assert (cc['unit_no'].to_numpy() == u['unit_no'].to_numpy()).all()
    assert (bb['unit_no'].to_numpy() == u['unit_no'].to_numpy()).all()
    for a, b in [('机组功率MW', 'cap_MW'), ('IECM计算使用功率', 'iecm_MW'), ('发电小时 H', 'hours')]:
        assert np.allclose(num(old[a]), u[b], rtol=1e-6), a
    assert (old['(汽)轮机冷却方式'].astype(str).str.strip().to_numpy()
            == u['cooling'].astype(str).str.strip().to_numpy()).all()
    assert (old['蒸汽压力参数'].astype(str).to_numpy() == u['steam'].astype(str).to_numpy()).all()

    # IECM 14 returns negative wet-tower water for units 5246-5247 (plant 2303,
    # Guangxi, 1,045 MW ultra-supercritical, closed-loop); IECM 12 had given
    # them once-through values.  Their water intensities are replaced by the
    # median of closed-loop units of the same steam class in the same province
    # (pending a rerun of these two units in IECM).
    wcols = ['withdrawal_l_per_MWh', 'consumption_l_per_MWh']
    bad = ((cc[wcols] < 0).any(axis=1) | (bb[wcols] < 0).any(axis=1)).to_numpy()
    for i in np.where(bad)[0]:
        same = ((u['cooling'] == u.at[i, 'cooling']) & (u['steam'] == u.at[i, 'steam'])
                & (u['province'] == u.at[i, 'province']) & ~bad)
        if same.sum() < 3:
            same = (u['cooling'] == u.at[i, 'cooling']) & (u['steam'] == u.at[i, 'steam']) & ~bad
        for t in (cc, bb):
            for c in wcols:
                t.at[i, c] = t.loc[same, c].median()
        print(f"unit {u.at[i, 'unit_no']}: negative IECM water replaced by the median of "
              f"{int(same.sum())} similar units")

    gen = num(old['发电量 MWH']).to_numpy()
    sea = (u['cooling'] == 'seawater cooling').to_numpy()
    cv = num(old['GJ/t 煤炭热值']).to_numpy()
    H = u['hours'].to_numpy()
    fw = lambda x: np.where(sea, np.nan, x)
    new = {
        '煤电系统单位取水量 (l/MWh)': bb['withdrawal_l_per_MWh'],
        '煤电 ccs 系统单位取水量 (l/MWh)': cc['withdrawal_l_per_MWh'],
        '煤电系统单位取水量-除去海水': fw(bb['withdrawal_l_per_MWh']),
        '煤电 ccus 系统单位取水量 除去海水': fw(cc['withdrawal_l_per_MWh']),
        '煤电系统年取水总量 立方米-除去海水': fw(bb['withdrawal_l_per_MWh'] * gen / 1e3),
        '煤电 ccus 系统年取水总量 除去海水': fw(cc['withdrawal_l_per_MWh'] * gen / 1e3),
        '煤电系统单位耗水量 (l/MWh)': bb['consumption_l_per_MWh'],
        '煤电 ccs 系统单位耗水量 (l/MWh)': cc['consumption_l_per_MWh'],
        '煤电系统年耗水总量 立方米': bb['consumption_l_per_MWh'] * gen / 1e3,
        '煤电 ccs 系统年耗水总量  立方米': cc['consumption_l_per_MWh'] * gen / 1e3,
        '原煤电系统-Net Electrical Output: Value (MW)': bb['net_MW'],
        '原煤电系统-Annual Power Generation: Value (BkWh/yr)': bb['net_MW'] * H / 1e6,
        '原煤电系统-发电效率': bb['net_eff_pct'],
        '原煤电系统-燃料消耗  吨': bb['fuel_GJ_yr'] / cv,
        '煤电 ccs系统-Net Electrical Output: Value (MW)': cc['net_MW'],
        '煤电 ccs系统-Annual Power Generation: Value (BkWh/yr)': cc['net_MW'] * H / 1e6,
        '煤电 ccs系统-发电效率': cc['net_eff_pct'],
        '煤电 ccs系统-燃料消耗  吨': cc['fuel_GJ_yr'] / cv,
    }
    extra = {
        'q_regen_GJ_per_t': cc['regen_heat_kJ_per_kg'] / 1e3,
        'heat_to_elec': cc['heat_to_elec_pct'] / 100,
        'co2_removed_t_yr': cc['co2_removed_t_yr'],
        'fan_MW': cc['fan_MW'], 'pump_MW': cc['pump_MW'],
        'compression_MW': cc['compression_MW'], 'regen_equiv_MW': cc['regen_equiv_MW'],
        'cooling_duty_tH2O_per_tCO2': cc['cooling_duty_tH2O_per_tCO2'],
        'gross0_MW': bb['gross_MW'], 'gross1_MW': cc['gross_MW'],
    }

    # cached values, so formula cells become numbers (their inputs change)
    wb = openpyxl.load_workbook(SRC, data_only=True)
    ws = wb[SHEET]
    head = {c.value: c.column for c in ws[1] if c.value is not None}
    for k in new:
        assert k in head, k
    col = max(head.values())
    for k in extra:
        if k not in head:
            col += 1
            ws.cell(1, col, k)
            head[k] = col
    # fuel cost of the CCS run scales with its fuel (formula in the source)
    new['煤电 ccs系统-燃料成本(M$/yr)'] = (num(old['原煤电系统-燃料成本(M$/yr)'])
                                       * new['煤电 ccs系统-燃料消耗  吨']
                                       / new['原煤电系统-燃料消耗  吨'])
    for k, v in {**new, **extra}.items():
        v = np.asarray(v, dtype=float)
        j = head[k]
        for i in range(n):
            ws.cell(i + 2, j, None if np.isnan(v[i]) else float(v[i]))
    wb.save(DST)
    print('wrote', DST)


if __name__ == '__main__':
    main()
