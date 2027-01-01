# -*- coding: utf-8 -*-
"""SI figure: nationwide Thiessen (Voronoi) partition of the coal fleet.

Research 2 copy of `00 model/2_plot_figS_national_thiessen_map.py`, with the
same data and construction but a different layout and plant colour:

    row 1 : (a) 100 km, full width (large map)
    row 2 : (b) 250 km | (c) 500 km, side by side (half-width maps)

Each plant owns the territory

    face = national Thiessen cell of the plant  ∩  buffer(R km around the plant)

i.e. the nationwide partition without prefecture clipping.  Only the partition
is shown (cell outlines + plant points); no resource is mapped.  Every panel
carries a South China Sea inset in its lower-right corner.

Inputs  (read from `00 model`, not copied)
    faces_national_{100,250,500}km.gpkg   (21_compute_nationwide_thiessen_potential.py)
    中国标准地图/省级行政区.shp             (province outlines)
    plant points: research_2/outputs/r2_plant_level.xlsx (pid, lon, lat)

Outputs (research_2/outputs/figures)
    FigS_r2_thiessen_map.png / .pdf / .xlsx
"""
import os
import numpy as np
import pandas as pd
import geopandas as gpd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import _r2_config as C
import _style

OUT = os.path.join(C.FIGDIR, 'FigS_r2_thiessen_map')
PROV_SHP = C.LAND_SHP
FACES = os.path.join(C.MODEL, 'faces_national_%dkm.gpkg')

RADII = [100, 250, 500]                       # panels a, b, c
LABELS = {100: 'a', 250: 'b', 500: 'c'}

XLIM, YLIM = (73, 136), (17, 54)
SCS_EXTENT = (105, 125, 3, 25)
ASPECT = 1.0 / np.cos(np.radians(35))

# --- styling -----------------------------------------------------------------
FACE_EDGE = '#3a3a3a'       # Thiessen cell boundaries (the subject)
PROV_EDGE = '#bdbdbd'       # province outlines (context only)
PLANT_COLOR = _style.STORAGE  # R2 blue (#2F5D9E), replaces the red of the R1 figure
# line widths / marker sizes per panel size (the half-width maps are drawn at
# half scale, so their marks are thinned to keep the same look)
BIG = dict(face_lw=0.16, prov_lw=0.55, plant_s=5.0, ins_s=2.0, label=24, sub=20)
SMALL = dict(face_lw=0.10, prov_lw=0.40, plant_s=2.2, ins_s=1.0, label=24, sub=20)


def load_plants():
    x = pd.read_excel(C.PLANT_XLSX, sheet_name='plant_level',
                      usecols=['pid', 'lon', 'lat']).drop_duplicates('pid')
    x = x.dropna(subset=['lon', 'lat'])
    print('plants: %d' % len(x))
    return x


def draw_scs_inset(ax, g, plants, bd_scs, st):
    xmin, xmax, ymin, ymax = SCS_EXTENT
    iax = ax.inset_axes([0.755, 0.02, 0.235, 0.26])
    sub = g.cx[xmin:xmax, ymin:ymax]
    if len(sub):
        sub.plot(ax=iax, facecolor='none', edgecolor=FACE_EDGE,
                 linewidth=st['face_lw'] * 0.85)
    if len(bd_scs):
        bd_scs.plot(ax=iax, color='none', edgecolor=PROV_EDGE,
                    linewidth=st['prov_lw'] * 0.8)
    p = plants[plants['lon'].between(xmin, xmax) & plants['lat'].between(ymin, ymax)]
    if len(p):
        iax.scatter(p['lon'], p['lat'], s=st['ins_s'], c=PLANT_COLOR,
                    linewidths=0, zorder=5)
    iax.set_xlim(xmin, xmax)
    iax.set_ylim(ymin, ymax)
    iax.set_xticks([])
    iax.set_yticks([])
    for sp in iax.spines.values():
        sp.set_visible(True)
        sp.set_color('#555555')
        sp.set_linewidth(0.9)


