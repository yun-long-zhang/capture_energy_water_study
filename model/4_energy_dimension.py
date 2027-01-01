# -*- coding: utf-8 -*-
"""SI figure + mechanism: the energy penalty is a technology attribute.

Scope decision (user, 2026-09-29)
--------------------------------
Resource endowment in this paper has TWO axes: water and carbon.  The energy
penalty is NOT a third resource axis, because it is set by the cooling system
and steam parameters rather than by geography:

    eta^2 of energy_penalty by resource archetype  = 0.018
    eta^2 of energy_penalty by cooling technology   = 0.438

So energy appears here in exactly two roles, and nowhere else in the paper:

  1. An SI figure showing the RANGE of the penalty across cooling technologies.
     This is the only place the penalty itself is shown.

  2. A mechanism: the penalty propagates into the water and carbon accounts.
     The retrofit cuts net output, so to still deliver the DESIGNED generation
     the plant must work harder (higher load / longer hours / extra capacity):

         service_scale = gen0 / gen1      (median 1.17, i.e. +17%)

     Everything the plant consumes scales by that one factor, because it is all
     driven by the same additional fuel burn:

         fuel, water withdrawal, water consumption, gross CO2   all x scale

     This is a WITHIN-plant mechanism.  It does not contradict the paper's
     BETWEEN-plant finding that water and carbon constraints are independent
     (V ~ 0.10): a plant's own retrofit can amplify its own demands strongly
     regardless of whether it is short of water or storage.

Outputs
    outputs/r2_energy_mechanism.xlsx
    figures/FigS_r2_energy_penalty.(png|pdf|xlsx)   <- the SI box plot
"""
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

import _r2_config as C
import _style

ORDER = C.COOL_ORDER


def load():
    m = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level')
    m['cool'] = m['cool_dom']
    m['is_air'] = m['cool'].isin(['DAC', 'IAC'])
    return m


def penalty_range(m):
    """The penalty distribution per cooling technology -- the SI content."""
    rows = []
    for k in ORDER:
        d = m[m['cool'] == k]
        if not len(d):
            continue
        s = d['energy_penalty']
        rows.append({
            'cooling': k,
            'n_plants': len(d),
            'capacity_GW': d['cap_MW'].sum() / 1000,
            'capacity_pct': 100 * d['cap_MW'].sum() / m['cap_MW'].sum(),
            'penalty_min': s.min(),
            'penalty_p25': s.quantile(.25),
            'penalty_median': s.median(),
            'penalty_p75': s.quantile(.75),
            'penalty_max': s.max(),
            'eta_drop_median_pp': d['eta_drop_pp'].median(),
            'eta0_median_pct': d['eta0_pct'].median(),
            'heat_median_GJ_per_MWh': d['heat_GJ_per_MWh'].median(),
        })
    return pd.DataFrame(rows)


def service_chain(m):
    """The penalty propagates into water and carbon (constant service)."""
    scale = m['service_scale']
    cv_ef = m['coal_cv_GJ_per_t'] * m['ef_t_per_GJ']
    e0 = (m['fuel0_t'] * cv_ef).sum()
    e_hours = (m['fuel1_t'] * cv_ef * (1 - C.CAPTURE_RATE)).sum()
    e_service = (m['fuel1_t'] * scale * cv_ef * (1 - C.CAPTURE_RATE)).sum()
    rows = [
        {'metric': 'Electricity delivered', 'constant_hours': m['gen1_BkWh'].sum(),
         'constant_service': m['gen0_BkWh'].sum(), 'unit': 'TWh/yr'},
        {'metric': 'Water withdrawal', 'constant_hours': m['ccs_withdrawal_hours_亿m3'].sum() / 10,
         'constant_service': m['ccs_withdrawal_亿m3'].sum() / 10, 'unit': 'km3/yr'},
        {'metric': 'Water consumption', 'constant_hours': m['ccs_consumption_hours_亿m3'].sum() / 10,
         'constant_service': m['ccs_consumption_亿m3'].sum() / 10, 'unit': 'km3/yr'},
        {'metric': 'Residual CO2', 'constant_hours': e_hours / 1e6,
         'constant_service': e_service / 1e6, 'unit': 'Mt/yr'},
        {'metric': 'Net CO2 avoided (%)', 'constant_hours': 100 * (e0 - e_hours) / e0,
         'constant_service': 100 * (e0 - e_service) / e0, 'unit': '%'},
    ]
    t = pd.DataFrame(rows)
    summary = {
        'service_scale_median': scale.median(),
        'service_scale_p5': scale.quantile(.05),
        'service_scale_p95': scale.quantile(.95),
        'output_retained_pct': 100 * m['gen1_BkWh'].sum() / m['gen0_BkWh'].sum(),
        'nominal_capture_pct': 100 * C.CAPTURE_RATE,
        'net_avoided_hours_pct': 100 * (e0 - e_hours) / e0,
        'net_avoided_service_pct': 100 * (e0 - e_service) / e0,
        'withdrawal_increase_hours_pct': 100 * (
            m['ccs_withdrawal_hours_亿m3'].sum() / m['base_withdrawal_亿m3'].sum() - 1),
        'withdrawal_increase_service_pct': 100 * (
            m['ccs_withdrawal_亿m3'].sum() / m['base_withdrawal_亿m3'].sum() - 1),
        'consumption_increase_hours_pct': 100 * (
            m['ccs_consumption_hours_亿m3'].sum() / m['base_consumption_亿m3'].sum() - 1),
        'consumption_increase_service_pct': 100 * (
            m['ccs_consumption_亿m3'].sum() / m['base_consumption_亿m3'].sum() - 1),
    }
    return t, summary


