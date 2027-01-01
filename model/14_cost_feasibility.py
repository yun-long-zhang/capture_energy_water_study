# -*- coding: utf-8 -*-
"""Cost-optimal vs resource-feasible: the decision the constraints change.

Three questions, all at plant level:

1. WATER LEVERS.  Which water constraints can a plant engineer away, and which
   are locked in by location?  Every water-constrained plant is tested against
   two cumulative technology levers:
       L1 low-water capture   the capture system draws no extra freshwater
                              (dry/hybrid cooling of the capture unit, reclaimed
                              water); the plant keeps its own cooling, run at
                              the constant-service load
       L2 + air cooling       the plant's own cooling is also converted to air
                              cooling (fleet median air-cooled base intensity)
   A plant still stressed after L2 can only be served by moving water or
   moving the plant: its constraint is LOCATION-LOCKED.  Plants whose face has
   no water left before coal power (A1 <= 0) are location-locked by
   definition.

2. COST CURVE.  If plants are retrofitted cheapest first, how much of the
   cheap abatement is actually deliverable?

3. DELIVERABLE ABATEMENT.  Supply curves for four plans:
       A  cost only        capture cost, constraints ignored
       B  + storage        full-chain cost, injection-feasible plants only
       C  + water          B, and not water-stressed
       D  + water levers   B, and water-feasible after L1/L2

Basis (user decision 2026-10-31)
    x-axis   NET CO2 AVOIDED per yr, constant-service basis: baseline emissions
             minus the residual after capture, with the extra fuel burned to
             keep delivering the same electricity
    cost     USD per t AVOIDED = (capture + T&S cost per t captured)
             x captured / avoided
    storage  shared access on annual INJECTION capacity (`13_source_sink.py`)
             at MAIN_RADIUS; 500 km reported as a sensitivity
    target   the policy reference band C.TARGET_BAND (0.7-1.0 Gt/yr avoided)

Outputs
    outputs/r2_cost_feasibility.xlsx
    figures/FigS_r2_water_storage_plants.(png|pdf|xlsx)   R4: water levers,
             stress origin, storage reach and its cost
    figures/FigS_r2_cost_plants.(png|pdf|xlsx)         R5: MAC, cheap-set
             composition, supply curves, plans at 250/500 km
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib.patches import Patch

import _r2_config as C
import _style

TARGETS = list(C.TARGET_BAND)        # Mt CO2/yr avoided
STATE_COLOR = _style.STATE_COLOR


def load(radius=C.MAIN_RADIUS):
    m = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level')
    m['cool'] = m['cool_dom']
    ss = pd.read_excel(C.OUTDIR + '/r2_source_sink.xlsx', sheet_name='plant_level')
    ss = ss[(ss['order'] == 'cost') & (ss['radius_km'] == radius)]
    m = m.merge(ss[['pid', 'feasible', 'dist_km', 'ocean_share', 'ts_usd_t',
                    'ts_hub_usd_t']], on='pid', how='left')
    m['storage_ok'] = m['feasible'].fillna(False).astype(bool)

    # captured and avoided on the same constant-service basis, both scaled
    # onto the reported baseline emissions (same formula as 13_source_sink)
    m['captured_svc_Mt'] = (m['co2_Mt_yr'] * C.CAPTURE_RATE * m['fuel1_t']
                            * m['service_scale'] / m['fuel0_t'])
    m['avoided_Mt'] = m['co2_Mt_yr'] * m['net_avoided_service_pct'] / 100
    k = m['captured_svc_Mt'] / m['avoided_Mt']        # t captured per t avoided
    m['capture_usd_t_avoided'] = m['capture_usd_per_t'] * k
    m['fullchain_usd_t_avoided'] = (m['capture_usd_per_t'] + m['ts_usd_t']) * k
    return m


# ------------------------------------------------------------ 1. levers ----
def water_levers(m, efr_tag):
    """Classify each plant's water constraint at one EFR setting."""
    a1 = m[f'A1_{efr_tag}_亿m3']
    has = m['R_亿m3'] > 0
    scale = m['service_scale']
    gen = m['gen_MWh']
    w_ccs = m['ccs_withdrawal_亿m3']
    w_l1 = m['base_withdrawal_亿m3'] * scale
    air_int = m.loc[m['cool'].isin(['DAC', 'IAC']), 'withdrawal_base_m3_per_MWh'].median()
    w_l2 = np.minimum(w_l1, air_int * gen * scale / 1e8)

    stressed = has & ((a1 <= 0) | (w_ccs > a1))
    cls = pd.Series('not stressed', index=m.index)
    cls[stressed & (a1 <= 0)] = 'no water left (A1<=0)'
    rest = stressed & (a1 > 0)
    cls[rest & (w_l1 <= a1)] = 'solved by low-water capture'
    cls[rest & (w_l1 > a1) & (w_l2 <= a1)] = 'solved by air cooling'
    cls[rest & (w_l2 > a1)] = 'location-locked'
    return cls, air_int


