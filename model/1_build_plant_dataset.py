# -*- coding: utf-8 -*-
"""Step 1 -- build the research-2 plant-level analysis dataset.

Merges four sources on `pid` (电厂编号, 2,171 plants):

    1. plant master     analysis data.xlsx :: 电厂数据
                        capacity, location, coal price, heat rate, capture cost,
                        energy penalty, emissions
    2. unit roll-up     analysis data.xlsx :: 机组数据  (5,442 units)
                        generation, efficiency, fuel, water withdrawal and
                        consumption for the baseline and CCS cases, plus the
                        capacity-weighted dominant cooling technology
    3. storage          SER_nationwide_results.xlsx :: plant_level
                        land / ocean / total storage and injection potential
                        and the resulting SER at 100 / 250 / 500 km
    4. water resource   water_thiessen_cityclip.xlsx :: plant_water
                        renewable water owned by the plant's face, competing
                        withdrawals, and water available to coal power under
                        different environmental-flow reserves

Everything downstream (archetypes, figures, manuscript numbers) reads
`r2_plant_level.xlsx`, so the merge rules live here and only here.

Output: outputs/r2_plant_level.xlsx   (sheet `plant_level`, + `readme`)
"""
import numpy as np
import pandas as pd

import _r2_config as C


# --------------------------------------------------------------------------
# unit -> plant roll-up
# --------------------------------------------------------------------------
def roll_up_units(u):
    """Aggregate the 5,442 units to 2,171 plants.

    Sums are used for extensive quantities (capacity, generation, fuel, water).
    Intensities (efficiency, water per MWh) are recomputed from the sums rather
    than averaged, so that a plant's intensity reflects its own mass balance.
    The dominant cooling technology is the one holding the most capacity.
    """
    u = u.copy()

    # ---- extensive quantities -------------------------------------------
    agg = u.groupby('pid').agg(
        n_units=('unit_id', 'count'),
        cap_MW=('cap_MW', 'sum'),
        gen_MWh=('gen_MWh', 'sum'),
        net0_MW=('net0_MW', 'sum'),
        net1_MW=('net1_MW', 'sum'),
        gen0_BkWh=('gen0_BkWh', 'sum'),
        gen1_BkWh=('gen1_BkWh', 'sum'),
        fuel0_t=('fuel0_t', 'sum'),
        fuel1_t=('fuel1_t', 'sum'),
        with_base_m3=('with_base_m3', 'sum'),
        with_ccs_m3=('with_ccs_m3', 'sum'),
        cons_base_m3=('cons_base_m3', 'sum'),
        cons_ccs_m3=('cons_ccs_m3', 'sum'),
        tcr0_Musd=('tcr0_Musd', 'sum'),
        tcr1_Musd=('tcr1_Musd', 'sum'),
        # capacity-weighted coal price is the meaningful plant average
        coal_usd_per_t=('coal_usd_per_t', 'mean'),
        coal_cv_GJ_per_t=('coal_cv_GJ_per_t', 'mean'),
    ).rename_axis('pid')

    # ---- dominant cooling technology (by capacity) -----------------------
    def _dom(g):
        s = g.groupby('cool_std')['cap_MW'].sum()
        return s.idxmax() if s.notna().any() else np.nan

    agg['cool_dom'] = u.groupby('pid').apply(_dom, include_groups=False)

    # capacity share of the dominant technology, and air-cooled capacity share
    share = u.pivot_table(index='pid', columns='cool_std', values='cap_MW',
                          aggfunc='sum', fill_value=0.0)
    tot = share.sum(axis=1).replace(0, np.nan)
    for k in C.COOL_ORDER:
        agg[f'cap_share_{k}'] = (share[k] / tot) if k in share.columns else 0.0
    agg['cap_share_air'] = agg[['cap_share_DAC', 'cap_share_IAC']].sum(axis=1)
    agg['cool_dom_share'] = [
        agg.loc[p, f'cap_share_{agg.loc[p, "cool_dom"]}']
        if pd.notna(agg.loc[p, 'cool_dom']) else np.nan for p in agg.index]

    # ---- intensities from the plant mass balance -------------------------
    g0 = agg['gen0_BkWh'] * 1e6      # BkWh -> MWh
    g1 = agg['gen1_BkWh'] * 1e6
    # efficiency is reported per unit; keep the capacity-weighted mean
    agg['eta0_pct'] = _cap_weighted(u, 'eta0_pct', 'cap_MW')
    agg['eta1_pct'] = _cap_weighted(u, 'eta1_pct', 'cap_MW')

    # water intensities (L per MWh) rebuilt from annual totals
    with np.errstate(divide='ignore', invalid='ignore'):
        agg['wi_base_l_per_MWh'] = agg['with_base_m3'] / g0 * 1e3
        agg['wi_ccs_l_per_MWh'] = agg['with_ccs_m3'] / g1 * 1e3
        agg['wc_base_l_per_MWh'] = agg['cons_base_m3'] / g0 * 1e3
        agg['wc_ccs_l_per_MWh'] = agg['cons_ccs_m3'] / g1 * 1e3

    # ---- retrofit-induced changes (%) ------------------------------------
    with np.errstate(divide='ignore', invalid='ignore'):
        agg['d_gen_pct'] = 100 * (1 - g1 / g0)
        agg['d_fuel_pct'] = 100 * (agg['fuel1_t'] / agg['fuel0_t'] - 1)
        agg['d_with_pct'] = 100 * (agg['with_ccs_m3'] / agg['with_base_m3'] - 1)
        agg['d_cons_pct'] = 100 * (agg['cons_ccs_m3'] / agg['cons_base_m3'] - 1)

    # ---- ABSOLUTE energy cost -------------------------------------------
    # derived later in `add_energy` once the emission factor is available
    agg['eta_drop_pp'] = agg['eta0_pct'] - agg['eta1_pct']
    agg['elec_lost_TWh'] = agg['gen0_BkWh'] - agg['gen1_BkWh']
    agg['cap_lost_MW'] = agg['net0_MW'] - agg['net1_MW']
    agg['fuel_added_Mt'] = (agg['fuel1_t'] - agg['fuel0_t']) / 1e6
    agg['energy_added_GJ'] = (agg['fuel1_t'] - agg['fuel0_t']) * \
        agg['coal_cv_GJ_per_t']
    agg['cap_cost_add_Musd'] = agg['tcr1_Musd'] - agg['tcr0_Musd']

    # freshwater-only intensity ratio, computed per unit then averaged by
    # capacity (unit-level intensities are what IECM reports)
    fw = u.loc[u['wi_base_fw_l_per_MWh'] > 0].copy()
    if len(fw):
        fw['ratio'] = fw['wi_ccs_fw_l_per_MWh'] / fw['wi_base_fw_l_per_MWh']
        agg['d_with_fw_pct'] = 100 * _cap_weighted(fw, 'ratio', 'cap_MW') - 100
        # per-litre absolute intensities (freshwater, seaweed excluded)
        agg['wi_base_fw_l_per_MWh'] = _cap_weighted(u, 'wi_base_fw_l_per_MWh', 'cap_MW')
        agg['wi_ccs_fw_l_per_MWh'] = _cap_weighted(u, 'wi_ccs_fw_l_per_MWh', 'cap_MW')

    # ---- capture energy per t captured (IECM 14, unit level) ---------------
    # regeneration heat q (GJ/t) and capture + compression electricity e
    # (MWh/t), weighted by the CO2 each unit removes at its real size
    if 'q_regen_GJ_per_t' in u.columns:
        k = (u['cap_MW'] / u['iecm_MW']).where(u['iecm_MW'] > 0, 1.0)
        rate = u['co2_removed_t_yr'] / u['hours']                  # t/h, IECM rating
        A = u['fan_MW'] + u['pump_MW'] + u['compression_MW']
        # Auxiliary load added by capture that IECM does not itemise: the drop in
        # net output beyond fan + pump + compression, less the part that scales
        # with the extra coal burned (base auxiliaries x extra fuel / base fuel:
        # flue-gas fans, FGD, coal handling).  The rest serves the capture unit
        # (mainly the cooling-water pumps and tower fans that reject its cooling
        # duty) and is charged to every energy source, not only to the coal loop.
        if 'gross0_MW' in u.columns:
            n0, n1 = u['net0_MW'] / k, u['net1_MW'] / k        # IECM rating
            fx = u['fuel1_t'] / u['fuel0_t'] - 1
            other = (n0 - n1) - A - (u['gross0_MW'] - n0) * fx
            u['e_aux_MWh_per_t'] = other.clip(lower=0).fillna(0) / rate
            u['e_fuelaux_MWh_per_t'] = ((u['gross0_MW'] - n0) * fx) / rate
        else:
            u['e_aux_MWh_per_t'] = 0.0
            u['e_fuelaux_MWh_per_t'] = np.nan
        u['e_itemised_MWh_per_t'] = A / rate
        u['e_capture_MWh_per_t'] = u['e_itemised_MWh_per_t'] + u['e_aux_MWh_per_t']
        u['_w'] = u['co2_removed_t_yr'] * k
        for col in ['q_regen_GJ_per_t', 'e_capture_MWh_per_t', 'e_itemised_MWh_per_t',
                    'e_aux_MWh_per_t', 'e_fuelaux_MWh_per_t', 'heat_to_elec',
                    'cooling_duty_tH2O_per_tCO2']:
            agg[col] = (u[col] * u['_w']).groupby(u['pid']).sum() / u['_w'].groupby(u['pid']).sum()

    return agg.reset_index()


