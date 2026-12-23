"""Offline regression suite. All records are invented."""
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "skills/academic-reference-verifier/scripts"
sys.path.insert(0, str(SCRIPTS))
import check_bib
import doi_record

BEFORE = ROOT / "examples/before.bib"
AFTER = ROOT / "examples/after.bib"
DOI = "10.0000/fictional.prism"
RECORD = {"DOI": DOI, "title": ["Colour perception in PrismNet"],
          "author": [{"family": "Reed"}, {"family": "Moss"}]}


def run_check(*args):
    return subprocess.run([sys.executable, "-B", SCRIPTS / "check_bib.py", *args],
                          capture_output=True, text=True)


class InventoryTests(unittest.TestCase):
    def test_example_and_read_only_contract(self):
        original = BEFORE.read_bytes()
        result = run_check(BEFORE, "--json")
        self.assertEqual(result.returncode, 1)
        data = json.loads(result.stdout)
        self.assertEqual(data["entries"], 2)
        self.assertEqual(data["findings"], 2)
        self.assertIn("repeated doi", result.stdout)
        self.assertIn("page range", result.stdout)
        self.assertEqual(original, BEFORE.read_bytes())

    def test_fixed_example(self):
        result = run_check(AFTER, "--baseline", BEFORE)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Keys unchanged", result.stdout)

    def test_same_count_different_key(self):
        with TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "candidate.bib"
            candidate.write_text(AFTER.read_text().replace("reed2025", "reed2026"))
            result = run_check(candidate, "--baseline", AFTER)
            self.assertEqual(result.returncode, 2)
            self.assertIn("KEY DRIFT", result.stdout)

    def test_nested_braces_quotes_and_macros(self):
        source = '''
        % @misc{hidden, title={Hidden}}
        @string{v = "Vision"}
        @preamble{"A"}
        @comment{ @misc{skip, title={Nested}} }
        @misc(a, author={{A and B Lab}}, title="An {AI} study, {Part {II}}",
              journal=v # " Letters", year=2026, pages={II-143--II-150})
        '''
        row, = check_bib.inspect(source)
        self.assertEqual(row["fields"]["author"], "{A and B Lab}")
        self.assertEqual(row["unresolved"], ["journal"])
        self.assertEqual(row["alerts"], [])

    def test_malformed_entry(self):
        for value in ["@book{x,title={open}", '@misc{a,title="bad}',
                      "@article{x,title={a} year=2025}", ""]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                check_bib.inspect(value)

    def test_duplicate_keys_titles_and_fields(self):
        rows = check_bib.inspect("@misc{a,title={a}} @misc{a,title={b},Title={A}}")
        self.assertEqual(len(rows[1]["alerts"]), 3)

    def test_missing_title_and_invalid_doi(self):
        row, = check_bib.inspect("@article{a,doi={not a doi}}")
        self.assertIn("check missing or inherited title", row["alerts"])
        self.assertIn("check DOI syntax", row["alerts"])
        self.assertEqual(len(row["alerts"]), 5)


class EvidenceTests(unittest.TestCase):
    @patch("doi_record.urlopen")
    def test_wrong_work_and_request_scope(self, fetch):
        fetch.return_value = BytesIO(json.dumps({"message": RECORD}).encode())
        result = doi_record.report(DOI, BEFORE)
        self.assertEqual(fetch.call_args.args[0].full_url,
                         "https://api.crossref.org/works/10.0000%2Ffictional.prism")
        self.assertFalse(result["review"][0]["hints"])
        self.assertIn("check title and work identity", result["review"][1]["hints"])

    def test_author_order(self):
        fields = {"author": "Kai Moss and Lina Reed", "title": RECORD["title"][0]}
        self.assertIn("check surnames and author order", doi_record.compare(fields, RECORD))

    @patch("doi_record.urlopen")
    def test_unrelated_response(self, fetch):
        fetch.return_value = BytesIO(json.dumps({"message": RECORD}).encode())
        with self.assertRaises(ValueError):
            doi_record.lookup("10.0000/other")

    @patch("doi_record.urlopen")
    def test_no_request_for_invalid_identifier(self, fetch):
        with self.assertRaises(ValueError):
            doi_record.lookup("https://example.org")
        fetch.assert_not_called()

    def test_missing_metadata_is_not_a_match(self):
        self.assertEqual(len(doi_record.compare({}, {})), 2)
