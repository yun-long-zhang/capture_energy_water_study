# -*- coding: utf-8 -*-
"""Main-text figures, one claim each, following the v2.1 storyline.

    Fig 2  deliverable       map of binding constraints + deliverable waterfall (file 2_deliverable)
    Fig 2  capture nexus     the coal loop, and what changes if capture energy
                             comes from gas, grid or renewable power
    Fig 3  storage vs water  pipelines fix storage; technology barely fixes water
    Fig 4  paradox 1         CCS takes back the water air cooling saved
    Fig 5  paradox 2         emission clusters help storage, hurt water
    Fig 6  the price         supply curves and the cost of reaching the band

Only Fig 1a, Fig 3c (maps) and Fig 4a (the clawback 1:1 plot) draw single
plants, because there the point cloud is the evidence.  Plant-level versions
of every other panel are SI figures written by 14/15.

Inputs: the analysis scripts 13-16 and their outputs.

Outputs
    figures/Fig_r2_{1..6}_*.(png|pdf|xlsx)
"""
import importlib
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import _r2_config as C
import _style

c14 = importlib.import_module('14_cost_feasibility')
c15 = importlib.import_module('15_unit_features')
c16 = importlib.import_module('16_penalty_loop')

STORAGE = _style.STORAGE
WATER = _style.WATER
OK = _style.OK
GREY = _style.GREY
STATE = _style.STATE_COLOR
SIZE_K = 0.55             # marker area = SIZE_K * sqrt(MW), every map
plt.rcParams.update({'xtick.labelsize': 13, 'ytick.labelsize': 13})
TITLE = 15


def _band(ax, axis='y', label=True):
    lo, hi = (v / 1e3 for v in C.TARGET_BAND)
    span = ax.axhspan if axis == 'y' else ax.axvspan
    span(lo, hi, color=_style.BAND, alpha=0.4, lw=0, zorder=0,
         label='0.7-1.0 Gt target' if label else None)


def _china(ax):
    ins = _style.china_map(ax, frame=True, fill=True)
    _style.size_legend(ax, k=SIZE_K, loc='upper left')
    return ins


def _plans():
    p = pd.read_excel(C.OUTDIR + '/r2_cost_feasibility.xlsx', sheet_name='plans')
    return {(r['radius_km'], r['plan'].split()[0]): r for _, r in p.iterrows()}


