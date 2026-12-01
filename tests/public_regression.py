#!/usr/bin/env python3
"""Public BERT smoke regression; expected values come only from the public paper."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def cells(row: dict[str, Any]) -> list[str]:
    return [cell["text"] for cell in row["cells"]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--document", type=Path, required=True)
    parser.add_argument("--parser", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    document = json.loads(args.document.read_text(encoding="utf-8"))
    blocks = {block["id"]: (page, block) for page in document["pages"] for block in page["blocks"]}
    tables = {table["id"]: table for table in document["table_candidates"]}
    checks: list[dict[str, Any]] = []

    def check(name: str, condition: bool, observed: Any = None) -> None:
        checks.append({"name": name, "passed": bool(condition), "observed": observed})

    expected_parser = hashlib.sha256(args.parser.read_bytes()).hexdigest()
    check("parser_hash", document["source"].get("parser_sha256") == expected_parser,
          document["source"].get("parser_sha256"))
    check("eight_tables", len(tables) == 8, len(tables))
    check("ambiguous_task_hyphen", "task-specific architecture modifications" in blocks["p0001-b0006"][1]["continuous_text"])
    check("left_compound_hyphen", "left-to-right architecture" in blocks["p0001-b0011"][1]["continuous_text"])
    check("single_compound_hyphen", "single-model, single task" in blocks["p0006-b0011"][1]["continuous_text"])
    check("soft_hyphens_still_removed", all(token not in blocks["p0001-b0011"][1]["continuous_text"]
                                            for token in ("apply-ing", "down-stream")))
    check("raw_hyphen_retained", "task-\nspecific" in blocks["p0001-b0006"][1]["text"])
    side_page, side = blocks["p0001-b0004"]
    check("side_stamp_outside_body", side["kind"] == "side_peripheral"
          and side["id"] not in side_page["reading_order"] and side["id"] in side_page["peripheral_blocks"], side["kind"])
    footnote_page, footnote_label = blocks["p0003-b0078"]
    check("detached_footnote_label", footnote_label["kind"] == "merged_part"
          and footnote_label["id"] not in footnote_page["reading_order"]
          and "2 http://nlp.seas.harvard.edu/2018/04/03/attention.html" in blocks["p0003-b0077"][1]["text"])
    check("bottom_heading", "5 Ablation Studies" in [section["title"] for section in document["sections"]])
    check("merged_heading_views", blocks["p0007-b0043"][1]["continuous_text"] == "5 Ablation Studies")
    check("table_1_leading_empty", cells(tables["table-0001"]["rows"][1])[:2] == ["", "392k"],
          cells(tables["table-0001"]["rows"][1]))
    check("table_3_human_row", ["Human", "86.3", "89.0", "86.9", "89.5"] in
          [cells(row) for row in tables["table-0003"]["rows"]],
          [cells(row) for row in tables["table-0003"]["rows"]])
    check("table_3_row_count", tables["table-0003"]["row_count"] == 8, tables["table-0003"]["row_count"])
    check("table_4_header", cells(tables["table-0004"]["rows"][0]) == ["System", "Dev", "Test"],
          cells(tables["table-0004"]["rows"][0]))
    check("table_6_numeric_recovery", tables["table-0006"]["row_count"] == 8
          and tables["table-0006"]["column_count"] == 7
          and cells(tables["table-0006"]["rows"][2]) == ["3", "768", "12", "5.84", "77.9", "79.8", "88.4"],
          {"rows": tables["table-0006"]["row_count"], "columns": tables["table-0006"]["column_count"],
           "first_data": cells(tables["table-0006"]["rows"][2])})
    check("table_7_header_and_rows", tables["table-0007"]["row_count"] == 12
          and cells(tables["table-0007"]["rows"][0]) == ["System", "Dev F1", "Test F1"],
          {"rows": tables["table-0007"]["row_count"], "header": cells(tables["table-0007"]["rows"][0])})
    order_ok = True
    for page in document["pages"]:
        expected = {block["id"] for block in page["blocks"]
                    if block["kind"] not in {"header", "footer", "side_peripheral", "merged_part"}}
        order_ok = order_ok and len(page["reading_order"]) == len(set(page["reading_order"])) and set(page["reading_order"]) == expected
    check("lossless_unique_order", order_ok)
    check("numeric_blocks_not_headings", all(any(character.isalpha() for character in block["text"])
                                             for page in document["pages"] for block in page["blocks"]
                                             if block["kind"] == "heading"))
    check("table_word_conservation", all(row.get("word_conservation_checked")
                                         for table in tables.values() for row in table["rows"]
                                         if row.get("column_model") == "tablewide_x_gutters"))
    markdown = args.document.with_name("document.md").read_text(encoding="utf-8")
    check("markdown_parser_hash_and_heading", expected_parser in markdown and "5 Ablation Studies" in markdown)
    report = {
        "status": "valid" if all(item["passed"] for item in checks) else "invalid",
        "scope": "Public arXiv regression only; not a platform score or universal visual-accuracy measurement.",
        "passed": sum(item["passed"] for item in checks),
        "total": len(checks),
        "checks": checks,
        "parser_sha256": expected_parser,
        "table_counts": {table_id: {"rows": table["row_count"], "columns": table["column_count"]}
                         for table_id, table in tables.items()},
        "line_join_count": document["audit"]["plain_confirmed_line_join_count"],
        "ambiguous_line_join_count": sum(join.get("ambiguous", False)
                                         for change in document["changes"] if change["action"] == "create_continuous_text_view"
                                         for join in change["joins"]),
        "internal_token_coverage": document["audit"]["internal_token_coverage"],
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with args.report.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": report["status"], "passed": report["passed"], "total": report["total"],
                      "failed": [item["name"] for item in checks if not item["passed"]],
                      "report": str(args.report)}, ensure_ascii=False))
    return 0 if report["status"] == "valid" else 1


if __name__ == "__main__":
    raise SystemExit(main())
