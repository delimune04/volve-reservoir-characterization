"""Load LAS files and map vendor mnemonics to standard curve names."""
from __future__ import annotations

from pathlib import Path

import lasio
import numpy as np
import pandas as pd

# First match wins. Volve logs use several vendors' mnemonics.
ALIASES: dict[str, list[str]] = {
    "GR": ["GR", "GRD", "GR_ARC", "GRC", "SGR", "HGR", "GRARC"],
    "RHOB": ["RHOB", "DEN", "RHOZ", "ZDEN", "HROM"],
    "NPHI": ["NPHI", "NEU", "TNPH", "CNC", "NPOR", "HNPO"],
    "RT": ["RT", "RD", "RDEP", "RLA5", "AT90", "ILD", "RES_DEP", "HDRS", "RACEHM"],
    "DT": ["DT", "AC", "DTC", "DTCO"],
    "DTS": ["DTS", "DTSM", "DTSH"],
    "CALI": ["CALI", "CAL", "HCAL", "C1"],
    # Equinor CPI outputs, used only for comparison
    "PHIF_CPI": ["PHIF", "PHIE_CPI"],
    "SW_CPI": ["SW", "SWE"],
    "VSH_CPI": ["VSH", "KLOGH_VSH", "VCL"],
}


def map_curves(columns, aliases=ALIASES) -> dict[str, str]:
    """Return {standard_name: source_column} for the first alias present."""
    upper = {c.upper(): c for c in columns}
    found = {}
    for std, cands in aliases.items():
        for c in cands:
            if c.upper() in upper:
                found[std] = upper[c.upper()]
                break
    return found


def read_las(path: str | Path, aliases=ALIASES) -> tuple[pd.DataFrame, dict]:
    """Read a LAS file into a DataFrame indexed by depth (column DEPTH).

    Returns (df with standard names, metadata dict incl. the mapping used).
    """
    las = lasio.read(str(path))
    raw = las.df().reset_index()
    depth_col = raw.columns[0]
    mapping = map_curves(raw.columns[1:], aliases)
    df = pd.DataFrame({"DEPTH": raw[depth_col].to_numpy(dtype=float)})
    for std, src in mapping.items():
        df[std] = raw[src].to_numpy(dtype=float)
    df = df.replace([-999.25, -9999.0], np.nan)
    meta = {
        "well": str(las.well["WELL"].value) if "WELL" in las.well else Path(path).stem,
        "depth_unit": las.index_unit,
        "mapping": mapping,
        "source": Path(path).name,
    }
    return df, meta
