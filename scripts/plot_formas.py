#!/usr/bin/env python3
"""Compare the reflectance of the three cross-sections (G0 triangle, G1 trapezoid, G2 ellipse).

Two figures, both in figuras/:
  fig_formas_mapas.pdf    one row per geometry: projected bands (Odd | Even halves) and the
                          five-period R(kx, f) map (TM | TE) with the bands overlaid.
  fig_formas_periodos.pdf R(f) at kx = 0 and 0.1 for 5, 10 and 20 periods, with the frequencies
                          where the coupled sector has no modes at that kx shaded.
Plus fig_formas_resumen.json: mean R inside/outside the projected gaps per geometry.

Data come from the simulation workspace (--sim-root, SIM_ROOT or ../ElectroII_PhotonicCrystals).
Missing runs are skipped, so the script can be used while the simulations are in progress.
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

from plot_fig_s1 import EVEN_COLOR, ODD_COLOR, gap_mask, load_bands

REPO = Path(__file__).resolve().parents[1]
BANDS = {"G0": "B_G0_sym_w8", "G1": "B_G1_sym_w24", "G2": "B_G2_sym_w24"}
NAMES = {"G0": "G0 (triángulo)", "G1": "G1 (trapecio)", "G2": "G2 (elipse)"}
PERIOD_STYLE = {5: dict(color="#257de0", lw=1.0), 10: dict(color="#f47230", lw=1.0),
                20: dict(color="#222222", lw=0.8, ls="--")}


def column_gaps(kx_b, f_b, k, fmin, fmax):
    """Frequency intervals in [fmin, fmax] with no mode of the sector at the column nearest k."""
    col = f_b[:, int(np.argmin(np.abs(kx_b - k))), :]
    occupied = sorted(zip(col.min(axis=0), col.max(axis=0)))
    gaps, cursor = [], fmin
    for lo, hi in occupied:
        if lo > cursor:
            gaps.append((cursor, min(lo, fmax)))
        cursor = max(cursor, hi)
        if cursor >= fmax:
            break
    if cursor < fmax:
        gaps.append((cursor, fmax))
    return [(a, b) for a, b in gaps if b > a]


def load_map(sim: Path, geom: str):
    paths = sorted((sim / "runs/scattering" / f"fig_s1_{geom}_N5_r024").glob("*_reflectance.npz"))
    if not paths:
        return None
    z = np.load(paths[-1])
    return {k: z[k] for k in z.files}


def load_columns(sim: Path, geom: str, periods: int):
    """R/T columns at fixed kx for a run, read from its parts/ (works for partial runs)."""
    if periods == 5:
        d = sim / "runs/scattering" / f"fig_s1_{geom}_N5_r024" / "parts"
    else:
        d = sim / "runs/scattering/periods_check_r024" / f"{geom}_N{periods}" / "parts"
    out = {}
    for p in sorted(d.glob("*.npz")) if d.is_dir() else []:
        with np.load(p) as z:
            out[(str(z["pol"]), round(float(z["kx"]), 4))] = (z["freqs"], z["R"], z["T"])
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sim-root", type=Path,
                    default=Path(os.environ.get("SIM_ROOT", REPO.parent / "ElectroII_PhotonicCrystals")))
    ap.add_argument("--fmin", type=float, default=0.62)
    ap.add_argument("--fmax", type=float, default=0.83)
    a = ap.parse_args()
    sim = a.sim_root
    bench = sim / "runs/bands/kparallel_benchmark_2026-12-05"
    plt.rcParams.update({"font.family": "serif", "mathtext.fontset": "cm", "font.size": 8})

    bands = {}
    for g, run in BANDS.items():
        kx_b, f_odd = load_bands(bench / run, "odd")   # MPB ODD-Y  = Ey even, couples to TE
        _, f_even = load_bands(bench / run, "even")    # MPB EVEN-Y = Ey odd,  couples to TM
        bands[g] = (kx_b, f_odd, f_even)

    # ---- Figure 1: maps -------------------------------------------------------------
    fig, axes = plt.subplots(3, 2, figsize=(6.3, 7.6), sharex=True, sharey=True)
    summary, im = {}, None
    for row, g in enumerate(BANDS):
        kx_b, f_odd, f_even = bands[g]
        kk = np.repeat(kx_b[None, :], f_odd.shape[0], axis=0)
        ax_b, ax_r = axes[row]
        for b in range(f_odd.shape[2]):
            ax_b.scatter(-kk.ravel(), f_even[:, :, b].ravel(), s=1.2, c=ODD_COLOR, lw=0, rasterized=True)
            ax_b.scatter(kk.ravel(), f_odd[:, :, b].ravel(), s=1.2, c=EVEN_COLOR, lw=0, rasterized=True)
        m = load_map(sim, g)
        if m is None:
            ax_r.text(0, 0.5 * (a.fmin + a.fmax), "en cálculo", ha="center", va="center")
        else:
            freqs, kx_s = m["freqs"], m["kx"]
            R_te, R_tm = np.clip(m["R_TE"], 0, 1), np.clip(m["R_TM"], 0, 1)
            mid = 0.5 * (kx_s[1:] + kx_s[:-1])
            e = np.concatenate([[kx_s[0] - (mid[0] - kx_s[0])], mid, [kx_s[-1] + (kx_s[-1] - mid[-1])]])
            fe = np.concatenate([[freqs[0]], 0.5 * (freqs[1:] + freqs[:-1]), [freqs[-1]]])
            kw = dict(cmap="RdYlBu_r", vmin=0, vmax=1, shading="flat", rasterized=True)
            ax_r.pcolormesh(-e, fe, R_tm.T, **kw)
            im = ax_r.pcolormesh(e, fe, R_te.T, **kw)
            for b in range(f_odd.shape[2]):
                ax_r.scatter(-kk.ravel(), f_even[:, :, b].ravel(), s=0.5, c="white", lw=0, alpha=0.3,
                             rasterized=True)
                ax_r.scatter(kk.ravel(), f_odd[:, :, b].ravel(), s=0.5, c="white", lw=0, alpha=0.3,
                             rasterized=True)
            win = (freqs >= a.fmin) & (freqs <= a.fmax)
            summary[g] = {"kx_points": int(len(kx_s)), "nfreq": int(len(freqs))}
            for pol, R, fb in (("TE", R_te, f_odd), ("TM", R_tm, f_even)):
                gm = gap_mask(kx_b, fb, kx_s, freqs) & win[None, :]
                al = (~gap_mask(kx_b, fb, kx_s, freqs)) & win[None, :]
                summary[g][pol] = {
                    "mean_R_in_projected_gap": float(R[gm].mean()) if gm.any() else None,
                    "mean_R_outside_gap": float(R[al].mean()),
                    "fraction_gap_points_R_gt_0p9": float((R[gm] > 0.9).mean()) if gm.any() else None,
                    "gap_fraction_of_window": float(gm.sum() / win.sum() / len(kx_s)),
                    "energy_median_abs_R_plus_T_minus_1": float(np.median(np.abs(
                        m[f"R_{pol}"] + m[f"T_{pol}"] - 1)[:, win])),
                }
        kline = np.linspace(0, 0.5, 50)
        for ax in (ax_b, ax_r):
            ax.plot(-kline, 1 - kline, color="k", lw=0.6)
            ax.plot(kline, 1 - kline, color="k", lw=0.6)
            ax.axvline(0, color="white", lw=0.8)
            ax.set_xlim(-0.5, 0.5)
            ax.set_ylim(a.fmin, a.fmax)
            ax.set_xticks([-0.5, 0, 0.5], [r"$X$", r"$\Gamma$", r"$X$"])
        box = dict(fc="white", ec="none", alpha=0.85, pad=1.0)
        ax_b.text(-0.48, a.fmax - 0.013, "Impar", fontsize=7, bbox=box)
        ax_b.text(0.48, a.fmax - 0.013, "Par", fontsize=7, ha="right", bbox=box)
        ax_r.text(-0.48, a.fmax - 0.013, "TM", fontsize=7, bbox=box)
        ax_r.text(0.48, a.fmax - 0.013, "TE", fontsize=7, ha="right", bbox=box)
        ax_b.set_ylabel(f"{NAMES[g]}\nFrecuencia ($c/a$)")
    axes[0, 0].set_title("Periodos infinitos")
    axes[0, 1].set_title("Cinco periodos (superpuesto)")
    for ax in axes[-1]:
        ax.set_xlabel(r"Vector de onda $k_x$")
    fig.tight_layout(h_pad=0.6, w_pad=0.6, rect=(0, 0, 0.92, 1))
    if im is not None:
        fig.colorbar(im, cax=fig.add_axes([0.93, 0.35, 0.015, 0.3]), label="Reflectancia")
    out = REPO / "figuras"
    fig.savefig(out / "fig_formas_mapas.pdf", dpi=300, bbox_inches="tight")
    fig.savefig(out / "fig_formas_mapas.png", dpi=170, bbox_inches="tight")
    plt.close(fig)

    # ---- Figure 2: period dependence at fixed kx --------------------------------------
    cols = [("TE", 0.0), ("TM", 0.0), ("TE", 0.1), ("TM", 0.1)]
    fig, axes = plt.subplots(3, 4, figsize=(7.2, 6.4), sharex=True, sharey=True)
    flo, fhi = 0.64, 0.80
    for row, g in enumerate(BANDS):
        kx_b, f_odd, f_even = bands[g]
        runs = {n: load_columns(sim, g, n) for n in (5, 10, 20)}
        for c, (pol, k) in enumerate(cols):
            ax = axes[row, c]
            fb = f_odd if pol == "TE" else f_even
            for lo, hi in column_gaps(kx_b, fb, k, flo, fhi):
                ax.axvspan(lo, hi, color="#9c9c9c", alpha=0.35, lw=0)
            for n, data in runs.items():
                if (pol, k) in data:
                    f, R, _ = data[(pol, k)]
                    ax.plot(f, np.clip(R, 0, 1), label=f"N = {n}", **PERIOD_STYLE[n])
            ax.set_xlim(flo, fhi)
            ax.set_ylim(0, 1.02)
            if row == 0:
                ax.set_title(rf"{pol}, $k_x = {k:g}$")
            if c == 0:
                ax.set_ylabel(f"{NAMES[g]}\nReflectancia")
            if row == 2:
                ax.set_xlabel(r"Frecuencia ($c/a$)")
    handles, labels = [], []
    for ax in axes.ravel():
        for h, l in zip(*ax.get_legend_handles_labels()):
            if l not in labels:
                handles.append(h); labels.append(l)
    handles.append(plt.Rectangle((0, 0), 1, 1, color="#9c9c9c", alpha=0.35))
    labels.append("sin modos del sector acoplado (MPB, columna $k_x$)")
    fig.legend(handles, labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0))
    fig.tight_layout(rect=(0, 0, 1, 0.95), h_pad=0.5, w_pad=0.4)
    fig.savefig(out / "fig_formas_periodos.pdf", dpi=300)
    fig.savefig(out / "fig_formas_periodos.png", dpi=170)
    plt.close(fig)

    (out / "fig_formas_resumen.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
