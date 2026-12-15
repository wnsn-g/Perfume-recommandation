# -*- coding: utf-8 -*-
"""plan.md 5번 '프로필 기반 추천' 구현.
입력: 좋아하는 향수 여러 개 + 선호 조건(계절/지속력/확산력/낮밤/성별)
처리:
  1) 선호 조건으로 후보 향수를 필터링(하드 필터)
  2) 좋아하는 향수들의 피처 벡터(원본 1,324차원, PCA 없음)를 평균 내 '프로필 벡터' 생성
  3) 후보군 안에서 프로필 벡터와 코사인 유사도로 top-N 추천
"""
import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

perfume = pd.read_csv("perfume.csv")
clusters = pd.read_csv("cluster_labels_final.csv")
cluster_summary = pd.read_csv("cluster_summary_final.csv").set_index("cluster")["top_accords"]
features = pd.read_csv("features_full_imputed.csv")

meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
feat_cols = [c for c in features.columns if c not in meta_cols]
X = features[feat_cols].values
ids = features["perfume_id"].values
id_to_pos = {pid: i for i, pid in enumerate(ids)}


def find_id(title_substr):
    hit = perfume[perfume["title"].str.contains(title_substr, case=False, na=False)]
    if hit.empty:
        raise ValueError(f"'{title_substr}' 못 찾음")
    return hit.iloc[0]["perfume_id"], hit.iloc[0]["title"], hit.iloc[0]["brand"]


def recommend_profile(liked_titles, longevity_range=None, sillage_range=None,
                       daynight=None, gender=None, season=None, top_n=10):
    liked_ids = []
    print("=== 좋아하는 향수 ===")
    for t in liked_titles:
        pid, title, brand = find_id(t)
        liked_ids.append(pid)
        print(f"  - {title} ({brand})")

    # 1) 선호 조건 하드 필터
    cand = perfume.copy()
    if longevity_range:
        lo, hi = longevity_range
        cand = cand[cand["longevity"].between(lo, hi)]
    if sillage_range:
        lo, hi = sillage_range
        cand = cand[cand["sillage"].between(lo, hi)]
    if daynight is not None:
        cand = cand[cand["daynight"] == daynight]
    if gender is not None:
        cand = cand[cand["gender"] == gender]
    if season is not None:
        cand = cand[cand["season_label"] == season]
    cand = cand[~cand["perfume_id"].isin(liked_ids)]

    print(f"\n선호 조건 필터 후 후보: {len(cand)}개")
    if cand.empty:
        print("조건에 맞는 후보가 없습니다.")
        return

    # 2) 프로필 벡터 = 좋아하는 향수들 피처 평균
    liked_pos = [id_to_pos[pid] for pid in liked_ids if pid in id_to_pos]
    profile_vec = X[liked_pos].mean(axis=0, keepdims=True)

    # 3) 후보군 안에서 코사인 유사도 랭킹
    cand_pos = [id_to_pos[pid] for pid in cand["perfume_id"] if pid in id_to_pos]
    sims = cosine_similarity(profile_vec, X[cand_pos])[0]
    order = np.argsort(sims)[::-1][:top_n]

    print(f"\ntop-{top_n} 추천:")
    for rank, o in enumerate(order, 1):
        pid = cand["perfume_id"].iloc[o]
        row = cand.iloc[o]
        c = clusters.loc[clusters["perfume_id"] == pid, "cluster"]
        c_label = cluster_summary.loc[c.values[0]] if len(c) else "?"
        print(f"  {rank:2d}. {row['title']} ({row['brand']})  "
              f"sim={sims[o]:.3f}  longevity={row['longevity']} sillage={row['sillage']}  [{c_label}]")


if __name__ == "__main__":
    recommend_profile(
        liked_titles=["No 5 Eau de Parfum Chanel", "Tam Dao"],
        longevity_range=(4, 5),
        season="winter",
        top_n=10,
    )
