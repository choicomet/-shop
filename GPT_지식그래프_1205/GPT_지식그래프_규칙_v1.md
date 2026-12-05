# GPT 지식그래프 규칙 v1 (2026-12-05, Claude 작성)

정제가 끝난 전국 16종 JSON-LD(`data/clean/gpt/`, 42개 파일, Claude 검증 통과)를 **수업 최종 제출물 모양의 지식그래프**로 묶는 규칙이에요.
GPT/Codex가 이 문서대로 만들고, Claude가 `검증_KG.py`로 확인해요. 근거는 교재 10장(온톨로지)·11장(인스턴스·링크·품질 점검)·12장(SPARQL·트리플스토어)·15장(웹)이에요.

**가장 중요한 원칙 세 가지**
1. 정제 JSON-LD의 트리플은 **하나도 바꾸거나 빼지 않아요.** IRI도 그대로(`http://localhost:3333/...`). 새로 더하는 건 이 문서가 정한 것뿐이에요(온톨로지, 출처 `prov:wasDerivedFrom`, 상가유형 분류 3개, 데이터셋 노드).
2. 없는 값을 채우거나 추정하지 않아요. 이름·주소·라이선스도 지어내지 않아요(교재: "AI가 없는 어휘를 지어내는 것이 가장 위험").
3. 전화번호는 읽지 않아요. 키·비밀번호는 어디에도 쓰지 않아요.

---

## 0. 이 폴더에 있는 것

| 파일 | 뜻 |
|---|---|
| `GPT_지식그래프_규칙_v1.md` | 이 문서 |
| `kgo_hub_교재발췌.ttl` | 수업 허브 온톨로지 kgo. 강의 공유 저장소 원본(`kg/kgo_hub.ttl`)이 우리에게 없어서 **교재 10장 §2.4 발췌 그대로 + 교재 표에 나온 나머지 어휘**로 다시 적은 판. `kg/kgo_hub.ttl`로 **그대로 복사**해서 써요(고치지 않음). 원본을 받으면 그걸로 바꿔요 |
| `datasets_team_원본.ttl` | 10/16에 만든 팀 데이터셋 카탈로그(16개, 브랜치 `claude/project-thread-uyke8h`의 `data/datasets_team.ttl`) 복사본 |
| `검증_KG.py` | 결과 검증. Claude가 돌려요(Python 3.9+, pyoxigraph 0.5+, rdflib 필요) |

## 1. 입력

- `data/clean/gpt/*.jsonld` 42개 (1~4번, 중대형·집합 각 4개, 6부속, 6번, 7번 시도별 16개, 8~15번, 16번 2개, 17번, 옛동_대응표).
- 42개를 합치면 서로 다른 트리플 **3,597,540개**예요. 파일별 합(3,603,621)보다 적은 건 같은 동·시군구 노드가 여러 파일에 있어서 같은 IRI끼리 하나로 합쳐지기 때문이에요(교재 10장: "같은 IRI는 자동으로 같은 노드" — 이게 연결이에요).
- JSON-LD 읽기: rdflib(아무 버전)이나 pyoxigraph 0.5+(Python 3.9+). base IRI는 `http://localhost:3333/`.

## 2. 만들 것 (저장소 루트 기준, 교재 15장 폴더 구조)

| 경로 | 내용 | 장 |
|---|---|---|
| `kg/kgo_hub.ttl` | 허브. `GPT_지식그래프_1205/kgo_hub_교재발췌.ttl` 그대로 복사 | 10 |
| `kg/ontology.ttl` | 팀 온톨로지(4장) | 10 (P8) |
| `kg/validate_ontology.py` | 교재 실습 10-3의 온톨로지 검증(C1~C5). 교재 원문은 저장소에 없으니 7-1의 설명대로 직접 짜요(`검증_KG.py` 2절과 같은 검사). 결과 오류 0건 | 10 |
| `kg/categories.ttl` | 상가유형 분류 3개(4장 끝) | 10 |
| `kg/datasets.ttl` | 데이터셋 노드(5장) | 4·11 |
| `kg/instances/<정제 파일 이름>.ttl` | 42개. 정제 JSON-LD 하나당 Turtle 하나(6장) | 11 (P9) |
| `kg/links.ttl` | 계산으로 만든 연결(6장) | 11 (P9) |
| `kg/build_kg.py` | 위 instances·links·categories·datasets를 만드는 코드(재실행하면 같은 결과) | 11 |
| `kg/load_kg.py` | Oxigraph 디스크 저장소 `kg/oxigraph_db/`에 전부 넣기(7장) | 12 |
| `kg/serve_sparql.py` | `http://localhost:7878/sparql` 엔드포인트(7장) | 12 |
| `kg/quality_check.py` → `docs/kg_quality_report.md` | 품질 점검 Q1~Q6 + 통계(8장) | 11 |
| `kg/prefixes.sparql`, `kg/queries.sparql`, `docs/queries_check.md` | 질의 10개와 pandas 대조(9장) — **2차** | 12 (P10) |
| `kg/build_graph_json.py`, `web/graph.json`, `web/index.html` | 웹(10장) — **3차** | 11·15 (P13) |
| `.gitignore` | `kg/oxigraph_db/` 한 줄 추가(DB 폴더는 커밋하지 않음) | |

- 작업 기록은 `data/clean/gpt/코드/` 대신 `kg/작업기록.md`에 적어요.
- **파일 하나가 100MB를 넘으면 안 돼요**(GitHub 한도). 이 규칙대로 하면 가장 큰 파일이 약 21MB예요.

## 3. 바꾸지 않는 것