def _cap_weighted(df, col, wcol):
    """Capacity-weighted mean of `col` within each plant."""
    def _f(g):
        w = g[wcol]
        v = g[col]
        m = v.notna() & w.notna() & (w > 0)
        if not m.any():
            return v.mean()
        return float((v[m] * w[m]).sum() / w[m].sum())
    return df.groupby('pid').apply(_f, include_groups=False)


# --------------------------------------------------------------------------
# derived indicators
# --------------------------------------------------------------------------
def add_storage_height(s, radii=None):
    """Storage metrics at every radius, with the main radius un-suffixed.

    Columns are emitted as `sto_{pool}_Mt`, `inj_{pool}_Mt_a`, `SER_store_{pool}`
    and `SER_inj_{pool}` for the MAIN radius (nominally 250 km), and as
    `SER_store_{pool}_{r}km` / `sto_{pool}_Mt_{r}km` for all radii, so that
    sensitivity analysis can pick any radius without re-merging.
    """
    radii = radii or C.STORAGE_RADII
    out = pd.DataFrame({'pid': s['pid']})
    out['emissions_Mt'] = s['emissions_Mt']

    for r in radii:
        suf = '' if r == C.MAIN_RADIUS else f'_{r}km'
        for pool in ('land', 'ocean', 'total'):
            out[f'sto_{pool}_Mt{suf}'] = s[f'sto_{r}_{pool}']
            out[f'inj_{pool}_Mt_a{suf}'] = s[f'inj_{r}_{pool}']
            out[f'SER_store_{pool}{suf}'] = s[f'SER_store_{r}_{pool}']
            out[f'SER_inj_{pool}{suf}'] = s[f'SER_inj_{r}_{pool}']
    return out