LEVER_ORDER = ['solved by low-water capture', 'solved by air cooling',
               'location-locked', 'no water left (A1<=0)']


def lever_table(m):
    rows = []
    for efr in C.EFR_LIST:
        tag = f'EFR{int(round(efr * 100)):02d}'
        cls, air_int = water_levers(m, tag)
        tot = m['cap_MW'].sum()
        st = cls != 'not stressed'
        row = {'EFR': efr, 'stressed_plants': int(st.sum()),
               'stressed_GW': m.loc[st, 'cap_MW'].sum() / 1e3,
               'stressed_cap_pct': 100 * m.loc[st, 'cap_MW'].sum() / tot,
               'stressed_avoided_Mt': m.loc[st, 'avoided_Mt'].sum()}
        for k in LEVER_ORDER:
            sel = cls == k
            row[f'{k} | plants'] = int(sel.sum())
            row[f'{k} | GW'] = m.loc[sel, 'cap_MW'].sum() / 1e3
            row[f'{k} | pct_of_stressed'] = (100 * m.loc[sel, 'cap_MW'].sum()
                                             / m.loc[st, 'cap_MW'].sum())
        rows.append(row)
    return pd.DataFrame(rows)


# -------------------------------------------------------- 2/3. curves ----
def state(m, water_col):
    w, s = m[water_col], ~m['storage_ok']
    return np.select([w & s, w, s], ['both', 'water only', 'storage only'],
                     'neither')


def supply_curve(d, cost_col):
    d = d.dropna(subset=[cost_col]).sort_values(cost_col)
    return pd.DataFrame({'pid': d['pid'].values,
                         'cum_Mt': d['avoided_Mt'].cumsum().values,
                         'Mt': d['avoided_Mt'].values,
                         'cost': d[cost_col].values})


def at_target(curve, target):
    """Marginal and average cost to reach `target` Mt/yr, NaN if unreachable."""
    if curve.empty or curve['cum_Mt'].iloc[-1] < target:
        return np.nan, np.nan
    k = int(np.searchsorted(curve['cum_Mt'].values, target))
    c = curve.iloc[:k + 1]
    return c['cost'].iloc[-1], np.average(c['cost'], weights=c['Mt'])


def plans(m):
    m = m.copy()
    cls, _ = water_levers(m, f'EFR{int(round(C.EFR * 100)):02d}')
    m['water_ok_levers'] = cls.isin(['not stressed', 'solved by low-water capture',
                                     'solved by air cooling'])
    A = supply_curve(m, 'capture_usd_t_avoided')
    B = supply_curve(m[m['storage_ok']], 'fullchain_usd_t_avoided')
    Cc = supply_curve(m[m['storage_ok'] & ~m['water_stressed']],
                      'fullchain_usd_t_avoided')
    D = supply_curve(m[m['storage_ok'] & m['water_ok_levers']],
                     'fullchain_usd_t_avoided')
    return m, {'A cost only': A, 'B + storage': B, 'C + water': Cc,
               'D + water levers': D}


