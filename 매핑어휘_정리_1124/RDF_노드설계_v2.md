# #shop 지식그래프 RDF 노드 설계 v2 (어휘 확정 + 전국, 2026-12-04)

16종 데이터를 하나의 지식그래프(JSON-LD)로 만들 때 **누가 만들든(OpenRefine, AI, Python) 똑같은 결과가 나오게** 하는 규칙이에요.
컬럼별 자세한 판단은 `16종_컬럼_매핑어휘_정리_v5_어휘확정.xlsx`(O~S열, "RDF_노드설계(12-04)" 시트)에 있고, 이 문서는 그 요약이에요.
정제 단계(행 고르기, 새 칸 만들기)는 `GPT_정제_1204/GPT_정제규칙_v2_전국.md`(전국)와 `정제작업파일_1202/사용법_v2.md`를 따라요. 범위는 전국이에요(12/04).

---

## 1. 모든 파일 공통

| 항목 | 규칙 |
|---|---|
| Base IRI | `http://localhost:3333/` (모든 팀원 똑같이, 끝의 `/`까지) |
| 노드 주소 | Base IRI + 주소 칸 값. 예: `http://localhost:3333/dong/11110530` |
| 접두사 | `schema:` = `http://schema.org/` (https 아님) · `dcterms:` = `http://purl.org/dc/terms/` · `rdfs:` = `http://www.w3.org/2000/01/rdf-schema#` · `skos:` = `http://www.w3.org/2004/02/skos/core#` · `xsd:` = `http://www.w3.org/2001/XMLSchema#` · `koad:` = `http://vocab.datahub.kr/def/administrative-division/` · `kosh:` = `http://localhost:3333/kosh/` |
| kosh 주소 | 팀이 정할 때까지 **임시** `http://localhost:3333/kosh/`. 팀원 7~11번 파일이 이미 이 주소예요. 정하면 이 주소만 한꺼번에 바꿔요 |
| 시점 | 분기는 글자 `2026Q2` 모양, `dcterms:issued`, 형식 Text(Date 아님) |
| 숫자 | 개수 = `xsd:integer`, 금액·비율·임대료처럼 소수가 있는 값 = `xsd:decimal` |
| 이름 | 행정구역·역·장소 이름 = `rdfs:label`, 업종·업태 이름 = `skos:prefLabel`(코드는 `skos:notation`) |
| 관측 노드 | 숫자 값을 들고 있는 노드는 모두 타입 `schema:Observation` |
| 넣지 않는 것 | 전화번호(열지도 읽지도 않음), 인증키, 원본 좌표·도형(계산에만 씀), 가게 하나하나의 이름·주소 |
| 추정값 | KG에 넣지 않아요. 화면(UI)에서만 "추정"으로 보여 줘요 |
| 원본 | `data/raw/`는 고치지 않아요. 사본에서 작업해요 |

### 노드 종류와 타입

| 노드 | 주소 모양 | 타입 | 만드는 데이터 |
|---|---|---|---|
| 관측 | `obs/…` (데이터마다 아래 표) | `schema:Observation` | 1~4, 중대형·집합, 7, 9, 10, 11, 14, 15, 17 |
| R-ONE 장소 | `area/광화문`, `region/서울-도심`, `sido/11`, `nation/KR`(전국 행) | `schema:Place` | 1~4, 중대형·집합 (대상주소 칸) |
| 행정동 | `dong/{행안부 8자리}` | `schema:AdministrativeArea` | 6번 부속 |
| 시군구 | `sgg/{5자리}` | `schema:AdministrativeArea` | 6번 부속 |
| 시도 | `sido/{2자리}` | `schema:AdministrativeArea` | 6번 부속 |
| 상권-동 연결 | `link/{동코드8}_{상권}` | `kosh:AreaDongLink` | 6번 |
| 업종(상가정보) | `induty/{코드}` | `skos:Concept` | 8번 |
| 업종(서울 상권분석) | `svc/{코드}` | `skos:Concept` | 11·14번 |
| 업태(인허가) | `licbiz/{업태 이름}` | `skos:Concept` | 9·10번 |
| 업종(경기 카드) | `card/{코드}` | `skos:Concept` | 17번 |
| 역 | `station/{BLDN_ID}` | `schema:SubwayStation` | 16번 |
| 상가 유형 | `shoptype/소규모` · `shoptype/중대형` · `shoptype/집합` | (타입 없음) | 1~4, 중대형·집합 |

