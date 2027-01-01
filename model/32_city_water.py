# -*- coding: utf-8 -*-
"""Step 32 -- prefecture-level freshwater budget (consumption basis).

Source table: research_2/电厂可用水资源量-新版.xlsx, sheet 剩余可用水资源量计算,
columns Q-W (compiled by the authors from provincial Water Resources Bulletins):

    R        ten-year mean total water resource (local runoff + groundwater)
    use      ten-year mean total withdrawal
    cons     ten-year mean consumption, EXCLUDING thermal-power cooling
    snwd_mr  South-to-North Water Diversion, Middle Route (15 cities)

Not in the source table and added here as external inflow T (10^8 m3/yr):

    Yellow River mainstem   2024/25 annual allocation (年度计划分配指标) of the
                            Yellow River Conservancy Commission, consumption
                            basis, per province: Qinghai 3.60, Gansu 14.42,
                            Ningxia 38.99, Inner Mongolia 57.77, Shanxi 22.97,
                            Shaanxi 5.24, Henan 35.67, Shandong 67.65, Hebei 6.89.
                            Split among the prefectures that draw on the
                            mainstem (YR_CITIES) in proportion to their
                            non-cooling consumption.
    SNWD East Route         Shandong only: 71.41 x 10^8 m3 delivered from Nov
                            2013 to Nov 2024 (Science and Technology Daily,
                            2024-11-14), i.e. 6.5 x 10^8 m3/yr, split among the
                            receiving prefectures (ER_CITIES) by consumption.

    Water-use control   11 prefectures whose compiled budget (R + Yellow River +
    targets             SNWD) is smaller than their non-cooling consumption draw on
                        river inflows or transfers not counted above (Manas,
                        Taolai, Irtysh-Karamay, Xida, Nen, Liao, Jing-Wei and
                        Aksu rivers, the Jiangsu north-bound Yangtze transfer);
                        for them the uncounted inflow is the 2025 total
                        water-use control target (用水总量控制指标) minus
                        R + T, so available water equals the target
                        (analysis/water_supplement/
                        prefecture_water_use_control_targets.csv, with sources).
                        The same applies to the 9 lower-Yangtze prefectures from
                        Ma'anshan to Shanghai (rule 'through_flow'), which draw
                        on the river's through-flow: available water is the
                        larger of R + T and their control target.

Share of available freshwater left unconsumed (for ecosystems):

    e = 1 - (cons + C_coal) / (R + T)

Corrections of the source table (Daqing: ten-year mean withdrawal 21.78 instead
of 62.77, consumption scaled by the same factor) are read from
analysis/water_supplement/prefecture_water_budget_corrections.csv.

Duplicate rows of the source (identical values) are dropped.  Total withdrawal
missing from the source for 35 prefectures of Hainan, Yunnan and Qinghai is filled
from the 2021 provincial bulletins (2021公报总用水量_补缺城市.xlsx; short names
matched to the source by prefix); `use_src` records where `use` comes from.
Output: outputs/r2_city_water.xlsx
"""
import os
import numpy as np
import pandas as pd

import _r2_config as C

SRC = os.path.join(C.R2, '电厂可用水资源量-新版.xlsx')
USE_2021 = os.path.join(C.R2, '2021公报总用水量_补缺城市.xlsx')
QUOTA = os.path.join(C.R2, 'analysis', 'water_supplement', 'prefecture_water_use_control_targets.csv')
CORR = os.path.join(C.R2, 'analysis', 'water_supplement', 'prefecture_water_budget_corrections.csv')
OUT = os.path.join(C.OUTDIR, 'r2_city_water.xlsx')

YR_ALLOC = {'青海': 3.60, '甘肃': 14.42, '宁夏': 38.99, '内蒙古': 57.77, '山西': 22.97,
            '陕西': 5.24, '河南': 35.67, '山东': 67.65, '河北': 6.89}
YR_CITIES = {
    '青海': ['西宁'],
    '甘肃': ['兰州', '白银'],
    '宁夏': ['中卫', '吴忠', '银川', '石嘴山'],
    '内蒙古': ['阿拉善盟', '乌海', '巴彦淖尔', '鄂尔多斯', '包头', '呼和浩特'],
    '山西': ['太原', '朔州', '大同', '忻州', '吕梁', '临汾', '运城'],   # incl. Wanjiazhai diversion
    '陕西': ['榆林', '延安', '渭南'],
    '河南': ['三门峡', '洛阳', '济源', '焦作', '郑州', '新乡', '开封', '濮阳', '安阳', '鹤壁'],
    '山东': ['菏泽', '济宁', '泰安', '聊城', '济南', '德州', '淄博', '滨州', '东营', '青岛',
             '潍坊'],
    '河北': ['沧州', '衡水', '邢台', '邯郸'],
}
ER_TOTAL = 71.41 / 11
ER_CITIES = ['枣庄', '济宁', '泰安', '聊城', '德州', '济南', '滨州', '淄博', '东营', '潍坊',
             '青岛', '烟台', '威海']


