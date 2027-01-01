# -*- coding: utf-8 -*-
"""Shared-access source-sink matching on ANNUAL INJECTION capacity.

Why this step exists
--------------------
The Thiessen SER (`SER_store_total`) gives every plant EXCLUSIVE ownership of
the storage inside its own Voronoi cell, clipped to R km.  Inland cells are
mostly smaller than 250 km, so widening R from 250 to 500 km changes the
storage-short capacity by 0.02 GW -- the radius is not acting as a pipeline
reach.  That rule cannot test the obvious policy lever ("build pipelines").

Constraint (user decision 2026-10-31)
-------------------------------------
Theoretical storage VOLUME (1,903 Gt) is too large to bind, so the binding
quantity here is the ANNUAL INJECTION rate.  Injection cells are not additive:
the source dataset defines a county's capability as the MAXIMUM over its grid
cells (one well field per county), and summing all cells overstates the
national rate ~65-fold.  Sinks are therefore

    onshore   one per county   max DSA cell + max EOR cell, sited at the
                               county's highest-injection cell
    offshore  one per 45 km tile   max DSA cell

The county-max rebuild gives 4,958 (DSA) + 4,146 (EOR) Mt/yr onshore, within
5-9% of the dataset's own county table (4,727 + 3,821); the gap is the older
county boundaries used here.

Every plant may draw on ANY sink within R km (nearest first); sinks are
depleted in deployment order, so plants compete for the same capacity.  A
plant is storage-feasible at R when its annual injection need -- CO2 captured
on the constant-service basis -- fits inside R.  Each plant also gets a
flow-weighted transport distance and a transport & storage (T&S) cost, which
`14_cost_feasibility.py` adds to the capture cost.

Deployment orders
    cost       cheapest capture first (the order a cost-only plan would use)
    emissions  largest emitter first (sensitivity)

Outputs
    outputs/r2_source_sink.xlsx
"""
import os

import numpy as np
import pandas as pd
import rasterio
from rasterio import features
from rasterio.warp import reproject, Resampling
import geopandas as gpd
from pyproj import Transformer
from scipy.spatial import cKDTree

import _r2_config as C

REF = 'DSA-injection-AVG-Recommended.tif'
EOR = 'EOR-injectionl.tif'


def _read(fname, T, crs, shape):
    with rasterio.open(f'{C.STO_DIR}/{fname}') as s:
        src = s.read(1, masked=True).filled(0.0).astype('float64')
        if s.transform == T and (s.height, s.width) == shape:
            return src
        # EOR sits on a different grid; nearest keeps every cell's own rate
        dst = np.zeros(shape, dtype='float64')
        reproject(source=src, destination=dst, src_transform=s.transform,
                  src_crs=s.crs, dst_transform=T, dst_crs=crs,
                  resampling=Resampling.nearest)
        return dst


def _max_site(df, key, val):
    """Per group: the max cell value and where it sits."""
    d = df[df[val] > 0]
    i = d.groupby(key)[val].idxmax()
    return d.loc[i, [key, val, 'x', 'y']].set_index(key)


CELLS = 'storage_cells_county.csv.gz'


def storage_cells(T, crs, shape, dsa, eor):
    """Grid cells with injection capacity, each with its county number and a land flag.

    The county number and land flag come from the county and province boundary layers.
    When those layers are not available (the public release omits them), the same
    table is read from CELLS in C.STO_DIR, written by export_cells()."""
    path = os.path.join(C.STO_DIR, CELLS)
    if not os.path.exists(C.COUNTY_SHP):
        if not os.path.exists(path):
            raise FileNotFoundError(f'neither {C.COUNTY_SHP} nor {path} found')
        return pd.read_csv(path, float_precision='round_trip')
    county = gpd.read_file(C.COUNTY_SHP).to_crs(crs)
    lab = features.rasterize(((g, i + 1) for i, g in enumerate(county.geometry)),
                             out_shape=shape, transform=T, fill=0)
    land = gpd.read_file(C.LAND_SHP).to_crs(crs)
    is_land = features.rasterize(((g, 1) for g in land.geometry),
                                 out_shape=shape, transform=T, fill=0) == 1

    r, c = np.indices(shape)
    x, y = rasterio.transform.xy(T, r.ravel(), c.ravel())
    df = pd.DataFrame({'x': np.asarray(x), 'y': np.asarray(y),
                       'county': lab.ravel(), 'land': is_land.ravel(),
                       'dsa': dsa.ravel(), 'eor': eor.ravel()})
    return df[(df['dsa'] > 0) | (df['eor'] > 0)].reset_index(drop=True)


def export_cells(path):
    """Write the storage-cell table (no boundary geometry) for the public release."""
    with rasterio.open(f'{C.STO_DIR}/{REF}') as s:
        T, crs, shape = s.transform, s.crs, (s.height, s.width)
    df = storage_cells(T, crs, shape, _read(REF, T, crs, shape), _read(EOR, T, crs, shape))
    df.to_csv(path, index=False, float_format='%.17g')
    return df