주소 칸 값에 빈칸·`/`가 있으면 `_`로 바꿔요(예: `licbiz/기타_휴게음식점`). `>`는 `-`(예: `region/서울-도심`).

---

## 2. 데이터별 노드

### 1~4번 R-ONE 소규모, 중대형·집합 (최해성)
관측 노드 = 관측값키 (예 `obs/rent-small/area-광화문_2026Q2`, 2번은 `obs/floor-small/area-고양시청_지하1층_2024Q3`)

| 속성 | 값 | 형식 |
|---|---|---|
| `rdf:type` | `schema:Observation` | |
| `dcterms:identifier` | STATBL_ID | Text |
| `dcterms:issued` | 분기 | Text |
| `schema:observationAbout` | 대상주소 | IRI |
| `schema:additionalType` | `"shoptype/" + 상가유형` | IRI (12/04 추가) |
| `schema:variableMeasured` | ITM_NM | Text |
| `schema:value` | DTA_VAL | xsd:decimal |
| `schema:unitText` | UI_NM | Text |
| `schema:floorLevel` | CLS_NM (2번만) | Text |

장소 노드 = 대상주소 → `rdf:type schema:Place`(12/04 추가), `rdfs:label` CLS_FULLNM (2번은 GRP_FULLNM).
대상주소: 전국 → `nation/KR`, 시도 평균 → `sido/` + 2026 시도 코드(서울 11 … 강원 51, 전북 52), **광주 `sido/29`·전남 `sido/46`은 옛 코드**(2026-07 경계는 둘을 `전남광주통합특별시` 12로 합쳤지만 R-ONE은 따로 내서, 한 주소에 넣으면 관측값키가 겹침. 옛 동과 같은 방식), 권역 → `region/…`, 상권 → `area/…`(상권 마지막 이름은 전국에서 겹치지 않음). `sido/29`·`sido/46`·`nation/KR`에는 6번 부속 노드가 없어요(장소 노드만).
2번: 값상태가 빈칸·0(지하 0 포함)인 행은 KG에 넣지 않아요(12/04). 화면에서 1층 × 0.264(지하)·0.459(2층) "추정".
안 넣는 칸: DTACYCLE_CD, GRP_ID·GRP_NM(2번 제외 GRP_FULLNM도), CLS_ID, CLS_NM(1·3·4), ITM_ID, ITM_FULLNM, WRTTIME_DESC.

### 6번 부속 행정동 경계 2026-07
| 노드 | 속성 | 값 | 형식 |
|---|---|---|---|
| 동 `dong/…` | `rdf:type` | `schema:AdministrativeArea` | |
| | `koad:divisionCode` | adm_cd2 (10자리) | Text |
| | `kosh:sgisCode` | adm_cd (통계청 8자리) | Text |
| | `koad:fullName` | adm_nm ("서울특별시 종로구 사직동") | Text |
| | `rdfs:label` | 동이름 ("사직동") | Text |
| | `schema:containedInPlace` | 시군구주소 | IRI |
| 시군구 `sgg/…` | `rdf:type` / `rdfs:label` / `schema:containedInPlace` | `schema:AdministrativeArea` / sggnm / 시도주소 | |
| 시도 `sido/…` | `rdf:type` / `rdfs:label` | `schema:AdministrativeArea` / sidonm | |

`koad:includesCity` 같은 koad 포함 관계는 쓰지 않아요. 계층은 `schema:containedInPlace`(아래 → 위) 하나로 이어요.

### 6번 상권-동 연결
연결 노드 `link/…` → `rdf:type kosh:AreaDongLink`, `kosh:linkDong` 동주소(IRI), `kosh:linkArea` 상권주소(IRI), `kosh:storeCountInArea` 점포수(xsd:integer).

