# Capture energy, water and storage of China's coal fleet — code and data release

Code, inputs, results and figures for the paper
“Carbon capture energy shifts burdens across systems and erodes ecological water in China’s coal bases”.

The analysis follows the energy demand of amine carbon capture plant by plant through China's
operating coal fleet (2,171 plants, 5,442 units, 1,125 GW), sets the resulting water use against the
water budgets of 297 prefectures, and matches the captured CO2 with annual injection capacity.

## Layout

```
capture_energy_water_study/
├── model/                analysis and figure scripts (Python), run from this folder
│   └── data_preparation/   how inputs/R2_input_data.xlsx was made from the original files
├── inputs/
│   ├── R2_input_data.xlsx  every input table, one sheet each, with English column names
│   ├── sample/             unit_cooling_sample.csv: randomly assigned unit cooling types so the code runs (note 5)
│   └── spatial/            GIS layers: CO2 storage rasters (Fan et al. 2025) with a storage-cell table, biomass residue rasters (Huang et al. 2026)
├── results/              tables and pickles written by the scripts (figures go to results/figures/)
└── figures/              main and Supplementary figures under the paper's numbering (.png, .pdf, .xlsx)
```

`model/_r2_config.py` holds every path and parameter. It points to `inputs/` and writes to
`results/`, so the release runs where it is unpacked.

### Input workbook

`inputs/R2_input_data.xlsx` holds all tabular inputs:

| Sheet | Content |
|---|---|
| `readme` | One row per sheet: content, number of rows, source, and the script that reads it |
| `columns` | One row per column: English name, original header, description and unit |
| `value_names` | Original (Chinese) value of every translated cell, by sheet and column |
| `units` | 5,442 operating units (unit cooling technology and steam parameters not included, see note 5) with their IECM simulation with and without 90% amine capture (efficiency, fuel, water withdrawal and consumption, regeneration heat, capture electricity) |
| `plants` | 2,171 plants: location, capacity, hours, emissions, heat rate, coal price |
| `plant_storage` | Storage and injection capacity within 100, 250 and 500 km of each plant |
| `plant_water_thiessen` | Water resources of each plant's Thiessen cell |
| `coastal_prefectures` | Coastal prefectures |
| `city_water_budget` | Prefecture water budgets: ten-year means of renewable water, withdrawal and non-cooling consumption, SNWD Middle Route inflow |
| `city_withdrawal_2021` | 2021 withdrawal of the 35 prefectures missing from the ten-year compilation |
| `city_water_control_target` | 2025 water-use control targets of 10 prefectures with uncounted inflows and 9 on the lower Yangtze, with sources |
| `city_water_correction` | Corrections to the compiled prefecture water budgets, with sources |
| `price_water_resource_tax` | Provincial water resource tax rates for industry, with sources |
| `price_*` (other) | Provincial coal benchmark tariffs, city-gate gas prices, wind and solar mechanism prices |
| `unit_inventory`, `coal_samples`, `hswud_province` | Inputs of Supplementary Figs. 7, 8 and 11 (`unit_inventory`: operating units only) |

The scripts read each sheet through `C.read_input(sheet)`. It restores the original header of each
column, which the code uses as a key, so the code and the results are the same as with the original
files. The Yellow River allocation (2024/25) and the East Route deliveries are constants in
`32_city_water.py`, with their sources.

`model/data_preparation/` documents how the workbook was made from the original files:
`30_iecm_extract.py` and `31_unit_table_v14.py` turn the IECM exports into the unit table, and
`44_prepare_inputs.py` writes the workbook. These three scripts need the original files, which are not
included.

## Figures

Each figure is given as `.png` (300 dpi), `.pdf` (vector) and, where it has numeric content, `.xlsx`
with the numbers behind each panel (source data). The second part of each file name is the name the
scripts write.

