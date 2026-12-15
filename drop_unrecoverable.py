# -*- coding: utf-8 -*-
"""KNN 결측 보정 후에도 이웃을 못 찾아 middle/base가 끝까지 결측인 41개 행을
전체 파이프라인 파일에서 일괄 제거한다."""
import pandas as pd

perfume = pd.read_csv("perfume.csv")
features_imputed = pd.read_csv("features_full_imputed.csv")

order = features_imputed["perfume_id"].values
p_aligned = perfume.set_index("perfume_id").loc[order].reset_index()

still_missing_mid = (p_aligned["has_middle"] == 0) & (features_imputed["is_estimated_middle"] == 0)
still_missing_base = (p_aligned["has_base"] == 0) & (features_imputed["is_estimated_base"] == 0)
bad_ids = set(p_aligned.loc[still_missing_mid | still_missing_base, "perfume_id"])
print(f"삭제 대상: {len(bad_ids)}건")

files = ["perfume.csv", "perfume_enriched.csv", "alist3.csv",
         "features_full.csv", "features_full_imputed.csv", "ingredients_by_position.csv"]

for fn in files:
    df = pd.read_csv(fn)
    before = len(df)
    df = df[~df["perfume_id"].isin(bad_ids)]
    after = len(df)
    df.to_csv(fn, index=False)
    print(f"{fn}: {before} -> {after} ({before - after}건 제거)")