def cheap_set_composition(m):
    """What a cost-only plan picks first: how much of it is constrained?"""
    m = m.copy()
    m['state'] = state(m, 'water_stressed')
    A = supply_curve(m, 'capture_usd_t_avoided').merge(
        m[['pid', 'state', 'cool']], on='pid')
    rows = []
    for t in TARGETS + [A['cum_Mt'].iloc[-1]]:
        sel = A[A['cum_Mt'] - A['Mt'] < t]
        w = sel['Mt']
        row = {'first_Mt_avoided': t, 'plants': len(sel),
               'marginal_usd_t_avoided': sel['cost'].iloc[-1]}
        for s in STATE_COLOR:
            row[f'{s}_pct'] = 100 * w[sel['state'] == s].sum() / w.sum()
        row['water_constrained_pct'] = row['water only_pct'] + row['both_pct']
        row['air_cooled_pct'] = 100 * w[sel['cool'].isin(['DAC', 'IAC'])].sum() / w.sum()
        rows.append(row)
    return pd.DataFrame(rows)


def plan_table(curves):
    rows = []
    for k, c in curves.items():
        row = {'plan': k, 'max_Mt_avoided': c['cum_Mt'].iloc[-1] if len(c) else 0.0}
        for t in TARGETS:
            mc, ac = at_target(c, t)
            row[f'marginal_usd_t@{t}'] = mc
            row[f'average_usd_t@{t}'] = ac
        rows.append(row)
    return pd.DataFrame(rows)


def storage_reach():
    s = pd.read_excel(C.OUTDIR + '/r2_source_sink.xlsx', sheet_name='summary')
    e = pd.read_excel(C.OUTDIR + '/r2_source_sink.xlsx',
                      sheet_name='exclusive_thiessen')
    return s, e


# ------------------------------------------------- plant-level plotting ----
# Water-stress ratios W/A1 span six orders of magnitude and are undefined
# where the face has no water left (A1 <= 0).  They are drawn on a log axis
# with those plants in a shaded band beyond the axis end.
RATIO_LIM = (1e-3, 1e3)
NOWATER_BAND = (2e3, 8e3)


def water_ratios(m, efr_tag=None):
    """Per-plant W/A1 before CCS, after CCS, and after both water levers."""
    efr_tag = efr_tag or f'EFR{int(round(C.EFR * 100)):02d}'
    a1 = m[f'A1_{efr_tag}_亿m3']
    has = m['R_亿m3'] > 0
    ok = has & (a1 > 0)
    air_int = m.loc[m['cool'].isin(['DAC', 'IAC']), 'withdrawal_base_m3_per_MWh'].median()
    w_l1 = m['base_withdrawal_亿m3'] * m['service_scale']
    w_l2 = np.minimum(w_l1, air_int * m['gen_MWh'] * m['service_scale'] / 1e8)
    r = pd.DataFrame(index=m.index)
    for k, w in [('base', m['base_withdrawal_亿m3']), ('ccs', m['ccs_withdrawal_亿m3']),
                 ('l2', w_l2)]:
        r[k] = (w / a1).where(ok)
    r['no_water'] = has & (a1 <= 0)
    r['has_water_data'] = has
    return r


def ratio_pos(r, no_water, seed=0):
    """Plot position: clipped ratio, or a jittered spot in the A1<=0 band."""
    x = r.clip(*RATIO_LIM).copy()
    rng = np.random.default_rng(seed)
    lo, hi = np.log10(NOWATER_BAND)
    x[no_water] = 10 ** rng.uniform(lo + 0.1, hi - 0.1, int(no_water.sum()))
    return x


def ratio_axis(ax, which='x', label=None):
    lim = (RATIO_LIM[0] * 0.6, NOWATER_BAND[1])
    ticks = [1e-2, 1, 1e2, np.sqrt(np.prod(NOWATER_BAND))]
    labs = ['0.01', '1', '100', 'A1<=0']
    if which == 'x':
        ax.set_xscale('log'); ax.set_xlim(*lim)
        ax.axvspan(*NOWATER_BAND, color='#e6e6e6', lw=0, zorder=0)
        ax.axvline(1, color='k', lw=1.0, ls='--', zorder=1)
        ax.set_xticks(ticks); ax.set_xticklabels(labs)
        ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        if label: ax.set_xlabel(label, fontsize=16)
    else:
        ax.set_yscale('log'); ax.set_ylim(*lim)
        ax.axhspan(*NOWATER_BAND, color='#e6e6e6', lw=0, zorder=0)
        ax.axhline(1, color='k', lw=1.0, ls='--', zorder=1)
        ax.set_yticks(ticks); ax.set_yticklabels(labs)
        ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
        if label: ax.set_ylabel(label, fontsize=16)


