# -*- coding: utf-8 -*-
"""Rebuild position-aware ingredient multi-hot encoding (top__/middle__/base__) from
perfume.csv's top/middle/base text columns, and rebuild features_full.csv
(80 accords + position-aware ingredients). Re-run after any change to top/middle/base."""
from collections import Counter

import pandas as pd
from sklearn.preprocessing import MultiLabelBinarizer

MIN_FREQ = 10

perfume = pd.read_csv("perfume.csv")


def build_position_matrix(col, prefix, min_freq=MIN_FREQ):
    series = perfume[col].fillna("")
    token_lists = series.apply(lambda s: [t.strip() for t in s.split(",") if t.strip()])
    counts = Counter(t for toks in token_lists for t in toks)
    keep = sorted(t for t, c in counts.items() if c >= min_freq)
    mlb = MultiLabelBinarizer(classes=keep)
    mat = mlb.fit_transform(token_lists)
    cols = [f"{prefix}__{t}" for t in keep]
    df = pd.DataFrame(mat, columns=cols, index=perfume.index)
    return df, len(counts), len(keep)


top_df, top_uniq, top_kept = build_position_matrix("top", "top")
mid_df, mid_uniq, mid_kept = build_position_matrix("middle", "middle")
base_df, base_uniq, base_kept = build_position_matrix("base", "base")

print("=== 원료 멀티-핫 인코딩 (위치별, MIN_FREQ=10) ===")
print(f"top   : 원료 {top_uniq}종 중 {top_kept}개 채택")
print(f"middle: 원료 {mid_uniq}종 중 {mid_kept}개 채택")
print(f"base  : 원료 {base_uniq}종 중 {base_kept}개 채택")
print(f"합계  : {top_kept + mid_kept + base_kept}차원")

ingredients_by_position = pd.concat([perfume[["perfume_id"]], top_df, mid_df, base_df], axis=1)
ingredients_by_position.to_csv("ingredients_by_position.csv", index=False)
print(f"\nupdated: ingredients_by_position.csv {ingredients_by_position.shape}")

alist3 = pd.read_csv("alist3.csv")
features_full = alist3.merge(ingredients_by_position, on="perfume_id", how="inner")
features_full.to_csv("features_full.csv", index=False)
print(f"updated: features_full.csv {features_full.shape}  "
      f"(= accord {alist3.shape[1]-1}차원 + 원료 {top_kept+mid_kept+base_kept}차원)")
