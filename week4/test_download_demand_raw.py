"""외부 API를 호출하지 않는 수집 정확성·비밀정보 보호 검증."""
import contextlib
import csv
import io
import json
from pathlib import Path
import tempfile
import unittest

import download_demand_raw as d


class CollectorTests(unittest.TestCase):
    def test_population_fallback_is_complete_and_resumable(self):
        calls = []
        def fetch(page, size):
            calls.append((page, size))
            if size == 100:
                obj = {"code": 0, "msg": "정상"}
            else:
                start = (page - 1) * size
                obj = {"totalCount": 23, "data": [{"id": str(i)} for i in range(start, min(start + size, 23))]}
            return json.dumps(obj).encode(), obj
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            folder = Path(tmp)
            rows, size = d.population_month_pages(d.Client({}), folder, fetch)
            self.assertEqual(size, 10)
            self.assertEqual([r['id'] for r in rows], [str(i) for i in range(23)])
            self.assertFalse((folder / 'api_response/per_page_100/p00001.json').exists())
            before = list(calls)
            again, _ = d.population_month_pages(d.Client({}), folder, fetch)
            self.assertEqual(calls, before)
            self.assertEqual(again, rows)

    def test_population_auth_error_does_not_trigger_smaller_requests(self):
        calls = []
        def fetch(page, size):
            calls.append((page, size))
            return b'{"code":-4}', {"code": -4}
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(d.CollectError):
            d.population_month_pages(d.Client({}), Path(tmp), fetch)
        self.assertEqual(calls, [(1, 100)])

    def test_pagination_checks_count_and_final_short_page(self):
        pages = {1: {"data": [{"a": 1}, {"a": 2}], "totalCount": 3},
                 2: {"data": [{"a": 3}], "totalCount": 3}}
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(len(d.paginated(pages.__getitem__, d.population_rows, 2)), 3)
            pages[2]["data"] = []
            with self.assertRaises(d.CollectError):
                d.paginated(pages.__getitem__, d.population_rows, 2)

    def test_changing_total_is_not_success(self):
        pages = {1: {"data": [{"a": 1}], "totalCount": 2},
                 2: {"data": [{"a": 2}], "totalCount": 3}}
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaises(d.CollectError):
            d.paginated(pages.__getitem__, d.population_rows, 1)

    def test_raw_text_codes_duplicates_and_newlines_preserved(self):
        rows = [{"코드": "00123", "이름": " 서울,상권\n가 ", "값": None}] * 2
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "raw.csv"
            result = d.export_csv(p, rows)
            self.assertTrue(p.read_bytes().startswith(b"\xef\xbb\xbf"))
            self.assertEqual(result["rows"], 2)
            with p.open(encoding="utf-8-sig", newline="") as f:
                back = list(csv.DictReader(f))
            self.assertEqual(back[0]["코드"], "00123")
            self.assertEqual(back[0]["이름"], rows[0]["이름"])
            self.assertEqual(back[0], back[1])

    def test_resume_reuses_only_valid_responses(self):
        c = d.Client({})
        raw = b'{"data":[{"a":1}],"totalCount":1}'
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "page.json"
            c.cached(p, lambda: (raw, json.loads(raw)), d.population_rows)
            c.cached(p, lambda: self.fail("cached page fetched again"), d.population_rows)
            self.assertEqual(p.read_bytes(), raw)
            p.write_text('{"error": "denied"}')
            with self.assertRaises(d.CollectError):
                c.cached(p, lambda: self.fail("invalid cache replaced silently"), d.population_rows)

    def test_rejected_response_and_secrets_never_saved(self):
        c = d.Client({"KEY": "fake-credential-value"})
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "page.json"
            raw = b'{"data":[{"x":"fake-credential-value"}],"totalCount":1}'
            with self.assertRaises(d.CollectError):
                c.cached(p, lambda: (raw, json.loads(raw)), d.population_rows)
            self.assertFalse(p.exists())
            with self.assertRaises(d.CollectError):
                c.cached(p, lambda: (b'{}', {}), d.population_rows)
            self.assertFalse(p.exists())

    def test_population_targets_sorted_and_missing_month_fails(self):
        spec = {"paths": {"/15097972/v1/new": {"get": {"summary": "인구_20260930"}},
                          "/15097972/v1/old": {"get": {"summary": "인구_20260831"}}}}
        self.assertEqual(d.population_targets(spec, "latest")[0][0], "20260930")
        self.assertEqual(len(d.population_targets(spec, "all")), 2)
        with self.assertRaises(d.CollectError):
            d.population_targets(spec, "202607")

    def test_sgis_wrong_level_and_duplicates_rejected(self):
        with self.assertRaises(d.CollectError):
            d.check_codes([{"adm_cd": "11010"}], 7, "11010")
        with self.assertRaises(d.CollectError):
            d.check_codes([{"adm_cd": "1101053"}] * 2, 7, "11010")
        self.assertEqual(d.check_codes([{"adm_cd": "11010530"}], (7, 8), "11010"), ["11010530"])

    def test_sgis_hierarchy_and_required_fields(self):
        class Fake(d.Client):
            def token_value(self): return "test-token"
            def get(self, url, params):
                code = params.get("adm_cd", "")
                rows = {"": [{"adm_cd": "11"}], "11": [{"adm_cd": "11010"}],
                        "11010": [{"adm_cd": "11010530", "corp_cnt": "8", "tot_worker": "30"}]}[code]
                obj = {"errCd": 0, "result": rows}
                return json.dumps(obj).encode(), obj
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            result = d.collect_sgis(Fake({}), Path(tmp), [2024])
            self.assertEqual(result["files"][0]["rows"], 1)
            self.assertEqual(result["files"][0]["count_check"], "not_available")

    def test_seoul_error_and_page_offsets(self):
        with self.assertRaises(d.CollectError):
            d.seoul_rows({"RESULT": {"CODE": "ERROR-300"}}, "x")
        class Fake(d.Client):
            def get(self, url, params=None):
                start = int(url.rstrip("/").split("/")[-2])
                end = int(url.rstrip("/").split("/")[-1])
                rows = [{"id": str(i)} for i in range(start, min(end, 1001)+1)]
                obj = {"subwayStationMaster": {"RESULT": {"CODE": "INFO-000"}, "row": rows, "list_total_count": 1001}}
                return json.dumps(obj).encode(), obj
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            result = d.collect_seoul(Fake({"SEOUL_OPEN_DATA_API_KEY": "fake-key-123"}), Path(tmp), "stations")
            self.assertEqual(result["rows"], 1001)


if __name__ == "__main__":
    unittest.main()
