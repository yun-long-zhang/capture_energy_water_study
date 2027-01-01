# -*- coding: utf-8 -*-
"""Step 40 -- validation of the IECM water intensities and Monte Carlo uncertainty.

A. Validation.  Capacity-weighted median IECM water intensities of the plants
   (baseline) by cooling technology and unit-size class.  The national quota
   (GB/T 18916.1-2021) is withdrawal per MWh of GROSS generation, so IECM
   withdrawal per net MWh is multiplied by the IECM net/gross output ratio of
   each cooling type (closed loop 0.926, DAC 0.922, IAC 0.926, once-through
   0.932).  Quota values (existing plants / new-build / advanced) from Table 1
   of the standard for closed-loop, air-cooled and once-through units; the
   once-through quota excludes the once-through cooling water, for which IECM
   consumption stands in.  There is no national norm for
   consumption; consumption is checked through the consumption/withdrawal ratio
   of closed-loop plants and the
   ratio of consumption with and without capture at closed-loop plants against
   the roughly twofold increase reported for amine capture with wet towers
   (Zhai, Rubin and Versteeg, 2011).

B. Monte Carlo (N draws) over the inputs of step 34:
       R        local renewable water, per province           0.80-1.20
       Uo       consumption of other users, per province      0.80-1.20
       YR       Yellow River mainstem allocation              0.80-1.20
       SNWD     South-to-North transfers                      0.80-1.20
       C0       baseline coal-plant consumption (IECM)        0.80-1.20
       E        capture energy (regeneration heat and power)  0.75-1.25
       u        fleet generation hours                        0.80-1.20
       S        injection capacity, quantile between the storage dataset's
                minimum and maximum (DSA 0.39-2.97x, EOR 0.25-2.52x the
                recommended rate; 0.5 = recommended)          0-1
   E scales the consumption added by capture (the cooling load follows the
   regeneration heat), the loop factor F (hence CO2 captured, avoided and to be
   stored) and the emissions of external energy.  S and E change the CO2 each
   plant must inject and the sinks' capacity, so the source-sink matching of
   step 13 is rerun on an 11 x 5 grid (S x E) and each draw takes the nearest
   grid point.  Generation hours are capped at 8,000 h (34_eco_share.kappa).

   Main run ('drought'): hydrological inputs are spatially correlated.  Local
   water R is drawn through a Gaussian copula with a national, a regional (six
   regions) and a provincial component (correlation 0.7 between provinces of a
   region, 0.3 between regions), so dry years hit neighbouring provinces
   together; the consumption of other users is anti-correlated with local water
   in the same province (rho = -0.5: irrigation demand rises in dry years); the
   Yellow River allocation moves with the mean local-water factor of the basin
   provinces, as the 1987 allocation scheme scales the provincial quotas with
   the river's flow.  Marginals stay uniform on the ranges above.  Two further
   runs bound it: every input independent by province ('province') and every
   input national, all prefectures moving together ('national').
   Outputs per draw: reserve at which deliverable abatement falls to 1.0 Gt
   (coal loop, wind/PV), deliverable abatement at reserves of 0-90%,
   capacity-weighted median share left today and after full retrofit, and the
   number of prefectures whose share left falls by more than 5 percentage
   points.  Spearman rank correlations attribute the spread to the inputs.

Output: outputs/r2_validation_uncertainty.xlsx
"""
import importlib
import os
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, norm

import _r2_config as C

c34 = importlib.import_module('34_eco_share')
OUT = os.path.join(C.OUTDIR, 'r2_validation_uncertainty.xlsx')
N = int(os.environ.get('R2_MC_N', 1000))
SEED = 20261129

# GB/T 18916.1-2021, m3/MWh (closed loop: advanced, new-build, general)
QUOTA_CL = {'<300': (1.73, 1.85, 3.2), '300': (1.6, 1.7, 2.7), '600': (1.54, 1.65, 2.35),
            '1000': (1.52, 1.6, 2.0)}
# GB/T 18916.1-2021 Table 1 (existing plants / new-build / advanced), m3 per gross MWh
QUOTA_AIR = {'<300': (0.30, 0.32, 0.80), '300': (0.23, 0.30, 0.57), '600': (0.24, 0.27, 0.49),
             '1000': (0.21, 0.24, 0.42)}