# ------------------------------------------------------- Fig 1 answer ----
def fig1(m, out):
    fig = plt.figure(figsize=(16.5, 6.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.12,
                          left=0.02, right=0.98, top=0.88, bottom=0.16)

    ax = fig.add_subplot(gs[0])
    ins = _china(ax)
    d = m.assign(state=c14.state(m, 'water_stressed'))
    for s in ['neither', 'storage only', 'water only', 'both']:
        e = d[d['state'] == s]
        gw = e['cap_MW'].sum() / 1e3
        _style.map_scatter(ax, ins, e['lon'], e['lat'], s=_style.cap_size(e['cap_MW'], SIZE_K),
                           color=STATE[s], alpha=0.8, edgecolors='none',
                           label=f'{s} ({gw:.0f} GW)')
    ax.legend(title='Binding constraint', fontsize=12, title_fontsize=12,
              loc='lower left', markerscale=1.8, frameon=False)
    ax.set_title('Where CCS on coal power runs into water or storage limits',
                 fontsize=TITLE)
    _style.panel_label(ax, 'a', fontsize=20)

    ax = fig.add_subplot(gs[1])
    p = _plans()
    A, B, Cc = (p[(C.MAIN_RADIUS, k)]['max_Mt_avoided'] / 1e3 for k in 'ABC')
    D = p[(C.MAIN_RADIUS, 'D')]['max_Mt_avoided'] / 1e3
    D5 = p[(500, 'D')]['max_Mt_avoided'] / 1e3
    steps = [('Technical\npotential', 0, A, GREY),
             ('No injection\nwithin 250 km', B, A, STORAGE),
             ('Water-\nstressed', Cc, B, WATER),
             ('Deliverable', 0, Cc, OK),
             ('+ water-saving\ntechnology', Cc, D, _style.OK_L),
             ('+ 500 km\npipelines', D, D5, _style.OK_L)]
    _band(ax)
    for i, (lab, lo, hi, col) in enumerate(steps):
        ax.bar(i, hi - lo, bottom=lo, color=col, width=0.62, edgecolor='k', lw=0.5)
        v = hi - lo if lo == 0 else (hi - lo) * (-1 if col in (STORAGE, WATER) else 1)
        txt = f'{v:.2f}' if lo == 0 else f'{v:+.2f}'
        ax.text(i, hi + 0.06, txt, ha='center', va='bottom', fontsize=13,
                fontweight='bold' if lab == 'Deliverable' else 'normal')
        if i < len(steps) - 1:
            nxt = steps[i + 1]
            level = hi if col not in (STORAGE, WATER) else lo
            if nxt[3] == OK:
                level = Cc
            ax.plot([i + 0.31, i + 0.69], [level, level], color='k', lw=0.7, ls=':')
    ax.set_xticks(range(len(steps)))
    ax.set_xticklabels([s[0] for s in steps], fontsize=12.5)
    ax.set_xlim(-0.5, len(steps) - 0.5)
    ax.set_ylim(0, A * 1.12)
    ax.set_ylabel('Net CO$_2$ avoided (Gt/yr)', fontsize=16)
    ax.text(5, 0.62, '0.7-1.0 Gt\ntarget', ha='center', va='top',
            fontsize=11.5, color='#555555')
    ax.set_title('Water removes more abatement than storage does',
                 fontsize=TITLE)
    _style.panel_label(ax, 'b', fontsize=20)
    _style.save(fig, out)
    return pd.DataFrame([{'step': s[0].replace('\n', ' '), 'from_Gt': s[1],
                          'to_Gt': s[2]} for s in steps])


# ------------------------------------------- Fig 2 the capture nexus ----
SRC_LABEL = {'Coal, integrated (today)': 'Coal, steam\nextraction (today)',
             'Natural gas': 'Gas boiler\n+ gas power',
             'Grid power': 'Provincial grid,\nelectrode boiler',
             'Wind power': 'Wind power,\nelectrode boiler',
             'Solar PV': 'Solar PV,\nelectrode boiler',
             'Wind power + heat pump': 'Wind power,\nheat pump',
             'Solar PV + heat pump': 'Solar PV,\nheat pump',
             'Biomass': 'Biomass boiler\n+ biomass power'}


def fig2(m, out, last='deliverable'):
    from matplotlib.transforms import blended_transform_factory as blended
    """last='stored' replaces the deliverable-abatement panel (withdrawal-based
    stress test of the v1 storyline) by the CO2 to store (v2 storyline)."""
    d = c16.loop(m)
    rd = c16.rounds(d, m)
    es, allc = c16.energy_range(d, m)
    g = allc.groupby('source')['captured_Gt']
    es['captured_Gt_lo'] = es['source'].map(g.min())
    es['captured_Gt_hi'] = es['source'].map(g.max())
    ratio = (allc['captured_Gt'] / allc['avoided_Gt']).groupby(allc['source'])
    es['stored_per_avoided'] = es['captured_Gt'] / es['avoided_Gt']
    es['stored_per_avoided_lo'] = es['source'].map(ratio.min())
    es['stored_per_avoided_hi'] = es['source'].map(ratio.max())
    wc = c16.water_cases(d, m)
    fig = plt.figure(figsize=(21, 14.5))
    outer = fig.add_gridspec(2, 1, height_ratios=[0.6, 1.45], hspace=0.7 if last == 'stored' else 0.62,
                             left=0.13, right=0.965, top=0.93, bottom=0.09)

    # (a) the closed loop when the plant powers its own capture -------------
    ax = fig.add_subplot(outer[0])
    c = C.CAPTURE_RATE
    r = rd['captured_t_per_t_E0'].values
    F = wc.set_index('case').loc['IECM', 'coal_burned_x']
    v2 = last == 'stored'
    L1, L2, L3 = (('captured: CO$_2$ of baseline coal', 'captured: CO$_2$ of extra coal for capture',
                   'captured: CO$_2$ of coal burned to capture that CO$_2$, and so on') if v2 else
                  ('captured, own flue gas', 'captured, extra coal (round 1)', 'captured, rounds 2+'))
    rows = [('Capture energy\nfrom outside', [(c, '#2F5D9E', L1)],
             1 - c),
            ('Capture energy from\nthe plant itself', [(r[0], '#2F5D9E', None),
                                         (r[1], '#4292c6', L2),
                                         (r[2:].sum(), '#9ecae1', L3)],
             (1 - c) * F)]
    # spread across plants: 1st-99th percentiles of the IECM fuel multiplier,
    # weighted by baseline emissions
    def wq(x, wt, q):
        o = np.argsort(x.values); x, wt = x.values[o], wt.values[o]
        cw = (np.cumsum(wt) - 0.5 * wt) / wt.sum()
        return float(np.interp(q, cw, x))
    wE = m['co2_Mt_yr']
    F_set = [wq(d["F_IECM"], wE, 0.01), wq(d["F_IECM"], wE, 0.99)]
    F_lo, F_hi = min(F_set), max(F_set)
    for y, (lab, parts, resid) in enumerate(rows):
        left = 0.0
        for v, col, l in parts:
            ax.barh(y, v, left=left, color=col, edgecolor='k', lw=0.5, height=0.55,
                    label=l)
            left += v
        ax.barh(y, resid, left=left, color='#d9d9d9', edgecolor='k', lw=0.5,
                height=0.55, label='emitted' if y == 0 else None)
        cap = sum(v for v, _, _ in parts)
        end = left + resid
        if y == 1:
            ax.errorbar(end, y, xerr=[[end - F_lo], [F_hi - end]], fmt='none',
                        ecolor=_style.INK, elinewidth=1.6, capsize=0, zorder=5,
                        label=('range across plants (1st-99th percentile)' if v2 else
                               'range: 1st-99th percentile across plants'))
            r = lambda F: c * F / (1 - (1 - c) * F)
            av = lambda F: 1 - (1 - c) * F
            txt = (f'captured {cap:.2f} t ({c * F_lo:.2f}-{c * F_hi:.2f}), '
                   f'avoided {1 - resid:.2f} t ({av(F_hi):.2f}-{av(F_lo):.2f})\n'
                   f'->  {cap / (1 - resid):.2f} t captured per t avoided ({r(F_lo):.2f}-{r(F_hi):.2f})')
            if v2:
                txt = (f'{cap / (1 - resid):.2f} t captured per t avoided\n'
                       f'(range across plants {r(F_lo):.2f}-{r(F_hi):.2f})')
            x_txt = F_hi + 0.03
        else:
            txt = (f'captured {cap:.2f} t, avoided {1 - resid:.2f} t  '
                   f'->  {cap / (1 - resid):.2f} t captured per t avoided')
            if v2:
                txt = f'{cap / (1 - resid):.2f} t captured per t avoided'
            x_txt = end + 0.02
        ax.text(x_txt, y, txt, va='center', fontsize=12.5, linespacing=1.4)
    ax.axvline(1.0, color='k', ls='--', lw=1.0, label='baseline emissions')
    ax.set_yticks([0, 1])
    ax.set_yticklabels([x[0] for x in rows], fontsize=13)
    ax.set_ylim(1.6, -0.6)
    ax.set_xlim(0, 2.75)
    ax.set_xticks([0, 0.5, 1.0, 1.5])
    ax.set_xlabel('CO$_2$ generated per t of baseline emissions (t)', fontsize=15)
    if v2:
        hl = dict(zip(*ax.get_legend_handles_labels()[::-1]))
        order = [L1, L2, L3, 'emitted', 'baseline emissions', 'range across plants (1st-99th percentile)']
        ax.legend([hl[k] for k in order], order, fontsize=11.5, loc='upper center',
                  bbox_to_anchor=(0.49, -0.28), bbox_transform=blended(fig.transFigure, ax.transAxes),
                  ncol=3, frameon=False, columnspacing=1.4)
    else:
        ax.legend(fontsize=11.5, loc='upper center', bbox_to_anchor=(0.5, -0.3), ncol=6,
                  frameon=False, columnspacing=1.4)
    if not v2:                              # v2: no panel titles
        ax.set_title(f'The coal loop: powering capture burns {100 * (F - 1):.0f}% more coal, '
                     'which must be captured too', fontsize=TITLE)
    LAB_X = 0.025                           # panel labels share one figure x (left-aligned)
    if v2:
        ax.text(LAB_X, 1.02, 'a', transform=blended(fig.transFigure, ax.transAxes), fontsize=20,
                fontweight='bold', va='bottom', ha='left')
    else:
        _style.panel_label(ax, 'a', fontsize=20, x=-0.12)

    # (b) where the capture energy comes from: carbon, energy, water, outcome
    inner = outer[1].subgridspec(1, 6, wspace=0.12)
    y = np.arange(len(es))
    lab = [SRC_LABEL[s] for s in es['source']]
    EB = dict(fmt='none', ecolor=_style.INK, elinewidth=1.6, capsize=0, zorder=4)

    def whisk(ax, v, lo, hi):
        ax.errorbar(v, y, xerr=[v - lo, hi - v], **EB)
    cols = [('Net CO$_2$ avoided\n(Gt/yr)', _style.NEUTRAL),
            ('Extra energy for capture\n(EJ/yr; electricity rows in TWh)', '#DDAA33'),
            ('Water withdrawn\n(10$^8$ m$^3$/yr)', WATER),
            ('Water consumed\n(10$^8$ m$^3$/yr)', WATER),
            ('Energy purchase cost\n(USD/t CO$_2$ avoided)', '#2F5D9E'),
            ('Deliverable abatement\n(Gt/yr; band = 0.7-1.0 Gt target)', OK) if last == 'deliverable'
            else ('Water consumed per t\nCO$_2$ avoided (m$^3$/t)', '#4F7A7A')]
    axes = []
    for j, (title, col) in enumerate(cols):
        ax = fig.add_subplot(inner[j], sharey=axes[0] if axes else None)
        axes.append(ax)
        if j == 0:
            v = es['avoided_Gt']
            ax.barh(y, v, color=col, height=0.6)
            whisk(ax, v, es['avoided_Gt_lo'], es['avoided_Gt_hi'])
            for yi, vi, h in zip(y, v, es['avoided_Gt_hi']):
                ax.text(h + 0.08, yi, f'{vi:.2f}', va='center', fontsize=12)
            ax.set_xlim(min(0, es['avoided_Gt_lo'].min() * 1.15), es['avoided_Gt_hi'].max() * 1.32)
            if es['avoided_Gt_lo'].min() < 0:
                ax.axvline(0, color=_style.INK, lw=0.8)
        elif j == 1:
            k = np.where(es['energy_unit'] == 'TWh power', 0.0036, 1.0)
            ej = es['energy'] * k
            ax.barh(y, ej, color=col, height=0.6)
            whisk(ax, ej, es['energy_lo'] * k, es['energy_hi'] * k)
            for yi, vi, u, e, h in zip(y, ej, es['energy_unit'], es['energy'],
                                       es['energy_hi'] * k):
                txt = f'{e:,.0f} TWh' if u == 'TWh power' else f'{vi:.1f} {u}'.replace('biomass', 'bio')
                ax.text(h + 0.4, yi, txt, va='center', fontsize=11.5)
            ax.set_xlim(0, (es['energy_hi'] * k).max() * 2.3)
        elif j in (2, 3):
            kind = 'withdrawal' if j == 2 else 'consumption'
            tk = 'total_withdrawal' if j == 2 else 'total_water'
            unit = es[f'unit_{kind}_1e8m3']
            plant = es[f'local_{kind}_1e8m3'] - unit
            off = es[f'offsite_{kind}_1e8m3']
            ax.barh(y, unit, color=col, height=0.6, label='capture unit (local)')
            ax.barh(y, plant, left=unit, color='#F2B8A2', height=0.6,
                    label='energy supply, local')
            ax.barh(y, off, left=unit + plant, color='white', edgecolor=col,
                    hatch='///', height=0.6, lw=0.8, label='energy supply, elsewhere')
            tot = unit + plant + off
            whisk(ax, tot, es[f'{tk}_lo'], es[f'{tk}_hi'])
            for yi, t, h in zip(y, tot, es[f'{tk}_hi']):
                ax.text(h + es[f'{tk}_hi'].max() * 0.02, yi, f'{t:.0f}', va='center', fontsize=12)
            ax.set_xlim(0, es[f'{tk}_hi'].max() * 1.3)
            if j == 2:
                hs, ls = ax.get_legend_handles_labels()
                rng = Line2D([], [], color=_style.INK, lw=1.6)
                xtra_h, xtra_l = [], []
                if last == 'stored':
                    xtra_h = [rng]
                    xtra_l = ['range across plants, 5th-95th percentile (last column)']
                fig.legend(hs + [rng] + xtra_h, ls + ['range: low- to high-energy scenario '
                                             '(capture energy x0.75 to x1.25)'] + xtra_l,
                           fontsize=11.5, loc='upper center',
                           bbox_to_anchor=(0.49 if last == 'stored' else 0.555, 0.045),
                           ncol=3 if last == 'stored' else 4, frameon=False, columnspacing=1.6)
        elif j == 4:
            v = es['energy_cost_usd_per_t_avoided']
            lo, hi = es['energy_cost_usd_per_t_avoided_lo'], es['energy_cost_usd_per_t_avoided_hi']
            L = 380.0                       # axis cap; longer whiskers are cut
            lo = lo.fillna(v)
            hc = hi.clip(upper=L * 0.85)
            ax.barh(y, v, color=col, height=0.6)
            whisk(ax, v, lo, hc)
            for yi, vi, h, hf in zip(y, v, hc, hi):
                cut = hf > h + 1e-9
                ax.text(h + (9.0 if cut else 2.0), yi, f'{vi:.0f}' + (f' (to {hf:.0f})' if cut else ''),
                        va='center', fontsize=12)
                if cut:
                    ax.plot(h, yi, marker='>', color=_style.INK, ms=7, zorder=5)
            ax.set_xlim(0, L)
        elif last == 'stored':
            # bar: fleet total; whisker: spread across plants (5th-95th percentile)
            v = es['total_consumption_m3_per_t_avoided']
            lo, hi = es['total_consumption_m3_per_t_avoided_p5'], es['total_consumption_m3_per_t_avoided_p95']
            ax.barh(y, v, color='#6F9A9A', height=0.6)
            ax.errorbar(v, y, xerr=[v - lo, hi - v], **EB)
            for yi, vi, h in zip(y, v, hi):
                ax.text(h + 0.12, yi, f'{vi:.1f}', va='center', fontsize=12)
            ax.set_xlim(0, hi.max() * 1.35)
        else:
            _band(ax, 'x', label=False)
            v = es['deliverable_Gt']
            ax.barh(y, v, color=col, height=0.6)
            whisk(ax, v, es['deliverable_Gt_lo'], es['deliverable_Gt_hi'])
            for yi, vi, h in zip(y, v, es['deliverable_Gt_hi']):
                ax.text(h + 0.04, yi, f'{vi:.2f}', va='center', fontsize=12,
                        fontweight='bold')
            ax.set_xlim(min(0, es['deliverable_Gt_lo'].min() * 1.3), 1.38)
            ax.set_xticks([0, 0.5, 1.0])
            if es['deliverable_Gt_lo'].min() < 0:
                ax.axvline(0, color=_style.INK, lw=0.8)
        ax.set_title(title, fontsize=13.5, color=col if j else '#555555')
        ax.tick_params(axis='x', labelsize=12)
        if j:
            plt.setp(ax.get_yticklabels(), visible=False)
    axes[0].set_yticks(y)
    axes[0].set_yticklabels(lab, fontsize=12.5)
    axes[0].set_ylim(len(es) - 0.5, -0.5)
    if v2:
        axes[0].text(LAB_X, 1.14, 'b', transform=blended(fig.transFigure, axes[0].transAxes), fontsize=20,
                     fontweight='bold', va='bottom', ha='left')
    else:
        axes[0].text(-0.62, 1.14, 'b', transform=axes[0].transAxes, fontsize=20,
                     fontweight='bold', va='bottom')
    if last != 'stored':
        axes[0].text(-0.5, 1.14, 'Where capture energy comes from decides who pays: '
                     'the basin, the climate, or the power system',
                     transform=axes[0].transAxes, fontsize=TITLE, va='bottom')
    _style.save(fig, out)
    return es, rd, wc


# --------------------------------------------- Fig 3 storage vs water ----
def fig3(m, out):
    sto, _ = c14.storage_reach()
    lev = pd.read_excel(C.OUTDIR + '/r2_cost_feasibility.xlsx', sheet_name='water_levers')
    tot = m['cap_MW'].sum() / 1e3
    fig = plt.figure(figsize=(17, 6.4))
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35], wspace=0.08,
                          left=0.06, right=0.99, top=0.86, bottom=0.17)

    ax = fig.add_subplot(gs[0])
    g = sto[sto['order'] == 'cost']
    ax.plot(g['radius_km'], g['short_cap_pct'], '-o', color=STORAGE, lw=2.5, ms=9)
    for _, r in g.iterrows():
        ax.text(r['radius_km'] + 22, r['short_cap_pct'] + 1.5,
                f"{r['wavg_ts_usd_t']:.0f} USD/t", ha='left', fontsize=11.5,
                color=STORAGE)
    ax.set_xlim(50, 980)
    ax.set_xticks([100, 250, 500, 800])
    ax.set_ylim(0, 80)
    ax.set_xlabel('Pipeline reach (km)', fontsize=15)
    ax.set_ylabel('Capacity constrained (% of fleet)', fontsize=16)
    ax.text(0.97, 0.97, 'labels: transport + storage\ncost, USD/t captured',
            transform=ax.transAxes, ha='right', va='top', fontsize=11,
            color='#555555')
    ax.set_title('Storage: pipelines close the gap', fontsize=TITLE)
    _style.panel_label(ax, 'a', fontsize=20)

    ax = fig.add_subplot(gs[1], sharey=ax)
    keys = ['solved by low-water capture', 'solved by air cooling']
    pct = lambda r: [100 * r['stressed_GW'] / tot,
                     100 * (r['stressed_GW'] - r[f'{keys[0]} | GW']) / tot,
                     100 * (r['stressed_GW'] - r[f'{keys[0]} | GW'] - r[f'{keys[1]} | GW']) / tot]
    allp = np.array([pct(r) for _, r in lev.iterrows()])
    main = np.array(pct(lev.iloc[int(np.argmin(np.abs(lev['EFR'] - C.EFR)))]))
    x = np.arange(3)
    ax.fill_between(x, allp.min(0), allp.max(0), color=WATER, alpha=0.15, lw=0,
                    label='env. flow reserve 20-80%')
    ax.plot(x, main, '-o', color=WATER, lw=2.5, ms=9,
            label=f'env. flow reserve {C.EFR:.0%}')
    for xi, v in zip(x, main):
        ax.text(xi, v + 3.5, f'{v:.0f}%', ha='center', fontsize=12, color=WATER)
    ax.set_xticks(x)
    ax.set_xticklabels(['After CCS', '+ low-water\ncapture', '+ air\ncooling'],
                       fontsize=13)
    ax.set_xlim(-0.35, 2.35)
    plt.setp(ax.get_yticklabels(), visible=False)
    r50 = lev.iloc[int(np.argmin(np.abs(lev['EFR'] - C.EFR)))]
    ax.text(0.97, 0.05,
            f"Still stressed after both: {r50['no water left (A1<=0) | GW']:.0f} GW in\n"
            f"basins with no water left + {r50['location-locked | GW']:.0f} GW location-locked",
            transform=ax.transAxes, ha='right', va='bottom', fontsize=11.5)
    ax.legend(fontsize=11.5, loc='upper right', frameon=False)
    ax.set_title('Water: technology barely helps', fontsize=TITLE)
    _style.panel_label(ax, 'b', fontsize=20)

    ax = fig.add_subplot(gs[2])
    ins = _china(ax)
    cls, _ = c14.water_levers(m, f'EFR{int(round(C.EFR * 100)):02d}')
    col = {'not stressed': _style.GREY_L, 'solved by low-water capture': OK,
           'solved by air cooling': OK, 'location-locked': '#F0A35E',
           'no water left (A1<=0)': '#B33A2B'}
    lab = {'not stressed': 'not water-stressed',
           'solved by low-water capture': 'solved by technology',
           'location-locked': 'location-locked',
           'no water left (A1<=0)': 'no water left in basin'}
    for k in ['not stressed', 'solved by low-water capture', 'solved by air cooling',
              'location-locked', 'no water left (A1<=0)']:
        e = m[cls == k]
        _style.map_scatter(ax, ins, e['lon'], e['lat'], s=_style.cap_size(e['cap_MW'], SIZE_K),
                           color=col[k], alpha=0.85, edgecolors='none',
                           label=lab.get(k, '_nolegend_'))
    h, l = ax.get_legend_handles_labels()
    keep = [(a, b) for a, b in zip(h, l) if b and not b.startswith('_')]
    ax.legend(*zip(*keep), fontsize=11.5, loc='lower left', markerscale=1.8, bbox_to_anchor=(0.0, 0.0),
              frameon=False)
    ax.set_title('Where water cannot be engineered away', fontsize=TITLE)
    _style.panel_label(ax, 'c', fontsize=20)
    _style.save(fig, out)
    return g, lev


