# Google Colab 이식 가이드

로컬(Windows + Flask)에서 돌아가는 향수 추천 데모를 Colab에서 **동일하게** 재현하기 위한 문서.

- 대상 원본: `perfum_recommedation` 저장소 (커밋 `80b715d` 이상 — 3D 시각화·유사도 임계값 포함)
- 최종 결과물: Colab 셀에서 Flask 앱 실행 → 브라우저 창으로 접속 → 아이템/프로필 추천 + 3D 산점도

---

## 0. 먼저 알아야 할 것 (안 읽으면 삽질함)

### 0-1. 저장소의 `perfume.csv`는 "원본"이 아니라 "중간 산출물"이다

커밋 `ab3188b`로 올라간 데이터 파일들은 이미 파이프라인 일부가 **적용된 뒤의 상태**다. 실제로 확인한 내용:

| 항목 | 저장소 `perfume.csv` 상태 |
|---|---|
| 행 수 | 32,545행 (원본 32,586행에서 **결측 41건 이미 제거됨**) |
| Parfumo 노트 병합 | **이미 완료** (top 결측 1,591건 = 병합 후 수치) |
| `season_label`, `winter/spring/summer/autumn` + 인구통계 16컬럼 | **이미 병합됨** |
| `brand_kr` | **이미 추가됨** |
| 총 컬럼 수 | 39개 |

따라서 README에 적힌 7단계를 순서대로 다 돌리면 **중복 적용되거나 크래시**한다. 아래 3장에서 실제로 돌려야 할 단계만 추린다.

### 0-2. 파이프라인 스크립트는 파일을 제자리에서 덮어쓴다 (비멱등)

`merge_parfumo_notes.py`, `drop_unrecoverable.py`, `merge_season.py`, `add_brand_kr.py`는 전부 `perfume.csv`를 읽어서 **같은 이름으로 다시 쓴다**. 특히 `merge_season.py`는 두 번 돌리면 `season_label_x`/`season_label_y`가 생기면서 `KeyError`로 죽는다.

→ **Colab에서는 실패하면 `git clone`부터 다시 하는 게 제일 안전하다.** 중간에 꼬였을 때 되돌릴 방법이 없다.

### 0-3. 3D 시각화 코드는 푸시 완료됨 (커밋 `80b715d`)

`app.py`의 3D 좌표 API와 `static_ui.html`의 Plotly 렌더링은 **저장소에 반영되어 있다**. `git clone`만 하면 그대로 동작하므로 별도 패치가 필요 없다.

> 단, `80b715d` 이전에 clone해둔 사본을 쓰고 있다면 3D 뷰가 없다. `git pull` 하거나 5장의 패치 셀을 쓸 것.

---

## 1. 옮겨야 할 데이터 파일

### 1-1. 필수 (이거 없으면 아예 안 돌아감)

| 파일 | 크기 | 쓰는 곳 |
|---|---|---|
| `perfume.csv` | 8.0 MB | 전 단계 + 앱(메타정보·필터) |
| `alist3.csv` | 5.4 MB | 원료 인코딩, KNN, 클러스터링, 앱(accord) |
| `perfume_enriched.csv` | 8.9 MB | `drop_unrecoverable.py`가 읽고 씀 (없으면 크래시) |

**합계 약 22 MB.** 전부 GitHub 저장소에 커밋되어 있으므로 `git clone` 한 방이면 끝난다.

### 1-2. 선택 (지금 경로에선 실질적으로 안 쓰임)

| 파일 | 크기 | 비고 |
|---|---|---|
| `parfumo_data_clean.csv` | 12.8 MB | `merge_parfumo_notes.py`용. 이미 병합돼 있어 돌려도 0건 회수 |
| `season.csv` | 1.7 MB | `merge_season.py`용. 이미 병합돼 있음 |
| `onlyseason.csv` | 0.4 MB | 위와 동일 |

### 1-3. 절대 옮기지 말 것 (Colab에서 생성됨)

아래는 파이프라인이 만들어내는 산출물이다. 총 390MB가 넘어서 업로드하면 시간만 버린다.

```
ingredients_by_position.csv    81 MB
features_full.csv             86 MB
features_full_imputed.csv    171 MB
features_pca80.csv            53 MB
cluster_labels_final.csv     284 KB
cluster_summary_final.csv     200 B
```

