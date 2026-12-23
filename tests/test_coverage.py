"""Synthetic cases, including negative controls and ambiguous publication records."""
from io import BytesIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/academic-reference-verifier/scripts"))
import arxiv_record
from check_bib import inspect, regressions, citation_coverage
from doi_record import compare, notices


def record(kind="misc", **fields):
    fields.setdefault("title", "Example title")
    body = ", ".join(k + "={" + v + "}" for k, v in fields.items())
    return inspect("@" + kind + "{sample, " + body + "}")[0]


def flags(**fields):
    return {a.split()[0] for a in record(**fields)["alerts"]}


class AuthorTests(unittest.TestCase):
    def test_group(self):
        self.assertIn("AUTH.GROUP", flags(author="Example Vision Labs"))
        self.assertFalse(flags(author="{Example Vision Labs} and {Research and Development Team}"))

    def test_repeated_author(self):
        self.assertIn("AUTH.DUPLICATE", flags(author="Li, X. and Li, Y. and Li, X"))
        self.assertFalse(flags(author="Li, X. and Li, Y."))

    def test_truncated(self):
        for value in ["Reed, A. et al.", "Reed, A. and others"]:
            self.assertIn("AUTH.TRUNCATED", flags(author=value))

    def test_separator(self):
        self.assertIn("AUTH.SEPARATOR", flags(author="First, A; Second, B"))
        self.assertFalse(flags(author="von Reed, Jr, A and Jean de la Mer"))

    def test_same_surname_wrong_initial(self):
        self.assertIn("check given name at position 1", compare(
            {"author": "Li, T."}, {"author": [{"family": "Li", "given": "Ming"}]}))

    def test_inverted_and_missing(self):
        authors = [{"family": "Zhou", "given": "Min"}, {"family": "Moss"}]
        hints = compare({"author": "Min, Zhou"}, {"author": authors})
        self.assertIn("check author count", hints)
        self.assertIn("check surnames and author order", hints)

    def test_corporate_crossref(self):
        self.assertEqual(compare({"title": "R", "author": "{A and B Lab}"},
                                 {"title": ["R"], "author": [{"name": "A and B Lab"}]}), [])