def add_water(m):
    """Two SEPARATE water burdens, plus the WSR stress test.

    Withdrawal and consumption are physically different and must never be
    merged into one "water burden":

        WITHDRAWAL  water taken and mostly returned -- it competes for water
                    at a point in time, so it maps onto WATER STRESS
        CONSUMPTION water removed from the system permanently (evaporated or
                    locked in products) -- it maps onto DEPLETION

    Both are expressed against the SAME denominator, the water actually
    available to the plant:

        A1_i = R_i * (1 - EFR) - U_i

    where R_i is the renewable water of the plant's own Thiessen face inside
    its prefecture, U_i the competing sectoral withdrawals in that face, and
    EFR the environmental-flow reserve.  A1 is what is left for coal power
    after ecosystems and other users have taken their share.

        withdrawal_share = W_withdrawal / A1   > 1  ->  water STRESS
        consumption_share = W_consumption / A1 > 1  ->  DEPLETION

    A1 <= 0 means the face is already over-allocated before coal power is
    considered.  Those plants are flagged `A1_usable == False` and treated as
    both stressed and depleting by definition, because no water is available.

    The analogous additive test, which avoids the negative-A1 artefact
    entirely, is the total-pressure water-supply ratio:

        WSR_i = (W_withdrawal + U_i + EFR * R_i) / R_i

    WSR > 1 is algebraically the same criterion as withdrawal_share > 1 (they
    agree on 99.8% of plants, the difference being only the four faces with
    R = 0).  WSR is retained as the stress indicator for continuity with the
    BECCS study, and `withdrawal_share_A1` is reported alongside it.

    Freshwater volumes come from the `除去海水` (sea-water-excluded) columns,
    so for seawater-cooled plants W is only the extra freshwater the capture
    system needs -- seawater abstraction itself does not compete with
    freshwater users, but capture make-up water does.
    """
    r = pd.to_numeric(m['R_亿m3'], errors='coerce').clip(lower=0)
    u = pd.to_numeric(m['U_竞争_亿m3'], errors='coerce').fillna(0.0).clip(lower=0)

    # ---- which demand counts as the plant's real burden ------------------
    # Under the service convention (C.SERVICE_BASIS) the plant makes up the
    # output lost to the energy penalty by running harder, so its real demand
    # is the demand at constant delivered electricity (see below).  That column MUST
    # already exist -- it is produced by `add_service_scale`, which `build()`
    # runs first.  Failing loudly here is deliberate: a silent fallback would
    # leave the service basis doing nothing while still labelling outputs as
    # service-equivalent.
    if C.SERVICE_BASIS and 'service_scale' not in m.columns:
        raise KeyError(
            "service_scale is missing: call add_service_scale() before "
            "add_water() in build(), otherwise the service basis is a no-op")
    use_scale = m['service_scale'] if C.SERVICE_BASIS else 1.0

    # The unit table gives water as IECM intensity (L per NET MWh of the case)
    # x the unit's generation, the same generation in both cases.  The CCS
    # volume is therefore already the water needed to deliver that generation
    # with capture, i.e. the constant-service volume: it must NOT be scaled by
    # service_scale again (corrected 2026-12-26).  The constant-hours volume,
    # kept for the SI, is the CCS intensity x the reduced generation G1 = G0/s.
    with_ccs = m['with_ccs_m3'] / 1e8            # constant service, m3 -> 亿m3
    with_base = m['with_base_m3'] / 1e8
    cons_ccs = m['cons_ccs_m3'] / 1e8
    cons_base = m['cons_base_m3'] / 1e8
    if not C.SERVICE_BASIS:                      # constant hours as primary basis
        with_ccs, cons_ccs = with_ccs / m['service_scale'], cons_ccs / m['service_scale']
    with_ccs_h = m['with_ccs_m3'] / 1e8 / m['service_scale']
    cons_ccs_h = m['cons_ccs_m3'] / 1e8 / m['service_scale']

    m['R_亿m3'] = r
    m['U_comp_亿m3'] = u
    m['ccs_withdrawal_hours_亿m3'] = with_ccs_h      # constant hours, for SI
    m['ccs_consumption_hours_亿m3'] = cons_ccs_h
    m['ccs_withdrawal_亿m3'] = with_ccs              # primary basis
    m['ccs_consumption_亿m3'] = cons_ccs
    m['base_withdrawal_亿m3'] = with_base
    m['base_consumption_亿m3'] = cons_base
    m['ccs_increment_亿m3'] = with_ccs - with_base
    m['consumption_increment_亿m3'] = cons_ccs - cons_base

    has_water = r > 0
    m['no_local_water_flag'] = (~has_water).astype(int)

    # ---- per-EFR: A1, the stress share and the depletion share ----------
    for efr in C.EFR_LIST:
        tag = f'EFR{int(round(efr * 100)):02d}'
        # additive stress test (no negative-availability artefact)
        m[f'wsr_{tag}'] = (with_ccs + u + efr * r) / r.where(has_water)
        # A1: what is actually available to coal power
        a1 = r * (1 - efr) - u
        m[f'A1_{tag}_亿m3'] = a1.where(has_water)
        usable = (a1 > 0) & has_water
        # depleting/stressed by definition where nothing is available
        m[f'withdrawal_share_{tag}'] = (with_ccs / a1.where(usable))
        m[f'consumption_share_{tag}'] = (cons_ccs / a1.where(usable))

    base_tag = f'EFR{int(round(C.EFR * 100)):02d}'
    m['wsr'] = m[f'wsr_{base_tag}']
    m['A1_亿m3'] = m[f'A1_{base_tag}_亿m3']
    m['A1_usable'] = (m['A1_亿m3'] > 0)
    m['withdrawal_share_A1'] = m[f'withdrawal_share_{base_tag}']
    m['consumption_share_A1'] = m[f'consumption_share_{base_tag}']

    # where A1 <= 0, the face cannot supply the plant at all
    m.loc[has_water & ~m['A1_usable'], 'withdrawal_share_A1'] = np.inf
    m.loc[has_water & ~m['A1_usable'], 'consumption_share_A1'] = np.inf

    # ---- the two flags, kept strictly separate --------------------------
    m['water_stressed'] = m['withdrawal_share_A1'] > 1        # withdrawal
    m['water_depleting'] = m['consumption_share_A1'] > 1      # consumption
    m.loc[~has_water, ['water_stressed', 'water_depleting']] = False

    # ---- one classification that respects the separation ----------------
    # "no available water" is its own category: A1 <= 0 means the face is
    # already over-allocated before coal power, so both ratios are undefined
    # and reporting them as "stressed" would swamp the real signal.
    def _wclass(r):
        if not r['A1_usable']:
            return 'no available water'
        if r['water_stressed'] and r['water_depleting']:
            return 'stress + depletion'
        if r['water_stressed']:
            return 'stress only'
        if r['water_depleting']:
            return 'depletion only'
        return 'neither'

    m['water_class'] = m.apply(_wclass, axis=1)

    m['avail_water_亿m3'] = m['A1_亿m3']
    m['water_use_share'] = (with_ccs / r.where(has_water))

    # --- regional water endowment ----------------------------------------
    m['R_per_GW'] = r / (m['cap_MW'] / 1000).replace(0, np.nan)
    m['regional_pressure'] = ((u + C.EFR * r) / r.where(has_water))
    return m


