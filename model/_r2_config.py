# -*- coding: utf-8 -*-
"""Shared configuration and helpers for Research 2 (CCS water-energy-carbon
challenge of China's coal power fleet).

Research 2 asks a *characterisation* question rather than an optimisation one:

    What are the typical features of plants that are rich in CO2 storage
    resource, and what are the typical features of plants that are rich in
    water resource?

The storyline developed with the user (2026-09) is:

  1. Air-cooled units (DAC / IAC) were deployed in the water-scarce north to
     save cooling water -- the "air-cooling paradox".  A large share of them
     nevertheless sit on very good onshore storage.
  2. Carbon capture is water-intensive, so those same plants inherit a large
     *additional* water burden precisely where water is scarce.
  3. Coastal plants are water-rich but have essentially no onshore storage and
     must depend on offshore (saline aquifer) storage.
  4. Beyond water/carbon, other plant attributes co-vary with the two resource
     endowments: efficiency, coal price, energy penalty and -- critically --
     the *net* CO2 avoided per MWh after accounting for the extra energy
     (and therefore extra emissions) that capture itself requires.

All paths are resolved relative to this file so scripts behave identically no
matter which directory they are launched from.
"""
import os
import numpy as np
import pandas as pd

# ---------------------------------------------------------------- paths ----
HERE = os.path.dirname(os.path.abspath(__file__))
REL = os.path.dirname(HERE)                      # release root
R2 = os.path.join(REL, 'inputs')
ROOT = REL
MODEL = os.path.join(REL, 'inputs', 'spatial')

# Unit-level IECM results: IECM 14 runs, regeneration heat calculated by IECM
# (step 31 writes them into a copy of the IECM 12 workbook, same layout).
ANALYSIS_XLSX = os.path.join(R2, 'analysis', 'analysis data_v14.xlsx')
SER_XLSX = os.path.join(R2, 'analysis', 'SER_nationwide',
                        'SER_nationwide_results.xlsx')
WATER_XLSX = os.path.join(MODEL, 'water_thiessen_cityclip.xlsx')
COASTAL_JSON = os.path.join(MODEL, '_coastal_cities.json')

STO_DIR = os.path.join(MODEL, '中国地级市地图', 'carbon storage potential dataset')
# 1 km biomass residue rasters (Huang et al. 2026, Sci. Data; figshare 30993439)
BIO_DIR = os.path.join(ROOT, '生物质数据', '30993439')
LAND_SHP = os.path.join(MODEL, '中国标准地图', '省级行政区.shp')

OUTDIR = os.path.join(REL, 'results')
FIGDIR = os.path.join(OUTDIR, 'figures')
# Figures that are no longer used in the paper (v1/v2 SI figures) are still
# drawn by steps 5-7, 10, 14 and 15 alongside their tables, but go to a
# temporary folder outside the project so outputs/figures holds only the
# figures in the manuscript and SI.
import tempfile as _tf
DRAFT_FIGDIR = os.path.join(_tf.gettempdir(), 'r2_unused_figures')
os.makedirs(DRAFT_FIGDIR, exist_ok=True)
for _d in (OUTDIR, FIGDIR):
    os.makedirs(_d, exist_ok=True)

# ------------------------------------------------- price basis: 2025 USD --
# Every cost is brought to 2025 in its own currency with that country's
# consumer price index and then converted at the 2025 average exchange rate.
#   CNY  NBS CPI, annual change (%), 2018-2025; 2024 0.2 and 2025 0.0 from the
#        NBS statistical communiqués 2024 and 2025
#   USD  BLS CPI-U, annual average (1982-84=100); 2025 = mean of the 11
#        published months (October 2025 not published)
#   EUR  euro-area HICP, annual change (%), Eurostat
#   rates 2025: 7.1429 CNY/USD (NBS communiqué 2025), 1.1300 USD/EUR (ECB)
CNY_PER_USD = 7.1429
USD_PER_EUR = 1.1300
_CN_CPI = {2018: 2.1, 2019: 2.9, 2020: 2.5, 2021: 0.9, 2022: 2.0, 2023: 0.2,
           2024: 0.2, 2025: 0.0}
_US_CPI = {2007: 207.342, 2021: 270.970, 2023: 304.702, 2024: 313.689,
           2025: 321.943}
_EA_HICP = {2021: 2.6, 2022: 8.4, 2023: 5.4, 2024: 2.4, 2025: 2.1}


def _chain(rates, year):
    f = 1.0
    for y, r in rates.items():
        if y > year:
            f *= 1 + r / 100
    return f


def cny2025(year):
    """Factor from CNY of `year` to CNY of 2025."""
    return _chain(_CN_CPI, year)


def usd2025(year):
    """Factor from USD of `year` to USD of 2025."""
    return _US_CPI[2025] / _US_CPI[year]