### 7번 상가정보 (백승환)
관측 `obs/store/{동}_{소분류코드}` → `rdf:type schema:Observation`, `schema:observationAbout` 동주소, `schema:additionalType` 업종주소(`induty/…`), `kosh:storeCount` 점포수(xsd:integer), `dcterms:issued` "2026Q2".
확인(전국): 404,294개 관측, 동 3,558, 점포 2,772,484 (서울 554,092, 경기 672,680 …).

### 8번 상권업종코드 (백승환)
업종 노드(소·중·대분류 모두) → `rdf:type skos:Concept`, `skos:notation` 코드, `skos:prefLabel` 이름, `skos:broader` 상위 분류 주소(소 → 중, 중 → 대). 소분류 247개.

### 9·10번 휴게·일반음식점 인허가 (백승환)
- 원본: **9번 = GitHub main의 새 CSV(폐업 포함, `식품_휴게음식점.csv`)**, 10번 = `일반음식점_인허가_폐업포함.csv`. 파일 이름에 `20260630`이 붙은 옛 묶음은 쓰지 않아요.
- 전국 → 좌표 EPSG:5174 → 위경도 → 2026 행정동. 좌표가 없으면 7번 지번주소로 동 찾기(7번 동은 2026 경계로 고친 코드). 못 찾으면 셈에서 빠짐.
- 같은 관리번호는 한 번만 세요.
- 영업 중 = 영업상태명이 영업/정상. 최근 1년 허가 = 인허가일자가 2025-11-26~2026-11-25.
- 관측(영업 중) `obs/licrest/{동}_{업태}` (10번 `obs/licfood/…`) → `rdf:type schema:Observation`, `schema:observationAbout` 동주소, `schema:additionalType` 업태주소, `kosh:storeCount` 영업중수(xsd:integer).
- 관측(최근 1년) `obs/licrest-new/…` (10번 `obs/licfood-new/…`) → 같은 동·업태 + `kosh:openedStoreCount` 최근1년허가수(xsd:integer).
- 업태 노드 `licbiz/…` → `rdf:type skos:Concept`, `skos:prefLabel` 업태구분명 (12/04 추가).
- `dcterms:issued`는 파일 기준일을 승환님께 확인한 뒤 붙여요(지금은 안 붙임).
- 확인(전국): 9번 영업 중 합계 194,219 (업태 있는 동×업태 20,999), 최근 1년 허가가 1 이상인 곳 8,997 / 10번 영업 중 합계 669,038 (동×업태 43,238), 최근 1년 1 이상 14,629. (기준결과 `GPT_정제_1204/기준결과/`)

### 11·14·15번 서울시 상권분석서비스 (11번 백승환, 14·15번 조준영)
- 2026년 2분기(20262) 행만. 옛 동 코드 3개는 지우지 않고 `옛동_대응표`대로: 일원2동 11680740은 이름만 바뀐 동이라 개포3동(`dong/11680675`)에, 나뉜 용신 11230536·상일 11740520은 옛 동 노드에 그대로 달아요.
- 공통: 관측 → `rdf:type schema:Observation`, `schema:observationAbout` 동주소, `dcterms:issued` 분기.
- 11번 `obs/svcstore/{동}_{업종}_2026Q2` → `schema:additionalType` 업종주소(`svc/…`), `kosh:storeCount` 전체_점포_수, `kosh:franchiseStoreCount` 프랜차이즈_점포_수, `kosh:openedStoreCount` 개업_점포_수, `kosh:closedStoreCount` 폐업_점포_수 (모두 xsd:integer). 35,301개.
- 14번 `obs/sales/{동}_{업종}_2026Q2` → `schema:additionalType` 업종주소, `kosh:salesAmount` 당월_매출_금액(원, 분기 합계), `kosh:salesCount` 당월_매출_건수 (xsd:integer). 16,659개.
- 15번 `obs/foot/{동}_2026Q2` → `kosh:footTraffic` 총_유동인구_수, `kosh:time00to06FootTraffic`·`time06to11`·`time11to14`·`time14to17`·`time17to21`·`time21to24` (xsd:integer, 유동인구 지수=상대값). 425개.
- 업종 노드 `svc/…` → `rdf:type skos:Concept`, `skos:notation` 서비스_업종_코드, `skos:prefLabel` 서비스_업종_코드_명 (12/04: rdfs:label에서 바꿈).

