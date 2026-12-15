# -*- coding: utf-8 -*-
"""최종 확정: 카테고리 분류는 accord 80차원 그대로(K-Means, k=5)."""
import pandas as pd
from sklearn.cluster import KMeans

K = 5

alist3 = pd.read_csv("alist3.csv")
accord_cols = [c for c in alist3.columns if c != "perfume_id"]
X = alist3[accord_cols].values

km = KMeans(n_clusters=K, n_init=10, random_state=42)
labels = km.fit_predict(X)

result = pd.DataFrame({"perfume_id": alist3["perfume_id"], "cluster": labels})
result.to_csv("cluster_labels_final.csv", index=False)

summary_rows = []
merged = alist3.copy()
merged["cluster"] = labels
for c in sorted(merged["cluster"].unique()):
    sub = merged[merged["cluster"] == c]
    top3 = sub[accord_cols].sum().sort_values(ascending=False).head(3)
    label = "·".join(top3.index)
    summary_rows.append({"cluster": c, "n": len(sub), "top_accords": label})
    print(f"cluster {c} (n={len(sub)}): {label}")

pd.DataFrame(summary_rows).to_csv("cluster_summary_final.csv", index=False)
print("\nsaved: cluster_labels_final.csv, cluster_summary_final.csv")