def eur2025(year):
    """Factor from EUR of `year` to EUR of 2025."""
    return _chain(_EA_HICP, year)


def cny_to_usd(year):
    """CNY of `year` -> USD of 2025."""
    return cny2025(year) / CNY_PER_USD


def eur_to_usd(year):
    """EUR of `year` -> USD of 2025."""
    return eur2025(year) * USD_PER_EUR


# IECM costs (capture cost, coal price, capital) are in 2023 USD.
IECM_USD_YEAR = 2023

PLANT_XLSX = os.path.join(OUTDIR, 'r2_plant_level.xlsx')

# Prepared input workbook (step 44).  None in the working copy: the scripts read
# the original files.  The public release sets it, and every input table is then
# read from that workbook through read_input().
INPUT_XLSX = None


def read_input(sheet):
    """One sheet of INPUT_XLSX with the original headers and values restored (the code uses
    them as keys); English names and descriptions are in its 'columns' sheet, the original
    (Chinese) values of translated cells in its 'value_names' sheet."""
    d = pd.read_excel(INPUT_XLSX, sheet_name=sheet)
    v = pd.read_excel(INPUT_XLSX, sheet_name='value_names')   # English value -> original value
    for col, g in v[v['sheet'] == sheet].groupby('column'):
        back = dict(zip(g['value'], g['original']))
        d[col] = d[col].map(lambda x: back.get(x, x))
    m = pd.read_excel(INPUT_XLSX, sheet_name='columns')
    m = m[m['sheet'] == sheet]
    return d.rename(columns=dict(zip(m['column'], m['original_header'])))

# ------------------------------------------------------------- settings ----
# Baseline assumptions (agreed with the user 2026-09)
STORAGE_YEARS = 20        # CCUS operational lifetime for the storage horizon
EFR = 0.50                # BASELINE environmental flow reserve kept for
                          # ecosystems -> 50% of renewable water is available
EFR_LIST = [0.20, 0.37, 0.50, 0.80]   # sensitivity set
CAPTURE_RATE = 0.90       # amine capture, 90% of CO2 captured

# Storage radii: all three are computed, the main text reports 250 km
STORAGE_RADII = [100, 250, 500]
MAIN_RADIUS = 250
MAIN_POOL = 'total'       # land + ocean

# Thresholds used to define the three constraints.
#
# Water and carbon both use an ABSOLUTE criterion with a physical meaning:
#     WSR > 1   demand meets/exceeds the available supply   (shortfall test)
#     SER < 1   emissions exceed what can be stored         (shortfall test)
#
# Energy has no equivalent stock/supply test, because the energy penalty is a
# *ratio* that every plant pays.  An earlier version used the fleet MEDIAN,
# which is a RELATIVE criterion: it forces exactly 50% of plants above and 50%
# below by construction, so "how many plants have a high penalty" is not a
# finding but an artefact of the rule.  It also split capacity 26/74, not
# 50/50, because large plants have systematically lower penalties.
#
# The replacement is the NATIONAL AGGREGATE generation loss, i.e. the burden a
# typical retrofit imposes on the system:
#
#     ENERGY_ANCHOR = sum(electricity sacrificed) / sum(baseline generation)
#
# A plant is energy-burdened when it loses a LARGER share of its own output
# than the fleet-average retrofit does.  This is an absolute, externally
# anchored number computed from the data rather than a percentile, so the
# affected share is an outcome, not a design choice.  The median rule is kept
# as a sensitivity in `11_robustness.py`.
# ------------------------------------------------ source-sink matching ----
# The Thiessen SER gives each plant EXCLUSIVE ownership of the storage inside
# its own Voronoi cell, so the radius only trims that cell: inland cells are
# mostly smaller than 250 km, which is why 250 -> 500 km changes almost
# nothing.  It therefore cannot answer "how far do pipelines solve storage".
#
# `13_source_sink.py` uses SHARED ACCESS constrained by ANNUAL INJECTION
# capacity (user decision 2026-10-31: theoretical storage volume is too large
# to bind).  Injection-rate cells are NOT additive -- the dataset defines a
# county's capability as the MAXIMUM over its grid cells, and summing the
# 66,959 cells gives 557 Gt/yr against ~8.5 Gt/yr at county level.  Sinks are
# therefore counties onshore (max DSA + max EOR cell) and 45 km tiles offshore
# (max DSA cell; ~ the median onshore county area of 1,929 km2).  Plants draw
# on any sink within R km, nearest first, depleting it in deployment order.
SHARED_RADII = [100, 250, 500, 800]   # km, straight line
OFFSHORE_TILE_KM = 45
COUNTY_SHP = os.path.join(MODEL, '中国标准地图', '全国县级统计数据.shp')
# Pipeline route / straight-line distance.  1.03-1.16 for US natural-gas
# pipelines (Littlefield et al. 2022, ES&T 56, 16033); 1.25 for German CO2
# networks (Seibold et al. 2026, arXiv:2608.16342).  Range 1.03-1.25, mean used.
DETOUR = 1.14
DETOUR_RANGE = (1.03, 1.25)
# Levelised pipeline cost per t per km, falling with flow (economies of
# scale):  c(Q) = PIPE_A * Q^-PIPE_B  USD/t/km, Q in Mt/yr, floored at
# PIPE_QMIN.  PIPE_A at 1 Mt/yr: China CCUS Annual Report, 0.7 CNY/t/km in
# 2030, CNY of 2023, in 2025 USD.  PIPE_B: NETL 2024 (Warner et al.).
PIPE_A = 0.7 * cny_to_usd(2023)
PIPE_B = 0.5
PIPE_QMIN = 0.1
HUB_Q = 5.0              # 'hub' sensitivity: every plant ships via a trunk
                         # line carrying at least this flow