- `data/clean/gpt/`, `GPT_정제_1204/`, `GPT_지식그래프_1205/`, `매핑어휘_정리_1124/`, `정제작업파일_1202/`, `data/raw_추가_1201/`는 읽기만 해요.
- instances·links에는 정제 트리플 + 6장의 `prov:wasDerivedFrom`만 들어가요. 라벨 보충, 값 형식 바꾸기, 새 관계 추가 모두 하지 않아요.

## 4. 온톨로지 `kg/ontology.ttl`

교재 10장 실습 10-3 양식(헤더 → 클래스 → 프로퍼티 → 정렬 문장)을 따라요. 접두어:

```
@prefix kgo:    <https://example.ac.kr/kg/2026/ontology#> .
@prefix kosh:   <http://localhost:3333/kosh/> .
@prefix schema: <http://schema.org/> .            # 우리 데이터가 쓰는 주소(http). 교재 예시의 https 아님
@prefix koad:   <http://vocab.datahub.kr/def/administrative-division/> .
@prefix skos: <http://www.w3.org/2004/02/skos/core#> .  @prefix dcterms: <http://purl.org/dc/terms/> .
@prefix rdf: … rdfs: … owl: … xsd: …
```

**팀 네임스페이스**: 교재는 `https://example.ac.kr/kg/2026/ontology/team-NN#` 모양을 권해요. 우리는 팀 번호가 아직 없고, 12/02에 팀이 정한 `http://localhost:3333/` 주소를 정제 결과 전체가 이미 쓰고 있어서 **`kosh:` = `http://localhost:3333/kosh/`를 그대로** 써요. 팀 번호가 정해지면 이 주소만 한 번에 바꾸면 돼요.

### 4-1. 헤더

```
<http://localhost:3333/kosh> a owl:Ontology ;
  owl:imports <https://example.ac.kr/kg/2026/ontology> ;
  rdfs:label "#shop 상권 분석 온톨로지 v1"@ko ;
  rdfs:comment "T4 지역경제. 전국 16종 공공데이터 정제 결과(2026-12-04)의 용어 정의와 허브 kgo 연결."@ko ;
  owl:versionInfo "1.0.0" .
```

### 4-2. 허브에 잇는 문장 (10개, 이대로)

우리 데이터는 표준 어휘(schema.org 등)를 쓰므로, 교재 규칙 (2) "표준 어휘 재사용" + "남의 네임스페이스 용어에 정렬 문장을 써도 된다"(교재 10장 `schema:name rdfs:subPropertyOf rdfs:label` 예)를 따라 **표준 어휘를 허브 아래에 매달아요.** 이렇게 하면 `?s a/rdfs:subClassOf* kgo:Place` 같은 다른 팀 질의에 우리 데이터가 잡혀요.

| 문장 | 왜 |
|---|---|
| `schema:Observation rdfs:subClassOf kgo:Observation .` | 관측 673,332개가 허브 관측이 됨 |
| `schema:Place rdfs:subClassOf kgo:Place .` | R-ONE 상권·권역·시도평균·전국 |
| `schema:AdministrativeArea rdfs:subClassOf kgo:AdministrativeArea .` | 동·시군구·시도 |
| `schema:SubwayStation rdfs:subClassOf schema:Place .` | 역 → kgo:Place까지 이어짐 |
| `kosh:AreaDongLink rdfs:subClassOf kgo:Observation .` | 상권-동 연결 노드는 "그 동, 그 상권 안 점포 수"를 담은 관측(교재 11장: 관계에 값이 붙으면 관측 노드로 승격) |
| `schema:observationAbout rdfs:subPropertyOf kgo:observedAt .` | 관측 대상 |
| `schema:additionalType rdfs:subPropertyOf kgo:hasCategory .` | 업종·업태·상가유형 분류. 대상은 모두 skos:Concept라 kgo:Category로 추론돼도 맞음 |
| `schema:containedInPlace rdfs:subPropertyOf kgo:locatedIn .` | 동→시군구→시도, 역→동. 대상이 전부 행정구역임을 확인함(Claude, 12/05) |
| `kosh:linkDong rdfs:subPropertyOf kgo:observedAt .` | 연결 노드가 가리키는 동 |
| `kosh:linkArea rdfs:subPropertyOf kgo:observedAt .` | 연결 노드가 가리키는 상권 |

**쓰면 안 되는 문장** (교재 10장 "domain은 하위 프로퍼티에도 상속돼 틀린 타입을 조용히 만든다"):

| 쓰면 안 됨 | 이유 |
|---|---|
| `kosh:nearStation rdfs:subPropertyOf kgo:nearby` | kgo:nearby의 domain이 kgo:Place라서 동(행정구역)이 장소로 추론됨 |
| `koad:divisionCode rdfs:subPropertyOf kgo:areaCode` | kgo:areaCode는 법정동코드 10자리. 우리 값은 행정동코드라 뜻이 다름 |
| `skos:Concept rdfs:subClassOf kgo:Category` | 허브는 반대 방향(kgo:Category ⊂ skos:Concept)만 선언. 세상의 모든 SKOS 개념을 허브 분류로 만들게 됨 |

### 4-3. kosh 용어 (클래스 1개 + 프로퍼티 20개, 이 표 그대로)

모든 용어에 `rdfs:label "…"@ko`와 `rdfs:comment "…"@ko`(어느 데이터의 어느 칸에서 왔는지 + 단위)를 붙여요. 뜻·단위는 `매핑어휘_정리_1124/RDF_노드설계_v2.md` 표와 `GPT_정제_1204/GPT_정제규칙_v2_전국.md` 9장을 그대로 옮겨요.

