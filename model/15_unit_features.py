# -*- coding: utf-8 -*-
"""Unit-feature mining: what the unit table says beyond "water caps CCS".

Five results, each written to its own sheet:

1. CLAWBACK.  Air cooling was mandated in the dry north to save water.  Against
   a wet-cooled (CL) counterfactual at the CL median intensity, how much of
   that saving does CCS take back?  Consumption and withdrawal both.

2. COST CONFOUND.  Coal price and operating hours are assigned per PROVINCE
   (zero within-province variance), so the fleet-wide cost ranking is mostly a
   provincial ranking.  Within provinces: is air cooling cheaper (province
   fixed effects), and what does drive capture cost (size, heat rate, steam)?

3. CLUSTER PARADOX.  Local emission density (CO2 within 100 km) against
   storage feasibility under the exclusive Thiessen rule vs shared injection
   access, and against water stress -- per plant and pooled by prefecture.

4. WATER-METRIC CHOICE.  Withdrawal- vs consumption-based water constraint:
   who is constrained (once-through plants) and how much is deliverable.

5. VINTAGE AND STEAM.  Cohort profiles (built year, capacity-weighted over
   units) and steam-parameter classes.

Inputs: plant table, unit table, and the 250 km shared-injection result via
`14_cost_feasibility.load`.

Results 1 and 3 are the two "paradoxes" of the v2 story, one figure each:
    Fig 2 (R2)  clawback, per-MWh levelling, added water per t avoided,
                province-level cost vs water stress (result 2)
    Fig 3 (R3)  map of binding constraints, storage and water feasibility
                across emission-density quartiles, avoided potential per
                quartile by binding constraint

Outputs
    outputs/r2_unit_features.xlsx
    figures/FigS_r2_air_cooling_plants.(png|pdf|xlsx)
    figures/FigS_r2_cluster_plants.(png|pdf|xlsx)
"""
import importlib
import numpy as np
import pandas as pd
from scipy import stats
from scipy.spatial import cKDTree
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

import _r2_config as C
import _style

c14 = importlib.import_module('14_cost_feasibility')

STEAM_EN = {'subcritical': 'Subcritical', '高压': 'High-P', '中压': 'Mid-P',
            '超高压': 'Ultra-high-P', '次高压': 'Sub-high-P',
            '余热蒸汽': 'Waste-heat'}


def cap_share(d, mask):
    return 100 * d.loc[mask, 'cap_MW'].sum() / d['cap_MW'].sum()


def load():
    m = c14.load()
    cls, _ = c14.water_levers(m, f'EFR{int(round(C.EFR * 100)):02d}')
    m['locked'] = cls.isin(['location-locked', 'no water left (A1<=0)'])
    m['is_air'] = m['cool'].isin(['DAC', 'IAC'])

    u = C.read_input('units') if C.INPUT_XLSX else pd.read_excel(C.ANALYSIS_XLSX, sheet_name='机组数据')
    u = u.rename(columns={'电厂编号': 'pid', '机组功率MW': 'cap',
                          '投产时间': 'year', '蒸汽压力参数': 'steam'})
    if 'steam' not in u.columns:      # public release: steam parameter class not included
        u['steam'] = 'not included'
    u['steam'] = u['steam'].replace(STEAM_EN)
    g = u.groupby('pid')
    year = g.apply(lambda d: np.average(d['year'], weights=d['cap']),
                   include_groups=False).rename('year')
    steam = g.apply(lambda d: d.groupby('steam')['cap'].sum().idxmax(),
                    include_groups=False).rename('steam')
    m = m.merge(year, on='pid').merge(steam, on='pid')

    # local emission density: CO2 within 100 km (equirectangular, km)
    xy = np.c_[m['lon'] * np.cos(np.radians(35)) * 111.0, m['lat'] * 111.0]
    tree = cKDTree(xy)
    co2 = m['co2_Mt_yr'].values
    m['emis_100km'] = [co2[tree.query_ball_point(p, 100)].sum() for p in xy]
    m['dens_pct'] = 100 * m['emis_100km'].rank(pct=True)
    m['density_q'] = pd.qcut(m['emis_100km'], 4, labels=['Q1 sparse', 'Q2',
                                                         'Q3', 'Q4 dense'])
    return m


