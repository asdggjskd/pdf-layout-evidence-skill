#!/usr/bin/env python3
"""Render a hash-bound PDF page region and optionally OCR only that region."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def overlap(first: list[float], second: list[float]) -> bool:
    return not (first[2] < second[0] or second[2] < first[0]
                or first[3] < second[1] or second[3] < first[1])


def run(command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout, check=False)


def parse_bbox(value: str) -> list[float]:
    try:
        box = [float(item.strip()) for item in value.split(",")]
    except ValueError as error:
        raise ValueError("--bbox must be x0,y0,x1,y1 in PDF points") from error
    if len(box) != 4 or not all(math.isfinite(item) for item in box):
        raise ValueError("--bbox must contain four finite numbers")
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError("--bbox must have positive width and height")
    return box


def ocr_region(image: Path, rendered_box: list[float], dpi: int, language: str,
               timeout: int) -> dict[str, Any]:
    tesseract = shutil.which("tesseract")
    if not tesseract:
        return {"status": "unavailable", "reason": "tesseract is not installed", "words": []}
    completed = run([tesseract, str(image), "stdout", "-l", language, "tsv"], timeout)
    if completed.returncode != 0:
        return {"status": "failed", "reason": completed.stderr.strip(), "words": []}
    words: list[dict[str, Any]] = []
    for row in csv.DictReader(io.StringIO(completed.stdout), delimiter="\t"):
        text = (row.get("text") or "").strip()
        if not text:
            continue
        try:
            confidence = float(row.get("conf", "-1"))
            left, top = float(row["left"]), float(row["top"])
            width, height = float(row["width"]), float(row["height"])
        except (KeyError, TypeError, ValueError):
            continue
        scale = 72.0 / dpi
        words.append({
            "text": text,
            "bbox": [rendered_box[0] + left * scale, rendered_box[1] + top * scale,
                     rendered_box[0] + (left + width) * scale, rendered_box[1] + (top + height) * scale],
            "ocr_confidence": confidence,
        })
    return {
        "status": "success" if words else "empty", "language": language,
        "words": words,
        "uncertainty": "OCR tokens are not verbatim until compared with region.png; confidence is not correctness.",
    }


def execute(args: argparse.Namespace) -> dict[str, Any]:
    if not 72 <= args.dpi <= 600 or args.padding < 0 or args.timeout <= 0:
        raise ValueError("Require 72 <= dpi <= 600, nonnegative padding, and a positive timeout")
    pdf = args.pdf.resolve()
    document_path = args.document.resolve()
    if not pdf.is_file() or not document_path.is_file():
        raise ValueError("Both --pdf and --document must name existing files")
    document = json.loads(document_path.read_text(encoding="utf-8-sig"))
    source_sha = sha256_file(pdf)
    if source_sha != document.get("source", {}).get("sha256"):
        raise ValueError("PDF SHA-256 does not match document.json; refusing to attach evidence to another source")
    pages = {int(page["page"]): page for page in document.get("pages", [])}
    all_blocks = {block.get("id"): (page, block) for page in document.get("pages", [])
                  for block in page.get("blocks", [])}
    if args.block_id:
        if args.block_id not in all_blocks:
            raise ValueError(f"Unknown block_id: {args.block_id}")
        owner, block = all_blocks[args.block_id]
        page_number = int(owner["page"])
        if args.page is not None and args.page != page_number:
            raise ValueError(f"Block {args.block_id} belongs to page {page_number}")
        box = [float(value) for value in block["bbox"]]
        padding = args.padding
        box = [box[0] - padding, box[1] - padding, box[2] + padding, box[3] + padding]
    else:
        if args.page is None or not args.bbox:
            raise ValueError("Provide --block-id or both --page and --bbox")
        page_number = args.page
        box = parse_bbox(args.bbox)
    if page_number not in pages:
        raise ValueError(f"Page {page_number} is absent from document.json")
    page = pages[page_number]
    width, height = float(page["width"]), float(page["height"])
    box = [max(0.0, box[0]), max(0.0, box[1]), min(width, box[2]), min(height, box[3])]
    if box[0] >= box[2] or box[1] >= box[3]:
        raise ValueError("Requested region is empty after clipping to the page")
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        raise RuntimeError("pdftoppm is unavailable; no region image was produced")
    if args.output_dir.exists() and (args.output_dir / "region.json").exists() and not args.force:
        raise ValueError("region.json already exists; choose a new output directory or explicitly use --force")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scale = args.dpi / 72.0
    left = max(0, math.floor(box[0] * scale))
    top = max(0, math.floor(box[1] * scale))
    right = math.ceil(box[2] * scale)
    bottom = math.ceil(box[3] * scale)
    crop_width, crop_height = max(1, right - left), max(1, bottom - top)
    prefix = args.output_dir / "region"
    completed = run([
        pdftoppm, "-f", str(page_number), "-l", str(page_number), "-r", str(args.dpi),
        "-x", str(left), "-y", str(top), "-W", str(crop_width), "-H", str(crop_height),
        "-png", "-singlefile", str(pdf), str(prefix),
    ], args.timeout)
    image = prefix.with_suffix(".png")
    if completed.returncode != 0 or not image.is_file():
        raise RuntimeError(f"Region rendering failed: {completed.stderr.strip() or 'no PNG output'}")
    rendered_box = [left / scale, top / scale, (left + crop_width) / scale, (top + crop_height) / scale]
    native_evidence = [{
        "block_id": block.get("id"), "bbox": block.get("bbox"),
        "raw_text": block.get("raw_text"), "text": block.get("text"),
        "continuous_text": block.get("continuous_text"),
    } for block in page.get("blocks", [])
        if isinstance(block.get("bbox"), list) and overlap(box, [float(v) for v in block["bbox"]])]
    ocr = (ocr_region(image, rendered_box, args.dpi, args.ocr_language, args.timeout)
           if args.ocr_language else {"status": "not_requested", "words": []})
    record = {
        "schema_version": "pdf-region-evidence/1.0",
        "status": "partial" if args.ocr_language and ocr["status"] != "success" else "success",
        "created_at": utc_now(),
        "source": {"file_name": pdf.name, "sha256": source_sha},
        "page": page_number, "block_id": args.block_id,
        "requested_bbox": box, "rendered_bbox": rendered_box,
        "coordinate_system": "PDF points; origin at top-left; [x0,y0,x1,y1]",
        "dpi": args.dpi, "image": image.name,
        "native_evidence": native_evidence, "ocr": ocr,
        "uncertainty": ["A rendered region supports visual inspection; it does not by itself verify a transcription."],
    }
    write_json(args.output_dir / "region.json", record)
    if args.ocr_language:
        write_json(args.output_dir / "ocr.json", ocr)
    return record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--document", type=Path, required=True)
    parser.add_argument("--page", type=int)
    parser.add_argument("--block-id")
    parser.add_argument("--bbox", help="x0,y0,x1,y1 in top-left PDF points")
    parser.add_argument("--padding", type=float, default=4.0)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--dpi", type=int, default=300)
    parser.add_argument("--ocr-language", default="", help="For example eng; empty disables OCR")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args(argv)
    try:
        record = execute(args)
        print(json.dumps({"status": record["status"], "page": record["page"],
                          "image": str(args.output_dir / "region.png"),
                          "ocr_status": record["ocr"]["status"]}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"status": "failed", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