### 12번 주민등록 인구 (조준영)
동 노드(동주소) → `koad:population` 계(xsd:integer). 2026 경계에 없는 코드 62행(출장소 등, 서울·경기는 4136025700·4136025800)은 뺌. 3,557개 동. 기준 2026-09-30은 동 노드에 붙이지 않고 데이터세트 목록에 적어요(12/04).

### 13번 사업체·종사자 2024 (조준영)
adm_cd(통계청)를 `행정동경계_2026`(6번 부속)의 adm_cd로 동코드8로 바꿈. 코드가 안 맞으면(2026 개편: 광주·전남 통합, 인천 구 개편, 화성 구 신설 등) 코드로 짝이 안 된 동끼리 같은 동 이름으로 연결(규칙서 4장). 동 노드 → `kosh:workerCount` tot_worker(xsd:integer). 그래도 못 찾은 11행은 `옛동_대응표`로(이름만 바뀐 6곳 → 새 동, 나뉘거나 합쳐진 5곳 → 옛 동 노드). 3,554행 모두 연결(코드 3,075, 이름 468, 대응표 11).

### 16번 역사마스터 (조준영)
역 노드 `station/{BLDN_ID}` → `rdf:type schema:SubwayStation`, `dcterms:identifier` BLDN_ID, `rdfs:label` BLDN_NM, `schema:containedInPlace` 역이 있는 동. 동 노드 → `kosh:nearStation` 역(반경 500m 원에 닿는 동). 수도권 전철 784역 모두(서울 401, 경기 268, 인천 98, 충남 11, 강원 6), 역세권 줄 2,623개.

### 17번 경기 카드매출 (백승환)
2026년 4·5·6월, TO(합계 줄) 뺀 행을 (동코드8, 업종코드)별로 더함. 관측 `obs/card/{동}_{업종}_2026Q2` → `rdf:type schema:Observation`, `schema:observationAbout` 동주소, `schema:additionalType` 업종주소(`card/…`), `kosh:cardSalesAmount` 매출금액(xsd:decimal), `dcterms:issued` "2026Q2". 업종 노드 `card/…` → `rdf:type skos:Concept`, `skos:notation` 업종코드. 34,999개. 안양 옛 코드 41171580·41171581은 이름만 바뀐 동이라 명학동·병목안동 주소에 붙여요.

### 옛 동 (`옛동_대응표`, 12/04)
원본에 남은 2026 경계 밖 동 13개를 행안부 주민등록 인구 월별 자료로 확인해 만든 표(`GPT_정제_1204/기준결과/옛동_대응표_정제결과.csv`).
- **이름만 바뀐 동**(일원2→개포3, 안양8→명학, 안양9→병목안, 박달1→박달, 박달2→호현, 양지면→양지읍, 대소면→대소읍): 구역이 같아서 11·13·14·15·17번 값을 새 동 주소에 붙여요. 옛 동 노드는 만들지 않아요.
- **나뉘거나 합쳐진 동**(용신 → 신설·용두, 상일 → 상일제1·2, 유림 → 유림1·2, 운서 → 운서1·2, 아라 → 아라1·2, 경주 중부 → 황오): 값은 옛 동 노드(`dong/옛코드`)에 그대로. 옛 동 노드 → `rdf:type schema:AdministrativeArea`, `rdfs:label` 옛동이름, `dcterms:isReplacedBy` 새 동(여럿이면 여러 개).
- 새 동으로 나누는 값은 화면에서 7번 점포 비율로 계산해 "나눈 값"으로 보여 줘요(KG에는 안 넣음).

---

## 3. kosh 용어 (우리 조가 정의)