QUOTA_OT = {'<300': (0.25, 0.30, 0.72), '300': (0.22, 0.28, 0.49), '600': (0.20, 0.24, 0.42),
            '1000': (0.19, 0.22, 0.35)}
NET_GROSS = {'CL': 0.926, 'DAC': 0.922, 'IAC': 0.926, 'OT': 0.932, 'SEA': 0.937}
# ranges: C0 from the quota validation (IECM between new-build and existing values, up to
# +13%); dC as the low/high capture-energy scenarios (cooling load ~ regeneration heat);
# u a range of future fleet utilisation; R, Uo and the transfers have no basis for
# differentiation and take a common +-20%
PROV_KEYS = ('R', 'Uo')
RANGES = {'R': (0.80, 1.20), 'Uo': (0.80, 1.20), 'YR': (0.80, 1.20), 'SNWD': (0.80, 1.20),
          'C0': (0.80, 1.20), 'E': (0.75, 1.25), 'u': (0.80, 1.20), 'S': (0.0, 1.0)}
# injection capacity: dataset minimum / maximum over its recommended rate (provincial
# table of the storage dataset, national sums)
INJ_RANGE = {'dsa': (80.98 / 209.81, 624.17 / 209.81), 'eor': (86.72 / 344.08, 866.43 / 344.08)}
S_GRID = np.linspace(0, 1, 11)
E_GRID = np.array([0.75, 0.875, 1.0, 1.125, 1.25])
# six regions for the correlated drought draw
REGION = {**{p: 'N' for p in ['北京', '天津', '河北', '山西', '山东', '河南']},
          **{p: 'NE' for p in ['辽宁', '吉林', '黑龙江']},
          **{p: 'NW' for p in ['内蒙古', '陕西', '甘肃', '青海', '宁夏', '新疆']},
          **{p: 'E' for p in ['上海', '江苏', '浙江', '安徽', '福建', '江西']},
          **{p: 'C' for p in ['湖北', '湖南', '广东', '广西', '海南']},
          **{p: 'SW' for p in ['重庆', '四川', '贵州', '云南', '西藏']}}
YR_PROVS = ['青海', '甘肃', '宁夏', '内蒙古', '陕西', '山西', '河南', '山东']
CORR_NAT, CORR_REG, RHO_UO = 0.3, 0.4, -0.5


def inj_factor(sq, kind):
    """Injection-rate factor at quantile sq: log-linear from the dataset minimum
    (sq = 0) through the recommended rate (0.5) to the maximum (1)."""
    lo, hi = INJ_RANGE[kind]
    return lo ** (1 - 2 * sq) if sq < 0.5 else hi ** (2 * sq - 1)


def wmed(x, w):
    o = np.argsort(x.values)
    x, w = x.values[o], w.values[o]
    cw = (np.cumsum(w) - 0.5 * w) / w.sum()
    return float(np.interp(0.5, cw, x))


def validation():
    m = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level')
    cls = pd.cut(m['size_class'], [0, 250, 450, 800, 1e9], labels=['<300', '300', '600', '1000'])
    rows = []
    for (cool, c), g in m.groupby([m['cool_dom'], cls], observed=True):
        if cool == 'SEA' or len(g) < 5:
            continue
        r = dict(cool=cool, size=c, plants=len(g), GW=g.cap_MW.sum() / 1e3,
                 withdrawal_m3_MWh_net=wmed(g.wi_base_fw_l_per_MWh / 1e3, g.cap_MW),
                 withdrawal_m3_MWh=wmed(g.wi_base_fw_l_per_MWh / 1e3, g.cap_MW) * NET_GROSS[cool],
                 consumption_over_withdrawal=wmed(g.wc_base_l_per_MWh / g.wi_base_fw_l_per_MWh, g.cap_MW),
                 consumption_m3_MWh=wmed(g.wc_base_l_per_MWh / 1e3, g.cap_MW),
                 ccs_over_base_consumption=wmed(g.wc_ccs_l_per_MWh / g.wc_base_l_per_MWh, g.cap_MW))
        if cool == 'CL':
            r['quota_advanced'], r['quota_new'], r['quota_general'] = QUOTA_CL[c]
            r['compare'] = 'withdrawal per gross MWh vs quota'
        elif cool in ('DAC', 'IAC'):
            r['quota_advanced'], r['quota_new'], r['quota_general'] = QUOTA_AIR[c]
            r['compare'] = 'withdrawal per gross MWh vs quota'
        else:
            r['quota_advanced'], r['quota_new'], r['quota_general'] = QUOTA_OT[c]
            r['consumption_m3_MWh_gross'] = r['consumption_m3_MWh'] * NET_GROSS[cool]
            r['compare'] = 'consumption per gross MWh (proxy for withdrawal excl. once-through water) vs quota'
        rows.append(r)
    v = pd.DataFrame(rows)
    cl = m[m.cool_dom == 'CL']
    summary = {'CL_ccs_over_base_consumption_median': wmed(cl.wc_ccs_l_per_MWh / cl.wc_base_l_per_MWh, cl.cap_MW),
               'CL_withdrawal_median_gross': wmed(cl.wi_base_fw_l_per_MWh / 1e3, cl.cap_MW) * NET_GROSS['CL'],
               'CL_consumption_over_withdrawal': wmed(cl.wc_base_l_per_MWh / cl.wi_base_fw_l_per_MWh, cl.cap_MW)}
    return v, summary


