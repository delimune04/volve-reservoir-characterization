import numpy as np
import pandas as pd
import pytest

from volve_rc import petrophysics as pp
from volve_rc.io import map_curves, read_las


def test_igr_and_vshale_bounds():
    gr = np.array([10, 30, 75, 120, 200])
    igr = pp.gamma_ray_index(gr, 30, 120)
    assert igr.tolist() == pytest.approx([0, 0, 0.5, 1, 1])
    for method in ["linear", "larionov_tertiary", "larionov_older"]:
        v = pp.vshale(gr, 30, 120, method)
        assert v.min() >= 0 and v.max() <= 1
    # Larionov curves sit below linear in the middle of the range
    assert pp.vshale([75], 30, 120, "larionov_older")[0] < 0.5
    with pytest.raises(ValueError):
        pp.gamma_ray_index(gr, 120, 30)


def test_density_porosity_known_value():
    # 2.65 matrix, 1.0 fluid, RHOB 2.32 -> 0.2
    assert pp.density_porosity([2.32])[0] == pytest.approx(0.2)


def test_archie_inverts_resistivity_model():
    phi, sw, rw = 0.25, 0.3, 0.05
    rt = rw / (phi**2 * sw**2)  # Archie with a=1, m=n=2
    assert pp.sw_archie([rt], [phi], rw)[0] == pytest.approx(sw)


def test_simandoux_reduces_to_archie_without_shale():
    rt, phi, rw = np.array([20.0]), np.array([0.22]), 0.06
    a = pp.sw_archie(rt, phi, rw)
    s = pp.sw_simandoux(rt, phi, np.array([0.0]), rw, rsh=2.0)
    assert s[0] == pytest.approx(a[0])
    # shale conductivity makes Simandoux Sw lower than Archie
    s2 = pp.sw_simandoux(rt, phi, np.array([0.3]), rw, rsh=2.0)
    assert s2[0] < a[0]


def test_summarize_interval_thickness():
    depth = np.arange(3000.0, 3010.01, 0.5)  # 10 m
    n = depth.size
    vsh = np.full(n, 0.1)
    phi = np.full(n, 0.2)
    sw = np.where(depth < 3005, 0.3, 0.9)  # top half is pay
    s = pp.summarize_interval(depth, vsh, phi, sw, 3000, 3010)
    assert s["gross"] == pytest.approx(10.5, abs=0.6)
    assert s["net_reservoir"] == pytest.approx(s["gross"])
    assert s["net_pay"] == pytest.approx(5.0, abs=0.6)
    assert s["sw_pay"] == pytest.approx(0.3)


def test_run_cpi_columns():
    df = pd.DataFrame({"GR": [40, 100], "RHOB": [2.3, 2.55],
                       "NPHI": [0.2, 0.3], "RT": [30.0, 3.0]})
    out = pp.run_cpi(df, gr_clean=30, gr_shale=120, rw=0.05)
    assert {"VSH", "PHIT", "PHIE", "SW"} <= set(out.columns)
    assert out["SW"].between(0, 1).all()


def test_alias_mapping_and_las_roundtrip(tmp_path):
    assert map_curves(["DEPTH", "GR", "DEN", "NEU", "RDEP"]) == {
        "GR": "GR", "RHOB": "DEN", "NPHI": "NEU", "RT": "RDEP"}
    import lasio
    las = lasio.LASFile()
    las.well["WELL"].value = "TEST-1"
    d = np.arange(1000.0, 1001.0, 0.5)
    las.append_curve("DEPT", d, unit="m")
    las.append_curve("GR", [50, 60], unit="gAPI")
    las.append_curve("DEN", [2.4, -999.25], unit="g/cc")
    p = tmp_path / "t.las"
    las.write(str(p))
    df, meta = read_las(p)
    assert meta["well"] == "TEST-1"
    assert list(df.columns) == ["DEPTH", "GR", "RHOB"]
    assert np.isnan(df["RHOB"].iloc[1])
