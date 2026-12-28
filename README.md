# Volve Reservoir Characterization

An end-to-end reservoir characterization of Equinor's **Volve field** (Norwegian North Sea), rebuilt in open Python: the same chain a G&G team runs in commercial software, with every step checked against Equinor's own interpretation where one exists.

| Stage | Work | Check | Status |
|---|---|---|---|
| 1. Petrophysics | Shale volume, porosity, water saturation, net pay | Compared with Equinor's CPI logs | Code + tests done; real-data run pending |
| 2. Well tie | Synthetic seismogram, wavelet extraction, time-depth | Correlation with the seismic trace at the well | Planned |
| 3. Impedance inversion | Model-based acoustic impedance inversion, porosity section | Blind well | Planned |
| 4. ML porosity | Porosity from logs with a held-out well | Blind-well error vs. deterministic result | Planned |
| 5. Write-up | Summary figure, report, DOI | — | Planned |

## How this is being built

The code in `src/volve_rc/` is an AI-assisted first draft. I am rebuilding it one module at a time in [`modules/`](modules/) (notebooks in Korean), checking each function against the tests before it replaces the draft. No Volve results are reported yet.

## Stage 1: Petrophysics

`src/volve_rc/petrophysics.py`

- Shale volume from gamma ray: linear, Larionov (Tertiary and older rocks). The Hugin Fm. reservoir is Jurassic, so the older-rock curve is the default.
- Porosity: density, neutron-density (RMS), effective porosity.
- Water saturation: Archie, and Simandoux for shaly sands.
- Net reservoir / net pay with Vsh, porosity and Sw cut-offs, and a per-interval summary (gross, net, N/G, pay-averaged properties).

`src/volve_rc/io.py` reads LAS files and maps vendor curve names (e.g. `DEN`, `NEU`, `RDEP`) to standard names, and also reads Equinor's CPI curves for comparison.

```python
from volve_rc.io import read_las
from volve_rc.petrophysics import run_cpi, summarize_interval

df, meta = read_las("data/raw/<well>.las")
cpi = run_cpi(df, gr_clean=20, gr_shale=120, rw=0.07)
print(summarize_interval(cpi.DEPTH, cpi.VSH, cpi.PHIE, cpi.SW, top=..., base=...))
```

Parameters above are placeholders; the values used for each well are chosen from the logs and documented in the notebooks.

## Getting the data

The data are **not** included in this repository.

Equinor distributes the Volve data set through the Databricks Marketplace (listing by Equinor). Create a Databricks workspace, request the Volve listing, and download the well-log LAS files into `data/raw/`.

> Volve data: © Equinor and the former Volve licence partners (ExxonMobil E&P Norway AS, Bayerngas Norge AS), used under the **Equinor Open Data Licence**. The data are provided "as is" and may contain errors. This repository does not redistribute the data.

## Run the tests

```bash
pip install -e ".[dev]"
pytest -q
```

## Licence

Code: MIT. Data: Equinor Open Data Licence (see above).