| File | Paper item | Content | Script |
|---|---|---|---|
| `Fig1_Fig_v2_1_energy` | Fig. 1 | Coal loop; fleet outcomes by source of capture energy | `35_figures_v2.py` (uses `17_main_figures.fig2`) |
| `Fig2_Fig_v2_2_consumption` | Fig. 2 | Consumption by cooling technology; air-cooling clawback; dry-cooled capture unit and cost per m3 saved | `35_figures_v2.py` (d, e use `46_dry_capture_cooling.py`) |
| `Fig3_Fig_v2_3_eco` | Fig. 3 | Share of water left before capture against its fall; utilisation and retrofit scale; distribution across the fleet | `35_figures_v2.py` |
| `Fig4_Fig_v2_4_tradeoff` | Fig. 4 | Ecological reserve versus deliverable abatement, with Monte Carlo bands | `35_figures_v2.py` |
| `Fig5_Fig_v2_5_economics` | Fig. 5 | Full-chain cost and the implied value of water | `35_figures_v2.py` |
| `SuppFig01_FigS_v2_biomass` | Supplementary Fig. 1 | Biomass residues and delivered cost when the whole fleet burns biomass | `37_si_figures_v2.py` |
| `SuppFig02_FigS_v2_cooling` | Supplementary Fig. 2 | Capture water by cooling technology; plants for which external energy is cheaper | `37_si_figures_v2.py` |
| `SuppFig03_FigS_v2_hotspot_map` | Supplementary Fig. 3 | Prefectures where capture lowers the share of water left by more than 5 percentage points | `35_figures_v2.py` |
| `SuppFig04_FigS_v2_eco_more` | Supplementary Fig. 4 | Water left for ecosystems: external energy and the 20% class | `37_si_figures_v2.py` |
| `SuppFig05_FigS_v2_sensitivity` | Supplementary Fig. 5 | Response of the energy choice to a water price | `37_si_figures_v2.py` |
| `SuppFig06_FigS_r2_workflow` | Supplementary Fig. 6 | Research framework | `21_workflow_figure.py` |
| `SuppFig07_FigS_r2_plants` | Supplementary Fig. 7 | Coal units by location, age, size and cooling (the map needs the unit cooling data, note 5) | `28_si_plants_coal.py` |
| `SuppFig08_FigS_r2_coal_quality` | Supplementary Fig. 8 | Coal samples by mining region | `28_si_plants_coal.py` |
| `SuppFig09_FigS_r2_energy_penalty` | Supplementary Fig. 9 | Energy penalty by cooling technology | `4_energy_dimension.py` |
| `SuppFig10_FigS_v2_city_water` | Supplementary Fig. 10 | Prefecture water budgets | `37_si_figures_v2.py` |
| `SuppFig11_FigS_r2_sectoral_withdrawal` | Supplementary Fig. 11 | Competing withdrawal by sector and province | `26_si_sectoral_withdrawal.py` |
| `SuppFig12_FigS_v2_withdrawal` | Supplementary Fig. 12 | Withdrawal-based scenario | `37_si_figures_v2.py` |
| `SuppFig13_FigS_r2_storage_potential` | Supplementary Fig. 13 | Geological storage potential | `27_si_storage_potential.py` |
| `SuppFig14_FigS_r2_thiessen_map` | Supplementary Fig. 14 | Thiessen cells for exclusive-access matching | `24_si_thiessen_map.py` (see note 3) |
| `SuppFig15_FigS_v2_uncertainty` | Supplementary Fig. 15 | Validation against the national quota; Monte Carlo uncertainty | `37_si_figures_v2.py` |

## Environment

Python 3.9 with the packages in `requirements.txt`:

```bash
pip install -r requirements.txt
```

## Reproducing

Run from `model/`, in this order (each step reads the outputs of the earlier ones):