# ---------------------------------------------------------- 1. clawback ----
def clawback(m):
    cl = m[m['cool'] == 'CL']
    air = m[m['is_air']]
    gen = air['gen_MWh']
    rows = []
    for lab, base, ccs_vol, base_vol in [
            ('consumption', 'consumption_base_m3_per_MWh',
             'ccs_consumption_亿m3', 'base_consumption_亿m3'),
            ('withdrawal', 'withdrawal_base_m3_per_MWh',
             'ccs_withdrawal_亿m3', 'base_withdrawal_亿m3')]:
        cl0 = cl[base].median()
        saved = ((cl0 - air[base]) * gen).sum() / 1e8
        added = (air[ccs_vol] - air[base_vol]).sum()
        rows.append({'basis': lab, 'CL_base_median_m3_MWh': cl0,
                     'air_base_median_m3_MWh': air[base].median(),
                     'saved_by_air_1e8m3': saved, 'added_by_CCS_1e8m3': added,
                     'clawback_pct': 100 * added / saved})
    t = pd.DataFrame(rows)
    cl0 = cl['consumption_base_m3_per_MWh'].median()
    lev = m.groupby('cool')[['consumption_base_m3_per_MWh',
                             'consumption_m3_per_MWh']].median().reindex(C.COOL_ORDER)
    lev['CL_over_tech_base'] = cl0 / lev['consumption_base_m3_per_MWh']
    lev['CL_over_tech_ccs'] = (lev.loc['CL', 'consumption_m3_per_MWh']
                               / lev['consumption_m3_per_MWh'])
    extra = pd.DataFrame([{
        'air_ccs_consumption_median': air['consumption_m3_per_MWh'].median(),
        'CL_base_consumption_median': cl0,
        'air_cap_pct_above_CL_base': cap_share(air, air['consumption_m3_per_MWh'] > cl0),
        'air_cap_pct_water_stressed': cap_share(air, air['water_stressed']),
        'air_cap_pct_location_locked': cap_share(air, air['locked']),
    }])
    # water consumed per t CO2 avoided: technology-agnostic after CCS
    m = m.assign(cons_per_t=(m['ccs_consumption_亿m3'] - m['base_consumption_亿m3'])
                 * 1e8 / (m['avoided_Mt'] * 1e6))
    per_t = m.groupby('cool')['cons_per_t'].median().reindex(C.COOL_ORDER)
    lev['added_consumption_m3_per_t_avoided'] = per_t
    return t, lev.reset_index(), extra


# ----------------------------------------------------- 2. cost confound ----
def within_share(m, v):
    d = m[['province', v]].dropna()
    tot = ((d[v] - d[v].mean()) ** 2).sum()
    w = d.groupby('province')[v].apply(lambda s: ((s - s.mean()) ** 2).sum()).sum()
    return 100 * w / tot


def cost_confound(m):
    var = pd.DataFrame([{'variable': v, 'within_province_variance_pct': within_share(m, v)}
                        for v in ['coal_usd_per_GJ', 'hours', 'capture_usd_per_t',
                                  'heat_GJ_per_MWh', 'energy_penalty', 'cap_MW']])
    # province fixed effects: air-cooling premium, with and without size
    X = pd.get_dummies(m['province'], drop_first=True).astype(float)
    X['air'] = m['is_air'].astype(float)
    X['const'] = 1.0
    y = m['capture_usd_per_t'].values
    b0 = np.linalg.lstsq(X.values, y, rcond=None)[0]
    X['log_MW'] = np.log(m['cap_MW'])
    b1 = np.linalg.lstsq(X.values, y, rcond=None)[0]
    raw = (m.loc[m['is_air'], 'capture_usd_per_t'].median()
           - m.loc[~m['is_air'], 'capture_usd_per_t'].median())
    fe = pd.DataFrame([
        {'model': 'raw median gap (air - non-air)', 'air_usd_t': raw},
        {'model': 'province FE', 'air_usd_t': b0[list(X.columns).index('air')]},
        {'model': 'province FE + log size', 'air_usd_t': b1[list(X.columns).index('air')]},
    ])
    # within-province drivers (demeaned Spearman)
    d = m.copy()
    for v in ['capture_usd_per_t', 'heat_GJ_per_MWh', 'cap_MW', 'year',
              'energy_penalty', 'eta0_pct']:
        d[v + '_w'] = d[v] - d.groupby('province')[v].transform('mean')
    drv = pd.DataFrame([{'driver': v, 'rho_within_province':
                         stats.spearmanr(d[v + '_w'], d['capture_usd_per_t_w'])[0]}
                        for v in ['cap_MW', 'heat_GJ_per_MWh', 'eta0_pct',
                                  'energy_penalty', 'year']])
    steam = d.groupby('steam').agg(
        plants=('pid', 'count'), GW=('cap_MW', lambda s: s.sum() / 1e3),
        median_MW=('cap_MW', 'median'),
        cost_vs_province_mean=('capture_usd_per_t_w', 'median'),
        energy_penalty=('energy_penalty', 'median')).sort_values('GW', ascending=False)
    return var, fe, drv, steam.reset_index()