> 단, Colab 런타임은 끊기면 디스크가 날아간다. 매번 15분씩 재생성하기 싫으면 **6-2절의 Drive 캐싱**을 쓸 것.

### 1-4. 코드 파일

| 파일 | 역할 |
|---|---|
| `build_ingredients_v2.py` | 노트 → 위치별 멀티핫 인코딩 |
| `knn_impute_notes.py` | 결측 노트 KNN(k=10) 추정 |
| `drop_unrecoverable.py` | 끝까지 결측인 행 제거 |
| `cluster_final.py` | accord 80차원 K-Means(k=5) |
| `pca_80.py` | PCA(80) → 3D 시각화 좌표 원천 |
| `app.py` | Flask 백엔드 |
| `static_ui.html` | 프론트엔드 |

`merge_parfumo_notes.py` / `merge_season.py` / `add_brand_kr.py` / `merge_price.py`는 이 경로에서 안 쓴다.

---

## 2. 파일 옮기는 방법 3가지

### 방법 A. GitHub에서 clone (권장)

저장소가 **비공개**라 Personal Access Token(PAT)이 필요하다.

1. GitHub → Settings → Developer settings → Personal access tokens → Fine-grained tokens
2. 이 저장소에 대해 `Contents: Read-only` 권한만 부여해서 발급

```python
# 셀 1: 클론
from getpass import getpass

TOKEN = getpass("GitHub PAT 입력: ")   # 노트북에 토큰이 저장되지 않도록 getpass 사용
USER, REPO = "s-hyunwoo", "perfum_recommedation"

!git clone https://{TOKEN}@github.com/{USER}/{REPO}.git /content/perfume
%cd /content/perfume
!ls -la
```

> **보안 주의**: 토큰을 셀에 직접 타이핑해서 하드코딩하지 말 것. 노트북을 Drive에 저장하거나 공유하면 토큰이 그대로 새어나간다. 위처럼 `getpass`를 쓰고, 작업이 끝나면 GitHub에서 해당 토큰을 폐기(revoke)하는 게 안전하다.

### 방법 B. Google Drive 마운트

로컬 폴더를 Drive에 통째로 올려둔 뒤 복사해서 쓰는 방식. 토큰 관리가 필요 없고 재접속 때 편하다.

```python
from google.colab import drive
drive.mount('/content/drive')

!mkdir -p /content/perfume
!cp /content/drive/MyDrive/perfume/*.py  /content/perfume/
!cp /content/drive/MyDrive/perfume/*.csv /content/perfume/
!cp /content/drive/MyDrive/perfume/static_ui.html /content/perfume/
%cd /content/perfume
```

### 방법 C. 직접 업로드

파일 3개(22MB)뿐이라 이것도 현실적이다. 다만 런타임 끊길 때마다 다시 올려야 한다.

```python
from google.colab import files
uploaded = files.upload()   # perfume.csv, alist3.csv, perfume_enriched.csv + .py들 선택
```

---

## 3. 파이프라인 실행 (핵심)

### 3-1. 실행 순서

저장소 데이터 기준으로 **실제로 돌려야 하는 건 5단계뿐**이다.

```
1. build_ingredients_v2.py   → ingredients_by_position.csv, features_full.csv
2. knn_impute_notes.py       → features_full_imputed.csv
3. drop_unrecoverable.py     → 전 파일에서 결측 잔여행 제거
4. cluster_final.py          → cluster_labels_final.csv, cluster_summary_final.csv
5. pca_80.py                 → features_pca80.csv   (3D 시각화용)
```

**돌리면 안 되는 것:**

| 스크립트 | 이유 |
|---|---|
| `merge_parfumo_notes.py` | 이미 병합됨. 돌려도 "0건 회수"로 무의미 |
| `merge_season.py` | **크래시함.** `season_label`이 이미 있어 컬럼 충돌 |
| `add_brand_kr.py` | `brand_kr` 이미 있음. 돌려도 같은 값 덮어쓰기 |
| `merge_price.py` | 남의 PC 경로가 하드코딩된 죽은 코드. 가격 데이터는 최종적으로 폐기됨 |

### 3-2. 환경 준비