class Fast:
    """Vectorised version of 34_eco_share for repeated evaluation."""

    def __init__(self):
        city, p = c34.load()
        q = p[p['in_table']].copy()
        self.city = city
        self.code = q['city'].map({k: i for i, k in enumerate(city.index)}).values
        self.nc = len(city)
        self.q = q
        self.gw_city = np.bincount(self.code, q['cap_MW'].values / 1e3, minlength=self.nc)
        self.sea = (q['cool'] == 'SEA').values & c34.SEA_EXEMPT
        # province of each prefecture (from its plants; prefectures without plants get their own index)
        prov = q.groupby('city')['province'].agg(lambda x: x.mode().iloc[0])
        self.provs = pd.Index(sorted(prov.unique()))
        pc = city.index.map(lambda k: self.provs.get_loc(prov[k]) if k in prov.index else -1).values
        self.pc = np.where(pc < 0, 0, pc)
        gwp = np.bincount(self.pc, self.gw_city, minlength=len(self.provs))
        self.w_prov = gwp / gwp.sum()
        regs = sorted(set(REGION.values()))
        self.preg = np.array([regs.index(REGION.get(pv, 'C')) for pv in self.provs])
        self.nreg = len(regs)
        self.yr_prov = np.array([pv in YR_PROVS for pv in self.provs])
        # loop factor with scaled capture energy: k = 1 - 1/F, F_E = 1/(1 - E k)
        self.F = q['F'].values
        self.k = 1 - 1 / self.F
        self._storage_grid()

    def _storage_grid(self):
        """Storage feasibility (250 km, cheapest first) on the S x E grid."""
        c13 = importlib.import_module('13_source_sink')
        pid = self.q.index
        self.sto_coal = np.zeros((len(S_GRID), len(E_GRID), len(pid)), bool)
        self.sto_ext = np.zeros((len(S_GRID), len(pid)), bool)
        for i, sq in enumerate(S_GRID):
            sinks, crs, _ = c13.load_sinks(f_dsa=inj_factor(sq, 'dsa'), f_eor=inj_factor(sq, 'eor'))
            m = c13.load_plants(crs)
            Fi = m['fuel1_t'] * m['service_scale'] / m['fuel0_t']
            ki = 1 - 1 / Fi
            for j, e in enumerate(E_GRID):
                mm = m.copy()
                mm['need_inj'] = m['co2_Mt_yr'] * C.CAPTURE_RATE / (1 - e * ki)
                r = c13.match(mm, sinks, 250, 'cost')['feasible']
                self.sto_coal[i, j] = pid.map(r).fillna(False).astype(bool).values
            mm = m.copy()
            mm['need_inj'] = m['co2_Mt_yr'] * C.CAPTURE_RATE
            r = c13.match(mm, sinks, 250, 'cost')['feasible']
            self.sto_ext[i] = pid.map(r).fillna(False).astype(bool).values
        i, j = int(np.argmin(abs(S_GRID - 0.5))), int(np.argmin(abs(E_GRID - 1.0)))
        for name, a, b in [('coal', self.sto_coal[i, j], self.q['storage_ok_coal_250'].values),
                           ('ext', self.sto_ext[i], self.q['storage_ok_ext_250'].values)]:
            print(f'storage grid, central point vs main case ({name}): {int((a != b.astype(bool)).sum())} plants differ')

    def fac(self, f, k):
        """Per-prefecture factor: provincial draw if present, else the national factor."""
        v = f.get(k + '_prov')
        return f[k] if v is None else v[self.pc]

    def prep(self, f):
        """Everything one draw needs (water budget, plant use, avoided CO2, storage)."""
        c, q = self.city, self.q
        avail = (c['R'].values + c['quota_in'].values) * self.fac(f, 'R') + c['yellow'].values * f['YR'] + (
            c['snwd_mr'].values + c['snwd_er'].values) * f['SNWD']
        other = c['cons'].values * self.fac(f, 'Uo')
        e, u = f['E'], f['u']
        Fe = 1 / (1 - e * self.k)
        cr = C.CAPTURE_RATE
        k0 = c34.kappa(q, u).values
        kr = {'coal': c34.kappa(q, u, 'coal', e).values, 'ext': c34.kappa(q, u, 'ext').values}
        C0 = q['C0'].values * f['C0']
        raw = {'coal': q['dC_coal'].values * e * Fe / self.F, 'ext': q['dC_ext'].values * e}
        base = C0 * u * k0
        add = {en: (C0 + raw[en]) * u * kr[en] - base for en in raw}
        av = {'coal': q['av_coal'].values * (1 - (1 - cr) * Fe) / (1 - (1 - cr) * self.F) * kr['coal'],
              'ext': (q['cap_ext'].values - e * (q['cap_ext'].values - q['av_ext'].values)) * kr['ext']}
        i = int(np.argmin(abs(S_GRID - f['S'])))
        j = int(np.argmin(abs(E_GRID - e)))
        sto = {'coal': self.sto_coal[i, j], 'ext': self.sto_ext[i]}
        return dict(avail=avail, other=other, base=base, add=add, av=av, sto=sto)

    def share_left(self, S, energy=None):
        cc = np.bincount(self.code, S['base'] + (S['add'][energy] if energy else 0.0), minlength=self.nc)
        has = self.gw_city > 0
        return (1 - (S['other'] + cc) / S['avail'])[has], self.gw_city[has]

    def deliverable(self, S, phi, energy='coal'):
        V = S['avail'] * (1 - phi) - S['other'] - np.bincount(self.code, S['base'], minlength=self.nc)
        sto = S['sto'][energy]
        fw = sto & ~self.sea                                  # seawater plants exempt (34_eco_share)
        d = np.where(fw, S['add'][energy], 0.0)
        cum = pd.Series(d).groupby(self.code).cumsum().values
        ok = (sto & self.sea) | (fw & (cum <= V[self.code]) & (V[self.code] > 0))
        return S['av'][energy][ok].sum()

    def phi_at(self, S, target=1.0, energy='coal'):
        lo, hi = 0.0, 0.95
        if self.deliverable(S, lo, energy) < target:
            return 0.0
        for _ in range(22):
            mid = 0.5 * (lo + hi)
            if self.deliverable(S, mid, energy) >= target:
                lo = mid
            else:
                hi = mid
        return lo