class FormattingTests(unittest.TestCase):
    def test_protection(self):
        for term in ("VisionID", "InfiniteYou", "EmoEdit", "CLIPstyler", "WebtoonMe",
                     "UniPortrait", "DreamO", "XVerse", "ArcFace", "SemEval-2019",
                     "EmoContext", "WikiArt", "W+", "ID", "GANs", "T2I", "DiT", "3D"):
            with self.subTest(term=term):
                self.assertIn("CASE.TERM", flags(title="Study of " + term))
                self.assertFalse(flags(title="Study of {" + term + "}"))

    def test_subtitle(self):
        self.assertIn("CASE.BLOCK", flags(title="Model: {An Example of Excessive Title Protection}"))
        self.assertFalse(flags(title="{Model}: An example of ordinary subtitle text"))

    def test_specials(self):
        self.assertIn("TEX.SPECIAL", flags(title="Art & science"))
        self.assertFalse(flags(title=r"Art \& science with $x_i$"))

    def test_truncated_pages(self):
        for pages in ("II-143--", "23–", "--24", "1---2"):
            self.assertIn("PAGE.TRUNCATED", flags(pages=pages))
        self.assertIn("PAGE.SINGLE", flags(pages="II-143"))
        for pages in ("II-143--II-150", "e132", "10", "11--18", "S1--S4"):
            self.assertFalse(flags(pages=pages))

    def test_descending_pages(self):
        self.assertIn("PAGE.ORDER", flags(pages="5413--5113"))

    def test_pmlr(self):
        self.assertTrue({"VENUE.CASE", "VENUE.VOLUME", "VENUE.PAGES"} <= flags(publisher="PmLR"))
        self.assertFalse(flags(series="PMLR", volume="235", pages="1--19"))

    def test_page_conventions(self):
        for venue in ("AAAI", "NeurIPS", "CVPR", "ICCV", "ICML"):
            self.assertIn("VENUE.PAGES", flags(booktitle=venue))
        self.assertFalse(flags(kind="inproceedings", author="Moss", year="2024", booktitle="ICLR"))
        self.assertFalse(flags(kind="inproceedings", author="Moss", year="2024", booktitle="AAAI", eid="1234"))

    def test_mixed_conventions(self):
        rows = inspect("@misc{a,title={X},booktitle={NeurIPS}}"
                       "@misc{b,title={Y},booktitle={Advances in Neural Information Processing Systems}}")
        self.assertTrue(any(a.startswith("VENUE.STYLE") for a in rows[1]["alerts"]))

    def test_workshop(self):
        self.assertTrue({"VENUE.SERIES", "VENUE.PAPER"} <= flags(series="CEUR-WS"))
        self.assertFalse(flags(series="CEUR-WS", volume="3015", eid="172"))

    def test_publisher_place(self):
        self.assertIn("VENUE.PLACE", flags(booktitle="LREC"))
        self.assertFalse(flags(kind="inproceedings", author="Moss", year="2024", booktitle="LREC", publisher="ELRA", address="Example City"))

    def test_chapter_and_thesis(self):
        self.assertTrue({"FIELD.BOOKTITLE", "FIELD.CHAPTER", "FIELD.PUBLISHER"}
                        <= flags(kind="incollection"))
        self.assertIn("FIELD.INSTITUTION", flags(kind="phdthesis"))
        self.assertFalse(flags(kind="incollection", crossref="parent"))

    def test_website(self):
        self.assertIn("DATE.WEB", flags(url="https://example.org"))
        self.assertFalse(flags(url="https://example.org", urldate="2025-03-01"))
        self.assertIn("DATE.INVALID", flags(urldate="2025-02-29"))
        self.assertIn("DATE.CONFLICT", flags(year="2021", date="2022-11"))

    def test_software(self):
        self.assertIn("RESOURCE.VERSION", flags(url="https://github.com/example/sample"))
        self.assertFalse(flags(kind="software", year="2024", version="2.0"))

    def test_url_doi(self):
        self.assertIn("DOI.CONFLICT", flags(url="https://doi.org/10.0000/a", doi="10.0000/b"))
        self.assertFalse(flags(url="https://doi.org/10.0000/A", doi="10.0000/a"))
        self.assertIn("URL.SCHEME", flags(url="https:/example.org"))


class EvidenceTests(unittest.TestCase):
    def test_year_and_issue(self):
        meta = {"published-print": {"date-parts": [[2020]]},
                "published-online": {"date-parts": [[2019]]}}
        self.assertIn("compare online and issue years before selecting edition",
                      compare({"year": "2019"}, meta))
        self.assertIn("check publication year", compare({"year": "2017"}, meta))

    def test_final_pages(self):
        hints = compare({"pages": "1--22"}, {"volume": "133", "issue": "8", "page": "5413-5434"})
        for issue in ("check missing volume", "check missing number", "compare pagination and edition"):
            self.assertIn(issue, hints)

    def test_chapter(self):
        self.assertIn("verify chapter, parent book, editors and publisher",
                      compare({}, {"type": "book-chapter"}))

    def test_notice_direction(self):
        for key in ("updated-by", "update-to"):
            hint, = notices({key: [{"type": "retraction", "DOI": "10.0000/a"}]})
            self.assertIn(key + " retraction", hint)
        self.assertFalse(list(notices({})))

    def test_preprint_link(self):
        hint, = notices({"relation": {"is-preprint-of": [{"id": "10.0000/b"}]}})
        self.assertIn("is-preprint-of 10.0000/b", hint)

    def test_extract_arxiv(self):
        self.assertEqual(record(journal="arXiv preprint arXiv:2301.12345v2")["arxiv_ids"],
                         ["2301.12345v2"])
        self.assertEqual(record(url="https://arxiv.org/pdf/hep-th/9901234.pdf")["arxiv_ids"],
                         ["hep-th/9901234"])
        self.assertIn("PREPRINT.CONFLICT", flags(eprint="2301.12345", note="arXiv:2301.12346"))
        self.assertIn("PREPRINT.ID", flags(archivePrefix="arXiv", eprint="123"))
        self.assertIn("PREPRINT.VERSION", flags(eprint="2301.12345", doi="10.0000/x"))

    @patch("arxiv_record.urlopen")
    def test_publication_leads(self, fetch):
        for extra, prompt in [("<comment>Accepted at a workshop</comment>", "Search"),
                              ("<doi>10.0000/x</doi>", "Confirm"),
                              ("<journal_ref>Sample 2025</journal_ref>", "Confirm")]:
            fetch.return_value = BytesIO(("<feed><entry><id>https://arxiv.org/abs/2301.12345v2</id>"
                                          "<title>A model</title><author><name>Reed</name></author>"
                                          + extra + "</entry></feed>").encode())
            self.assertTrue(arxiv_record.lookup("2301.12345")["next"].startswith(prompt))

    @patch("arxiv_record.urlopen")
    def test_pinned_version(self, fetch):
        fetch.return_value = BytesIO(b"<feed><entry><id>2301.12345v2</id></entry></feed>")
        with self.assertRaisesRegex(ValueError, "version"):
            arxiv_record.lookup("2301.12345v1")


