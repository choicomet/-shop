# 추가 원본 (2026-12-01 수집, 최해성 담당)

`rone_중대형_집합_raw.zip` = 한국부동산원 R-ONE 중대형·집합 상가 원본 8개 (전국, 수집 그대로, 고치지 않음).
릴리스 `data-raw-20261114`보다 뒤에 받아서 여기에 올려요. 저장소의 `data/raw/`에 풀어서 쓰세요.

| 파일 | 내용 |
|---|---|
| `rone_rent_mid_raw.csv` / `rone_rent_coll_raw.csv` | 중대형 / 집합 임대료 |
| `rone_floor_mid_raw.csv` / `rone_floor_coll_raw.csv` | 중대형 / 집합 층별 임대료(효용비율 포함) |
| `rone_vacancy_mid_raw.csv` / `rone_vacancy_coll_raw.csv` | 중대형 / 집합 공실률 |
| `rone_convrate_mid_raw.csv` / `rone_convrate_coll_raw.csv` | 중대형 / 집합 전환율 |

여러 표(STATBL_ID)가 섞여 있어요. 쓰는 표 번호는 `정제작업파일_1202/중대형_*.json`·`집합_*.json` 첫 단계에 있어요(2024Q3~2026Q2 표, 2026Q3 새 표는 안 씀).
zip sha256: `02185e0f1be9541f2e4b84bdfddcd13c2e27d46b3799f221cc2f61e5b4a60bd7`
