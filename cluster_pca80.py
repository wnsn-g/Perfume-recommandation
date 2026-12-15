# -*- coding: utf-8 -*-
"""군집화 = PCA(80, accord+원료 기반) 공간에서 K-Means로 '선호 카테고리' 분류.
추천(최소거리 탐색)은 여기서 다루지 않음 — 원본 1,324차원(features_full_imputed.csv)에서
PCA 없이 코사인 유사도로 처리(기존 추천 스크립트 그대로)."""
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

pca = pd.read_csv("features_pca80.csv")
X = pca.drop(columns=["perfume_id"]).values

print(f"입력: {X.shape[0]}행 x {X.shape[1]}차원 (PCA 80, 설명분산 65.6%)")
print("k별 실루엣 스코어 탐색 (샘플 5000행으로 속도 확보)...")

sample_idx = pca.sample(n=5000, random_state=42).index
X_sample = X[sample_idx]

best_k, best_score = None, -1
scores = {}
for k in range(5, 13):
    km = KMeans(n_clusters=k, n_init=10, random_state=42)
    labels_sample = km.fit_predict(X_sample)
    score = silhouette_score(X_sample, labels_sample)
    scores[k] = score
    print(f"  k={k}: silhouette={score:.3f}")
    if score > best_score:
        best_k, best_score = k, score

print(f"\n최적 k={best_k} (silhouette={best_score:.3f})")

km_final = KMeans(n_clusters=best_k, n_init=10, random_state=42)
labels = km_final.fit_predict(X)

result = pd.DataFrame({"perfume_id": pca["perfume_id"], "cluster": labels})
result.to_csv("cluster_labels_pca80.csv", index=False)

# 군집별 대표 accord 뽑기 (원본 accord 컬럼으로 해석)
alist3 = pd.read_csv("alist3.csv")
accord_cols = [c for c in alist3.columns if c != "perfume_id"]
merged = alist3.merge(result, on="perfume_id")

print("\n=== 군집별 대표 accord (상위 3개) & 크기 ===")
summary_rows = []
for c in sorted(merged["cluster"].unique()):
    sub = merged[merged["cluster"] == c]
    top3 = sub[accord_cols].sum().sort_values(ascending=False).head(3)
    label = "·".join(top3.index)
    print(f"cluster {c} (n={len(sub)}): {label}")
    summary_rows.append({"cluster": c, "n": len(sub), "top_accords": label})

pd.DataFrame(summary_rows).to_csv("cluster_summary_pca80.csv", index=False)
print("\nsaved: cluster_labels_pca80.csv, cluster_summary_pca80.csv")