| 용어 | 종류 | domain | range | 상위(허브) | 출처 칸 |
|---|---|---|---|---|---|
| `kosh:AreaDongLink` | rdfs:Class | | | kgo:Observation (4-2) | 6번 상권-동 연결 |
| `kosh:linkDong` | rdf:Property | kosh:AreaDongLink | schema:AdministrativeArea | kgo:observedAt | 6번 동주소 |
| `kosh:linkArea` | rdf:Property | kosh:AreaDongLink | schema:Place | kgo:observedAt | 6번 상권주소 |
| `kosh:storeCountInArea` | rdf:Property | kosh:AreaDongLink | xsd:integer | 없음 | 6번 그 동·그 상권 안 7번 점포 수 |
| `kosh:storeCount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 7번 점포수, 9·10번 영업중수, 11번 전체_점포_수 |
| `kosh:franchiseStoreCount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 11번 프랜차이즈_점포_수 |
| `kosh:openedStoreCount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 9·10번 최근1년허가수(2025-11-26~2026-11-25), 11번 개업_점포_수 |
| `kosh:closedStoreCount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 11번 폐업_점포_수 |
| `kosh:salesAmount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 14번 당월_매출_금액(원, 분기 3개월 합) |
| `kosh:salesCount` | rdf:Property | schema:Observation | xsd:integer | 없음 | 14번 당월_매출_건수 |
| `kosh:cardSalesAmount` | rdf:Property | schema:Observation | xsd:decimal | 없음 | 17번 매출금액(원, 4~6월 합, 일부 표본) |
| `kosh:footTraffic` | rdf:Property | schema:Observation | xsd:integer | 없음 | 15번 총_유동인구_수(공식 단위 없음, 상대 지수) |
| `kosh:time00to06FootTraffic` | rdf:Property | schema:Observation | xsd:integer | 없음 | 15번 시간대_00_06 (지수) |
| `kosh:time06to11FootTraffic` | 〃 | 〃 | 〃 | 없음 | 15번 시간대_06_11 |
| `kosh:time11to14FootTraffic` | 〃 | 〃 | 〃 | 없음 | 15번 시간대_11_14 |
| `kosh:time14to17FootTraffic` | 〃 | 〃 | 〃 | 없음 | 15번 시간대_14_17 |
| `kosh:time17to21FootTraffic` | 〃 | 〃 | 〃 | 없음 | 15번 시간대_17_21 |
| `kosh:time21to24FootTraffic` | 〃 | 〃 | 〃 | 없음 | 15번 시간대_21_24 |
| `kosh:workerCount` | rdf:Property | schema:AdministrativeArea | xsd:integer | 없음 | 13번 tot_worker(2024 종사자 수) |
| `kosh:sgisCode` | rdf:Property | schema:AdministrativeArea | xsd:string | 없음 | 6부속 adm_cd(통계청 행정동 코드) |
| `kosh:nearStation` | rdf:Property | schema:AdministrativeArea | schema:SubwayStation | 없음(4-2 표) | 16번 500m 역세권 |

- "상위 없음" 18개는 교재 검증의 **C3 경고**로 나와요. 교재 기준 통과 조건은 "경고마다 왜 허브에 안 이었는지 comment에 적기"예요. comment 끝에 `허브에 대응 프로퍼티가 없어 팀 고유로 정의.`(nearStation은 `kgo:nearby의 domain이 kgo:Place라 동이 장소로 추론되므로 잇지 않음.`)를 붙여요.
- 표에 없는 kosh 용어는 만들지 않아요. 표에 없는 kgo 용어(예: kgo:hasName)도 쓰지 않아요.
- schema·dcterms·skos·koad·rdfs 용어는 표준 어휘라 다시 정의하지 않아요(교재 규칙 (2)).

### 4-4. 상가유형 분류 `kg/categories.ttl`

1~4번·중대형·집합 관측의 `schema:additionalType`이 가리키는 `shoptype/…` 3개에 타입·이름이 없어요(정제 때 "타입 없음"으로 정함). 품질 점검 Q2에 걸리므로 여기서만 더해요. 이 파일에는 이 6트리플만 있어요.

```
<http://localhost:3333/shoptype/소규모> a skos:Concept ; skos:prefLabel "소규모 상가"@ko .
<http://localhost:3333/shoptype/중대형> a skos:Concept ; skos:prefLabel "중대형 상가"@ko .
<http://localhost:3333/shoptype/집합>   a skos:Concept ; skos:prefLabel "집합 상가"@ko .
```

## 5. 출처: `kg/datasets.ttl`과 `prov:wasDerivedFrom`

교재 10·11장: "모든 인스턴스에 prov:wasDerivedFrom으로 kgd 데이터셋 노드를 연결한다(필수)". 데이터셋 주소는 팀 카탈로그와 같은 `dset: = https://example.ac.kr/kg/2026/dataset/`.

### 5-1. `kg/datasets.ttl`

1. `GPT_지식그래프_1205/datasets_team_원본.ttl`의 문장 **전부 그대로**(dset:1~16, 5번은 안 쓰지만 카탈로그라 둠).
2. 새 노드 4개를 더해요. 모두 `a kgo:Dataset`, `dct:title` 필수. **`dct:license`·`dct:source`는 아래에 적힌 것만** 넣어요(자동 추정 금지 규칙).