def size_of(cap_MW, k=0.03):
    return np.clip(cap_MW, 50, None) * k


def binned_median(ax, x, y, nbins=12, color='k', label='Binned median'):
    """Median of y in equal-count bins of x (x on a log scale)."""
    d = pd.DataFrame({'x': x, 'y': y}).dropna()
    d['b'] = pd.qcut(d['x'], nbins, duplicates='drop')
    g = d.groupby('b', observed=True).agg(x=('x', 'median'), y=('y', 'median'))
    ax.plot(g['x'], g['y'], '-', color=color, lw=2.4, zorder=5, label=label)
    return g


def reach_needed(order='cost'):
    """Per plant: smallest pipeline reach at which it is injection-feasible,
    and its matched distance / T&S cost in the widest (800 km) run."""
    ss = pd.read_excel(C.OUTDIR + '/r2_source_sink.xlsx', sheet_name='plant_level')
    ss = ss[ss['order'] == order]
    need = (ss[ss['feasible']].groupby('pid')['radius_km'].min()
            .rename('reach_needed_km'))
    wide = ss[ss['radius_km'] == max(C.SHARED_RADII)][['pid', 'dist_km', 'ts_usd_t']]
    return wide.merge(need, on='pid', how='left')


REACH_COLOR = {100: '#08306b', 250: '#2171b5', 500: '#6baed6', 800: '#c6dbef'}


# --------------------------------------------------------------- figures ---
def stress_origin(m):
    """Water-stressed capacity split by whether the stress predates CCS."""
    has = m['R_亿m3'] > 0
    rows = []
    for efr in C.EFR_LIST:
        a1 = m[f'A1_EFR{int(round(efr * 100)):02d}_亿m3']
        after = has & ((a1 <= 0) | (m['ccs_withdrawal_亿m3'] > a1))
        before = has & ((a1 <= 0) | (m['base_withdrawal_亿m3'] > a1))
        gw = lambda s: m.loc[s, 'cap_MW'].sum() / 1e3
        rows.append({'EFR': efr,
                     'no water left (A1<=0)': gw(after & (a1 <= 0)),
                     'over-allocated before CCS': gw(after & before & (a1 > 0)),
                     'induced by CCS': gw(after & ~before),
                     'induced_plants': int((after & ~before).sum())})
    return pd.DataFrame(rows)


ORIGIN_COLOR = {'no water left (A1<=0)': '#B33A2B',
                'over-allocated before CCS': '#F0A35E',
                'induced by CCS': '#F7D9A8'}
LEVER_COLOR = {'solved by low-water capture': '#3E9C8F',
               'solved by air cooling': '#8CC9BD',
               'location-locked': '#F0A35E',
               'no water left (A1<=0)': '#B33A2B'}


def _band(ax, axis='x'):
    lo, hi = C.TARGET_BAND
    span = ax.axvspan if axis == 'x' else ax.axhspan
    span(lo / 1e3, hi / 1e3, color='#bbbbbb', alpha=0.35, lw=0, zorder=0)


def _grid():
    fig = plt.figure(figsize=(15.5, 11.0))
    gs = fig.add_gridspec(2, 2, hspace=0.52, wspace=0.28, left=0.07,
                          right=0.97, top=0.94, bottom=0.13)
    return fig, gs


def _efr_ticks(ax, efr):
    ax.set_yticks(np.arange(len(efr)))
    ax.set_yticklabels([f'env. flow {int(round(e * 100))}%' for e in efr], fontsize=14)
    ax.invert_yaxis()


