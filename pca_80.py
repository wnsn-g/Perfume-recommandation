# -*- coding: utf-8 -*-
"""features_full_imputed.csv(accord 80 + 위치별 원료 1,244 = 1,324차원, 결측 KNN 보정 완료본)를
PCA로 80차원까지 축소."""
import pandas as pd
from sklearn.decomposition import PCA

N_COMPONENTS = 80

df = pd.read_csv("features_full_imputed.csv")
meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
X = df.drop(columns=meta_cols).values

print(f"입력: {X.shape[0]}행 x {X.shape[1]}차원")

pca = PCA(n_components=N_COMPONENTS, random_state=42)
X_pca = pca.fit_transform(X)

evr = pca.explained_variance_ratio_
print(f"PCA({N_COMPONENTS}) 설명분산: {evr.sum():.1%}")
for n in (10, 20, 30, 50, 80):
    print(f"  누적 {n}개 성분: {evr[:n].sum():.1%}")

cols = [f"pc{i+1}" for i in range(N_COMPONENTS)]
out = pd.DataFrame(X_pca, columns=cols)
out.insert(0, "perfume_id", df["perfume_id"].values)
out.to_csv("features_pca80.csv", index=False)
print(f"\nsaved: features_pca80.csv {out.shape}")