# ------------------------------------------------ Fig 4 air cooling ----
def fig4(m, out):
    cb, lev, extra = c15.clawback(m)
    pc = c15.plant_clawback(m)
    fig = plt.figure(figsize=(15.5, 6.6))
    gs = fig.add_gridspec(1, 2, wspace=0.3, left=0.08, right=0.98, top=0.88,
                          bottom=0.16)

    ax = fig.add_subplot(gs[0])
    for k in ['DAC', 'IAC']:
        e = pc[pc['cool'] == k]
        ax.scatter(e['saved_Mm3'], e['added_Mm3'], s=np.clip(e['cap_MW'], 50, None) * 0.04,
                   color=C.COOL_COLOR[k], alpha=0.75, edgecolors='k', linewidths=0.2,
                   label=C.COOL_LONG[k])
    lim = [0.05, pc[['saved_Mm3', 'added_Mm3']].max().max() * 1.6]
    ax.fill_between(lim, lim, [lim[1]] * 2, color=WATER, alpha=0.06, lw=0)
    ax.plot(lim, lim, 'k--', lw=1.0)
    ax.text(lim[1] * 0.5, lim[1] * 0.3, '1:1', fontsize=12)
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlim(*lim); ax.set_ylim(*lim)
    c0 = cb.iloc[0]
    ax.text(0.97, 0.05,
            f"Fleet: {c0['saved_by_air_1e8m3']:.1f} saved, "
            f"{c0['added_by_CCS_1e8m3']:.1f} added (10$^8$ m$^3$/yr)\n"
            f"added / saved = {c0['clawback_pct']:.0f}% "
            f"(withdrawal basis {cb.iloc[1]['clawback_pct']:.0f}%)",
            transform=ax.transAxes, ha='right', va='bottom', fontsize=12.5)
    ax.set_xlabel('Water saved by air cooling vs wet cooling\n(consumption, million m$^3$/yr)',
                  fontsize=14)
    ax.set_ylabel('Water added by CCS\n(consumption, million m$^3$/yr)', fontsize=15)
    ax.legend(fontsize=12, loc='upper left', frameon=False, markerscale=1.2)
    _style.size_legend(ax, values=(300, 1000, 3000), loc='upper left',
                       bbox=(0.0, 0.84), fontsize=11.5,
                       size_fn=lambda v: np.clip(v, 50, None) * 0.04)
    over = c15.cap_share(pc, pc['added_Mm3'] > pc['saved_Mm3'])
    ax.set_title(f'{over:.0f}% of air-cooled capacity gives back more than it saved',
                 fontsize=TITLE)
    _style.panel_label(ax, 'a', fontsize=20)

    ax = fig.add_subplot(gs[1])
    lv = lev.set_index('cool').reindex(C.COOL_ORDER)
    cl0 = lv.loc['CL', 'consumption_base_m3_per_MWh']
    ax.axhline(cl0, color='k', ls='--', lw=1.0)
    ax.text(3.62, cl0 - 0.08, 'closed-loop wet,\nbefore CCS', fontsize=11.5, va='top', ha='center')
    for i, (k, r) in enumerate(lv.iterrows()):
        b0, b1 = r['consumption_base_m3_per_MWh'], r['consumption_m3_per_MWh']
        ax.annotate('', xy=(i, b1), xytext=(i, b0),
                    arrowprops=dict(arrowstyle='-|>', color=C.COOL_COLOR[k], lw=2.5,
                                    mutation_scale=18))
        ax.plot(i, b0, 'o', mfc='white', mec=C.COOL_COLOR[k], ms=11, mew=2.5)
        ax.text(i + 0.12, b1, f'{b1:.1f}', va='center', fontsize=12)
    ax.plot([], [], 'o', mfc='white', mec='k', ms=11, mew=2.5, label='before CCS')
    ax.plot([], [], marker=r'$\uparrow$', ls='', color='k', ms=14, label='after CCS (arrow tip)')
    ax.legend(fontsize=12, loc='upper center', frameon=False)
    ax.set_xticks(range(len(lv)))
    COOL_TICK = {'CL': 'Closed-loop\nwet', 'OT': 'Once-through\nfreshwater',
                 'DAC': 'Direct\nair', 'IAC': 'Indirect\nair', 'SEA': 'Seawater\nonce-through'}
    ax.set_xticklabels([COOL_TICK[k] for k in lv.index], fontsize=13)
    ax.set_xlim(-0.5, len(lv) - 0.4)
    ax.set_ylim(0, lv['consumption_m3_per_MWh'].max() * 1.15)
    ax.set_ylabel('Water consumption, median (m$^3$/MWh)', fontsize=15)
    r0 = cl0 / cb.loc[cb['basis'] == 'consumption', 'air_base_median_m3_MWh'].iloc[0]
    r1 = lv.loc['CL', 'consumption_m3_per_MWh'] / extra['air_ccs_consumption_median'].iloc[0]
    ax.text(0.97, 0.97, f'wet / air-cooled gap\n{r0:.1f}x  ->  {r1:.1f}x',
            transform=ax.transAxes, ha='right', va='top', fontsize=13)
    ax.set_title('After CCS, air-cooled plants use more than wet ones did',
                 fontsize=TITLE)
    _style.panel_label(ax, 'b', fontsize=20)
    _style.save(fig, out)
    return cb, lev