# ---------------------------------------------------- 3. cluster paradox ----
def pooled_water(m, key):
    has = m['R_亿m3'] > 0
    s = m[has].groupby(key).agg(A1=('A1_EFR50_亿m3', 'sum'),
                                W=('ccs_withdrawal_亿m3', 'sum'))
    s['pooled_stress'] = (s['A1'] <= 0) | (s['W'] > s['A1'])
    return m.merge(s[['pooled_stress']], left_on=key, right_index=True,
                   how='left').fillna({'pooled_stress': False})


def cluster(m):
    mm = pooled_water(m, 'city')
    rows = []
    for q, d in mm.groupby('density_q', observed=True):
        rows.append({
            'density_quartile': q, 'GW': d['cap_MW'].sum() / 1e3,
            'median_CO2_within_100km_Mt': d['emis_100km'].median(),
            'storage_ok_exclusive_pct': cap_share(d, d['SER_store_total'] >= 1),
            'storage_ok_shared_injection_pct': cap_share(d, d['storage_ok']),
            'water_stressed_plant_pct': cap_share(d, d['water_stressed']),
            'water_stressed_pooled_city_pct': cap_share(d, d['pooled_stress']),
            'deliverable_pct': cap_share(d, d['storage_ok'] & ~d['water_stressed']),
            'wavg_ts_usd_t': np.average(d['ts_usd_t'].dropna(),
                                        weights=d.loc[d['ts_usd_t'].notna(), 'cap_MW']),
            'air_pct': cap_share(d, d['is_air']),
        })
    t = pd.DataFrame(rows)
    pool = []
    for key in ['pid', 'city', 'province']:
        if key == 'pid':
            s, dl = m['water_stressed'], m['storage_ok'] & ~m['water_stressed']
        else:
            p = pooled_water(m, key)
            s, dl = p['pooled_stress'], p['storage_ok'] & ~p['pooled_stress']
        pool.append({'water_accounted_at': key,
                     'stressed_cap_pct': cap_share(m, s.values),
                     'deliverable_Gt_avoided': m.loc[dl.values, 'avoided_Mt'].sum() / 1e3})
    return t, pd.DataFrame(pool)


# ------------------------------------------------- 4. water metric choice --
def metric_choice(m):
    rows = []
    for lab, bad in [('withdrawal (stress)', m['water_stressed']),
                     ('consumption (depletion)', m['water_depleting'])]:
        rows.append({'water_metric': lab,
                     'constrained_cap_pct': cap_share(m, bad),
                     'OT_share_of_constrained_pct': 100 * m.loc[bad & (m['cool'] == 'OT'), 'cap_MW'].sum()
                     / m.loc[bad, 'cap_MW'].sum(),
                     'OT_constrained_pct': cap_share(m[m['cool'] == 'OT'],
                                                     bad[m['cool'] == 'OT']),
                     'deliverable_Gt_avoided': m.loc[m['storage_ok'] & ~bad, 'avoided_Mt'].sum() / 1e3})
    return pd.DataFrame(rows)


