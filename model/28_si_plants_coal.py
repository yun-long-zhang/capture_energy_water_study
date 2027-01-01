# -*- coding: utf-8 -*-
"""SI figures: coal-fired power units and coal-quality samples (Research 2).

    FigS_r2_plants        (a) map of units by cooling technology (operating) and
                              planned / under-construction units
                          (b) operating capacity by unit age and cooling technology
                          (c) operating capacity by unit age and unit size
    FigS_r2_coal_quality  as-received coal properties of the 327 samples used to
                          assign coal quality to the plants (Note S3), one map
                          per property

Data (research_2/)
    中国电厂分布.xlsx            unit list: capacity, commissioning year, steam
                                 parameter, cooling, lon/lat; column 10 = unit age
                                 in years (0 = planned or under construction)
    中国各地煤炭的各组分比例.xls  327 coal samples: proximate/ultimate analysis
                                 (as received) and calorific value

Run with the pypsa-china python (geopandas, xlrd).
Outputs: research_2/outputs/figures/FigS_r2_plants.*, FigS_r2_coal_quality.*
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import _r2_config as C
import _style

PLANT_XLSX = os.path.join(C.R2, '中国电厂分布.xlsx')
COAL_XLS = os.path.join(C.R2, '中国各地煤炭的各组分比例.xls')

COOL_MAP = {'closed_loop': 'CL', 'once through': 'OT', 'DAC': 'DAC', 'IAC': 'IAC',
            'seawater cooling': 'SEA'}
COOL_NAME = {'CL': 'Closed-loop wet', 'OT': 'Once-through freshwater', 'DAC': 'Direct air',
             'IAC': 'Indirect air', 'SEA': 'Once-through seawater'}
AGE_BINS = [0, 5, 10, 15, 20, 30, 200]
AGE_LAB = ['1–5', '6–10', '11–15', '16–20', '21–30', '> 30']
SIZE_BINS = [0, 100, 200, 300, 600, 1000, 1e9]
SIZE_LAB = ['< 100', '100–199', '200–299', '300–599', '600–999', '≥ 1,000']
SIZE_COL = ['#E3E9F2', '#BCCBE0', '#8FA8CB', '#6283B3', '#3B5F93', '#1E3C66']
PLANNED = '#9A9A9A'
K = 1.8          # marker area = sqrt(MW) * K


# ------------------------------------------------------------- plants ---
def load_units():
    d = C.read_input('unit_inventory') if C.INPUT_XLSX else pd.read_excel(PLANT_XLSX, sheet_name='Sheet1')
    d = d.rename(columns={'新序号索引677电厂和5442电厂': 'idx', '机组功率MW': 'MW', '投产时间': 'year',
                          '蒸汽压力参数': 'steam', '(汽)轮机冷却方式': 'cool', '经度': 'lon', '纬度': 'lat',
                          'Unnamed: 7': 'age_a', 'Unnamed: 8': 'size_cls', 'Unnamed: 9': 'age'})
    d['cool'] = d['cool'].map(COOL_MAP) if 'cool' in d.columns else np.nan
    d['operating'] = d['age'] > 0
    d['age_cls'] = pd.cut(d['age'], AGE_BINS, labels=AGE_LAB, right=True)
    d['size_c'] = pd.cut(d['MW'], SIZE_BINS, labels=SIZE_LAB, right=False)
    return d


def fig_plants():
    d = load_units()
    if d['cool'].isna().all():
        print('fig_plants skipped: cooling technology not included in the public release')
        return
    op, pl = d[d['operating']], d[~d['operating']]
    # units at one site -> one marker per site and cooling type
    site = (op.groupby(['lon', 'lat', 'cool'], as_index=False)['MW'].sum()
              .sort_values('MW', ascending=False))
    psite = pl.groupby(['lon', 'lat'], as_index=False)['MW'].sum()

    fig = plt.figure(figsize=(16.5, 17.0))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.55, 1.0], hspace=0.14, wspace=0.22,
                          left=0.08, right=0.985, top=0.985, bottom=0.07)
    ax = fig.add_subplot(gs[0, :])
    ins = _style.china_map(ax, inset=True, frame=True, fill=True)
    _style.map_scatter(ax, ins, psite['lon'], psite['lat'], s=_style.cap_size(psite['MW'], K),
                       facecolors='none', edgecolors=PLANNED, linewidths=0.6, zorder=3)
    for k in C.COOL_ORDER:
        s = site[site['cool'] == k]
        _style.map_scatter(ax, ins, s['lon'], s['lat'], s=_style.cap_size(s['MW'], K),
                           color=C.COOL_COLOR[k], alpha=0.8, edgecolors='white', linewidths=0.25,
                           zorder=4)
    hs = [Line2D([], [], marker='o', ls='', ms=11, color=C.COOL_COLOR[k], label=COOL_NAME[k])
          for k in C.COOL_ORDER]
    hs.append(Line2D([], [], marker='o', ls='', ms=11, mfc='none', mec=PLANNED, mew=1.2,
                     label='Planned or under construction'))
    leg = ax.legend(handles=hs, loc='lower left', frameon=False, fontsize=15,
                    title='Cooling technology (operating units)', title_fontsize=15,
                    borderaxespad=0.6, handletextpad=0.3, labelspacing=0.35)
    leg._legend_box.align = 'left'
    from matplotlib.legend import Legend
    sh = [ax.scatter([], [], s=_style.cap_size(v, K), color='#8C8C8C', edgecolors='none')
          for v in (300, 1000, 3000)]
    sl = Legend(ax, sh, ['300', '1,000', '3,000'], loc='lower left', bbox_to_anchor=(0.0, 0.33),
                ncol=3, fontsize=15, title='Site capacity (MW)', title_fontsize=15, frameon=False,
                handletextpad=0.6, columnspacing=1.6, borderaxespad=0.6)
    sl._legend_box.align = 'left'
    ax.add_artist(sl)
    ax.text(0.008, 0.985, 'a', transform=ax.transAxes, fontsize=24, fontweight='bold',
            va='top')

    # (b) age x cooling, (c) age x size -- operating capacity, GW
    tb = op.pivot_table(index='age_cls', columns='cool', values='MW', aggfunc='sum',
                        observed=False).reindex(AGE_LAB).fillna(0) / 1e3
    tc = op.pivot_table(index='age_cls', columns='size_c', values='MW', aggfunc='sum',
                        observed=False).reindex(AGE_LAB).fillna(0) / 1e3
    x = np.arange(len(AGE_LAB))
    for j, (t, keys, cols, names, lab, title) in enumerate([
            (tb, C.COOL_ORDER, [C.COOL_COLOR[k] for k in C.COOL_ORDER],
             [COOL_NAME[k] for k in C.COOL_ORDER], 'b', 'Cooling technology'),
            (tc, SIZE_LAB, SIZE_COL, SIZE_LAB, 'c', 'Unit size (MW)')]):
        a = fig.add_subplot(gs[1, j])
        bottom = np.zeros(len(x))
        for k, c, n in zip(keys, cols, names):
            v = t[k].values if k in t else np.zeros(len(x))
            a.bar(x, v, bottom=bottom, color=c, width=0.72, label=n, edgecolor='white', lw=0.4)
            bottom += v
        for xi, b in zip(x, bottom):
            a.text(xi, b + 4, f'{b:.0f}', ha='center', va='bottom', fontsize=14)
        a.set_xticks(x)
        a.set_xticklabels(AGE_LAB, fontsize=15)
        a.set_xlabel('Unit age (years)', fontsize=17)
        a.set_ylabel('Operating capacity (GW)' if j == 0 else '', fontsize=17)
        a.set_ylim(0, bottom.max() * 1.15)
        a.tick_params(axis='y', labelsize=15)
        for sp in ['top', 'right']:
            a.spines[sp].set_visible(False)
        lg = a.legend(fontsize=13.5, title=title, title_fontsize=14, frameon=False,
                      loc='upper right', handlelength=1.2, labelspacing=0.3)
        lg._legend_box.align = 'left'
        a.text(-0.13, 1.02, lab, transform=a.transAxes, fontsize=24, fontweight='bold',
               va='bottom')
    out = os.path.join(C.FIGDIR, 'FigS_r2_plants')
    _style.save(fig, out)
    stats = {'operating_units': int(len(op)), 'operating_GW': op['MW'].sum() / 1e3,
             'operating_sites': int(op.groupby(['lon', 'lat']).ngroups),
             'planned_units': int(len(pl)), 'planned_GW': pl['MW'].sum() / 1e3,
             'air_cooled_share_pct': 100 * op.loc[op['cool'].isin(['DAC', 'IAC']), 'MW'].sum()
             / op['MW'].sum(),
             'median_age_cap_weighted': float(np.interp(0.5, (op.sort_values('age')['MW'].cumsum()
                                                               / op['MW'].sum()).values,
                                                        op.sort_values('age')['age'].values))}
    with pd.ExcelWriter(out + '.xlsx') as xw:
        pd.DataFrame([stats]).T.rename(columns={0: 'value'}).to_excel(xw, sheet_name='summary')
        tb.to_excel(xw, sheet_name='GW_age_x_cooling')
        tc.to_excel(xw, sheet_name='GW_age_x_size')
        site.to_excel(xw, sheet_name='operating_sites', index=False)
    print('plants', {k: round(v, 1) if isinstance(v, float) else v for k, v in stats.items()})


# ------------------------------------------------------------- coal -----
PROPS = [  # column, title, unit
    ('calorific value in mj per kg  on as-received basis', 'Calorific value', 'MJ kg$^{-1}$'),
    ('lab2 carbon in  % on as-received basis', 'Carbon', '%'),
    ('lab2 hydrogen in  % on as-received basis', 'Hydrogen', '%'),
    ('lab2 oxygen in  % on as-received basis', 'Oxygen', '%'),
    ('lab2 nitrogen in  % on as-received basis', 'Nitrogen', '%'),
    ('lab2 sulfur in  % on as-received basis', 'Sulfur', '%'),
    ('lab2 ash yield in   % on as-received basis', 'Ash', '%'),
    ('lab2 total moisture in %', 'Total moisture', '%'),
]


def fig_coal():
    c = C.read_input('coal_samples') if C.INPUT_XLSX else pd.read_excel(COAL_XLS)
    lon, lat = c['longitude in decimal degrees'], c['latitude in decimal degrees']
    fig = plt.figure(figsize=(15.0, 21.0))
    gs = fig.add_gridspec(4, 2, hspace=0.20, wspace=0.05, left=0.01, right=0.99,
                          top=0.99, bottom=0.03)
    rows = []
    for i, (col, name, unit) in enumerate(PROPS):
        v = pd.to_numeric(c[col], errors='coerce')
        ax = fig.add_subplot(gs[i // 2, i % 2])
        ins = _style.china_map(ax, inset=True, frame=True, fill=True)
        lo, hi = np.nanpercentile(v, [2, 98])
        o = np.argsort(v.values)
        sc = _style.map_scatter(ax, ins, lon.values[o], lat.values[o], c=v.values[o], cmap='YlGnBu',
                                vmin=lo, vmax=hi, s=46, edgecolors='#333333', linewidths=0.3,
                                zorder=5)
        cb = fig.colorbar(sc, ax=ax, orientation='horizontal', fraction=0.045, pad=0.02,
                          aspect=40, extend='both')
        cb.set_label(f'{name} ({unit}, as received)', fontsize=15)
        cb.ax.tick_params(labelsize=13)
        ax.text(0.012, 0.985, 'abcdefgh'[i], transform=ax.transAxes, fontsize=24,
                fontweight='bold', va='top')
        rows.append({'property': name, 'unit': unit, 'n': int(v.notna().sum()),
                     'median': float(v.median()), 'p5': float(v.quantile(0.05)),
                     'p95': float(v.quantile(0.95))})
    out = os.path.join(C.FIGDIR, 'FigS_r2_coal_quality')
    _style.save(fig, out)
    s = pd.DataFrame(rows)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        s.to_excel(xw, sheet_name='summary', index=False)
        c.to_excel(xw, sheet_name='samples', index=False)
    print('coal samples', len(c), 'provinces', c['province/state per submitter'].nunique())
    print(s.round(2).to_string(index=False))


if __name__ == '__main__':
    fig_plants()
    fig_coal()
