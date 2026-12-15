# -*- coding: utf-8 -*-
"""최종 파이프라인 데모.
- 카테고리(취향 큰 그림): accord 80차원 K-Means 군집(cluster_labels_final.csv)
- 추천(진짜 유사도): PCA 없이 원본 1,324차원 원핫/멀티핫(features_full_imputed.csv)에서 코사인 유사도
"""
import sys

import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

perfume = pd.read_csv("perfume.csv")[["perfume_id", "title", "brand", "accords"]]
clusters = pd.read_csv("cluster_labels_final.csv")
cluster_summary = pd.read_csv("cluster_summary_final.csv").set_index("cluster")["top_accords"]
features = pd.read_csv("features_full_imputed.csv")

meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
feat_cols = [c for c in features.columns if c not in meta_cols]
X = features[feat_cols].values
ids = features["perfume_id"].values


def recommend(title_substr, top_n=10):
    hit = perfume[perfume["title"].str.contains(title_substr, case=False, na=False)]
    if hit.empty:
        print(f"'{title_substr}' 못 찾음")
        return
    row = hit.iloc[0]
    pid = row["perfume_id"]
    pos = int((ids == pid).argmax())
    c = clusters.loc[clusters["perfume_id"] == pid, "cluster"]
    cluster_label = cluster_summary.loc[c.values[0]] if len(c) else "?"

    print(f"\n=== 입력: {row['title']} ({row['brand']}) ===")
    print(f"소속 카테고리(cluster {c.values[0] if len(c) else '?'}): {cluster_label}")
    print(f"accords: {row['accords']}")

    sims = cosine_similarity(X[pos:pos + 1], X)[0]
    order = sims.argsort()[::-1]
    order = order[order != pos][:top_n]

    print(f"\ntop-{top_n} 추천:")
    for rank, i in enumerate(order, 1):
        rid = ids[i]
        prow = perfume[perfume["perfume_id"] == rid].iloc[0]
        rc = clusters.loc[clusters["perfume_id"] == rid, "cluster"]
        rc_label = cluster_summary.loc[rc.values[0]] if len(rc) else "?"
        print(f"  {rank:2d}. {prow['title']} ({prow['brand']})  sim={sims[i]:.3f}  [{rc_label}]")


if __name__ == "__main__":
    query = sys.argv[1] if len(sys.argv) > 1 else "Tam Dao"
    recommend(query)