# -------------------------------------------------- Fig 5 clusters ----
def fig5(m, out):
    cl, _ = c15.cluster(m)
    qs = c15.quartile_states(m)
    fig = plt.figure(figsize=(15.5, 6.6))
    gs = fig.add_gridspec(1, 2, wspace=0.28, left=0.07, right=0.98, top=0.88,
                          bottom=0.27)
    x = np.arange(len(cl))
    ticks = [f'{q}\n{v:.0f} Mt' for q, v in
             zip(cl['density_quartile'], cl['median_CO2_within_100km_Mt'])]

    ax = fig.add_subplot(gs[0])
    # end labels, nudged where two lines meet
    for col, c, ls, lab, dl, dr in [
            ('storage_ok_shared_injection_pct', STORAGE, '-', 'Injection-feasible (sinks shared, 250 km)', 0, 0),
            ('water_stressed_plant_pct', WATER, '-', 'Water-stressed', 2.5, 0),
            ('deliverable_pct', OK, '-', 'Deliverable (neither binds)', -2.5, 0),
            ('storage_ok_exclusive_pct', GREY, '--', 'Injection-feasible (each plant only its own Thiessen cell)', None, None)]:
        ax.plot(x, cl[col], ls, marker='o', color=c, lw=2.5, ms=8, label=lab)
        if dl is None:
            continue
        ax.text(x[-1] + 0.1, cl[col].iloc[-1] + dr, f'{cl[col].iloc[-1]:.0f}%',
                va='center', fontsize=12, color=c)
        ax.text(x[0] - 0.1, cl[col].iloc[0] + dl, f'{cl[col].iloc[0]:.0f}%',
                va='center', ha='right', fontsize=12, color=c)
    ax.set_xticks(x)
    ax.set_xticklabels(ticks, fontsize=12.5)
    ax.set_xlim(-0.55, len(cl) - 0.45)
    ax.set_ylim(0, 100)
    ax.set_xlabel('Local CO$_2$ density: emitted within 100 km\n(quartile; tick = quartile median)', fontsize=14)
    ax.set_ylabel('Share of the quartile\'s capacity (%)', fontsize=16)
    ax.legend(fontsize=11.5, loc='upper center', bbox_to_anchor=(0.5, -0.25),
              ncol=2, frameon=False)
    ax.set_title('Clusters ease storage but concentrate water demand',
                 fontsize=TITLE)
    _style.panel_label(ax, 'a', fontsize=20)

    ax = fig.add_subplot(gs[1])
    bottom = np.zeros(len(qs))
    for s in ['neither', 'storage only', 'water only', 'both']:
        v = qs[s].values / 1e3
        ax.bar(x, v, 0.6, bottom=bottom, color=STATE[s], edgecolor='k', lw=0.5,
               label=s)
        bottom += v
    for i, (tot, ok) in enumerate(zip(bottom, qs['neither'].values / 1e3)):
        ax.text(i, tot + 0.02, f'{ok:.2f} of {tot:.2f} Gt\ndeliverable', ha='center',
                va='bottom', fontsize=12)
    ax.set_xticks(x)
    ax.set_xticklabels(ticks, fontsize=12.5)
    ax.set_ylim(0, bottom.max() * 1.15)
    ax.set_xlabel('Local CO$_2$ density: emitted within 100 km\n(quartile; tick = quartile median)', fontsize=14)
    ax.set_ylabel('Net CO$_2$ avoided (Gt/yr)', fontsize=16)
    ax.legend(title='Constraint binding', fontsize=11.5, title_fontsize=11.5,
              loc='upper center', bbox_to_anchor=(0.5, -0.25), ncol=4,
              frameon=False)
    ax.set_title('The densest quartile holds the most potential, delivers least',
                 fontsize=TITLE)
    _style.panel_label(ax, 'b', fontsize=20)
    _style.save(fig, out)
    return cl, qs


