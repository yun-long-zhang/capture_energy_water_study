# -*- coding: utf-8 -*-
"""Shared Nature-style plotting configuration for all figures."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

# ---- palette --------------------------------------------------------------
# Muted, journal-style hues built on a blue / orange axis so that every pair
# used together stays distinguishable under deuteranopia, protanopia and
# tritanopia (checked with the Machado et al. 2009 simulation, CIELAB
# distance).  No rainbow maps: sequential data use single-hue or
# YlGnBu / YlOrBr ramps.
STORAGE = '#2F5D9E'        # storage / pipelines (blue)
STORAGE_L = '#7FB8DA'
WATER = '#C8553D'          # water (terracotta)
WATER_L = '#F2B8A2'
OK = '#3E9C8F'             # deliverable / solved (teal)
OK_L = '#9FD0C6'
ENERGY = '#DDAA33'         # energy (ochre)
GREY = '#7A7A7A'
GREY_L = '#D9D9D9'
INK = '#333333'
NEUTRAL = '#A0A0A0'        # neutral bars (lighter than GREY so INK whiskers stand out)
BAND = '#BDBDBD'           # 0.7-1.0 Gt target band
STATE_COLOR = {'neither': OK, 'storage only': STORAGE,
               'water only': '#F0A35E', 'both': '#B33A2B'}

# ---- Nature/journal style ----
plt.rcParams.update({
    # font
    'font.family': 'sans-serif',
    'font.sans-serif': ['Arial', 'Helvetica', 'DejaVu Sans'],
    'font.size': 20,
    'axes.titlesize': 22,
    'axes.labelsize': 20,
    'xtick.labelsize': 18,
    'ytick.labelsize': 18,
    'legend.fontsize': 18,
    'figure.dpi': 300,
    'savefig.dpi': 300,
    # spines / ticks
    # >= 0.25 pt at 183 mm (scale ~0.45)
    'axes.linewidth': 0.8,
    'xtick.major.width': 0.8,
    'ytick.major.width': 0.8,
    'xtick.major.size': 4.0,
    'ytick.major.size': 4.0,
    'xtick.direction': 'out',
    'ytick.direction': 'out',
    # no grid by default
    'axes.grid': False,
    'axes.axisbelow': True,
    # colors
    'axes.prop_cycle': plt.cycler(color=['#2F5D9E', '#C8553D', '#3E9C8F',
                                         '#E8A44A', '#7FB8DA', '#6B4C9A',
                                         '#DDAA33', NEUTRAL]),
    # margins
    'savefig.bbox': 'tight',
})


def panel_label(ax, text, x=0.0, y=1.0, dx=0.0, dy=0.02, fontsize=26):
    """Add a bold (a)/(b)/(c) panel label at the top-left, inside the axes.

    dx=0 keeps every label starting at the same left edge of its panel, so
    labels across panels are vertically aligned (left-aligned column).
    fontsize default 26 (matches other figures); pass 16 for combo figures.
    """
    ax.text(x + dx, y + dy, text, transform=ax.transAxes, fontsize=fontsize,
            fontweight='bold', va='bottom', ha='left')


def legend_below(ax, fig, handles, ncol, below=0.07, fontsize=16):
    """Place a legend centered below an axes, outside the frame and below the
    x-axis title, using FIGURE coordinates so positioning is deterministic and
    identical across figures (panel (a) map panels).

    below : distance (in figure fraction) between the axes bottom edge and the
            top of the legend; xlabel sits roughly ~0.05 below the axes, so
            0.07 clears it. Make sure the figure bottom margin leaves room.
    """
    pos = ax.get_position()
    xc = pos.x0 + pos.width / 2.0
    leg_top = pos.y0 - below
    ax.legend(handles=handles, loc='upper center', ncol=ncol, fontsize=fontsize,
              frameon=False, borderaxespad=0.0,
              bbox_to_anchor=(xc, leg_top), bbox_transform=fig.transFigure)
    return ax


def setup_panel(ax, xlabel=None, ylabel=None, title=None):
    """Apply uniform spines (box on), subtle grid off."""
    for spine in ax.spines.values():
        spine.set_linewidth(0.6)
    if xlabel:
        ax.set_xlabel(xlabel)
    if ylabel:
        ax.set_ylabel(ylabel)
    if title:
        ax.set_title(title)


# ------------------------------------------------- Nature text sizes -----
# Figures are drawn large (~15-17 in) and placed at Nature's double-column
# width (183 mm).  `nature_fonts` measures the saved (tight) width, converts
# every text to its size at 183 mm, and pulls it into 5-7 pt; panel labels
# (single bold lower-case letter) are set to 8 pt.  FONT_LOG keeps what was
# changed, for `19_check_fonts.py`.
NATURE_WIDTH_MM = 183.0
FONT_MIN, FONT_MAX, PANEL_PT = 5.0, 7.0, 8.0
FONT_LOG = []


def _is_panel(t):
    s = t.get_text()
    return len(s) == 1 and s in 'abcdefghij' and t.get_fontweight() in ('bold', 700, 'heavy')


def nature_fonts(fig, name='', width_mm=NATURE_WIDTH_MM):
    import matplotlib.text as mtext
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    w_in = fig.get_tightbbox(r).width
    k = (width_mm / 25.4) / w_in           # final pt per design pt
    rec = {'figure': name, 'width_in': round(w_in, 2), 'scale': round(k, 3),
           'min_before': 99.0, 'max_before': 0.0, 'changed': 0, 'n': 0}

    def fix(size, panel=False):
        eff = size * k
        rec['n'] += 1
        rec['min_before'] = min(rec['min_before'], eff)
        if not panel:
            rec['max_before'] = max(rec['max_before'], eff)
        new = PANEL_PT if panel else min(max(eff, FONT_MIN), FONT_MAX)
        if abs(new - eff) > 0.05:
            rec['changed'] += 1
        return new / k

    for ax in fig.axes:                     # tick labels survive redraws this way
        for which, axis in (('x', ax.xaxis), ('y', ax.yaxis)):
            lab = [t for t in axis.get_ticklabels() if t.get_text()]
            if lab:
                ax.tick_params(axis=which, labelsize=fix(lab[0].get_fontsize()))
    for t in fig.findobj(mtext.Text):
        if not t.get_visible() or not t.get_text().strip():
            continue
        t.set_fontsize(fix(t.get_fontsize(), _is_panel(t)))
    rec['min_before'] = round(rec['min_before'], 2)
    rec['max_before'] = round(rec['max_before'], 2)
    FONT_LOG.append(rec)
    return rec


def save(fig, out_base):
    import os
    nature_fonts(fig, os.path.basename(out_base))
    fig.savefig(out_base + '.png', dpi=300, bbox_inches='tight')
    fig.savefig(out_base + '.pdf', bbox_inches='tight')
    plt.close(fig)


# ------------------------------------------------------------- maps -----
# Every China map is drawn with the provincial outline, the national border
# and a framed inset of the South China Sea (standard map practice).
_GEO = {}
MAP_EXTENT = (73.0, 136.0, 17.5, 54.0)
SCS_EXTENT = (105.5, 123.0, 2.5, 24.5)
MAP_ASPECT = 1.0 / np.cos(np.radians(36))


def _geo():
    if not _GEO:
        import os
        import geopandas as gpd
        import _r2_config as C
        d = os.path.dirname(C.LAND_SHP)
        if os.path.exists(C.LAND_SHP):
            _GEO['land'] = gpd.read_file(C.LAND_SHP).to_crs(4326)
            _GEO['border'] = gpd.read_file(os.path.join(d, '国界线.shp')).to_crs(4326)
        else:  # public release: boundary layers not included, maps drawn without outlines
            print(f'note: {C.LAND_SHP} not found; maps are drawn without boundaries')
            _GEO['land'] = gpd.GeoDataFrame(geometry=[], crs=4326)
            _GEO['border'] = gpd.GeoDataFrame(geometry=[], crs=4326)
    return _GEO['land'], _GEO['border']


def _draw_base(ax, extent):
    land, border = _geo()
    if len(land):
        land.plot(ax=ax, facecolor='#F4F4F2', edgecolor='#B5B5B5', lw=0.35, zorder=0)
        border.plot(ax=ax, color='#7A7A7A', lw=0.55, zorder=1)
    ax.set_xlim(extent[0], extent[1])
    ax.set_ylim(extent[2], extent[3])
    ax.set_xticks([])
    ax.set_yticks([])


def china_map(ax, inset=True, frame=False, fill=False):
    """Base map of China with a South China Sea inset (lower right).

    frame=True draws the axes border; fill=True keeps the axes at the full
    size of its grid cell (the map extent grows instead), so a framed map
    lines up with the neighbouring panels.
    Returns the inset axes (or None); pass it to `map_scatter` so plants in
    the inset area are drawn there as well."""
    _draw_base(ax, MAP_EXTENT)
    ax.set_aspect(MAP_ASPECT, adjustable='datalim' if fill else 'box')
    for sp in ax.spines.values():
        sp.set_visible(frame)
        sp.set_linewidth(0.8 if frame else 0.6)
        sp.set_color('k')
    if not inset:
        return None
    ins = ax.inset_axes([0.835, 0.0, 0.165, 0.30])
    _draw_base(ins, SCS_EXTENT)
    ins.set_aspect(1.0 / np.cos(np.radians(13)))
    ins.set_anchor('SE')
    ins.set_facecolor('white')
    for sp in ins.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
        sp.set_color(INK)
    return ins


def map_scatter(ax, ins, x, y, **kw):
    """Scatter on the main map and, without a legend entry, on the inset."""
    h = ax.scatter(x, y, **kw)
    if ins is not None:
        kw = {k: v for k, v in kw.items() if k != 'label'}
        e0, e1, n0, n1 = SCS_EXTENT
        sel = (np.asarray(x) >= e0) & (np.asarray(x) <= e1) & \
              (np.asarray(y) >= n0) & (np.asarray(y) <= n1)
        if sel.any():
            for k in ('c', 's'):
                if k in kw and np.ndim(kw[k]) > 0:
                    kw[k] = np.asarray(kw[k])[sel]
            ins.scatter(np.asarray(x)[sel], np.asarray(y)[sel], **kw)
    return h


def cap_size(cap_MW, k=0.55):
    """Marker area (pt^2) for a plant of `cap_MW`; the same rule everywhere."""
    return np.sqrt(np.asarray(cap_MW, dtype=float)) * k


def size_legend(ax, k=0.55, values=(100, 1000, 5000), loc='upper left',
                bbox=None, fontsize=11.5, title='Capacity (MW)', color='#8C8C8C',
                size_fn=None):
    """Legend that explains what marker size stands for.  Added as a separate
    artist so it does not replace the colour legend."""
    size_fn = size_fn or (lambda v: cap_size(v, k))
    hs = [ax.scatter([], [], s=size_fn(v), color=color, edgecolors='none')
          for v in values]
    kw = dict(loc=loc, ncol=len(values), fontsize=fontsize, title=title,
              title_fontsize=fontsize, frameon=False, handletextpad=0.2,
              columnspacing=0.9, borderaxespad=0.3)
    if bbox is not None:
        kw['bbox_to_anchor'] = bbox
    from matplotlib.legend import Legend
    leg = Legend(ax, hs, [f'{v:,}' for v in values], **kw)
    leg._legend_box.align = 'left'
    ax.add_artist(leg)
    return leg


# ------------------------------------------------------- box-plot key -----
def box_key(ax, whis=(5, 95), violin=False, points=False, color='#9E9E9E',
            title='How to read', fontsize=12):
    """Draw a schematic box plot in its own axes `ax`, labelled with what each
    part shows (percentiles of the whiskers, quartiles, median; optionally the
    kernel density of a violin and the individual points)."""
    import numpy as np
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.08, 1.12)
    ax.axis('off')
    xc = 0.2
    lo, q1, med, q3, hi = 0.10, 0.36, 0.52, 0.66, 0.90
    if violin:
        y = np.linspace(0.02, 0.98, 200)
        dens = np.exp(-((y - 0.5) / 0.17) ** 2)
        w = 0.17 * dens / dens.max()
        ax.fill_betweenx(y, xc - w, xc + w, color=color, alpha=0.25, lw=0)
    if points:
        rng = np.random.default_rng(3)
        yy = np.clip(rng.normal(0.5, 0.17, 26), 0.03, 0.97)
        ax.scatter(xc + rng.uniform(-0.08, 0.08, len(yy)), yy, s=7, color=color,
                   alpha=0.6, edgecolors='none', zorder=2)
    ax.add_patch(plt.Rectangle((xc - 0.05, q1), 0.10, q3 - q1, fc='white',
                               ec='k', lw=1.0, zorder=3))
    ax.plot([xc - 0.05, xc + 0.05], [med, med], color='k', lw=2.0, zorder=4)
    for a, b in [(lo, q1), (q3, hi)]:
        ax.plot([xc, xc], [a, b], color='k', lw=1.0, zorder=3)
    for v in (lo, hi):
        ax.plot([xc - 0.03, xc + 0.03], [v, v], color='k', lw=1.0, zorder=3)
    lab = [(hi, f'{whis[1]}th percentile'), (q3, '75th percentile'), (med, 'Median'),
           (q1, '25th percentile'), (lo, f'{whis[0]}th percentile')]
    for yv, t in lab:
        ax.plot([xc + 0.07, 0.40], [yv, yv], color='#777777', lw=0.6)
        ax.text(0.42, yv, t, va='center', ha='left', fontsize=fontsize)
    extra = []
    if violin:
        extra.append('Shading: distribution\n(kernel density)')
    if points:
        extra.append('Dots: individual plants')
    if extra:
        ax.text(0.0, -0.06, '\n'.join(extra), va='top', ha='left',
                fontsize=fontsize, linespacing=1.3)
    if title:
        ax.text(0.0, 1.10, title, va='top', ha='left', fontsize=fontsize,
                fontweight='bold')