Colab에는 pandas / numpy / scikit-learn / Flask가 **전부 기본 설치**되어 있다. 추가 설치 불필요.

```python
# 셀 2: 환경 확인
import pandas, numpy, sklearn, flask, sys
print("python  :", sys.version.split()[0])
print("pandas  :", pandas.__version__)
print("numpy   :", numpy.__version__)
print("sklearn :", sklearn.__version__)
print("flask   :", flask.__version__)

# 가용 메모리 확인 (KNN 단계에서 중요)
!free -h
!df -h /content | tail -1
```

기대값: RAM 약 12.7GB, 디스크 여유 70GB 이상.

### 3-3. 로컬 메모리 절약 패치 되돌리기 (2장 방법 B/C로 받았을 때만 해당)

로컬 PC는 RAM이 6GB뿐이라 `knn_impute_notes.py`에 메모리 절약 패치를 넣어둔 상태다. Colab은 12.7GB라 이게 오히려 **불필요하게 느리게**(3~10배) 만든다.

> **이 패치는 저장소에 푸시하지 않았다.** 즉 2장 방법 A(`git clone`)로 받았다면 애초에 없으므로 이 셀은 그냥 지나가도 된다(실행해도 무해). 방법 B(Drive) / C(직접 업로드)로 **로컬 파일을 가져왔다면 딸려오므로 반드시 실행할 것.**

문제가 되는 로컬 코드:

```python
sklearn.set_config(working_memory=64)   # ← 청크가 너무 잘게 쪼개짐
X_accord = alist3[accord_cols].values.astype(np.float32)
X_top    = features[top_cols].values.astype(np.float32)
```

Colab에서는 `working_memory`를 기본값 수준으로 되돌린다:

```python
# 셀 3: Colab용으로 청크 크기 복원
import re, pathlib

p = pathlib.Path("/content/perfume/knn_impute_notes.py")
src = p.read_text(encoding="utf-8")
src = re.sub(r"working_memory=\d+", "working_memory=1024", src)
p.write_text(src, encoding="utf-8")
print("[OK] working_memory=1024 로 복원")
```

> `float32` 캐스팅은 그대로 둬도 된다. 메모리도 절반이고 코사인 유사도 정밀도 차이는 무시할 수준이다.
>
> 만약 clone한 파일에 이 패치 자체가 없다면(= 커밋 전 버전) 이 셀은 아무것도 안 바꾸고 지나간다. 정상이다.

### 3-4. 파이프라인 실행

```python
# 셀 4: 5단계 실행 (전체 10~20분 소요)
%cd /content/perfume

!python build_ingredients_v2.py 2>/dev/null
!python knn_impute_notes.py
!python drop_unrecoverable.py
!python cluster_final.py
!python pca_80.py
```

`2>/dev/null`은 `MultiLabelBinarizer`가 뿜는 "unknown class(es) ... will be ignored" 경고 수천 줄을 숨기는 용도다. 이 경고는 정상 동작이다 — 등장 빈도 10회 미만인 희귀 원료를 의도적으로 제외하면서 나오는 메시지.

### 3-5. 기대 출력값 (이거랑 다르면 뭔가 잘못된 것)

```
=== 원료 멀티-핫 인코딩 (위치별, MIN_FREQ=10) ===
top   : 원료 1352종 중 527개 채택
middle: 원료 1390종 중 448개 채택
base  : 원료  996종 중 269개 채택
합계  : 1244차원
updated: features_full.csv (32545, 1325)

[top]    이웃 탐색 기준: accord80+middle448+base269 = 797차원
top   : 결측 1591건 중 1591건 KNN 추정 완료 (실패 0건)
middle: 결측 8534건 중 8532건 KNN 추정 완료 (실패 2건)
base  : 결측 8671건 중 8670건 KNN 추정 완료 (실패 1건)
saved: features_full_imputed.csv (32545, 1328)

삭제 대상: 3건
perfume.csv: 32545 -> 32542 (3건 제거)

cluster 0 (n=5103): powdery·woody·floral
cluster 1 (n=5986): balsamic·warm spicy·woody
cluster 2 (n=8272): aromatic·fresh spicy·woody
cluster 3 (n=5671): floral·citrus·white floral
cluster 4 (n=7510): sweet·fruity·white floral

입력: 32542행 x 1324차원
PCA(80) 설명분산: 65.6%
saved: features_pca80.csv (32542, 81)
```

