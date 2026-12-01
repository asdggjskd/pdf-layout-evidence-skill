#!/usr/bin/env python3
"""Initialize and validate case-specific result.json without inventing content."""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ALLOWED_STATUS = {"success", "partial", "undetermined", "refused", "failed"}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_json(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def contract_fields(contract: Any) -> list[str]:
    """Support the challenge's field map plus common list/JSON-Schema variants."""
    if isinstance(contract, dict):
        if isinstance(contract.get("properties"), dict):
            return list(contract["properties"])
        if "fields" in contract and len(contract) <= 3:
            return contract_fields(contract["fields"])
        metadata = {"$schema", "$id", "title", "description", "type", "required", "additionalProperties"}
        return [key for key in contract if key not in metadata]
    if isinstance(contract, list):
        fields = []
        for item in contract:
            if isinstance(item, str):
                fields.append(item)
            elif isinstance(item, dict):
                name = item.get("name") or item.get("field") or item.get("key")
                if isinstance(name, str):
                    fields.append(name)
        return fields
    return []


def initialize(case_path: Path, document_path: Path, result_path: Path, force: bool) -> int:
    if result_path.exists() and not force:
        raise ValueError(f"Refusing to overwrite existing result without --force: {result_path}")
    case = load_json(case_path)
    document = load_json(document_path)
    if not isinstance(case, dict) or "case_id" not in case:
        raise ValueError("case.json must be an object containing case_id")
    fields = contract_fields(case.get("output_contract", {}))
    if not fields:
        raise ValueError("No output_contract fields could be determined; inspect case.json manually")
    status = "failed" if document.get("status") == "failed" else "partial"
    result: dict[str, Any] = {field: None for field in fields}
    result["case_id"] = case["case_id"]
    result["status"] = status
    result["sources"] = [{
        "file_name": document.get("source", {}).get("file_name"),
        "sha256": document.get("source", {}).get("sha256"),
        "role": "primary_input",
    }]
    result["uncertainty"] = [{
        "type": "unfinished_case",
        "message": "Contract fields are initialized to null and must be populated from actual case materials.",
    }] + list(document.get("uncertainty", []))
    result["changes"] = [{"at": utc_now(), "action": "initialized_result",
                          "details": "Preserved every output_contract field; no field content has been inferred."}]
    write_json(result_path, result)
    print(json.dumps({"status": status, "result": str(result_path), "contract_fields": fields}, ensure_ascii=False))
    return 0


def is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def normalized_evidence_text(text: Any) -> str:
    """Normalize only compatibility characters and whitespace, never spelling or symbols."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(text))).strip()


def evidence_items(value: Any, path: str = "$") -> list[tuple[str, dict[str, Any]]]:
    """Locate evidence-like dictionaries without imposing a schema on contract fields."""
    found: list[tuple[str, dict[str, Any]]] = []
    if isinstance(value, dict):
        markers = {"block_id", "source_block_id", "quote", "snippet", "excerpt", "evidence_text", "verbatim"}
        if markers.intersection(value) or ("page" in value and "bbox" in value):
            found.append((path, value))
        for key, item in value.items():
            found.extend(evidence_items(item, f"{path}.{key}"))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            found.extend(evidence_items(item, f"{path}[{index}]"))
    return found


def boxes_overlap(first: list[float], second: list[float]) -> bool:
    return not (first[2] < second[0] or second[2] < first[0]
                or first[3] < second[1] or second[3] < first[1])


def audit_evidence(result: dict[str, Any], document: dict[str, Any],
                   strict: bool = False) -> tuple[list[str], list[str], list[dict[str, Any]]]:
    errors: list[str] = []
    warnings: list[str] = []
    checks: list[dict[str, Any]] = []
    block_map: dict[str, dict[str, Any]] = {}
    page_map: dict[int, dict[str, Any]] = {}
    page_text: dict[int, list[str]] = {}
    for page in document.get("pages", []):
        try:
            number = int(page["page"])
        except (KeyError, TypeError, ValueError):
            continue
        page_map[number] = page
        by_id = {block.get("id"): block for block in page.get("blocks", [])}
        ordered_ids = list(page.get("reading_order", [])) + list(page.get("peripheral_blocks", []))
        ordered_blocks = [by_id[block_id] for block_id in ordered_ids if block_id in by_id]
        ordered_blocks.extend(block for block in page.get("blocks", []) if block not in ordered_blocks)
        for block in ordered_blocks:
            block_id = block.get("id")
            if isinstance(block_id, str):
                block_map[block_id] = block
            page_text.setdefault(number, []).extend(
                str(block.get(key, "")) for key in ("raw_text", "text", "continuous_text") if block.get(key)
            )
        for block in page.get("ocr_blocks", []):
            block_id = block.get("id")
            if isinstance(block_id, str):
                block_map[block_id] = block
            page_text.setdefault(number, []).append(str(block.get("text", "")))
    for path, item in evidence_items(result):
        notes: list[str] = []
        item_errors: list[str] = []
        item_warnings: list[str] = []
        page_value = item.get("page")
        page_number: int | None = None
        if page_value is not None:
            if isinstance(page_value, bool) or not isinstance(page_value, int):
                item_errors.append("page must be an integer when supplied")
            else:
                page_number = page_value
                if page_map and page_number not in page_map:
                    item_errors.append(f"page {page_number} is outside the extracted document")
        block_id = item.get("block_id", item.get("source_block_id"))
        block = block_map.get(block_id) if isinstance(block_id, str) else None
        if block_id is not None and block is None:
            item_errors.append(f"block_id {block_id!r} was not found in document.json")
        if block is not None:
            block_page = block.get("page")
            if page_number is not None and block_page != page_number:
                item_errors.append(f"block_id {block_id!r} belongs to page {block_page}, not {page_number}")
            if page_number is None and isinstance(block_page, int):
                page_number = block_page
        bbox = item.get("bbox")
        parsed_bbox: list[float] | None = None
        if bbox is not None:
            try:
                if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                    raise ValueError("bbox must contain four numbers")
                parsed_bbox = [float(value) for value in bbox]
                if not all(math.isfinite(value) for value in parsed_bbox):
                    raise ValueError("bbox values must be finite")
                if parsed_bbox[0] > parsed_bbox[2] or parsed_bbox[1] > parsed_bbox[3]:
                    item_errors.append("bbox has reversed coordinates")
                elif page_number in page_map:
                    page = page_map[page_number]
                    width, height = float(page["width"]), float(page["height"])
                    if (parsed_bbox[0] < -1 or parsed_bbox[1] < -1
                            or parsed_bbox[2] > width + 1 or parsed_bbox[3] > height + 1):
                        item_errors.append(f"bbox exceeds page {page_number} bounds {width} x {height}")
                if block is not None and not boxes_overlap(parsed_bbox, [float(v) for v in block["bbox"]]):
                    item_errors.append(f"bbox does not overlap block_id {block_id!r}")
            except (KeyError, TypeError, ValueError) as error:
                item_errors.append(f"invalid bbox: {error}")
        quote = next((item[key] for key in ("quote", "snippet", "excerpt", "evidence_text", "verbatim")
                      if isinstance(item.get(key), str) and item[key].strip()), None)
        if quote is not None:
            normalized_quote = normalized_evidence_text(quote)
            candidates: list[str] = []
            if block is not None:
                referenced_blocks = [block]
                referenced_blocks.extend(block_map[source_id] for source_id in block.get("merged_from", [])
                                         if source_id in block_map)
                for referenced in referenced_blocks:
                    candidates.extend(str(referenced.get(key, "")) for key in ("raw_text", "text", "continuous_text"))
                    candidates.extend(str(line.get("raw_text", line.get("text", "")))
                                      for line in referenced.get("lines", []))
            elif block_id is None and page_number in page_text:
                # Page-wide matching is permitted only when no block was declared.
                candidates.append("\n".join(page_text[page_number]))
            matched = bool(normalized_quote) and any(
                normalized_quote in normalized_evidence_text(candidate) for candidate in candidates
            )
            notes.append("quote_matched" if matched else "quote_not_matched")
            if not matched:
                message = "quote was not found in the referenced extracted evidence; inspect the render or correct the quote"
                (item_errors if strict else item_warnings).append(message)
        file_name = item.get("file_name")
        sha256 = item.get("sha256")
        source = document.get("source", {})
        if sha256 is not None:
            if not isinstance(sha256, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256):
                item_errors.append("sha256 must be a 64-character hexadecimal digest when supplied")
            elif source.get("sha256") and sha256.lower() != str(source["sha256"]).lower():
                item_errors.append("source SHA-256 does not match document.json")
        for message in item_errors:
            errors.append(f"{path}: {message}")
        for message in item_warnings:
            warnings.append(f"{path}: {message}")
        checks.append({"path": path, "page": page_number, "block_id": block_id,
                       "bbox": parsed_bbox, "status": "error" if item_errors else ("warning" if item_warnings else "ok"),
                       "notes": notes + item_errors + item_warnings})
    return errors, warnings, checks


def audit_primary_sources(result: dict[str, Any], document: dict[str, Any]) -> list[str]:
    """Bind declared primary inputs to the parsed document, even without block markers."""
    sources = result.get("sources")
    items = sources if isinstance(sources, list) else ([sources] if isinstance(sources, dict) else [])
    source = document.get("source", {})
    expected_sha = source.get("sha256")
    expected_name = source.get("file_name")
    errors: list[str] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            continue
        primary = (
            item.get("role") == "primary_input" or len(items) == 1
            or (item.get("file_name") is not None and item.get("file_name") == expected_name)
        )
        if not primary:
            continue
        supplied_sha = item.get("sha256")
        if supplied_sha is None:
            continue
        path = f"$.sources[{index}]"
        if not isinstance(supplied_sha, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", supplied_sha):
            errors.append(f"{path}: primary source sha256 must be a 64-character hexadecimal digest")
        elif expected_sha and supplied_sha.lower() != str(expected_sha).lower():
            errors.append(f"{path}: primary source SHA-256 does not match document.json")
    return errors


def validate(case_path: Path, result_path: Path, report_path: Path,
             document_path: Path | None = None, strict_evidence: bool = False) -> int:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        case = load_json(case_path)
        result = load_json(result_path)
    except (OSError, json.JSONDecodeError) as error:
        report = {"status": "invalid", "errors": [f"JSON read failed: {error}"], "warnings": []}
        write_json(report_path, report)
        print(json.dumps(report, ensure_ascii=False), file=sys.stderr)
        return 2
    if not isinstance(case, dict) or not isinstance(result, dict):
        errors.append("case.json and result.json must both be JSON objects")
        fields: list[str] = []
    else:
        fields = contract_fields(case.get("output_contract", {}))
        if not fields:
            errors.append("No output_contract fields could be determined")
        if result.get("case_id") != case.get("case_id"):
            errors.append("case_id does not exactly match case.json")
        for field in fields:
            if field not in result:
                errors.append(f"Missing original output_contract field: {field}")
            elif is_missing(result[field]):
                if result.get("status") == "success":
                    errors.append(f"Unpopulated output_contract field: {field}")
                else:
                    warnings.append(f"Unpopulated field retained as incomplete rather than fabricated: {field}")
        status = result.get("status")
        if status not in ALLOWED_STATUS:
            errors.append(f"status must be one of {sorted(ALLOWED_STATUS)}")
        for required in ("sources", "uncertainty", "changes"):
            if required not in result:
                errors.append(f"Missing runtime field: {required}")
        if "sources" in result and not isinstance(result["sources"], (list, dict)):
            errors.append("sources must be a list or object")
        if "uncertainty" in result and not isinstance(result["uncertainty"], (list, dict, str)):
            errors.append("uncertainty must be a list, object or string")
        if "changes" in result and not isinstance(result["changes"], list):
            errors.append("changes must be a list")
        if status == "success":
            if not result.get("sources"):
                errors.append("success requires at least one source")
            final_uncertainty = result.get("uncertainty")
            unfinished = (
                (isinstance(final_uncertainty, dict) and final_uncertainty.get("type") == "unfinished_case")
                or (isinstance(final_uncertainty, list) and any(isinstance(item, dict) and item.get("type") == "unfinished_case" for item in final_uncertainty))
                or (isinstance(final_uncertainty, str) and "unfinished_case" in final_uncertainty)
            )
            if unfinished:
                errors.append("success cannot retain the unfinished_case initialization placeholder")
            if final_uncertainty:
                warnings.append("Review nonempty uncertainty records before claiming success")
        if status in {"partial", "undetermined", "refused", "failed"} and not result.get("uncertainty"):
            errors.append(f"{status} result must explain its limits in uncertainty")
    evidence_checks: list[dict[str, Any]] = []
    if document_path is not None and isinstance(result, dict):
        try:
            document = load_json(document_path)
            if not isinstance(document, dict):
                raise ValueError("document.json must be an object")
            evidence_errors, evidence_warnings, evidence_checks = audit_evidence(
                result, document, strict=strict_evidence
            )
            errors.extend(evidence_errors)
            warnings.extend(evidence_warnings)
            errors.extend(audit_primary_sources(result, document))
        except (OSError, ValueError, json.JSONDecodeError) as error:
            errors.append(f"Evidence document read failed: {error}")
    report = {
        "status": "valid" if not errors else "invalid",
        "case_id": case.get("case_id") if isinstance(case, dict) else None,
        "expected_contract_fields": fields,
        "errors": errors,
        "warnings": warnings,
        "evidence_checked_count": len(evidence_checks),
        "evidence_checks": evidence_checks,
        "checked_at": utc_now(),
        "scope": "Structural, honesty and supplied-evidence reference checks; scientific correctness and unmatched visual transcription still require review.",
    }
    write_json(report_path, report)
    print(json.dumps({"status": report["status"], "errors": errors, "warnings": warnings,
                      "evidence_checked_count": len(evidence_checks),
                      "report": str(report_path)}, ensure_ascii=False))
    return 0 if not errors else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    init_parser = subparsers.add_parser("init", help="Create an honest partial result containing all contract fields")
    init_parser.add_argument("--case", type=Path, required=True)
    init_parser.add_argument("--document", type=Path, required=True)
    init_parser.add_argument("--result", type=Path, required=True)
    init_parser.add_argument("--force", action="store_true")
    check_parser = subparsers.add_parser("check", help="Validate final result structure and status")
    check_parser.add_argument("--case", type=Path, required=True)
    check_parser.add_argument("--result", type=Path, required=True)
    check_parser.add_argument("--report", type=Path, required=True)
    check_parser.add_argument("--document", type=Path, default=None,
                              help="Optional parsed document.json for page/block/bbox/quote evidence auditing")
    check_parser.add_argument("--strict-evidence", action="store_true",
                              help="Treat unmatched evidence quotes as errors, not only warnings")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            return initialize(args.case, args.document, args.result, args.force)
        return validate(args.case, args.result, args.report, args.document, args.strict_evidence)
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(json.dumps({"status": "failed", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
