# -*- coding: utf-8 -*-
"""season.csv/onlyseason.csv를 perfume.csv, perfume_enriched.csv에 병합.
둘 다 perfume_id 100% 매칭이라 결측 발생 없음."""
import pandas as pd

perfume = pd.read_csv("perfume.csv")
onlyseason = pd.read_csv("onlyseason.csv").rename(columns={"season": "season_label"})
season = pd.read_csv("season.csv")

before_cols = perfume.shape[1]
perfume = perfume.merge(onlyseason, on="perfume_id", how="left")
perfume = perfume.merge(season, on="perfume_id", how="left")

print(f"perfume.csv: {before_cols} -> {perfume.shape[1]}컬럼, {perfume.shape[0]}행")
print("season_label 결측:", perfume["season_label"].isna().sum())
print("winter 결측:", perfume["winter"].isna().sum())

perfume.to_csv("perfume.csv", index=False)
print("updated: perfume.csv")

enriched = pd.read_csv("perfume_enriched.csv")
enriched = enriched.merge(onlyseason, on="perfume_id", how="left")
enriched = enriched.merge(season, on="perfume_id", how="left")
enriched.to_csv("perfume_enriched.csv", index=False)
print(f"updated: perfume_enriched.csv ({enriched.shape[0]}행, {enriched.shape[1]}컬럼)")