**검증 포인트**: `PCA(80) 설명분산: 65.6%`는 `plan.md`에 기록된 실측치와 정확히 일치해야 한다. 여기가 다르면 입력 데이터가 다른 것이다.

---

## 4. 파이프라인 결과 검증

```python
# 셀 5: 추천 로직이 제대로 도는지 확인
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity

perfume  = pd.read_csv("perfume.csv")
features = pd.read_csv("features_full_imputed.csv")

meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
feat_cols = [c for c in features.columns if c not in meta_cols]
X   = features[feat_cols].values
ids = features["perfume_id"].values

pid = perfume[perfume["title"].str.fullmatch("Tam Dao", case=False, na=False)]["perfume_id"].iloc[0]
pos = int((ids == pid).argmax())

sims  = cosine_similarity(X[pos:pos+1], X)[0]
order = sims.argsort()[::-1]
order = order[order != pos][:5]

for rank, i in enumerate(order, 1):
    row = perfume[perfume["perfume_id"] == ids[i]].iloc[0]
    print(f"{rank}. {row['title']:40s} ({row['brand']:20s}) sim={sims[i]:.3f}")
```

**기대 출력** — `plan.md`에 기록된 실측치와 일치해야 한다:

```
1. Tam Dao Limited Edition   (Diptyque)    sim=0.917
2. Curve Connect             (Liz Claiborne) sim=0.674
...
```

1위가 `Tam Dao Limited Edition`, 유사도 `0.917`이면 파이프라인이 정확히 재현된 것이다.

---

## 5. 3D 시각화 + 유사도 임계값 코드 반영

**커밋 `80b715d`로 푸시 완료. 2장 방법 A(clone)로 받았다면 이 장 전체를 건너뛰어도 된다.**

아래 패치 셀은 다음 경우에만 필요하다:

- `80b715d` 이전에 clone해둔 사본을 재사용할 때 (`git pull`이 더 간단하다)
- 2장 방법 B/C로 **오래된 로컬 파일**을 Drive/업로드로 가져왔을 때

패치 셀은 이미 적용된 파일에 돌려도 안전하다 — 각 항목이 `if "..." not in src` 로 가드되어 있어 중복 적용되지 않는다.

```python
# 셀 6: app.py 패치 (3D 좌표 API + 유사도 임계값)
import pathlib

p = pathlib.Path("/content/perfume/app.py")
src = p.read_text(encoding="utf-8")

# (1) 임계값 상수 추가
if "SIM_THRESHOLD" not in src:
    src = src.replace(
        'app = Flask(__name__, static_folder=None)',
        'app = Flask(__name__, static_folder=None)\n\n'
        'SIM_THRESHOLD = 0.15  # 프로필 기반 추천: 이 미만은 억지 추천으로 보고 제외',
        1)

# (2) PCA 3D 좌표 로드
if "coord3d_by_id" not in src:
    src = src.replace(
        'perfume_by_id = perfume.set_index("perfume_id", drop=False)',
        '# 3D 시각화용 좌표: features_pca80.csv의 pc1~pc3\n'
        'pca80 = pd.read_csv("features_pca80.csv")\n'
        'coord3d_by_id = {\n'
        '    int(r.perfume_id): [round(float(r.pc1), 3), round(float(r.pc2), 3), round(float(r.pc3), 3)]\n'
        '    for r in pca80.itertuples()\n'
        '}\n'
        'background3d = [coord3d_by_id[pid] for pid in '
        'pca80["perfume_id"].sample(n=min(2000, len(pca80)), random_state=42)]\n\n'
        'perfume_by_id = perfume.set_index("perfume_id", drop=False)',
        1)

# (3) 배경 점 API 라우트
if "/api/background3d" not in src:
    src = src.replace(
        '@app.route("/api/item")',
        '@app.route("/api/background3d")\n'
        'def api_background3d():\n'
        '    return jsonify(background3d)\n\n\n'
        '@app.route("/api/item")',
        1)

# (4) /api/item 응답에 좌표 추가
if '"coords3d"' not in src:
    src = src.replace(
        '        "compare": compare,\n    })',
        '        "compare": compare,\n'
        '        "coords3d": {\n'
        '            "input": coord3d_by_id.get(pid),\n'
        '            "results": [coord3d_by_id.get(int(ids[i])) for i in order],\n'
        '        },\n    })',
        1)

# (5) 프로필 추천에 임계값 적용
if "sims[o] >= SIM_THRESHOLD" not in src:
    src = src.replace(
        '    order = np.argsort(sims)[::-1][:n]\n',
        '    order = np.argsort(sims)[::-1][:n]\n'
        '    order = [o for o in order if sims[o] >= SIM_THRESHOLD]  # 억지 추천 방지\n',
        1)

p.write_text(src, encoding="utf-8")

for key in ("SIM_THRESHOLD", "coord3d_by_id", "/api/background3d", '"coords3d"', "sims[o] >= SIM_THRESHOLD"):
    print(f"{'OK ' if key in src else 'FAIL'} {key}")
```

