#!/usr/bin/env python3
"""Generate the report figures (PDF) from the MPB runs stored in the simulation workspace.

The data (runs/bands/, configs/) live in the simulation repository, located with --sim-root,
the SIM_ROOT environment variable, or by default ../ElectroII_PhotonicCrystals next to this
repository. Figures are written to figuras/. Inside WSL:
    /opt/miniforge3/envs/photonic-crystals/bin/python scripts/generar_figuras.py [--sim-root DIR]
"""

from __future__ import annotations

import argparse
import csv
import glob
import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import yaml
from matplotlib.patches import Polygon, Ellipse, Rectangle

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "figuras"


def set_sim_root(path: str | os.PathLike) -> None:
    """Point the data paths at the simulation workspace."""
    global ROOT, RUNS, BENCH
    ROOT = Path(path).resolve()
    RUNS = ROOT / "runs" / "bands"
    BENCH = RUNS / "kparallel_benchmark_2026-12-05"


set_sim_root(os.environ.get("SIM_ROOT", REPO.parent / "ElectroII_PhotonicCrystals"))

# Palette (validated reference instance): slot 1 blue, slot 2 orange; neutrals for gaps/text.
BLUE, ORANGE = "#257de0", "#f47230"
GAP = "#9c9c9c"
TEXT2 = "#666666"
LOW_FILL, HIGH_FILL = "#bcd6f5", "#257de0"

plt.rcParams.update({
    "font.family": "serif",
    "mathtext.fontset": "cm",
    "font.size": 9,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "legend.fontsize": 7.5,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.color": "#e6e6e6",
    "grid.linewidth": 0.6,
    "savefig.bbox": "tight",
})

SECTOR_LABEL = {
    "even": r"$E_y$ impar (MPB EVEN-Y)",
    "odd": r"$E_y$ par (MPB ODD-Y)",
}
SECTOR_COLOR = {"even": BLUE, "odd": ORANGE}


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", name)


# --------------------------------------------------------------------------- geometry
def fig_geometria() -> None:
    cfg = yaml.safe_load((ROOT / "configs/benchmarks/geometries_yang_fig1_ideal.yaml").read_text())
    geos = cfg["geometries"]
    fig, axes = plt.subplots(1, 4, figsize=(7.0, 2.0), gridspec_kw={"width_ratios": [1, 1, 1, 1]})
    titles = {"G0": "G0: triángulo", "G1": "G1: trapecio", "G2": "G2: elipse"}
    for ax, name in zip(axes[:3], ("G0", "G1", "G2")):
        g = geos[name]
        ax.add_patch(Rectangle((-0.5, -0.5), 1, 1, fill=False, lw=0.8, ec=TEXT2))
        if g["shape"] == "ellipse":
            ax.add_patch(Ellipse((0, 0), g["major_diameter_over_a"], g["minor_diameter_over_a"],
                                 fc=HIGH_FILL, ec="none", alpha=0.85))
        else:
            ax.add_patch(Polygon(g["vertices_xy_over_a"], closed=True, fc=HIGH_FILL, ec="none", alpha=0.85))
        ax.axhline(0, color="#191919", lw=0.8, ls=(0, (4, 3)))
        ax.text(-0.47, 0.03, r"$M_y$", ha="left", va="bottom", fontsize=8)
        ax.set_title(titles[name])
        ax.set_xlim(-0.55, 0.55); ax.set_ylim(-0.55, 0.55)
        ax.set_aspect("equal"); ax.grid(False)
        ax.set_xticks([-0.5, 0, 0.5]); ax.set_yticks([-0.5, 0, 0.5])
        ax.set_xlabel(r"$x/a$")
    axes[0].set_ylabel(r"$y/a$")

    ax = axes[3]
    seq = cfg["stack"]["sequence_bottom_to_top"]
    width = 0.75  # x-extent of G0 at y=0
    z = -0.5
    for layer in seq:
        fill = LOW_FILL if layer["material_role"] == "low_index" else HIGH_FILL
        ax.add_patch(Rectangle((-width / 2, z), width, layer["thickness_over_a"], fc=fill, ec="none"))
        label = r"$n_\mathrm{bajo}=1.5$" if layer["material_role"] == "low_index" else r"$n_\mathrm{alto}=3.5$"
        ax.text(0, z + layer["thickness_over_a"] / 2, label, ha="center", va="center", fontsize=7,
                color="#191919" if layer["material_role"] == "low_index" else "white")
        z += layer["thickness_over_a"]
    ax.add_patch(Rectangle((-0.5, -0.5), 1, 1, fill=False, lw=0.8, ec=TEXT2))
    ax.set_title(r"Corte $y=0$ (apilamiento)")
    ax.set_xlim(-0.55, 0.55); ax.set_ylim(-0.55, 0.55)
    ax.set_aspect("equal"); ax.grid(False)
    ax.set_xticks([-0.5, 0, 0.5]); ax.set_yticks([-0.5, 0, 0.5])
    ax.set_xlabel(r"$x/a$"); ax.set_ylabel(r"$z/a$")
    fig.tight_layout(w_pad=0.6)
    save(fig, "fig_geometria")