# Storage, 2025 USD.  Onshore: China CCUS Annual Report, 2023 CNY, stated as
# 8 USD at the earlier 6.8297 CNY/USD; offshore: Hatta et al. (2025), taken
# as 2023 USD (price year to be checked)
STORE_USD_LAND = 8.0 * 6.8297 * cny_to_usd(2023)   # onshore saline / EOR injection + MMV
STORE_USD_OCEAN = 18.0 * usd2025(2023)              # offshore saline
# Policy reference band for power-sector CCS, Mt CO2 AVOIDED per yr
# (China CCUS Annual Report 2023)
TARGET_BAND = (700, 1000)

# Energy-penalty loop (assumptions shared with the companion study): solvent
# regeneration steam Q_STEAM GJ/t extracted from the turbine, each GJ costing
# STEAM_TO_POWER GJ of gross output, plus Q_ELEC MWh/t for capture and
# compression.  Output lost per t captured, MWh/t (= 0.267):
Q_STEAM = 2.4
STEAM_TO_POWER = 0.25
Q_ELEC = 0.1
W_PENALTY = Q_STEAM * STEAM_TO_POWER / 3.6 + Q_ELEC

# Where the capture energy comes from (heat Q_STEAM + power Q_ELEC per t).
# Off-site sources break the coal loop and move the energy-supply water out
# of the plant's basin.  Values are typical literature figures (sources in the
# Supplementary Information).
NG_BOILER_EFF = 0.90      # auxiliary gas boiler, heat out / fuel in
NG_EF = 0.0561            # t CO2 / GJ natural gas (IPCC default)
# Gas combined cycle for Q_ELEC: 9H-class unit, China, gas use 0.182 m3/kWh
# (电工技术学报, 新型电力系统灵活性资源成本回收机制分析及挑战) -> 7.085 GJ/MWh
NGCC_M3_PER_MWH = 182.0
NGCC_GJ_PER_MWH = NGCC_M3_PER_MWH * 0.038931      # = GAS_GJ_PER_M3 (GB/T 2589-2020)
NGCC_EF = NGCC_GJ_PER_MWH * 0.0561                # 0.397 t CO2 / MWh
NGCC_WC = 205 * 0.0037854   # m3 / MWh consumed, NGCC, tower (Macknick et al. 2012: 205 gal/MWh)
BIO_WC = 553 * 0.0037854    # m3 / MWh consumed, biomass steam, tower (Macknick et al. 2012: 553 gal/MWh)
GRID_EF = 0.57            # t CO2 / MWh, China national grid average
GRID_WC = 1.20            # m3 / MWh consumed, China grid average (thermal-dominated)
# Wind and PV are separate supply options.  PV water = panel cleaning (case value pv_wc):
# annual cleaning water per MW of 70 utility-scale PV plants in China (Yuan et al. 2026,
# SSRN 7152481, preprint): arid regions 18.15 +/- 13.96, humid regions 13.11 +/- 7.10 t/MW/yr,
# divided by the 2024 national mean utilisation of grid-connected solar power, 1,211 h
# (China Electricity Council, plants >= 6 MW).  Central = arid mean, favourable = humid mean,
# unfavourable = arid mean + 1 SD.  All cleaning water is taken as consumed (withdrawal = consumption).
PV_FLH = 1211.0
PV_WC = {'central': 18.15 / PV_FLH, 'favourable': 13.11 / PV_FLH, 'unfavourable': (18.15 + 13.96) / PV_FLH}
WIND_WC = 0.0             # m3 / MWh consumed, wind