def wmedian(x, w):
    o = np.argsort(x)
    cw = np.cumsum(w[o]) / w.sum()
    return float(np.interp(0.5, cw, x[o]))


def _unif(z, lo, hi):
    """Standard normal -> uniform on [lo, hi]."""
    return lo + (hi - lo) * norm.cdf(z)


def monte_carlo(F, spatial='drought'):
    """spatial='drought' (main): correlated hydrology, see the module docstring;
    'province': R and Uo drawn independently for each province, the others
    nationally; 'national': one factor per input for the whole country."""
    rng = np.random.default_rng(SEED)
    central = {k: (0.5 if k == 'S' else 1.0) for k in RANGES}
    npv = len(F.provs)
    rows = []
    for n in range(N + 1):
        f = dict(central) if n == 0 else {k: rng.uniform(*r) for k, r in RANGES.items()}
        if n > 0 and spatial == 'province':
            for k in PROV_KEYS:
                f[k + '_prov'] = rng.uniform(*RANGES[k], size=npv)
        if n > 0 and spatial == 'drought':
            zR = (np.sqrt(CORR_NAT) * rng.standard_normal() + np.sqrt(CORR_REG) * rng.standard_normal(F.nreg)[F.preg]
                  + np.sqrt(1 - CORR_NAT - CORR_REG) * rng.standard_normal(npv))
            zU = RHO_UO * zR + np.sqrt(1 - RHO_UO ** 2) * rng.standard_normal(npv)
            f['R_prov'] = _unif(zR, *RANGES['R'])
            f['Uo_prov'] = _unif(zU, *RANGES['Uo'])
            f['YR'] = float(f['R_prov'][F.yr_prov].mean())
        for k in PROV_KEYS:
            if k + '_prov' in f:
                f[k] = float((f[k + '_prov'] * F.w_prov).sum())   # capacity-weighted mean, for the rank correlations
        S = F.prep(f)
        e0, w = F.share_left(S)
        e1, _ = F.share_left(S, 'coal')
        ex, _ = F.share_left(S, 'ext')
        r = dict(draw=n, **{k: f[k] for k in RANGES},
                 phi_1Gt_coal=F.phi_at(S, 1.0, 'coal'), phi_1Gt_ext=F.phi_at(S, 1.0, 'ext'),
                 median_e_today=wmedian(e0, w), median_e_ccs=wmedian(e1, w), median_e_ext=wmedian(ex, w),
                 cities_drop_gt5pp=int(((e0 - e1) > 0.05).sum()))
        for phi in np.round(np.arange(0, 0.91, 0.05), 2):
            for en in ('coal', 'ext'):
                r[f'deliv_{int(round(phi*100))}_{en}'] = F.deliverable(S, phi, en)
        rows.append(r)
    return pd.DataFrame(rows)


