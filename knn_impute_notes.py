# -*- coding: utf-8 -*-
"""KNN(k=10)으로 결측 노트 위치(top/middle/base)를 추정해서 채운다.
- 이웃 탐색 기준: accord 80차원 + '채우려는 위치를 제외한' 나머지 두 노트 위치
  (예: middle을 채울 땐 accord + top + base 기준으로 이웃을 찾음 — 같은 위치 노트로 순환 참조하지 않음)
- 실제 노트가 있는 이웃 10개의 값을 유사도 가중평균해서 '추정치'로 채움 (0/1 이진값이 아닌 확률적 값)
- 원본 features_full.csv는 건드리지 않고 features_full_imputed.csv로 별도 저장
- is_estimated_top/middle/base 플래그로 실측과 추정을 구분 (섞이지 않게)
"""
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors

K = 10
QUERY_K = 60  # 실측 이웃을 K개 채울 때까지 넉넉히 탐색할 버퍼

perfume = pd.read_csv("perfume.csv")[["perfume_id", "has_top", "has_middle", "has_base"]]
alist3 = pd.read_csv("alist3.csv")
features = pd.read_csv("features_full.csv")

order = features["perfume_id"].values
perfume = perfume.set_index("perfume_id").loc[order].reset_index()
alist3 = alist3.set_index("perfume_id").loc[order].reset_index()

accord_cols = [c for c in alist3.columns if c != "perfume_id"]
top_cols = [c for c in features.columns if c.startswith("top__")]
mid_cols = [c for c in features.columns if c.startswith("middle__")]
base_cols = [c for c in features.columns if c.startswith("base__")]

X_accord = alist3[accord_cols].values.astype(float)
X_top = features[top_cols].values.astype(float)
X_mid = features[mid_cols].values.astype(float)
X_base = features[base_cols].values.astype(float)


def build_neighbors(exclude, label):
    parts = [X_accord]
    dims = ["accord80"]
    if exclude != "top":
        parts.append(X_top)
        dims.append(f"top{X_top.shape[1]}")
    if exclude != "middle":
        parts.append(X_mid)
        dims.append(f"middle{X_mid.shape[1]}")
    if exclude != "base":
        parts.append(X_base)
        dims.append(f"base{X_base.shape[1]}")
    X = np.concatenate(parts, axis=1)
    print(f"[{label}] 이웃 탐색 기준: {'+'.join(dims)} = {X.shape[1]}차원")
    nn = NearestNeighbors(n_neighbors=QUERY_K + 1, metric="cosine", algorithm="brute")
    nn.fit(X)
    return nn.kneighbors(X)


def impute_position(cols, has_flag, label, dist, idx):
    mat = features[cols].values.astype(float)
    has = perfume[has_flag].values
    is_estimated = np.zeros(len(features), dtype=int)
    missing_idx = np.where(has == 0)[0]
    no_donor = 0
    for i in missing_idx:
        donors, weights = [], []
        for j, d in zip(idx[i], dist[i]):
            if j == i or has[j] == 0:
                continue
            donors.append(j)
            weights.append(max(1.0 - d, 1e-6))
            if len(donors) == K:
                break
        if not donors:
            no_donor += 1
            continue
        w = np.array(weights)
        w /= w.sum()
        mat[i] = (mat[donors] * w[:, None]).sum(axis=0)
        is_estimated[i] = 1
    print(f"{label}: 결측 {len(missing_idx)}건 중 {is_estimated.sum()}건 KNN 추정 완료 "
          f"(이웃 부족으로 실패 {no_donor}건)")
    return mat, is_estimated


print()
dist_top, idx_top = build_neighbors("top", "top")
top_mat, top_est = impute_position(top_cols, "has_top", "top", dist_top, idx_top)

dist_mid, idx_mid = build_neighbors("middle", "middle")
mid_mat, mid_est = impute_position(mid_cols, "has_middle", "middle", dist_mid, idx_mid)

dist_base, idx_base = build_neighbors("base", "base")
base_mat, base_est = impute_position(base_cols, "has_base", "base", dist_base, idx_base)

features_imputed = features.copy()
features_imputed[top_cols] = top_mat
features_imputed[mid_cols] = mid_mat
features_imputed[base_cols] = base_mat
features_imputed["is_estimated_top"] = top_est
features_imputed["is_estimated_middle"] = mid_est
features_imputed["is_estimated_base"] = base_est

features_imputed.to_csv("features_full_imputed.csv", index=False)
print(f"\nsaved: features_full_imputed.csv {features_imputed.shape}")
print("(실측값은 그대로 0/1, 추정된 칸만 이웃 가중평균의 연속값 0~1 + is_estimated_* 플래그로 구분됨)")