5개 전부 `OK`가 떠야 한다.

```python
# 셀 7: static_ui.html 패치 (Plotly + 3D 렌더링 + 임계값 메시지)
import pathlib

p = pathlib.Path("/content/perfume/static_ui.html")
html = p.read_text(encoding="utf-8")

# (1) Plotly CDN
if "cdn.plot.ly" not in html:
    html = html.replace(
        '<style>',
        '<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>\n<style>',
        1)

# (2) 3D 뷰 컨테이너
if 'id="viz3dWrap"' not in html:
    html = html.replace(
        '    <div id="itemResults"></div>\n  </div>',
        '    <div id="itemResults"></div>\n'
        '    <div id="viz3dWrap" style="display:none">\n'
        '      <h2 style="margin:22px 0 12px">3D 공간에서 보기</h2>\n'
        '      <div class="legend">\n'
        '        <div class="item"><span class="sw" style="--c:var(--gold)"></span>입력 향수</div>\n'
        '        <div class="item"><span class="sw" style="--c:#d64545"></span>추천 top-5</div>\n'
        '        <div class="item"><span class="sw" style="--c:var(--muted)"></span>다른 향수 (샘플)</div>\n'
        '      </div>\n'
        '      <div id="viz3d" style="height:440px"></div>\n'
        '    </div>\n  </div>',
        1)

# (3) 렌더링 함수 + 호출
if "renderViz3d" not in html:
    html = html.replace(
        '  renderItemResults(data);\n});',
        '''  renderItemResults(data);
  renderViz3d(data.coords3d);
});

let bgPointsPromise = null;
async function renderViz3d(coords3d){
  if (!coords3d || !coords3d.input) return;
  if (!bgPointsPromise) bgPointsPromise = fetch("/api/background3d").then(r => r.json());
  const bg = await bgPointsPromise;

  const axis = (pts, i) => pts.map(p => p[i]);
  const traces = [
    { type:"scatter3d", mode:"markers", name:"다른 향수",
      x:axis(bg,0), y:axis(bg,1), z:axis(bg,2),
      marker:{ size:2, color:"#8a767c", opacity:0.25 } },
    { type:"scatter3d", mode:"markers", name:"추천 top-5",
      x:axis(coords3d.results,0), y:axis(coords3d.results,1), z:axis(coords3d.results,2),
      marker:{ size:6, color:"#d64545" } },
    { type:"scatter3d", mode:"markers", name:"입력 향수",
      x:[coords3d.input[0]], y:[coords3d.input[1]], z:[coords3d.input[2]],
      marker:{ size:9, color:"#c9a66b" } },
  ];
  document.getElementById("viz3dWrap").style.display = "";
  Plotly.newPlot("viz3d", traces, {
    margin:{l:0,r:0,t:0,b:0},
    showlegend:false,
    scene:{ xaxis:{title:"pc1"}, yaxis:{title:"pc2"}, zaxis:{title:"pc3"} },
  }, { responsive:true });
}''',
        1)

# (4) 임계값 미달 안내 메시지
old_msg = ('  if (!data.results.length){ el.innerHTML = '
           '`<p class="empty-state">조건에 맞는 후보가 없습니다.</p>`; return; }')
if old_msg in html:
    html = html.replace(old_msg,
        '  if (!data.results.length){\n'
        '    const msg = data.candidateCount > 0\n'
        '      ? "조건에 맞는 향수는 있지만, 충분히 비슷한 향수는 없습니다."\n'
        '      : "조건에 맞는 후보가 없습니다.";\n'
        '    el.innerHTML = `<p class="empty-state">${msg}</p>`;\n'
        '    return;\n  }',
        1)

p.write_text(html, encoding="utf-8")

for key in ("cdn.plot.ly", 'id="viz3dWrap"', "renderViz3d", "충분히 비슷한 향수는 없습니다"):
    print(f"{'OK ' if key in html else 'FAIL'} {key}")
```

