# 중간발표 지식그래프 프로토타입 (middle-term 브랜치)

실제 정제 데이터를 RDF/XML → rdflib 트리플 → graph.json(교재 11장 §5.3 형식) → d3 화면으로 만든 결과예요.
처음에는 마포구만 만들었고(아래 숫자), 11/05 4차에 **같은 코드로 서울 25개 구를 구마다 하나씩** 만들어 #shop 지도 화면에 넣었어요.
**실행·사용 방법은 [사용방법.md](사용방법.md)를 먼저 보세요.**
자세한 설명(노드 주소 규칙, 어휘, 검사 결과, "연결로 알게 된 것" 후보, 새 개념 설명)은 [README_설명.md](README_설명.md)에 있어요.

- 지금 들어 있는 데이터셋: **1~16번 전부** (12~16번 조준영 담당분은 노트북 정제본에서 마포구만 뽑아 넣음)
- 범위: 업종 카페·한식, 데이터셋마다 가장 최근 시점
  - 마포구 (발표·과제용 기본 그래프): RDF/XML 18개 파일 · 트리플 151,184개 · graph.json 노드 8,516개 · 선 21,262개
  - 서울 25개 구 (지도 화면용): 구마다 graph.json 하나, 행정동 427곳, 트리플 구별 합계 2,690,089개 (`web/seoul/`, [README_설명.md](README_설명.md) 12장)

## 바로 확인하기

| 보고 싶은 것 | 여는 방법 |
|---|---|
| **#shop 지도 화면** (제안서 예상 구현안 모양, 서울 25개 구, 데이터는 지식그래프) | `web/run_shop.bat` 더블클릭 → `http://localhost:8770/shop.html` (카카오 키 파일 필요, [사용방법.md](사용방법.md) 2장) |
| 그래프 화면 (마포구) | `web/prototype_standalone.html` 더블클릭 (인터넷 연결 필요: d3·글꼴을 CDN에서 받음) |
| 그래프 화면 (다른 구) | 서버를 켜고 `http://localhost:8770/index.html?g=seoul/11680.json` (끝 5자리 = 구 코드, 지도 화면의 지식그래프 탭도 같음) |
| 교재 15장 방식 화면 | `web` 폴더에서 cmd로 `python -m http.server 8000` → 브라우저에서 `http://localhost:8000` |
| 5장 RDF/XML | `rdfxml/*.rdf` (데이터셋별 파일, 맨 위 주석에 담당자) |
| 트리플 (Turtle) | `kg/instances.ttl` |
| 팀 임시 용어 정의 | `kg/team-XX_terms.ttl` (팀 번호가 없어 `team-XX` 자리표시) |
| 숫자 요약 | `kg/build_stats.json` |

화면에서: 서교동(네모)이나 홍대/합정(초록 원)을 눌러 보세요. 오른쪽에 속성·출처·연결 집계가 나오고, 두 번 누르면 이웃이 펼쳐져요.

## 폴더

```
midterm/
├─ README.md                 이 파일
├─ 사용방법.md               실행·화면 사용법 (팀원용)
├─ README_설명.md            전체 설명
├─ web/                      shop.html(#shop 지도 화면), run_shop.bat(실행), graph.json, kg_geometry.json(상권 경계), index.html(교재 15장 방식), prototype_standalone.html(더블클릭용)
│  └─ seoul/                 서울판: 구코드.json 25개(구별 graph.json), dongs.json(서울 행정동 요약), geometry.json(상권 경계), build_report.json
├─ kg/                       instances.ttl, team-XX_terms.ttl, build_stats.json, 행정동-법정동 조합표
├─ rdfxml/                   00_datasets ~ 16_stations (.rdf 18개)
├─ input/                    마포구만 고른 정제 행 (값은 6장 정제본 그대로)
├─ src/
│  ├─ prepare_inputs.py      1단계: 정제본(data/clean) → input/ (마포구만)
│  ├─ build_mapo_graph.py    2단계: input/ → RDF/XML → 트리플 → graph.json → 화면 파일 (--sgg 구코드 로 다른 구도)
│  ├─ prepare_seoul.py       서울판 1단계: 정제본 → input_seoul/구코드/ (GitHub에 안 올림, 301MB)
│  └─ build_seoul.py         서울판 2단계: 구마다 build_mapo_graph.py → seoul_build/ (안 올림) → web/seoul/
└─ 노트북용/
   └─ extract_mapo_12_16.py  12~16번 정제본에서 마포구만 뽑아 mapo_12_16.zip 만들기
```

## 다시 만들기

필요한 것: Python 3, `pip install pandas rdflib shapely pyproj`

```
cd midterm
python src/build_mapo_graph.py
```

- `input/`이 이미 들어 있어서 위 한 줄이면 rdfxml/, kg/, web/이 다시 만들어져요.
- 업종(`FOCUS`), 팀 번호(`TEAM_NO`), schema 주소(`SCHEMA_NS`)는 `src/build_mapo_graph.py` 맨 위에서 한 줄씩 바꿔요.
- `input/`부터 새로 만들려면 6장 정제본 폴더가 필요해요: `python src/prepare_inputs.py <data/clean 경로> [mapo_12_16.zip]`
  - 6장 정제 코드(week5/cleaning)는 `claude/project-thread-uyke8h` 브랜치에 있어요.
- 서울판 (`web/seoul/`)은 두 줄이에요. 정제본·서울 12~16번 zip·법정동 코드 zip이 필요해서 노트북에서 돌려요.
  ```
  python src/prepare_seoul.py <data/clean 경로> <seoul_12_16.zip> <bjd_code_full.zip>
  python src/build_seoul.py
  ```
  - 중간 결과 `input_seoul/`(301MB), `seoul_build/`(460MB, 구마다 RDF/XML·트리플)는 커서 `.gitignore`에 넣었어요. 위 두 줄로 언제든 다시 생겨요.

## 알아 둘 것

- 행정동↔법정동 선(`sfIntersects`)은 행안부 공식 대응표가 아니라 7번 상가정보에 두 코드가 같이 적힌 조합 기준이에요 (`kg/admindong_legaldong_pairs_from_7.csv`).
- 카카오 키(`web/kakao_key.js`)는 `.gitignore`에 있어서 GitHub에 올라가지 않아요.
- 서울판에서 알게 된 데이터 문제(동 개편으로 이름·코드가 다른 동 3곳, 부동산원 조사가 없는 상권 13곳)는 [README_설명.md](README_설명.md) 12-5에 있어요.
- 9·10번 인허가는 백승환 GitHub 영업 중 파일 기준이에요. 파일 이름의 날짜(20260630)를 기준일로 쓰지 않았어요.
- 담당: 1~6번 최해성, 7~11번 백승환, 12~16번 조준영.
