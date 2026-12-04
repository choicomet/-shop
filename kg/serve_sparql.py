"""로컬 Oxigraph에서 SELECT와 ASK 결과를 제공한다."""

from flask import Flask, Response, request
from pyoxigraph import QueryBoolean, QueryResultsFormat, QuerySolutions, Store

from load_kg import DB


def create_app():
    service = Flask(__name__)
    database = Store.read_only(str(DB))

    @service.route("/sparql", methods=("GET", "POST"))
    def query_endpoint():
        if request.mimetype == "application/sparql-query":
            statement = request.get_data(as_text=True)
        else:
            statement = request.values.get("query", "")
        if not statement.strip():
            return "실행할 query를 입력하세요.", 400

        try:
            rows = database.query(statement)
        except (SyntaxError, ValueError):
            return "SPARQL 구문을 확인하세요.", 400
        if isinstance(rows, (QuerySolutions, QueryBoolean)):
            return Response(rows.serialize(format=QueryResultsFormat.JSON),
                            content_type="application/sparql-results+json")
        return "이 경로에서는 SELECT와 ASK 결과를 JSON으로 제공합니다.", 406

    return service


if __name__ == "__main__":
    create_app().run(port=7878, host="127.0.0.1")
