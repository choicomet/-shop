# 전국 상권 지식그래프 품질 보고서

## Q1~Q6

| 코드 | 점검 | 실제 | 규칙 기대 |
|---|---|---:|---:|
| Q1 | 고아 노드 | 0 | 0 |
| Q2 | 타입 누락 | 0 | 0 |
| Q3 | 라벨 누락 | 84 | 84 |
| Q4 | 행정구역 연결키 미보유 | 7 | 7 |
| Q5 | 출처 누락 | 0 | 0 |
| Q6 | 미연결 중복 행정구역 쌍 | 0 | 0 |

Q3의 카드 업종 83개는 17번 원본에 코드만 있다. 코드 이름표를 받으면 확인할 수 있다. 나머지 1개는 법정동 bdong/4159710400 (7번 원본에서 이 코드의 법정동명이 모두 빈칸).
Q4의 7개는 전국 평균, 통합 이전 광주·전남 평균, 서울 도심·강남·영등포신촌·기타 권역이다. R-ONE 통계 단위로 유지했다.

## 적재 통계

데이터 4,343,259트리플과 허브·팀 온톨로지·데이터셋 323트리플을 합해 총 **4,343,582트리플**이다.
타입이 있는 데이터 엔티티는 691,013개다. 수업 기준인 엔티티 500개와 트리플 3,000개를 모두 충족한다.

### 타입별 노드 수

| 타입 | 서로 다른 주어 |
|---|---:|
| `schema:Observation` | 673,332 |
| `schema:AdministrativeArea` | 8,846 |
| `kosh:LegalDongLink` | 6,059 |
| `kosh:AreaDongLink` | 1,056 |
| `schema:SubwayStation` | 784 |
| `skos:Concept` | 561 |
| `schema:Place` | 390 |
| `rdf:Property` | 33 |
| `kgo:Dataset` | 20 |
| `rdfs:Class` | 10 |
| `owl:Ontology` | 2 |

### 술어별 트리플 수

| 술어 | 트리플 |
|---|---:|
| `prov:wasDerivedFrom` | 701,438 |
| `rdf:type` | 691,093 |
| `schema:observationAbout` | 673,332 |
| `schema:additionalType` | 672,907 |
| `dcterms:issued` | 544,876 |
| `kosh:storeCount` | 503,832 |
| `kosh:openedStoreCount` | 99,538 |
| `dcterms:identifier` | 53,972 |
| `schema:unitText` | 53,180 |
| `schema:value` | 53,180 |
| `schema:variableMeasured` | 53,180 |
| `kosh:closedStoreCount` | 35,301 |
| `kosh:franchiseStoreCount` | 35,301 |
| `kosh:cardSalesAmount` | 34,999 |
| `schema:floorLevel` | 33,212 |
| `kosh:salesAmount` | 16,659 |
| `kosh:salesCount` | 16,659 |
| `rdfs:label` | 10,058 |
| `schema:containedInPlace` | 9,608 |
| `koad:divisionCode` | 8,568 |
| `kosh:linkAdminDong` | 6,059 |
| `kosh:linkLegalDong` | 6,059 |
| `kosh:storeCountInLegalDong` | 6,059 |
| `kosh:sgisCode` | 3,558 |
| `koad:fullName` | 3,558 |
| `koad:population` | 3,557 |
| `kosh:workerCount` | 3,554 |
| `kosh:nearStation` | 2,623 |
| `kosh:linkArea` | 1,056 |
| `kosh:linkDong` | 1,056 |
| `kosh:storeCountInArea` | 1,056 |
| `skos:notation` | 515 |
| `skos:prefLabel` | 478 |
| `kosh:footTraffic` | 425 |
| `kosh:time00to06FootTraffic` | 425 |
| `kosh:time06to11FootTraffic` | 425 |
| `kosh:time11to14FootTraffic` | 425 |
| `kosh:time14to17FootTraffic` | 425 |
| `kosh:time17to21FootTraffic` | 425 |
| `kosh:time21to24FootTraffic` | 425 |
| `skos:broader` | 322 |
| `rdfs:range` | 32 |
| `rdfs:comment` | 31 |
| `rdfs:domain` | 30 |
| `dcterms:title` | 20 |
| `dcterms:publisher` | 19 |
| `dcterms:source` | 19 |
| `dcterms:license` | 18 |
| `rdfs:subClassOf` | 14 |
| `dcterms:isReplacedBy` | 11 |
| `rdfs:subPropertyOf` | 7 |
| `dcterms:description` | 1 |
| `owl:imports` | 1 |
| `owl:versionInfo` | 1 |