def fig_constraint_nature(m, origin, levers, sto, excl, reach, out_base):
    """R4: water constraints are locked in by location, storage is a pipeline
    problem.  Every plant is drawn; aggregates are annotated."""
    fig, gs = _grid()
    r = water_ratios(m)
    d = m.join(r)
    d = d[d['has_water_data']]
    i50 = int(np.argmin(np.abs(np.array(C.EFR_LIST) - C.EFR)))
    efr_lab = f'env. flow reserve {int(round(C.EFR * 100))}%'

    # (a) stress before vs after CCS: where the stress comes from -----------
    ax = fig.add_subplot(gs[0, 0])
    x = ratio_pos(d['base'], d['no_water'], seed=1)
    y = ratio_pos(d['ccs'], d['no_water'], seed=2)
    cls = np.select([d['no_water'], d['base'] > 1, d['ccs'] > 1],
                    ['no water left (A1<=0)', 'over-allocated before CCS',
                     'induced by CCS'], 'not stressed')
    col = dict(ORIGIN_COLOR, **{'not stressed': '#bdbdbd'})
    o = origin.iloc[i50]
    for k in ['not stressed'] + list(ORIGIN_COLOR):
        s = cls == k
        gw = d.loc[s, 'cap_MW'].sum() / 1e3
        ax.scatter(x[s], y[s], s=size_of(d.loc[s, 'cap_MW']), color=col[k],
                   alpha=0.7, edgecolors='k', linewidths=0.2,
                   label=f'{k} ({gw:.0f} GW)')
    ratio_axis(ax, 'x', 'Withdrawal / available water, before CCS')
    ratio_axis(ax, 'y', 'Withdrawal / available water,\nafter CCS')
    ax.plot(RATIO_LIM, RATIO_LIM, color='#777777', lw=0.8, ls=':')
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False, markerscale=1.2)
    ax.set_title(f'Most stress predates CCS ({efr_lab})', fontsize=15)
    _style.panel_label(ax, 'a', fontsize=20)

    # (b) after both water levers: what technology cannot fix ---------------
    ax = fig.add_subplot(gs[0, 1])
    cls, _ = water_levers(m, f'EFR{int(round(C.EFR * 100)):02d}')
    cls = cls.loc[d.index]
    st = cls != 'not stressed'
    x = ratio_pos(d['ccs'], d['no_water'], seed=3)
    y = ratio_pos(d['l2'], d['no_water'], seed=4)
    for k in LEVER_ORDER:
        s = (cls == k).values
        gw = d.loc[s, 'cap_MW'].sum() / 1e3
        ax.scatter(x[s], y[s], s=size_of(d.loc[s, 'cap_MW']), color=LEVER_COLOR[k],
                   alpha=0.75, edgecolors='k', linewidths=0.2,
                   label=f'{k} ({gw:.0f} GW)')
    ratio_axis(ax, 'x', 'Withdrawal / available water, after CCS')
    ratio_axis(ax, 'y', 'Withdrawal / available water,\nafter both levers')
    ax.set_xlim(0.5, NOWATER_BAND[1])
    ax.set_xticks([1, 1e2, np.sqrt(np.prod(NOWATER_BAND))])
    ax.set_xticklabels(['1', '100', 'A1<=0'])
    ax.text(0.03, 0.97, 'stressed plants only;\nbelow the dashed line = solved',
            transform=ax.transAxes, ha='left', va='top', fontsize=12,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.8))
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False, markerscale=1.2)
    ax.set_title('Technology levers solve a minority of water limits', fontsize=15)
    _style.panel_label(ax, 'b', fontsize=20)

    # (c) storage: distance each plant must reach --------------------------
    ax = fig.add_subplot(gs[1, 0])
    tot = m['cap_MW'].sum()
    e = reach.merge(m[['pid', 'cap_MW']], on='pid').dropna(subset=['dist_km'])
    e = e.sort_values('dist_km')
    ax.step(e['dist_km'], 100 * e['cap_MW'].cumsum() / tot, where='post',
            color='#2F5D9E', lw=2,
            label='Each plant: distance to its matched sinks (800 km run)')
    g = sto[sto['order'] == 'cost']
    ax.plot(g['radius_km'], g['feasible_cap_pct'], 'o', color='#2F5D9E', ms=9,
            mfc='white', mew=2, label='Separate run at each reach (cheapest first)')
    ax.plot(excl['radius_km'], 100 - excl['short_cap_pct'], 'k--o', lw=1.5,
            label='Exclusive Thiessen, storage volume (SER)')
    ax.set_xlabel('Pipeline distance (km)', fontsize=16)
    ax.set_ylabel('Injection-feasible capacity,\ncumulative (%)', fontsize=16)
    ax.set_xlim(0, 820)
    ax.set_ylim(0, 105)
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=1, frameon=False)
    ax.set_title('Storage limits shrink with pipeline reach', fontsize=15)
    _style.panel_label(ax, 'c', fontsize=20)

    # (d) what that reach costs, plant by plant -----------------------------
    ax = fig.add_subplot(gs[1, 1])
    for rk, c in REACH_COLOR.items():
        s = e['reach_needed_km'] == rk
        ax.scatter(e.loc[s, 'dist_km'], e.loc[s, 'ts_usd_t'],
                   s=size_of(e.loc[s, 'cap_MW']), color=c, alpha=0.8,
                   edgecolors='k', linewidths=0.2,
                   label=f'feasible from {rk} km ({s.sum()})')
    ax.plot(g['radius_km'], g['wavg_ts_usd_t'], '-o', color='#B33A2B', lw=2,
            ms=8, label='Capacity-weighted mean, run at each reach')
    ax.set_xlabel('Pipeline distance to matched sinks (km)', fontsize=16)
    ax.set_ylabel('Transport + storage\n(USD/t captured)', fontsize=16)
    ax.set_xlim(0, 820)
    ax.set_ylim(0, np.nanpercentile(e['ts_usd_t'], 99.5))
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False, markerscale=1.2)
    ax.set_title('...at a modest transport-and-storage cost', fontsize=15)
    _style.panel_label(ax, 'd', fontsize=20)

    _style.save(fig, out_base)