# Energy prices for the capture-energy cost (Fig 2b).  All electricity at
# on-grid (wholesale) prices, no T&D charges; equipment capex excluded.
#   wind / PV  provincial new-energy mechanism (competitive-bid) prices 2025 and
#              2026; central = mean of the two years, whiskers = lower / higher
#              year (case key re_price).  Hebei split 冀北 / 河北南网; Fujian
#              '其它'; Anhui '统一'.  No price (Inner Mongolia; onshore wind in
#              Jiangsu, Zhejiang, Fujian, Guangdong, Hainan) -> coal benchmark
#              (prices from the provincial DRCs)
#   grid       provincial coal-fired benchmark price (provincial DRCs); Inner Mongolia = mean of
#              蒙西 0.2829 and 蒙东 0.3035
#   gas        provincial non-residential city-gate price (发改价格〔2019〕562号);
#              Fujian (not listed) = Jiangxi 1.82 + Fujian provincial pipeline
#              tariff cap 0.209 CNY/m3 (PipeChina)
#   coal       the plant's own coal price (analysis data)
PRICE_DIR = os.path.join(R2, 'analysis', 'prices')
GAS_GJ_PER_M3 = 0.038931  # natural gas LHV, GB/T 2589-2020 reference value
JIBEI = ['张家口', '承德', '唐山', '秦皇岛', '廊坊']        # 冀北 grid area
EBOILER_COP = 0.99        # electrode boiler efficiency (Danish Energy Agency technology data)
HP_COP = 2.5              # high-temperature heat pump (sensitivity)

# Provincial grid-average CO2 factor, 2022, kg CO2/kWh (= t/MWh).  Source:
# MEE & NBS, Announcement 2024 No. 33, Table 3 (Tibet not listed; no plants).
# https://www.mee.gov.cn/xxgk2018/xxgk/xxgk01/202412/t20241226_1099413.html
GRID_EF_PROV = {
    '北京': 0.5580, '天津': 0.7041, '河北': 0.7252, '山西': 0.7096, '内蒙古': 0.6849,
    '辽宁': 0.5626, '吉林': 0.4932, '黑龙江': 0.5368, '上海': 0.5849, '江苏': 0.5978,
    '浙江': 0.5153, '安徽': 0.6782, '福建': 0.4092, '江西': 0.5752, '山东': 0.6410,
    '河南': 0.6058, '湖北': 0.4364, '湖南': 0.4900, '广东': 0.4403, '广西': 0.4044,
    '海南': 0.4184, '重庆': 0.5227, '四川': 0.1404, '贵州': 0.4989, '云南': 0.1073,
    '陕西': 0.6558, '甘肃': 0.4772, '青海': 0.1567, '宁夏': 0.6423, '新疆': 0.6231}
GRID_EF_NATIONAL = 0.5366       # same announcement, Table 1
GRID_EF_FOSSIL = 0.8325         # national fossil-power factor, Table 5

# Low / central / high parameter sets for the energy-source comparison
# (whiskers in Fig 2b).  'low' = smallest burden, 'high' = largest.
#   q_steam     regeneration heat, GJ/t (advanced amine ... MEA)
#   grid        'average' = provincial 2022 average factor and a grid water
#               intensity = fossil share (EF_prov / EF_fossil) x the
#               province's own coal-fleet water per MWh; 'marginal' = the
#               extra load is met by the province's coal fleet
#   ng_*        gas boiler efficiency, NGCC t CO2/MWh, NGCC water scale
#   pv_wc       PV cleaning water, m3/MWh (wind = 0);  hp_cop  heat-pump COP
# Capture energy per plant comes from IECM in every case (lambda_i, MWh-e/t,
# fleet median 0.375; about 3.2 GJ/t regeneration heat).  Its spread across
# plants is shown directly; the low / high sets below vary only the other,
# external parameters.  The 2.4 GJ/t design (Taizhou, Jinjie) remains a
# robustness setting of the decomposition (11_robustness, 'this study' loop).
# The heat/electricity split follows Q_STEAM : Q_ELEC.
# Capture-energy scenarios (Fig 1b whiskers): the plant-level IECM capture
# energy scaled for the whole fleet; external-supply parameters held central.
#   low  x0.75 -> fleet mean 0.27 MWh-e/t, about 2.4 GJ/t regeneration heat
#               (advanced-solvent demonstrations, Taizhou / Jinjie)
#   high x1.25 -> about 4.0 GJ/t (conventional 30% MEA, 3.2-4.2 GJ/t)
_EXT_CENTRAL = dict(grid='average', ng_eff=0.90, ngcc_ef=NGCC_EF, ngcc_wscale=1.00,
                    pv_wc=PV_WC['central'], hp_cop=2.5, re_price='mean',
                    bio_boiler_eff=0.80, bio_power_eff=0.259)