def load_sinks(tile_km=None, offshore=True, f_dsa=1.0, f_eor=1.0):
    """Injection sinks: onshore counties + offshore tiles (Mt/yr).

    tile_km   offshore tile size (default C.OFFSHORE_TILE_KM)
    offshore  False drops the offshore sinks
    f_dsa, f_eor  factors on the DSA and EOR injection rates (Monte Carlo)"""
    with rasterio.open(f'{C.STO_DIR}/{REF}') as s:
        T, crs, shape = s.transform, s.crs, (s.height, s.width)
    dsa = _read(REF, T, crs, shape)
    eor = _read(EOR, T, crs, shape)

    df = storage_cells(T, crs, shape, dsa, eor)

    # onshore: one sink per county, at its strongest cell
    on = df[df['county'] > 0]
    d = _max_site(on, 'county', 'dsa')
    e = _max_site(on, 'county', 'eor')
    sinks_on = d.rename(columns={'dsa': 'inj'}).join(
        e[['eor']], how='outer')
    sinks_on['eor_inj'] = sinks_on['eor'].fillna(0) * f_eor
    sinks_on['inj'] = sinks_on['inj'].fillna(0) * f_dsa + sinks_on['eor_inj']
    # counties with EOR only take the EOR site
    miss = sinks_on['x'].isna()
    sinks_on.loc[miss, ['x', 'y']] = e.loc[sinks_on.index[miss], ['x', 'y']].values
    sinks_on = sinks_on[['inj', 'eor_inj', 'x', 'y']].assign(ocean=False)

    # offshore: cells outside every county, grouped into tiles
    off = df[(df['county'] == 0) & ~df['land']].copy()
    t = (tile_km or C.OFFSHORE_TILE_KM) * 1000.0
    off['tile'] = ((off['x'] // t).astype(int).astype(str) + '_'
                   + (off['y'] // t).astype(int).astype(str))
    sinks_off = _max_site(off, 'tile', 'dsa').rename(columns={'dsa': 'inj'})
    sinks_off = sinks_off.assign(ocean=True, eor_inj=0.0, inj=sinks_off['inj'] * f_dsa)
    if not offshore:
        sinks_off = sinks_off.iloc[0:0]

    sinks = pd.concat([sinks_on.reset_index(drop=True),
                       sinks_off.reset_index(drop=True)], ignore_index=True)
    check = {'onshore_DSA_Mt_yr': d['dsa'].sum(),
             'onshore_EOR_Mt_yr': e['eor'].sum(),
             'offshore_DSA_Mt_yr': sinks_off['inj'].sum(),
             'onshore_sinks': len(sinks_on), 'offshore_sinks': len(sinks_off),
             'cell_sum_Mt_yr (not additive)': df['dsa'].sum() + df['eor'].sum()}
    return sinks, crs, check


def load_plants(crs):
    m = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level')
    tr = Transformer.from_crs('EPSG:4326', crs, always_xy=True)
    m['x'], m['y'] = tr.transform(m['lon'].values, m['lat'].values)
    # CO2 to inject each year: captured on the constant-service basis, scaled
    # onto the reported baseline emissions so it is consistent with them
    m['need_inj'] = (m['co2_Mt_yr'] * C.CAPTURE_RATE * m['fuel1_t']
                     * m['service_scale'] / m['fuel0_t'])
    return m


def match(m, sinks, radius_km, order):
    """Greedy nearest-first allocation with depletion, in deployment order."""
    tree = cKDTree(sinks[['x', 'y']].values)
    rem = sinks['inj'].values.copy()
    ocean = sinks['ocean'].values
    eorf = (sinks['eor_inj'] / sinks['inj'].where(sinks['inj'] > 0)).fillna(0).values
    sx, sy = sinks['x'].values, sinks['y'].values
    if order == 'cost':
        seq = m.sort_values('capture_usd_per_t').index
    else:
        seq = m.sort_values('co2_Mt_yr', ascending=False).index

    out = {}
    for i in seq:
        p = m.loc[i]
        need = p['need_inj']
        idx = np.asarray(tree.query_ball_point([p['x'], p['y']],
                                               radius_km * 1000.0), dtype=int)
        rec = {'feasible': False, 'dist_km': np.nan, 'ocean_share': np.nan,
               'eor_share': np.nan, 'n_sinks': 0}
        if idx.size and need > 0:
            idx = idx[rem[idx] > 0]
            d = np.hypot(sx[idx] - p['x'], sy[idx] - p['y']) / 1000.0
            o = np.argsort(d)
            idx, d = idx[o], d[o]
            q = rem[idx]
            hit = np.nonzero(np.cumsum(q) >= need)[0]
            if hit.size:
                k = hit[0]
                take = q[:k + 1].copy()
                take[k] = need - (q[:k].sum() if k else 0.0)
                rem[idx[:k + 1]] -= take
                w = take / take.sum()
                rec.update(feasible=True, dist_km=float((w * d[:k + 1]).sum()),
                           ocean_share=float((w * ocean[idx[:k + 1]]).sum()),
                           eor_share=float((w * eorf[idx[:k + 1]]).sum()),
                           n_sinks=int(k + 1))
        out[p['pid']] = rec
    r = pd.DataFrame.from_dict(out, orient='index')
    r.index.name = 'pid'
    return r


def ts_cost(m, r, hub=False):
    """Transport & storage cost, USD per t injected."""
    q = m.set_index('pid')['need_inj'].clip(lower=C.PIPE_QMIN)
    if hub:
        q = q.clip(lower=C.HUB_Q)
    c_km = C.PIPE_A * q ** (-C.PIPE_B)
    transport = c_km * r['dist_km'] * C.DETOUR
    storage = (C.STORE_USD_LAND * (1 - r['ocean_share'])
               + C.STORE_USD_OCEAN * r['ocean_share'])
    return transport, storage


def main():
    sinks, crs, check = load_sinks()
    m = load_plants(crs)
    for k, v in check.items():
        print(f'  {k:32s} {v:>12,.0f}')
    print(f'  annual injection need             {m["need_inj"].sum():>12,.0f} Mt/yr')

    long, summary = [], []
    for order in ['cost', 'emissions']:
        for R in C.SHARED_RADII:
            r = match(m, sinks, R, order)
            t, s = ts_cost(m, r)
            th, _ = ts_cost(m, r, hub=True)
            r['transport_usd_t'] = t
            r['storage_usd_t'] = s
            r['ts_usd_t'] = t + s
            r['ts_hub_usd_t'] = th + s
            r['radius_km'] = R
            r['order'] = order
            long.append(r.reset_index())
            mm = m.set_index('pid').join(r)
            f = mm['feasible']
            summary.append({
                'order': order, 'radius_km': R,
                'feasible_plants': int(f.sum()),
                'feasible_cap_pct': 100 * mm.loc[f, 'cap_MW'].sum() / mm['cap_MW'].sum(),
                'feasible_Mt_injected': mm.loc[f, 'need_inj'].sum(),
                'short_cap_pct': 100 * mm.loc[~f, 'cap_MW'].sum() / mm['cap_MW'].sum(),
                'median_dist_km': mm.loc[f, 'dist_km'].median(),
                'ocean_share_pct': 100 * np.average(mm.loc[f, 'ocean_share'],
                                                    weights=mm.loc[f, 'need_inj']),
                'eor_share_pct': 100 * np.average(mm.loc[f, 'eor_share'],
                                                  weights=mm.loc[f, 'need_inj']),
                'median_ts_usd_t': mm.loc[f, 'ts_usd_t'].median(),
                'wavg_ts_usd_t': np.average(mm.loc[f, 'ts_usd_t'],
                                            weights=mm.loc[f, 'need_inj']),
                'wavg_ts_hub_usd_t': np.average(mm.loc[f, 'ts_hub_usd_t'],
                                                weights=mm.loc[f, 'need_inj']),
            })
    long = pd.concat(long, ignore_index=True)
    summary = pd.DataFrame(summary)

    # exclusive Thiessen rule (storage volume), for the side-by-side comparison
    excl = []
    for R, col in [(100, 'SER_store_total_100km'), (250, 'SER_store_total'),
                   (500, 'SER_store_total_500km')]:
        short = m[col] < 1
        excl.append({'radius_km': R,
                     'short_cap_pct': 100 * m.loc[short, 'cap_MW'].sum() / m['cap_MW'].sum()})
    excl = pd.DataFrame(excl)

    with pd.ExcelWriter(C.OUTDIR + '/r2_source_sink.xlsx') as xw:
        summary.to_excel(xw, sheet_name='summary', index=False)
        excl.to_excel(xw, sheet_name='exclusive_thiessen', index=False)
        pd.Series(check).rename('value').to_excel(xw, sheet_name='sinks_check')
        long.to_excel(xw, sheet_name='plant_level', index=False)
        sinks.to_excel(xw, sheet_name='sinks', index=False)
        pd.DataFrame([
            ('constraint', 'annual injection rate (Mt/yr); storage volume not used'),
            ('sinks', 'onshore: county max DSA + max EOR cell; offshore: '
                      f'{C.OFFSHORE_TILE_KM} km tile max DSA cell'),
            ('rule', 'shared access: any sink within R km, nearest first, '
                     'sinks depleted in deployment order'),
            ('need', 'CO2 captured per yr, constant-service basis'),
            ('transport', f'PIPE_A*Q^-PIPE_B USD/t/km x distance x {C.DETOUR}; '
                          f'A={C.PIPE_A}, B={C.PIPE_B}, Qmin={C.PIPE_QMIN} Mt/yr'),
            ('hub', f'same, with Q floored at {C.HUB_Q} Mt/yr (shared trunk)'),
            ('storage', f'{C.STORE_USD_LAND} USD/t onshore, '
                        f'{C.STORE_USD_OCEAN} USD/t offshore'),
        ], columns=['item', 'value']).to_excel(xw, sheet_name='readme', index=False)

    pd.set_option('display.width', 250)
    print('\nshared access on injection (this step):')
    print(summary.round(2).to_string(index=False))
    print('\nexclusive Thiessen on storage volume (SER):')
    print(excl.round(2).to_string(index=False))
    print('\nwrote r2_source_sink.xlsx')


if __name__ == '__main__':
    main()
