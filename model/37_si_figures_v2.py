# -*- coding: utf-8 -*-
"""Step 37 -- supplementary figures of the consumption-based storyline (v2).

    FigS_v2_city_water   prefecture freshwater budget: water left unconsumed today,
                         and inflow allocated by transfers, by province
    FigS_v2_sensitivity  response of the energy choice to the price of local water
                         under alternative heat-pump and firming assumptions
                         (sensitivity runs of step 33: HP_COP=3.4 -> sens_mvr,
                         HP_CAPEX=0.9 -> sens_capex; HP_COP=2.2 -> sens_cop22; firming adds 20 USD/MWh to
                         wind and PV electricity)
    FigS_v2_cooling      consumption added per t avoided by cooling technology,
                         and plants for which external energy is cheaper
    FigS_v2_eco_more     utilisation x retrofit surfaces for external energy and
                         for the 20% threshold
    FigS_v2_withdrawal   withdrawal-based scenario (step 39) against the consumption basis
    FigS_v2_uncertainty  validation of IECM water intensities and Monte Carlo (step 40)
    FigS_v2_biomass      residue resource and haulage of the biomass option (step 48)
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import _r2_config as C
import _style

_style.FONT_MIN, _style.FONT_MAX, _style.PANEL_PT = 7.0, 9.0, 10.0      # as 35_figures_v2

f35 = __import__('importlib').import_module('35_figures_v2')
OUT = C.FIGDIR


def label(ax, t):
    ax.text(-0.02, 1.02, t, transform=ax.transAxes, fontsize=22, fontweight='bold', ha='right',
            va='bottom')


def tidy(ax):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)


def wq(v, w, qs):
    o = np.argsort(v)
    v, w = np.asarray(v)[o], np.asarray(w)[o]
    cw = (np.cumsum(w) - 0.5 * w) / w.sum()
    return [float(np.interp(q, cw, v)) for q in qs]


def city_water(P):
    E = pd.read_excel(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'), 'city').set_index('city')
    xy = P.groupby('city').apply(lambda g: pd.Series({
        'lon': np.average(g.lon, weights=g.cap_MW), 'lat': np.average(g.lat, weights=g.cap_MW),
        'province': g.province.iloc[0]}), include_groups=False)
    E = E.join(xy, how='inner')
    fig = plt.figure(figsize=(18, 7.4))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.25)
    ax = fig.add_subplot(gs[0])
    ins = _style.china_map(ax, inset=True)
    d = E.sort_values('today', ascending=False)
    sc = _style.map_scatter(ax, ins, d.lon, d.lat, c=d['today'].clip(-0.2, 1), cmap='RdYlBu', vmin=-0.2,
                            vmax=1, s=np.sqrt(d.GW * 1e3) * 1.3, edgecolors='#555555', linewidths=0.3,
                            zorder=5)
    cb = fig.colorbar(sc, ax=ax, orientation='horizontal', fraction=0.045, pad=0.02, aspect=40,
                      extend='min')
    cb.set_label('Share of available water left unconsumed today (coal cooling included)', fontsize=12)
    _style.size_legend(ax, values=(5, 20, 50), loc='upper left', bbox=(0.0, 1.0), fontsize=12,
                       title='Coal capacity of the prefecture (GW)',
                       size_fn=lambda gw: np.sqrt(np.asarray(gw, float) * 1e3) * 1.3)
    label(ax, 'a')
    ax = fig.add_subplot(gs[1])
    t = E.groupby('province')[['yellow', 'snwd_mr', 'snwd_er', 'quota_in']].sum()
    t = t[t.sum(axis=1) > 0].sort_values('yellow')
    y = np.arange(len(t))
    ax.barh(y, t.yellow, color='#C9A227', label='Yellow River mainstem allocation')
    ax.barh(y, t.snwd_mr, left=t.yellow, color='#2E5E9E', label='SNWD Middle Route')
    ax.barh(y, t.snwd_er, left=t.yellow + t.snwd_mr, color='#7FA7D1', label='SNWD East Route')
    ax.barh(y, t.quota_in, left=t.yellow + t.snwd_mr + t.snwd_er, color='#9A9A9A',
            label='Other inflows (water-use control targets)')
    names = [C.PROV_EN[k] for k in t.index]          # KeyError if a province lacks an English name
    ax.set_yticks(y, names, fontsize=12)
    ax.set_xlabel('Inflow allocated to cities with coal plants (10$^8$ m$^3$ yr$^{-1}$)', fontsize=12)
    ax.legend(frameon=False, fontsize=11, loc='upper right', bbox_to_anchor=(1.0, 0.74))
    tidy(ax)
    label(ax, 'b')
    out = os.path.join(OUT, 'FigS_v2_city_water')
    _style.save(fig, out)
    E.to_excel(out + '.xlsx')


def response(L, P, firm=0.0):
    L0 = L[L.pid.isin(P.loc[P.ts_src != 'none', 'pid'])].copy()
    re = L0.option.str.startswith(('Wind', 'PV'))
    L0.loc[re, 'cost_total'] += L0.loc[re, 'elec_TWh'] * 1e6 * firm
    rows = []
    for pw in [0, 0.25, 0.5, 1, 2, 4, 8, 16, 32]:
        L = f35.bio_eq(L0, min(pw, 16))           # biomass priced for its choosers (step 49)
        L['usd_t'] = L.cost_total / L.avoided_t
        L['c_t'] = L.local_c_m3 / L.avoided_t
        W = L.pivot(index='pid', columns='option', values='usd_t')
        Wc = L.pivot(index='pid', columns='option', values='c_t')
        cap = P.set_index('pid').loc[W.index, 'cap_MW']
        ch = (W + pw * Wc).idxmin(axis=1)
        rows.append(dict(pw=pw, ext_share=100 * cap[ch != 'Coal loop'].sum() / cap.sum()))
    return pd.DataFrame(rows)


def sensitivity(L, P):
    runs = {'Central (heat pump COP 2.5)': (L, 0.0)}
    for name, f in [('Heat pump COP 2.2 (DEA, steam)', 'sens_cop22.pkl'), ('MVR heat pump, COP 3.4', 'sens_mvr.pkl'),
                    ('Heat-pump capex 0.9 M EUR/MW', 'sens_capex.pkl')]:
        D = pd.read_pickle(os.path.join(C.OUTDIR, 'sensitivity', f))
        runs[name] = (D['long'], 0.0)
    runs['Firming +20 USD/MWh (wind, PV)'] = (L, 20.0)
    fig, ax = plt.subplots(figsize=(9, 6))
    rows = []
    for (name, (l, firm)), c in zip(runs.items(), ['k', '#8C8C8C', '#2E5E9E', '#3E9C8A', '#C0503A']):
        r = response(l, P, firm)
        ax.plot(r.pw, r.ext_share, 'o-', color=c, lw=2, label=name)
        rows.append(r.assign(run=name))
    ax.axvspan(0.1 / C.CNY_PER_USD, 2.33 / C.CNY_PER_USD, color='#E3F1E3', zorder=0)   # observed prices, as Fig 5
    ax.set_xscale('symlog', linthresh=0.25)
    ax.set_xlabel('Price of local water consumed (USD m$^{-3}$)', fontsize=13)
    ax.set_ylabel('Capacity choosing external energy (%)', fontsize=13)
    ax.legend(frameon=False, fontsize=11)
    tidy(ax)
    out = os.path.join(OUT, 'FigS_v2_sensitivity')
    _style.save(fig, out)
    pd.concat(rows).to_excel(out + '.xlsx', index=False)


def cooling(L, P):
    info, W, Wc = f35.implied_value(f35.bio_eq(L[L.pid.isin(P.loc[P.ts_src != 'none', 'pid'])], 0), P)
    lc = L[L.option == 'Coal loop'].set_index('pid')
    p = P.set_index('pid')
    per = (lc.local_c_m3 / lc.avoided_t)
    fig = plt.figure(figsize=(18, 6.8))
    gs = fig.add_gridspec(1, 2, width_ratios=[0.8, 1.3], wspace=0.2)
    ax = fig.add_subplot(gs[0])
    rows = []
    for i, g in enumerate(C.COOL_ORDER):
        sel = p.index[p.cool == g]
        q = wq(per[sel].values, p.loc[sel, 'cap_MW'].values, (0.1, 0.25, 0.5, 0.75, 0.9))
        ax.add_patch(plt.Rectangle((i - 0.25, q[1]), 0.5, q[3] - q[1], facecolor=C.COOL_COLOR[g],
                                   edgecolor='k', lw=0.8))
        ax.plot([i - 0.25, i + 0.25], [q[2]] * 2, color='k', lw=1.6)
        ax.plot([i, i], [q[0], q[1]], color='k', lw=0.8)
        ax.plot([i, i], [q[3], q[4]], color='k', lw=0.8)
        ax.text(i, q[4] + 0.1, f'{q[2]:.2f}', ha='center', fontsize=11)
        rows.append(dict(cool=g, p10=q[0], p25=q[1], p50=q[2], p75=q[3], p90=q[4]))
    ax.set_xticks(range(len(C.COOL_ORDER)), C.COOL_ORDER, fontsize=12)
    ax.set_xlim(-0.6, len(C.COOL_ORDER) - 0.4)
    ax.set_ylabel('Consumption added per t CO$_2$ avoided (m$^3$)', fontsize=13)
    tidy(ax)
    label(ax, 'a')
    ax = fig.add_subplot(gs[1])
    ins = _style.china_map(ax, inset=True)
    q = info.join(p[['lon', 'lat']])
    base = q[q.dcost_usd_t > 0]
    _style.map_scatter(ax, ins, base.lon, base.lat, s=np.sqrt(base.cap_MW) * 1.2, color='#D0D0D0',
                       edgecolors='none', zorder=3, label='Coal loop cheapest')
    cols = {'Natural gas': '#E8A33D', 'PV + e-boiler': '#C0503A', 'Wind + e-boiler': '#2E5E9E',
            'PV + heat pump': '#8E3B2E', 'Wind + heat pump': '#1E3C66', 'Grid': '#555555',
            'Biomass': '#3E9C8A'}
    cheap = q[q.dcost_usd_t <= 0]
    for o, g in cheap.groupby('best_ext'):
        _style.map_scatter(ax, ins, g.lon, g.lat, s=np.sqrt(g.cap_MW) * 3, color=cols.get(o, 'k'),
                           edgecolors='k', linewidths=0.3, zorder=5, label=f'{o} cheapest')
    ax.legend(frameon=False, fontsize=11, loc='lower left')
    _style.size_legend(ax, values=(300, 1000, 3000), loc='upper left', bbox=(0.0, 1.0), fontsize=12,
                       title='Plant capacity (MW); coloured markers enlarged 2.5x',
                       size_fn=lambda mw: np.sqrt(np.asarray(mw, float)) * 1.2)
    label(ax, 'b')
    out = os.path.join(OUT, 'FigS_v2_cooling')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        pd.DataFrame(rows).to_excel(xw, sheet_name='a_per_t', index=False)
        cheap.to_excel(xw, sheet_name='b_external_cheaper')


def eco_more():
    S = pd.read_excel(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'), 'surface')
    fig, axs = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw=dict(wspace=0.35))
    for ax, (en, col, lab, t) in zip(axs, [('ext', 'GW_below_50', '< 50% left, external energy', 'a'),
                                           ('coal', 'GW_below_20', '< 20% left, coal loop', 'b')]):
        h = S[S.energy == en].pivot(index='hours', columns='retrofit', values=col)
        im = ax.imshow(h.values, origin='lower', aspect='auto', cmap='Reds',
                       extent=[-0.05, 1.05, h.index.min() - 217, h.index.max() + 217])
        ax.axhline(4333, color='k', ls=':', lw=1)
        ax.set_xlabel('Share of fleet capacity retrofitted', fontsize=13)
        ax.set_ylabel('Generation hours (fleet mean)', fontsize=13)
        fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03).set_label(f'Capacity in cities with {lab} (GW)',
                                                                    fontsize=11)
        label(ax, t)
    out = os.path.join(OUT, 'FigS_v2_eco_more')
    _style.save(fig, out)


def withdrawal():
    """Withdrawal-based scenario (step 39) against the consumption basis (step 34)."""
    Tc = pd.read_excel(os.path.join(C.OUTDIR, 'r2_eco_share.xlsx'), 'tradeoff')
    Tc = Tc[Tc.radius == 250]
    X = pd.ExcelFile(os.path.join(C.OUTDIR, 'r2_withdrawal_scenario.xlsx'))
    Tw, Ew, cool = X.parse('tradeoff'), X.parse('city'), X.parse('by_cooling').set_index('cool')
    fig, axs = plt.subplots(1, 3, figsize=(21, 6.6), gridspec_kw=dict(width_ratios=[1.25, 1, 1], wspace=0.38))
    ax = axs[0]
    ax.axhspan(0.7, 1.0, color='#E6E6E6', zorder=0)
    for T, ls, base in [(Tc, '-', 'consumption'), (Tw, '--', 'withdrawal')]:
        for en, c, lab in [('coal', '#C0503A', 'coal loop'), ('ext', '#2E5E9E', 'wind or PV')]:
            t = T[T.energy == en].sort_values('phi')
            ax.plot(t.phi * 100, t.deliverable_Gt, color=c, ls=ls, lw=2.3, label=f'{base.capitalize()}, {lab}')
    ax.set_xlabel('Share of available water reserved for ecosystems (%)', fontsize=13)
    ax.set_ylabel('Deliverable abatement (Gt CO$_2$ yr$^{-1}$)', fontsize=13)
    ax.set_xlim(0, 90)
    ax.set_ylim(0, 2.8)
    ax.legend(frameon=False, fontsize=11, loc='upper right')
    tidy(ax)
    label(ax, 'a')
    ax = axs[1]
    order = [k for k in C.COOL_ORDER if k in cool.index]
    x = np.arange(len(order))
    ax.bar(x - 0.2, cool.loc[order, 'dW'], 0.4, color='#7FA7D1', label='Added withdrawal')
    ax.bar(x + 0.2, cool.loc[order, 'dC'], 0.4, color='#C0503A', label='Added consumption')
    ax.set_xticks(x, order, fontsize=12)
    ax.set_ylabel('Water added by capture (10$^8$ m$^3$ yr$^{-1}$)', fontsize=13)
    ax.legend(frameon=False, fontsize=11)
    tidy(ax)
    label(ax, 'b')
    ax = axs[2]
    for k, c, ls, lab in [('today', 'k', '-', 'Today'), ('CCS coal loop', '#C0503A', '-', 'Full CCS, coal loop'),
                          ('CCS external', '#2E5E9E', '--', 'Full CCS, external')]:
        o = np.argsort(Ew[k].values)
        cw = np.cumsum(Ew.GW.values[o]) / Ew.GW.sum()
        ax.step(np.clip(Ew[k].values[o], 0, 2), cw * 100, where='post', color=c, ls=ls, lw=2, label=lab)
    for th in (0.2, 0.4, 1.0):
        ax.axvline(th, color='#9E9E9E', lw=0.8, ls=':')
    ax.set_xlim(0, 2)
    ax.set_xlabel('Withdrawal-to-availability ratio', fontsize=13)
    ax.set_ylabel('Cumulative share of fleet capacity (%)', fontsize=13)
    ax.legend(frameon=False, fontsize=11, loc='lower right')
    tidy(ax)
    label(ax, 'c')
    out = os.path.join(OUT, 'FigS_v2_withdrawal')
    _style.save(fig, out)


def uncertainty():
    """Validation of IECM water intensities and Monte Carlo results (step 40)."""
    X = pd.ExcelFile(os.path.join(C.OUTDIR, 'r2_validation_uncertainty.xlsx'))
    v, mc, sp = X.parse('validation'), X.parse('mc_draws'), X.parse('mc_spearman', index_col=0)
    mc = mc[mc.draw > 0]
    fig, axs = plt.subplots(1, 3, figsize=(22, 6.4), gridspec_kw=dict(width_ratios=[1.1, 1, 1], wspace=0.55))
    ax = axs[0]
    sizes = ['<300', '300', '600', '1000']
    x = np.arange(len(sizes))
    cl = v[v.cool == 'CL'].set_index('size').reindex(sizes)
    ax.fill_between(x, cl.quota_new, cl.quota_general, color='#D9E8D9', label='Quota: new-build to existing (CL)')
    ax.plot(x, cl.quota_advanced, color='#2E7D32', ls=':', lw=1.5, label='Quota: advanced (CL)')
    ax.plot(x, cl.withdrawal_m3_MWh, 'o-', color=C.COOL_COLOR['CL'], lw=2, ms=9, label='IECM, CL')
    for k in ('DAC', 'IAC'):
        a = v[v.cool == k].set_index('size').reindex(sizes)
        ax.plot(x, a.withdrawal_m3_MWh, 's-', color=C.COOL_COLOR[k], lw=2, ms=8, label=f'IECM, {k}')
    air = v[v.cool == 'DAC'].set_index('size').reindex(sizes)
    ax.fill_between(x, air.quota_new, air.quota_general, color='#F3E3C8', label='Quota: new-build to existing (air)')
    ax.set_xticks(x, ['< 300', '300', '600', '1,000'], fontsize=12)
    ax.set_xlabel('Unit size class (MW)', fontsize=13)
    ax.set_ylabel('Withdrawal per gross MWh (m$^3$)', fontsize=13)
    ax.set_ylim(0, 3.6)
    ax.legend(frameon=False, fontsize=10, loc='upper center', bbox_to_anchor=(0.45, -0.16), ncol=2)
    tidy(ax)
    label(ax, 'a')
    ax = axs[1]
    lo_ = np.floor(min(mc.phi_1Gt_coal.min(), mc.phi_1Gt_ext.min()) * 50) / 50
    hi_ = np.ceil(max(mc.phi_1Gt_coal.max(), mc.phi_1Gt_ext.max()) * 50) / 50
    bins = np.linspace(lo_, hi_, int(round((hi_ - lo_) / 0.01)) + 1)
    ax.hist(mc.phi_1Gt_coal * 100, bins=bins * 100, color='#C0503A', alpha=0.7, label='Coal loop')
    ax.hist(mc.phi_1Gt_ext * 100, bins=bins * 100, color='#2E5E9E', alpha=0.55, label='Wind or PV')
    ax.set_xlabel('Largest reserve allowing 1.0 Gt yr$^{-1}$ (%)', fontsize=13)
    ax.set_ylabel('Monte Carlo draws', fontsize=13)
    ax.legend(frameon=False, fontsize=11)
    tidy(ax)
    label(ax, 'b')
    ax = axs[2]
    names = {'R': 'Local renewable water', 'Uo': 'Other users', 'YR': 'Yellow River allocation',
             'SNWD': 'SNWD transfers', 'C0': 'Baseline coal water', 'E': 'Capture energy', 'u': 'Generation hours',
             'S': 'Injection capacity'}
    y = np.arange(len(sp))
    ax.barh(y + 0.2, sp['phi_1Gt_coal'], 0.4, color='#C0503A', label='Reserve for 1.0 Gt')
    ax.barh(y - 0.2, sp['cities_drop_gt5pp'], 0.4, color='#E8A33D', label='Hotspot prefectures (> 5 pp)')
    ax.axvline(0, color='k', lw=0.8)
    ax.set_yticks(y, [names[k] for k in sp.index], fontsize=12)
    ax.invert_yaxis()
    ax.set_xlim(-1, 1)
    ax.set_xlabel('Spearman rank correlation with the input', fontsize=13)
    ax.legend(frameon=False, fontsize=10.5, loc='upper center', bbox_to_anchor=(0.3, -0.16), ncol=1)
    tidy(ax)
    label(ax, 'c')
    out = os.path.join(OUT, 'FigS_v2_uncertainty')
    _style.save(fig, out)


def biomass():
    """(a) agricultural + forestry residues (10 km cells) and each plant's mean
    haul; (b) fleet fuel need against the national resource, by delivered cost."""
    from pyproj import Transformer
    from matplotlib.colors import LogNorm
    c48 = __import__('importlib').import_module('48_biomass_supply')
    D = pd.read_pickle(os.path.join(C.OUTDIR, 'r2_biomass_supply.pkl'))
    b, summ = D['plant'], D['summary']
    cells, crs = c48.load_cells()
    tf = Transformer.from_crs(crs.to_wkt(), 'EPSG:4326', always_xy=True)
    lon, lat = tf.transform(cells['x'].values, cells['y'].values)
    dens = cells['GJ'].values / 100 / 1e3          # TJ per km2
    fig = plt.figure(figsize=(19, 7.2))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 1], wspace=0.22)
    ax = fig.add_subplot(gs[0])
    ins = _style.china_map(ax, inset=True)
    o = np.argsort(dens)
    hm = _style.map_scatter(ax, ins, lon[o], lat[o], c=dens[o], s=1.2, marker='s', cmap='YlGn',
                            norm=LogNorm(vmin=0.05, vmax=20), linewidths=0, zorder=2)
    cb = fig.colorbar(hm, ax=ax, shrink=0.6, pad=0.01)
    cb.set_label('Residue energy (TJ km$^{-2}$ yr$^{-1}$)', fontsize=12)
    km = b['avg_km'].values
    hp = _style.map_scatter(ax, ins, b['lon'], b['lat'], c=km, s=_style.cap_size(b['cap_MW'], 1.0),
                            cmap='magma_r', vmin=0, vmax=400, edgecolors='k', linewidths=0.3, zorder=4)
    cb2 = fig.colorbar(hp, ax=ax, shrink=0.6, pad=0.06, location='left')
    cb2.set_label('Mean haul of domestic residues (km, straight line)', fontsize=12)
    _style.size_legend(ax, k=1.0, values=(300, 1000, 3000), loc='upper left', bbox=(0.0, 1.0),
                       fontsize=11, title='Plant capacity (MW)')
    label(ax, 'a')
    ax = fig.add_subplot(gs[1])
    t = b.sort_values('usd_per_GJ')
    x = np.r_[0, np.cumsum(t['fuel_GJ'].values) / 1e9]
    ax.step(x, np.r_[t['usd_per_GJ'].values[0], t['usd_per_GJ'].values], where='pre', color='#3E9C8A', lw=2)
    ax.axvline(summ['resource_EJ'], color='k', ls='--', lw=1.2)
    ax.text(summ['resource_EJ'] * 0.98, 0.95, f"national residues\n{summ['resource_EJ']:.1f} EJ",
            transform=ax.get_xaxis_transform(), ha='right', va='top', fontsize=11)
    ax.axhline(summ['import_usd_per_GJ'], color='0.4', ls=':', lw=1.2)
    ax.text(0.02, summ['import_usd_per_GJ'], 'imported pellets', transform=ax.get_yaxis_transform(),
            va='bottom', fontsize=11, color='0.3')
    ax.text(0.03, 0.80, f"fleet need {summ['need_EJ']:.1f} EJ\n"
            f"domestic residues {summ['domestic_EJ']:.1f} EJ\n"
            f"imported pellets {summ['import_EJ']:.1f} EJ ({summ['import_share_pct']:.0f}%)",
            transform=ax.transAxes, va='top', fontsize=11)
    ax.set_xlabel('Cumulative biomass fuel of the fleet (EJ yr$^{-1}$)', fontsize=13)
    ax.set_ylabel('Delivered biomass cost of the plant (USD GJ$^{-1}$)', fontsize=13)
    ax.set_xlim(0, max(x[-1], summ['resource_EJ']) * 1.05)
    ax.set_ylim(0, summ['import_usd_per_GJ'] * 1.15)
    tidy(ax)
    label(ax, 'b')
    out = os.path.join(OUT, 'FigS_v2_biomass')
    _style.save(fig, out)
    with pd.ExcelWriter(out + '.xlsx') as xw:
        summ.rename('value').to_frame().to_excel(xw, sheet_name='summary')
        b.to_excel(xw, sheet_name='plant', index=False)


def main():
    L, P = f35.load()
    city_water(P)
    sensitivity(L, P)
    cooling(L, P)
    eco_more()
    withdrawal()
    uncertainty()
    biomass()
    print('wrote FigS_v2_*')


if __name__ == '__main__':
    main()