# Biomass, supplied like gas: a biomass steam boiler for the regeneration heat
# and a biomass direct-combustion power plant for the capture electricity.
#   boiler  10 t/h, 1.0 MPa saturated steam; operating efficiency 0.80
#           (design 0.88 = favourable); LBNL-1003860 / Shen et al. (2017)
#   power   30 MW straw/forestry plant, 2017 operation (Zhu et al. 2022,
#           Energies 15, 1535, Table 2): net efficiency 0.259 = 209.3 GWh sent
#           out / (274,397 t x 10.616 GJ/t); 12 MW plant 0.241 = unfavourable
# The power plant is a condensing steam plant elsewhere: its cooling water,
# BIO_WC scaled by the province's coal-fleet cooling mix as for NGCC, is
# counted off-site, as gas power.
# Costs in CNY of 2017 are brought to 2025 USD with cny_to_usd(2017).
BIO_DETOUR = 1.2          # road distance / straight line, residue haulage
BIO_LHV_AR = 10.616       # GJ / t as received (28.3% moisture), Zhu et al. 2022
ENERGY_CASES = {
    'low':     dict(energy='iecm', energy_scale=0.75, **_EXT_CENTRAL),
    'central': dict(energy='iecm', energy_scale=1.00, **_EXT_CENTRAL),
    'high':    dict(energy='iecm', energy_scale=1.25, **_EXT_CENTRAL),
}
# External-supply parameters (separate sensitivity, IECM capture energy):
EXTERNAL_CASES = {
    'favourable':   dict(energy='iecm', energy_scale=1.0, grid='average', ng_eff=0.95,
                         ngcc_ef=0.33, ngcc_wscale=0.85, pv_wc=PV_WC['favourable'], hp_cop=3.0,
                         re_price='min', bio_boiler_eff=0.88, bio_power_eff=0.259),
    'central':      ENERGY_CASES['central'],
    'unfavourable': dict(energy='iecm', energy_scale=1.0, grid='marginal', ng_eff=0.85,
                         ngcc_ef=0.40, ngcc_wscale=1.15, pv_wc=PV_WC['unfavourable'], hp_cop=2.0,
                         re_price='max', bio_boiler_eff=0.80, bio_power_eff=0.241),
}
SER_OK = 1.0              # SER >= 1 -> storage sufficient for lifetime emissions
WSR_OK = 1.0              # WSR <= 1 -> water demand within local availability
# ENERGY_ANCHOR is computed at build time; see `add_energy`.

# ------------------------------------------------------- service basis ----
# Which water demand is treated as the plant's REAL burden.
#
# The energy penalty cuts net output, so at unchanged hours the retrofitted
# plant delivers less electricity.  Judging the retrofit on that basis
# understates it: a plant that delivers less has not solved the same problem.
#
# SERVICE_BASIS = True  (chosen convention, 2026-09-21)
#     Hold DELIVERED ELECTRICITY constant.  The plant makes up the lost output
#     by running harder (higher load / longer hours), which requires load
#     headroom.  Its real demand is then the as-measured demand scaled by
#     `service_scale = gen0/gen1` (median 1.17).  This is the PRIMARY basis:
#     the national water increase is +157.7% rather than +126.6%.
#
# SERVICE_BASIS = False
#     Constant operating hours, i.e. the plant simply produces less and the
#     shortfall is met elsewhere in the system.  The as-measured volumes apply.
#
# Both are computed for every plant so the comparison is auditable, and the
# structural conclusions are unchanged either way (stress share 55.6% -> 56.6%
# of capacity; independence V ~ 0.097 -> 0.101).
SERVICE_BASIS = True

# Cooling-technology labels and the display order used in every figure
COOL_LABEL = {
    'closed_loop': 'CL',
    'once through': 'OT',
    'DAC': 'DAC',
    'IAC': 'IAC',
    'seawater cooling': 'SEA',
}
COOL_ORDER = ['CL', 'OT', 'DAC', 'IAC', 'SEA']
COOL_LONG = {
    'CL': 'Closed-loop wet cooling',
    'OT': 'Once-through cooling',
    'DAC': 'Direct air cooling',
    'IAC': 'Indirect air cooling',
    'SEA': 'Seawater once-through cooling',
}
# water-based vs air-based distinction used in the "air-cooling paradox"
COOL_IS_AIR = {'DAC': True, 'IAC': True, 'CL': False, 'OT': False, 'SEA': False}

# Consistent colours across all figures
COOL_COLOR = {
    'CL': '#2F5D9E',
    'OT': '#7FB8DA',
    'DAC': '#C8553D',
    'IAC': '#E8A44A',
    'SEA': '#3E9C8F',
}