```bash
cd model
python 1_build_plant_dataset.py    # plant-level dataset -> results/r2_plant_level.xlsx
python 4_energy_dimension.py       # energy penalty (Supplementary Fig. 9)
python 13_source_sink.py           # shared-access source-sink matching
python 14_cost_feasibility.py      # transport and storage costs
python 15_unit_features.py         # unit features, air-cooling clawback inputs
python 48_biomass_supply.py        # residue allocation and imported pellets, whole fleet on biomass (Supplementary Note 6)
python 16_penalty_loop.py          # energy-penalty loop and sources of capture energy
python 32_city_water.py            # prefecture water budgets
python 33_energy_options.py        # seven sources of capture energy, full-chain cost
HP_COP=3.4 R2_OPT_OUT=sensitivity/sens_mvr   python 33_energy_options.py
HP_CAPEX=0.9 R2_OPT_OUT=sensitivity/sens_capex python 33_energy_options.py
HP_COP=2.2 R2_OPT_OUT=sensitivity/sens_cop22 python 33_energy_options.py
python 49_biomass_equilibrium.py   # biomass for the plants that choose it (Fig. 5b,c)
python 34_eco_share.py             # water left for ecosystems, deliverable abatement
python 50_retrofit_pool.py         # 2035 retrofit pool (Supplementary Note 17)
python 51_storage_sensitivity.py   # offshore tile size and no-offshore case (Supplementary Note 8)
python 39_withdrawal_scenario.py   # withdrawal-based scenario
python 40_validation_uncertainty.py  # quota validation and Monte Carlo (1,000 draws, fixed seed)
python 46_dry_capture_cooling.py     # dry-cooled capture unit, estimate outside IECM (Supplementary Note 15)
python 47_water_storage_attribution.py  # what limits deliverable abatement; joint optimisation (Supplementary Note 16)
python 35_figures_v2.py            # Figs. 1-5 and Supplementary Fig. 3
python 37_si_figures_v2.py         # Supplementary Figs. 1, 2, 4, 5, 10, 12, 15
python 21_workflow_figure.py; python 26_si_sectoral_withdrawal.py
python 27_si_storage_potential.py; python 28_si_plants_coal.py
```

`results/` already contains every output, so any step can be run on its own. Most steps need the cooling technology of each unit, which is not included in the release (note 5). Without `inputs/unit_cooling.csv` the code uses the sample file `inputs/sample/unit_cooling_sample.csv` and prints a note; in either case start from `1_build_plant_dataset.py`, because the shipped plant-level results do not carry the cooling columns.

A from-scratch run (empty `results/`, all steps above, with the full unit data) was checked on 2026-12-27 against the shipped `results/` and the figure source data: every table is identical except the joint optimum of `47_water_storage_attribution.py`, which the MILP solver reproduces to within its 0.01% optimality gap (differences of about 10^-6), and the Thiessen map (note 3).

## Data sources

The plant inventory combines China's National Carbon Emission Data Reporting System, the Global
Coal Plant Tracker (Global Energy Monitor) and China Electricity Council benchmarking data. Each unit
was simulated with the Integrated Environmental Control Model (IECM v14.0, Carnegie Mellon
University). The model itself is not included; its unit-level results are in
the `units` sheet of the input workbook.

Other inputs:
- **Prefecture water budgets**: provincial Water Resources Bulletins (ten-year means), plus 2021 bulletins for 35 prefectures; 2025 water-use control targets of municipal and provincial governments for 19 prefectures (sheet `city_water_control_target`).
- **Water allocations**: Yellow River mainstem allocation for 2024/25 (Yellow River Conservancy Commission) and South-to-North Water Diversion deliveries.
- **CO2 injection capacity**: Fan et al., *Sci. Data* 12 (2025).
- **Biomass residues**: 1 km agricultural and forestry residue rasters for 2020, Huang et al., *Sci. Data* 13 (2026) (`inputs/spatial/biomass_huang2026`); residue price, haulage cost and imported pellet price as in Supplementary Note 6.
- **Sectoral withdrawal**: HSWUD.
- **Water resource tax**: provincial tax rates (sheet `price_water_resource_tax`).
- **Energy prices**: provincial coal benchmark tariffs, wind and solar mechanism prices and city-gate gas prices.
- **Boundaries**: standard map, review no. GS(2022)1873. The boundary layers are not redistributed (see note 2).

