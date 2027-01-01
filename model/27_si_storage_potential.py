# -*- coding: utf-8 -*-
"""SI figure: geological CO2 storage potential (Research 2 version).

Research 2 counterpart of the R1 figure `FigS_storage_raster_maps`
(`00 model/2_plot_figS_storage_raster_maps.py`).  The R1 figure shows the two
rasters side by side on their native Lambert grid with continuous log colour
bars (blue saline aquifer, orange oilfield).  To avoid duplicating it, this
version

    (a) draws both resources on ONE map, on the lon/lat base map used by every
        R2 figure: saline-aquifer potential as stepped classes (indigo), and
        oilfield potential as circles sized by the storage in each 25-km block;
    (b, c) totals each resource by province (Gt CO2) on its own scale (oilfield
        storage is ~200 times smaller), with offshore cells as their own bar.

Data (same rasters as R1, read from `00 model`, not copied)
    DSA-storage potential.tif  saline aquifer, Mt CO2 per 5-km cell
    EOR-storage potential.tif  oilfield,       Mt CO2 per 5-km cell
Cells are attributed to a province by their centre point; cells outside every
province polygon are counted as offshore.

Outputs (research_2/outputs/figures)
    FigS_r2_storage_potential.png / .pdf / .xlsx
"""
import os
import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.transform import Affine
from pyproj import Transformer
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

import _r2_config as C
import _style

OUT = os.path.join(C.FIGDIR, 'FigS_r2_storage_potential')
DSA = os.path.join(C.STO_DIR, 'DSA-storage potential.tif')
EOR = os.path.join(C.STO_DIR, 'EOR-storage potential.tif')

BLOCK = 5                     # oilfield cells summed over 5 x 5 blocks (25 km)
SAL_BINS = [0, 1, 5, 10, 25, 50, np.inf]
SAL_LABELS = ['< 1', '1–5', '5–10', '10–25', '25–50', '> 50']
SAL_COLORS = ['#E4E6F1', '#BEC3E0', '#8F97C8', '#5F6AAB', '#3B4589', '#1F2660']
OIL_FACE, OIL_EDGE = '#D9952A', '#5E3B0A'
OIL_REF = (1, 10, 50)         # Mt per 25-km block, size key
SAL_BAR, OIL_BAR = '#5F6AAB', OIL_FACE


def oil_size(mt):
    return 6.0 * np.sqrt(np.asarray(mt, dtype=float))


def read(path):
    with rasterio.open(path) as s:
        a = s.read(1, masked=True).astype('float64')
        return np.ma.masked_where(np.ma.getmaskarray(a) | (a.filled(0) <= 0), a), \
            s.transform, s.crs


def block_sum(a, tr, k):
    x = np.ma.filled(a, 0.0)
    h, w = x.shape
    x = np.pad(x, ((0, (-h) % k), (0, (-w) % k)))
    H, W = x.shape[0] // k, x.shape[1] // k
    r = x.reshape(H, k, W, k).sum(axis=(1, 3))
    return np.ma.masked_where(r <= 0, r), tr * Affine.scale(k, k)


def corners_lonlat(shape, tr, crs):
    """lon/lat of the cell corners, (H+1, W+1), for pcolormesh."""
    H, W = shape
    cols, rows = np.meshgrid(np.arange(W + 1), np.arange(H + 1))
    x, y = tr * (cols, rows)
    t = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True)
    return t.transform(x, y)


def centres_lonlat(a, tr, crs):
    rows, cols = np.where(~np.ma.getmaskarray(a))
    x, y = tr * (cols + 0.5, rows + 0.5)
    lon, lat = Transformer.from_crs(crs, 'EPSG:4326', always_xy=True).transform(x, y)
    return pd.DataFrame({'lon': lon, 'lat': lat, 'Mt': a[rows, cols].filled(np.nan)})


def by_province(df, land):
    pts = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df['lon'], df['lat']),
                           crs=4326)
    j = gpd.sjoin(pts, land[['NAME', 'geometry']], how='left', predicate='within')
    j = j[~j.index.duplicated()]
    return j['NAME'].map(lambda v: C.prov_label(v) if isinstance(v, str) else 'Offshore')