# ------------------------------------------------- figure text (ASCII) ----
# Matplotlib's default font set has no CJK glyphs, so any Chinese character in
# a label renders as a row of boxes.  Every string that reaches a figure must
# therefore be ASCII.  Chinese province names are mapped to English, and the
# unit "亿 m3" is written as "1e8 m3" (i.e. 10^8 cubic metres).
#
# UNIT CONVENTION (agreed with the user 2026-09-17)
#   Water intensities are quoted per unit of ELECTRICITY GENERATED (MWh), not
#   per unit of installed capacity.  Generation is the physical driver of both
#   water use and emissions; capacity is a nameplate rating and would make the
#   intensity depend on how often a plant runs.  Units are m3/MWh (equivalent
#   to L/kWh), which keeps the numbers readable.
UNIT_WATER = '1e8 m$^3$'                    # 亿 m3, for bulk resource volumes
UNIT_WATER_PER_MWH = 'm$^3$/MWh'            # water intensity
UNIT_WATER_RESOURCE_PER_MWH = 'm$^3$/MWh'   # water resource per unit generation
UNIT_GJ_PER_MWH = 'GJ/MWh'

# ------------------------------------------------- canonical axis labels ----
# There are THREE different water-per-MWh quantities in this dataset and they
# mean completely different things.  They are kept textually distinct in every
# figure so a supply endowment can never be read as a demand intensity:
#
#   R_per_MWh                SUPPLY  -- renewable water available in the
#                            plant's Thiessen cell / the electricity it
#                            generates.  An endowment, not a use.
#   withdrawal_m3_per_MWh    DEMAND  -- CCS make-up water taken / generation.
#   consumption_m3_per_MWh   DEMAND  -- CCS water permanently lost / generation.
LBL_WATER_RESOURCE = 'Renewable water resource\navailable per MWh (m$^3$/MWh)'
LBL_WATER_RESOURCE_1L = 'Renewable water resource per MWh (m$^3$/MWh)'
LBL_WATER_WITHDRAWAL = 'CCS withdrawal\nper MWh (m$^3$/MWh)'
LBL_WATER_CONSUMPTION = 'CCS consumption\nper MWh (m$^3$/MWh)'
# compact sentence-case form for panel titles / colour-bar labels
LBL_WATER_RESOURCE_S = 'Renewable water resource per MWh (m$^3$/MWh)'

PROV_EN = {
    '北京': 'Beijing', '天津': 'Tianjin', '河北': 'Hebei', '山西': 'Shanxi',
    '内蒙古': 'Inner Mongolia', '辽宁': 'Liaoning', '吉林': 'Jilin',
    '黑龙江': 'Heilongjiang', '上海': 'Shanghai', '江苏': 'Jiangsu',
    '浙江': 'Zhejiang', '安徽': 'Anhui', '福建': 'Fujian', '江西': 'Jiangxi',
    '山东': 'Shandong', '河南': 'Henan', '湖北': 'Hubei', '湖南': 'Hunan',
    '广东': 'Guangdong', '广西': 'Guangxi', '海南': 'Hainan',
    '重庆': 'Chongqing', '四川': 'Sichuan', '贵州': 'Guizhou',
    '云南': 'Yunnan', '西藏': 'Tibet', '陕西': 'Shaanxi', '甘肃': 'Gansu',
    '青海': 'Qinghai', '宁夏': 'Ningxia', '新疆': 'Xinjiang',
}


def prov_label(name):
    """English label for a province, ASCII-safe for figures."""
    return PROV_EN.get(str(name), str(name))


# -------------------------------------------------------------- helpers ----
def _num(s):
    return pd.to_numeric(s, errors='coerce')