Full references are in Supplementary Table 4 of the paper.

## Notes

1. All values in the input workbook are in English. Place names use pinyin or their conventional English form (for example Inner Mongolia, Ordos, Urumqi); places that share a pinyin name carry the province, e.g. Suzhou (Jiangsu) and Suzhou (Anhui). Titles of Chinese-language documents are translated and marked "(in Chinese)". The original Chinese values, as in the official statistics, are kept in sheet `value_names`, and the original column headers in sheet `columns`; `_r2_config.read_input` restores both, so the code works on the original values.
2. The administrative boundary layers (national border, provinces and counties of the standard map GS(2022)1873) are not included. Their only use in the calculations is to assign each injection-capacity grid cell to a county and to mark land cells; this assignment is provided in `inputs/spatial/co2_storage_fan2025/storage_cells_county.csv.gz` (cell coordinates in the raster's projection, county number, land flag, DSA and EOR injection capacity), which `13_source_sink.py` reads when the boundary layers are absent and which gives identical results; likewise, the province of each storage-potential cell is given in `storage_potential_cells_province.csv.gz`, which `27_si_storage_potential.py` reads. Without the layers, maps are drawn without boundary outlines; the published maps are in `figures/`. Users who obtain the layers can place `国界线.shp`, `省级行政区.shp` and `全国县级统计数据.shp` (with their companion files) in `inputs/spatial/boundaries/`.
3. The Thiessen faces behind Supplementary Fig. 14 (`faces_national_<R>km.gpkg`) are not included. The figure and its numbers are given in `figures/`, and the faces can be rebuilt from the plant coordinates.
4. The Monte Carlo analysis uses a fixed seed (`SEED = 20261129` in `40_validation_uncertainty.py`). `R2_MC_N` changes the number of draws.
5. Unit-level cooling and steam data. The cooling technology and the steam parameters of individual units are not included in the release; they can be obtained from the original unit-level sources (see Data sources), some of which are available to members only (e.g. the National Carbon Emission Data Reporting System). These columns are left out of `units`, `plants` and `unit_inventory`, and per-plant columns derived from them (cooling type, dominant cooling, capacity shares by cooling, air-cooled flag, steam class) are left out of the shipped `results/` and figure source data. Planned units and unit coordinates are also left out of `unit_inventory`, since the study covers operating units only and plant locations are given in `plants`. Statistics aggregated by cooling technology or steam class are kept. All shipped results and figures were computed with the full data. So that the code runs without the unit-level data, `inputs/sample/unit_cooling_sample.csv` gives each unit a cooling type drawn by randomly permuting the fleet's cooling labels (fixed seed): the national count of units by cooling type is the actual one, but the label of any single unit carries no information, and results obtained with it differ from the paper. A run from `1_build_plant_dataset.py` through all steps with the sample file was checked on 2027-01-01. To reproduce the paper, place `inputs/unit_cooling.csv` with columns `unit_id` and `cooling` (values `closed_loop`, `once through`, `DAC`, `IAC`, `seawater cooling`) in `inputs/`; it takes precedence over the sample file, and a run from `1_build_plant_dataset.py` then reproduces the shipped results (checked on 2026-12-28); the steam class, used only in a descriptive table of `16_penalty_loop.py` (`by_steam`), shows as "not included".

## Licence

The code and the data compiled for this study are released under the Creative Commons Attribution 4.0
International licence (CC BY 4.0); see `LICENSE`. Please cite the paper when using them.
Third-party datasets included here (CO2 injection-capacity rasters of Fan et al. 2025 and biomass residue
rasters of Huang et al. 2026) remain under the terms set by their authors; cite the original sources listed above.