| 노드 | dct:title | dct:publisher | dct:source | dct:license | 그 밖에 |
|---|---|---|---|---|---|
| `dset:rone-mid` | `한국부동산원 상업용부동산 임대동향조사 중대형 상가 (임대료·층별 임대료·공실률·전환율)` | 한국부동산원 | dset:1과 같은 R-ONE 주소 | dset:1과 같은 문장(같은 R-ONE 서비스) | `dct:identifier`에 쓴 표 번호(`정제작업파일_1202/중대형_*.json` 첫 단계의 STATBL_ID들), `dct:issued "2026-12-01"^^xsd:date`(수집일) |
| `dset:rone-coll` | `한국부동산원 상업용부동산 임대동향조사 집합 상가 (임대료·층별 임대료·공실률·전환율)` | 한국부동산원 | 〃 | 〃 | `집합_*.json`의 STATBL_ID들, 수집일 2026-12-01 |
| `dset:17` | `경기도_데이터분석 카드매출 행정동 집계` | 경기도 | `https://www.data.go.kr/data/15151650/fileData.do` | 넣지 않음(확인 전) | |
| `dset:admdong-2026` | `행정동 경계 HangJeongDong_ver20260701.geojson` | 넣지 않음 | 넣지 않음 | 넣지 않음 | `dct:description "2026-07 기준 전국 3,558개 행정동 경계. 출처·라이선스는 팀 확인 후 기입"@ko` |

### 5-2. 정제 파일 → 데이터셋 (이 표 그대로)

| 정제 파일 | prov:wasDerivedFrom |
|---|---|
| `1번_…`~`4번_…`, `8번`~`17번` (16번 두 파일 포함) | 파일 이름 앞 번호 `dset:N` |
| `7번_상가정보_…` (16개) | `dset:7` |
| `중대형_…` (4개) | `dset:rone-mid` |
| `집합_…` (4개) | `dset:rone-coll` |
| `6부속_행정동경계` | `dset:admdong-2026` |
| `6번_상권동연결` | `dset:6` **와** `dset:7` 둘 다 (상권 경계는 6번, 점포 수는 7번) |
| `옛동_대응표` | `dset:12` (주민등록 인구 월별 자료로 확인한 표) |

### 5-3. 붙이는 방법

- 정제 파일 하나에서 **주어(subject)로 나오는 IRI마다** 위 표의 데이터셋을 `prov:wasDerivedFrom`으로 붙여요. 관측 노드, 장소·동·역·분류 노드, 연결 노드 모두요.
- 같은 동 노드가 여러 파일에서 주어로 나오면(예: 6부속에서 이름, 12번에서 인구, 13번에서 종사자) 데이터셋도 여러 개 붙어요. 맞는 거예요.
- 그 트리플은 그 정제 파일의 Turtle(`kg/instances/<이름>.ttl`)에 넣어요. 주어가 `link/…`인 것만 `kg/links.ttl`에 넣어요.
- 결과: `prov:wasDerivedFrom` **690,369개**.

## 6. instances와 links 나누기

교재 11장: "인스턴스는 데이터에서 나온 사실이고, 링크는 우리가 계산해 낸 추정이다. 두 가지를 한 파일에 섞으면 되돌릴 수 없다."

**`kg/links.ttl`에 넣는 것** (모든 정제 파일에서 모아 한 파일로):
1. 주어가 `http://localhost:3333/link/`로 시작하는 트리플 전부 (6번 상권-동 연결 노드 1,056개: 타입, linkDong, linkArea, storeCountInArea — 점포 위치로 계산한 연결)
2. 술어가 `kosh:nearStation`인 트리플 전부 (16번 500m 원으로 계산한 역세권, 2,623개)
3. 술어가 `dcterms:isReplacedBy`인 트리플 전부 (옛동_대응표, 인구 숫자로 판단한 옛 동 → 새 동, 11개)
4. 1의 주어에 붙는 `prov:wasDerivedFrom`
→ 합계 **8,970 트리플**.

**`kg/instances/<정제 파일 이름>.ttl`** (42개): 그 정제 파일의 트리플 중 위 1~3이 아닌 것 전부 + 5-3의 prov. 예: `7번_상가정보_동업종점포수_서울특별시.jsonld` → `kg/instances/7번_상가정보_동업종점포수_서울특별시.ttl`. 교재는 `kg/instances.ttl` 한 파일이지만 전부 합치면 약 240MB라 GitHub 100MB 한도 때문에 나눠요(README에 이유를 적어요).

- Turtle로 쓸 때 접두어(schema, kosh, dcterms, skos, xsd, rdfs, koad, prov, dset)를 붙이면 파일이 작아져요.
- 결과(서로 다른 트리플): instances 합 4,278,939 + links 8,970 + categories 6 = **4,287,915**.

## 7. 그래프 DB(Oxigraph) 넣기와 엔드포인트

**확인 결과 (Claude, 12/05)**: 정제 42개 파일을 Oxigraph에 전부 넣어 봤어요. 43초에 3,597,540 트리플, 디스크 465MB. 숫자 값은 모두 `xsd:integer`·`xsd:decimal` 형식이라 FILTER·합계가 그대로 돼요. "마포구 동별 카페 점포 수 + 인구"(2홉) 0.1초, "동 → 상권 연결 → 상권 임대료"(3홉) 0.01초. 출처·분류·온톨로지를 더한 전체(약 429만 트리플)는 약 17초에 들어가요. **문제없어요.** 다만:

- rdflib(메모리)에 전부 올리면 수 GB 메모리와 몇 분이 걸려요 → 전체 질의는 **Oxigraph**로 해요(교재 12장 §2.4 표: "트리플스토어는 한 번 적재 후 유지, 전용 인덱스"). rdflib은 온톨로지 검증처럼 작은 파일에만 써요.
- pyoxigraph 버전: Python 3.9 이상이면 최신(0.5.x), Python 3.8이면 0.4.11. Turtle 적재는 둘 다 돼요(JSON-LD를 직접 읽는 건 0.5부터라 build_kg.py에서 JSON-LD는 rdflib으로 읽어도 돼요).
- `kg/oxigraph_db/` 폴더는 커밋하지 않아요(`.gitignore`). 누구나 `python kg/load_kg.py`로 다시 만들 수 있어야 해요.