def load_units():
    """Unit-level IECM simulation output (5,442 rows) with tidy column names."""
    u = read_input('units') if INPUT_XLSX else pd.read_excel(ANALYSIS_XLSX, sheet_name='机组数据')
    rename = {
        '机组编号': 'unit_id', '电厂编号': 'pid', '机组功率MW': 'cap_MW',
        '发电小时 H': 'hours', '发电量 MWH': 'gen_MWh', '冷却方式': 'cooling',
        '机组所在地级市': 'city', 'province': 'prov_en',
        '煤电系统单位取水量 (l/MWh)': 'wi_base_l_per_MWh',
        '煤电 ccs 系统单位取水量 (l/MWh)': 'wi_ccs_l_per_MWh',
        '煤电系统单位取水量-除去海水': 'wi_base_fw_l_per_MWh',
        '煤电 ccus 系统单位取水量 除去海水': 'wi_ccs_fw_l_per_MWh',
        '煤电系统年取水总量 立方米-除去海水': 'with_base_m3',
        '煤电 ccus 系统年取水总量 除去海水': 'with_ccs_m3',
        '煤电系统单位耗水量 (l/MWh)': 'wc_base_l_per_MWh',
        '煤电 ccs 系统单位耗水量 (l/MWh)': 'wc_ccs_l_per_MWh',
        '煤电系统年耗水总量 立方米': 'cons_base_m3',
        '煤电 ccs 系统年耗水总量  立方米': 'cons_ccs_m3',
        '煤价 $/ton (20.929GJ/t)': 'coal_usd_per_t',
        '原煤电系统-Net Electrical Output: Value (MW)': 'net0_MW',
        '原煤电系统-Annual Power Generation: Value (BkWh/yr)': 'gen0_BkWh',
        '原煤电系统-发电效率': 'eta0_pct',
        '原煤电系统-燃料消耗  吨': 'fuel0_t',
        'GJ/t 煤炭热值': 'coal_cv_GJ_per_t',
        '煤电 ccs系统-Net Electrical Output: Value (MW)': 'net1_MW',
        '煤电 ccs系统-Annual Power Generation: Value (BkWh/yr)': 'gen1_BkWh',
        '煤电 ccs系统-发电效率': 'eta1_pct',
        '煤电 ccs系统-燃料消耗  吨': 'fuel1_t',
        '原煤电系统-Total: Capital Required (M$)': 'tcr0_Musd',
        '煤电 ccs系统-Total: Capital Required (M$)': 'tcr1_Musd',
    }
    rename['IECM计算使用功率'] = 'iecm_MW'
    u = u.rename(columns={k: v for k, v in rename.items() if k in u.columns})
    for c in ['cap_MW', 'iecm_MW', 'hours', 'gen_MWh', 'wi_base_l_per_MWh',
              'wi_ccs_l_per_MWh', 'wi_base_fw_l_per_MWh',
              'wi_ccs_fw_l_per_MWh', 'with_base_m3', 'with_ccs_m3',
              'wc_base_l_per_MWh', 'wc_ccs_l_per_MWh', 'cons_base_m3',
              'cons_ccs_m3', 'coal_usd_per_t', 'net0_MW', 'net1_MW',
              'gen0_BkWh', 'gen1_BkWh', 'eta0_pct', 'eta1_pct', 'fuel0_t',
              'fuel1_t', 'tcr0_Musd', 'tcr1_Musd', 'coal_cv_GJ_per_t']:
        if c in u.columns:
            u[c] = _num(u[c])
    for c in ['coal_usd_per_t', 'tcr0_Musd', 'tcr1_Musd']:      # IECM USD -> 2025 USD
        if c in u.columns:
            u[c] = u[c] * usd2025(IECM_USD_YEAR)

    # IECM has a minimum unit size, so 2,940 small units (65 GW) were simulated
    # at a LARGER rating than they really have (`IECM计算使用功率`, up to 100x).
    # Its absolute outputs (output, generation, fuel, capital) therefore belong
    # to the simulated unit, not the real one, and must be scaled back before
    # they are summed to plant level.  Ratios (efficiency, penalty, per-MWh
    # intensities) are size-invariant and are left untouched.  The water
    # volumes are already on the real basis (intensity x real generation).
    if 'iecm_MW' in u.columns:
        k = (u['cap_MW'] / u['iecm_MW']).where(u['iecm_MW'] > 0, 1.0)
        for c in ['net0_MW', 'net1_MW', 'gen0_BkWh', 'gen1_BkWh', 'fuel0_t',
                  'fuel1_t', 'tcr0_Musd', 'tcr1_Musd']:
            if c in u.columns:
                u[c] = u[c] * k
    if 'cooling' not in u.columns:
        # public release: unit cooling technology is not included (available from the original
        # unit-level sources). inputs/unit_cooling.csv (unit_id, cooling) is used if present;
        # otherwise a sample file with randomly assigned cooling types lets the code run.
        d = os.path.dirname(INPUT_XLSX) if INPUT_XLSX else ''
        f = os.path.join(d, 'unit_cooling.csv')
        if not os.path.exists(f):
            f = os.path.join(d, 'sample', 'unit_cooling_sample.csv')
            if not os.path.exists(f):
                raise RuntimeError('No unit cooling data found: supply inputs/unit_cooling.csv '
                                   '(unit_id, cooling); see README, note 5.')
            print('NOTE: using the SAMPLE unit cooling file (randomly assigned cooling types); '
                  'results will differ from the paper. See README, note 5.')
        u = u.merge(pd.read_csv(f)[['unit_id', 'cooling']], on='unit_id', how='left')
    u['cool_std'] = u['cooling'].map(COOL_LABEL)
    return u


def load_plants():
    """Plant-level master table (2,171 plants)."""
    p = read_input('plants') if INPUT_XLSX else pd.read_excel(ANALYSIS_XLSX, sheet_name='电厂数据')
    p = p.rename(columns={
        '序号': 'row_id', '电厂编号': 'pid', '所在省': 'province',
        '所在城市': 'city', 'provinces': 'prov_en', '经度': 'lon',
        '纬度': 'lat', '发电小时': 'hours',
        '电厂实际装机总功率MW': 'cap_MW',
        '碳排放因子t/GJ': 'ef_t_per_GJ',
        '煤电系统热耗-GJ/MWH': 'heat_GJ_per_MWh',
        '煤炭价格-$/GJ': 'coal_usd_per_GJ', '年碳排放Mt': 'co2_Mt_yr',
        '单位碳捕集成本$/t': 'capture_usd_per_t',
        '能源惩罚-比例': 'energy_penalty',
        '功率等级划分': 'size_class', '所属大区域': 'region',
    })
    for c in ['lon', 'lat', 'hours', 'cap_MW', 'ef_t_per_GJ',
              'heat_GJ_per_MWh', 'coal_usd_per_GJ', 'co2_Mt_yr',
              'capture_usd_per_t', 'energy_penalty']:
        p[c] = _num(p[c])
    for c in ['coal_usd_per_GJ', 'capture_usd_per_t']:        # IECM USD -> 2025 USD
        p[c] = p[c] * usd2025(IECM_USD_YEAR)
    return p