---

## 6. Flask 앱 실행

### 6-1. Colab 내장 포트 포워딩 (권장 — ngrok 불필요)

Colab은 `google.colab.output`으로 커널 포트를 외부에 노출할 수 있다. **별도 가입이나 토큰이 필요 없다.**

```python
# 셀 8: Flask 서버를 백그라운드로 띄우고 브라우저 창으로 열기
import subprocess, socket, time

proc = subprocess.Popen(
    ["python", "app.py"],
    cwd="/content/perfume",
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
)

# 앱이 CSV 400MB를 로딩하므로 포트가 열릴 때까지 폴링 (최대 3분)
for _ in range(90):
    if proc.poll() is not None:                       # 서버가 죽었으면 로그 출력
        print("[FAIL] 서버 종료됨:\n", proc.stdout.read())
        break
    try:
        socket.create_connection(("127.0.0.1", 5055), timeout=1).close()
        print("[OK] 서버 기동 완료")
        break
    except OSError:
        time.sleep(2)
else:
    print("[FAIL] 타임아웃 — 셀 9로 로그 확인")

from google.colab import output
output.serve_kernel_port_as_window(5055)   # 새 탭으로 열기
```

노트북 안에 그대로 띄우고 싶으면 마지막 줄을 이걸로 바꾼다:

```python
output.serve_kernel_port_as_iframe(5055, height=900)
```

### 6-2. 생성 파일을 Drive에 캐싱 (재접속 대비)

파이프라인이 15분쯤 걸리므로, 한 번 돌린 산출물을 Drive에 저장해두면 다음 세션에서 바로 앱만 띄울 수 있다.

```python
# 최초 1회: Drive에 백업
from google.colab import drive
drive.mount('/content/drive')
!mkdir -p "/content/drive/MyDrive/perfume_cache"
!cp /content/perfume/features_full_imputed.csv \
    /content/perfume/features_pca80.csv \
    /content/perfume/cluster_labels_final.csv \
    /content/perfume/cluster_summary_final.csv \
    /content/perfume/perfume.csv \
    /content/perfume/alist3.csv \
    "/content/drive/MyDrive/perfume_cache/"
```

```python
# 다음 세션부터: 복원 (파이프라인 스킵)
from google.colab import drive
drive.mount('/content/drive')
!cp "/content/drive/MyDrive/perfume_cache/"*.csv /content/perfume/
```

> 주의: 캐시한 `perfume.csv`/`alist3.csv`는 `drop_unrecoverable.py`까지 적용된 32,542행 버전이다. 이 상태에서 파이프라인을 또 돌리면 안 된다(0-2절 참고).

---

## 7. Flask 없이 노트북에서 바로 보기 (대안)

Flask 포워딩이 번거롭거나 발표용으로 셀 안에서 바로 보여주고 싶을 때. Colab은 Plotly를 네이티브로 렌더링한다.

```python
# 셀 A: 데이터 로드 (한 번만)
import pandas as pd, numpy as np
import plotly.graph_objects as go
from sklearn.metrics.pairwise import cosine_similarity

BASE = "/content/perfume"
perfume  = pd.read_csv(f"{BASE}/perfume.csv")
features = pd.read_csv(f"{BASE}/features_full_imputed.csv")
pca80    = pd.read_csv(f"{BASE}/features_pca80.csv")
clusters = pd.read_csv(f"{BASE}/cluster_labels_final.csv")
csummary = pd.read_csv(f"{BASE}/cluster_summary_final.csv").set_index("cluster")["top_accords"]

meta_cols = ["perfume_id", "is_estimated_top", "is_estimated_middle", "is_estimated_base"]
feat_cols = [c for c in features.columns if c not in meta_cols]
X   = features[feat_cols].values
ids = features["perfume_id"].values

coord      = pca80.set_index("perfume_id")[["pc1", "pc2", "pc3"]]
bg         = coord.sample(n=2000, random_state=42)
title_by_id = perfume.set_index("perfume_id")["title"]
brand_by_id = perfume.set_index("perfume_id")["brand"]
cluster_by_id = clusters.set_index("perfume_id")["cluster"]
print(f"로드 완료: {len(perfume):,}개 향수, {len(feat_cols):,}차원")
```