# --------------------------------------------------------------------------- bands
def load_projection(run: Path, sector: str):
    path = [p for p in run.glob(f"*_{sector}.npz") if "quarter" not in p.name][0]
    with np.load(path) as z:
        kx = z["kx_grid"]
        f = np.sort(z["frequencies_kz_kx_band"], axis=2)  # (kz, kx, band)
    keep = kx >= -1e-12
    return kx[keep], f[:, keep, :]


def load_gaps(run: Path) -> list[dict]:
    with (run / "projected_plane_gap_candidates.csv").open(encoding="utf-8") as s:
        return list(csv.DictReader(s))


SECTOR_TINT = {"even": "#9cc3f2", "odd": "#f8b48f"}


def draw_sector(ax, kx, f, sector, n_bands, style="solid", label=True):
    """Projected bands as opaque tints (solid) or hatch-only (hatch) so overlaps stay clean."""
    for b in range(n_bands):
        lo, hi = f[:, :, b].min(axis=0), f[:, :, b].max(axis=0)
        lab = SECTOR_LABEL[sector] if (label and b == 0) else None
        if style == "solid":
            ax.fill_between(kx, lo, hi, color=SECTOR_TINT[sector], lw=0, label=lab)
        else:
            ax.fill_between(kx, lo, hi, facecolor="none", edgecolor=SECTOR_COLOR[sector],
                            hatch="////", lw=0, label=lab)


def draw_gap(ax, lo, hi, label=None):
    ax.axhspan(lo, hi, color="#191919", alpha=0.18, lw=0, label=label)
    for edge in (lo, hi):
        ax.axhline(edge, color="#191919", lw=0.6)


def gamma_x_axis(ax):
    ax.set_xlim(0, 0.5)
    ax.set_xticks([0, 0.25, 0.5], [r"$\Gamma$", r"$0.25$", r"$X$"])
    ax.set_xlabel(r"$k_x$ ($2\pi/a$)")


def fig_bandas_g0() -> None:
    run = BENCH / "B_G0_sym_w8"
    n_bands = 11  # the 12th (highest computed) band is not reliable
    gaps = [g for g in load_gaps(run) if g["missing_sector_mpb_global"] == "odd"]
    lo_gap, hi_gap = float(gaps[0]["lower_edge_fa_over_c"]), float(gaps[0]["upper_edge_fa_over_c"])
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.8), sharey=False)
    for ax, sector in zip(axes[:2], ("even", "odd")):
        kx, f = load_projection(run, sector)
        draw_sector(ax, kx, f, sector, n_bands)
        draw_gap(ax, lo_gap, hi_gap)
        ax.grid(False)
        ax.set_ylim(0, 0.9); gamma_x_axis(ax)
        ax.set_title(SECTOR_LABEL[sector])
    axes[0].set_ylabel(r"Frecuencia $fa/c$")
    ax = axes[2]
    kx, f = load_projection(run, "odd"); draw_sector(ax, kx, f, "odd", n_bands)
    kx, f = load_projection(run, "even"); draw_sector(ax, kx, f, "even", n_bands, style="hatch")
    draw_gap(ax, lo_gap, hi_gap, label=r"sin modos $E_y$ par")
    ax.set_ylim(0.62, 0.80); gamma_x_axis(ax); ax.grid(False)
    ax.set_title("Superposición (ampliada)")
    handles, labels = ax.get_legend_handles_labels()
    fig.tight_layout(w_pad=0.8, rect=(0, 0, 1, 0.9))
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    save(fig, "fig_bandas_G0_fig1b")


