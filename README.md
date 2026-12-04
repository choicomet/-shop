# #shop
생성형 ai 수업 프로젝트

## 지식그래프

정제 JSON-LD 42개에 대응하는 Turtle을 `kg/instances/`에 한 파일씩 저장한다. 합친 인스턴스 파일이 GitHub의 파일당 100MB 한도를 넘기 때문이다. 계산으로 얻은 연결은 `kg/links.ttl`에 둔다.

저장소 루트에서 Python 3.9 이상과 pyoxigraph 0.5.x, rdflib, Flask로 실행한다.

```sh
python kg/validate_ontology.py
python kg/build_kg.py
python kg/load_kg.py
python kg/quality_check.py
python kg/serve_sparql.py
```

마지막 명령은 `http://localhost:7878/sparql`에서 읽기 전용 질의 서버를 연다. 적재를 다시 실행할 때는 서버를 먼저 종료한다. 품질 통계와 점검 결과는 [품질 보고서](docs/kg_quality_report.md), 원본 보존 검증과 미확정 출처는 [작업기록](kg/작업기록.md)에 있다.
