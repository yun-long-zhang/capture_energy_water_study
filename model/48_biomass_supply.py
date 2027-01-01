# -*- coding: utf-8 -*-
"""Step 48 -- biomass residue supply for biomass capture energy.

Each plant burns residues in a biomass steam boiler (regeneration heat) and a
biomass power plant (capture electricity), as gas supplies both in the gas
case (see _r2_config, BIO_*).  Fuel = agricultural + forestry residues, 2020 (Scientific Data, s41597-026-
07689-z; figshare 30993439), 1 km rasters of heat value (MJ per cell),
aggregated here to 10 km cells.

Per plant, cells are taken nearest first until their energy covers the
fuel of boiler and power plant; the plant pays the purchase-and-collection cost for every tonne and the
transport cost on the straight-line plant-to-cell distance:

    delivered cost = PURCHASE_USD_T + TRANSPORT_USD_TKM x BIO_DETOUR x km

  purchase 319 CNY2017/t as received  Zhu et al. (2022), Table 3 (cf. 300 CNY/t
                                     purchase + collection, Zhang et al. 2024)
  transport 0.11 USD2021/(t km)      Wu et al. (2022), Energy 239, 122374, on
                                     the road distance = 1.2 x straight line
All in 2025 USD (_r2_config price basis).

Plants compete for the resource: all plant-cell pairs are taken in order
of distance (shortest first) until either the plant's need is met or the
cell is empty; pairs beyond the haul at which imported pellets are cheaper
(IMPORT_USD_GJ) are not used.  What is left of a plant's need is imported
wood pellets.  The independent case (each plant alone on the resource) and
plant-by-plant depletion (largest / smallest need first) are kept as checks.

Prices and transport are per tonne as received: the purchase price of Zhu
et al. (2022), 319 CNY/t, is for feedstock of 10.616 GJ/t (28.3% moisture), so
the residue energy is converted to tonnes at that heating value.

Output: outputs/r2_biomass_supply.xlsx (+ .pkl), one row per plant (pid).
"""
import importlib, os
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer
from scipy.spatial import cKDTree

import _r2_config as C

BIO_DIR = C.BIO_DIR
RASTERS = {'agri': ('2020_Agricultural_Residues_Heat_Distribution.tif', C.BIO_LHV_AR),
           'forest': ('2020_Forestry_Residues_Heat_Distribution.tif', C.BIO_LHV_AR)}
AGG = 10                       # 1 km -> 10 km cells
PURCHASE_USD_T = 319.0 * C.cny_to_usd(2017)
TRANSPORT_USD_TKM = 0.11 * C.usd2025(2021)
# Imported pellets fill what domestic residues cannot: 322 USD2024/t
# (China average solid-biofuel import price 2024, IndexBox), at 16.5 GJ/t as received
# (ISO 17225-2 minimum net calorific value), delivered price, no inland haul.
IMPORT_USD_T = 322.0 * C.usd2025(2024)
IMPORT_LHV = 16.5
IMPORT_USD_GJ = IMPORT_USD_T / IMPORT_LHV
OUT = os.path.join(C.OUTDIR, 'r2_biomass_supply')


