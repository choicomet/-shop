# GPT 규칙 — 행정동–법정동 연결 (네이버 이름 맞추기) v1

작성: Claude (2026-12-05). 만드는 사람: GPT/Codex. 검증: Claude.
브랜치: `claude/gpt-cleaning-rules-1204`.

## 0. 왜
우리 화면은 **행정동**(예: 군산 신풍동), 네이버부동산은 **법정동**(지번 주소의 동) 이름을 쓴다. 행정동 하나에 법정동 여러 개가 들어가서, "네이버부동산에서 매물 보기"를 누르면 다른 이름(송풍동)이 보인다. 해성님 결정(12/05): 행정동마다 들어 있는 법정동을 지식그래프에 넣고, 후보 카드에 "네이버에서는: 문화동·신풍동·송풍동" 처럼 보여 준다.

## 1. 자료 (새로 받지 않음)
7번 원본 = `소상공인시장진흥공단_상가(상권)정보_20260630/…_<시도>_202606.csv` 16개 (전남광주 합침) (main 브랜치 `dataset/shop_데이터셋_날짜통합ver.7z`, 정제 규칙 v2 원본 위치 표 (가)).
쓰는 칸: `행정동코드`, `법정동코드`(10자리), `법정동명`, `시군구코드`. 전화번호 칸은 읽지 않는다.
- 점포 하나 = 그 점포의 (행정동, 법정동) 한 쌍. 쌍마다 점포 수를 센다.
- 행정동코드는 7번 정제와 **똑같이** 고친다: `GPT_정제_1204/기준결과_만들기/기준결과_만들기.py`의 7번 처리(동코드8, 2026 개편 전 코드 바로잡기 `fix_store_dong`)를 그대로 불러 쓰고, 고친 뒤 `동코드8`이 빈 점포는 뺀다. 7번 정제 결과와 행정동별 점포 수 합이 같아야 한다.
- 예시(확인용): 군산 신풍동 52130550 → 문화동 5213011000 399곳, 신풍동 5213010800 43곳, 송풍동 5213010900 20곳.

## 2. 정제 결과
`data/clean/gpt/18번_행정동_법정동.csv` (7번 원본에서 나옴 → 담당 표기 백승환) (+ 같은 내용 `.jsonld`, 정제 규칙 v2와 같은 방식)
칸: `동코드8, 법정동코드, 법정동명, 점포수, 동주소(dong/…), 법정동주소(bdong/<10자리>), 연결주소(link/legal/<동코드8>_<법정동코드>)`
- 기존 data/clean/gpt 파일은 하나도 바꾸지 않는다.

## 3. 지식그래프에 넣기
### 3-1. 온톨로지 (kg/ontology.ttl 에 추가만, 기존 줄은 그대로)
| 용어 | 종류 | 정의 |
|---|---|---|
| `kosh:LegalDongLink` | 클래스 | 행정동–법정동 연결. `rdfs:subClassOf kgo:Observation` |
| `kosh:linkAdminDong` | 속성 | domain LegalDongLink, range schema:AdministrativeArea, `rdfs:subPropertyOf kgo:observedAt` |
| `kosh:linkLegalDong` | 속성 | domain LegalDongLink, range schema:AdministrativeArea, `rdfs:subPropertyOf kgo:observedAt` |
| `kosh:storeCountInLegalDong` | 속성 | domain LegalDongLink, range xsd:integer. "이 행정동 점포 중 이 법정동에 있는 수" |
라벨·설명은 기존 kosh 용어처럼 rdfs:label·rdfs:comment @ko. `validate_ontology.py` C1~C5가 통과해야 한다(C3 경고 수는 작업기록에 적기).

### 3-2. 인스턴스 `kg/instances/18번_행정동_법정동.ttl`
```
<bdong/5213010900> a schema:AdministrativeArea ; rdfs:label "송풍동" ;
    koad:divisionCode "5213010900" ; schema:containedInPlace <sgg/52130> ; prov:wasDerivedFrom dset:7 .
<link/legal/52130550_5213010900> a kosh:LegalDongLink ;
    kosh:linkAdminDong <dong/52130550> ; kosh:linkLegalDong <bdong/5213010900> ;
    kosh:storeCountInLegalDong 20 ; prov:wasDerivedFrom dset:7 .
```
(IRI 앞부분은 기존처럼 `http://localhost:3333/`.) 법정동 노드의 시군구는 그 법정동 점포의 `시군구코드` 중 가장 많은 것. 그 sgg 노드가 그래프에 없으면 containedInPlace를 빼고 작업기록에 적는다.
- `kg/datasets.ttl`의 dset:7 설명은 바꾸지 않는다(같은 7번 원본에서 나온 값).
- `kg/build_kg.py`가 이 파일도 만들게 하고, `kg/load_kg.py`·`quality_check.py`를 다시 돌려 새 트리플 수와 Q1~Q6을 작업기록에 적는다(Q 값은 바뀌면 안 됨).
- `web/graph.json`·`web/index.html`은 바꾸지 않는다(이번엔 노드를 그래프 화면에 넣지 않음). 단, `meta.kgTriples`만 새 트리플 수로 고친다.

## 4. 화면
- `kg/build_shop_json.py`: 동마다 `"legal": [{"iri": 연결 IRI, "name": "문화동", "code": "5213011000", "stores": 399}, …]` 점포 많은 순으로 추가. `meta.triples` 새 값.
- `web/shop.html` 후보 카드: 동 이름 아래 작은 글씨 "네이버에서는: 문화동 · 신풍동 · 송풍동" (최대 4개, 넘으면 "외 N곳"). 네이버 버튼 옆 안내 문구는 "네이버부동산은 법정동 이름으로 보여요".
- 카드의 "지식그래프 근거"에 "법정동 연결 (7번)" 한 줄 (iri = 연결 IRI들).
- 머리말 트리플 수는 summary.meta 값.

## 5. 확인 (Codex)
1. 군산 신풍동이 1장 예시 숫자와 같다.
2. 행정동별 점포수 합 = 7번 정제의 행정동별 점포수 합 (전부 일치).
3. 검증: `python GPT_지식그래프_1205/검증_KG.py` 는 트리플 기대값이 옛 값이라 5장 숫자만 다르게 나오는 게 정상 → 다른 장은 전부 ✅여야 한다. 결과를 작업기록에 붙인다.
4. shop.html 마포구 카페·군산시 전체 카페에서 카드에 법정동 줄이 나오고 콘솔 오류 없음.

## 6. Codex에게 줄 요청
```
브랜치 claude/gpt-cleaning-rules-1204 를 최신으로 받고(git pull), GPT_웹_1205/GPT_법정동연결_규칙_v1.md 를 처음부터 끝까지 읽고 그대로 해.
- 기존 정제 결과·kg 파일은 규칙서에 "추가"라고 적힌 곳만 더하고 나머지는 바꾸지 마.
- 지식그래프에 없는 값·이름은 만들지 마. 모르면 비워 두고 GPT_웹_1205/작업기록.md 에 적어.
- 전화번호 칸은 읽지 마. 키는 커밋하지 마.
- 5장 확인을 다 하고 작업기록에 숫자(새 트리플 수, 연결 수, 법정동 수, Q1~Q6)와 규칙과 다르게 한 곳을 적은 뒤 커밋해서 같은 브랜치에 푸시해.
```

## 변경 내역
- v1 (2026-12-05 16:55): 처음 만듦. 해성님 결정 "1번(카드에 법정동 이름)으로". 7번 원본에 법정동코드·법정동명 칸이 있어서 새 자료 없이 만듦(Claude가 군산 신풍동으로 확인).