`kg/load_kg.py`: `ox.Store("kg/oxigraph_db")`(디스크)에 `kgo_hub.ttl, ontology.ttl, categories.ttl, datasets.ttl, instances/*.ttl, links.ttl` 순서로 `bulk_load`. 이미 있으면 지우고 새로. 끝에 전체 트리플 수와 `SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a/rdfs:subClassOf* kgo:Place }` 결과를 출력.

`kg/serve_sparql.py` (교재 12장 §2.4와 같은 동작, 원문 없이 이 설명대로): Flask 앱 하나. `ox.Store.read_only("kg/oxigraph_db")`로 열고, 주소 `/sparql`이 GET·POST 둘 다 받아 요청 값 `query`(SPARQL 1.1 Protocol 규약)를 실행해 결과를 `QueryResultsFormat.JSON`으로 직렬화, mimetype `application/sparql-results+json`으로 돌려줌. 포트 7878. 확인: SPARQLWrapper(또는 requests)로 `http://localhost:7878/sparql`에 `SELECT (COUNT(*) AS ?n) WHERE {?s ?p ?o}`를 보내 4,287,915 + 온톨로지 등 숫자가 나오는지 작업기록에 적기. 키·비밀번호 없음.

### 7-1. `kg/validate_ontology.py`가 하는 일 (교재 실습 10-3)
rdflib으로 `kg/kgo_hub.ttl`(허브)과 `kg/ontology.ttl`(팀)을 읽어 합친 뒤 다섯 가지를 세고, "허브 N / 팀 N 트리플, 클래스 N개, 프로퍼티 N개, 오류 N건, 경고 N건"과 각 줄을 출력해요.
- **C1 (오류)** 허브에 없는 kgo 용어: 두 그래프의 주어·술어·IRI 목적어 중 `https://example.ac.kr/kg/2026/ontology#`로 시작하는데 허브 파일의 주어에 없는 것(지어낸 어휘, 예: kgo:hasName).
- **C2 (오류)** 고아 클래스: 팀 파일에서 `a rdfs:Class`인 것 중 `rdfs:subClassOf`를 거듭 따라가도(전이적) 허브 용어에 닿지 않는 것.
- **C3 (경고)** 허브 미연결 프로퍼티: 팀 파일에서 `a rdf:Property`인 것 중 `rdfs:subPropertyOf`를 거듭 따라가도 허브 용어에 닿지 않는 것. 우리 기대값은 18건(4-3 표의 "상위 없음").
- **C4 (오류)** 팀 프로퍼티에 `rdfs:domain` 또는 `rdfs:range`가 없음.
- **C5** 팀 클래스·프로퍼티에 `rdfs:label`이 없음(오류), `rdfs:comment`가 없음(경고).
결과가 "오류 0건, 경고 18건(C3)"이어야 해요.

## 8. 품질 점검 `kg/quality_check.py` → `docs/kg_quality_report.md`

교재 11장 §2.5의 6항목을 Oxigraph SPARQL로 세요. "우리 노드" = `http://localhost:3333/`로 시작하고 `kosh/`가 아닌 IRI.

| 코드 | 점검(우리 데이터에 맞춘 정의) | 기대 건수 | 0이 아닌 이유 |
|---|---|---|---|
| Q1 고아 노드 | 타입이 있는데, rdf:type·prov 말고 다른 노드와 잇는 선이 들어오지도 나가지도 않는 노드 | 0 | |
| Q2 타입 누락 | 우리 노드인데 rdf:type이 없음 | 0 | (categories.ttl이 shoptype 3개를 채움) |
| Q3 라벨 누락 | 관측·연결 노드를 빼고 rdfs:label·skos:prefLabel이 없음 | **83** | 17번 업종 `card/…` 83개. 원본에 업종 코드만 있고 이름이 없어요(코드표를 받으면 보충). 결함 아님 |
| Q4 연결키 미보유 | kgo:Place 계열인데 행정구역이 아니고, `schema:containedInPlace`도 없고 상권-동 연결(`kosh:linkArea`)로도 안 이어짐 | **7** | `nation/KR`(전국 평균), `sido/29`·`sido/46`(2026-07 통합 전 광주·전남 R-ONE 평균), `region/서울-도심·강남·영등포신촌·기타`(R-ONE 권역). 모두 R-ONE 통계 단위라 동과 잇지 않는 게 맞음 |
| Q5 출처 누락 | 타입 있는 우리 노드(shoptype 제외)인데 prov:wasDerivedFrom 없음 | 0 | |
| Q6 미연결 중복 후보 | 이름과 상위 행정구역이 같은데 IRI가 다르고 isReplacedBy·sameAs도 없는 행정구역 쌍 | 0 | |

리포트에는 표 + 통계(파일별 트리플, 타입별 노드 수, 술어별 트리플 수, 전체 4,287,915 + 온톨로지 등)를 적어요. 교재 기준 "엔티티 500건·트리플 3,000건 이상"도 한 줄로 확인해요.

## 9. 질의 10개 `kg/queries.sparql` (2차)

