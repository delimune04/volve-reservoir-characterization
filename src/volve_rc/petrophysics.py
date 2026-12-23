"""Deterministic petrophysics: shale volume, porosity, water saturation, net pay.

All functions take numpy arrays (or pandas Series) and return arrays of the
same shape. NaNs propagate; results are clipped to physical ranges.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


def _arr(x):
    return np.asarray(x, dtype=float)


# ---------------------------------------------------------------- shale volume
def gamma_ray_index(gr, gr_clean, gr_shale):
    """IGR = (GR - GR_clean) / (GR_shale - GR_clean), clipped to 0..1."""
    gr = _arr(gr)
    if gr_shale <= gr_clean:
        raise ValueError("gr_shale must be greater than gr_clean")
    return np.clip((gr - gr_clean) / (gr_shale - gr_clean), 0.0, 1.0)


def vshale(gr, gr_clean, gr_shale, method: str = "linear"):
    """Shale volume from gamma ray.

    method: 'linear' (Vsh = IGR), 'larionov_tertiary' (0.083*(2^(3.7*IGR)-1)),
    'larionov_older' (0.33*(2^(2*IGR)-1)).
    Volve's Hugin Fm. is Jurassic, so 'larionov_older' is the usual choice.
    """
    igr = gamma_ray_index(gr, gr_clean, gr_shale)
    if method == "linear":
        v = igr
    elif method == "larionov_tertiary":
        v = 0.083 * (2.0 ** (3.7 * igr) - 1.0)
    elif method == "larionov_older":
        v = 0.33 * (2.0 ** (2.0 * igr) - 1.0)
    else:
        raise ValueError(f"unknown method: {method}")
    return np.clip(v, 0.0, 1.0)


# ------------------------------------------------------------------- porosity
def density_porosity(rhob, rho_matrix: float = 2.65, rho_fluid: float = 1.0):
    """PHID = (rho_ma - RHOB) / (rho_ma - rho_fl), clipped to 0..0.5."""
    rhob = _arr(rhob)
    return np.clip((rho_matrix - rhob) / (rho_matrix - rho_fluid), 0.0, 0.5)


def neutron_density_porosity(phin, phid):
    """Root-mean-square combination, robust to gas cross-over."""
    phin, phid = _arr(phin), _arr(phid)
    return np.clip(np.sqrt((phin**2 + phid**2) / 2.0), 0.0, 0.5)


def effective_porosity(phit, vsh, phi_shale: float = 0.0):
    """PHIE = PHIT - Vsh * PHI_shale, clipped to 0..PHIT."""
    phit, vsh = _arr(phit), _arr(vsh)
    return np.clip(phit - vsh * phi_shale, 0.0, phit)


# --------------------------------------------------------- water saturation
def sw_archie(rt, phi, rw, a: float = 1.0, m: float = 2.0, n: float = 2.0):
    """Archie: Sw = ((a*Rw) / (phi^m * Rt))^(1/n), clipped to 0..1."""
    rt, phi = _arr(rt), _arr(phi)
    with np.errstate(divide="ignore", invalid="ignore"):
        sw = ((a * rw) / (phi**m * rt)) ** (1.0 / n)
    sw = np.where(phi <= 0, 1.0, sw)
    return np.clip(sw, 0.0, 1.0)


def sw_simandoux(rt, phi, vsh, rw, rsh, a: float = 1.0, m: float = 2.0):
    """Simandoux (n = 2) closed form for shaly sands, clipped to 0..1.

    Sw = (a*Rw / (2*phi^m)) * ( sqrt((Vsh/Rsh)^2 + 4*phi^m/(a*Rw*Rt)) - Vsh/Rsh )
    """
    rt, phi, vsh = _arr(rt), _arr(phi), _arr(vsh)
    phim = phi**m
    c = vsh / rsh
    with np.errstate(divide="ignore", invalid="ignore"):
        sw = (a * rw / (2.0 * phim)) * (np.sqrt(c**2 + 4.0 * phim / (a * rw * rt)) - c)
    sw = np.where(phi <= 0, 1.0, sw)
    return np.clip(sw, 0.0, 1.0)


# ------------------------------------------------------------------- net pay
@dataclass(frozen=True)
class Cutoffs:
    vsh_max: float = 0.40
    phi_min: float = 0.10
    sw_max: float = 0.60


def flags(vsh, phi, sw, cut: Cutoffs = Cutoffs()):
    """Return boolean arrays (net_reservoir, net_pay)."""
    vsh, phi, sw = _arr(vsh), _arr(phi), _arr(sw)
    res = (vsh <= cut.vsh_max) & (phi >= cut.phi_min)
    pay = res & (sw <= cut.sw_max)
    return res, pay


def summarize_interval(depth, vsh, phi, sw, top: float, base: float,
                       cut: Cutoffs = Cutoffs()) -> dict:
    """Gross, net reservoir, net pay thickness and pay-averaged properties.

    Thickness uses each sample's own step, so irregular sampling is handled.
    """
    depth = _arr(depth)
    m = (depth >= top) & (depth <= base)
    d = depth[m]
    if d.size < 2:
        raise ValueError("interval has fewer than 2 samples")
    step = np.gradient(d)
    res, pay = flags(_arr(vsh)[m], _arr(phi)[m], _arr(sw)[m], cut)
    w = step * pay
    out = {
        "top": top,
        "base": base,
        "gross": float(step.sum()),
        "net_reservoir": float((step * res).sum()),
        "net_pay": float(w.sum()),
    }
    out["ntg"] = out["net_reservoir"] / out["gross"]
    if w.sum() > 0:
        out["phi_pay"] = float(np.average(_arr(phi)[m], weights=w))
        out["sw_pay"] = float(np.average(_arr(sw)[m], weights=w))
        out["vsh_pay"] = float(np.average(_arr(vsh)[m], weights=w))
    else:
        out["phi_pay"] = out["sw_pay"] = out["vsh_pay"] = float("nan")
    return out


def run_cpi(df: pd.DataFrame, *, gr_clean, gr_shale, rw, rsh=None,
            rho_matrix=2.65, rho_fluid=1.0, vsh_method="larionov_older",
            a=1.0, m=2.0, n=2.0) -> pd.DataFrame:
    """Compute a CPI table from standard curves GR, RHOB, NPHI, RT."""
    out = df.copy()
    out["VSH"] = vshale(df["GR"], gr_clean, gr_shale, vsh_method)
    out["PHID"] = density_porosity(df["RHOB"], rho_matrix, rho_fluid)
    if "NPHI" in df:
        out["PHIT"] = neutron_density_porosity(df["NPHI"], out["PHID"])
    else:
        out["PHIT"] = out["PHID"]
    out["PHIE"] = effective_porosity(out["PHIT"], out["VSH"])
    if rsh is None:
        out["SW"] = sw_archie(df["RT"], out["PHIE"], rw, a, m, n)
    else:
        out["SW"] = sw_simandoux(df["RT"], out["PHIE"], out["VSH"], rw, rsh, a, m)
    return out