PROV_CELLS = 'storage_potential_cells_province.csv.gz'


def cell_provinces(s_pts, o_pts, land):
    """Province of each storage-potential cell. Uses the province layer when present;
    otherwise (public release, no boundary layers) the table written by export_provinces()."""
    if len(land):
        return by_province(s_pts, land).values, by_province(o_pts, land).values
    t = pd.read_csv(os.path.join(C.STO_DIR, PROV_CELLS))
    out = []
    for layer, pts in (('saline', s_pts), ('oilfield', o_pts)):
        p = t.loc[t['layer'] == layer, 'province'].values
        if len(p) != len(pts):
            raise ValueError(f'{PROV_CELLS}: {layer} cell count does not match the raster')
        out.append(p)
    return out[0], out[1]


def export_provinces(path):
    """Write the cell -> province table (no boundary geometry) for the public release."""
    sal, tr_s, crs = read(DSA)
    oil, tr_o, crs_o = read(EOR)
    land, _ = _style._geo()
    rows = []
    for layer, (a, tr, cr) in (('saline', (sal, tr_s, crs)), ('oilfield', (oil, tr_o, crs_o))):
        pts = centres_lonlat(a, tr, cr)
        rows.append(pd.DataFrame({'layer': layer, 'province': by_province(pts, land).values}))
    pd.concat(rows, ignore_index=True).to_csv(path, index=False)