# --------------------------------------------------- 5. vintage & steam ----
def vintage(m):
    m = m.assign(cohort=pd.cut(m['year'], [0, 1995, 2005, 2010, 2015, 2030],
                               labels=['<=1995', '1996-2005', '2006-10',
                                       '2011-15', '2016+']))
    rows = []
    for c, d in m.groupby('cohort', observed=True):
        rows.append({'cohort': c, 'GW': d['cap_MW'].sum() / 1e3,
                     'avoided_Mt': d['avoided_Mt'].sum(),
                     'air_pct': cap_share(d, d['is_air']),
                     'SC_USC_pct': cap_share(d, d['steam'].isin(['Supercritical', 'Ultra-Supercritical'])),
                     'water_stressed_pct': cap_share(d, d['water_stressed']),
                     'location_locked_pct': cap_share(d, d['locked']),
                     'storage_ok_pct': cap_share(d, d['storage_ok']),
                     'deliverable_pct': cap_share(d, d['storage_ok'] & ~d['water_stressed']),
                     'wavg_capture_usd_t': np.average(d['capture_usd_per_t'], weights=d['cap_MW'])})
    return pd.DataFrame(rows)


def quartile_states(m):
    d = m.assign(state=c14.state(m, 'water_stressed'))
    t = d.pivot_table(index='density_q', columns='state', values='avoided_Mt',
                      aggfunc='sum', observed=True).fillna(0.0)
    return t.reindex(columns=list(c14.STATE_COLOR)).fillna(0.0)


def province_cost(m):
    """Province-level capture cost vs water stress (the cost leg is provincial)."""
    rows = []
    for p, d in m.groupby('province'):
        rows.append({'province': p, 'GW': d['cap_MW'].sum() / 1e3,
                     'wavg_capture_usd_t': np.average(d['capture_usd_per_t'],
                                                      weights=d['cap_MW']),
                     'water_stressed_pct': cap_share(d, d['water_stressed']),
                     'air_pct': cap_share(d, d['is_air'])})
    return pd.DataFrame(rows)


# --------------------------------------------------------------- figures ---
def _grid(hspace=0.52):
    fig = plt.figure(figsize=(15.5, 11.0))
    gs = fig.add_gridspec(2, 2, hspace=hspace, wspace=0.28, left=0.07,
                          right=0.97, top=0.94, bottom=0.13)
    return fig, gs


def plant_clawback(m):
    """Per air-cooled plant: consumption saved vs a CL counterfactual and
    consumption added by CCS (million m3/yr)."""
    cl0 = m.loc[m['cool'] == 'CL', 'consumption_base_m3_per_MWh'].median()
    a = m[m['is_air']].copy()
    a['saved_Mm3'] = (cl0 - a['consumption_base_m3_per_MWh']) * a['gen_MWh'] / 1e6
    a['added_Mm3'] = (a['ccs_consumption_亿m3'] - a['base_consumption_亿m3']) * 100
    return a[['pid', 'province', 'cool', 'cap_MW', 'saved_Mm3', 'added_Mm3']]


def _strip(ax, x0, y, color, rng, w=0.13, size=10, alpha=0.5, filled=True):
    xs = x0 + rng.uniform(-w, w, len(y))
    if filled:
        ax.scatter(xs, y, s=size, color=color, alpha=alpha, edgecolors='none')
    else:
        ax.scatter(xs, y, s=size, facecolors='none', edgecolors=color,
                   alpha=alpha, linewidths=0.6)
    ax.plot([x0 - w * 1.4, x0 + w * 1.4], [np.median(y)] * 2, color='k', lw=2.4,
            zorder=5)


