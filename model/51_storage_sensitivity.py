# -*- coding: utf-8 -*-
"""Step 51 -- sensitivity of the storage limit to how the injection sinks are built.

The main case (step 13) takes onshore sinks as counties (max DSA cell + max EOR
cell) and offshore sinks as 45 km tiles (max DSA cell).  Because injection
cells are not additive, the offshore tile size sets how much offshore capacity
exists.  This step rematches plants and sinks (250 km, cheapest capture first)
with 25 km and 90 km offshore tiles and with no offshore storage, for the coal
loop (each plant stores c*E0*F) and for external energy (c*E0), and reports

    storage limit        CO2 avoided by the storage-feasible plants (Gt/yr)
    offshore / EOR share of the CO2 injected by those plants
    deliverable abatement at reserves of 20/50/70% and the reserve at which it
    falls to 1.0 Gt (step 34 allocation, water budget unchanged)

Output: outputs/r2_storage_sensitivity.xlsx
"""
import importlib
import os
import numpy as np
import pandas as pd

import _r2_config as C

c13 = importlib.import_module('13_source_sink')
c34 = importlib.import_module('34_eco_share')
OUT = os.path.join(C.OUTDIR, 'r2_storage_sensitivity.xlsx')
RADIUS = 250
VARIANTS = [('main (45 km offshore tiles)', dict()),
            ('25 km offshore tiles', dict(tile_km=25)),
            ('90 km offshore tiles', dict(tile_km=90)),
            ('no offshore storage', dict(offshore=False))]


def run():
    city, p = c34.load()
    rows = []
    for name, kw in VARIANTS:
        sinks, crs, chk = c13.load_sinks(**kw)
        m = c13.load_plants(crs)                       # need_inj: coal loop
        mx = m.copy()
        mx['need_inj'] = mx['co2_Mt_yr'] * C.CAPTURE_RATE   # external energy
        pp = p.copy()
        r = {'setting': name, 'offshore_capacity_Mt_yr': chk['offshore_DSA_Mt_yr'] if kw.get('offshore', True) else 0.0}
        for en, mm in (('coal', m), ('ext', mx)):
            res = c13.match(mm, sinks, RADIUS, 'cost')
            ok = pp.index.map(res['feasible']).fillna(False).astype(bool)
            pp[f'storage_ok_{en}_{RADIUS}'] = np.asarray(ok)
            f = res['feasible'].fillna(False).astype(bool)
            need = mm.set_index('pid')['need_inj']
            w = need[f[f].index]
            r[f'offshore_share_pct_{en}'] = 100 * np.average(res.loc[f, 'ocean_share'], weights=w)
            r[f'eor_share_pct_{en}'] = 100 * np.average(res.loc[f, 'eor_share'], weights=w)
            d0 = c34.deliverable(city, pp, 0.0, en, RADIUS)
            r[f'storage_limit_Gt_{en}'] = d0['storage_only_Gt']
            r[f'storage_feasible_GW_{en}'] = pp.loc[np.asarray(ok), 'cap_MW'].sum() / 1e3
            phis = np.round(np.arange(0, 0.91, 0.01), 2)
            dv = np.array([c34.deliverable(city, pp, ph, en, RADIUS)['deliverable_Gt'] for ph in phis])
            for ph in (0.2, 0.5, 0.7):
                r[f'deliv_{int(ph * 100)}_Gt_{en}'] = dv[np.argmin(abs(phis - ph))]
            r[f'phi_at_1Gt_{en}'] = float(np.interp(-1.0, -dv, phis)) if dv[0] >= 1.0 else 0.0
        rows.append(r)
        print(name, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)})
    return pd.DataFrame(rows)


def main():
    t = run()
    with pd.ExcelWriter(OUT) as xw:
        t.to_excel(xw, sheet_name='storage_sensitivity', index=False)
    print('wrote', OUT)


if __name__ == '__main__':
    main()
