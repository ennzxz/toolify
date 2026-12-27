import copy
import unittest
from catalogue_audit import audit

GOOD = {"id":"a", "title":"Test", "category":"Calcul", "description":"test",
        "mode":"Local", "version":1, "status":"Amélioré", "keywords":[],
        "permissions":[], "actions":[], "limits":{}, "inputs":[{"id":"x","type":"number"}],
        "outputs":[{"id":"out","type":"number"}]}

class AuditTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(audit([GOOD])["valid"], 1)
    def test_duplicate_ids(self):
        self.assertEqual(audit([GOOD, GOOD])["valid"], 0)
    def test_duplicate_titles_are_warning(self):
        x = copy.deepcopy(GOOD); x["id"] = "b"
        r = audit([GOOD, x]); self.assertEqual(r["valid"], 2); self.assertEqual(r["duplicate_titles"], {"Test":2})
    def test_invalid_mode(self):
        x = copy.deepcopy(GOOD); x["mode"] = "maybe"
        self.assertEqual(audit([x])["valid"], 0)
    def test_malformed_mode(self):
        x = copy.deepcopy(GOOD); x["mode"] = []
        self.assertEqual(audit([x])["valid"], 0)
    def test_missing_fields(self):
        self.assertEqual(audit([{}])["valid"], 0)
    def test_duplicate_input_ids(self):
        x = copy.deepcopy(GOOD); x["inputs"].append(x["inputs"][0])
        self.assertEqual(audit([x])["valid"], 0)
    def test_local_null_limits(self):
        x = copy.deepcopy(GOOD); x["limits"] = None
        self.assertEqual(audit([x])["valid"], 1)
    def test_ai_requires_limit(self):
        x = copy.deepcopy(GOOD); x["mode"] = "Workers AI"
        self.assertEqual(audit([x])["valid"], 0)
        x["limits"] = {"sharedRequests": 60}
        self.assertEqual(audit([x])["valid"], 1)
    def test_bad_top_level(self):
        self.assertTrue(audit({})["errors"])

if __name__ == "__main__":
    unittest.main()
