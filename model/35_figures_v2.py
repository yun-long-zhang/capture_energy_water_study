# -*- coding: utf-8 -*-
"""Step 35 -- main figures of the consumption-based storyline (v2).

    Fig_v2_1_energy        capture energy: the coal loop and seven energy options
    Fig_v2_2_consumption   water consumption added by capture, by cooling technology
    Fig_v2_3_eco           water left for ecosystems: cities, utilisation x retrofit
    Fig_v2_4_tradeoff      ecological reserve vs deliverable abatement
    Fig_v2_5_economics     cost of each option and the implied value of water saved

Inputs: r2_energy_options.pkl (33), r2_eco_share.xlsx (34), r2_city_water.xlsx
(32), r2_penalty_loop.xlsx (16).
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

import _r2_config as C
import _style

# v2 figures: text 2 pt larger than the Nature default (5-7 pt, panel letters 8 pt)
_style.FONT_MIN, _style.FONT_MAX, _style.PANEL_PT = 7.0, 9.0, 10.0

OUT = C.FIGDIR
CNY = C.CNY_PER_USD
OPTS = ['Coal loop', 'Natural gas', 'Grid', 'Wind + e-boiler', 'PV + e-boiler',
        'Wind + heat pump', 'PV + heat pump', 'Biomass']
LAB = {'Coal loop': 'Coal\nloop', 'Natural gas': 'Gas', 'Grid': 'Grid',
       'Wind + e-boiler': 'Wind\n+EB', 'PV + e-boiler': 'PV\n+EB',
       'Wind + heat pump': 'Wind\n+HP', 'PV + heat pump': 'PV\n+HP', 'Biomass': 'Bio-\nmass'}
BLUE, RED, ORANGE, GREEN, GREY = '#2E5E9E', '#C0503A', '#E8A33D', '#3E9C8A', '#8C8C8C'
# benchmark prices of water, CNY/m3 (see exploration_energy_choice/参数来源)
# range of observed prices (CNY/m3): lowest = national minimum average surface-water
# resource tax of the lowest tier (Cai Shui [2024] No. 28); highest = South-to-North
# Water Diversion Middle Route price for Beijing (Fa Gai Jia Ge [2014] No. 2959)
BENCH = [('Water resource tax', 0.1, 2.0), ('SNWD water price', 0.13, 2.33)]


def label(ax, t):
    ax.text(-0.02, 1.02, t, transform=ax.transAxes, fontsize=22, fontweight='bold',
            ha='right', va='bottom')


def tidy(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)


def load():
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_energy_options.pkl'))
    L, P = D['long'], D['plant']
    return L, P


# ------------------------------------------------------------------ Fig 1
def fig1(L, P):
    rounds = pd.read_excel(os.path.join(C.OUTDIR, 'r2_penalty_loop.xlsx'), 'rounds')
    f = L.groupby('option')[['captured_t', 'avoided_t', 'local_c_m3', 'off_c_m3',
                             'elec_TWh']].sum().reindex(OPTS)
    lc = L[L.option == 'Coal loop'].set_index('pid')
    lx = L[L.option == 'PV + e-boiler'].set_index('pid')
    unit = {o: (lx.local_c_m3 * (lc.captured_t / lx.captured_t)).sum() if o == 'Coal loop'
            else lx.local_c_m3.sum() for o in OPTS}
    fig, axs = plt.subplots(1, 3, figsize=(20, 6.2), gridspec_kw=dict(width_ratios=[0.8, 1.3, 1.3],
                                                                       wspace=0.32))
    ax = axs[0]
    v = rounds['captured_t_per_t_E0'].values
    bottom = 0
    cols = plt.cm.Blues(np.linspace(0.9, 0.35, len(v)))
    for i, (r, x) in enumerate(zip(rounds['round'], v)):
        ax.bar(0, x, bottom=bottom, color=cols[i], width=0.55, edgecolor='white')
        if x > 0.03:
            ax.text(0, bottom + x / 2, f'{x:.2f}', ha='center', va='center',
                    fontsize=12, color='white' if i < 2 else 'k')
        bottom += x
    ax.bar(1, 0.9, color=GREY, width=0.55)
    ax.text(0, bottom + 0.02, f'{bottom:.2f}', ha='center', va='bottom', fontsize=14)
    ax.text(1, 0.92, '0.90', ha='center', va='bottom', fontsize=14)
    ax.set_xticks([0, 1], ['Plant supplies\ncapture energy', 'External\nenergy'], fontsize=13)
    ax.text(0.33, 0.45, 'successive\nrounds of\nthe coal loop', fontsize=11, color='#444444', va='center')
    ax.set_ylabel('CO$_2$ captured per t baseline CO$_2$', fontsize=14)
    ax.set_ylim(0, 1.45)
    tidy(ax)
    label(ax, 'a')

    ax = axs[1]
    x = np.arange(len(OPTS))
    ax.bar(x - 0.2, f.captured_t / 1e9, 0.4, color=BLUE, label='CO$_2$ to store')
    ax.bar(x + 0.2, f.avoided_t / 1e9, 0.4, color=GREEN, label='Net CO$_2$ avoided')
    for i, o in enumerate(OPTS):
        if f.loc[o, 'elec_TWh'] > 0:
            ax.text(i, f.loc[o, 'captured_t'] / 1e9 + 0.12, f"{f.loc[o, 'elec_TWh']:,.0f}\nTWh",
                    ha='center', fontsize=10.5, color='#444444')
    ax.set_xticks(x, [LAB[o] for o in OPTS], fontsize=12)
    ax.set_ylabel('Gt CO$_2$ yr$^{-1}$', fontsize=14)
    ax.set_ylim(0, 6.3)
    ax.legend(frameon=False, fontsize=12, loc='upper right')
    tidy(ax)
    label(ax, 'b')

    ax = axs[2]
    u = np.array([unit[o] for o in OPTS]) / 1e8
    loc = f.local_c_m3.values / 1e8
    off = f.off_c_m3.values / 1e8
    ax.bar(x, u, 0.6, color=BLUE, label='Capture unit (local)')
    ax.bar(x, loc - u, 0.6, bottom=u, color=ORANGE, label='Energy supply, local')
    ax.bar(x, off, 0.6, bottom=loc, color='#BDBDBD', label='Energy supply, elsewhere')
    ax.set_xticks(x, [LAB[o] for o in OPTS], fontsize=12)
    ax.set_ylabel('Added water consumption (10$^8$ m$^3$ yr$^{-1}$)', fontsize=14)
    ax.legend(frameon=False, fontsize=12, loc='upper right')
    tidy(ax)
    label(ax, 'c')
    out = os.path.join(OUT, 'Fig_v2_1_energy')
    _style.save(fig, out)
    t = f.assign(capture_unit_c_m3=u * 1e8)
    t.to_excel(out + '.xlsx')


# ------------------------------------------------------------------ Fig 2
# cost of saving a m3 of local consumption by other means (USD per m3), as in the main text:
# observed water prices (water resource tax to SNWD price in Beijing), reclaimed water (pilot regions),
# and switching the source of capture energy (capacity-weighted medians by cooling, Note S10)
# observed prices from the same benchmarks as Fig. 5b,c (0.1 and 2.33 CNY m-3); reclaimed water 1.5-4.5 CNY m-3
WATER_PRICE, RECLAIMED = (BENCH[0][1] / CNY, BENCH[-1][2] / CNY), (1.5 / CNY, 4.5 / CNY)   # reclaimed: Fan and Li (2024)


def switch_medians(L, P):
    """Capacity-weighted medians of the implied value of water (USD m-3) by cooling technology,
    on the same plant population and weighting as Fig. 5b (plants for which switching costs more)."""
    info, _, _ = implied_value(bio_eq(L[L.pid.isin(P.loc[P.ts_src != 'none', 'pid'])], 0), P)
    pos = (info.dsave_m3_t > 0) & (info.dcost_usd_t > 0)
    out = {}
    for name, g in (('wet-cooled', ['CL']), ('air-cooled', ['DAC', 'IAC']), ('once-through', ['OT'])):
        sel = info.cool.isin(g) & pos
        v, w = info.loc[sel, 'iv_usd_m3'].values, info.loc[sel, 'cap_MW'].values
        o = np.argsort(v); v, w = v[o], w[o]
        out[name] = float(np.interp(0.5, (np.cumsum(w) - 0.5 * w) / w.sum(), v))
    return out


def dry_panels(fig, axa, axb, la, lb, SWITCH):
    """Fig. 2d,e: dry-cooled capture unit (step 46), water clawed back and cost per m3 saved."""
    S = pd.read_excel(os.path.join(C.OUTDIR, 'r2_dry_capture_cooling.xlsx'), 'scenarios')
    S = S[S.group != 'reference (wet capture cooling)']
    air_saving = float(pd.read_excel(os.path.join(C.OUTDIR, 'r2_dry_capture_cooling.xlsx'), 'parameters')
                       .set_index('parameter').loc['AIR_SAVING_1E8M3', 'value'])
    # (a) consumption added by capture at air-cooled plants
    ax = axa
    a = S[S.group == 'air-cooled']
    cen = a[(a.delta_energy == 0.10) & (a.dry_wet_cost_ratio == 1.9)].iloc[0]
    wet, dry = cen.added_consumption_air_ref_1e8m3, cen.added_consumption_air_1e8m3
    lo, hi = a.added_consumption_air_1e8m3.min(), a.added_consumption_air_1e8m3.max()
    ax.bar([0, 1], [wet, dry], 0.6, color=[C.COOL_COLOR['DAC'], '#8C8C8C'])
    ax.errorbar([1], [dry], yerr=[[dry - lo], [hi - dry]], color='k', capsize=6, lw=1.2)
    ax.axhline(air_saving, color='k', ls='--', lw=1.2)
    ax.text(0, max(wet, air_saving) + 0.6, f'{100 * wet / air_saving:.0f}%\nclawed back', ha='center', va='bottom',
            fontsize=12, fontweight='bold')
    ax.text(1.33, dry, f'{100 * dry / air_saving:.0f}%', ha='left', va='center', fontsize=12, fontweight='bold')
    ax.set_xticks([0, 1], ['Wet auxiliary\ntower (IECM)', 'Dry cooler'], fontsize=12)
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 30)
    ax.text(1.55, air_saving + 0.5, 'Consumption saved\nby air cooling', ha='right', va='bottom', fontsize=11)
    ax.annotate('Capture energy\n+5% to +20%', xy=(1.0, hi + 0.2), xytext=(1.0, 7.0), fontsize=10.5,
                ha='center', va='bottom', arrowprops=dict(arrowstyle='-', color='k', lw=0.8))
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    ax.set_ylabel('Consumption added by capture,\nair-cooled plants (10$^8$ m$^3$ yr$^{-1}$)', fontsize=13)
    tidy(ax)
    label(ax, la)
    # (b) cost of saving a m3 of consumption
    ax = axb
    rows = [('Observed water prices', WATER_PRICE, None, '#7FB8DA'),
            ('Reclaimed water (pilot regions)', RECLAIMED, None, '#3E9C8F')]
    for g, name in (('air-cooled', 'Dry capture cooling,\nair-cooled plants'),
                    ('all evaporative', 'Dry capture cooling,\nall evaporative plants')):
        b = S[S.group == g]
        c = b[(b.delta_energy == 0.10) & (b.dry_wet_cost_ratio == 1.9)].usd_per_m3_saved.iloc[0]
        rows.append((name, (b.usd_per_m3_saved.min(), b.usd_per_m3_saved.max()), c, '#8C8C8C'))
    rows.append(('Switching the source\nof capture energy', (min(SWITCH.values()), max(SWITCH.values())),
                 None, '#C0503A'))
    y = np.arange(len(rows))[::-1]
    src = []
    for yy, (name, (l, h), c, col) in zip(y, rows):
        ax.plot([l, h], [yy, yy], color=col, lw=9, solid_capstyle='butt')
        if c is not None:
            ax.plot([c], [yy], 'o', color='k', ms=7)
        src.append({'item': name.replace('\n', ' '), 'low_usd_m3': l, 'high_usd_m3': h, 'central_usd_m3': c})
    for (k, v), (dy, va) in zip(SWITCH.items(), ((-0.32, 'top'), (0.32, 'bottom'), (-0.32, 'top'))):
        ax.plot([v], [y[-1]], '|', color='k', ms=18, mew=1.5)
        ax.text(v, y[-1] + dy, k, ha='center', va=va, fontsize=10)
    ax.legend(handles=[Patch(color='#8C8C8C', label='Range (one parameter at a time)'),
                       Line2D([], [], color='k', marker='o', ls='', ms=7, label='Central case'),
                       Line2D([], [], color='k', marker='|', ls='', ms=14, mew=1.5,
                              label='Median by cooling technology')],
              frameon=False, fontsize=10, loc='upper right')
    ax.set_xscale('log')
    ax.set_xlim(0.01, 300)
    ax.set_xticks([0.01, 0.1, 1, 10, 100], ['0.01', '0.1', '1', '10', '100'], fontsize=12)
    ax.set_ylim(-0.9, len(rows) - 0.4)
    ax.set_yticks(y, [r[0] for r in rows], fontsize=12)
    ax.set_xlabel('Cost per m$^3$ of local consumption saved (USD)', fontsize=13)
    ax.grid(axis='x', which='major', color='#DDDDDD', lw=0.8)
    ax.set_axisbelow(True)
    tidy(ax)
    label(ax, lb)
    return wet, dry, lo, hi, air_saving, src


def fig2(L, P):
    SWITCH = switch_medians(L, P)
    lc = L[L.option == 'Coal loop'].set_index('pid')
    lx = L[L.option == 'PV + e-boiler'].set_index('pid')
    p = P.set_index('pid').loc[lc.index]
    unit = lx.local_c_m3 * (lc.captured_t / lx.captured_t)
    t = pd.DataFrame({'base': p['base_consumption_亿m3'], 'unit': unit / 1e8,
                      'energy': (lc.local_c_m3 - unit) / 1e8, 'cool': p['cool']}).groupby('cool').sum()
    t = t.reindex(C.COOL_ORDER)
    fig = plt.figure(figsize=(20, 13.4))
    gt = fig.add_gridspec(1, 3, left=0.06, right=0.98, top=0.96, bottom=0.57, wspace=0.33)
    gb = fig.add_gridspec(1, 2, left=0.06, right=0.98, top=0.45, bottom=0.06, width_ratios=[0.75, 1.6],
                          wspace=0.55)
    axs = [fig.add_subplot(gt[0, k]) for k in range(3)]
    ax = axs[0]
    x = np.arange(len(t))
    ax.bar(x, t.base, 0.6, color='#BDBDBD', label='Before capture')
    ax.bar(x, t.unit, 0.6, bottom=t.base, color=BLUE, label='+ capture unit')
    ax.bar(x, t.energy, 0.6, bottom=t.base + t.unit, color=ORANGE, label='+ capture energy (coal loop)')
    ax.set_xticks(x, t.index, fontsize=13)
    ax.set_ylabel('Water consumption (10$^8$ m$^3$ yr$^{-1}$)', fontsize=14)
    ax.legend(frameon=False, fontsize=12)
    tidy(ax)
    label(ax, 'a')

    # per plant: consumption per MWh delivered before and after capture (coal loop)
    pl = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level',
                       usecols=['pid', 'gen_MWh', 'prov_en']).set_index('pid').loc[lc.index]
    q = pd.DataFrame({'cool': p['cool'], 'cap': p['cap_MW'], 'prov': pl['prov_en'],
                      'G': pl['gen_MWh'], 'C0': p['base_consumption_亿m3'] * 1e8,
                      'dC': lc.local_c_m3})
    q['z0'] = q.C0 / q.G
    q['z1'] = (q.C0 + q.dC) / q.G
    from scipy.stats import gaussian_kde

    def wmed(v, w):
        o = np.argsort(v.values)
        cw = (np.cumsum(w.values[o]) - 0.5 * w.values[o]) / w.values.sum()
        return float(np.interp(0.5, cw, v.values[o]))

    ax = axs[1]
    rows = []
    for i, k in enumerate(C.COOL_ORDER):
        g = q[q.cool == k]
        col = C.COOL_COLOR[k]
        for side, zc, face, alpha in ((-1, 'z0', 'white', 1.0), (1, 'z1', col, 0.75)):
            v = g[zc].values
            lo, hi = np.percentile(v, [1, 99])
            yy = np.linspace(lo, hi, 200)
            dens = gaussian_kde(v)(yy) if np.ptp(v) > 1e-6 else np.ones_like(yy)
            wdt = 0.38 * dens / dens.max()
            ax.fill_betweenx(yy, i, i + side * wdt, facecolor=face, edgecolor=col, lw=1.4, alpha=alpha,
                             zorder=3)
            m = float(np.median(g[zc]))
            ax.plot([i, i + side * 0.30], [m, m], color='k', lw=1.8, zorder=4)
        rows.append(dict(cool=k, median_before=float(np.median(g.z0)), median_after=float(np.median(g.z1))))
    ax.set_xticks(range(len(C.COOL_ORDER)), C.COOL_ORDER, fontsize=13)
    ax.set_xlim(-0.6, len(C.COOL_ORDER) - 0.4)
    ax.set_ylabel('Consumption per MWh delivered (m$^3$)', fontsize=14)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor='white', edgecolor='#555555', label='Before capture (left half)'),
                       Patch(facecolor='#999999', edgecolor='#555555', label='After capture (right half)')],
              frameon=False, fontsize=11, loc='upper right')
    tidy(ax)
    label(ax, 'b')

    ax = axs[2]
    zcl = float(np.median(q.loc[q.cool == 'CL', 'z0']))       # fleet median, as Note S11
    air = q[q.cool.isin(['DAC', 'IAC'])].copy()
    air['saved'] = (zcl * air.G - air.C0) / 1e8
    air['added'] = air.dC / 1e8
    pr = air.groupby('prov').agg(saved=('saved', 'sum'), added=('added', 'sum'),
                                 GW=('cap', lambda s: s.sum() / 1e3)).sort_values('GW', ascending=False)
    mx = max(pr.saved.max(), pr.added.max()) * 1.12
    ax.plot([0, mx], [0, mx], color='#8C8C8C', ls='--', lw=1)
    ax.text(mx * 0.96, mx * 0.99, '1:1', ha='right', va='top', fontsize=11, color='#555555')
    pr['net'] = pr.added - pr.saved                    # added minus saved, 10^8 m3/yr
    vlim = float(np.ceil(pr.net.abs().max() * 4) / 4)      # diverging: blue = capture adds less than air cooling saved
    sc = ax.scatter(pr.saved, pr.added, s=pr.GW * 9, c=pr.net, cmap='RdBu_r', vmin=-vlim,
                    vmax=vlim, edgecolors='k', linewidths=0.5, zorder=3)
    cax = ax.inset_axes([0.09, 0.80, 0.30, 0.035])
    cbar = fig.colorbar(sc, cax=cax, orientation='horizontal')
    cbar.set_ticks([-vlim, 0, vlim])
    cbar.ax.tick_params(labelsize=10)
    cax.set_title('Added minus saved\n(10$^8$ m$^3$ yr$^{-1}$)', fontsize=10.5, loc='left')
    off = {'Inner Mongolia': (0, -34, 'center'), 'Xinjiang': (-12, 4, 'right'), 'Shanxi': (10, -10, 'left'),
           'Shaanxi': (-10, 4, 'right'), 'Ningxia': (10, -10, 'left'), 'Hebei': (4, 12, 'left'),
           'Gansu': (10, -10, 'left')}
    for nm, r in pr.iterrows():
        if r.GW >= 8:
            dx, dy, ha = off.get(nm, (6, -4, 'left'))
            ax.annotate(nm, (r.saved, r.added), xytext=(dx, dy), textcoords='offset points', fontsize=10.5, ha=ha)
    ax.set_xlim(0, mx)
    ax.set_ylim(0, mx)
    ax.set_xlabel('Saved by air cooling (10$^8$ m$^3$ yr$^{-1}$)', fontsize=13)
    ax.set_ylabel('Added by capture (10$^8$ m$^3$ yr$^{-1}$)', fontsize=13)
    hs = [ax.scatter([], [], s=v * 9, color='#BBBBBB', edgecolors='k', linewidths=0.5) for v in (10, 30, 60)]
    ax.legend(hs, ['10', '30', '60'], title='Air-cooled GW', frameon=False, fontsize=10, title_fontsize=10.5,
              loc='lower right', ncol=3, columnspacing=0.8, handletextpad=0.3)
    tidy(ax)
    label(ax, 'c')
    wet, dry, lo, hi, air_saving, src = dry_panels(fig, fig.add_subplot(gb[0, 0]), fig.add_subplot(gb[0, 1]),
                                                   'd', 'e', SWITCH)
    out = os.path.join(OUT, 'Fig_v2_2_consumption')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        pd.DataFrame({'case': ['wet auxiliary tower (IECM)', 'dry cooler, central', 'dry cooler, low',
                               'dry cooler, high', 'consumption saved by air cooling'],
                      'consumption_1e8m3_yr': [wet, dry, lo, hi, air_saving]}
                     ).to_excel(xw, sheet_name='d_air_cooled', index=False)
        pd.DataFrame(src).to_excel(xw, sheet_name='e_cost_per_m3', index=False)
        pd.DataFrame({'switch_median_usd_m3': SWITCH}).to_excel(xw, sheet_name='e_switch_by_cooling')
        t.to_excel(xw, sheet_name='a_by_cooling')
        pd.DataFrame(rows).to_excel(xw, sheet_name='b_medians', index=False)
        q.to_excel(xw, sheet_name='b_plants')
        pr.to_excel(xw, sheet_name='c_provinces')



CITY_EN = {  # named in Fig. 3a, with label offsets (points) and alignment
    '乌海': ('Wuhai', 0, -20, 'center'), '银川': ('Yinchuan', 6, 4, 'left'), '淮南': ('Huainan', 8, -2, 'left'),
    '昌吉': ('Changji', -8, 6, 'right'),
    '滨州': ('Binzhou', 0, 10, 'center'), '嘉峪关': ('Jiayuguan', -6, 12, 'right'), '乌兰察布': ('Ulanqab', 6, 6, 'left'),
    '朔州': ('Shuozhou', -8, -14, 'right'), '阳泉': ('Yangquan', 6, 2, 'left'), '鄂尔多斯': ('Ordos', 0, 12, 'center'),
    '榆林': ('Yulin', 8, 4, 'left')}
RISK_C = [('< 20%', '#B2182B'), ('20-50%', '#E8A33D'), ('> 50%', '#2E5E9E')]


def risk_bin(after):
    return np.where(after < 20, 0, np.where(after < 50, 1, 2))


def risk_panel(ax, E):
    """Share left before capture against the fall caused by capture (risk plane)."""
    x = 100 * E['today']
    y = E['drop_pp_coal']
    after = 100 * E['CCS coal loop']
    X = np.linspace(-5, 100, 200)
    for lo, hi, c in [(-50, 20, '#F6DCD8'), (20, 50, '#FBEFD9')]:
        ax.fill_between(X, np.clip(X - hi, -1, 30), np.clip(X - lo, -1, 30), color=c, lw=0, zorder=0)
    for v in (0, 20, 50):
        ax.plot(X, X - v, color=GREY, lw=0.8, ls='--', zorder=1)
        ax.text(v + 18.9, 18.9, f'{v}%', fontsize=11, color='#555555', ha='right', va='top')
    ax.axhline(5, color='k', lw=0.8, ls=':')
    ax.text(99, 5.2, '5 pp', fontsize=11, ha='right', va='bottom')
    k = risk_bin(after.values)
    cols = np.array([c for _, c in RISK_C])[k]
    size = lambda gw: np.sqrt(np.asarray(gw, float) * 1e3) * 1.3
    ax.scatter(x.clip(lower=-4.5), y, s=size(E['GW']), c=cols, alpha=0.8, edgecolors='#333333',
               linewidths=0.4, zorder=3)
    for cn, (en, dx, dy, ha) in CITY_EN.items():
        if cn in E.index:
            ax.annotate(en, (x[cn], y[cn]), xytext=(dx, dy), textcoords='offset points', fontsize=10.5, ha=ha)
    for lab, c in RISK_C:
        ax.scatter([], [], s=90, c=c, edgecolors='#333333', linewidths=0.4, label=lab)
    ax.legend(frameon=False, fontsize=11, loc='upper right', title='Left after\ncapture', title_fontsize=11,
              handletextpad=0.3, borderaxespad=0.3, alignment='left')
    ax.set_xlim(-5, 100)
    ax.set_ylim(-0.5, 19)
    ax.set_xlabel('Share of water left unconsumed before capture (%)', fontsize=13)
    ax.set_ylabel('Fall caused by full retrofit (pp)', fontsize=13)
    tidy(ax)

# ------------------------------------------------------------------ Fig 3
def fig3(P):
    x = pd.ExcelFile(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'))
    E = x.parse('city').set_index('city')
    S = x.parse('surface')
    xy = P.groupby('city').apply(lambda g: pd.Series({
        'lon': np.average(g.lon, weights=g.cap_MW), 'lat': np.average(g.lat, weights=g.cap_MW)}),
        include_groups=False)
    E = E.join(xy, how='inner')
    fig = plt.figure(figsize=(22, 6.8))
    # three equal panels in a row: risk plane | utilisation x retrofit | distribution
    W, H, Y = 0.245, 0.80, 0.13
    XA, XB, XC = 0.045, 0.375, 0.74
    ax = fig.add_axes([XA, Y, W, H])
    risk_panel(ax, E)
    label(ax, 'a')

    ax = fig.add_axes([XB, Y, W, H])
    S = S.assign(hours=(4330 * S.u).round())                  # fleet capacity-weighted mean today: 4,330 h
    h = S[S.energy == 'coal'].pivot(index='hours', columns='retrofit', values='GW_below_50')
    im = ax.imshow(h.values, origin='lower', aspect='auto', cmap='Reds',
                   extent=[-0.05, 1.05, h.index.min() - 217, h.index.max() + 217])
    ax.axhline(4330, color='k', ls=':', lw=1)
    ax.set_xlabel('Share of fleet capacity retrofitted', fontsize=13)
    ax.set_ylabel('Generation hours (fleet mean)', fontsize=13)
    cax = fig.add_axes([XB + W + 0.008, Y, 0.008, H])
    fig.colorbar(im, cax=cax).set_label('Capacity in cities with < 50% left (GW)', fontsize=12)
    label(ax, 'b')

    ax = fig.add_axes([XC, Y, W, H])
    for k, c, ls in [('no coal', GREY, ':'), ('today', 'k', '-'), ('CCS coal loop', RED, '-'),
                     ('CCS external', BLUE, '--')]:
        o = np.argsort(E[k].values)
        cw = np.cumsum(E.GW.values[o]) / E.GW.sum()
        ax.step(np.clip(E[k].values[o], -0.2, 1), cw * 100, where='post', color=c, ls=ls, lw=2,
                label={'no coal': 'No coal power', 'today': 'Today',
                       'CCS coal loop': 'Full CCS, coal loop', 'CCS external': 'Full CCS, external'}[k])
    ax.axvline(0.5, color=GREY, lw=0.8)
    ax.set_xlim(-0.2, 1.0)
    ax.set_xlabel('Share of water left unconsumed', fontsize=13)
    ax.set_ylabel('Cumulative share of fleet capacity (%)', fontsize=13)
    ax.legend(frameon=False, fontsize=11, loc='upper left')
    tidy(ax)
    label(ax, 'c')

    out = os.path.join(OUT, 'Fig_v2_3_eco')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        E.to_excel(xw, sheet_name='a_city')
        S.to_excel(xw, sheet_name='b_surface', index=False)


def hotspot_map(P):
    """Supplementary figure: where the prefectures of Fig. 3a lie (hotspots coloured by risk class)."""
    E = pd.read_excel(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'), 'city').set_index('city')
    xy = P.groupby('city').apply(lambda g: pd.Series({
        'lon': np.average(g.lon, weights=g.cap_MW), 'lat': np.average(g.lat, weights=g.cap_MW)}),
        include_groups=False)
    E = E.join(xy, how='inner')
    fig = plt.figure(figsize=(11, 8.2))
    ax = fig.add_axes([0.02, 0.02, 0.96, 0.96])
    ins = _style.china_map(ax, inset=True, frame=True, fill=True)
    size = lambda gw: np.sqrt(np.asarray(gw, float) * 1e3) * 1.3
    hot = E['drop_pp_coal'] > 5
    o = E[~hot]
    _style.map_scatter(ax, ins, o.lon, o.lat, s=size(o.GW) * 0.6, color='#D9D9D9', edgecolors='#9A9A9A',
                       linewidths=0.3, zorder=4)
    hh = E[hot].sort_values('GW', ascending=False)
    cols = np.array([c for _, c in RISK_C])[risk_bin(100 * hh['CCS coal loop'].values)]
    _style.map_scatter(ax, ins, hh.lon, hh.lat, s=size(hh.GW), c=list(cols), alpha=0.9, edgecolors='#333333',
                       linewidths=0.4, zorder=6)
    for cn, (en, dx, dy, ha) in CITY_EN.items():
        if cn in hh.index and cn in ('乌海', '银川', '淮南', '昌吉', '鄂尔多斯', '榆林', '嘉峪关', '朔州'):
            ax.annotate(en, (hh.lon[cn], hh.lat[cn]), xytext=(5, 3), textcoords='offset points', fontsize=10,
                        zorder=7)
    _style.size_legend(ax, values=(5, 20, 50), loc='upper left', bbox=(0.0, 1.0), fontsize=12,
                       title='Coal capacity of the prefecture (GW)', size_fn=size)
    hs = [ax.scatter([], [], s=90, c=c, edgecolors='#333333', linewidths=0.4) for _, c in RISK_C]
    hs.append(ax.scatter([], [], s=50, color='#D9D9D9', edgecolors='#9A9A9A', linewidths=0.3))
    ax.legend(hs, [f'{l} left' for l, _ in RISK_C] + ['fall < 5 pp'], loc='lower left', frameon=False,
              fontsize=11, title='Fall > 5 pp, left after capture', title_fontsize=11, handletextpad=0.3,
              borderaxespad=0.6, alignment='left')
    out = os.path.join(OUT, 'FigS_v2_hotspot_map')
    _style.save(fig, out)
    E[['lon', 'lat', 'GW', 'today', 'CCS coal loop', 'drop_pp_coal']].to_excel(out + '.xlsx')



# ------------------------------------------------------------------ Fig 4
def fig4():
    T = pd.read_excel(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'), 'tradeoff')
    mcf = os.path.join(C.OUTDIR, 'r2_validation_uncertainty.xlsx')
    B = pd.read_excel(mcf, 'mc_tradeoff') if os.path.exists(mcf) else None
    fig, axs = plt.subplots(1, 2, figsize=(17, 6.4), gridspec_kw=dict(width_ratios=[1.35, 1], wspace=0.28))
    ax = axs[0]
    ax.axhspan(0.7, 1.0, color='#E6E6E6', zorder=0)
    ax.text(1.5, 0.85, '2060 reference range for power-sector CCS', fontsize=11,
            color='#555555', ha='left', va='center', zorder=2)
    if B is not None:                       # Monte Carlo 5th-95th percentiles (step 40), 250 km
        for en, c in (('coal', RED), ('ext', BLUE)):
            b = B[B.energy == en].sort_values('phi')
            ax.fill_between(b.phi * 100, b.p5, b.p95, color=c, alpha=0.15, lw=0, zorder=1)
    for en, r, c, ls, lab in [('coal', 250, RED, '-', 'Coal loop, 250 km'),
                              ('ext', 250, BLUE, '-', 'Wind or PV, 250 km'),
                              ('coal', 500, RED, '--', 'Coal loop, 500 km'),
                              ('ext', 500, BLUE, '--', 'Wind or PV, 500 km')]:
        t = T[(T.energy == en) & (T.radius == r)].sort_values('phi')
        ax.plot(t.phi * 100, t.deliverable_Gt, color=c, ls=ls, lw=2.3, label=lab)
        if r == 250:
            ax.axhline(t.storage_only_Gt.iloc[0], color=c, ls=':', lw=1)
    ax.text(89, 2.33, 'storage limit, 250 km (dotted)', fontsize=11, color='#555555', ha='right', va='top', bbox=dict(facecolor='white', edgecolor='none', pad=1), zorder=6)
    ax.set_xlabel('Share of available water reserved for ecosystems (%)', fontsize=13)
    ax.set_ylabel('Deliverable abatement (Gt CO$_2$ yr$^{-1}$)', fontsize=13)
    ax.set_xlim(0, 90)
    ax.set_ylim(0, 3.6)
    ax.legend(frameon=False, fontsize=11.5, loc='upper right')
    tidy(ax)
    label(ax, 'a')

    ax = axs[1]
    t = T[(T.energy == 'coal') & (T.radius == 250)].set_index('phi')
    phis = [0.2, 0.5, 0.7]
    pot = t.potential_Gt.iloc[0]
    sto = t.storage_only_Gt.iloc[0]
    x = np.arange(len(phis))
    dl = np.array([t.loc[p, 'deliverable_Gt'] for p in phis])
    ax.bar(x, dl, 0.6, color=GREEN, label='Deliverable')
    if B is not None:
        b = B[B.energy == 'coal'].set_index(B[B.energy == 'coal'].phi.round(2))
        lo = np.array([b.loc[p, 'p5'] for p in phis])
        hi = np.array([b.loc[p, 'p95'] for p in phis])
        ax.errorbar(x, dl, yerr=[dl - lo, hi - dl], fmt='none', ecolor='k', elinewidth=1.4, capsize=6, zorder=5)
    af = os.path.join(C.OUTDIR, 'r2_water_storage_attribution.xlsx')
    A = pd.read_excel(af, 'A_attribution').set_index('reserve')
    ex = np.array([A.loc[p, 'lost_existing_shortage_Gt'] for p in phis])
    ad = np.array([A.loc[p, 'lost_added_by_capture_Gt'] for p in phis])
    assert np.allclose(ex + ad, sto - dl, atol=1e-6), 'attribution does not match the trade-off'
    ax.bar(x, ex, 0.6, bottom=dl, color=WATER_C, label='Lost to water: no margin before capture')
    ax.bar(x, ad, 0.6, bottom=dl + ex, color=WATER_C, alpha=0.45, hatch='//', edgecolor='white',
           label='Lost to water: capture water exceeds margin')
    ax.bar(x, pot - sto, 0.6, bottom=sto, color=STOR_C, label='Lost to storage (250 km)')
    for i, v in enumerate(dl):
        ax.text(i, v * 0.35, f'{v:.2f}', ha='center', va='center', fontsize=13, color='white')
    ax.set_xticks(x, [f'{int(p*100)}% reserved' for p in phis], fontsize=12)
    ax.set_ylabel('Net CO$_2$ avoided (Gt yr$^{-1}$)', fontsize=13)
    hs, ls = ax.get_legend_handles_labels()
    order = [0, 3, 2, 1]   # deliverable, storage / capture exceeds margin, no margin (ncol=2 fills by column)
    ax.legend([hs[i] for i in order], [ls[i] for i in order], frameon=False, fontsize=11.5,
              loc='upper center', bbox_to_anchor=(0.5, -0.1), ncol=2)
    tidy(ax)
    label(ax, 'b')
    out = os.path.join(OUT, 'Fig_v2_4_tradeoff')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        T.to_excel(xw, sheet_name='a_tradeoff', index=False)
        A.reset_index().to_excel(xw, sheet_name='b_attribution', index=False)


WATER_C, STOR_C = ORANGE, '#7FA7D1'


# ------------------------------------------------------------------ Fig 5
def bio_eq(L, pw):
    """L with biomass priced for the plants that choose it at water price pw
    (step 49); Fig. 5a keeps the whole-fleet price of step 33."""
    f = os.path.join(C.OUTDIR, 'r2_biomass_equilibrium.pkl')
    if not os.path.exists(f):
        return L
    E = pd.read_pickle(f)['choice'][pw].set_index('pid')
    B = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_biomass_supply.pkl'))['plant'].set_index('pid')
    L = L.copy()
    i = L.option == 'Biomass'
    r = (L.loc[i, 'pid'].map(E['bio_usd_gj']) / L.loc[i, 'pid'].map(B['usd_per_GJ'])).fillna(1.0).values
    e_new = L.loc[i, 'cost_energy'].values * r
    L.loc[i, 'cost_total'] = L.loc[i, 'cost_total'].values - L.loc[i, 'cost_energy'].values + e_new
    L.loc[i, 'cost_energy'] = e_new
    return L


def implied_value(L, P):
    L = L.copy()
    L['usd_t'] = L.cost_total / L.avoided_t
    L['c_t'] = L.local_c_m3 / L.avoided_t
    W = L.pivot(index='pid', columns='option', values='usd_t')
    Wc = L.pivot(index='pid', columns='option', values='c_t')
    ext = [o for o in OPTS if o != 'Coal loop']
    best = W[ext].idxmin(axis=1)
    dcost = W[ext].min(axis=1) - W['Coal loop']
    dsave = Wc['Coal loop'] - np.array([Wc.at[p, o] for p, o in best.items()])
    info = P.set_index('pid').loc[W.index, ['cool', 'cap_MW', 'province']].copy()
    info['best_ext'] = best
    info['dcost_usd_t'] = dcost
    info['dsave_m3_t'] = dsave
    info['iv_usd_m3'] = dcost / dsave
    return info, W, Wc


def fig5(L, P):
    L = L[L.pid.isin(P.loc[P.ts_src != 'none', 'pid'])]     # plants with a T&S cost
    f = L.groupby('option')[['avoided_t', 'cost_capture_nonfuel', 'cost_energy', 'cost_capex',
                             'cost_ts']].sum().reindex(OPTS)
    comp = f[['cost_capture_nonfuel', 'cost_energy', 'cost_capex', 'cost_ts']].div(f.avoided_t, axis=0)
    info, W, Wc = implied_value(bio_eq(L, 0), P)
    fig, axs = plt.subplots(1, 3, figsize=(21, 6.4), gridspec_kw=dict(width_ratios=[1.25, 1.1, 1],
                                                                       wspace=0.5))
    ax = axs[0]
    x = np.arange(len(OPTS))
    b = np.zeros(len(OPTS))
    for k, c, lab in [('cost_capture_nonfuel', '#9E9E9E', 'Capture (non-fuel)'),
                      ('cost_energy', ORANGE, 'Purchased energy / extra coal'),
                      ('cost_capex', RED, 'External energy equipment'),
                      ('cost_ts', BLUE, 'Transport and storage')]:
        ax.bar(x, comp[k], 0.62, bottom=b, color=c, label=lab)
        b += comp[k].values
    for i, v in enumerate(b):
        ax.text(i, v + 3, f'{v:.0f}', ha='center', fontsize=12)
    ax.set_xticks(x, [LAB[o] for o in OPTS], fontsize=12)
    ax.set_ylabel('Full-chain cost (USD per t CO$_2$ avoided)', fontsize=13)
    ax.set_ylim(0, 330)
    ax.legend(frameon=False, fontsize=10.5, loc='upper right', bbox_to_anchor=(1.02, 1.02))
    tidy(ax)
    label(ax, 'a')

    ax = axs[1]
    groups = ['CL', 'DAC', 'IAC', 'OT']
    sav = info.dsave_m3_t > 0
    pos = sav & (info.dcost_usd_t > 0)
    lo_p, hi_p = BENCH[0][1] / CNY, BENCH[-1][2] / CNY      # lowest and highest observed water price
    ax.axhspan(lo_p, hi_p, color='#E3F1E3', zorder=0)       # range of observed water prices
    for yv, txt in ((hi_p, f'highest (SNWD, Beijing, {BENCH[-1][2]:g} CNY m$^{{-3}}$)'),
                    (lo_p, f'lowest (water resource tax, {BENCH[0][1]:g} CNY m$^{{-3}}$)')):
        ax.plot([0.55, 4.45], [yv, yv], color='#2E7D32', lw=1.5, ls='--', zorder=2)
        ax.text(0.6, yv * 1.2, txt, fontsize=9.5, color='#2E7D32', va='bottom')
    ax.text(0.6, 0.0042, 'external energy cheaper (% of GW):', fontsize=9.5, va='bottom', color='#444444')
    rows = []
    for i, g in enumerate(groups):
        sel = (info.cool == g) & pos
        v, w = info.loc[sel, 'iv_usd_m3'].values, info.loc[sel, 'cap_MW'].values
        o = np.argsort(v); v, w = v[o], w[o]
        cw = (np.cumsum(w) - 0.5 * w) / w.sum()
        q = {k: float(np.interp(k, cw, v)) for k in (0.1, 0.25, 0.5, 0.75, 0.9)}
        x0 = i + 1
        ax.add_patch(plt.Rectangle((x0 - 0.25, q[0.25]), 0.5, q[0.75] - q[0.25],
                                   facecolor=C.COOL_COLOR[g], alpha=0.85, edgecolor='k', lw=0.8, zorder=3))
        ax.plot([x0 - 0.25, x0 + 0.25], [q[0.5]] * 2, color='k', lw=1.6, zorder=4)
        ax.plot([x0, x0], [q[0.1], q[0.25]], color='k', lw=0.8)
        ax.plot([x0, x0], [q[0.75], q[0.9]], color='k', lw=0.8)
        capg = info.loc[(info.cool == g) & sav, 'cap_MW'].sum()
        cheap = info.loc[(info.cool == g) & sav & (info.dcost_usd_t <= 0), 'cap_MW'].sum()
        ax.text(x0, q[0.9] * 1.4, f'{q[0.5]:.0f}', ha='center', fontsize=11)
        ax.text(x0, 0.0016, f'{100 * cheap / capg:.0f}%', ha='center', fontsize=10, color='#444444')
        rows.append(dict(cool=g, **{f'p{int(k*100)}': q[k] for k in q},
                         ext_cheaper_cap_pct=100 * cheap / capg))
    info.attrs['iv_summary'] = pd.DataFrame(rows)
    ax.set_yscale('log')
    ax.set_xticks(range(1, len(groups) + 1), groups, fontsize=13)
    ax.set_xlim(0.5, 4.5)
    ax.set_ylim(0.001, 1000)
    ax.set_ylabel('Implied value of local water saved\n(USD per m$^3$ consumption)', fontsize=13)
    tidy(ax)
    label(ax, 'b')

    ax = axs[2]
    rows = []
    cap = info.cap_MW
    for pw in [0, 0.25, 0.5, 1, 2, 4, 8, 16]:
        Lp = bio_eq(L, pw)
        _, Wp, _ = implied_value(Lp, P)
        ch = (Wp + pw * Wc).idxmin(axis=1)
        sel = Lp.set_index(['pid', 'option']).loc[list(zip(ch.index, ch.values))]
        rows.append(dict(pw=pw, ext_share=100 * cap[ch != 'Coal loop'].sum() / cap.sum(),
                         local_c=sel.local_c_m3.sum() / 1e8,
                         usd_t=sel.cost_total.sum() / sel.avoided_t.sum()))
    r = pd.DataFrame(rows)
    ax.plot(r.pw, r.ext_share, 'o-', color=BLUE, lw=2, label='Capacity choosing external energy (%)')
    ax.set_xscale('symlog', linthresh=0.25)
    ax.set_xlabel('Price of local water consumed (USD m$^{-3}$)', fontsize=13)
    ax.set_ylabel('Capacity choosing external energy (%)', fontsize=13, color=BLUE)
    ax2 = ax.twinx()
    ax2.plot(r.pw, r.local_c, 's--', color=ORANGE, lw=2)
    ax2.set_ylabel('Added local consumption (10$^8$ m$^3$ yr$^{-1}$)', fontsize=13, color=ORANGE)
    ax.axvspan(0.1 / CNY, 2.33 / CNY, color='#E3F1E3', zorder=0)
    for xv in (0.1 / CNY, 2.33 / CNY):
        ax.axvline(xv, color='#2E7D32', lw=1.5, ls='--', zorder=1)
    _sx = ax.xaxis.get_transform()                            # symlog: centre the label on the band as drawn
    _xm = _sx.inverted().transform([[sum(_sx.transform([[0.1 / CNY], [2.33 / CNY]]).ravel()) / 2]])[0][0]
    ax.text(_xm, 0.5, 'observed\nwater\nprices in\nChina', transform=ax.get_xaxis_transform(),
            fontsize=9, color='#2E7D32', ha='center', va='center')   # inside the shaded band, clear of both curves
    ax.spines['top'].set_visible(False)
    ax2.spines['top'].set_visible(False)
    label(ax, 'c')
    out = os.path.join(OUT, 'Fig_v2_5_economics')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        comp.to_excel(xw, sheet_name='a_cost')
        info.to_excel(xw, sheet_name='b_implied_value')
        info.attrs['iv_summary'].to_excel(xw, sheet_name='b_summary', index=False)
        r.to_excel(xw, sheet_name='c_water_price', index=False)


def fig1_classic():
    """Figure 1 of the v1 manuscript (17_main_figures.fig2) with the last panel
    showing the CO2 to store instead of the withdrawal-based deliverable abatement."""
    import importlib
    f17 = importlib.import_module('17_main_figures')
    c15 = importlib.import_module('15_unit_features')
    out = os.path.join(OUT, 'Fig_v2_1_energy')
    es, rd, wc = f17.fig2(c15.load(), out, last='stored')
    with pd.ExcelWriter(out + '.xlsx') as xw:
        rd.to_excel(xw, sheet_name='a_rounds', index=False)
        wc.drop(columns=['water_stressed_GW', 'water_stressed_cap_pct', 'deliverable_Gt'],
                errors='ignore').to_excel(xw, sheet_name='a_cases', index=False)
        es.drop(columns=[c for c in es.columns if 'deliverable' in c or 'stressed' in c or 'injection' in c],
                errors='ignore').to_excel(xw, sheet_name='b_energy_sources', index=False)


def main():
    L, P = load()
    fig1_classic()
    fig2(L, P)
    fig3(P)
    hotspot_map(P)
    fig4()
    fig5(L, P)
    print('wrote Fig_v2_1..5')


if __name__ == '__main__':
    main()