def fig_bandas_variantes() -> None:
    fig, axes = plt.subplots(1, 3, figsize=(7.0, 2.7), sharey=True)
    for ax, name in zip(axes, ("G0", "G1", "G2")):
        run = BENCH / ("B_G0_sym_w8" if name == "G0" else f"B_{name}_sym_w24")
        kx, f = load_projection(run, "odd"); draw_sector(ax, kx, f, "odd", 11, label=(name == "G0"))
        kx, f = load_projection(run, "even"); draw_sector(ax, kx, f, "even", 11, style="hatch", label=(name == "G0"))
        ax.grid(False)
        for g in load_gaps(run):
            lo, hi = float(g["lower_edge_fa_over_c"]), float(g["upper_edge_fa_over_c"])
            draw_gap(ax, lo, hi)
            tag = r"sin $E_y$ par" if g["missing_sector_mpb_global"] == "odd" else r"sin $E_y$ impar"
            ax.annotate(tag, xy=(0.5, (lo + hi) / 2), xytext=(0.505, (lo + hi) / 2),
                        fontsize=6.5, va="center", ha="left", color="#191919", annotation_clip=False)
        ax.set_ylim(0.64, 0.80); gamma_x_axis(ax)
        ax.set_title(name)
    axes[0].set_ylabel(r"Frecuencia $fa/c$")
    draw_gap(axes[0], np.nan, np.nan, label="brecha de simetría")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.tight_layout(w_pad=3.6, rect=(0, 0, 1, 0.9))
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0))
    save(fig, "fig_bandas_variantes")


# --------------------------------------------------------------------------- phase 3 (project materials)
def fig_margenes_fase3() -> None:
    path = RUNS / "phase3_step6_mirror_plane_grid_r032_n33" / "mirror_plane_grid_gap_assessment.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    geos = ["G0", "G1", "G2"]
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    width = 0.36
    for i, sector in enumerate(("even", "odd")):
        vals = [float(next(r for r in rows if r["geometry"] == g and r["sector"] == sector)
                      ["maximum_sampled_gap_margin_fa_over_c"]) for g in geos]
        x = np.arange(3) + (i - 0.5) * (width + 0.02)
        ax.bar(x, vals, width, color=SECTOR_COLOR[sector], label=SECTOR_LABEL[sector])
        for xi, v in zip(x, vals):
            ax.text(xi, v - 0.0015, f"{v:.3f}", ha="center", va="top", fontsize=6.5, color="#191919")
    ax.axhline(0, color="#191919", lw=0.8)
    ax.set_xticks(range(3), geos)
    ax.set_ylabel(r"Margen máximo 4–5 ($fa/c$)")
    ax.set_ylim(-0.06, 0.004)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=2, frameon=False, fontsize=6.5)
    ax.grid(axis="x", visible=False)
    save(fig, "fig_margenes_fase3")


