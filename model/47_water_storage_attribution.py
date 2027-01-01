# -*- coding: utf-8 -*-
"""Step 47 -- what limits deliverable abatement: attribution and allocation checks.

Responds to three questions about Fig. 4 (coal loop, 250 km, consumption basis):

  A  attribution: of the storage-feasible abatement that water removes, how much
     is lost in prefectures that have no water margin left for capture even
     before any capture water is added (the reserve, other users and the
     existing coal plants already use it all: 'existing shortage'), and how much
     in prefectures that have a margin but not enough for the capture water
     ('added by capture');  plus the constraints applied alone and their overlap;
  B  capture-water sweep: deliverable abatement when the water added by capture
     is scaled by 0 (no capture water, but no new water in prefectures without a
     margin), a near-zero 1%, 25%, ..., 125%, against the reserve;
  C  allocation rule: the main rule matches storage first in order of capture
     cost (nearest sinks first, depleting them) and then gives each prefecture's
     water to its injection-feasible plants in order of full-chain cost, stopping
     at the first plant that does not fit (seawater-cooled plants are exempt
     from the freshwater allocation throughout, as in step 34).  Compared with
       C1  the same, but a plant that does not fit is skipped and later plants
           may still fit (first-fit);
       C2  water first: plants obtain water as in C1, and only those plants then
           enter the storage matching, so storage is not held by plants that
           cannot get water;
       C3  joint optimum: a mixed-integer programme that maximises abatement
           subject to each prefecture's water, each sink's annual injection
           capacity and the 250 km reach (whole plants, any split of a plant's
           CO2 across sinks in reach), solved with HiGHS.

Output: outputs/r2_water_storage_attribution.xlsx
"""
import importlib
import os
import time

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

import _r2_config as C

c13 = importlib.import_module('13_source_sink')
c15 = importlib.import_module('15_unit_features')
c34 = importlib.import_module('34_eco_share')
pl = importlib.import_module('16_penalty_loop')

OUT = os.path.join(C.OUTDIR, 'r2_water_storage_attribution.xlsx')
RADIUS = 250
PHIS = [0.2, 0.3, 0.4, 0.5, 0.6, 0.62, 0.7, 0.8]
SCALES = [0.0, 0.01, 0.25, 0.5, 0.75, 1.0, 1.25]


def margin(city, q, phi):
    """Water a prefecture can give to capture: (R+T)(1-phi) - other users - coal today."""
    c0 = q.groupby('city')['C0'].sum()
    cs = city.loc[c0.index]
    return (cs['R'] + cs['T']) * (1 - phi) - cs['cons'] - c0


def sea_mask(q):
    return (q['cool'] == 'SEA') & c34.SEA_EXEMPT


def water_ok(q, V, eligible, wscale=1.0, first_fit=False):
    sea = sea_mask(q)
    ok = eligible & sea                       # seawater plants exempt (34_eco_share)
    for name, g in q[eligible & ~sea].groupby('city', sort=False):
        v = V[name]
        if v <= 0:
            continue
        need = g['dC_coal'] * wscale
        if first_fit:
            for i, x in need.items():
                if x <= v:
                    ok[i] = True
                    v -= x
        else:
            ok[g.index[need.cumsum() <= v]] = True
    return ok


def greedy_storage(P, sinks, need, members):
    """13_source_sink.match restricted to the plants in members, cost order."""
    Q = P[P['pid'].isin(members)].copy()
    Q['need_inj'] = Q['pid'].map(need)
    return c13.match(Q, sinks, RADIUS, 'cost')['feasible'].reindex(P['pid']).astype('boolean').fillna(False).astype(bool)


def joint_milp(q, V, P, sinks, need, time_limit=600):
    """max sum av_i x_i  s.t.  sum_j f_ij = need_i x_i,  sum_i f_ij <= inj_j,
    sum_{i in city} dC_i x_i <= V_city,  f_ij >= 0 only for sinks within reach."""
    pid = q.index.values
    Pi = P.set_index('pid').loc[pid]
    tree = cKDTree(sinks[['x', 'y']].values)
    arcs = tree.query_ball_point(Pi[['x', 'y']].values, RADIUS * 1000.0)
    ii = np.concatenate([np.full(len(a), k) for k, a in enumerate(arcs)]).astype(int)
    jj = np.concatenate([np.asarray(a, int) for a in arcs])
    n, a = len(pid), len(ii)
    nv = n + a                                     # x_i then f_ij
    c = np.concatenate([-q['av_coal'].values, np.zeros(a)])
    rows, cols, vals, lo, hi = [], [], [], [], []
    r = 0
    # flow balance: sum_j f_ij - need_i x_i = 0
    nd = need.reindex(pid).values
    rows += list(range(n)); cols += list(range(n)); vals += list(-nd)
    rows += list(ii); cols += list(n + np.arange(a)); vals += [1.0] * a
    lo += [0.0] * n; hi += [0.0] * n; r += n
    # sink capacity
    rows += list(r + jj); cols += list(n + np.arange(a)); vals += [1.0] * a
    lo += [-np.inf] * len(sinks); hi += list(sinks['inj'].values); r += len(sinks)
    # prefecture water
    cities = pd.Index(q['city'].unique())
    ci = cities.get_indexer(q['city'])
    rows += list(r + ci); cols += list(range(n)); vals += list(np.where(sea_mask(q).values, 0.0, q['dC_coal'].values))
    lo += [-np.inf] * len(cities); hi += list(np.maximum(V.reindex(cities).values, 0.0)); r += len(cities)
    A = coo_matrix((vals, (rows, cols)), shape=(r, nv)).tocsr()
    integ = np.concatenate([np.ones(n), np.zeros(a)])
    ub = np.concatenate([np.ones(n), np.full(a, np.inf)])
    # plants in prefectures without margin cannot be retrofitted (seawater plants exempt)
    sea = sea_mask(q).values
    no = (V.reindex(q['city']).values <= 0) & ~sea
    ub[:n][no] = 0.0
    t = time.time()
    res = milp(c, constraints=LinearConstraint(A, lo, hi), integrality=integ,
               bounds=Bounds(np.zeros(nv), ub),
               options={'time_limit': time_limit, 'mip_rel_gap': 1e-4})
    print(res.status, res.message)
    x = pd.Series(np.round(res.x[:n]) > 0.5, index=pid) if res.x is not None else None
    return x, res, time.time() - t


