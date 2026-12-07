#!/usr/bin/env bash
# Compile the report (inside WSL):  bash build.sh [--figuras]
#   --figuras  regenerate figuras/*.pdf from the simulation workspace first. It needs the
#              photonic-crystals env (PY) and the data in SIM_ROOT (default:
#              ../ElectroII_PhotonicCrystals). Without it, the versioned figures are used.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TECTONIC="${TECTONIC:-$HOME/envs/photonic-latex/bin/tectonic}"
PY="${PY:-/opt/miniforge3/envs/photonic-crystals/bin/python}"
export SIM_ROOT="${SIM_ROOT:-$HERE/../ElectroII_PhotonicCrystals}"
cd "$HERE"
if [ "${1:-}" = "--figuras" ]; then
    "$PY" scripts/generar_figuras.py
    "$PY" scripts/plot_fig_s1.py > /dev/null
    "$PY" scripts/plot_formas.py > /dev/null
fi
"$TECTONIC" --keep-logs main.tex
echo "PDF: $HERE/main.pdf"
