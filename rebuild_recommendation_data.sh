#!/usr/bin/env bash
# Rebuild large, Git-ignored recommendation artifacts from the tracked source CSVs.
set -euo pipefail

cd "$(dirname "$0")"

python3 build_ingredients_v2.py
python3 knn_impute_notes.py
python3 pca_80.py