교재 12장 실습 12-3. 형식:
- `kg/prefixes.sparql`에 PREFIX 블록(위 4장 접두어 + kgo, prov). 질의 본문은 AI가 아니라 코드가 PREFIX를 앞에 붙여요.
- `kg/queries.sparql`은 질의마다 `### ---` 한 줄로 시작하고, 다음 줄들에 `# 번호. 질문(한국어)`, `# 홉: N`, `# 쓰는 데이터: 7번, 12번 …` 주석.
- 10개 중 **3개는 팀 기획서(P2)의 질문 Q1~Q3**여야 해요(교재). 해성님이 기획서 질문을 주면 아래 1~3번을 그걸로 바꿔요. 못 받으면 아래 그대로.
- 10개 중 **3개 이상은 2홉 이상**.
- 질의마다 pandas로 정제 CSV(`data/clean/gpt/*.csv`)에서 같은 숫자를 따로 계산해 `docs/queries_check.md`에 표로 대조(교재 5단계 검증 ⑤). 0건이면 패턴을 한 줄씩 줄여 원인 적기(③).
- 같은 이름표(예: "카페")가 7번 업종(`induty/`), 9·10번 업태(`licbiz/`), 11·14번 업종(`svc/`)에 따로 있어요. 질의에서 주소 앞부분으로 구분해요.
- R-ONE 관측은 `schema:variableMeasured` "임대료"(천원/㎡)·"공실률"(%)·"전환율"(%), `dcterms:issued` "2024Q3"~"2026Q2", 상가유형은 `schema:additionalType shoptype/…`. 층별(2번·중대형·집합 층별)은 `schema:floorLevel`이 있어요 — 층 구분 없는 값만 쓰려면 `FILTER NOT EXISTS { ?o schema:floorLevel ?f }`.

| # | 질문 | 홉 | 데이터 |
|---|---|---|---|
| 1 | 서울 마포구에서 카페(7번 소분류 이름 "카페") 점포가 많은 동 상위 10곳과 그 동의 주민 수 | 2 | 7, 8, 12, 6부속 |
| 2 | 마포구 동별 소규모 상가 임대료(2026Q2): 동에 닿은 상권들의 임대료를 상권 안 점포 수(`kosh:storeCountInArea`)로 가중평균 | 3 | 1, 6 |
| 3 | 서울에서 (2)의 동별 임대료가 그 구 평균보다 낮고, 한식 음식점(7번) 점포 수가 그 구 동 평균보다 적은 동 | 3 | 1, 6, 7 |
| 4 | 역세권(500m)에 역이 3개 이상 닿는 동 중 최근 1년 새로 허가된 일반음식점(10번 `kosh:openedStoreCount`)이 많은 동 상위 10 | 2 | 16, 10 |
| 5 | 7번 업종 대분류별 전국 점포 수 (`skos:broader+`로 소분류 → 대분류) | 2 (속성 경로) | 7, 8 |
| 6 | 서울 동별 2026Q2 추정 매출 합(14번) ÷ 유동인구 지수(15번): 유동인구에 비해 매출이 큰 동 상위 10 | 2 | 14, 15 |
| 7 | 경기 시군구별 점포당 카드매출(17번 합 ÷ 7번 점포 수) 상위 10 | 2 | 17, 7, 6부속 |
| 8 | 경기 동 중 카드매출(17번) 관측이 하나도 없는 동의 수를 시군구별로 (`FILTER NOT EXISTS`, 화성 4개 구가 나와야 함) | 2 | 17, 6부속 |
| 9 | R-ONE 상권별 2026Q2 공실률: 소규모·중대형·집합을 한 줄에 (없는 유형은 빈칸, `OPTIONAL`) | 1 | 3, 중대형·집합 공실률 |
| 10 | 나뉘거나 합쳐진 옛 동 6곳 → 새 동(`dcterms:isReplacedBy`)과 새 동의 주민 수·종사자 수 | 2 | 옛동_대응표, 12, 13 |

## 10. 웹 `web/graph.json` + `web/index.html` (3차)

**정한 것 (해성님, 12/05 00:18)**: 범위 = **전국 요약**. "전체 다 보는 것도 가능하게 하고, 필터도 있게." 이건 #shop 사이트 안의 **지식그래프 칸**(그래프 탭, `index.html`) 이야기예요. 업종·조건으로 동 점수를 매기는 #shop 본 화면(`shop.html`)은 따로 하는 기능 작업이라 여기서 손대지 않아요.

### 10-1. `web/graph.json` 형식 (교재 마스터 SPEC §5.3)

`{"meta":{…}, "nodes":[{"id","label","type","areaCode","lat","lng","props"}], "edges":[{"source","target","label","weight"}]}`

- **만드는 법**: `kg/build_graph_json.py`가 `kg/oxigraph_db`에 SPARQL을 던져 값을 꺼내요(교재 11장: graph.json은 instances·links에서 만듦). 값을 CSV에서 따로 계산하지 않아요. 좌표만 원본 경계·좌표 파일에서 계산해요(아래).
- `id` = 우리 주소에서 `http://localhost:3333/`를 뺀 것(예: `dong/11440555`). `type` = 허브 클래스 이름. `areaCode` = 동은 행정동코드 8자리, 그 밖은 null (`meta.notes`에 "areaCode는 법정동 10자리가 아니라 행정동 8자리"라고 적기).
- `meta` = 팀·트랙(T4)·만든 날·KG 트리플 수·노드 수·엣지 수·각 숫자의 기준 시점(아래 표).

**노드** (관측 67만 개와 분류 노드는 노드로 만들지 않고 props로 요약):