def add_service_scale(m):
    """The constant-SERVICE scale factor, computed FIRST.

    The energy penalty cuts net output, so at unchanged operating hours the
    retrofitted plant simply delivers less electricity.  Judging the retrofit
    on that basis understates it: a plant that delivers less has not solved the
    same problem.

    The chosen convention (option 1, user decision 2026-09-21) is that the
    plant itself makes up the lost output by running harder, assuming load
    headroom.  What it needs is captured by one factor:

        service_scale = gen0 / gen1      (>1: extra load or longer hours)

    Everything the plant consumes scales by that same factor, because all of it
    is driven by the additional fuel burn:

        fuel, water withdrawal, water consumption, gross CO2   all x scale

    So the energy penalty propagates into the water and carbon accounts as ONE
    multiplier, not three independent effects.  This is a WITHIN-plant
    mechanism, separate from the between-plant endowment independence the paper
    reports.

    This runs BEFORE `add_water` because every water volume depends on it, and
    before `add_carbon_dimension` for the residual-CO2 variants.
    """
    gen0, gen1 = m['gen0_BkWh'], m['gen1_BkWh']
    m['service_scale'] = gen0 / gen1.replace(0, np.nan)
    return m


def add_water_intensity(m):
    """Water intensities per unit of ELECTRICITY GENERATED.

    The denominator is the generation reported in the unit table
    (`发电量 MWH`, summed to plant level), i.e. the observed gross output.
    Generation, not nameplate capacity, is the physical driver of both water
    use and emissions, so m3/MWh is the comparable basis across plants that run
    very different numbers of hours.  1 m3/MWh is numerically 1 L/kWh.

    This also supplies `R_per_MWh`, the water-endowment intensity used
    throughout the analysis: renewable water owned by the plant's face divided
    by what the plant actually generates.
    """
    gen = m['gen_MWh'].replace(0, np.nan)            # unit-table generation
    m['gen_used_MWh'] = gen
    m['R_per_MWh'] = (m['R_亿m3'] * 1e8) / gen
    # the two demands, never merged: withdrawal stresses, consumption depletes.
    # These use the PRIMARY basis volumes, i.e. service-equivalent when
    # C.SERVICE_BASIS is True.  Constant-hours variants are kept for the SI.
    m['withdrawal_m3_per_MWh'] = m['ccs_withdrawal_亿m3'] * 1e8 / gen
    m['consumption_m3_per_MWh'] = m['ccs_consumption_亿m3'] * 1e8 / gen
    m['withdrawal_m3_per_MWh_hours'] = \
        m['ccs_withdrawal_hours_亿m3'] * 1e8 / gen
    m['consumption_m3_per_MWh_hours'] = \
        m['ccs_consumption_hours_亿m3'] * 1e8 / gen
    m['withdrawal_base_m3_per_MWh'] = m['with_base_m3'] / gen
    m['consumption_base_m3_per_MWh'] = m['cons_base_m3'] / gen
    return m