def draw_panel(ax, r, g, plants, bd, bd_scs, st, xlabel=True, ylabel=True):
    g.plot(ax=ax, facecolor='none', edgecolor=FACE_EDGE,
           linewidth=st['face_lw'], zorder=1)
    bd.plot(ax=ax, color='none', edgecolor=PROV_EDGE,
            linewidth=st['prov_lw'], zorder=3)
    ax.scatter(plants['lon'], plants['lat'], s=st['plant_s'], c=PLANT_COLOR,
               linewidths=0, zorder=4)
    ax.set_xlim(*XLIM)
    ax.set_ylim(*YLIM)
    ax.set_aspect(ASPECT)
    ax.set_xlabel('Longitude (°E)' if xlabel else '')
    ax.set_ylabel('Latitude (°N)' if ylabel else '')
    # panel letter (single bold letter -> 8 pt in _style.save) + radius
    ax.text(0.012, 0.988, LABELS[r], transform=ax.transAxes,
            fontsize=st['label'], fontweight='bold', va='top', ha='left')
    ax.annotate('%d km' % r, (0.012, 0.982), xycoords='axes fraction',
                xytext=(22, 0), textcoords='offset points',
                fontsize=st['sub'], va='top', ha='left')
    draw_scs_inset(ax, g, plants, bd_scs, st)


def main():
    bd = gpd.read_file(PROV_SHP)
    if bd.crs is not None and not bd.crs.is_geographic:
        bd = bd.to_crs(epsg=4326)
    bd_scs = bd.cx[SCS_EXTENT[0]:SCS_EXTENT[1], SCS_EXTENT[2]:SCS_EXTENT[3]]
    plants = load_plants()

    faces, stats = {}, []
    for r in RADII:
        g = gpd.read_file(FACES % r).to_crs(epsg=4326)
        g['area_km2'] = g.to_crs(epsg=6933).area / 1e6
        faces[r] = g
        stats.append({'panel': LABELS[r], 'radius_km': r, 'faces': len(g),
                      'total_area_km2': float(g['area_km2'].sum()),
                      'median_area_km2': float(g['area_km2'].median()),
                      'min_area_km2': float(g['area_km2'].min()),
                      'max_area_km2': float(g['area_km2'].max())})
        print('%3d km: %d faces, median %.0f km2' % (r, len(g), g['area_km2'].median()))

    # one map is ~1.4:1; row 1 spans the width, row 2 holds two half-width maps
    fig = plt.figure(figsize=(12.4, 13.6))
    gs = fig.add_gridspec(2, 2, height_ratios=[2.0, 1.0], hspace=0.10, wspace=0.16,
                          left=0.075, right=0.988, top=0.988, bottom=0.075)
    draw_panel(fig.add_subplot(gs[0, :]), 100, faces[100], plants, bd, bd_scs, BIG,
               xlabel=False)
    draw_panel(fig.add_subplot(gs[1, 0]), 250, faces[250], plants, bd, bd_scs, SMALL)
    draw_panel(fig.add_subplot(gs[1, 1]), 500, faces[500], plants, bd, bd_scs, SMALL,
               ylabel=False)

    handles = [
        Line2D([], [], color=FACE_EDGE, lw=1.4, label='Thiessen cell (buffer-clipped)'),
        Line2D([], [], color=PROV_EDGE, lw=1.4, label='Province boundary'),
        Line2D([], [], marker='o', color='none', markerfacecolor=PLANT_COLOR,
               markeredgecolor='none', markersize=7, label='Coal power plant'),
    ]
    fig.legend(handles=handles, loc='lower center', ncol=3, frameon=False,
               fontsize=19, bbox_to_anchor=(0.5, 0.0))

    _style.save(fig, OUT)

    readme = [
        {'item': 'construction',
         'value': 'face = national Thiessen cell INTERSECT buffer(R km around the '
                  'plant point); no prefecture clipping'},
        {'item': 'layout', 'value': 'a = 100 km (full width); b = 250 km, c = 500 km (half width)'},
        {'item': 'what is shown',
         'value': 'the partition only: cell outlines and plant points, no resource mapped'},
        {'item': 'plants', 'value': '%d plants, plotted as points' % len(plants)},
        {'item': 'inset', 'value': 'South China Sea window (105-125 E, 3-25 N), lower right'},
        {'item': 'source',
         'value': '00 model/faces_national_<R>km.gpkg + research_2/outputs/'
                  'r2_plant_level.xlsx (lon/lat)'},
        {'item': 'script', 'value': 'research_2/scripts/24_si_thiessen_map.py'},
    ]
    with pd.ExcelWriter(OUT + '.xlsx') as xw:
        pd.DataFrame(stats).to_excel(xw, sheet_name='summary', index=False)
        pd.DataFrame(readme).to_excel(xw, sheet_name='readme', index=False)
    print('saved', OUT + '.png/.pdf/.xlsx')


if __name__ == '__main__':
    main()