def chain_correlation(m):
    """"Does the penalty also correlate with demand across plants?"""
    out = []
    for lab, a, b in [
            ('service_scale', 'service_scale', 'withdrawal_m3_per_MWh'),
            ('service_scale', 'service_scale', 'consumption_m3_per_MWh'),
            ('energy_penalty', 'energy_penalty', 'withdrawal_m3_per_MWh')]:
        s = pd.DataFrame({'a': m[a], 'b': m[b]}).dropna()
        r, p = stats.spearmanr(s['a'], s['b'])
        out.append({'pair': f'{lab} vs {b}', 'rho': r, 'p_value': p, 'n': len(s)})
    return pd.DataFrame(out)


def is_technology_attribute(m):
    """The evidence that energy must not be a third resource axis."""
    def eta2(groups):
        all_v = np.concatenate([g.dropna().values for g in groups])
        gm = all_v.mean()
        ss_b = sum(len(g.dropna()) * (g.dropna().mean() - gm) ** 2 for g in groups)
        return ss_b / ((all_v - gm) ** 2).sum()

    rows = []
    for lab, var in [('Energy penalty', 'energy_penalty'),
                     ('Water availability', 'R_per_MWh'),
                     ('Storage adequacy', 'SER_store_total')]:
        rows.append({
            'variable': lab,
            'by_cooling': eta2([m.loc[m['cool'] == k, var] for k in ORDER]),
            'by_province': eta2([m.loc[m['province'] == p, var]
                                 for p in m['province'].unique()]),
        })
    t = pd.DataFrame(rows)
    t['dominant'] = t[['by_cooling', 'by_province']].idxmax(axis=1)
    return t


# --------------------------------------------------------------------------
def figure_si(m, pr, out_base):
    """SI figure: the energy penalty by cooling technology (one panel)."""
    names = {'CL': 'Closed-loop\nwet', 'OT': 'Once-through\nfreshwater',
             'DAC': 'Direct\nair', 'IAC': 'Indirect\nair', 'SEA': 'Seawater\nonce-through'}
    fig = plt.figure(figsize=(10.8, 5.6))
    ax = fig.add_axes([0.10, 0.17, 0.68, 0.78])
    _style.box_key(fig.add_axes([0.80, 0.30, 0.19, 0.55]), whis=(5, 95), fontsize=12)
    data = [m.loc[m['cool'] == k, 'energy_penalty'].dropna().values for k in ORDER]
    bp = ax.boxplot(data, widths=0.55, showfliers=False, whis=(5, 95),
                    patch_artist=True, medianprops=dict(color='k', lw=1.8))
    for patch, k in zip(bp['boxes'], ORDER):
        patch.set_facecolor(C.COOL_COLOR[k]); patch.set_alpha(0.85)
        patch.set_edgecolor('k'); patch.set_linewidth(0.6)
    for i, r in enumerate(pr.set_index('cooling').loc[ORDER].itertuples()):
        ax.text(i + 1, 0.087, f'{r.penalty_median:.3f}\n{r.capacity_GW:.0f} GW',
                ha='center', va='bottom', fontsize=11)
    ax.set_xticks(range(1, len(ORDER) + 1))
    ax.set_xticklabels([names[k] for k in ORDER], fontsize=12)
    ax.set_ylabel('Energy penalty (fraction of net output)', fontsize=13)
    ax.set_ylim(0.08, 0.17)
    ax.tick_params(axis='y', labelsize=12)
    _style.save(fig, out_base)


# --------------------------------------------------------------------------
def main():
    m = load()
    pr = penalty_range(m)
    chain, chain_sum = service_chain(m)
    corr = chain_correlation(m)
    attrs = is_technology_attribute(m)

    with pd.ExcelWriter(C.OUTDIR + '/r2_energy_mechanism.xlsx') as xw:
        pd.DataFrame(sorted(chain_sum.items()),
                     columns=['metric', 'value']).to_excel(
            xw, sheet_name='service_chain', index=False)
        chain.to_excel(xw, sheet_name='chain_conventions', index=False)
        corr.to_excel(xw, sheet_name='chain_correlation', index=False)
        pr.to_excel(xw, sheet_name='penalty_range', index=False)
        attrs.to_excel(xw, sheet_name='technology_attribute', index=False)

    figure_si(m, pr, C.FIGDIR + '/FigS_r2_energy_penalty')
    with pd.ExcelWriter(C.FIGDIR + '/FigS_r2_energy_penalty.xlsx') as xw:
        pr.to_excel(xw, sheet_name='panel_b', index=False)

    pd.set_option('display.width', 250)
    print('=' * 78)
    print('WHY ENERGY IS NOT A RESOURCE AXIS')
    print('=' * 78)
    print(attrs.round(4).to_string(index=False))
    print('\n  the energy penalty is dominated by cooling technology, whereas')
    print('  water and storage supply are dominated by location.  So energy')
    print('  is a technology attribute and is not given a resource axis.')
    print()
    print('=' * 78)
    print('BUT THE PENALTY PROPAGATES INTO WATER AND CARBON (mechanism)')
    print('=' * 78)
    for k, v in chain_sum.items():
        print(f'  {k:38s} {v:>10,.2f}')
    print()
    print(chain.round(2).to_string(index=False))
    print()
    print('  correlations across plants:')
    print(corr.round(3).to_string(index=False))
    print()
    print('=' * 78)
    print('SI FIGURE CONTENT: penalty range by cooling technology')
    print('=' * 78)
    print(pr.round(4).to_string(index=False))
    print('\nwrote r2_energy_mechanism.xlsx + FigS_r2_energy_penalty')


if __name__ == '__main__':
    main()