def fig_clawback(m, cb, lev, cb_extra, prov, fe, out_base):
    """R2: CCS takes back the water that air cooling saved.  Every plant is
    drawn; medians are black bars."""
    fig, gs = _grid()
    rng = np.random.default_rng(0)

    # (a) per plant: saved by air cooling vs added by CCS --------------------
    ax = fig.add_subplot(gs[0, 0])
    pc = plant_clawback(m)
    for k in ['DAC', 'IAC']:
        e = pc[pc['cool'] == k]
        ax.scatter(e['saved_Mm3'], e['added_Mm3'], s=c14.size_of(e['cap_MW']),
                   color=C.COOL_COLOR[k], alpha=0.7, edgecolors='k',
                   linewidths=0.2, label=f'{k} ({len(e)} plants)')
    lim = [0.05, pc[['saved_Mm3', 'added_Mm3']].max().max() * 1.5]
    ax.plot(lim, lim, 'k--', lw=1.0)
    ax.text(lim[1] * 0.4, lim[1] * 0.25, '1:1', ha='left', fontsize=12)
    ax.set_xscale('log'); ax.set_yscale('log')
    ax.set_xlim(*lim); ax.set_ylim(*lim)
    over = cap_share(pc, pc['added_Mm3'] > pc['saved_Mm3'])
    c0 = cb.iloc[0]
    ax.text(0.97, 0.05,
            f"fleet: saved {c0['saved_by_air_1e8m3']:.1f}, added "
            f"{c0['added_by_CCS_1e8m3']:.1f} (10$^8$ m$^3$/yr)\n"
            f"added / saved {c0['clawback_pct']:.0f}%  (withdrawal "
            f"{cb.iloc[1]['clawback_pct']:.0f}%)\n"
            f"{over:.0f}% of air capacity above 1:1",
            transform=ax.transAxes, ha='right', va='bottom', fontsize=12,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
    ax.set_xlabel('Consumption saved by air cooling\nvs wet CL (million m$^3$/yr)',
                  fontsize=15)
    ax.set_ylabel('Consumption added by CCS\n(million m$^3$/yr)', fontsize=16)
    ax.legend(fontsize=12, loc='upper left', frameon=False, markerscale=1.2)
    ax.set_title('CCS takes back the water air cooling saved', fontsize=15)
    _style.panel_label(ax, 'a', fontsize=20)

    # (b) per-MWh consumption before / after CCS -----------------------------
    ax = fig.add_subplot(gs[0, 1])
    cl0 = m.loc[m['cool'] == 'CL', 'consumption_base_m3_per_MWh'].median()
    ax.axhline(cl0, color='k', ls='--', lw=1.0)
    for i, k in enumerate(C.COOL_ORDER):
        e = m[m['cool'] == k]
        _strip(ax, i - 0.2, e['consumption_base_m3_per_MWh'].values,
               C.COOL_COLOR[k], rng, w=0.12, filled=False)
        _strip(ax, i + 0.2, e['consumption_m3_per_MWh'].values,
               C.COOL_COLOR[k], rng, w=0.12)
    ax.set_xticks(range(len(C.COOL_ORDER)))
    ax.set_xticklabels(C.COOL_ORDER, fontsize=15)
    ax.set_ylim(0, np.nanpercentile(m['consumption_m3_per_MWh'], 99.5))
    ax.set_ylabel('Water consumption (m$^3$/MWh)', fontsize=16)
    lv = lev.set_index('cool')
    r0 = cl0 / cb.loc[cb['basis'] == 'consumption', 'air_base_median_m3_MWh'].iloc[0]
    r1 = lv.loc['CL', 'consumption_m3_per_MWh'] / cb_extra['air_ccs_consumption_median'].iloc[0]
    ax.text(0.97, 0.97, f'CL / air-cooled gap (medians): {r0:.1f}x -> {r1:.1f}x\n'
            'open = before CCS, filled = after; bar = median\n'
            'dashed = CL median before CCS',
            transform=ax.transAxes, ha='right', va='top', fontsize=12,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
    ax.set_title('After CCS, air-cooled plants use more than wet ones did',
                 fontsize=15)
    _style.panel_label(ax, 'b', fontsize=20)

    # (c) added water per t avoided: technology-agnostic ---------------------
    ax = fig.add_subplot(gs[1, 0])
    per_t = ((m['ccs_consumption_亿m3'] - m['base_consumption_亿m3']) * 1e8
             / (m['avoided_Mt'] * 1e6))
    for i, k in enumerate(C.COOL_ORDER):
        y = per_t[m['cool'] == k].dropna().values
        _strip(ax, i, y, C.COOL_COLOR[k], rng, w=0.25, size=12, alpha=0.45)
        ax.text(i + 0.36, np.median(y), f'{np.median(y):.1f}', ha='left',
                va='center', fontsize=12, fontweight='bold')
    ax.set_xticks(range(len(C.COOL_ORDER)))
    ax.set_xticklabels(C.COOL_ORDER, fontsize=15)
    ax.set_xlim(-0.5, len(C.COOL_ORDER) - 0.2)
    ax.set_ylim(0, np.nanpercentile(per_t, 99.5) * 1.05)
    ax.set_ylabel('Added water consumption\n(m$^3$/t CO$_2$ avoided)', fontsize=16)
    ax.set_title('Wet and air-cooled plants add the same water per tonne',
                 fontsize=15)
    _style.panel_label(ax, 'c', fontsize=20)

    # (d) the cost advantage is provincial ----------------------------------
    ax = fig.add_subplot(gs[1, 1])
    d = m.merge(prov[['province', 'water_stressed_pct']], on='province')
    xj = d['water_stressed_pct'] + rng.uniform(-1.2, 1.2, len(d))
    for air, c, lab in [(False, '#9e9e9e', 'not air-cooled'),
                        (True, C.COOL_COLOR['DAC'], 'air-cooled')]:
        s = (d['is_air'] == air).values
        ax.scatter(xj[s], d.loc[s, 'capture_usd_per_t'], s=6, color=c,
                   alpha=0.45, edgecolors='none', label=f'plant, {lab}')
    ax.scatter(prov['water_stressed_pct'], prov['wavg_capture_usd_t'],
               s=prov['GW'] * 3, facecolors='none', edgecolors='k',
               linewidths=1.2, label='province mean (size = GW)')
    rho = stats.spearmanr(prov['water_stressed_pct'], prov['wavg_capture_usd_t'])[0]
    g = fe.set_index('model')['air_usd_t']
    ax.text(0.97, 0.97,
            f'province rho = {rho:.2f}\n'
            'air-cooling cost gap (USD/t):\n'
            f'raw {g.iloc[0]:+.1f} | province FE {g.iloc[1]:+.1f} | '
            f'+ size {g.iloc[2]:+.1f}',
            transform=ax.transAxes, ha='right', va='top', fontsize=12,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
    ax.set_xlabel('Water-stressed capacity in province (%)', fontsize=16)
    ax.set_ylabel('Capture cost (USD/t captured)', fontsize=16)
    ax.set_xlim(-5, 105)
    ax.set_ylim(15, np.nanpercentile(d['capture_usd_per_t'], 99.5))
    ax.legend(fontsize=11.5, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=3, frameon=False, markerscale=2)
    ax.set_title('Cheap capture is provincial, not air-cooled', fontsize=15)
    _style.panel_label(ax, 'd', fontsize=20)

    _style.save(fig, out_base)
    return pc


def _density_axis(ax, m):
    """x = percentile of local emission density, quartile edges labelled in Mt."""
    edges = m.groupby('density_q', observed=True)['emis_100km'].max().values
    ax.set_xlim(0, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(['0'] + [f'{p}\n({v:.0f} Mt)' for p, v in
                                zip([25, 50, 75], edges[:3])] + ['100'],
                       fontsize=12)
    for v in [25, 50, 75]:
        ax.axvline(v, color='#777777', lw=0.8, ls=':')
    ax.set_xlabel('Local emission density, percentile\n'
                  '(CO$_2$ emitted within 100 km)', fontsize=15)


def _quartile_text(ax, cl, fmt, ypos=0.97):
    for i, (_, r) in enumerate(cl.iterrows()):
        ax.text(12.5 + 25 * i, ypos, fmt(r), transform=ax.get_xaxis_transform(),
                ha='center', va='top', fontsize=11.5, zorder=10,
                bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))


def _binned_pct(ax, x, y, color='k', label='binned median', nbins=10):
    d = pd.DataFrame({'x': x, 'y': y}).dropna()
    d['b'] = pd.cut(d['x'], np.linspace(0, 100, nbins + 1), include_lowest=True)
    g = d.groupby('b', observed=True).agg(x=('x', 'median'), y=('y', 'median'))
    ax.plot(g['x'], g['y'], '-o', color=color, lw=2.4, ms=5, zorder=6, label=label)


def fig_cluster(m, cl, out_base):
    """R3: clusters help storage but concentrate water demand.  Every plant
    is drawn against its local emission density."""
    import geopandas as gpd
    fig, gs = _grid(hspace=0.66)
    xlab = 'CO$_2$ emitted within 100 km (Mt/yr, log)'
    xlim = (m['emis_100km'].min() * 0.8, m['emis_100km'].max() * 1.2)
    d = m.assign(state=c14.state(m, 'water_stressed'))

    # (a) map of plants by binding constraint -------------------------------
    ax = fig.add_subplot(gs[0, 0])
    ins = _style.china_map(ax)
    _style.size_legend(ax, k=0.6, loc='upper left', fontsize=10.5)
    for s, c in c14.STATE_COLOR.items():
        e = d[d['state'] == s]
        _style.map_scatter(ax, ins, e['lon'], e['lat'], s=_style.cap_size(e['cap_MW'], 0.6),
                           color=c, alpha=0.75, edgecolors='none', label=s)
    ax.legend(title='Constraint binding', fontsize=11.5, title_fontsize=11.5,
              loc='lower left', markerscale=1.5, frameon=True, framealpha=1,
              edgecolor='none')
    ax.set_title('Where the binding constraint falls', fontsize=15)
    _style.panel_label(ax, 'a', fontsize=20)

    # (b) storage: distance each plant must reach ---------------------------
    ax = fig.add_subplot(gs[0, 1])
    rc = c14.reach_needed()
    e = d.merge(rc[['pid', 'dist_km']].rename(columns={'dist_km': 'dist800'}),
                on='pid', how='left')
    for ok, c, lab in [(False, '#bdbdbd', f'not feasible within {C.MAIN_RADIUS} km'),
                       (True, '#2F5D9E', f'injection-feasible ({C.MAIN_RADIUS} km, shared)')]:
        s = (e['storage_ok'] == ok).values & e['dist800'].notna().values
        ax.scatter(e.loc[s, 'dens_pct'], e.loc[s, 'dist800'],
                   s=c14.size_of(e.loc[s, 'cap_MW']), color=c, alpha=0.6,
                   edgecolors='k', linewidths=0.15, label=lab)
    _binned_pct(ax, e['dens_pct'], e['dist800'])
    ax.axhline(C.MAIN_RADIUS, color='k', ls='--', lw=1.0)
    _density_axis(ax, d)
    ax.set_ylim(0, 1000)
    ax.set_ylabel('Distance to matched injection\nsinks, 800 km run (km)', fontsize=16)
    _quartile_text(ax, cl, lambda r: f"own cell {r['storage_ok_exclusive_pct']:.0f}%\n"
                                     f"shared {r['storage_ok_shared_injection_pct']:.0f}%\n"
                                     f"T&S {r['wavg_ts_usd_t']:.1f} USD/t")
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.3),
              ncol=2, frameon=False, markerscale=1.2)
    ax.set_title('Shared injection access favours clusters', fontsize=15)
    _style.panel_label(ax, 'b', fontsize=20)

    # (c) water: stress ratio vs density ------------------------------------
    ax = fig.add_subplot(gs[1, 0])
    r = c14.water_ratios(m)
    e = d.join(r)
    e = e[e['has_water_data']]
    y = c14.ratio_pos(e['ccs'], e['no_water'], seed=7)
    for st, c, lab in [(False, '#bdbdbd', 'not water-stressed'),
                       (True, '#B33A2B', 'water-stressed')]:
        s = (e['water_stressed'] == st).values
        ax.scatter(e.loc[s, 'dens_pct'], y[s], s=c14.size_of(e.loc[s, 'cap_MW']),
                   color=c, alpha=0.6, edgecolors='k', linewidths=0.15, label=lab)
    # A1<=0 enters the median at its band position
    _binned_pct(ax, e['dens_pct'], y)
    c14.ratio_axis(ax, 'y', 'Withdrawal / available water,\nafter CCS')
    _density_axis(ax, d)
    _quartile_text(ax, cl, lambda r: f"stressed {r['water_stressed_plant_pct']:.0f}%\n"
                                     f"city-pooled {r['water_stressed_pooled_city_pct']:.0f}%",
                   ypos=0.86)
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.3),
              ncol=3, frameon=False, markerscale=1.2)
    ax.set_title('...but clusters concentrate water demand', fontsize=15)
    _style.panel_label(ax, 'c', fontsize=20)

    # (d) cumulative avoided potential along the density gradient -----------
    ax = fig.add_subplot(gs[1, 1])
    e = d.sort_values('dens_pct')
    ys = [np.cumsum(np.where(e['state'] == s, e['avoided_Mt'], 0.0)) / 1e3
          for s in c14.STATE_COLOR]
    ax.stackplot(e['dens_pct'], *ys, colors=list(c14.STATE_COLOR.values()),
                 labels=list(c14.STATE_COLOR), step='post', lw=0)
    _density_axis(ax, d)
    ax.set_ylim(0, e['avoided_Mt'].sum() / 1e3 * 1.25)
    ax.set_ylabel('Cumulative net CO$_2$ avoided\n(Gt/yr, sparse to dense)',
                  fontsize=16)
    _quartile_text(ax, cl, lambda r: f"deliverable\n{r['deliverable_pct']:.0f}%")
    ax.legend(title='Constraint binding', fontsize=11.5, title_fontsize=11.5,
              loc='upper center', bbox_to_anchor=(0.5, -0.3), ncol=4,
              frameon=False)
    ax.set_title('Dense clusters hold the potential, water blocks it', fontsize=15)
    _style.panel_label(ax, 'd', fontsize=20)

    _style.save(fig, out_base)