def load_ser():
    """Nationwide Thiessen storage-to-emission ratios (2,171 plants)."""
    s = read_input('plant_storage') if INPUT_XLSX else pd.read_excel(SER_XLSX, sheet_name='plant_level')
    return s.drop(columns=[c for c in ('所在省', '所在城市') if c in s.columns])


def load_water():
    """Per-plant water resource from the Thiessen ∩ prefecture partition.

    `R_亿m3`            renewable water resources owned by the plant's face
    `U_竞争_亿m3`       upstream/competing withdrawals inside the same face
    `coal_avail_EFR*`   water available to coal power after reserving *% of
                        resources for environmental flow

    NOTE: `coal_avail_EFR20` is the 80%-available column (20% reserved); the
    naming in the upstream pipeline refers to the *reserve*, so EFR20 = 80%
    available, EFR50 = 50% available, EFR80 = 20% available.  We use EFR20
    (i.e. a conservative 80% usable share) as the baseline, consistent with
    the EFR = 0.20 setting above.
    """
    w = read_input('plant_water_thiessen') if INPUT_XLSX else pd.read_excel(WATER_XLSX, sheet_name='plant_water')
    return w[['pid', 'R_亿m3', 'U_竞争_亿m3', 'coal_avail_EFR20_亿m3',
              'coal_avail_EFR50_亿m3', 'coal_avail_EFR80_亿m3']].copy()


def load_coastal():
    """Set of coastal prefecture names (source: upstream pipeline)."""
    import json
    if INPUT_XLSX:
        return set(read_input('coastal_prefectures')['prefecture'])
    with open(COASTAL_JSON, encoding='utf-8') as f:
        return set(json.load(f))


def fmt_pct(x, nd=1):
    return 'n/a' if pd.isna(x) else f'{x:.{nd}f}%'


def fmt(x, nd=2):
    return 'n/a' if pd.isna(x) else f'{x:.{nd}f}'


# --------------------------------------------------- inequality helpers ----
def gini(v):
    """Gini coefficient of a non-negative array (0 = equal, 1 = all in one)."""
    v = np.sort(np.asarray(v, dtype=float))
    v = v[~np.isnan(v)]
    n = len(v)
    if n == 0 or v.sum() == 0:
        return np.nan
    return (2 * np.sum(np.arange(1, n + 1) * v)) / (n * v.sum()) - (n + 1) / n


def lorenz(v, npts=200):
    """Lorenz curve points (cumulative population share, cumulative value share).

    Starts from the smallest holder so the curve bows below the diagonal, which
    is the conventional orientation for inequality plots.
    """
    v = np.sort(np.asarray(v, dtype=float))
    v = v[~np.isnan(v)]
    if len(v) == 0 or v.sum() == 0:
        return np.array([0, 1]), np.array([0, 1])
    c = np.concatenate([[0.0], np.cumsum(v) / v.sum()])
    x = np.linspace(0, 1, len(v) + 1)
    if len(v) + 1 > npts:
        idx = np.linspace(0, len(v), npts).astype(int)
        return x[idx], c[idx]
    return x, c


def top_share(v, frac=0.10):
    """Share of the total held by the top `frac` of holders."""
    v = np.asarray(v, dtype=float)
    v = v[~np.isnan(v)]
    if len(v) == 0 or v.sum() == 0:
        return np.nan
    k = max(1, int(frac * len(v)))
    return v[np.argsort(v)[::-1][:k]].sum() / v.sum()


# ---------------------------------------------------------------- release ----
# The release reads every table from the prepared workbook (step 44) and the
# GIS layers from inputs/spatial/.
INPUT_XLSX = os.path.join(REL, 'inputs', 'R2_input_data.xlsx')
STO_DIR = os.path.join(REL, 'inputs', 'spatial', 'co2_storage_fan2025')
LAND_SHP = os.path.join(REL, 'inputs', 'spatial', 'boundaries', '省级行政区.shp')
COUNTY_SHP = os.path.join(REL, 'inputs', 'spatial', 'boundaries', '全国县级统计数据.shp')
BIO_DIR = os.path.join(REL, 'inputs', 'spatial', 'biomass_huang2026')