def add_carbon_dimension(m):
    """Net carbon avoided, accounting for the capture energy penalty.

    Two emission intensities are compared per plant:

        gross baseline   EI0 = fuel0 * CV * EF / gen0
        net after capture EI1 = fuel1 * CV * EF * (1 - capture_rate) / gen1

    `fuel1 > fuel0` because the capture system consumes additional fuel, and
    `gen1 < gen0` because of the parasitic load.  Both push EI1 up, so the
    *net* avoided fraction is always smaller than the nominal 90% capture rate
    -- this is the "carbon-reduction efficiency after the added energy demand"
    the analysis is after.

    Two variants are reported:

        net_avoided_pct        per-MWh (intensity) basis -- the plant's own
                               carbon performance per unit of electricity
        net_avoided_total_pct  absolute annual basis, i.e. how much of the
                               plant's original CO2 output actually disappears
                               (capture is applied to the *larger* fuel burn,
                               but less electricity is produced)
    """
    ef = m['ef_t_per_GJ']
    cv = m['coal_cv_GJ_per_t'].replace(0, np.nan)
    g0 = m['gen0_BkWh'] * 1e6           # BkWh -> MWh
    g1 = m['gen1_BkWh'] * 1e6

    with np.errstate(divide='ignore', invalid='ignore'):
        m['EI0_t_per_MWh'] = m['fuel0_t'] * cv * ef / g0
        m['EI1_t_per_MWh'] = m['fuel1_t'] * cv * ef * (1 - C.CAPTURE_RATE) / g1
        m['net_avoided_t_per_MWh'] = m['EI0_t_per_MWh'] - m['EI1_t_per_MWh']
        m['net_avoided_pct'] = 100 * m['net_avoided_t_per_MWh'] / m['EI0_t_per_MWh']

        # absolute annual basis, at CONSTANT OPERATING HOURS
        e0_tot = m['fuel0_t'] * cv * ef                    # t CO2/yr, baseline
        e1_gross = m['fuel1_t'] * cv * ef                  # t CO2/yr generated
                                                           # by the CCS plant
        e1_tot = e1_gross * (1 - C.CAPTURE_RATE)           # released to air
        m['co2_gross_Mt_yr'] = e1_gross / 1e6
        m['captured_Mt_yr'] = (e1_gross * C.CAPTURE_RATE) / 1e6
        m['residual_Mt_yr'] = e1_tot / 1e6
        m['net_avoided_total_pct'] = 100 * (e0_tot - e1_tot) / e0_tot

        # ---- the same accounting at CONSTANT SERVICE --------------------
        # Restoring the lost output requires the extra fuel burn to be scaled
        # by service_scale, so the residual is larger and the net saving
        # smaller.  This is the PRIMARY figure under C.SERVICE_BASIS.
        scale = m['service_scale'] if 'service_scale' in m else 1.0
        e_service = m['fuel1_t'] * scale * cv * ef * (1 - C.CAPTURE_RATE)
        m['residual_service_Mt'] = e_service / 1e6
        m['net_avoided_service_pct'] = 100 * (e0_tot - e_service) / e0_tot
        m['co2_added_service_Mt'] = ((m['fuel1_t'] * scale - m['fuel0_t'])
                                     * cv * ef * (1 - C.CAPTURE_RATE)) / 1e6

        # effective share of the nominal capture rate actually achieved
        m['capture_effectiveness'] = m['net_avoided_pct'] / 100 / C.CAPTURE_RATE
    return m