def main():
    m = load()
    cb, lev, cb_extra = clawback(m)
    var, fe, drv, steam = cost_confound(m)
    cl, pool = cluster(m)
    mc = metric_choice(m)
    vt = vintage(m)
    qs = quartile_states(m)

    prov = province_cost(m)

    out2 = C.DRAFT_FIGDIR + '/FigS_r2_air_cooling_plants'
    pc = fig_clawback(m, cb, lev, cb_extra, prov, fe, out2)
    with pd.ExcelWriter(out2 + '.xlsx') as xw:
        cb.to_excel(xw, sheet_name='a_clawback', index=False)
        pc.to_excel(xw, sheet_name='a_plant_points', index=False)
        lev.to_excel(xw, sheet_name='b_c_levelling', index=False)
        prov.to_excel(xw, sheet_name='d_province', index=False)
        fe.to_excel(xw, sheet_name='d_air_cost_FE', index=False)

    out3 = C.DRAFT_FIGDIR + '/FigS_r2_cluster_plants'
    fig_cluster(m, cl, out3)
    with pd.ExcelWriter(out3 + '.xlsx') as xw:
        m.assign(state=c14.state(m, 'water_stressed'))[
            ['pid', 'lon', 'lat', 'cap_MW', 'emis_100km', 'density_q',
             'dens_pct', 'state', 'SER_store_total', 'storage_ok', 'water_stressed',
             'avoided_Mt']].join(c14.water_ratios(m)).to_excel(
                 xw, sheet_name='plant_points', index=False)
        cl.to_excel(xw, sheet_name='b_c_cluster', index=False)
        qs.to_excel(xw, sheet_name='d_avoided_Mt_by_state')

    with pd.ExcelWriter(C.OUTDIR + '/r2_unit_features.xlsx') as xw:
        cb.to_excel(xw, sheet_name='1_clawback', index=False)
        lev.to_excel(xw, sheet_name='1_levelling', index=False)
        cb_extra.to_excel(xw, sheet_name='1_air_after_ccs', index=False)
        var.to_excel(xw, sheet_name='2_within_province_var', index=False)
        fe.to_excel(xw, sheet_name='2_air_cost_FE', index=False)
        drv.to_excel(xw, sheet_name='2_within_drivers', index=False)
        steam.to_excel(xw, sheet_name='2_steam', index=False)
        cl.to_excel(xw, sheet_name='3_cluster', index=False)
        pool.to_excel(xw, sheet_name='3_water_pooling', index=False)
        mc.to_excel(xw, sheet_name='4_water_metric', index=False)
        vt.to_excel(xw, sheet_name='5_vintage', index=False)
        qs.to_excel(xw, sheet_name='3_avoided_by_state')
        prov.to_excel(xw, sheet_name='2_province_cost', index=False)

    pd.set_option('display.width', 250)
    for title, t in [('1 CLAWBACK', cb), ('1 LEVELLING', lev), ('1 AIR AFTER CCS', cb_extra),
                     ('2 WITHIN-PROVINCE VARIANCE', var), ('2 AIR PREMIUM', fe),
                     ('2 WITHIN-PROVINCE DRIVERS', drv), ('2 STEAM', steam),
                     ('3 CLUSTER', cl), ('3 WATER POOLING', pool),
                     ('3 AVOIDED Mt BY STATE', qs.reset_index()),
                     ('4 WATER METRIC', mc), ('5 VINTAGE', vt)]:
        print('\n' + title)
        print(t.round(2).to_string(index=False))
    print('\nwrote r2_unit_features.xlsx + FigS_r2_air_cooling_plants + FigS_r2_cluster_plants')


if __name__ == '__main__':
    main()
