import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))
sys.path.insert(0, str(ROOT / "tests"))

import fake_yandex  # noqa: E402
import yandex_search  # noqa: E402


class YandexMigrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server, yandex_search.BASE = fake_yandex.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        fake_yandex.Handler.seen.clear()

    def test_same_path_body_and_header(self):
        yandex_search.web_search("ski resorts kazakhstan", search_type="SEARCH_TYPE_KK", page=1, key="test-key", region="162")
        call = fake_yandex.Handler.seen[-1]
        self.assertEqual(call["path"], "/v2/web/search")
        self.assertEqual(call["auth"], "Api-Key test-key")
        self.assertEqual(call["body"]["query"], {"searchType": "SEARCH_TYPE_KK", "queryText": "ski resorts kazakhstan", "page": 1})
        self.assertEqual(call["body"]["region"], "162")
        self.assertEqual(call["body"]["responseFormat"], "FORMAT_XML")

    def test_documents_read_highlights_entities_and_missing_parts(self):
        docs, error = yandex_search.documents(yandex_search.web_search("ski resorts kazakhstan", key="k"))
        self.assertEqual(error, {})
        self.assertEqual(docs[0]["title"], "Ski resorts of Almaty & Shymbulak")
        self.assertEqual(docs[0]["modtime"], "20261120T000000")
        self.assertEqual(docs[1], {"url": "https://forum.example/t/7", "domain": "forum.example", "title": "",
                                   "passage": "", "modtime": ""})

    def test_no_results_is_error_15(self):
        docs, error = yandex_search.documents(yandex_search.web_search("nothing at all", key="k"))
        self.assertEqual(docs, [])
        self.assertEqual(error["code"], "15")
        self.assertEqual(yandex_search.documents(b""), ([], {}))

    def test_errors_keep_yandex_cloud_shape(self):
        with self.assertRaises(yandex_search.YandexError) as caught:
            yandex_search.web_search("q", key="")
        self.assertEqual((caught.exception.status, caught.exception.code), (401, 16))
        with self.assertRaises(yandex_search.YandexError) as caught:
            yandex_search.web_search("", key="k")
        self.assertEqual((caught.exception.status, caught.exception.code), (400, 3))

    def test_command_line(self):
        os.environ["SPECSTREAM_API_KEY"] = "k"
        out = io.StringIO()
        with redirect_stdout(out):
            self.assertEqual(yandex_search.main(["nothing", "at", "all"]), 0)
        self.assertIn("Yandex error 15", out.getvalue())


if __name__ == "__main__":
    unittest.main()