def split(total, cities, cons):
    w = cons.reindex(cities)
    assert w.notna().all(), w[w.isna()]
    return total * w / w.sum()


def load():
    if C.INPUT_XLSX:
        c = C.read_input('city_water_budget')
    else:
        d = pd.read_excel(SRC, sheet_name='剩余可用水资源量计算', header=None)
        c = d.iloc[1:, 16:23].copy()
        c.columns = ['city', 'R', 'use', 'cons', 'snwd_mr', 'avail_src', 'remain_src']
    c = c.dropna(subset=['city'])
    for k in c.columns[1:]:
        c[k] = pd.to_numeric(c[k], errors='coerce')
    c = c.drop_duplicates('city').set_index('city')
    c['use_src'] = np.where(c['use'].notna(), 'ten-year mean', '')
    # corrections of the source table (with notes and sources in CORR)
    cr = (C.read_input('city_water_correction') if C.INPUT_XLSX else pd.read_csv(CORR))
    for name, fld, v in zip(cr['prefecture'], cr['field'], cr['new_value']):
        c.at[name, fld] = float(v)
        if fld == 'use':
            c.at[name, 'use_src'] = 'corrected (see corrections table)'
    sup = (C.read_input('city_withdrawal_2021') if C.INPUT_XLSX else pd.read_excel(USE_2021)).dropna(subset=['用水总量'])
    for name, v in zip(sup['城市'], sup['用水总量']):
        hit = [k for k in c.index if k == name] or [k for k in c.index if k.startswith(name)]
        if len(hit) == 1 and pd.isna(c.at[hit[0], 'use']):
            c.at[hit[0], 'use'] = float(v)
            c.at[hit[0], 'use_src'] = '2021 bulletin'
    c['snwd_mr'] = c['snwd_mr'].fillna(0.0)
    c['yellow'] = 0.0
    for prov, cities in YR_CITIES.items():
        c.loc[cities, 'yellow'] += split(YR_ALLOC[prov], cities, c['cons'])
    c['snwd_er'] = 0.0
    c.loc[ER_CITIES, 'snwd_er'] += split(ER_TOTAL, ER_CITIES, c['cons'])
    c['T'] = c['snwd_mr'] + c['yellow'] + c['snwd_er']
    # uncounted inflows: water-use control target where the budget cannot cover consumption
    qt = (C.read_input('city_water_control_target') if C.INPUT_XLSX else pd.read_csv(QUOTA))
    qt = qt.set_index('prefecture')['control_target_1e8m3'].astype(float)
    rule = (C.read_input('city_water_control_target') if C.INPUT_XLSX else pd.read_csv(QUOTA)).set_index(
        'prefecture')['rule']
    short = c.index[c['cons'] > c['R'] + c['T']]
    through = rule.index[rule == 'through_flow']          # lower Yangtze: river through-flow not attributed
    c['quota_in'] = 0.0
    hit = short.union(through).intersection(qt.index)
    c.loc[hit, 'quota_in'] = (qt[hit] - c.loc[hit, 'R'] - c.loc[hit, 'T']).clip(lower=0.0)
    c['T'] = c['T'] + c['quota_in']
    c['e_nocoal'] = 1 - c['cons'] / (c['R'] + c['T'])
    return c


def main():
    c = load()
    with pd.ExcelWriter(OUT) as xw:
        c.reset_index().to_excel(xw, sheet_name='city', index=False)
        pd.DataFrame({'item': ['source', 'yellow_river', 'snwd_east', 'quota_in', 'e'],
                      'value': [SRC, 'YRCC 2024/25 annual mainstem allocation, split by consumption',
                                'Shandong 71.41e8 m3 over 11 yr, split by consumption',
                                '2025 water-use control target minus R+T, where cons > R+T (' + QUOTA + ')',
                                '1 - (cons + C_coal) / (R + T)']}).to_excel(
            xw, sheet_name='readme', index=False)
    print('cities', len(c), '| T total %.1f (MR %.1f, Yellow %.1f, ER %.1f) 1e8 m3' % (
        c['T'].sum(), c['snwd_mr'].sum(), c['yellow'].sum(), c['snwd_er'].sum()))
    print('control-target inflow %.1f 1e8 m3 in' % c['quota_in'].sum(), c.index[c['quota_in'] > 0].tolist())
    print('cities with e_nocoal < 0 :', (c['e_nocoal'] < 0).sum(),
          c.index[c['e_nocoal'] < 0].tolist())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