def add_archetypes(m):
    """Classify plants by their two resource endowments.

    `water_rich` uses the total-pressure WSR at the baseline environmental flow:
    WSR <= 1 means the plant's combined water pressure (its own CCS withdrawal,
    competing sectoral withdrawals and the environmental-flow reserve) is still
    within the renewable water of its own face.

    Seawater-cooled plants are NOT forced into the water-poor group: their
    freshwater W_i excludes seawater, so a WSR <= 1 for a SEA plant genuinely
    means its *freshwater* burden is small.  They are kept as their own label
    because their storage position (offshore) is structurally different.
    """
    m['storage_rich'] = m['SER_store_total'] >= C.SER_OK
    m['water_rich'] = m['wsr'] <= C.WSR_OK

    def _lab(r):
        if pd.isna(r['wsr']):
            return 'no local water data'
        if r['water_rich'] and r['storage_rich']:
            return 'water-rich + storage-rich'
        if r['water_rich']:
            return 'water-rich, storage-poor'
        if r['storage_rich']:
            return 'water-poor, storage-rich'
        return 'water-poor, storage-poor'

    m['archetype'] = m.apply(_lab, axis=1)

    # storage access split used for the coastal storyline.  "offshore only"
    # means the plant has no onshore storage reachable at the main radius and
    # must depend on offshore saline aquifers.
    m['storage_access'] = np.where(
        m['sto_land_Mt'] > 0, 'onshore',
        np.where(m['sto_ocean_Mt'] > 0, 'offshore only',
                 'no accessible storage'))
    # offshore dependency among plants that HAVE storage at all
    m['offshore_dependent'] = (m['storage_access'] == 'offshore only')
    return m


def add_energy(m):
    """Absolute and per-generation energy cost of the retrofit.

    `energy_penalty` is a ratio and is nearly constant across the fleet
    (CV ~ 0.10), so it cannot carry a trend.  The absolute quantities below do
    vary strongly (CV ~ 1.0) and are what matter for system planning: how much
    electricity is lost and how much extra coal must be burned.

    Intensities are per unit of ELECTRICITY GENERATED (MWh), consistent with
    the water metrics.  On this basis the energy loss is nearly flat across the
    fleet, which is precisely the paper's point that energy is spatially
    invariant -- whereas on a per-kW basis it would look like it varies 8-fold
    purely because plant utilisation differs.
    """
    m['eta_drop_pp'] = m['eta0_pct'] - m['eta1_pct']
    m['elec_lost_TWh'] = m['gen0_BkWh'] - m['gen1_BkWh']
    m['cap_lost_MW'] = m['net0_MW'] - m['net1_MW']
    m['fuel_added_Mt'] = (m['fuel1_t'] - m['fuel0_t']) / 1e6
    m['energy_added_GJ'] = (m['fuel1_t'] - m['fuel0_t']) * m['coal_cv_GJ_per_t']
    m['co2_added_Mt'] = m['fuel_added_Mt'] * m['coal_cv_GJ_per_t'] * \
        m['ef_t_per_GJ']
    m['cap_cost_add_Musd'] = m['tcr1_Musd'] - m['tcr0_Musd']

    # Energy loss is normalised by the plant's OWN baseline generation
    # (gen0_BkWh), not by the observed generation: elec_lost_TWh is derived from
    # the IECM baseline/CCS pair, so dividing by anything else would mix bases.
    # The result is identical to the retrofit's fractional generation loss.
    gen0 = m['gen0_BkWh'].replace(0, np.nan)
    m['elec_lost_per_MWh'] = (m['elec_lost_TWh'] / gen0)
    m['fuel_added_per_MWh'] = (m['fuel_added_Mt'] * 1e6) / \
        m['gen_MWh'].replace(0, np.nan)

    # ---- the energy CONSTRAINT ------------------------------------------
    # Absolute, externally anchored test: a plant is energy-burdened when it
    # loses a larger share of its own output than the fleet-average retrofit.
    # See _r2_config for why the median is NOT used.
    anchor = 100 * m['elec_lost_TWh'].sum() / m['gen0_BkWh'].sum()
    m['energy_anchor_pct'] = anchor
    m['c_energy_abs'] = m['d_gen_pct'] > anchor
    m['c_energy_median'] = m['d_gen_pct'] > m['d_gen_pct'].median()
    return m