```python
# 셀 B: 추천 + 3D 시각화
def recommend_3d(query, top_n=5):
    hit = perfume[perfume["title"].str.contains(query, case=False, na=False)]
    if hit.empty:
        print(f"'{query}' 못 찾음"); return
    row = hit.iloc[0]
    pid = row["perfume_id"]
    pos = int((ids == pid).argmax())

    sims  = cosine_similarity(X[pos:pos+1], X)[0]
    order = sims.argsort()[::-1]
    order = order[order != pos][:top_n]
    rec_ids = [int(ids[i]) for i in order]

    c = cluster_by_id.get(pid)
    print(f"=== 입력: {row['title']} ({row['brand']}) ===")
    print(f"소속 카테고리: {csummary.loc[c] if c is not None else '?'}")
    print(f"accords: {row['accords']}\n")
    for rank, i in enumerate(order, 1):
        rid = int(ids[i])
        print(f"{rank:2d}. {title_by_id[rid][:38]:38s} "
              f"({brand_by_id[rid][:18]:18s}) sim={sims[i]:.3f}")

    rec = coord.loc[rec_ids]
    inp = coord.loc[[pid]]
    fig = go.Figure([
        go.Scatter3d(x=bg["pc1"], y=bg["pc2"], z=bg["pc3"], mode="markers",
                     name="다른 향수",
                     marker=dict(size=2, color="#8a767c", opacity=0.25),
                     hoverinfo="skip"),
        go.Scatter3d(x=rec["pc1"], y=rec["pc2"], z=rec["pc3"], mode="markers",
                     name=f"추천 top-{top_n}",
                     marker=dict(size=6, color="#d64545"),
                     text=[f"{title_by_id[i]} (sim={s:.3f})"
                           for i, s in zip(rec_ids, sims[order])],
                     hoverinfo="text"),
        go.Scatter3d(x=inp["pc1"], y=inp["pc2"], z=inp["pc3"], mode="markers",
                     name="입력 향수",
                     marker=dict(size=9, color="#c9a66b"),
                     text=[row["title"]], hoverinfo="text"),
    ])
    fig.update_layout(
        height=600, margin=dict(l=0, r=0, t=30, b=0),
        title=f"{row['title']} 주변 3D 공간 (PCA pc1~pc3)",
        scene=dict(xaxis_title="pc1", yaxis_title="pc2", zaxis_title="pc3"),
    )
    fig.show()

recommend_3d("Tam Dao")
```

```python
# 셀 C: 클러스터 전체를 색으로 구분해서 보기 (발표용)
COLORS = ["#d64545", "#2a78d6", "#1baf7a", "#c9a66b", "#8e44ad"]

sample = coord.sample(n=6000, random_state=42)
sample_cluster = cluster_by_id.reindex(sample.index)

fig = go.Figure()
for c in sorted(sample_cluster.dropna().unique()):
    sub = sample[sample_cluster == c]
    fig.add_trace(go.Scatter3d(
        x=sub["pc1"], y=sub["pc2"], z=sub["pc3"], mode="markers",
        name=f"{int(c)}: {csummary.loc[int(c)]}",
        marker=dict(size=2, color=COLORS[int(c) % len(COLORS)], opacity=0.5),
        hoverinfo="skip",
    ))
fig.update_layout(height=700, margin=dict(l=0, r=0, t=30, b=0),
                  title="K-Means 군집 5개 (PCA 3D 투영, 6000개 샘플)",
                  legend=dict(itemsizing="constant"))
fig.show()
```

> 참고: 클러스터링 자체는 **accord 80차원 원본**에서 수행됐고, 여기 3D 좌표는 1,324차원 PCA의 앞 3축일 뿐이다. 즉 "군집을 나눈 공간"과 "그림을 그리는 공간"이 다르므로, 경계가 섞여 보이는 건 정상이다. (`plan.md`에도 동일한 해석이 기록되어 있음)