| 노드 | 개수 | type | 위치(lat, lng) | props (값이 KG에 있을 때만, 없으면 키를 안 넣음) |
|---|---|---|---|---|
| 동 `dong/…` (2026 경계) | 3,558 | AdministrativeArea | 6부속 원본 경계(HangJeongDong_ver20260701.geojson)의 대표점(`representative_point`, 소수 6자리) | 시도, 시군구, 주민수(12번, 2026-09), 종사자수(13번, 2024), 점포수(7번 합, 2026-06), 점포수_상위업종(7번 소분류 상위 5개 `[{"업종","수"}]`), 휴게음식점_영업중·일반음식점_영업중(9·10번 합), 최근1년허가_휴게·_일반(9·10번), 역세권_역수(16번), 서울 동: 서울점포수·개업·폐업(11번 합, 2026Q2), 매출액·매출건수(14번 합, 2026Q2), 유동인구지수(15번), 경기 동: 카드매출(17번 합, 2026년 4~6월) |
| 시군구 `sgg/…` | 256 | AdministrativeArea | 그 시군구 동 대표점들의 평균 | 시도, 동수, 점포수(동 합) |
| 시도 `sido/…` (2026 경계 16개) | 16 | AdministrativeArea | 그 시도 동 대표점들의 평균 | 동수, 점포수 |
| 상권 `area/…` | 368 | Place | 6번 원본 상권 다각형(EPSG:3857 → 위경도)의 대표점 | 소규모·중대형·집합 각각 임대료·공실률·전환율(2026Q2, 층 구분 없는 값), 닿은 동 수 |
| 역 `station/…` | 784 | Place | 16번 원본 역 좌표 | 역번호, 역세권 동 수 |

- 넣지 않는 것: 옛 동 노드 6개(2026 경계에 없어 위치가 없음), R-ONE 권역·전국·옛 광주·전남 평균(동과 잇지 않는 통계 단위), 업종 분류 노드, 관측 노드. 이유를 `meta.notes`에 적어요.
- 숫자는 반올림하지 않고 KG 값 그대로(임대료 등 소수는 그대로). 이름·값을 지어내지 않아요.

**엣지**:

| label | source → target | 개수 | weight |
|---|---|---|---|
| `locatedIn` | 동→시군구, 시군구→시도 (`schema:containedInPlace`) | 동 3,558 + 시군구 256 쪽 | 없음 |
| `stationIn` | 역→동 (`schema:containedInPlace`) | 784 | 없음 |
| `areaDong` | 상권→동 (`kosh:AreaDongLink`) | 1,056 | `storeCountInArea` |
| `nearStation` | 동→역 (`kosh:nearStation`) | 2,623 | 없음 |

- 끊긴 엣지(없는 노드를 가리킴)는 0개여야 해요(교재 부록 B).
- 크기: 약 5천 노드·8천 엣지, 수 MB. 100MB 한도 걱정 없음. `json.dump(…, ensure_ascii=False)`.

### 10-2. `web/index.html` 화면 — **기존 지식그래프 칸과 같은 모양 + 기능 추가** (v1.3)

**정한 것 (해성님, 12/05 10:56)**: "화면은 기존이랑 같은 형태로 하고 기능만 추가하는 식으로." 기존 = #shop 사이트의 지식그래프 칸, 브랜치 `middle-term2`의 `midterm/web/index.html`(중간발표 때 쓴 d3 그래프 화면, 팀 파일). v1.2에서 새로 짠 화면(진한 초록 헤더, vis-network, 아래 지도 고정)은 쓰지 않아요.

**만드는 법**: `git show origin/middle-term2:midterm/web/index.html`을 `web/index.html`의 바탕으로 가져와서, 아래 "유지"는 그대로 두고 "추가·바꿈"만 고쳐요. `web/graph.css`, `web/graph.js`처럼 따로 뺀 파일은 써도 되지만 보이는 모양은 기존과 같아야 해요. v1.2에서 만든 `web/graph.css`·`web/graph.js`는 안 쓰면 지워요(`web/graph.json`과 `kg/build_graph_json.py`는 그대로 씀).