def load_cells():
    """10 km cells: x, y (Albers, m), energy GJ, mass t."""
    e = t = None
    for name, (f, lhv) in RASTERS.items():
        with rasterio.open(os.path.join(BIO_DIR, f)) as r:
            a = r.read(1).astype(float)
            tr, crs = r.transform, r.crs
        a[~np.isfinite(a) | (a < 0)] = 0.0
        H, W = (a.shape[0] // AGG) * AGG, (a.shape[1] // AGG) * AGG
        g = a[:H, :W].reshape(H // AGG, AGG, W // AGG, AGG).sum(axis=(1, 3)) / 1e3   # GJ
        e = g if e is None else e + g
        t = g / lhv if t is None else t + g / lhv
    iy, ix = np.nonzero(e > 0)
    x = tr.c + (ix * AGG + AGG / 2) * tr.a
    y = tr.f + (iy * AGG + AGG / 2) * tr.e
    return pd.DataFrame({'x': x, 'y': y, 'GJ': e[iy, ix], 't': t[iy, ix]}), crs


def fuel_need(m, P):
    """Boiler + power-plant fuel per plant, GJ/yr, central capture energy."""
    cap = C.CAPTURE_RATE * m['co2_Mt_yr'] * 1e6
    per_t = (m['q_regen_GJ_per_t'] / P['bio_boiler_eff']
             + m['e_capture_MWh_per_t'] * 3.6 / P['bio_power_eff'])
    return per_t * cap


def supply(m, need, cells, crs, compete=None):
    """Nearest-first supply.  compete=None: independent; else an order of plant
    positions in which cells are depleted."""
    tf = Transformer.from_crs('EPSG:4326', crs.to_wkt(), always_xy=True)
    px, py = tf.transform(m['lon'].values, m['lat'].values)
    tree = cKDTree(cells[['x', 'y']].values)
    GJ0, tpg = cells['GJ'].values, (cells['t'] / cells['GJ']).values
    rem = GJ0.copy()
    need = np.asarray(need, float)
    n = len(m)
    res = {k: np.full(n, np.nan) for k in ['t', 'avg_km', 'max_km', 'transport_usd']}
    order = range(n) if compete is None else compete
    for i in order:
        k = 2000
        while True:
            k = min(k, len(GJ0))
            dist, idx = tree.query([px[i], py[i]], k=k)
            v = (GJ0 if compete is None else rem)[idx]
            cs = np.cumsum(v)
            j = np.searchsorted(cs, need[i])
            if j < k or k == len(GJ0):
                break
            k *= 4
        if j >= k:
            continue                                 # resource exhausted
        take = v[:j + 1].copy()
        take[-1] -= cs[j] - need[i]
        tons = take * tpg[idx[:j + 1]]
        km = dist[:j + 1] / 1e3
        res['t'][i] = tons.sum()
        res['avg_km'][i] = np.average(km, weights=np.maximum(tons, 1e-12))
        res['max_km'][i] = km[-1]
        res['transport_usd'][i] = (tons * km).sum() * TRANSPORT_USD_TKM * C.BIO_DETOUR
        if compete is not None:
            rem[idx[:j + 1]] -= take
    return pd.DataFrame(res, index=m.index)


_PAIRS = {}


def _pairs(m, cells, crs):
    """All plant-cell pairs within the import break-even haul, by distance."""
    key = (tuple(m['pid'].values), len(cells))
    if key in _PAIRS:
        return _PAIRS[key]
    tf = Transformer.from_crs('EPSG:4326', crs.to_wkt(), always_xy=True)
    px, py = tf.transform(m['lon'].values, m['lat'].values)
    usd_gj_purchase = PURCHASE_USD_T / C.BIO_LHV_AR
    usd_gj_km = TRANSPORT_USD_TKM * C.BIO_DETOUR / C.BIO_LHV_AR
    rmax = (IMPORT_USD_GJ - usd_gj_purchase) / usd_gj_km * 1e3        # m
    tree = cKDTree(cells[['x', 'y']].values)
    cx, cy = cells['x'].values, cells['y'].values
    P, J, D = [], [], []
    for i, lst in enumerate(tree.query_ball_point(np.c_[px, py], r=rmax)):
        lst = np.asarray(lst, int)
        d = np.hypot(cx[lst] - px[i], cy[lst] - py[i])
        P.append(np.full(len(lst), i, np.int32)); J.append(lst.astype(np.int32)); D.append(d.astype(np.float32))
    P, J, D = np.concatenate(P), np.concatenate(J), np.concatenate(D)
    o = np.argsort(D, kind='stable')
    _PAIRS[key] = (P[o], J[o], D[o] / 1e3, rmax / 1e3)
    return _PAIRS[key]


def allocate(m, need, cells, crs, priority=None):
    """Fleet-wide nearest-pair allocation with import top-up.  priority: boolean
    mask of plants served first (stage 1); the others then share what is left
    (stage 2), which gives them the price of joining."""
    Pa, Ja, Da, rmax = _pairs(m, cells, crs)
    tpg = (cells['t'] / cells['GJ']).values
    n = len(m)
    rem_c = cells['GJ'].values.tolist()
    rem_p = np.asarray(need, float).tolist()
    gj = [0.0] * n; tkm = [0.0] * n; t = [0.0] * n; kmax = [0.0] * n
    stages = [np.ones(n, bool)] if priority is None else [np.asarray(priority, bool), ~np.asarray(priority, bool)]
    for st in stages:
        sel = st[Pa]
        left = sum(1 for i in np.nonzero(st)[0] if rem_p[i] > 0)
        if left == 0:
            continue
        for i, j, d in zip(Pa[sel].tolist(), Ja[sel].tolist(), Da[sel].tolist()):
            rp = rem_p[i]
            if rp <= 0:
                continue
            rc = rem_c[j]
            if rc <= 0:
                continue
            x = rp if rp < rc else rc
            rem_p[i] = rp - x; rem_c[j] = rc - x
            tt = x * tpg[j]
            gj[i] += x; t[i] += tt; tkm[i] += tt * d; kmax[i] = d
            if rem_p[i] <= 0:
                left -= 1
                if left == 0:
                    break
    gj, t, tkm = np.array(gj), np.array(t), np.array(tkm)
    need = np.asarray(need, float)
    imp = np.maximum(need - gj, 0.0)
    out = pd.DataFrame({'dom_GJ': gj, 'dom_t': t, 'imp_GJ': imp,
                        'avg_km': np.where(t > 0, tkm / np.maximum(t, 1e-12), np.nan),
                        'max_km': np.array(kmax),
                        'purchase_usd': t * PURCHASE_USD_T,
                        'transport_usd': tkm * TRANSPORT_USD_TKM * C.BIO_DETOUR,
                        'import_usd': imp * IMPORT_USD_GJ}, index=m.index)
    cost = out['purchase_usd'] + out['transport_usd'] + out['import_usd']
    out['usd_per_GJ'] = np.where(need > 0, cost / np.maximum(need, 1e-12), IMPORT_USD_GJ)
    return out, rmax


def main():
    c15 = importlib.import_module('15_unit_features')
    m = c15.load()
    need = fuel_need(m, C.ENERGY_CASES['central'])
    cells, crs = load_cells()
    s = supply(m, need, cells, crs)                      # independent check
    a, rmax = allocate(m, need, cells, crs)
    out = m[['pid', 'province', 'city', 'lon', 'lat', 'cap_MW']].copy()
    out['fuel_GJ'] = need.values
    for k in a.columns:
        out[k] = a[k].values
    out['import_share'] = out['imp_GJ'] / out['fuel_GJ']
    cost = out['purchase_usd'] + out['transport_usd'] + out['import_usd']
    out['indep_avg_km'] = s['avg_km'].values
    out['indep_usd_per_GJ'] = (s['t'].values * PURCHASE_USD_T + s['transport_usd'].values) / need.values
    # competing check
    summ = {'resource_EJ': cells['GJ'].sum() / 1e9, 'resource_Mt': cells['t'].sum() / 1e6,
            'need_EJ': need.sum() / 1e9,
            'domestic_EJ': out['dom_GJ'].sum() / 1e9, 'domestic_Mt': out['dom_t'].sum() / 1e6,
            'import_EJ': out['imp_GJ'].sum() / 1e9,
            'import_Mt': out['imp_GJ'].sum() / IMPORT_LHV / 1e6,
            'import_share_pct': 100 * out['imp_GJ'].sum() / need.sum(),
            'import_usd_per_GJ': IMPORT_USD_GJ, 'import_cutoff_km': rmax,
            'avg_km_fleet_domestic': (out['dom_t'] * out['avg_km'].fillna(0)).sum() / out['dom_t'].sum(),
            'usd_per_GJ_fleet': cost.sum() / need.sum(),
            'usd_per_GJ_fleet_independent': out['indep_usd_per_GJ'].mul(need.values).sum() / need.sum()}
    for name, order in [('largest_first', np.argsort(-need.values)),
                        ('smallest_first', np.argsort(need.values))]:
        sc = supply(m, need, cells, crs, compete=order)
        ok = sc['t'].notna()
        summ[f'compete_{name}_need_met_pct'] = 100 * need[ok.values].sum() / need.sum()
        summ[f'compete_{name}_cap_served_pct'] = 100 * m.loc[ok.values, 'cap_MW'].sum() / m['cap_MW'].sum()
        out[f'served_{name}'] = ok.values
        out[f'avg_km_{name}'] = sc['avg_km'].values
    summ = pd.Series(summ)
    pd.to_pickle({'plant': out, 'summary': summ}, OUT + '.pkl')
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        summ.rename('value').to_frame().to_excel(xw, sheet_name='summary')
        out.to_excel(xw, sheet_name='plant', index=False)
    print(summ.round(2).to_string())
    print('wrote', OUT + '.xlsx')


if __name__ == '__main__':
    main()
