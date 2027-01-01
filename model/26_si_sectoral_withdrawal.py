# -*- coding: utf-8 -*-
"""SI figure: competing sectoral water withdrawal by province (Research 2 version).

Research 2 counterpart of the R1 figure `FigS14_sectoral_water_competition`
(`00 model/3_export_si_hswud_figs.py`).  The R1 figure draws three grouped bars
(irrigation / manufacturing / domestic) per province for all 34 units.  To
avoid duplicating it, this version

    (a) stacks the three sectors into one bar per province (total competing
        withdrawal, absolute), and
    (b) shows the same bars normalised to 100 % (sector composition),

for the 30 mainland provinces that host coal plants in the R2 fleet (Hong
Kong, Macau, Taiwan and Tibet have none), with the number of plants in each
province next to its name.  Colours are a new categorical set, different from
the R1 Set2 colours.

Data
    00 model/HSWUD_competitive_1980_2020_province.csv  (HSWUD, 1980-2020 mean)
    research_2/outputs/r2_plant_level.xlsx              (plant count per province)

Outputs (research_2/outputs/figures)
    FigS_r2_sectoral_withdrawal.png / .pdf / .xlsx
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

import _r2_config as C
import _style

OUT = os.path.join(C.FIGDIR, 'FigS_r2_sectoral_withdrawal')
HSWUD_PROV = os.path.join(C.MODEL, 'HSWUD_competitive_1980_2020_province.csv')

# fixed order = stacking order (largest sector at the axis)
SECTORS = [('irrigation_1e8m3', 'Irrigation', '#8C7D2E'),
           ('manufacturing_1e8m3', 'Manufacturing', '#6B4C9A'),
           ('domestic_1e8m3', 'Domestic', '#E8A44A')]
GAP = 'white'     # thin separator between stacked segments


def main():
    h = C.read_input('hswud_province') if C.INPUT_XLSX else pd.read_csv(HSWUD_PROV)
    n = (pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level',
                       usecols=['pid', 'prov_en'])
         .drop_duplicates('pid').groupby('prov_en').size().rename('n_plants'))
    h = h.merge(n, left_on='province_en', right_index=True, how='inner')
    h = h.sort_values('competitive_1e8m3', ascending=False).reset_index(drop=True)
    for c, _, _ in SECTORS:
        h[c.replace('_1e8m3', '_share_pct')] = 100 * h[c] / h['competitive_1e8m3']
    print('%d provinces with coal plants; total competing withdrawal %.0f (1e8 m3/yr)'
          % (len(h), h['competitive_1e8m3'].sum()))

    y = np.arange(len(h))
    labels = ['%s (%d)' % (p, k) for p, k in zip(h['province_en'], h['n_plants'])]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 11), sharey=True,
                                   gridspec_kw=dict(width_ratios=[1.6, 1.0],
                                                    wspace=0.06))
    left1 = np.zeros(len(h))
    left2 = np.zeros(len(h))
    for col, lab, colr in SECTORS:
        v = h[col].values
        s = h[col.replace('_1e8m3', '_share_pct')].values
        ax1.barh(y, v, left=left1, height=0.72, color=colr, edgecolor=GAP,
                 linewidth=0.6, label=lab)
        ax2.barh(y, s, left=left2, height=0.72, color=colr, edgecolor=GAP,
                 linewidth=0.6)
        left1 += v
        left2 += s

    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.invert_yaxis()
    ax1.set_xlabel('Competing water withdrawal (10$^8$ m$^3$ yr$^{-1}$)')
    ax1.set_xlim(0, left1.max() * 1.04)
    ax2.set_xlabel('Share of competing withdrawal (%)')
    ax2.set_xlim(0, 100)
    ax2.set_xticks([0, 25, 50, 75, 100])
    for ax in (ax1, ax2):
        ax.grid(axis='x', color='#E3E3E3', lw=0.6)
        ax.set_axisbelow(True)
        for sp in ('top', 'right'):
            ax.spines[sp].set_visible(False)
        ax.tick_params(axis='y', length=0)
        ax.set_ylim(len(h) - 0.5, -0.5)
    ax2.axvline(50, color='#555555', lw=0.8, ls=(0, (3, 2)), zorder=3)

    for ax, t in ((ax1, 'a'), (ax2, 'b')):
        ax.text(-0.01 if t == 'b' else -0.30, 1.02, t, transform=ax.transAxes,
                fontsize=24, fontweight='bold', va='bottom', ha='left')
    handles = [Patch(facecolor=c, edgecolor='none', label=l) for _, l, c in SECTORS]
    fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False,
               bbox_to_anchor=(0.55, 0.0))
    _style.save(fig, OUT)

    cols = (['province', 'province_en', 'n_plants'] + [c for c, _, _ in SECTORS]
            + ['competitive_1e8m3']
            + [c.replace('_1e8m3', '_share_pct') for c, _, _ in SECTORS])
    readme = [
        {'item': 'source', 'value': 'HSWUD sectoral withdrawal, 1980-2020 mean, by province '
                                    '(00 model/HSWUD_competitive_1980_2020_province.csv)'},
        {'item': 'scope', 'value': 'the %d provinces hosting R2 coal plants; '
                                   'number of plants in brackets' % len(h)},
        {'item': 'order', 'value': 'descending total competing withdrawal'},
        {'item': 'R1 counterpart', 'value': 'FigS14_sectoral_water_competition '
                                            '(grouped bars); not reused'},
        {'item': 'script', 'value': 'research_2/scripts/26_si_sectoral_withdrawal.py'},
    ]
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        h[cols].to_excel(xw, sheet_name='province', index=False)
        pd.DataFrame(readme).to_excel(xw, sheet_name='readme', index=False)
    print('saved', OUT + '.png/.pdf/.xlsx')


if __name__ == '__main__':
    main()