def _summ(mc, outs):
    d = mc[mc.draw > 0]
    return pd.DataFrame({'central': mc.loc[mc.draw == 0, outs].iloc[0], 'p5': d[outs].quantile(0.05),
                         'p50': d[outs].quantile(0.5), 'p95': d[outs].quantile(0.95)})


def main():
    v, vs = validation()
    F = Fast()
    mc = monte_carlo(F, 'drought')
    mcp = monte_carlo(F, 'province')
    mcn = monte_carlo(F, 'national')
    outs = [c for c in mc.columns if c not in RANGES and c != 'draw']
    band = []
    for c in [c for c in outs if c.startswith('deliv_')]:
        _, ph, en = c.split('_')
        d = mc.loc[mc.draw > 0, c]
        band.append(dict(phi=int(ph) / 100, energy=en, central=mc.loc[mc.draw == 0, c].iloc[0],
                         p5=d.quantile(0.05), p50=d.quantile(0.5), p95=d.quantile(0.95)))
    band = pd.DataFrame(band).sort_values(['energy', 'phi'])
    draws = mc[mc.draw > 0]
    summ, summ_prov, summ_nat = _summ(mc, outs), _summ(mcp, outs), _summ(mcn, outs)
    sens = pd.DataFrame({o: {k: spearmanr(draws[k], draws[o])[0] for k in RANGES}
                         for o in ['phi_1Gt_coal', 'deliv_50_coal', 'deliv_0_coal', 'cities_drop_gt5pp']})
    with pd.ExcelWriter(OUT) as xw:
        v.to_excel(xw, sheet_name='validation', index=False)
        pd.DataFrame(vs, index=['value']).T.to_excel(xw, sheet_name='validation_summary')
        summ.to_excel(xw, sheet_name='mc_summary')
        summ_prov.to_excel(xw, sheet_name='mc_summary_province')
        summ_nat.to_excel(xw, sheet_name='mc_summary_national')
        sens.to_excel(xw, sheet_name='mc_spearman')
        band.to_excel(xw, sheet_name='mc_tradeoff', index=False)
        pd.DataFrame(RANGES, index=['low', 'high']).T.to_excel(xw, sheet_name='mc_ranges')
        mc.to_excel(xw, sheet_name='mc_draws', index=False)
    pd.set_option('display.width', 200)
    print(v.round(2).to_string(index=False))
    print(vs)
    print(summ.round(3).to_string())
    print('independent provincial draws:')
    print(summ_prov.round(3).to_string())
    print('national (fully correlated) draws:')
    print(summ_nat.round(3).to_string())
    print(sens.round(2).to_string())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
