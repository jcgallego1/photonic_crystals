#!/usr/bin/env python3
"""Replicate Yang et al. Supplementary Fig. 1: projected bands, five-period R(kx, f), overlay.

Layout follows the paper: X-Gamma-X horizontal axis; left half = Yang "Odd" sector (MPB EVEN-Y,
Ey odd) and TM incidence, right half = Yang "Even" sector (MPB ODD-Y, Ey even) and TE incidence.
Black lines: f = 1 - |kx|, onset of the first diffraction order in air.
Also writes a summary of mean R inside/outside the projected gaps (JSON next to the figure).

Data come from the simulation workspace (--sim-root, SIM_ROOT, or ../ElectroII_PhotonicCrystals);
relative --bands-run / --reflectance paths are resolved against it. Output: figuras/fig_s1_replica.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ODD_COLOR, EVEN_COLOR = "#ddaddd", "#545583"  # colours measured from the published raster
LABELS = {
    "es": {"inf": "Periodos infinitos", "five": "Cinco periodos", "over": "Superpuesto",
           "y": r"Frecuencia ($c/a$)", "x": r"Vector de onda $k_x$", "odd": "Impar", "even": "Par",
           "R": "Reflectancia"},
    "en": {"inf": "Infinite Periods", "five": "Five Periods", "over": "Overlaid",
           "y": r"Frequency ($c/a$)", "x": r"Wavevector $k_x$", "odd": "Odd", "even": "Even",
           "R": "Reflectance"},
}


def load_bands(run: Path, sector: str):
    path = [p for p in run.glob(f"*_{sector}.npz") if "quarter" not in p.name][0]
    with np.load(path) as z:
        kx, f = z["kx_grid"], np.sort(z["frequencies_kz_kx_band"], axis=2)[:, :, :-1]  # drop top band
    keep = kx >= -1e-12
    return kx[keep], f[:, keep, :]


def gap_mask(kx_b, f_b, kx_s, freqs):
    """True where no mode of the sector exists at that (kx, f), using nearest band kx column."""
    mask = np.ones((len(kx_s), len(freqs)), bool)
    for i, k in enumerate(kx_s):
        j = int(np.argmin(np.abs(kx_b - k)))
        col = f_b[:, j, :]
        lo, hi = col.min(axis=0), col.max(axis=0)
        for a, b in zip(lo, hi):
            mask[i, (freqs >= a) & (freqs <= b)] = False
    return mask


def main() -> None:
    repo = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sim-root", type=Path,
                   default=Path(os.environ.get("SIM_ROOT", repo.parent / "ElectroII_PhotonicCrystals")))
    p.add_argument("--bands-run", type=Path, default=Path("runs/bands/kparallel_benchmark_2026-12-05/B_G0_sym_w8"),
                   help="Dense MPB ky=0 run (NPZ per sector).")
    p.add_argument("--reflectance", type=Path,
                   default=Path("runs/scattering/fig_s1_G0_N5_r024/G0_N5_r024_kx041_reflectance.npz"),
                   help="NPZ from run_meep_reflectance.py.")
    p.add_argument("--output", type=Path, default=repo / "figuras" / "fig_s1_replica", help="Output stem.")
    p.add_argument("--lang", choices=["es", "en"], default="es")
    p.add_argument("--fmin", type=float, default=0.62)
    p.add_argument("--fmax", type=float, default=0.83)
    a = p.parse_args()
    a.bands_run = a.bands_run if a.bands_run.is_absolute() else a.sim_root / a.bands_run
    a.reflectance = a.reflectance if a.reflectance.is_absolute() else a.sim_root / a.reflectance
    for path in (a.bands_run, a.reflectance):
        if not path.exists():
            raise SystemExit(f"No se encuentra {path}; indique --sim-root o SIM_ROOT.")
    L = LABELS[a.lang]

    kx_b, f_odd_y = load_bands(a.bands_run, "odd")    # MPB ODD-Y  = Ey even = Yang "Even"
    _, f_even_y = load_bands(a.bands_run, "even")      # MPB EVEN-Y = Ey odd  = Yang "Odd"
    z = np.load(a.reflectance)
    freqs, kx_s = z["freqs"], z["kx"]
    R_te, R_tm = np.clip(z["R_TE"], 0, 1), np.clip(z["R_TM"], 0, 1)

    plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 9})
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.9), sharey=True)
    extent_r = lambda: dict(origin="lower", aspect="auto", cmap="RdYlBu_r", vmin=0, vmax=1,
                            interpolation="nearest")

    def kx_edges(k):
        mid = 0.5 * (k[1:] + k[:-1]) if len(k) > 1 else np.array([])
        return np.concatenate([[k[0] - (mid[0] - k[0] if len(mid) else 0.01)], mid,
                               [k[-1] + (k[-1] - mid[-1] if len(mid) else 0.01)]])

    def draw_bands(ax, alpha=1.0, color_odd=ODD_COLOR, color_even=EVEN_COLOR, s=2.2):
        kz_n = f_even_y.shape[0]
        kk = np.repeat(kx_b[None, :], kz_n, axis=0)
        for b in range(f_even_y.shape[2]):
            ax.scatter(-kk.ravel(), f_even_y[:, :, b].ravel(), s=s, c=color_odd, lw=0, alpha=alpha,
                       rasterized=True)
            ax.scatter(kk.ravel(), f_odd_y[:, :, b].ravel(), s=s, c=color_even, lw=0, alpha=alpha,
                       rasterized=True)

    def draw_reflectance(ax):
        e = kx_edges(kx_s)
        fe = np.concatenate([[freqs[0]], 0.5 * (freqs[1:] + freqs[:-1]), [freqs[-1]]])
        ax.pcolormesh(-e, fe, R_tm.T, cmap="RdYlBu_r", vmin=0, vmax=1, shading="flat", rasterized=True)
        return ax.pcolormesh(e, fe, R_te.T, cmap="RdYlBu_r", vmin=0, vmax=1, shading="flat",
                             rasterized=True)

    ax = axes[0]
    draw_bands(ax)
    box = dict(fc="white", ec="none", alpha=0.85, pad=1.0)
    ax.text(-0.48, a.fmax - 0.012, L["odd"], color="k", fontsize=8, bbox=box)
    ax.text(0.48, a.fmax - 0.012, L["even"], color="k", fontsize=8, ha="right", bbox=box)
    ax.set_title(L["inf"])
    im = draw_reflectance(axes[1])
    axes[1].text(-0.48, a.fmax - 0.012, "TM", color="k", fontsize=8, bbox=box)
    axes[1].text(0.48, a.fmax - 0.012, "TE", color="k", fontsize=8, ha="right", bbox=box)
    axes[1].set_title(L["five"])
    draw_reflectance(axes[2])
    draw_bands(axes[2], alpha=0.35, color_odd="white", color_even="white", s=1.0)
    axes[2].set_title(L["over"])
    kline = np.linspace(0, 0.5, 50)
    for ax in axes:
        ax.plot(-kline, 1 - kline, color="k", lw=0.7)
        ax.plot(kline, 1 - kline, color="k", lw=0.7)
        ax.axvline(0, color="white", lw=1.0)
        ax.set_xlim(-0.5, 0.5)
        ax.set_ylim(a.fmin, a.fmax)
        ax.set_xticks([-0.5, 0, 0.5], [r"$X$", r"$\Gamma$", r"$X$"])
    axes[0].set_ylabel(L["y"])
    axes[1].set_xlabel(L["x"])
    fig.tight_layout(w_pad=0.4, rect=(0, 0, 0.93, 1))
    cax = fig.add_axes([0.94, 0.25, 0.012, 0.6])
    fig.colorbar(im, cax=cax, label=L["R"])
    a.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.output.with_suffix(".pdf"), dpi=300, bbox_inches="tight")
    fig.savefig(a.output.with_suffix(".png"), dpi=200, bbox_inches="tight")

    # Quantitative link between band gaps and reflectance.
    win = (freqs >= a.fmin) & (freqs <= a.fmax)
    below_diff = freqs[None, :] < (1 - kx_s[:, None])  # only zeroth order propagates in air
    summary = {}
    for pol, R, fb in (("TE", R_te, f_odd_y), ("TM", R_tm, f_even_y)):
        gm = gap_mask(kx_b, fb, kx_s, freqs) & win[None, :]
        allowed = (~gap_mask(kx_b, fb, kx_s, freqs)) & win[None, :]
        summary[pol] = {
            "coupled_sector": "MPB ODD-Y (Ey even)" if pol == "TE" else "MPB EVEN-Y (Ey odd)",
            "mean_R_in_projected_gap": float(R[gm].mean()) if gm.any() else None,
            "mean_R_outside_gap": float(R[allowed].mean()),
            "fraction_gap_points_R_gt_0p9": float((R[gm] > 0.9).mean()) if gm.any() else None,
            "mean_R_in_gap_below_diffraction": float(R[gm & below_diff].mean()) if (gm & below_diff).any() else None,
            "gap_points": int(gm.sum()), "allowed_points": int(allowed.sum()),
        }
    a.output.with_suffix(".json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
