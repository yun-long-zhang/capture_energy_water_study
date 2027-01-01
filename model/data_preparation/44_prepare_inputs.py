# -*- coding: utf-8 -*-
"""Step 44 -- prepare the input workbook of the public release.

Extracts from the original working files the tables that the analysis reads,
gives every column an English name and writes them, with a description of
every column, to one workbook:

    inputs/R2_input_data.xlsx  (path from the argument, default: the release folder)

        readme     one row per sheet: content, rows, source, scripts that read it
        columns    one row per column: sheet, column, original header, description, unit
        units, plants, plant_storage, plant_water_thiessen, coastal_prefectures,
        city_water_budget, city_withdrawal_2021, price_coal_benchmark,
        price_gas_citygate, price_renewable_mechanism, unit_inventory,
        coal_samples, hswud_province

The analysis scripts read this workbook when _r2_config.INPUT_XLSX is set (as
in the release); C.read_input(sheet) restores the original headers, which the
code uses as keys, so the results are the same as from the original files.
Spatial inputs (storage rasters, boundaries) stay as GIS files.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import _r2_config as C

R2, MODEL = C.R2, C.MODEL

# sheet -> (source file, reader kwargs, [(original header, english name, description, unit)], readme)
UNITS = [
    ('机组编号', 'unit_id', 'Unit number', ''),
    ('电厂编号', 'plant_id', 'Plant number (links to sheet plants)', ''),
    ('机组功率MW', 'capacity_MW', 'Installed capacity of the unit', 'MW'),
    ('IECM计算使用功率', 'iecm_capacity_MW', 'Capacity at which IECM simulated the unit (IECM minimum size)', 'MW'),
    ('发电小时 H', 'hours', 'Annual generation hours', 'h'),
    ('发电量 MWH', 'generation_MWh', 'Annual generation', 'MWh'),
    ('冷却方式', 'cooling', 'Cooling technology of the plant', ''),
    ('机组所在地级市', 'prefecture', 'Prefecture-level city', ''),
    ('province', 'province_en', 'Province (English)', ''),
    ('煤电系统单位取水量 (l/MWh)', 'withdrawal_base_l_MWh', 'Withdrawal intensity without capture (IECM)', 'L MWh-1'),
    ('煤电 ccs 系统单位取水量 (l/MWh)', 'withdrawal_ccs_l_MWh', 'Withdrawal intensity with capture (IECM)', 'L MWh-1'),
    ('煤电系统单位取水量-除去海水', 'withdrawal_base_fresh_l_MWh', 'Freshwater withdrawal intensity without capture', 'L MWh-1'),
    ('煤电 ccus 系统单位取水量 除去海水', 'withdrawal_ccs_fresh_l_MWh', 'Freshwater withdrawal intensity with capture', 'L MWh-1'),
    ('煤电系统年取水总量 立方米-除去海水', 'withdrawal_base_fresh_m3', 'Annual freshwater withdrawal without capture', 'm3 yr-1'),
    ('煤电 ccus 系统年取水总量 除去海水', 'withdrawal_ccs_fresh_m3', 'Annual freshwater withdrawal with capture', 'm3 yr-1'),
    ('煤电系统单位耗水量 (l/MWh)', 'consumption_base_l_MWh', 'Consumption intensity without capture (IECM)', 'L MWh-1'),
    ('煤电 ccs 系统单位耗水量 (l/MWh)', 'consumption_ccs_l_MWh', 'Consumption intensity with capture (IECM)', 'L MWh-1'),
    ('煤电系统年耗水总量 立方米', 'consumption_base_m3', 'Annual consumption without capture', 'm3 yr-1'),
    ('煤电 ccs 系统年耗水总量  立方米', 'consumption_ccs_m3', 'Annual consumption with capture', 'm3 yr-1'),
    ('投产时间', 'commissioning_year', 'Year of commissioning', ''),
    ('蒸汽压力参数', 'steam_parameter', 'Steam parameter class (subcritical to ultra-supercritical)', ''),
    ('(汽)轮机冷却方式', 'turbine_cooling', 'Turbine cooling as reported', ''),
    ('煤价 $/ton (20.929GJ/t)', 'coal_price_usd_t', 'Coal price (standard coal of 20.929 GJ t-1)', 'USD t-1'),
    ('原煤电系统-Net Electrical Output: Value (MW)', 'net_output_base_MW', 'IECM net output without capture', 'MW'),
    ('原煤电系统-Annual Power Generation: Value (BkWh/yr)', 'generation_base_BkWh', 'IECM annual generation without capture', 'BkWh yr-1'),
    ('原煤电系统-Total: Capital Required (M$)', 'capital_base_MUSD', 'IECM total capital required without capture', 'M USD'),
    ('原煤电系统-发电效率', 'efficiency_base_pct', 'IECM net efficiency without capture', '%'),
    ('原煤电系统-Fixed O&M (M$/yr)', 'fixed_om_base_MUSD', 'IECM fixed O&M without capture', 'M USD yr-1'),
    ('原煤电系统- Variable O&M (M$/yr)', 'variable_om_base_MUSD', 'IECM variable O&M without capture', 'M USD yr-1'),
    ('原煤电系统-燃料成本(M$/yr)', 'fuel_cost_base_MUSD', 'IECM fuel cost without capture', 'M USD yr-1'),
    ('原煤电系统-燃料消耗  吨', 'fuel_base_t', 'IECM coal use without capture', 't yr-1'),
    ('GJ/t 煤炭热值', 'coal_heating_value_GJ_t', 'Heating value of the coal', 'GJ t-1'),
    ('煤电 ccs系统-Net Electrical Output: Value (MW)', 'net_output_ccs_MW', 'IECM net output with capture', 'MW'),
    ('煤电 ccs系统-Annual Power Generation: Value (BkWh/yr)', 'generation_ccs_BkWh', 'IECM annual generation with capture', 'BkWh yr-1'),
    ('煤电 ccs系统-Total: Capital Required (M$)', 'capital_ccs_MUSD', 'IECM total capital required with capture', 'M USD'),
    ('煤电 ccs系统-发电效率', 'efficiency_ccs_pct', 'IECM net efficiency with capture', '%'),
    ('煤电 ccs系统-ixed O&M (M$/yr)', 'fixed_om_ccs_MUSD', 'IECM fixed O&M with capture', 'M USD yr-1'),
    ('煤电 ccs系统- Variable O&M (M$/yr)', 'variable_om_ccs_MUSD', 'IECM variable O&M with capture', 'M USD yr-1'),
    ('煤电 ccs系统-燃料成本(M$/yr)', 'fuel_cost_ccs_MUSD', 'IECM fuel cost with capture', 'M USD yr-1'),
    ('煤电 ccs系统-燃料消耗  吨', 'fuel_ccs_t', 'IECM coal use with capture', 't yr-1'),
    ('q_regen_GJ_per_t', 'regeneration_heat_GJ_t', 'Solvent regeneration heat per tonne captured (IECM)', 'GJ t-1'),
    ('heat_to_elec', 'heat_to_electricity', 'Electricity lost per unit of extracted steam heat (IECM)', '-'),
    ('co2_removed_t_yr', 'co2_captured_t', 'CO2 captured by the simulated unit (IECM)', 't yr-1'),
    ('fan_MW', 'fan_MW', 'Flue-gas fan power of the capture unit (IECM)', 'MW'),
    ('pump_MW', 'pump_MW', 'Solvent pump power (IECM)', 'MW'),
    ('compression_MW', 'compression_MW', 'CO2 compression power (IECM)', 'MW'),
    ('regen_equiv_MW', 'regeneration_equivalent_MW', 'Electricity equivalent of the regeneration steam (IECM)', 'MW'),
    ('gross0_MW', 'gross_output_base_MW', 'IECM gross electrical output without capture (rated size)', 'MW'),
    ('gross1_MW', 'gross_output_ccs_MW', 'IECM gross electrical output with capture (rated size)', 'MW'),
    ('cooling_duty_tH2O_per_tCO2', 'cooling_duty_t_water_per_t_co2', 'Cooling-water duty of the capture unit (IECM)', 't t-1'),
]
PLANTS = [
    ('序号', 'row', 'Row number', ''), ('电厂编号', 'plant_id', 'Plant number', ''),
    ('所在省', 'province', 'Province (Chinese name)', ''), ('所在城市', 'prefecture', 'Prefecture-level city', ''),
    ('provinces', 'province_en', 'Province (English)', ''), ('经度', 'lon', 'Longitude', 'degree'),
    ('纬度', 'lat', 'Latitude', 'degree'), ('发电小时', 'hours', 'Capacity-weighted generation hours', 'h'),
    ('电厂实际装机总功率MW', 'capacity_MW', 'Installed capacity', 'MW'),
    ('碳排放因子t/GJ', 'emission_factor_t_GJ', 'CO2 emission factor of the coal', 't GJ-1'),
    ('煤电系统热耗-GJ/MWH', 'heat_rate_GJ_MWh', 'Heat rate', 'GJ MWh-1'),
    ('煤炭价格-$/GJ', 'coal_price_usd_GJ', 'Coal price', 'USD GJ-1'),
    ('煤电系统所需能量GJ', 'fuel_energy_GJ', 'Annual fuel energy', 'GJ yr-1'),
    ('年碳排放Mt', 'co2_Mt', 'Annual CO2 emissions', 'Mt yr-1'),
    ('单位碳捕集成本$/t', 'capture_cost_usd_t', 'IECM capture cost per tonne captured', 'USD t-1'),
    ('能源惩罚-比例', 'energy_penalty', 'IECM energy penalty of capture', 'fraction'),
    ('功率等级划分', 'size_class_MW', 'Unit-size class', 'MW'), ('所属大区域', 'region', 'Grid region', ''),
]


def _storage_cols():
    out = [('pid', 'plant_id', 'Plant number', ''), ('所在省', 'province', 'Province', ''),
           ('所在城市', 'prefecture', 'Prefecture-level city', ''),
           ('emissions_Mt', 'emissions_Mt', 'Annual CO2 emissions', 'Mt yr-1')]
    pools = {'land': 'onshore', 'ocean': 'offshore', 'total': 'onshore and offshore'}
    for r in (100, 250, 500):
        for p, pn in pools.items():
            out.append((f'sto_{r}_{p}', f'storage_{r}km_{p}', f'Storage capacity within {r} km ({pn}), nationwide '
                        'Thiessen partition', 'Mt'))
    for r in (100, 250, 500):
        for p, pn in pools.items():
            out.append((f'inj_{r}_{p}', f'injection_{r}km_{p}', f'Annual injection capacity within {r} km ({pn})',
                        'Mt yr-1'))
    for r in (100, 250, 500):
        for p, pn in pools.items():
            out.append((f'SER_store_{r}_{p}', f'ratio_storage_{r}km_{p}', f'Storage capacity within {r} km ({pn}) '
                        'over 20 years of emissions', '-'))
            out.append((f'SER_inj_{r}_{p}', f'ratio_injection_{r}km_{p}', f'Injection capacity within {r} km ({pn}) '
                        'over annual emissions', '-'))
    return out


WATER = [
    ('pid', 'plant_id', 'Plant number', ''),
    ('R_m3', 'renewable_water_m3', 'Renewable water of the plant’s Thiessen cell within its prefecture', 'm3 yr-1'),
    ('U_m3', 'competing_withdrawal_m3', 'Competing withdrawal in the same cell', 'm3 yr-1'),
    ('R_亿m3', 'renewable_water_1e8m3', 'Renewable water of the cell', '1e8 m3 yr-1'),
    ('U_竞争_亿m3', 'competing_withdrawal_1e8m3', 'Competing withdrawal of the cell', '1e8 m3 yr-1'),
    ('coal_avail_EFR20_亿m3', 'available_reserve20_1e8m3', 'Water available to coal power with a 20% reserve', '1e8 m3 yr-1'),
    ('coal_avail_EFR37_亿m3', 'available_reserve37_1e8m3', 'Water available to coal power with a 37% reserve', '1e8 m3 yr-1'),
    ('coal_avail_EFR50_亿m3', 'available_reserve50_1e8m3', 'Water available to coal power with a 50% reserve', '1e8 m3 yr-1'),
    ('coal_avail_EFR80_亿m3', 'available_reserve80_1e8m3', 'Water available to coal power with an 80% reserve', '1e8 m3 yr-1'),
    ('所在省', 'province', 'Province', ''), ('所在城市', 'prefecture', 'Prefecture-level city', ''),
    ('经度', 'lon', 'Longitude', 'degree'), ('纬度', 'lat', 'Latitude', 'degree'),
    ('R_old_亿m3', 'renewable_water_prefecture_1e8m3', 'Renewable water of the whole prefecture', '1e8 m3 yr-1'),
    ('shp_city', 'prefecture_map_name', 'Prefecture name in the boundary file', ''),
]
CITY = [
    ('city', 'city', 'Prefecture-level city', ''),
    ('R', 'R', 'Ten-year mean total water resources (local renewable water)', '1e8 m3 yr-1'),
    ('use', 'use', 'Ten-year mean total withdrawal of all users (blank where not compiled)', '1e8 m3 yr-1'),
    ('cons', 'cons', 'Ten-year mean consumption excluding thermal-power cooling', '1e8 m3 yr-1'),
    ('snwd_mr', 'snwd_mr', 'Inflow from the Middle Route of the South-to-North Water Diversion', '1e8 m3 yr-1'),
    ('avail_src', 'avail_src', 'Available water as computed in the source table (not used)', '1e8 m3 yr-1'),
    ('remain_src', 'remain_src', 'Remaining water as computed in the source table (not used)', '1e8 m3 yr-1'),
]
W2021 = [
    ('城市', 'city', 'Prefecture-level city (short name)', ''), ('省份', 'province', 'Province', ''),
    ('公报名称', 'bulletin', 'Bulletin', ''), ('农业', 'agriculture', 'Agricultural withdrawal', '1e8 m3 yr-1'),
    ('工业', 'industry', 'Industrial withdrawal', '1e8 m3 yr-1'), ('生活', 'domestic', 'Domestic withdrawal', '1e8 m3 yr-1'),
    ('生态环境', 'environment', 'Environmental withdrawal', '1e8 m3 yr-1'),
    ('用水总量', 'total_withdrawal', 'Total withdrawal, 2021', '1e8 m3 yr-1'), ('来源', 'source', 'Source', ''),
    ('备注', 'note', 'Note', ''),
]
INVENTORY = [
    ('新序号索引677电厂和5442电厂', 'unit_index', 'Unit index', ''),
    ('机组功率MW', 'capacity_MW', 'Unit capacity', 'MW'), ('投产时间', 'commissioning_year', 'Year of commissioning', ''),
    ('蒸汽压力参数', 'steam_parameter', 'Steam parameter class', ''),
    ('(汽)轮机冷却方式', 'cooling', 'Cooling technology', ''), ('经度', 'lon', 'Longitude', 'degree'),
    ('纬度', 'lat', 'Latitude', 'degree'), ('Unnamed: 7', 'age_class_code', 'Age class code', ''),
    ('Unnamed: 8', 'size_class_MW', 'Size class', 'MW'), ('Unnamed: 9', 'age_years', 'Age', 'yr'),
]


def same(cols, unit_map=None, desc=None):
    return [(c, c, (desc or {}).get(c, c.replace('_', ' ')), (unit_map or {}).get(c, '')) for c in cols]


def city_budget():
    d = pd.read_excel(os.path.join(R2, '电厂可用水资源量-新版.xlsx'), sheet_name='剩余可用水资源量计算', header=None)
    c = d.iloc[1:, 16:23].copy()
    c.columns = ['city', 'R', 'use', 'cons', 'snwd_mr', 'avail_src', 'remain_src']
    c = c.dropna(subset=['city'])
    for k in c.columns[1:]:
        c[k] = pd.to_numeric(c[k], errors='coerce')
    return c.drop_duplicates('city').reset_index(drop=True)


# Unit attributes from the plant inventory not included in the release (available from the original unit-level sources): cooling technology and
# steam parameter class (and the reported turbine cooling). They are left out of the release.
RESTRICTED = {'冷却方式', '(汽)轮机冷却方式', '蒸汽压力参数'}


def build(out):
    sheets, cols, readme = {}, [], []

    def add(name, df, spec, content, source, used_by):
        keep = [s for s in spec if s[0] in df.columns and s[0] not in RESTRICTED]
        df = df[[s[0] for s in keep]].rename(columns={s[0]: s[1] for s in keep})
        sheets[name] = df
        for o, e, dsc, u in keep:
            cols.append(dict(sheet=name, column=e, original_header=o, description=dsc, unit=u))
        readme.append(dict(sheet=name, content=content, rows=len(df), source=source, read_by=used_by))

    ax = os.path.join(R2, 'analysis', 'analysis data_v14.xlsx')
    add('units', pd.read_excel(ax, sheet_name='机组数据'), UNITS,
        'Operating coal units with their IECM simulation with and without 90% amine capture',
        'Plant inventory (NCEDRS, GCPT, CEC) and IECM v14.0 runs (steps 30-31 of the working pipeline)',
        '_r2_config.load_units, 15_unit_features')
    add('plants', pd.read_excel(ax, sheet_name='电厂数据'), PLANTS, 'Coal power plants (2,171)',
        'Plant inventory (NCEDRS, GCPT, CEC); IECM', '_r2_config.load_plants')
    add('plant_storage', pd.read_excel(os.path.join(R2, 'analysis', 'SER_nationwide', 'SER_nationwide_results.xlsx'),
                                       sheet_name='plant_level'), _storage_cols(),
        'Storage and injection capacity around each plant (nationwide Thiessen partition)',
        'Fan et al., Sci. Data 12 (2025); matching of the R1 pipeline', '_r2_config.load_ser')
    add('plant_water_thiessen', pd.read_excel(C.WATER_XLSX, sheet_name='plant_water'), WATER,
        'Water resources of each plant’s Thiessen cell (used for the plant dataset; the prefecture budget is in '
        'city_water_budget)', 'Provincial Water Resources Bulletins; HSWUD', '_r2_config.load_water')
    coast = pd.DataFrame({'prefecture': sorted(json.load(open(C.COASTAL_JSON, encoding='utf-8')))})
    add('coastal_prefectures', coast, [('prefecture', 'prefecture', 'Coastal prefecture', '')],
        'Coastal prefectures (offshore storage and seawater cooling)', 'Administrative boundaries',
        '_r2_config.load_coastal')
    add('city_water_budget', city_budget(), CITY,
        'Prefecture water budgets: ten-year means of the provincial Water Resources Bulletins and the SNWD Middle '
        'Route inflow (columns Q-W of the compiled table)', 'Provincial Water Resources Bulletins', '32_city_water')
    w21 = pd.read_excel(os.path.join(R2, '2021公报总用水量_补缺城市.xlsx'))
    add('city_withdrawal_2021', w21, W2021, 'Total withdrawal 2021 of prefectures missing from the ten-year compilation',
        'Provincial Water Resources Bulletins 2021 (Hainan, Yunnan, Qinghai)', '32_city_water')
    ws = os.path.join(R2, 'analysis', 'water_supplement')
    qt = pd.read_csv(os.path.join(ws, 'prefecture_water_use_control_targets.csv'))
    add('city_water_control_target', qt, same(list(qt.columns), {'control_target_1e8m3': '1e8 m3 yr-1'}),
        '2025 total water-use control targets of the prefectures whose compiled budget is smaller than their '
        'consumption (rule shortfall; uncounted river inflows and transfers) and of the 9 lower-Yangtze prefectures '
        'that draw on the river through-flow (rule through_flow); one source per row',
        'Provincial and municipal planning documents (see columns source and url)', '32_city_water')
    cr = pd.read_csv(os.path.join(ws, 'prefecture_water_budget_corrections.csv'))
    add('city_water_correction', cr, same(list(cr.columns), {'old_value': '1e8 m3 yr-1', 'new_value': '1e8 m3 yr-1'}),
        'Corrections of the compiled prefecture water budget (Daqing withdrawal and consumption)',
        'Author check against provincial and municipal water resources bulletins (see columns note and source)',
        '32_city_water')
    tx = pd.read_csv(os.path.join(ws, 'provincial_water_resource_tax.csv'))
    add('price_water_resource_tax', tx, same(list(tx.columns)),
        'Water resource tax rates for industry in Inner Mongolia, Shanxi, Shaanxi and Ningxia (text only, not read '
        'by the code); one source per row', 'Provincial tax documents (see columns document and url)', '(text)')
    pdir = os.path.join(R2, 'analysis', 'prices')
    for name, f, content, src in [
            ('price_coal_benchmark', 'coal_benchmark_tariff.csv', 'Provincial coal benchmark tariff',
             'Provincial Development and Reform Commissions'),
            ('price_gas_citygate', 'gas_citygate_2019.csv', 'Non-residential city-gate gas price',
             'NDRC (2019); PipeChina'),
            ('price_renewable_mechanism', 'renewable_mechanism_price_2025_2026.csv',
             'Wind and solar mechanism prices 2025-2026', 'Provincial Development and Reform Commissions')]:
        d = pd.read_csv(os.path.join(pdir, f))
        units = {'price_cny_per_kwh': 'CNY kWh-1', 'price_cny_per_m3': 'CNY m-3'}
        units.update({c: 'CNY kWh-1' for c in d.columns if c.startswith(('pv_', 'wind_'))})
        add(name, d, same(list(d.columns), units), content, src, '16_penalty_loop')
    inv = pd.read_excel(os.path.join(R2, '中国电厂分布.xlsx'), sheet_name='Sheet1')
    inv = inv[inv['Unnamed: 9'] > 0]          # operating units only (age 0 = planned unit)
    inv = inv.drop(columns=['经度', '纬度'])   # unit locations not released together with unit records
    add('unit_inventory', inv, INVENTORY, 'Operating coal units by age and size (Supplementary Fig. 7)',
        'Plant inventory (NCEDRS, GCPT)', '28_si_plants_coal')
    coal = pd.read_excel(os.path.join(R2, '中国各地煤炭的各组分比例.xls'))
    coal = coal.drop(columns=[c for c in coal.columns if str(c).startswith('Unnamed')])
    add('coal_samples', coal, same(list(coal.columns)), 'Proximate and ultimate analysis of 327 coal samples',
        'Coal-quality compilation (see Supplementary Note 3)', '28_si_plants_coal')
    h = pd.read_csv(os.path.join(MODEL, 'HSWUD_competitive_1980_2020_province.csv'))
    add('hswud_province', h, same(list(h.columns), {c: '1e8 m3 yr-1' for c in h.columns if c.endswith('1e8m3')}),
        'Sectoral withdrawal by province, 1980-2020 mean', 'HSWUD', '26_si_sectoral_withdrawal')

    # English values: every Chinese cell is replaced by its English name (_zh_en.py), URLs are
    # percent-encoded; the original values are kept in sheet value_names, which
    # _r2_config.read_input uses to restore them
    import re
    from urllib.parse import quote
    from _zh_en import ZH_EN
    zh = re.compile(r'[\u4e00-\u9fff]')
    names = []
    for k, v in sheets.items():
        v = v.copy()
        for c in v.columns:
            orig = v[c].dropna()
            orig = orig[orig.map(lambda x: isinstance(x, str) and bool(zh.search(x)))].unique()
            if not len(orig):
                continue
            tr = {o: (quote(o, safe=":/?=&%#-_.~") if o.startswith('http') else ZH_EN[o]) for o in orig}
            en = list(tr.values())
            assert len(set(en)) == len(en), (k, c, 'English names not unique')
            assert not set(en) & set(v[c].dropna().astype(str)) - set(orig), (k, c, 'clash with existing value')
            v[c] = v[c].map(lambda x: tr.get(x, x))
            names += [dict(sheet=k, column=c, value=tr[o], original=o) for o in orig]
        sheets[k] = v
    readme.append(dict(sheet='value_names', content='Original (Chinese) value of every translated cell, by sheet and '
                       'column; read_input restores them', rows=len(names), source='', read_by='_r2_config.read_input'))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with pd.ExcelWriter(out) as xw:
        pd.DataFrame(readme).to_excel(xw, sheet_name='readme', index=False)
        pd.DataFrame(cols).to_excel(xw, sheet_name='columns', index=False)
        for k, v in sheets.items():
            v.to_excel(xw, sheet_name=k, index=False)
        pd.DataFrame(names).to_excel(xw, sheet_name='value_names', index=False)
    print('wrote', out, '|', ', '.join(f'{k} {v.shape}' for k, v in sheets.items()))


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else
          os.path.join(C.ROOT, 'release_R2_capture_energy_water', 'inputs', 'R2_input_data.xlsx'))
