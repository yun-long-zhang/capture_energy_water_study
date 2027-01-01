# -*- coding: utf-8 -*-
"""Step 21 -- research framework diagram (SI Fig S1).

Five modules linked by arrows:
    1 Data -> 2 IECM simulation -> 3 Water-energy-carbon nexus -> 5 Results
                               \\-> 4 Cost accounting  ------------/
Each module shows only its core content.

Output: figures/FigS_r2_workflow.(png|pdf)
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle

import _r2_config as C
import _style

W, H = 17.95, 9.4
INK = _style.INK
EN, WA, CA = _style.ENERGY, _style.WATER, _style.STORAGE
GR = '#5A5A5A'
COST = '#7B5EA7'
RES = _style.OK


def tint(hex_, a):
    r, g, b = (int(hex_[i:i + 2], 16) for i in (1, 3, 5))
    return '#%02x%02x%02x' % tuple(int(255 - (255 - c) * a) for c in (r, g, b))


def rbox(ax, x, y, w, h, fc, ec, lw=1.2, r=0.18, z=2, ls='-'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f'round,pad=0,rounding_size={r}',
                                fc=fc, ec=ec, lw=lw, zorder=z, ls=ls))


def arr(ax, p0, p1, color=INK, rad=0.0, lw=2.4, ms=20, ls='-', z=6):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle='-|>', mutation_scale=ms, color=color,
                                 lw=lw, ls=ls, zorder=z, shrinkA=0, shrinkB=0,
                                 connectionstyle=f'arc3,rad={rad}'))


def txt(ax, x, y, s, fs=13, c=INK, w='normal', ha='center', va='center', st='normal', z=7):
    ax.text(x, y, s, fontsize=fs, color=c, fontweight=w, ha=ha, va=va, style=st,
            zorder=z, linespacing=1.25)


def module(ax, x, y, w, h, col, num, title):
    """Rounded panel with a coloured title bar."""
    rbox(ax, x, y, w, h, tint(col, 0.07), col, lw=1.8, r=0.22)
    rbox(ax, x, y + h - 0.62, w, 0.62, col, col, lw=1.8, r=0.22, z=3)
    ax.add_patch(plt.Rectangle((x + 0.01, y + h - 0.62), w - 0.02, 0.3, fc=col, ec='none',
                               zorder=3))
    ax.add_patch(Circle((x + 0.42, y + h - 0.31), 0.21, fc='white', ec='none', zorder=4))
    txt(ax, x + 0.42, y + h - 0.31, num, fs=14, c=col, w='bold')
    txt(ax, x + 0.75, y + h - 0.31, title, fs=16.5, c='white', w='bold', ha='left')


def chip(ax, x, y, w, h, col, s, fs=12.5, bold=False):
    rbox(ax, x, y, w, h, 'white', col, lw=1.3, r=0.12, z=4)
    ax.add_patch(plt.Rectangle((x + 0.03, y + 0.07), 0.08, h - 0.14, fc=col, ec='none',
                               zorder=5))
    txt(ax, x + 0.25, y + h / 2, s, fs=fs, ha='left', w='bold' if bold else 'normal')


def main():
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W); ax.set_ylim(0, H); ax.axis('off')

    # ------------------------------------------------ 1 data
    D = (0.25, 0.6, 3.4, 8.2)
    module(ax, *D, GR, '1', 'Data')
    items = [('Freshwater resources\nand competing use', WA, 7.6),
             ('CO$_2$ injection capacity', CA, 6.65),
             ('Plants and units\n(5,442 units, 1,125 GW)', GR, 4.95),
             ('Local climate and\ncoal quality', GR, 3.85),
             ('Biomass residues and\nimported pellet price', EN, 2.65),
             ('Grid CO$_2$ factors and\nenergy prices', EN, 1.45)]
    for s, c, y in items:
        h = 0.95 if '\n' in s else 0.7
        chip(ax, D[0] + 0.2, y - h / 2, D[2] - 0.4, h, c, s, fs=14)

    # ------------------------------------------------ 2 IECM
    I = (4.45, 1.95, 3.55, 4.9)
    module(ax, *I, GR, '2', 'IECM simulation')
    ix = I[0] + I[2] / 2
    rbox(ax, I[0] + 0.3, 5.2, 1.35, 0.85, 'white', GR, lw=1.2, r=0.12, z=4)
    txt(ax, I[0] + 0.975, 5.625, 'Baseline\nunit', fs=14)
    rbox(ax, I[0] + I[2] - 1.65, 5.2, 1.35, 0.85, tint(CA, 0.15), CA, lw=1.4, r=0.12, z=4)
    txt(ax, I[0] + I[2] - 0.975, 5.625, '+ 90% amine\ncapture', fs=14)
    arr(ax, (I[0] + 1.68, 5.625), (I[0] + I[2] - 1.68, 5.625), GR, lw=1.6, ms=14)
    txt(ax, ix, 4.88, 'same electricity delivered', fs=13.5, st='italic', c='#555555')
    # capture-energy options
    txt(ax, ix, 4.47, 'Capture energy supplied by', fs=13, c=INK, w='bold')
    opts = ['Coal', 'Gas', 'Grid', 'Wind', 'Solar', 'Biomass']
    cw, cg = 0.98, 0.08
    x0 = ix - (3 * cw + 2 * cg) / 2
    for k, o in enumerate(opts):
        xk = x0 + (k % 3) * (cw + cg)
        yk = 3.83 if k < 3 else 3.31
        rbox(ax, xk, yk, cw, 0.44, tint(EN, 0.30 if k else 0.55), EN, lw=1.1, r=0.1, z=4)
        txt(ax, xk + cw / 2, yk + 0.22, o, fs=12.5)
    txt(ax, ix, 3.02, 'on-site, or external (boiler, heat pump)', fs=11.5,
        c='#555555', st='italic')
    for k, (s_, c) in enumerate([('fuel', EN), ('CO$_2$', CA), ('water', WA), ('cost', COST)]):
        xk = I[0] + 0.35 + k * 0.78
        rbox(ax, xk, 2.08, 0.68, 0.5, tint(c, 0.25), c, lw=1.1, r=0.1, z=4)
        txt(ax, xk + 0.34, 2.33, s_, fs=13.5)
    txt(ax, ix, 2.75, 'per-unit outputs', fs=13, c='#555555')

    # ------------------------------------------------ 3 nexus
    N = (8.95, 3.75, 5.0, 5.05)
    module(ax, *N, INK, '3', 'Water-energy-carbon nexus')
    E = (N[0] + 2.5, 7.4); Wt = (N[0] + 1.05, 5.3); Cb = (N[0] + 3.95, 5.3); R = 0.6
    for (p, c, lab) in [(E, EN, 'Energy'), (Wt, WA, 'Water'), (Cb, CA, 'Carbon')]:
        ax.add_patch(Circle(p, R, fc=tint(c, 0.25), ec=c, lw=2.2, zorder=4))
        txt(ax, *p, lab, fs=15, c=c, w='bold')

    def link(p, q, off, col, ls='-'):
        d = np.subtract(q, p); u = d / np.hypot(*d); n = np.array([-u[1], u[0]])
        arr(ax, tuple(np.add(p, u * (R + 0.06)) + n * off),
            tuple(np.subtract(q, u * (R + 0.06)) + n * off), col, lw=1.8, ms=15, ls=ls)

    link(Cb, E, 0.13, EN); link(E, Cb, 0.13, CA)
    txt(ax, Cb[0] - 0.3, 6.6, 'penalty\nloop', fs=13, st='italic', ha='left', c=INK)
    link(E, Wt, 0.0, WA)
    txt(ax, Wt[0] + 0.4, 6.6, 'cooling of\nextra energy', fs=13, st='italic', ha='right',
        c=INK)
    link(Cb, Wt, 0.14, WA)
    link(Wt, Cb, 0.14, WA, ls=(0, (4, 2.5)))
    txt(ax, (Wt[0] + Cb[0]) / 2, 5.8, 'water limit', fs=13, st='italic', c=WA)
    txt(ax, (Wt[0] + Cb[0]) / 2, 4.82, 'capture cooling', fs=13, st='italic', c=WA)
    # the two plant-level tests produced by the nexus
    chip(ax, N[0] + 0.15, 3.9, 2.3, 0.55, WA, 'Water-stressed?', fs=13, bold=True)
    chip(ax, N[0] + 2.55, 3.9, 2.3, 0.55, CA, 'Injection-feasible?', fs=13, bold=True)

    # ------------------------------------------------ 4 cost
    K = (8.95, 0.6, 5.0, 2.55)
    module(ax, *K, COST, '4', 'Cost accounting')
    parts = [('Capture', COST), ('Transport', CA), ('Storage', CA), ('Energy', EN)]
    for k, (s, c) in enumerate(parts):
        xk = K[0] + 0.2 + k * 1.22
        rbox(ax, xk, 1.42, 1.08, 0.6, tint(c, 0.22), c, lw=1.1, r=0.1, z=4)
        txt(ax, xk + 0.54, 1.72, s, fs=13.5)
        if k < 3:
            txt(ax, xk + 1.15, 1.72, '+', fs=15, w='bold')
    txt(ax, K[0] + K[2] / 2, 1.0, '= USD per tonne CO$_2$ avoided', fs=14.5, w='bold')

    # ------------------------------------------------ 5 results
    Rm = (14.75, 0.6, 3.0, 8.2)
    module(ax, *Rm, RES, '5', 'Results analysis')
    res = ['Deliverable\nabatement', 'Binding constraint:\nwater or storage',
           'Remedies: pipelines\nvs water saving', 'Capture-energy\ntrade-offs',
           'Structural causes:\nair cooling, clusters', 'Cost of feasible\nabatement']
    y0 = 7.6
    for k, s in enumerate(res):
        h = 0.95 if '\n' in s else 0.7
        y = y0 - k * 1.2
        chip(ax, Rm[0] + 0.18, y - h / 2, Rm[2] - 0.36, h, RES, s, fs=14)

    # ------------------------------------------------ arrows between modules
    dx = D[0] + D[2]
    arr(ax, (dx + 0.05, 4.4), (I[0] - 0.05, 4.4), GR)                     # data -> IECM
    arr(ax, (dx + 0.05, 7.12), (N[0] - 0.05, 7.12), GR)            # data -> nexus
    arr(ax, (dx + 0.05, 1.45), (K[0] - 0.05, 1.45), GR)                   # data -> cost
    arr(ax, (I[0] + I[2] + 0.05, 5.62), (N[0] - 0.05, 5.62), GR)            # IECM -> nexus
    arr(ax, (I[0] + I[2] + 0.05, 2.6), (K[0] - 0.05, 2.6), GR)         # IECM -> cost
    arr(ax, (N[0] + N[2] / 2, N[1] - 0.05), (K[0] + K[2] / 2, K[1] + K[3] + 0.05), GR)
    arr(ax, (N[0] + N[2] + 0.05, 6.3), (Rm[0] - 0.05, 6.3), GR)           # nexus -> results
    arr(ax, (K[0] + K[2] + 0.05, 1.9), (Rm[0] - 0.05, 1.9), GR)           # cost -> results
    txt(ax, (N[0] + N[2] / 2) + 0.15, (N[1] + K[1] + K[3]) / 2, 'pipeline distance',
        fs=12.5, st='italic', c='#555555', ha='left')

    _style.save(fig, C.FIGDIR + '/FigS_r2_workflow')


if __name__ == '__main__':
    main()
