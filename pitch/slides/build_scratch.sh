#!/bin/bash
# Build a scratch copy: bash build_scratch.sh <scratch_dir>. Figures that exist are copied into <scratch>/figs.
S="$1"; HERE="$(cd "$(dirname "$0")" && pwd)"; ROOT="$HERE/../.."
mkdir -p "$S/figs"; cp "$HERE/deck.tex" "$S/"
cp "$HERE"/*.png "$S/figs/"; cp "$ROOT"/results/figs/*.png "$ROOT"/docs/figures/*.png "$ROOT"/docs/media/*.png "$S/figs/" 2>/dev/null
sed -i 's#^.graphicspath.*#\\graphicspath{{figs/}}#' "$S/deck.tex"
cd "$S" && latexmk -pdf -interaction=nonstopmode deck.tex >build.log 2>&1; echo "latexmk exit $?"
