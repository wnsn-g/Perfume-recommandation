# -*- coding: utf-8 -*-
"""향수 추천 데모 웹앱.
- 아이템 기반: 향수 1개 검색 -> top-5 추천 + 입력향수/1위/2위 accord·노트 비교
- 프로필 기반: 좋아하는 향수 최대 3개 + 선호 조건(지속력/확산력/낮밤/성별/계절) -> top-5 추천
"""
import os
import threading
import webbrowser

import numpy as np
import pandas as pd
from flask import Flask, jsonify, render_template, request, send_from_directory
from sklearn.metrics.pairwise import cosine_similarity

from accord_descriptions import ACCORD_DESCRIPTIONS
from note_descriptions import NOTE_DESCRIPTIONS

os.chdir(os.path.dirname(os.path.abspath(__file__)))
app = Flask(__name__, static_folder="assets", static_url_path="/assets")
app.config["TEMPLATES_AUTO_RELOAD"] = True  # git pull로 템플릿이 바뀌어도 프로세스 재시작 없이 반영


@app.after_request
def prevent_html_cache(response):
    """개발 중 템플릿 변경이 브라우저의 이전 HTML 캐시에 가려지지 않게 한다."""
    if response.mimetype == "text/html":
        response.headers["Cache-Control"] = "no-store, max-age=0"
        response.headers["Pragma"] = "no-cache"
    return response


SIM_THRESHOLD = 0.15  # 프로필 기반 추천: 이 미만은 억지 추천으로 보고 제외

perfume = pd.read_csv("perfume.csv")
clusters = pd.read_csv("cluster_labels_final.csv")
cluster_summary = pd.read_csv("cluster_summary_final.csv").set_index("cluster")["top_accords"]
features = pd.read_csv("features_full_imputed.csv")

meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
feat_cols = [c for c in features.columns if c not in meta_cols]
ids = features["perfume_id"].values
id_to_pos = {pid: i for i, pid in enumerate(ids)}

alist3 = pd.read_csv("alist3.csv")
accord_cols = [c for c in alist3.columns if c != "perfume_id"]
accord_col_pos = {name: feat_cols.index(name) for name in accord_cols}
note_cols = [c for c in feat_cols if c not in accord_cols]
accord_idx = np.array([feat_cols.index(c) for c in accord_cols])
note_idx = np.array([feat_cols.index(c) for c in note_cols])

# note 컬럼은 "top__musk" / "middle__musk" / "base__musk"처럼 같은 노트가 위치별로
# 완전히 분리된 원-핫이라, 그대로 코사인 유사도에 넣으면 "탑에 머스크"와 "베이스에 머스크"가
# 서로 다른 차원이 되어 실제로는 같은 노트인데도 유사도에 안 잡힌다. 표시용(top/middle/base
# 구분)은 perfume.csv 원본 텍스트를 그대로 쓰고, 유사도 계산용 벡터만 위치 접두사를 떼고
# 같은 노트 이름끼리 묶어(최댓값) 619차원으로 합친다.
_note_base_names = [c.split("__", 1)[1] for c in note_cols]
_merged_note_names = sorted(set(_note_base_names))
_note_group_idx = []
for _name in _merged_note_names:
    _note_group_idx.append(np.array([i for i, n in enumerate(_note_base_names) if n == _name]))

# accord(80차원)와 합쳐진 note(619차원)는 차원 수가 다르므로, 두 블록을 행마다 따로 L2
# 정규화한 뒤 가중치를 곱해 "동등한 지위"로 맞춘다 (필요하면 이 두 값만 조정하면 됨).
ACCORD_WEIGHT = 0.5
NOTE_WEIGHT = 0.5