class ProjectTests(unittest.TestCase):
    def test_key_case(self):
        a, b = inspect("@misc{abc,title={One}}@misc{ABC,title={Two}}")
        self.assertTrue(any(i.startswith("KEY.CASE") for i in b["alerts"]))

    def test_same_key_different_work(self):
        self.assertEqual(regressions([record(title="First")], [record(title="Second")]),
                         [("sample", "title")])
        self.assertFalse(regressions([record(title="Model")], [record(title="{Model}")]))

    def test_aux(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo.aux"
            path.write_text("\\citation{sample,missing}\n\\citation{*}\n"
                            "\\abx@aux@cite{0}{alias}\n\\@input{other.aux}\n")
            result = citation_coverage([path], [record(ids="alias")])
            self.assertEqual(result["missing"], ["missing"])
            self.assertTrue(result["wildcard"])
            self.assertFalse(result["not_explicitly_cited"])
            path.write_text("\\relax")
            with self.assertRaises(ValueError):
                citation_coverage([path], [record()])


class PublicationTests(unittest.TestCase):
    def test_unconfirmed_acceptance(self):
        self.assertIn("PREPRINT.STATUS", flags(note="Workshop presentation", eprint="2301.12345"))

    def test_repeated_preprint(self):
        rows = inspect("@misc{a,title={First},eprint={2301.12345v1}}"
                       "@misc{b,title={Second},note={arXiv:2301.12345v2}}")
        self.assertTrue(any(a.startswith("PREPRINT.REPEAT") for a in rows[1]["alerts"]))

    def test_mixed_edition(self):
        self.assertIn("FIELD.MIXED", flags(kind="article", journal="Vis", booktitle="Vis conference"))

    def test_notice(self):
        self.assertIn("NOTICE.STATUS", flags(note="Withdrawn by authors"))

    def test_editor_and_chapter_type(self):
        self.assertIn("FIELD.EDITOR", flags(kind="incollection", booktitle="Book"))
        self.assertIn("FIELD.TYPE", flags(kind="misc", booktitle="Book"))

    def test_ambiguous_page_digits(self):
        self.assertIn("compare pagination and edition", compare({"pages": "1--234"}, {"page": "12-34"}))
        self.assertNotIn("compare pagination and edition", compare({"pages": "1--234"}, {"page": "1-234"}))


class DemoTests(unittest.TestCase):
    def test_edge_cases(self):
        rows = inspect((ROOT / "examples/edge-cases.bib").read_text(encoding="utf-8"))
        self.assertEqual(len(rows), 4)
        self.assertEqual([len(row["alerts"]) for row in rows], [1, 1, 5, 1])
        self.assertEqual({a.split()[0] for row in rows for a in row["alerts"]},
                         {"AUTH.GROUP", "PAGE.TRUNCATED", "AUTH.DUPLICATE", "CASE.TERM",
                          "VENUE.CASE", "VENUE.VOLUME", "VENUE.PAGES", "DATE.WEB"})