### 파일별 트리플 수

각 파일을 따로 센 값이다. 여러 파일에 같이 있는 트리플은 DB에서 한 번만 센다.

| 파일 | 트리플 |
|---|---:|
| `kg/kgo_hub.ttl` | 61 |
| `kg/ontology.ttl` | 139 |
| `kg/categories.ttl` | 6 |
| `kg/datasets.ttl` | 123 |
| `kg/instances/10번_일반음식점_동업태수.ttl` | 432,467 |
| `kg/instances/11번_서울점포.ttl` | 318,109 |
| `kg/instances/12번_주민인구.ttl` | 7,114 |
| `kg/instances/13번_사업체종사자.ttl` | 7,108 |
| `kg/instances/14번_서울매출.ttl` | 116,865 |
| `kg/instances/15번_서울유동인구.ttl` | 4,675 |
| `kg/instances/16번_동_역세권.ttl` | 905 |
| `kg/instances/16번_역_동.ttl` | 3,920 |
| `kg/instances/17번_경기카드매출.ttl` | 210,243 |
| `kg/instances/18번_행정동_법정동.ttl` | 55,344 |
| `kg/instances/1번_소규모_임대료.ttl` | 20,700 |
| `kg/instances/2번_소규모_층별임대료.ttl` | 54,778 |
| `kg/instances/3번_소규모_공실률.ttl` | 20,700 |
| `kg/instances/4번_소규모_전환율.ttl` | 20,700 |
| `kg/instances/6번_상권동연결.ttl` | 0 |
| `kg/instances/6부속_행정동경계.ttl` | 25,978 |
| `kg/instances/7번_상가정보_동업종점포수_강원특별자치도.ttl` | 113,646 |
| `kg/instances/7번_상가정보_동업종점포수_경기도.ttl` | 524,568 |
| `kg/instances/7번_상가정보_동업종점포수_경상남도.ttl` | 161,724 |
| `kg/instances/7번_상가정보_동업종점포수_경상북도.ttl` | 156,132 |
| `kg/instances/7번_상가정보_동업종점포수_대구광역시.ttl` | 117,024 |
| `kg/instances/7번_상가정보_동업종점포수_대전광역시.ttl` | 70,314 |
| `kg/instances/7번_상가정보_동업종점포수_부산광역시.ttl` | 153,666 |
| `kg/instances/7번_상가정보_동업종점포수_서울특별시.ttl` | 388,758 |
| `kg/instances/7번_상가정보_동업종점포수_세종특별자치시.ttl` | 16,860 |
| `kg/instances/7번_상가정보_동업종점포수_울산광역시.ttl` | 44,430 |
| `kg/instances/7번_상가정보_동업종점포수_인천광역시.ttl` | 124,080 |
| `kg/instances/7번_상가정보_동업종점포수_전남광주통합특별시.ttl` | 196,746 |
| `kg/instances/7번_상가정보_동업종점포수_전북특별자치도.ttl` | 111,480 |
| `kg/instances/7번_상가정보_동업종점포수_제주특별자치도.ttl` | 36,600 |
| `kg/instances/7번_상가정보_동업종점포수_충청남도.ttl` | 118,266 |
| `kg/instances/7번_상가정보_동업종점포수_충청북도.ttl` | 91,470 |
| `kg/instances/8번_업종코드.ttl` | 1,650 |
| `kg/instances/9번_휴게음식점_동업태수.ttl` | 210,056 |
| `kg/instances/옛동_대응표.ttl` | 18 |
| `kg/instances/중대형_공실률.ttl` | 22,875 |
| `kg/instances/중대형_임대료.ttl` | 22,875 |
| `kg/instances/중대형_전환율.ttl` | 22,875 |
| `kg/instances/중대형_층별임대료.ttl` | 151,725 |
| `kg/instances/집합_공실률.ttl` | 18,825 |
| `kg/instances/집합_임대료.ttl` | 18,825 |
| `kg/instances/집합_전환율.ttl` | 18,825 |
| `kg/instances/집합_층별임대료.ttl` | 128,113 |
| `kg/links.ttl` | 8,970 |