def _weighted_block(mat, idx, weight):
    block = mat[:, idx]
    norms = np.linalg.norm(block, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (block / norms) * weight


def _merge_notes(note_block):
    """위치별로 나뉜 note 컬럼을 노트 이름 기준으로 묶는다 (같은 노트면 최댓값)."""
    return np.stack([note_block[:, idx].max(axis=1) for idx in _note_group_idx], axis=1)


def _weighted_merged_notes(mat, weight):
    merged = _merge_notes(mat[:, note_idx])
    norms = np.linalg.norm(merged, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (merged / norms) * weight


def build_weighted(mat):
    accord_block = _weighted_block(mat, accord_idx, ACCORD_WEIGHT)
    note_block = _weighted_merged_notes(mat, NOTE_WEIGHT)
    return np.concatenate([accord_block, note_block], axis=1)


X = build_weighted(features[feat_cols].values)

# 3D 시각화용 좌표: features_pca80.csv의 pc1~pc3 (코사인 유사도 계산과 동일한 공간의 PCA 축)
pca80 = pd.read_csv("features_pca80.csv")
coord3d_by_id = {
    int(r.perfume_id): [round(float(r.pc1), 3), round(float(r.pc2), 3), round(float(r.pc3), 3)]
    for r in pca80.itertuples()
}
background3d = [coord3d_by_id[pid] for pid in pca80["perfume_id"].sample(n=min(2000, len(pca80)), random_state=42)]

perfume_by_id = perfume.set_index("perfume_id", drop=False)
cluster_by_id = clusters.set_index("perfume_id")["cluster"]

# 대중성(유명도) 점수: votes(평가 수)는 소수 유명 향수에 표가 몰리는 멱법칙 분포라
# 그대로 정규화하면 "웬만큼 유명"과 "압도적으로 유명"의 차이가 다 뭉개진다. 로그를 씌운
# 뒤 0~1로 min-max 정규화해서 완만한 스케일로 만든다.
POPULARITY_WEIGHT = 0.15  # "대중성 고려" 체크 시 최종 정렬 점수에서 차지하는 비중

_log_votes = np.log1p(perfume["votes"].fillna(0).clip(lower=0).values)
_pop_range = (_log_votes.max() - _log_votes.min()) or 1.0
popularity_by_id = dict(zip(
    perfume["perfume_id"].values,
    ((_log_votes - _log_votes.min()) / _pop_range),
))
popularity_by_pos = np.array([popularity_by_id.get(pid, 0.0) for pid in ids])

# accord -> 소속 카테고리(K-Means 군집) 매핑: 각 accord를 "그 accord를 가진 향수 비율이
# 가장 높은 군집"에 배정 (군집 크기 차이를 보정하기 위해 비율로 정규화)
_merged = alist3.merge(clusters, on="perfume_id")
_cluster_sizes = _merged["cluster"].value_counts()
_accord_groups = {}
for a in accord_cols:
    counts = _merged.groupby("cluster")[a].sum()
    rates = counts / _cluster_sizes
    dom = int(rates.idxmax())
    _accord_groups.setdefault(dom, []).append((a, int(counts.sum())))

accord_groups = []
for c in sorted(_accord_groups):
    items = sorted(_accord_groups[c], key=lambda x: -x[1])
    accord_groups.append({
        "cluster": c,
        "label": cluster_summary.loc[c],
        "accords": [a for a, _ in items],
    })


def note_set(row):
    out = []
    for col in ("top", "middle", "base"):
        v = row.get(col)
        if isinstance(v, str) and v.strip():
            out.extend(t.strip() for t in v.split(",") if t.strip())
    return out


def accord_ranks(row):
    v = row.get("accords")
    if not isinstance(v, str) or not v.strip():
        return {}
    toks = [t.strip() for t in v.split(",") if t.strip()]
    return {t: i + 1 for i, t in enumerate(toks)}


def perfume_brief(pid, sim=None):
    row = perfume_by_id.loc[pid]
    c = cluster_by_id.get(pid)
    return {
        "id": int(pid),
        "title": row["title"],
        "brand": row["brand"],
        "brand_kr": row.get("brand_kr") if pd.notna(row.get("brand_kr")) else None,
        "cluster": cluster_summary.loc[c] if c is not None else None,
        "sim": round(float(sim), 3) if sim is not None else None,
        "popularity": round(float(popularity_by_id.get(pid, 0.0)), 3),
        "longevity": int(row["longevity"]) if pd.notna(row["longevity"]) else None,
        "sillage": int(row["sillage"]) if pd.notna(row["sillage"]) else None,
        "daynight": int(row["daynight"]) if pd.notna(row["daynight"]) else None,
        "season": row.get("season_label"),
    }


def notes_by_position(row):
    """top/middle/base를 위치별로 분리해서 반환 (note_set은 위치를 뭉개므로 별도)."""
    out = {}
    for col in ("top", "middle", "base"):
        v = row.get(col)
        out[col] = [t.strip() for t in v.split(",") if t.strip()] if isinstance(v, str) else []
    return out


def perfume_detail(pid, sim=None):
    """향수 프로필(accord/노트/스펙). 입력 향수와 추천 결과 '자세히 보기'가 같은 payload를 쓴다.

    노트는 perfume.csv의 원본 텍스트라 결측이면 빈 리스트다. KNN 대치는
    features_full_imputed.csv(숫자 행렬)에만 적용되므로 표시할 노트 '이름'은 없다.
    """
    row = perfume_by_id.loc[pid]
    d = perfume_brief(pid, sim)
    d["accords"] = list(accord_ranks(row).keys())  # 원본 순서 = 강도 순위
    d["notes"] = notes_by_position(row)
    d["gender"] = row.get("gender") if pd.notna(row.get("gender")) else None
    return d


def compare_payload(ids_list):
    rows = [perfume_by_id.loc[i] for i in ids_list]

    perfume_accords = []
    for row in rows:
        top = sorted(accord_ranks(row).items(), key=lambda x: x[1])[:4]
        perfume_accords.append([{"name": a, "rank": r} for a, r in top])

    note_lists = [set(note_set(r)) for r in rows]
    n = len(note_lists)
    all_notes = set().union(*note_lists) if note_lists else set()

    shared_all, partial = set(), []
    for note in all_notes:
        owners = [i for i, s in enumerate(note_lists) if note in s]
        if len(owners) == n and n > 1:
            shared_all.add(note)
        elif len(owners) >= 2:
            partial.append({"note": note, "members": owners})

    return {
        "names": [perfume_by_id.loc[i]["title"] for i in ids_list],
        "perfumeAccords": perfume_accords,
        "notesSharedAll": sorted(shared_all),
        "notesPartial": sorted(partial, key=lambda x: (-len(x["members"]), x["note"])),
    }


def render_sillage(page, title):
    return render_template(
        "sillage.html", page=page, title=title,
        note_descriptions=NOTE_DESCRIPTIONS, accord_descriptions=ACCORD_DESCRIPTIONS,
    )


@app.route("/")
def home():
    return render_sillage("home", "Sillage — 향수 탐색")


@app.route("/similar")
def similar():
    return render_sillage("item", "Sillage — 유사 향수 찾기")


@app.route("/character")
def character():
    return render_sillage("profile", "Sillage — 특징으로 찾기")


@app.route("/favorites")
def favorites():
    return render_sillage("saved", "Sillage — 즐겨찾기한 향수")


@app.route("/fonts/<path:filename>")
def fonts(filename):
    return send_from_directory("fonts", filename)


@app.route("/api/autocomplete")
def api_autocomplete():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    hit = perfume[
        perfume["title"].str.contains(q, case=False, na=False)
        | perfume["brand"].str.contains(q, case=False, na=False)
        | perfume["brand_kr"].str.contains(q, case=False, na=False, regex=False)
    ].head(10)
    return jsonify([
        {"id": int(r.perfume_id), "title": r.title, "brand": r.brand}
        for r in hit.itertuples()
    ])


@app.route("/api/accords")
def api_accords():
    return jsonify(accord_groups)


@app.route("/api/background3d")
def api_background3d():
    return jsonify(background3d)


@app.route("/api/item")
def api_item():
    pid = int(request.args.get("id"))
    n = int(request.args.get("n", 5))
    consider_pop = request.args.get("popularity") in ("1", "true", "on")
    pos = id_to_pos[pid]
    sims = cosine_similarity(X[pos:pos + 1], X)[0]
    rank_score = sims * (1 - POPULARITY_WEIGHT) + popularity_by_pos * POPULARITY_WEIGHT if consider_pop else sims
    order = rank_score.argsort()[::-1]
    order = order[order != pos][:n]
    results = [perfume_detail(ids[i], sims[i]) for i in order]  # '자세히 보기'용 프로필 동봉

    compare_ids = [pid] + [int(ids[o]) for o in order]
    compare = compare_payload(compare_ids)

    return jsonify({
        "input": perfume_detail(pid),
        "results": results,
        "compare": compare,
        "coords3d": {
            "input": coord3d_by_id.get(pid),
            "results": [coord3d_by_id.get(int(ids[i])) for i in order],
        },
    })


@app.route("/api/profile", methods=["POST"])
def api_profile():
    body = request.get_json(force=True)
    liked_ids = [int(x) for x in body.get("likedIds", [])]
    liked_accords = [a for a in body.get("accords", []) if a in accord_col_pos]
    n = int(body.get("n", 5))
    consider_pop = bool(body.get("considerPopularity"))
    if not liked_ids and not liked_accords:
        return jsonify({"error": "좋아하는 향수 또는 선호 accord를 1개 이상 선택하세요."}), 400

    cand = perfume.copy()
    lr = body.get("longevity")
    if lr:
        cand = cand[cand["longevity"].between(lr[0], lr[1])]
    sr = body.get("sillage")
    if sr:
        cand = cand[cand["sillage"].between(sr[0], sr[1])]
    dn = body.get("daynight")
    if dn:
        cand = cand[cand["daynight"] == dn]
    gd = body.get("gender")
    if gd:
        cand = cand[cand["gender"] == gd]
    season = body.get("season")
    if season:
        cand = cand[cand["season_label"] == season]
    cand = cand[~cand["perfume_id"].isin(liked_ids)]

    if cand.empty:
        return jsonify({"results": [], "candidateCount": 0})

    vecs = []
    liked_pos = [id_to_pos[pid] for pid in liked_ids if pid in id_to_pos]
    if liked_pos:
        vecs.append(X[liked_pos])
    if liked_accords:
        accord_raw = np.zeros((1, len(feat_cols)))
        for a in liked_accords:
            accord_raw[0, accord_col_pos[a]] = 1
        vecs.append(build_weighted(accord_raw))
    profile_vec = np.concatenate(vecs, axis=0).mean(axis=0, keepdims=True)

    cand_pids = cand["perfume_id"].tolist()
    cand_pos = [id_to_pos[pid] for pid in cand_pids]
    sims = cosine_similarity(profile_vec, X[cand_pos])[0]
    if consider_pop:
        rank_score = sims * (1 - POPULARITY_WEIGHT) + popularity_by_pos[cand_pos] * POPULARITY_WEIGHT
    else:
        rank_score = sims
    order = np.argsort(rank_score)[::-1][:n]
    order = [o for o in order if sims[o] >= SIM_THRESHOLD]  # 억지 추천 방지: 최소 유사도 미달이면 제외

    results = [perfume_detail(cand_pids[o], sims[o]) for o in order]  # '자세히 보기'용 프로필 동봉
    return jsonify({"results": results, "candidateCount": int(len(cand))})


if __name__ == "__main__":
    # 서버가 실제로 포트를 바인딩할 시간을 주기 위해 1초 뒤에 브라우저를 연다
    # (app.run()보다 먼저 열면 아직 응답 안 하는 주소로 연결 시도하게 됨).
    threading.Timer(1.0, lambda: webbrowser.open("http://127.0.0.1:5055")).start()
    app.run(port=5055, debug=False)