# --------------------------------------------------------------------------
def build(verbose=True):
    units = C.load_units()
    plants = C.load_plants()
    ser = C.load_ser()
    water = C.load_water()

    roll = roll_up_units(units)
    m = (plants
         .merge(roll, on='pid', how='left', suffixes=('', '_unit'))
         .merge(add_storage_height(ser), on='pid', how='left')
         .merge(water, on='pid', how='left'))

    # emissions: prefer the plant master value, fall back to SER module
    m['emissions_Mt'] = m['co2_Mt_yr'].fillna(m['emissions_Mt'])

    m['is_coastal_city'] = m['city'].astype(str).isin(C.load_coastal())
    m['is_inland'] = ~m['is_coastal_city']

    # THE ORDER MATTERS: service_scale is needed by every water volume and by
    # the service-equivalent carbon residual, so it must come first.
    m = add_service_scale(m)
    m = add_water(m)
    m = add_carbon_dimension(m)
    m = add_energy(m)
    m = add_water_intensity(m)
    m = add_archetypes(m)

    if verbose:
        print(f'plant-level dataset: {m.shape[0]} plants x {m.shape[1]} cols')
        print('  capacity (GW)      :', round(m['cap_MW'].sum() / 1000, 1))
        print('  emissions (Mt/yr)  :', round(m['emissions_Mt'].sum(), 1))
        print('  missing wsr        :', int(m['wsr'].isna().sum()))
        print('  missing SER_total  :', int(m['SER_store_total'].isna().sum()))
    return m