def fig_deliverable(m, curves, comp, plans_all, out_base):
    """R5: cost-optimal retrofits collide with water; deliverable abatement."""
    fig, gs = _grid()
    xlab = 'Cumulative net CO$_2$ avoided (Gt/yr)'

    # (a) cost-only MAC, coloured by which constraint binds ---------------
    ax = fig.add_subplot(gs[0, 0])
    d = m.copy()
    d['state'] = state(d, 'water_stressed')
    d = d.sort_values('capture_usd_t_avoided')
    x0 = (d['avoided_Mt'].cumsum() - d['avoided_Mt']).values
    # bars would hide a shaded band, so the target edges are drawn on top
    for v in C.TARGET_BAND:
        ax.axvline(v / 1e3, color='k', lw=1.0, ls='--', zorder=3)
    ax.bar(x0 / 1e3, d['capture_usd_t_avoided'], width=d['avoided_Mt'] / 1e3,
           align='edge', color=d['state'].map(STATE_COLOR), linewidth=0)
    ax.set_ylim(0, 80)
    ax.set_xlim(0, d['avoided_Mt'].sum() / 1e3)
    ax.set_xlabel(xlab, fontsize=16)
    ax.set_ylabel('Capture cost (USD/t avoided)', fontsize=16)
    ax.legend(handles=[Patch(color=c, label=s) for s, c in STATE_COLOR.items()]
              + [plt.Line2D([], [], color='k', ls='--', lw=1.0,
                            label='0.7-1.0 Gt target')],
              title='Constraint binding', fontsize=12, title_fontsize=12,
              loc='upper left', frameon=True, framealpha=1, edgecolor='none')
    ax.set_title('Cheapest capture first: what the plan picks', fontsize=15)
    _style.panel_label(ax, 'a', fontsize=20)

    # (b) every plant: capture cost vs water stress -------------------------
    ax = fig.add_subplot(gs[0, 1])
    r = water_ratios(m)
    d = m.join(r)
    d = d[d['has_water_data']]
    x = ratio_pos(d['ccs'], d['no_water'], seed=5)
    # plants inside the cheapest 1.0 Gt are drawn solid, the rest faded
    cut = comp.loc[comp['first_Mt_avoided'] == max(TARGETS), 'marginal_usd_t_avoided'].iloc[0]
    cheap = (d['capture_usd_t_avoided'] <= cut).values
    for ok, c, lab in [(True, '#2F5D9E', 'injection-feasible'),
                       (False, '#7f7f7f', 'no injection within reach')]:
        for sel, a, lb in [(~cheap, 0.15, None), (cheap, 0.9, lab)]:
            s = (d['storage_ok'] == ok).values & sel
            ax.scatter(x[s], d.loc[s, 'capture_usd_t_avoided'],
                       s=size_of(d.loc[s, 'cap_MW']), color=c, alpha=a,
                       edgecolors='k', linewidths=0.2, label=lb)
    for t, ls in zip(TARGETS, ['--', ':']):
        mc = comp.loc[comp['first_Mt_avoided'] == t, 'marginal_usd_t_avoided'].iloc[0]
        ax.axhline(mc, color='#B33A2B', lw=1.4, ls=ls,
                   label=f'cheapest {t / 1e3:.1f} Gt cut-off ({mc:.0f} USD/t)')
    ratio_axis(ax, 'x', 'Withdrawal / available water, after CCS')
    ax.set_ylim(15, 80)
    ax.set_ylabel('Capture cost (USD/t avoided)', fontsize=16)
    c7 = comp.iloc[0]
    ax.text(0.03, 0.97,
            f"cheapest {c7['first_Mt_avoided'] / 1e3:.1f} Gt: "
            f"{c7['water_constrained_pct']:.0f}% water-constrained,\n"
            f"{c7['air_cooled_pct']:.0f}% air-cooled, "
            f"{c7['neither_pct']:.0f}% unconstrained",
            transform=ax.transAxes, ha='left', va='top', fontsize=12,
            bbox=dict(facecolor='white', edgecolor='none', alpha=0.85))
    ax.legend(fontsize=11, loc='upper center', bbox_to_anchor=(0.5, -0.17),
              ncol=2, frameon=False, markerscale=1.2)
    ax.set_title('Below the cost cut-off, most capacity is water-stressed', fontsize=15)
    _style.panel_label(ax, 'b', fontsize=20)

    # (c) supply curves of the four plans ----------------------------------
    ax = fig.add_subplot(gs[1, 0])
    _band(ax)
    sty = {'A cost only': ('#999999', '-'), 'B + storage': ('#2F5D9E', '-'),
           'C + water': ('#B33A2B', '-'), 'D + water levers': ('#B33A2B', '--')}
    for k, c in curves.items():
        col, ls = sty[k]
        ax.step(c['cum_Mt'] / 1e3, c['cost'], where='pre', color=col, ls=ls,
                lw=1.8, label=f"{k.replace('water levers', 'water-saving tech')} ({c['cum_Mt'].iloc[-1]/1e3:.2f} Gt)")
    ax.set_ylim(0, 100)
    ax.set_xlim(0, m['avoided_Mt'].sum() / 1e3 * 1.02)
    ax.set_xlabel(xlab, fontsize=16)
    ax.set_ylabel('Marginal full-chain cost\n(USD/t avoided)', fontsize=16)
    ax.legend(fontsize=12, loc='lower right', frameon=True, framealpha=1,
              edgecolor='none')
    ax.set_title(f'Deliverable abatement, {C.MAIN_RADIUS} km pipelines', fontsize=15)
    _style.panel_label(ax, 'c', fontsize=20)

    # (d) maximum deliverable and cost of 1 Gt, by plan and reach ----------
    ax = fig.add_subplot(gs[1, 1])
    _band(ax, axis='y')
    names = list(curves)
    x = np.arange(len(names))
    w = 0.38
    for j, (rad, col) in enumerate([(C.MAIN_RADIUS, '#2F5D9E'), (500, '#7FB8DA')]):
        g = plans_all[plans_all['radius_km'] == rad].set_index('plan').reindex(names)
        xx = x + (j - 0.5) * w
        ax.bar(xx, g['max_Mt_avoided'] / 1e3, w, color=col, edgecolor='k',
               lw=0.5, label=f'{rad} km reach')
        tgt = max(TARGETS)
        for xi, v, c in zip(xx, g['max_Mt_avoided'] / 1e3,
                            g[f'average_usd_t@{tgt}']):
            ax.text(xi, v + 0.06, 'n/a' if np.isnan(c) else f'{c:.0f}',
                    ha='center', va='bottom', fontsize=11.5)
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace('water levers', 'water-saving tech').replace(' ', '\n', 1)
                        for n in names], fontsize=13)
    ax.set_ylabel('Maximum deliverable (Gt/yr avoided)', fontsize=16)
    ax.set_ylim(0, plans_all['max_Mt_avoided'].max() / 1e3 * 1.18)
    ax.text(0.98, 0.98, 'labels: average USD/t to reach 1.0 Gt',
            transform=ax.transAxes, ha='right', va='top', fontsize=12,
            color='#555555')
    ax.legend(fontsize=12, loc='upper center', bbox_to_anchor=(0.5, -0.2),
              ncol=2, frameon=False)
    ax.set_title('1.0 Gt needs water-saving tech or longer pipelines',
                 fontsize=15)
    _style.panel_label(ax, 'd', fontsize=20)

    _style.save(fig, out_base)