| 용어 | 종류 | 붙는 노드 | 값 | 뜻 |
|---|---|---|---|---|
| `kosh:AreaDongLink` | Class | | | 상권과 행정동이 겹치는 한 쌍 |
| `kosh:sgisCode` | Datatype | 동 | xsd:string | 통계청 행정동 코드 8자리 |
| `kosh:linkDong` | Object | 연결 | 동 | 연결이 가리키는 행정동 |
| `kosh:linkArea` | Object | 연결 | 장소(상권) | 연결이 가리키는 상권 |
| `kosh:storeCountInArea` | Datatype | 연결 | xsd:integer | 그 동, 그 상권 안 7번 점포 수 |
| `kosh:storeCount` | Datatype | 관측 | xsd:integer | 점포 수 (7·9·10·11) |
| `kosh:franchiseStoreCount` | Datatype | 관측 | xsd:integer | 프랜차이즈 점포 수 (11) |
| `kosh:openedStoreCount` | Datatype | 관측 | xsd:integer | 새로 연 점포 수 (9·10 최근 1년 허가, 11 분기 개업) |
| `kosh:closedStoreCount` | Datatype | 관측 | xsd:integer | 분기 폐업 점포 수 (11) |
| `kosh:salesAmount` | Datatype | 관측 | xsd:integer | 서울 추정 매출 금액, 분기 합계 (14) |
| `kosh:salesCount` | Datatype | 관측 | xsd:integer | 서울 추정 매출 건수 (14) |
| `kosh:cardSalesAmount` | Datatype | 관측 | xsd:decimal | 경기 카드 매출 금액, 4~6월 합 (17) |
| `kosh:footTraffic` | Datatype | 관측 | xsd:integer | 하루 유동인구 지수 (15) |
| `kosh:time00to06FootTraffic` 외 5개 | Datatype | 관측 | xsd:integer | 시간대별 유동인구 지수 (15) |
| `kosh:workerCount` | Datatype | 동 | xsd:integer | 사업체 종사자 수 2024 (13) |
| `kosh:nearStation` | Object | 동 | 역 | 500m 역세권 역 (16) |

---

## 4. JSON-LD 모양 (1번 예)

```json
{
  "@id": "http://localhost:3333/obs/rent-small/area-광화문_2026Q2",
  "@type": "http://schema.org/Observation",
  "http://purl.org/dc/terms/identifier": "T248223134698125",
  "http://purl.org/dc/terms/issued": "2026Q2",
  "http://schema.org/observationAbout": { "@id": "http://localhost:3333/area/광화문" },
  "http://schema.org/additionalType": { "@id": "http://localhost:3333/shoptype/소규모" },
  "http://schema.org/variableMeasured": "임대료",
  "http://schema.org/value": { "@value": "92.4356985120233", "@type": "http://www.w3.org/2001/XMLSchema#decimal" },
  "http://schema.org/unitText": "천원/㎡"
}
```

RDF Transform으로 내보낸 파일은 맨 위에 `"@id": "http://localhost:3333"`가 붙어서 내용이 이름 있는 그래프에 들어가요. 합칠 때는 데이터셋(quads)으로 읽어요(rdflib `Dataset().parse(...)`).

## 5. 확인할 것 (만든 사람이 직접)
1. 관측 수가 위 숫자와 같은지(`python GPT_정제_1204/검증_스크립트.py <폴더>`).
2. 모든 `schema:observationAbout` 대상이 6번 부속 동 노드(또는 옛 동, 1~4번은 장소 노드)에 있는지.
3. 접두사 주소가 1장 표와 한 글자도 다르지 않은지(특히 `http://schema.org/`, `kosh`).
4. 숫자 값에 xsd 형식이 붙었는지, 시점이 `2026Q2` 모양인지.
5. 전화번호·좌표·가게 이름이 들어가지 않았는지.

## 변경 내역
- v2 (2026-12-04): 범위를 전국으로. 같은 날 낮: 옛동_대응표 추가(옛 동 → 새 동 `dcterms:isReplacedBy`, 이름만 바뀐 동은 새 동 주소로). R-ONE `nation/KR`(전국 행), 시도 평균 → 2026 시도 코드(광주 29·전남 46 옛 코드), 13번 이름 연결 규칙 일반화, 7·9·10·12·13·16번 확인 숫자를 전국으로. v1 파일은 그대로 남김.
- v1 (2026-12-04): 처음 만듦. v5 엑셀과 같은 내용. 12/04 새로 정한 것: 노드 타입, 상가유형(`shoptype/`), 업종 이름표를 `skos:prefLabel`로 통일, 12번 동 노드에서 `dcterms:issued` 뺌, 13번 `kosh:workerCount`, 17번 `kosh:cardSalesAmount`, kosh 임시 주소 `http://localhost:3333/kosh/`.