README = [
    ('source', 'analysis data.xlsx (电厂数据 + 机组数据), '
               'SER_nationwide_results.xlsx, water_thiessen_cityclip.xlsx'),
    ('unit', 'plant (电厂编号 / pid); 2,171 plants, 5,442 units'),
    ('SER_store_*', 'storage-to-emission ratio at the main radius (250 km): '
                    'storage potential / (20-yr lifetime emissions), for the '
                    'land / ocean / total pools.  Suffixed variants '
                    '(_100km / _500km) hold the other radii.'),
    ('SER_inj_*', 'injection-based SER: annual injection capacity / annual '
                  'emissions'),
    ('wsr', 'total-pressure water-supply ratio at the baseline environmental '
            'flow (EFR50): (W_ccs + U_comp + EFR*R) / R.  WSR > 1 IS the '
            'water-stress criterion; it is algebraically the same test as '
            'withdrawal_share_A1 > 1 (they agree on 99.8% of plants).  Variants '
            'per EFR (20/37/50/80) are in wsr_EFR*.'),
    ('A1_亿m3', 'water actually available to the plant after the '
                'environmental-flow reserve and competing sectoral '
                'withdrawals: R*(1-EFR) - U_comp.  A1 <= 0 means the face is '
                'over-allocated before coal power is considered '
                '(A1_usable == False).'),
    ('withdrawal_share_A1', 'W_withdrawal / A1 -- the WATER-STRESS test.  '
                            'Withdrawal is water taken and mostly returned, so '
                            'it competes for supply at a point in time.  > 1 '
                            'means the plant stresses its local water system.'),
    ('consumption_share_A1', 'W_consumption / A1 -- the DEPLETION test.  '
                             'Consumption is water removed from the system '
                             'permanently (evaporated), so > 1 means the plant '
                             'depletes more than the system replenishes.  '
                             'DO NOT merge this with the withdrawal share.'),
    ('water_stressed', 'withdrawal_share_A1 > 1'),
    ('water_depleting', 'consumption_share_A1 > 1'),
    ('water_class', "one of 'no available water' (A1 <= 0), 'stress + "
                    "depletion', 'stress only', 'depletion only', 'neither'.  "
                    "A1 <= 0 is its own category because both ratios are "
                    "undefined there and lumping it in would swamp the signal."),
    ('withdrawal_m3_per_MWh', 'CCS-case water WITHDRAWAL per unit of generated '
                              'electricity (m3/MWh; numerically L/kWh)'),
    ('consumption_m3_per_MWh', 'CCS-case water CONSUMPTION per unit of '
                               'generated electricity (m3/MWh).  Kept strictly '
                               'separate from the withdrawal intensity: the '
                               'two rank technologies in opposite directions.'),
    ('R_per_MWh', 'renewable water owned by the plant\'s face divided by the '
                  'electricity the plant actually generates (m3/MWh).  This is '
                  'the water-endowment intensity used throughout the analysis: '
                  'generation, not nameplate capacity, is the physical driver '
                  'of both water use and emissions, so a per-MWh basis is '
                  'comparable across plants with different utilisation.'),
    ('gen_used_MWh', 'the generation used as the denominator of every '
                     'intensity: the sum of the unit table\'s 发电量 MWH'),
    ('R_per_GW', 'the same resource divided by nameplate capacity (1e8 m3/GW). '
                 'Kept for reference only -- a low value can simply reflect a '
                 'large but under-used plant.'),
    ('elec_lost_per_MWh', 'electricity sacrificed per unit of generated '
                          'electricity (MWh/MWh); near-flat across the fleet, '
                          'which is why energy cannot be a siting criterion'),
    ('water_rich', 'wsr <= 1'),
    ('storage_rich', 'SER_store_total >= 1 at the main radius'),
    ('net_avoided_pct', 'net CO2 avoided per MWh as a % of the pre-retrofit '
                        'emission intensity, after the capture energy penalty '
                        '(extra fuel burned and parasitic load).  Lower than '
                        'the nominal 90% capture rate.'),
    ('net_avoided_total_pct', 'the same on an absolute annual basis, but at '
                              'CONSTANT OPERATING HOURS: the retrofit as '
                              'simulated produces less electricity, so part of '
                              'the apparent saving is simply missing output'),
    ('service_scale', 'gen0/gen1, the factor by which the CCS plant must work '
                      'harder (higher load or longer hours) to deliver the '
                      'same electricity as the baseline.  Median 1.17, i.e. '
                      '+16.9%.  Computed FIRST because every water volume and '
                      'the service-equivalent CO2 residual depend on it.'),
    ('ccs_withdrawal_亿m3', 'PRIMARY water withdrawal: service-equivalent when '
                            'C.SERVICE_BASIS is True (as-measured x '
                            'service_scale), otherwise as-measured'),
    ('ccs_withdrawal_hours_亿m3', 'the as-measured withdrawal at constant '
                                  'operating hours, kept for the SI comparison'),
    ('net_avoided_total_pct', 'net CO2 avoided at CONSTANT OPERATING HOURS: '
                              'the retrofit as simulated produces less '
                              'electricity, so part of the apparent saving is '
                              'simply missing output'),
    ('net_avoided_service_pct', 'net CO2 avoided while still delivering the '
                                'original MWh, i.e. the SERVICE-equivalent '
                                'figure.  This is the PRIMARY number: the '
                                'nominal 90% capture rate delivers about '
                                '85.9%, not 87.8%.'),
    ('elec_lost_TWh', 'absolute electricity sacrificed by the retrofit '
                      '(baseline generation - CCS-case generation), TWh/yr; '
                      'the metric that varies most across the fleet'),
    ('fuel_added_Mt', 'extra coal burned by the capture plant, Mt/yr'),
    ('energy_added_GJ', 'extra fuel energy consumed by capture, GJ/yr'),
    ('co2_added_Mt', 'the CO2 emitted by burning that extra coal, before '
                     'capture -- what erodes the nominal 90% capture rate'),
    ('eta_drop_pp', 'efficiency loss in percentage points (eta0 - eta1)'),
    ('cap_lost_MW', 'net electrical output lost to the capture system, MW'),
    ('captured_Mt_yr', 'CO2 captured at the plant, Mt/yr'),
    ('archetype', 'cross of water_rich and storage_rich'),
    ('storage_access', 'onshore if 250-km land storage > 0, else offshore only '
                       'if ocean storage > 0, else no accessible storage'),
    ('no_local_water_flag', '1 where the plant\'s Thiessen face has no '
                            'renewable water (R = 0)'),
]


def main():
    m = build()
    out = C.PLANT_XLSX
    with pd.ExcelWriter(out) as xw:
        m.to_excel(xw, sheet_name='plant_level', index=False)
        pd.DataFrame(README, columns=['field', 'description']).to_excel(
            xw, sheet_name='readme', index=False)
    print('\nwrote', out)


if __name__ == '__main__':
    main()
