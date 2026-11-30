#!/usr/bin/env python3
"""Local regression tests; all PDF content and expected values are synthetic."""

from __future__ import annotations

import json
import os
import runpy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "pdf-layout-evidence"
PARSER = SKILL / "scripts" / "parse_pdf.py"
CONTRACT = SKILL / "scripts" / "result_contract.py"
REGION = SKILL / "scripts" / "render_region.py"
FIXTURES = ROOT / "tests" / "fixtures"
TEST_OUTPUT_ROOT = ROOT / "tests" / "outputs"
TEST_OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)
# Every invocation receives an isolated directory; reruns must not require deleting
# earlier evidence or bypassing the result contract's no-overwrite protection.
OUTPUTS = Path(tempfile.mkdtemp(prefix="run-", dir=TEST_OUTPUT_ROOT))
WORK = OUTPUTS / "work"


def run(command: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONUTF8="1")
    return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=False)


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


class PdfSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        made = run([sys.executable, str(ROOT / "tests" / "make_fixtures.py")])
        if made.returncode:
            raise RuntimeError(made.stderr)
        cls.synthetic_pdf = FIXTURES / "synthetic-two-column.pdf"
        cls.synthetic_out = OUTPUTS / "regression-synthetic"
        with tempfile.TemporaryDirectory(prefix="pdf-skill-unrelated-") as unrelated:
            cls.parsed = run([
                sys.executable, str(PARSER), "--pdf", str(cls.synthetic_pdf),
                "--output-dir", str(cls.synthetic_out), "--work-dir", str(WORK / "regression-synthetic"),
                "--render-pages", "1", "--glyph-repair", "plain-confirmed",
            ], cwd=Path(unrelated))
        cls.document = load(cls.synthetic_out / "document.json")
        cls.numeric_out = OUTPUTS / "numeric-continuation"
        cls.numeric_run = run([
            sys.executable, str(PARSER), "--pdf", str(FIXTURES / "synthetic-numeric-continuation.pdf"),
            "--output-dir", str(cls.numeric_out), "--work-dir", str(WORK / "numeric-continuation"),
            "--ocr", "off",
        ])
        cls.numeric_document = load(cls.numeric_out / "document.json")
        cls.mixed_out = OUTPUTS / "mixed-page"
        cls.mixed_run = run([
            sys.executable, str(PARSER), "--pdf", str(FIXTURES / "synthetic-mixed-page.pdf"),
            "--output-dir", str(cls.mixed_out), "--work-dir", str(WORK / "mixed-page"),
            "--ocr", "auto",
        ])
        cls.mixed_document = load(cls.mixed_out / "document.json")

    def test_positive_layout_and_evidence(self):
        self.assertEqual(self.parsed.returncode, 0, self.parsed.stderr)
        page = self.document["pages"][0]
        by_id = {block["id"]: block for block in page["blocks"]}
        text = "\n".join(by_id[block_id]["text"] for block_id in page["reading_order"])
        positions = [text.index(marker) for marker in ("L1", "L2", "L3", "R1", "R2", "R3")]
        self.assertEqual(positions, sorted(positions))
        self.assertEqual(len(page["reading_order"]), len(set(page["reading_order"])))
        expected_ids = {block["id"] for block in page["blocks"]
                        if block["kind"] not in {"header", "footer", "merged_part"}}
        self.assertEqual(set(page["reading_order"]), expected_ids)
        self.assertTrue(page["ordering_trace"])
        self.assertIn("1 Introduction", [section["title"] for section in self.document["sections"]])
        self.assertIn("2 Methods", [section["title"] for section in self.document["sections"]])
        self.assertIn("1 Introduction", (self.synthetic_out / "document.md").read_text(encoding="utf-8"))
        for block in page["blocks"]:
            self.assertEqual(block["source"]["page"], 1)
            self.assertEqual(len(block["source"]["bbox"]), 4)
        self.assertTrue((self.synthetic_out / "previews" / "page-0001.png").is_file())

    def test_table_and_special_characters(self):
        tables = self.document["table_candidates"]
        self.assertEqual(len(tables), 1)
        actual = [[cell["text"] for cell in row["cells"]] for row in tables[0]["rows"]]
        self.assertEqual(actual, [["Sample", "Alpha", "Beta"], ["S1", "1.0", "2.0"], ["S2", "3.0", "4.0"]])
        equations = self.document["equation_candidates"]
        self.assertEqual(len(equations), 1)
        self.assertIn("α + β = γ", equations[0]["raw_text"])
        self.assertEqual(equations[0]["label"], "1")

    def test_plain_confirmed_glyph_reconstruction(self):
        page = self.document["pages"][0]
        by_id = {block["id"]: block for block in page["blocks"]}
        text = "\n".join(by_id[block_id]["text"] for block_id in page["reading_order"])
        self.assertIn("verification", text)
        self.assertIn("scientific", text)
        self.assertNotIn("veri fi cation", text)
        self.assertNotIn("scienti fi c", text)
        affected_blocks = [block for block in page["blocks"] if "raw_text" in block]
        self.assertTrue(affected_blocks)
        self.assertTrue(any("veri fi cation" in block["raw_text"] for block in affected_blocks))
        affected_lines = [line for block in affected_blocks for line in block["lines"] if "raw_words" in line]
        self.assertTrue(all(len(line["raw_words"]) > len(line["words"]) for line in affected_lines))
        self.assertEqual(self.document["audit"]["touching_glyph_reconstruction_count"], 7)
        self.assertGreaterEqual(self.document["audit"]["internal_token_coverage"]["agreement"], 0.99)

        parser_module = runpy.run_path(str(PARSER))
        repair = parser_module["repair_touching_words"]
        def touching_page():
            words = [{"text": "ab", "bbox": [0, 0, 1, 1]},
                     {"text": "cd", "bbox": [1, 0, 2, 1]}]
            line = {"text": "ab cd", "words": words}
            block = {"id": "p0001-b0001", "text": "ab cd", "lines": [line], "uncertainty": []}
            return {"page": 1, "blocks": [block]}
        unconfirmed = touching_page()
        self.assertEqual(repair([unconfirmed], "unrelated"), [])
        self.assertEqual(unconfirmed["blocks"][0]["text"], "ab cd")
        self.assertNotIn("raw_words", unconfirmed["blocks"][0]["lines"][0])
        confirmed = touching_page()
        repairs = repair([confirmed], "abcd")
        self.assertEqual(len(repairs), 1)
        self.assertEqual(confirmed["blocks"][0]["text"], "abcd")
        self.assertEqual(confirmed["blocks"][0]["raw_text"], "ab cd")
        self.assertEqual(confirmed["blocks"][0]["lines"][0]["words"][0]["reconstructed_from"], ["ab", "cd"])

        def joining_page():
            return {"page": 1, "blocks": [{
                "id": "p0001-b0001", "text": "pre-\ntrained",
                "lines": [{"text": "pre-"}, {"text": "trained"}], "uncertainty": [],
            }]}
        join = parser_module["add_continuous_text"]
        joined_page = joining_page()
        joins = join([joined_page], "pretrained")
        self.assertEqual(joined_page["blocks"][0]["continuous_text"], "pretrained")
        self.assertEqual(joined_page["blocks"][0]["text"], "pre-\ntrained")
        self.assertTrue(joins[0]["hyphen_removed"])
        retained_page = joining_page()
        join([retained_page], "pre-trained")
        self.assertEqual(retained_page["blocks"][0]["continuous_text"], "pre-trained")
        unknown_page = joining_page()
        self.assertEqual(join([unknown_page], "unrelated"), [])
        self.assertEqual(unknown_page["blocks"][0]["continuous_text"], "pre- trained")

    def test_optional_raw_mode_preserves_bbox_text_layer(self):
        out = OUTPUTS / "default-raw-text"
        completed = run([
            sys.executable, str(PARSER), "--pdf", str(self.synthetic_pdf),
            "--output-dir", str(out), "--work-dir", str(WORK / "default-raw-text"),
            "--ocr", "off", "--glyph-repair", "off",
        ])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        document = load(out / "document.json")
        text = "\n".join(block["text"] for block in document["pages"][0]["blocks"])
        self.assertIn("veri fi cation", text)
        self.assertIn("scienti fi c", text)
        self.assertEqual(document["audit"]["touching_glyph_reconstruction_count"], 0)
        self.assertEqual(document["audit"]["touching_glyph_reconstruction_policy"], "off")

    def test_numeric_cells_not_headings_and_continuation(self):
        self.assertEqual(self.numeric_run.returncode, 0, self.numeric_run.stderr)
        tables = self.numeric_document["table_candidates"]
        self.assertEqual(len(tables), 2)
        self.assertEqual([table["label"] for table in tables], ["Table S1", "Table S1"])
        first, second = tables
        first_rows = [[cell["text"] for cell in row["cells"]] for row in first["rows"]]
        self.assertTrue(any(row and row[0] == "Gamma" for row in first_rows))
        self.assertTrue(any("71.4 74.9" in row for row in first_rows))
        supplemental = [row["cells"][0]["text"] for row in first["supplemental_rows"]]
        self.assertIn("Unmapped group", supplemental)
        self.assertFalse(any(row and row[0] == "Unmapped group" for row in first_rows))
        self.assertEqual(second["continues_table_id"], first["id"])
        self.assertEqual(first["continued_by_table_id"], second["id"])
        self.assertEqual(second["continuation_evidence"]["type"], "explicit_continuation_caption")
        for page in self.numeric_document["pages"]:
            for block in page["blocks"]:
                if block["kind"] == "heading":
                    self.assertTrue(any(character.isalpha() for character in block["text"]))
        self.assertIn("| Column 1 |", first["markdown"])

    def test_mixed_page_ocr_is_separate(self):
        self.assertEqual(self.mixed_run.returncode, 0, self.mixed_run.stderr)
        page = self.mixed_document["pages"][0]
        self.assertLess(page["native_word_count"], 20)
        self.assertIn(page["ocr"].get("scope"), {"separate_supplement"})
        self.assertTrue(all(block_id in {block["id"] for block in page["blocks"]}
                            for block_id in page["reading_order"]))
        self.assertTrue(all("-ocr" not in block_id for block_id in page["reading_order"]))
        supplement_ids = {block["id"] for block in page["ocr_blocks"]}
        self.assertFalse(supplement_ids.intersection(page["reading_order"]))
        self.assertTrue(any(note["type"] == "mixed_text_scan_risk" for note in self.mixed_document["uncertainty"]))
        self.assertTrue((self.mixed_out / "previews" / "page-0001.png").is_file())

    def test_evidence_audit_and_strict_quote(self):
        block = next(block for block in self.document["pages"][0]["blocks"]
                     if block["kind"] == "heading" and "Introduction" in block["text"])
        result_path = self.synthetic_out / "evidence-result.json"
        result = {
            "case_id": "synthetic-layout-001",
            "document": {"path": "document.json"}, "tables": [], "status": "success",
            "sources": [{"file_name": self.document["source"]["file_name"],
                         "sha256": self.document["source"]["sha256"]}],
            "uncertainty": [], "changes": [{"action": "synthetic_evidence_test"}],
            "evidence": {"page": 1, "block_id": block["id"], "bbox": block["bbox"],
                         "quote": "1 Introduction"},
        }
        save(result_path, result)
        valid = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                     "--result", str(result_path), "--document", str(self.synthetic_out / "document.json"),
                     "--report", str(self.synthetic_out / "evidence-validation.json")])
        self.assertEqual(valid.returncode, 0, valid.stdout + valid.stderr)
        self.assertGreaterEqual(load(self.synthetic_out / "evidence-validation.json")["evidence_checked_count"], 1)
        result["evidence"]["page"] = 2
        save(result_path, result)
        invalid = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                       "--result", str(result_path), "--document", str(self.synthetic_out / "document.json"),
                       "--report", str(self.synthetic_out / "evidence-invalid.json")])
        self.assertEqual(invalid.returncode, 1)
        result["evidence"]["page"] = 1
        result["evidence"]["quote"] = "quote absent from the synthetic source"
        save(result_path, result)
        strict = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                      "--result", str(result_path), "--document", str(self.synthetic_out / "document.json"),
                      "--strict-evidence", "--report", str(self.synthetic_out / "evidence-strict.json")])
        self.assertEqual(strict.returncode, 1)
        self.assertIn("quote", strict.stdout)

    def test_region_render_and_source_validation(self):
        block = self.document["pages"][0]["blocks"][0]
        out = OUTPUTS / "region"
        completed = run([sys.executable, str(REGION), "--pdf", str(self.synthetic_pdf),
                         "--document", str(self.synthetic_out / "document.json"),
                         "--block-id", block["id"], "--output-dir", str(out)])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertTrue((out / "region.png").is_file())
        record = load(out / "region.json")
        self.assertEqual(record["source"]["sha256"], self.document["source"]["sha256"])
        self.assertEqual(record["block_id"], block["id"])
        invalid = run([sys.executable, str(REGION), "--pdf", str(self.synthetic_pdf),
                       "--document", str(self.synthetic_out / "document.json"),
                       "--block-id", "not-a-block", "--output-dir", str(OUTPUTS / "region-invalid")])
        self.assertEqual(invalid.returncode, 2)

    def test_contract_init_success_and_missing_field(self):
        result_path = self.synthetic_out / "result.json"
        initialized = run([sys.executable, str(CONTRACT), "init", "--case", str(FIXTURES / "case.json"),
                           "--document", str(self.synthetic_out / "document.json"), "--result", str(result_path)])
        self.assertEqual(initialized.returncode, 0, initialized.stderr)
        result = load(result_path)
        self.assertEqual(result["case_id"], "synthetic-layout-001")
        self.assertIsNone(result["document"])
        self.assertEqual(result["status"], "partial")
        placeholder = load(result_path)
        placeholder["document"] = {"path": "document.json"}
        placeholder["tables"] = []
        placeholder["status"] = "success"
        save(result_path, placeholder)
        rejected = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                        "--result", str(result_path), "--report", str(self.synthetic_out / "validation-placeholder.json")])
        self.assertEqual(rejected.returncode, 1)
        self.assertIn("unfinished_case", rejected.stdout)
        save(result_path, result)
        result["document"] = {"path": "document.json", "sha256": self.document["source"]["sha256"]}
        result["tables"] = self.document["table_candidates"]
        result["status"] = "success"
        result["uncertainty"] = []
        result["changes"].append({"action": "synthetic_test_finalized"})
        populated_sources = result["sources"]
        result["sources"] = []
        save(result_path, result)
        empty_sources = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                             "--result", str(result_path), "--report", str(self.synthetic_out / "validation-empty-sources.json")])
        self.assertEqual(empty_sources.returncode, 1)
        self.assertIn("at least one source", empty_sources.stdout)
        result["sources"] = populated_sources
        save(result_path, result)
        checked = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                       "--result", str(result_path), "--report", str(self.synthetic_out / "validation.json")])
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        del result["tables"]
        save(result_path, result)
        failed = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                      "--result", str(result_path), "--report", str(self.synthetic_out / "validation-missing.json")])
        self.assertEqual(failed.returncode, 1)

    def test_undetermined_instead_of_fabrication(self):
        result_path = self.synthetic_out / "undetermined.json"
        result = {
            "case_id": "synthetic-layout-001", "document": None, "tables": None,
            "status": "undetermined", "sources": [],
            "uncertainty": [{"type": "insufficient_information", "message": "No readable source content was supplied."}],
            "changes": [{"action": "marked_undetermined"}],
        }
        save(result_path, result)
        checked = run([sys.executable, str(CONTRACT), "check", "--case", str(FIXTURES / "case.json"),
                       "--result", str(result_path), "--report", str(self.synthetic_out / "validation-undetermined.json")])
        self.assertEqual(checked.returncode, 0, checked.stdout + checked.stderr)
        self.assertIn("valid", checked.stdout)

    def test_missing_pdf_fails_nonzero_with_record(self):
        out = OUTPUTS / "missing"
        completed = run([sys.executable, str(PARSER), "--pdf", str(FIXTURES / "does-not-exist.pdf"),
                         "--output-dir", str(out), "--work-dir", str(WORK / "missing")])
        self.assertEqual(completed.returncode, 2)
        self.assertEqual(load(out / "document.json")["status"], "failed")

    def test_image_only_pdf_and_ocr_unavailable_path(self):
        source_image = self.synthetic_out / "previews" / "page-0001.png"
        scanned_pdf = FIXTURES / "synthetic-image-only.pdf"
        image = plt.imread(source_image)
        height, width = image.shape[:2]
        figure = plt.figure(figsize=(width / 180, height / 180), dpi=180)
        axis = figure.add_axes([0, 0, 1, 1])
        axis.imshow(image)
        axis.axis("off")
        figure.savefig(scanned_pdf, dpi=180)
        plt.close(figure)
        out = OUTPUTS / "image-only"
        completed = run([sys.executable, str(PARSER), "--pdf", str(scanned_pdf), "--output-dir", str(out),
                         "--work-dir", str(WORK / "image-only"), "--ocr", "auto"])
        self.assertEqual(completed.returncode, 0, completed.stderr)
        document = load(out / "document.json")
        self.assertEqual(document["pages"][0]["native_word_count"], 0)
        if shutil.which("tesseract"):
            self.assertIn(document["pages"][0]["ocr"]["status"], {"success", "empty", "failed"})
        else:
            self.assertEqual(document["pages"][0]["ocr"]["status"], "unavailable")
            self.assertEqual(document["status"], "partial")
        self.assertTrue(document["uncertainty"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