---

## 8. 트러블슈팅

| 증상 | 원인 / 해결 |
|---|---|
| `FileNotFoundError: features_pca80.csv` | `pca_80.py`를 안 돌림. 3장 5단계 실행 |
| `KeyError: 'season_label'` | `merge_season.py`를 돌림. **돌리면 안 되는 스크립트**(0-1절). clone부터 다시 |
| `MemoryError` (KNN 단계) | Colab 표준 런타임(12.7GB)이면 안 나야 정상. 나면 런타임 재시작 후 다른 노트북 탭 정리 |
| KNN이 10분 넘게 안 끝남 | `working_memory=64`가 남아있는 것. 3-3절 셀 실행 |
| `unknown class(es) ... will be ignored` 경고 폭탄 | 정상. 빈도 10회 미만 희귀 원료 제외 과정. `2>/dev/null`로 숨김 |
| 3D 뷰가 안 뜸 | ① `pca_80.py` 미실행 ② 5장 패치 미적용 ③ 브라우저 콘솔에서 Plotly CDN 차단 여부 확인 |
| 앱은 뜨는데 자동완성/추천이 안 됨 | `static_ui.html`을 직접 열었을 가능성. 반드시 `localhost:5055`(Flask 경유)로 접속 |
| 서버가 조용히 죽음 | 셀 8의 `proc.stdout.read()`로 로그 확인. 대개 CSV 누락 |
| 런타임 끊긴 뒤 파일 전부 사라짐 | Colab 정상 동작. 6-2절 Drive 캐싱 사용 |
| 추천 결과가 `plan.md` 수치와 다름 | 입력 데이터가 다른 것. `git clone`부터 다시 |

### 포트가 이미 점유된 경우

```python
!fuser -k 5055/tcp 2>/dev/null || true
```

### 서버 로그 실시간 확인

```python
# 셀 9
print(proc.stdout.read() if proc.poll() is not None else "서버 실행 중")
```

---

## 9. 최종 체크리스트

**준비**
- [ ] GitHub PAT 발급 (비공개 저장소, `Contents: Read-only`) — 또는 Drive/직접 업로드 방식 선택
- [x] ~~로컬 수정분(3D 시각화·임계값) 푸시~~ → 커밋 `80b715d`로 **완료됨**

**Colab 실행**
- [ ] 셀 1: clone (또는 Drive 마운트 / 업로드)
- [ ] 셀 2: 환경 확인 (RAM 12.7GB 나오는지)
- [ ] 셀 3: `working_memory=1024` 복원 — *방법 B/C로 받았을 때만 필요*
- [ ] 셀 4: 파이프라인 5단계 (10~20분)
- [ ] 셀 5: 검증 — **Tam Dao → Tam Dao Limited Edition, sim=0.917** 확인
- [ ] ~~셀 6~7: 코드 패치~~ — *clone으로 받았으면 불필요(5장)*
- [ ] 셀 8: Flask 기동 + 포트 포워딩
- [ ] 브라우저에서 "Tam Dao" 검색 → 추천 5개 + 3D 산점도 확인

**선택**
- [ ] 6-2절 Drive 캐싱 (재접속 대비)
- [ ] 7장 노트북 네이티브 시각화 (발표용)

---

## 부록. 로컬 ↔ Colab 차이 요약

| 항목 | 로컬 (Windows) | Colab |
|---|---|---|
| RAM | 6 GB (여유 0.3~0.6 GB) | 약 12.7 GB |
| `working_memory` | 64 (메모리 절약) | 1024 (기본 성능) |
| KNN 단계 소요 | 5분 이상 | 2~5분 |
| 파일 영속성 | 영구 | 런타임 종료 시 소멸 |
| 앱 접속 | `localhost:5055` 직접 | `serve_kernel_port_as_window` 경유 |
| 패키지 설치 | `pip install flask openpyxl` 필요했음 | 전부 기본 내장 |
| 데이터 확보 | xlsx 추출 또는 git pull | git clone 한 방 |

부록 표의 "로컬" 열은 이번 세션에서 실제로 측정한 값이다.