# ----------------------------------------------------- Fig 6 cost ----
def fig6(m, out):
    _, curves = c14.plans(m)
    comp = pd.read_excel(C.OUTDIR + '/r2_cost_feasibility.xlsx', sheet_name='cheap_set')
    p = _plans()
    fig = plt.figure(figsize=(15.5, 6.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.42, left=0.07,
                          right=0.98, top=0.88, bottom=0.27)

    ax = fig.add_subplot(gs[0])
    _band(ax, 'x')
    sty = {'A cost only': (GREY, '-', 'Capture cost only'),
           'B + storage': (STORAGE, '-', '+ storage (full chain)'),
           'C + water': (WATER, '-', '+ water'),
           'D + water levers': (WATER, '--', '+ water, with water-saving technology')}
    for k, cv in curves.items():
        col, ls, lab = sty[k]
        ax.step(cv['cum_Mt'] / 1e3, cv['cost'], where='pre', color=col, ls=ls,
                lw=2.2, label=f"{lab} ({cv['cum_Mt'].iloc[-1] / 1e3:.2f} Gt)")
    c7 = comp.iloc[0]
    ax.annotate(f"cheapest {c7['first_Mt_avoided'] / 1e3:.1f} Gt:\n"
                f"{c7['water_constrained_pct']:.0f}% water-stressed,\n"
                f"{c7['air_cooled_pct']:.0f}% air-cooled",
                xy=(0.7, curves['A cost only'].pipe(
                    lambda c: c.loc[c['cum_Mt'] >= 700, 'cost'].iloc[0])),
                xytext=(1.6, 15), fontsize=12,
                arrowprops=dict(arrowstyle='->', color='k', lw=0.8))
    ax.set_xlim(0, m['avoided_Mt'].sum() / 1e3 * 1.02)
    ax.set_ylim(0, 100)
    ax.set_xlabel('Cumulative net CO$_2$ avoided (Gt/yr)', fontsize=15)
    ax.set_ylabel('Marginal cost (USD/t avoided)', fontsize=16)
    ax.legend(fontsize=11.5, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False)
    ax.set_title(f'Each constraint shifts the supply curve ({C.MAIN_RADIUS} km pipelines)',
                 fontsize=TITLE)
    _style.panel_label(ax, 'a', fontsize=20)

    ax = fig.add_subplot(gs[1])
    rows = [('Capture cost only', p[(C.MAIN_RADIUS, 'A')]),
            ('+ storage', p[(C.MAIN_RADIUS, 'B')]),
            ('+ water', p[(C.MAIN_RADIUS, 'C')]),
            ('+ water, technology', p[(C.MAIN_RADIUS, 'D')]),
            ('+ water, 500 km', p[(500, 'C')]),
            ('+ water, technology, 500 km', p[(500, 'D')])]
    t_lo, t_hi = C.TARGET_BAND
    for i, (lab, r) in enumerate(rows):
        a, b = r[f'average_usd_t@{t_lo}'], r[f'average_usd_t@{t_hi}']
        if np.isfinite(b):
            ax.plot([a, b], [i, i], color='#bbbbbb', lw=3, zorder=1)
            ax.plot(b, i, 'o', color='k', ms=10, zorder=3)
            ax.text(b + 2, i, f'{b:.0f}', va='center', fontsize=12)
        else:
            ax.text(a + 2.5, i, '1.0 Gt out of reach', va='center', fontsize=12,
                    color=WATER)
        ax.plot(a, i, 'o', mfc='white', mec='k', mew=1.8, ms=10, zorder=3)
    ax.plot([], [], 'o', mfc='white', mec='k', mew=1.8, ms=10, label='to 0.7 Gt')
    ax.plot([], [], 'o', color='k', ms=10, label='to 1.0 Gt')
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=13)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xlim(20, 85)
    ax.set_xlabel('Average cost (USD/t avoided)', fontsize=15)
    ax.legend(fontsize=12, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False)
    ax.set_title('Reaching 1 Gt costs nearly twice the capture-only price',
                 fontsize=TITLE)
    _style.panel_label(ax, 'b', fontsize=20, x=-0.44)
    _style.save(fig, out)
    return comp


