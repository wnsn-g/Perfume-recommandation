# -*- coding: utf-8 -*-
"""Fill missing top/middle/base notes using real note data from the already-matched
Parfumo rows (perfume_enriched.csv's matched_parfumo_name), and drop price_usd."""
import pandas as pd
import numpy as np

perfume = pd.read_csv("perfume.csv")
enriched = pd.read_csv("perfume_enriched.csv")
pf = pd.read_csv("parfumo_data_clean.csv")


def norm_notes(s):
    if pd.isna(s) or not str(s).strip():
        return None
    toks = [t.strip().lower() for t in str(s).split(",") if t.strip()]
    return ",".join(toks) if toks else None


pf["Top_Notes_n"] = pf["Top_Notes"].map(norm_notes)
pf["Middle_Notes_n"] = pf["Middle_Notes"].map(norm_notes)
pf["Base_Notes_n"] = pf["Base_Notes"].map(norm_notes)
# matched_parfumo_name is Parfumo's raw "Name" field verbatim; dedupe (keep first) for lookup safety
pf_lookup = pf.drop_duplicates(subset="Name", keep="first").set_index("Name")

key_map = enriched.set_index("perfume_id")["matched_parfumo_name"]

before = {
    "top": perfume["top"].isna().sum(),
    "middle": perfume["middle"].isna().sum(),
    "base": perfume["base"].isna().sum(),
}

filled = {"top": 0, "middle": 0, "base": 0}
for idx, row in perfume.iterrows():
    pid = row["perfume_id"]
    mkey = key_map.get(pid)
    if pd.isna(mkey) or mkey not in pf_lookup.index:
        continue
    pf_row = pf_lookup.loc[mkey]
    for col, pf_col in (("top", "Top_Notes_n"), ("middle", "Middle_Notes_n"), ("base", "Base_Notes_n")):
        if pd.isna(row[col]) and pd.notna(pf_row[pf_col]):
            perfume.at[idx, col] = pf_row[pf_col]
            filled[col] += 1

after = {
    "top": perfume["top"].isna().sum(),
    "middle": perfume["middle"].isna().sum(),
    "base": perfume["base"].isna().sum(),
}

perfume["has_top"] = perfume["top"].notna().astype(int)
perfume["has_middle"] = perfume["middle"].notna().astype(int)
perfume["has_base"] = perfume["base"].notna().astype(int)
perfume["note_completeness"] = perfume["has_top"] + perfume["has_middle"] + perfume["has_base"]

# drop price entirely per request
perfume = perfume.drop(columns=[c for c in perfume.columns if c.startswith("price_usd")])

n = len(perfume)
print("=== Parfumo 실측 노트로 결측치 회수 ===")
for col in ("top", "middle", "base"):
    print(f"{col}: {before[col]}건 결측 -> {filled[col]}건 회수 -> {after[col]}건 결측 남음 "
          f"({before[col]/n:.1%} -> {after[col]/n:.1%})")

print()
print("note_completeness 분포 (0~3, 몇 개 노트 위치가 채워져 있는지):")
print(perfume["note_completeness"].value_counts().sort_index())

perfume.to_csv("perfume.csv", index=False)
print("\nupdated: perfume.csv (top/middle/base 회수 반영, price_usd 제거)")

# propagate into perfume_enriched.csv: replace stale note/price columns with the corrected ones
enriched = enriched.drop(columns=[c for c in enriched.columns if c.startswith("price_usd")]
                          + ["top", "middle", "base", "has_top", "has_middle", "has_base", "note_completeness"])
enriched = enriched.merge(
    perfume[["perfume_id", "top", "middle", "base", "has_top", "has_middle", "has_base", "note_completeness"]],
    on="perfume_id", how="left",
)
enriched.to_csv("perfume_enriched.csv", index=False)
print("updated: perfume_enriched.csv (동일 반영, price_usd_x/y 잔재 정리)")