def main():
    m = c15.load()
    d = pl.loop(m)
    F = pd.Series((1 / (1 - d['k_iecm'])).values, index=m['pid'].values)
    city, p = c34.load()
    q = p[p['in_table']].copy()
    sinks, crs, _ = c13.load_sinks()
    P = c13.load_plants(crs)
    need = (P.set_index('pid')['co2_Mt_yr'] * C.CAPTURE_RATE * F.reindex(P['pid']).values)
    sto = q['storage_ok_coal_250'].astype(bool)
    check = greedy_storage(P, sinks, need, P['pid']).reindex(q.index)
    assert (check == sto).all(), 'storage matching not reproduced'
    av = q['av_coal']

    # ---- A: attribution ------------------------------------------------------
    rowsA = []
    for phi in PHIS:
        V = margin(city, q, phi)
        Vq = V.reindex(q['city']).values
        ok = water_ok(q, V, sto)
        water_alone = water_ok(q, V, pd.Series(True, index=q.index))
        lost = sto & ~ok                      # seawater plants are never lost to water
        rowsA.append(dict(
            reserve=phi, potential_Gt=av.sum(), storage_only_Gt=av[sto].sum(),
            water_only_Gt=av[water_alone].sum(), deliverable_Gt=av[ok].sum(),
            lost_to_water_Gt=av[lost].sum(),
            lost_existing_shortage_Gt=av[lost & (Vq <= 0)].sum(),
            lost_added_by_capture_Gt=av[lost & (Vq > 0)].sum(),
            lost_storage_alone_Gt=av[~sto].sum(), lost_water_alone_Gt=av[~water_alone].sum(),
            lost_both_Gt=av[~sto & ~water_alone].sum(),
            GW_no_margin=q.loc[(Vq <= 0) & ~sea_mask(q), 'cap_MW'].sum() / 1e3,
            deficit_no_margin_1e8m3=float(-V[V <= 0].sum()),
            capture_water_no_margin_1e8m3=float(q.loc[sto & (Vq <= 0) & ~sea_mask(q), 'dC_coal'].sum()),
            storage_limit_Gt=av[sto].sum(),
            prefectures_no_margin=int((V <= 0).sum())))
    A = pd.DataFrame(rowsA)

    # ---- B: capture-water sweep ---------------------------------------------
    rowsB = []
    for s in SCALES:
        for phi in PHIS:
            V = margin(city, q, phi)
            rowsB.append(dict(water_scale=s, reserve=phi, deliverable_Gt=av[water_ok(q, V, sto, s)].sum()))
    B = pd.DataFrame(rowsB)
    grid = np.round(np.arange(0.30, 0.90, 0.005), 3)
    thr = []
    for s in SCALES:
        okg = [phi for phi in grid if av[water_ok(q, margin(city, q, phi), sto, s)].sum() >= 1.0]
        thr.append(dict(water_scale=s, max_reserve_for_1Gt=max(okg) if okg else np.nan))
    Bt = pd.DataFrame(thr)

    # ---- C: allocation rules -------------------------------------------------
    rowsC = []
    for phi in [0.2, 0.5, 0.62, 0.7]:
        V = margin(city, q, phi)
        main_ = av[water_ok(q, V, sto)].sum()
        ff = av[water_ok(q, V, sto, first_fit=True)].sum()
        wok = water_ok(q, V, pd.Series(True, index=q.index), first_fit=True)
        sto2 = greedy_storage(P, sinks, need, q.index[wok]).reindex(q.index)
        wf = av[wok & sto2].sum()
        x, res, sec = joint_milp(q, V, P, sinks, need)
        rowsC.append(dict(reserve=phi, main_rule_Gt=main_, first_fit_Gt=ff, water_first_Gt=wf,
                          joint_optimum_Gt=av[x.reindex(q.index)].sum() if x is not None else np.nan,
                          milp_bound_Gt=-res.mip_dual_bound if getattr(res, 'mip_dual_bound', None) is not None else np.nan,
                          milp_status=res.message, milp_seconds=round(sec, 1)))
        print(rowsC[-1])
    Cdf = pd.DataFrame(rowsC)

    with pd.ExcelWriter(OUT) as xw:
        A.to_excel(xw, sheet_name='A_attribution', index=False)
        B.to_excel(xw, sheet_name='B_capture_water_sweep', index=False)
        Bt.to_excel(xw, sheet_name='B_threshold_1Gt', index=False)
        Cdf.to_excel(xw, sheet_name='C_allocation_rules', index=False)
    pd.set_option('display.width', 250)
    for t in (A, B.pivot(index='reserve', columns='water_scale', values='deliverable_Gt'), Bt, Cdf):
        print(t.round(3).to_string())
    print('wrote', OUT)


if __name__ == '__main__':
    main()