# --------------------------------------------------------------------------
def main():
    m = load()
    levers = lever_table(m)
    m, curves = plans(m)
    comp = cheap_set_composition(m)
    pt = plan_table(curves)
    sto, excl = storage_reach()

    # the same plans with a 500 km pipeline reach
    m500 = load(radius=500)
    _, curves500 = plans(m500)
    pt500 = plan_table(curves500)
    pt.insert(0, 'radius_km', C.MAIN_RADIUS)
    pt500.insert(0, 'radius_km', 500)
    plans_all = pd.concat([pt, pt500], ignore_index=True)

    with pd.ExcelWriter(C.OUTDIR + '/r2_cost_feasibility.xlsx') as xw:
        levers.to_excel(xw, sheet_name='water_levers', index=False)
        comp.to_excel(xw, sheet_name='cheap_set', index=False)
        plans_all.to_excel(xw, sheet_name='plans', index=False)
        sto.to_excel(xw, sheet_name='storage_shared', index=False)
        excl.to_excel(xw, sheet_name='storage_exclusive', index=False)
        stress_origin(m).to_excel(xw, sheet_name='stress_origin', index=False)
        m[['pid', 'province', 'cool', 'cap_MW', 'captured_svc_Mt', 'avoided_Mt',
           'capture_usd_per_t', 'ts_usd_t', 'capture_usd_t_avoided',
           'fullchain_usd_t_avoided', 'dist_km', 'storage_ok',
           'water_stressed', 'water_ok_levers']].to_excel(
            xw, sheet_name='plant_level', index=False)

    origin = stress_origin(m)
    out4 = C.DRAFT_FIGDIR + '/FigS_r2_water_storage_plants'
    reach = reach_needed()
    fig_constraint_nature(m, origin, levers, sto, excl, reach, out4)
    with pd.ExcelWriter(out4 + '.xlsx') as xw:
        levers.to_excel(xw, sheet_name='a_water_levers', index=False)
        origin.to_excel(xw, sheet_name='b_stress_origin', index=False)
        pd.concat([sto, excl.assign(order='exclusive')]).to_excel(
            xw, sheet_name='c_d_storage_reach', index=False)
        m[['pid', 'cap_MW', 'cool']].join(water_ratios(m)).merge(
            reach, on='pid', how='left').to_excel(
            xw, sheet_name='plant_points', index=False)

    out5 = C.DRAFT_FIGDIR + '/FigS_r2_cost_plants'
    fig_deliverable(m, curves, comp, plans_all, out5)
    with pd.ExcelWriter(out5 + '.xlsx') as xw:
        comp.to_excel(xw, sheet_name='b_cheap_set', index=False)
        m[['pid', 'cap_MW', 'cool', 'avoided_Mt', 'capture_usd_t_avoided',
           'storage_ok', 'water_stressed']].join(water_ratios(m)).to_excel(
            xw, sheet_name='b_plant_points', index=False)
        for k, c in curves.items():
            c.to_excel(xw, sheet_name='c_curve_' + k.split()[0], index=False)
        plans_all.to_excel(xw, sheet_name='d_plans', index=False)

    pd.set_option('display.width', 250)
    print(f"net CO2 avoided, whole fleet: {m['avoided_Mt'].sum():,.0f} Mt/yr")
    print('\nWATER LEVERS (capacity GW)')
    print(levers[['EFR', 'stressed_plants', 'stressed_GW'] +
                 [f'{k} | GW' for k in LEVER_ORDER]].round(1).to_string(index=False))
    print('\nCHEAPEST-FIRST PLAN: composition of the first X Mt/yr avoided')
    print(comp.round(1).to_string(index=False))
    print('\nPLANS (Mt avoided, USD/t avoided)')
    print(plans_all.round(1).to_string(index=False))
    print('\nSTRESS ORIGIN (GW)')
    print(origin.round(1).to_string(index=False))
    print('\nwrote r2_cost_feasibility.xlsx + FigS_r2_water_storage_plants + FigS_r2_cost_plants')


if __name__ == '__main__':
    main()