def main():
    m = c15.load()
    F = C.FIGDIR + '/Fig_r2_'
    t1 = fig1(m, F + '2_deliverable')
    es, rd, wc = fig2(m, F + '1_capture_energy')
    g3, lev = fig3(m, F + '3_storage_vs_water')
    cb, lv = fig4(m, F + '4_air_cooling')
    cl, qs = fig5(m, F + '5_clusters')
    comp = fig6(m, F + '6_cost')
    for name, sheets in [('2_deliverable', {'b_waterfall': t1}),
                         ('1_capture_energy', {'a_rounds': rd, 'a_cases': wc, 'b_energy_sources': es}),
                         ('3_storage_vs_water', {'a_storage': g3, 'b_c_water_levers': lev}),
                         ('4_air_cooling', {'a_clawback': cb, 'b_levelling': lv}),
                         ('5_clusters', {'a_quartiles': cl, 'b_avoided_Mt': qs.reset_index()}),
                         ('6_cost', {'a_cheap_set': comp,
                                     'b_plans': pd.read_excel(C.OUTDIR + '/r2_cost_feasibility.xlsx',
                                                              sheet_name='plans')})]:
        with pd.ExcelWriter(F + name + '.xlsx') as xw:
            for k, v in sheets.items():
                v.to_excel(xw, sheet_name=k, index=False)
    print('wrote Fig_r2_1..6')


if __name__ == '__main__':
    main()