def main():
    sal, tr_s, crs = read(DSA)
    oil, tr_o, crs_o = read(EOR)
    oil_b, tr_ob = block_sum(oil, tr_o, BLOCK)
    land, _ = _style._geo()

    s_pts = centres_lonlat(sal, tr_s, crs)
    o_pts = centres_lonlat(oil, tr_o, crs_o)          # native cells, for totals
    s_pts['province'], o_pts['province'] = cell_provinces(s_pts, o_pts, land)
    ob = centres_lonlat(oil_b, tr_ob, crs_o)           # 25-km blocks, for the map
    print('saline: %d cells, %.0f Gt; oilfield: %d cells, %.1f Gt (%d blocks)'
          % (len(s_pts), s_pts['Mt'].sum() / 1e3, len(o_pts),
             o_pts['Mt'].sum() / 1e3, len(ob)))
    print('saline cell quantiles (Mt):',
          np.round(np.percentile(s_pts['Mt'], [2, 25, 50, 75, 98]), 2))

    tot = pd.DataFrame({
        'saline_Gt': s_pts.groupby('province')['Mt'].sum() / 1e3,
        'oilfield_Gt': o_pts.groupby('province')['Mt'].sum() / 1e3}).fillna(0.0)
    tot['total_Gt'] = tot.sum(axis=1)
    tot = tot[tot['total_Gt'] > 0].sort_values('total_Gt', ascending=False)

    # ---- figure -------------------------------------------------------------
    fig = plt.figure(figsize=(17, 7.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.75, 1.0], wspace=0.17,
                          left=0.01, right=0.99, top=0.97, bottom=0.03)
    ax = fig.add_subplot(gs[0, 0])
    ins = _style.china_map(ax, inset=True, frame=True)
    cmap = ListedColormap(SAL_COLORS)
    norm = BoundaryNorm(SAL_BINS, cmap.N)
    lon_c, lat_c = corners_lonlat(sal.shape, tr_s, crs)
    land_edge, border = _style._geo()
    for a in (ax, ins):
        a.pcolormesh(lon_c, lat_c, sal, cmap=cmap, norm=norm, shading='flat',
                     rasterized=True, zorder=2)
        if len(land_edge):                  # boundary layers absent in the public release
            land_edge.plot(ax=a, facecolor='none', edgecolor='#9A9A9A', lw=0.35, zorder=3)
        if len(border):
            border.plot(ax=a, color='#555555', lw=0.55, zorder=3)
    _style.map_scatter(ax, ins, ob['lon'].values, ob['lat'].values,
                       s=oil_size(ob['Mt'].values), c=OIL_FACE, edgecolors=OIL_EDGE,
                       linewidths=0.35, alpha=0.9, zorder=5)
    # legends: saline classes (lower left), oilfield circle sizes (above it)
    h = [Patch(facecolor=c, edgecolor='none', label=l)
         for c, l in zip(SAL_COLORS, SAL_LABELS)]
    leg1 = ax.legend(handles=h, loc='lower left', ncol=2, frameon=False,
                     title='Saline aquifer (Mt CO$_2$ per 5-km cell)', fontsize=15,
                     title_fontsize=15, handlelength=1.1, handleheight=0.9,
                     labelspacing=0.25, columnspacing=1.0, borderaxespad=0.4)
    leg1._legend_box.align = 'left'
    ax.add_artist(leg1)
    _style.size_legend(ax, values=OIL_REF, size_fn=oil_size, color=OIL_FACE,
                       title='Oilfield (Mt CO$_2$ per 25-km block)', fontsize=15,
                       loc='lower left', bbox=(0.0, 0.215))
    ax.text(0.012, 0.985, 'a', transform=ax.transAxes, fontsize=24,
            fontweight='bold', va='top', ha='left')

    sub = gs[0, 1].subgridspec(1, 2, wspace=0.10)
    y = np.arange(len(tot))
    bx = fig.add_subplot(sub[0, 0])
    cx = fig.add_subplot(sub[0, 1], sharey=bx)
    for a_, col, colr, xl, tag in ((bx, 'saline_Gt', SAL_BAR, 'Saline aquifer\n(Gt CO$_2$)', 'b'),
                                   (cx, 'oilfield_Gt', OIL_BAR, 'Oilfield\n(Gt CO$_2$)', 'c')):
        a_.barh(y, tot[col], height=0.72, color=colr, edgecolor='none')
        a_.set_xlabel(xl)
        a_.grid(axis='x', color='#E3E3E3', lw=0.6)
        a_.set_axisbelow(True)
        for sp in ('top', 'right'):
            a_.spines[sp].set_visible(False)
        a_.tick_params(axis='y', length=0)
        a_.text(-0.02 if tag == 'c' else -0.62, 1.0, tag, transform=a_.transAxes,
                fontsize=24, fontweight='bold', va='bottom', ha='left')
    bx.set_yticks(y)
    bx.set_yticklabels(tot.index, fontsize=14)
    for t in bx.get_yticklabels():
        if t.get_text() == 'Offshore':
            t.set_fontweight('bold')
    plt.setp(cx.get_yticklabels(), visible=False)
    bx.set_ylim(len(tot) - 0.5, -0.5)
    _style.save(fig, OUT)

    readme = [
        {'item': 'data', 'value': 'DSA-storage potential.tif and EOR-storage potential.tif '
                                  '(00 model/中国地级市地图/carbon storage potential dataset)'},
        {'item': 'panel a', 'value': 'saline cells (5 km) in left-closed classes; oilfield cells '
                                     'summed over 5x5 blocks (25 km), circle area ~ storage'},
        {'item': 'panels b, c', 'value': 'cells attributed to a province by centre point; cells '
                                     'outside all provinces = Offshore'},
        {'item': 'saline total (Gt)', 'value': float(s_pts['Mt'].sum() / 1e3)},
        {'item': 'oilfield total (Gt)', 'value': float(o_pts['Mt'].sum() / 1e3)},
        {'item': 'R1 counterpart', 'value': 'FigS_storage_raster_maps (two Lambert rasters, '
                                            'continuous colour bars); not reused'},
        {'item': 'script', 'value': 'research_2/scripts/27_si_storage_potential.py'},
    ]
    cls = pd.cut(s_pts['Mt'], SAL_BINS, labels=SAL_LABELS, right=False)
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        tot.reset_index(names='province').to_excel(xw, sheet_name='province_Gt', index=False)
        cls.value_counts().reindex(SAL_LABELS).rename_axis('saline_class_Mt').reset_index(
            name='cells').to_excel(xw, sheet_name='saline_classes', index=False)
        ob.to_excel(xw, sheet_name='oilfield_25km_blocks', index=False)
        pd.DataFrame(readme).to_excel(xw, sheet_name='readme', index=False)
    print('saved', OUT + '.png/.pdf/.xlsx')


if __name__ == '__main__':
    main()