**유지 (기존 그대로)**
- 레이아웃: 위 헤더(제목 + meta 한 줄), 왼쪽 조작판 · 가운데 그래프 · 오른쪽 상세 패널, 흰 패널 카드, IBM Plex Sans KR 글꼴, 기존 색과 모양(행정구역 = 네모, 장소 = 원, 분류 = 별 등), d3(v7.8.5, cdnjs)로 그리기.
- 왼쪽 순서: 이름 검색(결과 목록) → 업종 → 지역 → 노드 종류(모양·이름·IRI·개수, 체크로 끄고 켜기) → 선 종류 범례 → 도움말 한 줄.
- 그래프 동작: 휠 확대, 끌어서 이동, 노드 끌기, 누르면 오른쪽 상세, 두 번 누르면 이웃 펼치기, 확대 정도에 따라 라벨 보이기.
- 오른쪽 상세 패널 구성: 제목·종류 → 속성 표 → 연결 집계 → 연결된 노드(누르면 이동, 앞 40개).
- 주소 연동: `#focus=<id>`로 열면 그 노드를 선택(나중에 #shop 본 화면에서 이 칸을 부를 때 씀).

**추가·바꿈**
1. 데이터: 구마다 따로 읽던 `seoul/<구>.json` 대신 `graph.json` 하나(10-1)를 읽어요. 헤더 meta는 graph.json의 meta(노드·엣지·KG 트리플 수, 기준 시점). 제목은 "전국 상권 지식그래프". `<meta charset="utf-8">`를 꼭 넣어요(기존 파일엔 없어 글자가 깨질 수 있음).
2. **지역**: 기존 "지역(구)" 선택을 **시도 → 시군구** 두 칸으로 바꿔요(전국). 그 아래 기존 "행정동" 선택은 그대로(고른 시군구의 동 목록, 고르면 그 동과 이웃만). 처음 값 서울특별시 마포구.
3. **보기 범위 버튼** `지역 보기 | 전국 전체`를 지역 칸 위에 더해요(기존 "업종" 버튼과 같은 모양). 전국 전체 = 노드 전부를 **lat·lng 위치에 고정**(경도→x, 위도→y, 위가 북쪽)하고 force 계산을 하지 않아요. 노드가 많으니 라벨은 확대했을 때만, 시도·시군구 라벨은 늘.
4. **업종** 버튼: 기존처럼 `전체 | 카페 | 한식`. 고르면 동 노드 크기를 그 업종 점포 수로 바꿔요. 이를 위해 graph.json 동 props에 `카페_점포수`(7번 소분류 이름이 "카페"인 업종의 점포 수), `한식_점포수`(7번 중분류 `induty/I201` 한식 음식점업 아래 소분류 합)를 KG에서 SPARQL로 더해요(없으면 키 없음).
5. **노드 종류**: 지금 graph.json의 종류(행정동, 시군구, 시도, 상권, 역)와 개수. 기존 "개별 개체" 칸은 개별 점포·인허가 노드가 이제 없으니 지워요.
6. **이름 검색**: 전국 노드 전체에서 찾고, 고르면 그 노드가 있는 시군구로 바꾼 뒤 선택. 검색 결과에 이름이 같은 노드는 "시도 시군구"를 붙여 구분(예: 신촌, 디지털미디어시티처럼 역 이름이 겹침).
7. **지도(추가 기능)**: 왼쪽 조작판에 `지도 보기` 체크(처음엔 꺼짐). 켜면 그래프 아래에 Leaflet 지도(leaflet@1.9.4, OpenStreetMap)를 펼쳐 지금 그래프에 보이는 노드를 점으로. 지도 점을 누르면 그래프에서 선택. 꺼져 있으면 기존 화면과 똑같아요.
8. 상세 패널 속성 표: props를 한국어 이름 그대로(10-1의 키) + 출처 데이터 번호.

- 열기: `web/` 폴더에서 `python -m http.server 8000` → `http://localhost:8000/`. graph.json은 상대 경로 `fetch("graph.json")`. 키가 필요 없는 구성이에요.
- 확인: 기존 화면(middle-term2)과 새 화면을 같은 크기로 캡처해 `docs/web_before_after/`에 두 장씩(마포구 지역 보기, 전국 전체 보기) 넣어요.

### 10-3. 3차 검증
`검증_KG.py` 7절이 노드 종류별 개수(위 표), 끊긴 엣지 0개, 동 props의 주민수·점포수를 KG 값과 하나하나 비교해요. 화면은 Claude가 직접 띄워서 두 보기·필터·상세 패널을 확인해요.

## 11. 차수 (한 번에 하나씩, 끝나면 푸시 → Claude 검증)

| 차수 | 할 것 | 검증 |
|---|---|---|
| **1차** | 2장 표의 `kg/kgo_hub.ttl`~`docs/kg_quality_report.md`, `.gitignore` (4~8장) | `검증_KG.py` 1~5절이 모두 ✅ |
| 2차 | 9장 질의 10개 + `docs/queries_check.md` | 6절 + Claude가 질의 내용 확인 |
| 3차 | 10장 웹 (`kg/build_graph_json.py`, `web/graph.json`, `web/index.html`) | 7절 + 화면 확인 |

## 12. Codex에게 줄 요청 (복사해서 쓰기)

```
브랜치 claude/gpt-cleaning-rules-1204 를 최신으로 받고(git pull), GPT_지식그래프_1205/GPT_지식그래프_규칙_v1.md 를 처음부터 끝까지 읽어.
이번에 할 것: 1차 (규칙서 11장 표의 1차 줄)
- 정제 결과 data/clean/gpt/ 와 규칙 폴더들은 읽기만 해. 정제 트리플은 하나도 바꾸거나 빼지 마.
- 규칙서 4장 표에 없는 용어, 5장 표에 없는 출처·라이선스는 만들지 마. 모르면 비워 두고 작업기록에 적어.
- 전화번호 칸은 읽지 말고, 키·비밀번호는 어디에도 쓰지 마.
- 끝나면 kg/작업기록.md 에 한 일, 숫자(트리플 수, Q1~Q6), 규칙과 다르게 한 곳을 적고, 커밋해서 같은 브랜치에 푸시해.
```

---

## 변경 내역
- v1.3 (2026-12-05 11:10): 10-2 바꿈 — 해성님 "화면은 기존이랑 같은 형태로 하고 기능만 추가". 바탕 = middle-term2 `midterm/web/index.html`(d3), 추가 = 시도→시군구, 전국 전체(위치 고정), 업종 버튼용 카페·한식 점포수 props, 전국 이름 검색, 지도 켜기(처음 꺼짐).
- v1.2 (2026-12-05 00:35): Codex가 교재 원문 코드를 못 찾음 → `validate_ontology.py`(7-1)와 `serve_sparql.py`(7장)를 "원문 그대로" 대신 하는 일을 직접 설명.
- v1.1 (2026-12-05 00:30): 10장 웹 채움 — 해성님 결정 "전국 요약, 전체 다 보는 것도 가능하게 하고 필터도 있게". 지역 보기(처음 마포구) + 전국 전체 보기(위치 고정, 물리 계산 끔), 노드·엣지·props 표, 화면 구성.
- v1 (2026-12-05): 처음 만듦. Oxigraph 적재 확인, 허브 교재 발췌본, 온톨로지 표, 출처 표, 나누기 규칙, 품질 점검 기대값, 질의 10개 안, 검증_KG.py(참고 출력으로 시험: 맞는 출력 통과, 일부러 틀린 출력 5곳 모두 잡음).