def fig_yang_fig2() -> None:
    base = RUNS / "phase3_yang_G0_material_sweep_summary"
    dig = list(csv.DictReader((base / "yang_fig2_even_Ey_gap_digitized.csv").open(encoding="utf-8")))
    kx = np.array([float(r["kx_reduced_gamma_to_X"]) for r in dig])
    lo = np.array([float(r["fa_over_c_lower_edge"]) for r in dig])
    hi = np.array([float(r["fa_over_c_upper_edge"]) for r in dig])
    mpb = list(csv.DictReader((base / "yang_fig2_mpb_oddMy_positive_kx_projection_r064.csv").open(encoding="utf-8")))
    mk = np.array([float(r["kx_reduced"]) for r in mpb])
    mf = np.array([float(r["fa_over_c"]) for r in mpb])
    fig, ax = plt.subplots(figsize=(3.6, 2.6))
    ax.fill_between(kx, lo - 0.003, hi + 0.003, color=GAP, alpha=0.25, lw=0)
    ax.fill_between(kx, lo, hi, color=GAP, alpha=0.5, lw=0, label="Yang Fig. 2a: sin modos $E_y$ par\n(digitalizado)")
    ax.scatter(mk, mf, s=12, color=ORANGE, zorder=3, label=r"MPB $E_y$ par, r64, $9\times9$")
    ax.scatter([0.375], [0.621304], s=70, marker="*", color="#191919", zorder=4, label=r"modo auditado $0.6213$")
    ax.set_ylim(0.54, 0.70); gamma_x_axis(ax)
    ax.set_ylabel(r"Frecuencia $fa/c$")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False, fontsize=6.5)
    save(fig, "fig_yang_fig2_discrepancia")


# --------------------------------------------------------------------------- benchmark
def fig_benchmark() -> None:
    times = {r["case"]: float(r["wall_seconds"]) for r in csv.DictReader((BENCH / "times.csv").open())}
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.0, 2.4), gridspec_kw={"width_ratios": [1.5, 1]})
    cases = [("A0_orig_default_threads", "Original, hilos por defecto"),
             ("A1_orig_1thread", "Original, 1 hilo"),
             ("A3_nosym_w24", "Paralelo 24 proc., sin simetría"),
             ("A2_sym_w1", "Simetría, 1 proceso"),
             ("A4_sym_w24", "Simetría + 24 procesos")]
    ref = times["A0_orig_default_threads"]
    y = np.arange(len(cases))[::-1]
    vals = [times[c] for c, _ in cases]
    ax1.barh(y, vals, height=0.6, color=BLUE)
    for yi, v in zip(y, vals):
        ax1.text(v + 8, yi, f"{v:.0f} s  ({ref / v:.1f}×)", va="center", fontsize=7)
    ax1.set_yticks(y, [lab for _, lab in cases])
    ax1.set_xlim(0, 980); ax1.set_xlabel("Tiempo de pared (s)")
    ax1.set_title(r"(a) G0, $17\times17$ $k$, 8 bandas", loc="left")
    ax1.grid(axis="y", visible=False)

    workers = [8, 16, 24, 32]
    wt = [times[f"B_G0_sym_w{w}"] for w in workers]
    ax2.plot(workers, wt, color=BLUE, lw=2, marker="o", ms=5)
    for w, t in zip(workers, wt):
        ax2.text(w + 1.2, t - 14, f"{t:.0f} s", ha="left", fontsize=7)
    ax2.set_xticks(workers); ax2.set_xlim(6, 36); ax2.set_xlabel("Procesos")
    ax2.set_ylabel("Tiempo de pared (s)")
    ax2.set_ylim(500, 880)
    ax2.set_title(r"(b) G0, $101\times33$ $k$, 12 bandas", loc="left")
    fig.tight_layout(w_pad=1.5)
    save(fig, "fig_benchmark")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sim-root", default=None, help="Simulation workspace (overrides SIM_ROOT).")
    args = parser.parse_args()
    if args.sim_root:
        set_sim_root(args.sim_root)
    if not RUNS.is_dir():
        raise SystemExit(f"No se encuentra {RUNS}; indique --sim-root o SIM_ROOT.")
    OUT.mkdir(exist_ok=True)
    fig_geometria()
    fig_bandas_g0()
    fig_bandas_variantes()
    fig_margenes_fase3()
    fig_yang_fig2()
    fig_benchmark()
