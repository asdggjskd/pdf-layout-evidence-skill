#!/usr/bin/env python3
"""Layout-aware, evidence-linked PDF extraction using declared runtime tools."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import io
import json
import math
import re
import shutil
import subprocess
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = "3.0"
SECTION_WORDS = {
    "abstract", "introduction", "background", "methods", "method", "materials and methods",
    "results", "discussion", "conclusion", "conclusions", "references", "acknowledgments",
    "acknowledgements", "appendix", "supplementary information", "related work", "experiments",
    "experimental setup", "evaluation", "analysis", "limitations", "future work", "data availability",
    "摘要", "引言", "方法", "结果", "讨论", "结论", "参考文献", "致谢", "附录", "相关工作",
    "实验", "实验设置", "评估", "分析", "局限性",
}
CAPTION_RE = re.compile(
    r"^\s*(figure|fig\.?|table|tab\.?|图|表)\s*"
    r"([A-Za-z]?\d+(?:[.\-]\d+)*[A-Za-z]?|[IVX]+)(?=$|[^A-Za-z0-9])",
    re.I,
)
ABSTRACT_START_RE = re.compile(r"^\s*(?:abstract\b|摘要\s*[:：]?)", re.I)
EQUATION_LABEL_RE = re.compile(r"(?:\(([0-9]+(?:[.=-][0-9]+)*[A-Za-z]?)\)|\[([0-9]+(?:\.[0-9]+)*)\])\s*$")
SECTION_NUMBER_RE = re.compile(r"^\s*(\d+(?:\.\d+)*)(?:\)|\s+)\s*\S")
ROMAN_SECTION_RE = re.compile(r"^\s*([IVX]+)[.)]\s+\S")
CJK_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff]")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def write_json(path: Path, value: Any) -> None:
    write_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def descendants(element: ET.Element, name: str) -> Iterable[ET.Element]:
    return (node for node in element.iter() if local_name(node.tag) == name)


def as_float(element: ET.Element, name: str, default: float = 0.0) -> float:
    try:
        return float(element.attrib.get(name, default))
    except (TypeError, ValueError):
        return default


def bbox_of(element: ET.Element) -> list[float]:
    return [
        as_float(element, "xMin"), as_float(element, "yMin"),
        as_float(element, "xMax"), as_float(element, "yMax"),
    ]


def union_bbox(boxes: list[list[float]]) -> list[float]:
    if not boxes:
        return [0.0, 0.0, 0.0, 0.0]
    return [min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes)]


def join_words(words: list[dict[str, Any]]) -> str:
    result = ""
    for word in words:
        token = str(word.get("text", ""))
        if not token:
            continue
        if not result:
            result = token
            continue
        no_space = (
            (CJK_RE.search(result[-1]) and CJK_RE.search(token[0]))
            or token[0] in ",.;:!?，。；：！？、)]}％%"
            or result[-1] in "([{（【"
        )
        result += ("" if no_space else " ") + token
    return result


def normalized_edge_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"\d+", "<n>", text)
    return re.sub(r"\s+", " ", text).strip(" .-|—–_")


def parse_bbox_xhtml(path: Path) -> list[dict[str, Any]]:
    root = ET.parse(path).getroot()
    pages: list[dict[str, Any]] = []
    for page_index, page_node in enumerate(descendants(root, "page"), start=1):
        page: dict[str, Any] = {
            "page": page_index,
            "width": as_float(page_node, "width"),
            "height": as_float(page_node, "height"),
            "blocks": [],
            "native_block_order": [],
            "reading_order": [],
            "ordering_trace": [],
            "peripheral_blocks": [],
            "ocr": {"status": "not_requested"},
            "ocr_blocks": [],
        }
        for native_index, block_node in enumerate(descendants(page_node, "block")):
            lines: list[dict[str, Any]] = []
            for line_node in descendants(block_node, "line"):
                words: list[dict[str, Any]] = []
                for word_node in descendants(line_node, "word"):
                    token = "".join(word_node.itertext()).strip()
                    if token:
                        words.append({"text": token, "bbox": bbox_of(word_node)})
                if words:
                    lines.append({
                        "bbox": bbox_of(line_node) if "xMin" in line_node.attrib else union_bbox([w["bbox"] for w in words]),
                        "text": join_words(words),
                        "words": words,
                    })
            if not lines:
                continue
            block_id = f"p{page_index:04d}-b{native_index + 1:04d}"
            box = bbox_of(block_node) if "xMin" in block_node.attrib else union_bbox([line["bbox"] for line in lines])
            block = {
                "id": block_id,
                "page": page_index,
                "bbox": box,
                "native_index": native_index,
                "kind": "body",
                "text": "\n".join(line["text"] for line in lines),
                "lines": lines,
                "source": {
                    "page": page_index,
                    "bbox": box,
                    "coordinate_system": "PDF points; origin at top-left; [x0,y0,x1,y1]",
                    "extraction": "pdftotext -bbox-layout",
                },
                "uncertainty": [],
            }
            page["blocks"].append(block)
            page["native_block_order"].append(block_id)
        pages.append(page)
    return pages


def repair_touching_words(pages: list[dict[str, Any]], plain_text: str,
                          maximum_gap: float = 0.25) -> list[dict[str, Any]]:
    """Merge touching glyph fragments only when the plain layer confirms the whole token.

    The original words and text remain available on every affected line and block. No
    dictionary or scientific-language guess is used: an unconfirmed run is left unchanged.
    """
    plain_tokens = {
        unicodedata.normalize("NFKC", token)
        for token in plain_text.split()
        if token.strip()
    }
    repairs: list[dict[str, Any]] = []
    if not plain_tokens:
        return repairs
    for page in pages:
        for block in page["blocks"]:
            original_block_text = block["text"]
            block_changed = False
            for line_index, line in enumerate(block["lines"]):
                words = line["words"]
                if len(words) < 2:
                    continue
                raw_line_text = line["text"]
                raw_words = [dict(word) for word in words]
                rebuilt: list[dict[str, Any]] = []
                index = 0
                line_changed = False
                while index < len(words):
                    maximum_end = index + 1
                    while maximum_end < len(words):
                        gap = (words[maximum_end]["bbox"][0]
                               - words[maximum_end - 1]["bbox"][2])
                        if gap > maximum_gap:
                            break
                        maximum_end += 1
                    merged = False
                    for end in range(maximum_end, index + 1, -1):
                        group = words[index:end]
                        joined = "".join(str(word["text"]) for word in group)
                        normalized = unicodedata.normalize("NFKC", joined)
                        if not any(character.isalpha() for character in joined):
                            continue
                        if normalized not in plain_tokens:
                            continue
                        rebuilt.append({
                            "text": joined,
                            "bbox": union_bbox([word["bbox"] for word in group]),
                            "reconstructed_from": [word["text"] for word in group],
                        })
                        repairs.append({
                            "page": page["page"], "block_id": block["id"],
                            "line_index": line_index,
                            "raw_text": join_words(group), "text": joined,
                            "maximum_gap_points": maximum_gap,
                            "confirmation": "normalized token occurs in the same PDF's plain pdftotext output",
                        })
                        index = end
                        merged = True
                        line_changed = True
                        break
                    if not merged:
                        rebuilt.append(words[index])
                        index += 1
                if line_changed:
                    line["raw_text"] = raw_line_text
                    line["raw_words"] = raw_words
                    line["words"] = rebuilt
                    line["text"] = join_words(rebuilt)
                    block_changed = True
            if block_changed:
                block["raw_text"] = original_block_text
                block["text"] = "\n".join(line["text"] for line in block["lines"])
                block["uncertainty"].append(
                    "Touching glyph fragments were merged only where confirmed by the same PDF's plain text layer; "
                    "raw_text and raw_words are retained, and verbatim claims still require visual verification."
                )
    return repairs


def add_continuous_text(pages: list[dict[str, Any]], plain_text: str) -> list[dict[str, Any]]:
    """Add a line-joined reading view without changing raw block text.

    Plain-text token agreement is not sufficient to prove that a printed hyphen is
    disposable: Poppler can also delete hyphens from genuine compound words. Use
    unbroken bbox tokens and explicit compound-modifier evidence to distinguish the
    cases; retain ambiguous printed compounds and record every decision.
    """
    plain_tokens = {unicodedata.normalize("NFKC", token) for token in plain_text.split() if token.strip()}
    bbox_tokens = {
        unicodedata.normalize("NFKC", word["text"])
        for page in pages for block in page["blocks"] for line in block.get("lines", [])
        for word in line.get("words", [])
    }

    def lexical_key(token: str) -> str:
        normalized = unicodedata.normalize("NFKC", token)
        return re.sub(r"^[^\w]+|[^\w]+$", "", normalized, flags=re.UNICODE)

    joins: list[dict[str, Any]] = []
    for page in pages:
        for block in page["blocks"]:
            if block.get("merged_from"):
                block["continuous_text"] = block["text"]
                continue
            lines = [line["text"] for line in block["lines"]]
            if not lines:
                block["continuous_text"] = ""
                continue
            continuous = lines[0]
            for line_index, remaining in enumerate(lines[1:], start=1):
                left_match = re.search(r"(\S+)-$", continuous)
                right_match = re.match(r"(\S+)", remaining)
                if left_match and right_match and plain_tokens:
                    left_token = left_match.group(1)
                    right_token = right_match.group(1)
                    removed = left_token + right_token
                    retained = left_token + "-" + right_token
                    normalized_removed = unicodedata.normalize("NFKC", removed)
                    normalized_retained = unicodedata.normalize("NFKC", retained)
                    removed_support = normalized_removed in plain_tokens
                    retained_support = normalized_retained in plain_tokens
                    left_key, right_key = lexical_key(left_token), lexical_key(right_token)
                    removed_unbroken = normalized_removed in bbox_tokens
                    retained_unbroken = normalized_retained in bbox_tokens
                    compound_modifiers = {
                        "single", "multi", "cross", "task", "domain", "left", "right",
                        "state", "self", "semi", "sub", "super", "non", "inter", "intra",
                        "auto", "word", "sentence", "token", "model", "data", "knowledge",
                        "language", "question",
                    }
                    modifier_evidence = left_key.lower() in compound_modifiers and len(right_key) >= 2
                    strong_compound = retained_unbroken or "-" in left_token or modifier_evidence
                    selected = None
                    hyphen_removed = False
                    ambiguous = False
                    confirmation = ""
                    if removed_support and any(character.isalpha() for character in removed):
                        if strong_compound and not removed_unbroken:
                            selected = retained
                            ambiguous = True
                            confirmation = "Printed hyphen retained: compound-word evidence exists and no unbroken hyphen-removed bbox token was found"
                        else:
                            selected = removed
                            hyphen_removed = True
                            ambiguous = retained_support or retained_unbroken
                            confirmation = "Hyphen-removed form is supported by plain text and unbroken bbox evidence or lacks sufficient compound-word evidence"
                    elif retained_support and any(character.isalpha() for character in retained):
                        selected = retained
                        confirmation = "Hyphen-retained joined token occurs in the same PDF's plain pdftotext output"
                    if selected is not None:
                        continuous = continuous[:left_match.start()] + selected + remaining[right_match.end():]
                        joins.append({"page": page["page"], "block_id": block["id"],
                                      "line_index": line_index, "raw_left": left_match.group(0),
                                      "raw_right": right_token, "text": selected,
                                      "hyphen_removed": hyphen_removed, "ambiguous": ambiguous,
                                      "confirmation": confirmation})
                        continue
                continuous += " " + remaining
            block["continuous_text"] = continuous
            if joins and joins[-1].get("block_id") == block["id"]:
                block["line_joining_review"] = "continuous_text is a line-joined candidate; text retains the original line breaks; ambiguous compound hyphens remain printed."
    return joins


def mark_repeated_periphery(pages: list[dict[str, Any]]) -> None:
    occurrences: dict[str, list[tuple[dict[str, Any], str]]] = {}
    threshold = max(2, math.ceil(len(pages) * 0.45))
    for page in pages:
        width, height = page["width"], page["height"]
        for block in page["blocks"]:
            x0, y0, x1, y1 = block["bbox"]
            edge = None
            if y1 <= height * 0.12:
                edge = "header"
            elif y0 >= height * 0.88:
                edge = "footer"
            normalized = normalized_edge_text(block["text"])
            if edge and normalized:
                occurrences.setdefault(normalized, []).append((block, edge))
                compact = normalized.replace("<n>", "").strip()
                if not compact or re.fullmatch(r"(?:page|第|页|\W)+", compact):
                    block["kind"] = edge
                if (edge == "header" and y1 <= height * 0.055) or (edge == "footer" and y0 >= height * 0.945):
                    block["kind"] = edge
                    block["uncertainty"].append("Classified from the extreme page edge; verify if this is a title or footnote rather than running furniture.")
            side_margin = (
                (x1 <= width * 0.08 or x0 >= width * 0.92)
                and y1 - y0 >= height * 0.20 and x1 - x0 <= width * 0.06
                and y1 - y0 >= 4 * max(1.0, x1 - x0)
                and sum(len(line.get("words", [])) for line in block.get("lines", [])) >= 3
            )
            if side_margin:
                block["kind"] = "side_peripheral"
                block["uncertainty"].append("Tall narrow outer-margin text is retained outside body reading order; verify vertical stamps or margin notes against the render.")
    for entries in occurrences.values():
        if len(entries) >= threshold:
            for block, edge in entries:
                block["kind"] = edge
    for page in pages:
        page["peripheral_blocks"] = [b["id"] for b in page["blocks"] if b["kind"] in {"header", "footer", "side_peripheral"}]


def is_spanning(block: dict[str, Any], width: float) -> bool:
    x0, _, x1, _ = block["bbox"]
    return (x1 - x0 >= width * 0.58) and x0 <= width * 0.43 and x1 >= width * 0.57


def vertical_gutter(blocks: list[dict[str, Any]], width: float) -> tuple[float, float] | None:
    intervals = sorted((b["bbox"][0], b["bbox"][2]) for b in blocks)
    if len(intervals) < 2:
        return None
    covered_to = intervals[0][1]
    gaps: list[tuple[float, float]] = []
    for start, end in intervals[1:]:
        if start > covered_to:
            gaps.append((covered_to, start))
        covered_to = max(covered_to, end)
    central = [gap for gap in gaps if gap[1] - gap[0] >= max(10.0, width * 0.018)
               and gap[0] >= width * 0.20 and gap[1] <= width * 0.80]
    if not central:
        return None
    return max(central, key=lambda gap: gap[1] - gap[0])


def order_band(blocks: list[dict[str, Any]], width: float,
               trace: list[dict[str, Any]] | None = None, depth: int = 0) -> list[dict[str, Any]]:
    if len(blocks) < 2:
        return blocks[:]
    gutter = vertical_gutter(blocks, width)
    if gutter:
        middle = (gutter[0] + gutter[1]) / 2
        left = [b for b in blocks if (b["bbox"][0] + b["bbox"][2]) / 2 < middle]
        right = [b for b in blocks if (b["bbox"][0] + b["bbox"][2]) / 2 >= middle]
        if left and right and not any(b["bbox"][0] < gutter[1] and b["bbox"][2] > gutter[0] for b in blocks):
            if trace is not None:
                trace.append({"operation": "vertical_cut", "depth": depth,
                              "gutter": [round(gutter[0], 3), round(gutter[1], 3)],
                              "left_block_ids": [b["id"] for b in left],
                              "right_block_ids": [b["id"] for b in right]})
            return (order_band(left, width, trace, depth + 1)
                    + order_band(right, width, trace, depth + 1))
    ordered = sorted(blocks, key=lambda b: (round(b["bbox"][1], 1), b["bbox"][0], b["native_index"]))
    if trace is not None:
        trace.append({"operation": "top_left_fallback", "depth": depth,
                      "block_ids": [b["id"] for b in ordered]})
    return ordered


def merge_heading_parts(page: dict[str, Any]) -> None:
    """Join same-baseline section numbers and titles while retaining both native IDs."""
    candidates = [b for b in page["blocks"] if b["kind"] == "body"]
    for number in candidates:
        flat = re.sub(r"\s+", " ", number["text"]).strip()
        if not re.fullmatch(r"(?:\d+(?:\.\d+)*|[IVX]+)[.)]?", flat):
            continue
        if number["bbox"][1] < page["height"] * 0.09:
            continue
        center_y = (number["bbox"][1] + number["bbox"][3]) / 2
        titles = []
        for title in candidates:
            if title is number or title["kind"] != "body" or len(title["lines"]) > 2:
                continue
            title_text = re.sub(r"\s+", " ", title["text"]).strip()
            title_center = (title["bbox"][1] + title["bbox"][3]) / 2
            gap = title["bbox"][0] - number["bbox"][2]
            if (0 <= gap <= 36 and abs(title_center - center_y) <= 3.0
                    and 2 <= len(title_text) <= 160 and re.search(r"[A-Za-z\u3400-\u9fff]", title_text)
                    and not re.search(r"https?://|www\.|@", title_text, re.I)
                    and not re.search(r"[.!?。！？]$", title_text)):
                titles.append(title)
        if not titles:
            continue
        title = min(titles, key=lambda b: b["bbox"][0])
        merged_title = re.sub(r"\s+", " ", title["text"]).strip()
        number["merged_from"] = [number["id"], title["id"]]
        number["text"] = f"{flat} {merged_title}"
        number["continuous_text"] = number["text"]
        number["bbox"] = union_bbox([number["bbox"], title["bbox"]])
        number["source"]["bbox"] = number["bbox"]
        number["source"]["merged_native_block_ids"] = number["merged_from"]
        title["kind"] = "merged_part"
        title["merged_into"] = number["id"]


def merge_detached_line_labels(page: dict[str, Any]) -> None:
    """Attach same-baseline numeric footnote labels without duplicating source words."""
    blocks = page["blocks"]
    for label in blocks:
        if label["kind"] != "body" or len(label.get("lines", [])) != 1:
            continue
        label_text = label["text"].strip()
        if re.fullmatch(r"\d{1,2}", label_text) is None:
            continue
        label_box = label["bbox"]
        candidates: list[tuple[float, dict[str, Any], dict[str, Any], int]] = []
        for target in blocks:
            if target is label or target["kind"] != "body":
                continue
            for line_index, line in enumerate(target.get("lines", [])):
                if re.search(r"[A-Za-z\u3400-\u9fff]", line.get("text", "")) is None:
                    continue
                target_box = line["bbox"]
                gap = target_box[0] - label_box[2]
                vertically_aligned = (
                    label_box[1] >= target_box[1] - 4.0
                    and label_box[3] <= target_box[3] + 2.0
                    and label_box[3] - label_box[1] <= 0.85 * (target_box[3] - target_box[1])
                )
                if 0 <= gap <= 8.0 and vertically_aligned:
                    candidates.append((gap, target, line, line_index))
        if not candidates:
            continue
        gap, target, line, line_index = min(candidates, key=lambda item: item[0])
        original_text = line["text"]
        line["text"] = f"{label_text} {original_text}"
        line["bbox"] = union_bbox([label_box, line["bbox"]])
        line["merged_label"] = {
            "block_id": label["id"], "text": label_text, "bbox": label_box,
            "horizontal_gap": gap, "original_text": original_text,
        }
        # Source words remain in the original numeric block. Keeping them out of
        # line["words"] prevents double counting in token-conservation audits.
        target["text"] = "\n".join(item["text"] for item in target["lines"])
        target["bbox"] = union_bbox([target["bbox"], label_box])
        target["source"]["bbox"] = target["bbox"]
        target["source"].setdefault("merged_native_block_ids", []).append(label["id"])
        target.setdefault("merged_line_labels", []).append({
            "label_block_id": label["id"], "target_line_id": f"{target['id']}:line-{line_index + 1}",
        })
        label["kind"] = "merged_part"
        label["merged_into"] = target["id"]
        label["merged_into_line"] = line_index + 1


def order_page_blocks(page: dict[str, Any]) -> None:
    blocks = [b for b in page["blocks"] if b["kind"] not in {"header", "footer", "side_peripheral", "merged_part"}]
    width = page["width"]
    spanning = [b for b in blocks if is_spanning(b, width)]
    trace: list[dict[str, Any]] = []
    if not blocks:
        ordered: list[dict[str, Any]] = []
    elif not spanning:
        ordered = order_band(blocks, width, trace)
    else:
        # A block starting above a wide heading can vertically overlap it. Assigning
        # regular blocks by their vertical centers avoids both premature "before"
        # bands and duplicate membership in an overlap band.
        regular = [b for b in blocks if b not in spanning]
        spans = sorted(spanning, key=lambda b: ((b["bbox"][1] + b["bbox"][3]) / 2, b["bbox"][0]))
        ordered = []
        previous_y = float("-inf")
        for span in spans:
            span_y = (span["bbox"][1] + span["bbox"][3]) / 2
            band = [b for b in regular
                    if previous_y <= (b["bbox"][1] + b["bbox"][3]) / 2 < span_y]
            if band:
                trace.append({"operation": "horizontal_band", "before_spanning_block": span["id"],
                              "block_ids": [b["id"] for b in band]})
                ordered.extend(order_band(band, width, trace))
            ordered.append(span)
            trace.append({"operation": "spanning_block", "block_id": span["id"],
                          "center_y": round(span_y, 3)})
            previous_y = span_y
        tail = [b for b in regular if (b["bbox"][1] + b["bbox"][3]) / 2 >= previous_y]
        if tail:
            trace.append({"operation": "horizontal_band", "before_spanning_block": None,
                          "block_ids": [b["id"] for b in tail]})
            ordered.extend(order_band(tail, width, trace))
    if len(ordered) != len(blocks) or {b["id"] for b in ordered} != {b["id"] for b in blocks}:
        raise RuntimeError(f"Internal ordering invariant failed on page {page['page']}")
    for index, block in enumerate(ordered):
        block["reading_index"] = index
        if is_spanning(block, width):
            block["column"] = "spanning"
        elif (block["bbox"][0] + block["bbox"][2]) / 2 < width / 2:
            block["column"] = "left"
        else:
            block["column"] = "right"
    page["reading_order"] = [b["id"] for b in ordered]
    page["ordering_trace"] = trace


def is_numeric_table_block(block: dict[str, Any]) -> bool:
    """Recognize multi-line numeric matrix fragments without calling them footnotes."""
    lines = [re.sub(r"\s+", " ", line.get("text", "")).strip() for line in block.get("lines", [])]
    lines = [line for line in lines if line]
    if len(lines) < 2:
        return False
    return all(
        any(character.isdigit() for character in line)
        and re.fullmatch(r"[0-9\s.,;:%+\-−–—±<>≤≥=/()]+", line) is not None
        for line in lines
    )


def classify_blocks(page: dict[str, Any], in_references: bool = False) -> bool:
    by_id = {b["id"]: b for b in page["blocks"]}
    for block_id in page["reading_order"]:
        block = by_id[block_id]
        text = block["text"].strip()
        flat = re.sub(r"\s+", " ", text)
        lower = flat.lower().strip(" :.")
        line_count = len(block["lines"])
        numbered = SECTION_NUMBER_RE.match(flat)
        roman = ROMAN_SECTION_RE.match(flat)
        numbered_title_has_text = bool(
            numbered and re.search(r"[A-Za-z\u3400-\u9fff]", flat[numbered.end(1):])
        )
        merged_numbered_heading = bool(block.get("merged_from")) and numbered_title_has_text
        heading_position_ok = block["bbox"][1] < page["height"] * 0.80 or merged_numbered_heading
        if (line_count <= 3 and len(flat) <= 180 and heading_position_ok
                and ((numbered and numbered_title_has_text) or roman or lower in SECTION_WORDS)):
            block["kind"] = "heading"
            if numbered:
                block["section_level"] = numbered.group(1).count(".") + 1
            elif roman:
                block["section_level"] = 1
            else:
                block["section_level"] = 1
            in_references = lower in {"references", "参考文献"}
            continue
        caption = CAPTION_RE.match(flat)
        if caption:
            block["kind"] = "table_caption" if caption.group(1).lower().startswith(("table", "tab", "表")) else "figure_caption"
            block["label"] = f"{caption.group(1)} {caption.group(2)}"
            continue
        equation = EQUATION_LABEL_RE.search(flat)
        if equation and (len(flat) <= 500 or re.search(r"[=±×÷∑∫√≈≤≥→α-ωΑ-Ω]", flat)):
            block["kind"] = "equation_candidate"
            block["label"] = equation.group(1) or equation.group(2)
            block["uncertainty"].append("Text-layer equation candidate; verify every symbol and subscript against the page image.")
            continue
        y0 = block["bbox"][1]
        if (y0 >= page["height"] * 0.75 and re.match(r"^\s*(?:\d{1,2}|[*†‡§])\s+\S", flat)
                and len(flat) < 500 and not is_numeric_table_block(block)):
            block["kind"] = "footnote_candidate"
        elif in_references:
            block["kind"] = "reference"
    return in_references


def mark_front_matter(pages: list[dict[str, Any]]) -> dict[str, Any]:
    if not pages:
        return {"title_block_id": None, "other_block_ids": []}
    page = pages[0]
    by_id = {b["id"]: b for b in page["blocks"]}
    ordered = [by_id[block_id] for block_id in page["reading_order"]]
    candidates = []
    for block in ordered:
        flat = re.sub(r"\s+", " ", block["text"]).strip()
        first_words = " ".join(flat.split()[:3])
        abstract_boundary = (
            (block["kind"] == "heading" and flat.lower().strip(" :.") == "abstract")
            or bool(ABSTRACT_START_RE.match(flat))
            or (block["kind"] == "body" and (re.search(r"\babstract\b", first_words, re.I) or "摘要" in flat[:20]))
        )
        if abstract_boundary:
            break
        if block["kind"] == "body" and len(flat) >= 8 and block["bbox"][1] < page["height"] * 0.30:
            candidates.append(block)
    if not candidates:
        return {"title_block_id": None, "other_block_ids": []}
    title = min(candidates, key=lambda b: (b["bbox"][1], - (b["bbox"][2] - b["bbox"][0])))
    title["kind"] = "title_candidate"
    title["uncertainty"].append("Front-matter role inferred from position; verify title, authors and affiliations visually.")
    others = []
    for block in candidates:
        if block is not title:
            block["kind"] = "front_matter_candidate"
            block["uncertainty"].append("May contain authors, affiliations or correspondence; roles are not inferred from order alone.")
            others.append(block["id"])
    return {"title_block_id": title["id"], "other_block_ids": others}


def mark_figure_regions(page: dict[str, Any]) -> None:
    by_id = {b["id"]: b for b in page["blocks"]}
    ordered = [by_id[block_id] for block_id in page["reading_order"]]
    for position, caption in enumerate(ordered):
        if caption["kind"] != "figure_caption":
            continue
        region = []
        for block in reversed(ordered[:position]):
            if block["bbox"][3] > caption["bbox"][1] + 2:
                continue
            if block["kind"] in {"heading", "table_caption", "figure_caption", "equation_candidate"}:
                break
            if block["kind"] != "body":
                continue
            if caption.get("column") != "spanning" and block.get("column") != caption.get("column"):
                continue
            if len(block["text"]) > 450:
                break
            if caption["bbox"][1] - block["bbox"][3] > page["height"] * 0.40:
                break
            region.append(block)
        if len(region) >= 2:
            for block in region:
                block["kind"] = "figure_text"
                block["figure_caption_id"] = caption["id"]
                block["uncertainty"].append("Text lies in the region immediately before a figure caption; verify that it is part of the graphic.")


def line_cells(line: dict[str, Any]) -> list[dict[str, Any]]:
    words = sorted(line["words"], key=lambda w: w["bbox"][0])
    if len(words) < 2:
        return []
    positive_gaps = [words[i]["bbox"][0] - words[i - 1]["bbox"][2] for i in range(1, len(words))]
    ordinary = sorted(gap for gap in positive_gaps if gap >= 0)
    median = ordinary[len(ordinary) // 2] if ordinary else 0.0
    threshold = max(12.0, min(30.0, median * 2.8))
    groups: list[list[dict[str, Any]]] = [[words[0]]]
    for index in range(1, len(words)):
        gap = words[index]["bbox"][0] - words[index - 1]["bbox"][2]
        if gap >= threshold:
            groups.append([])
        groups[-1].append(words[index])
    if len(groups) < 2:
        return []
    return [{"text": join_words(group), "bbox": union_bbox([w["bbox"] for w in group])} for group in groups]


def align_tablewide_columns(rows: list[dict[str, Any]]) -> bool:
    """Assign fixed column indices from whitespace shared by the whole candidate table.

    Per-line gap thresholds can merge narrow numeric columns and cannot represent a
    leading empty cell. A global x-cut uses intervals from every row, then checks
    word conservation before replacing the provisional cells.
    """
    def numeric_token(word: dict[str, Any]) -> bool:
        return re.fullmatch(r"[<>=~±+\-−]?\d[\d.,:/%kKmM-]*", word["text"]) is not None

    geometry_rows = rows
    numeric_rows = [row for row in rows if sum(numeric_token(word) for word in row.get("_words", [])) >= 2]
    if len(numeric_rows) >= 3:
        # Multi-level headers and group labels can straddle narrow data-column
        # gutters. Infer cuts from numeric-rich data rows, then map every other
        # row back to those fixed columns. Text-only tables retain the all-row cut.
        geometry_rows = numeric_rows
    all_words = [word for row in geometry_rows for word in row.get("_words", [])]
    if len(all_words) < 4:
        return False
    intervals = sorted((float(word["bbox"][0]), float(word["bbox"][2])) for word in all_words)
    covered_to = intervals[0][1]
    gutters: list[tuple[float, float]] = []
    for start, end in intervals[1:]:
        if start - covered_to >= 4.0:
            gutters.append((covered_to, start))
        covered_to = max(covered_to, end)
    column_count = len(gutters) + 1
    if not 2 <= column_count <= 20:
        return False
    boundaries = [(start + end) / 2 for start, end in gutters]
    grouped_rows: list[list[list[dict[str, Any]]]] = []
    multi_cell_rows = 0
    for row in rows:
        groups: list[list[dict[str, Any]]] = [[] for _ in range(column_count)]
        for word in sorted(row.get("_words", []), key=lambda item: item["bbox"][0]):
            center = (float(word["bbox"][0]) + float(word["bbox"][2])) / 2
            column = 0
            while column < len(boundaries) and center > boundaries[column]:
                column += 1
            groups[column].append(word)
        expected = [word["text"] for word in sorted(row.get("_words", []), key=lambda item: item["bbox"][0])]
        observed = [word["text"] for group in groups for word in group]
        if expected != observed:
            raise RuntimeError("Table-wide column assignment failed word conservation")
        if sum(bool(group) for group in groups) >= 2:
            multi_cell_rows += 1
        grouped_rows.append(groups)
    if multi_cell_rows < 2:
        return False
    for row, groups in zip(rows, grouped_rows):
        cells = []
        for column, group in enumerate(groups):
            cells.append({
                "text": join_words(group) if group else "",
                "bbox": union_bbox([word["bbox"] for word in group]) if group else None,
                "column_index": column,
                "empty": not bool(group),
            })
        row["cells"] = cells
        row["nonempty_cell_count"] = sum(bool(group) for group in groups)
        row["column_model"] = "tablewide_x_gutters"
        row["word_conservation_checked"] = True
    return True


def finalize_row_columns(rows: list[dict[str, Any]]) -> None:
    """Use the global model when supported, otherwise retain provisional gap cells."""
    aligned = align_tablewide_columns(rows)
    if not aligned:
        for row in rows:
            for column, cell in enumerate(row["cells"]):
                cell["column_index"] = column
                cell["empty"] = not bool(cell["text"].strip())
            row["nonempty_cell_count"] = len(row["cells"])
            row["column_model"] = "per_line_gaps"
            row["word_conservation_checked"] = False
    for row in rows:
        row.pop("_words", None)


def geometric_table_rows(page: dict[str, Any], caption: dict[str, Any], direction: str) -> tuple[
        list[dict[str, Any]], list[str], list[dict[str, Any]]]:
    """Reconstruct row candidates and retain uncertain single-cell lines separately."""
    by_id = {b["id"]: b for b in page["blocks"]}
    ordered = [by_id[block_id] for block_id in page["reading_order"]]
    position = ordered.index(caption)
    candidates = list(reversed(ordered[:position])) if direction == "before" else ordered[position + 1:]
    selected: list[dict[str, Any]] = []
    for block in candidates:
        if direction == "before" and block["bbox"][3] > caption["bbox"][1] + 2:
            continue
        if direction == "after" and block["bbox"][1] < caption["bbox"][3] - 2:
            continue
        if block["kind"] in {"heading", "table_caption", "figure_caption", "figure_text", "footnote_candidate"}:
            break
        if block["kind"] not in {"body", "reference"}:
            continue
        if caption.get("column") != "spanning" and block.get("column") != caption.get("column"):
            continue
        distance = caption["bbox"][1] - block["bbox"][3] if direction == "before" else block["bbox"][1] - caption["bbox"][3]
        if distance > page["height"] * 0.40:
            break
        if len(block["text"]) > 900:
            break
        selected.append(block)
    line_items = []
    for block in selected:
        for line_index, line in enumerate(block["lines"]):
            center = (line["bbox"][1] + line["bbox"][3]) / 2
            line_items.append((center, block["id"], line_index, line))
    line_items.sort(key=lambda item: item[0])
    heights = sorted(line["bbox"][3] - line["bbox"][1] for _, _, _, line in line_items)
    tolerance = max(2.0, (heights[len(heights) // 2] if heights else 4.0) * 0.60)
    groups: list[dict[str, Any]] = []
    for center, block_id, line_index, line in line_items:
        if not groups or abs(center - groups[-1]["center"]) > tolerance:
            groups.append({"center": center, "lines": [], "block_ids": [], "line_ids": []})
        group = groups[-1]
        group["lines"].append(line)
        group["block_ids"].append(block_id)
        group["line_ids"].append(f"{block_id}:line-{line_index + 1}")
        count = len(group["lines"])
        group["center"] = ((group["center"] * (count - 1)) + center) / count
    candidate_rows: list[dict[str, Any]] = []
    for group in groups:
        segments: list[dict[str, Any]] = []
        for line in sorted(group["lines"], key=lambda item: item["bbox"][0]):
            if segments:
                gap = line["bbox"][0] - segments[-1]["bbox"][2]
            else:
                gap = float("inf")
            if segments and gap < 6.0:
                segments[-1]["words"].extend(line["words"])
                segments[-1]["bbox"] = union_bbox([segments[-1]["bbox"], line["bbox"]])
                segments[-1]["words"].sort(key=lambda w: w["bbox"][0])
            else:
                segments.append({"words": list(line["words"]), "bbox": line["bbox"]})
        cells: list[dict[str, Any]] = []
        for segment in segments:
            split = line_cells(segment)
            if split:
                cells.extend(split)
            else:
                cells.append({"text": join_words(segment["words"]), "bbox": segment["bbox"]})
        ids = list(dict.fromkeys(group["block_ids"]))
        candidate_rows.append({
            "block_ids": ids,
            "line_ids": list(dict.fromkeys(group["line_ids"])),
            "page": page["page"],
            "line_bbox": union_bbox([line["bbox"] for line in group["lines"]]),
            "cells": cells,
            "provisional_cell_count": len(cells),
            "_words": sorted([word for line in group["lines"] for word in line["words"]],
                             key=lambda word: word["bbox"][0]),
        })
    finalize_row_columns(candidate_rows)
    multi_cell_indexes = [index for index, row in enumerate(candidate_rows) if row["provisional_cell_count"] >= 2]
    if len(multi_cell_indexes) < 2:
        return [], [], []
    first, last = multi_cell_indexes[0], multi_cell_indexes[-1]
    rows = [row for row in candidate_rows if row["provisional_cell_count"] >= 2]
    supplemental_rows = []
    for index in range(first, last + 1):
        row = candidate_rows[index]
        if row["provisional_cell_count"] <= 1:
            supplemental_rows.append({**row, "row_status": "single_cell_uncertain"})
    row_block_ids = list(dict.fromkeys(block_id for row in rows for block_id in row["block_ids"]))
    return rows, row_block_ids, supplemental_rows


def table_markdown(rows: list[dict[str, Any]]) -> str:
    """Render every candidate row without declaring the first row a semantic header."""
    column_count = max((len(row["cells"]) for row in rows), default=0)
    if not column_count:
        return ""
    def render(values: list[str]) -> str:
        padded = values + [""] * (column_count - len(values))
        return "| " + " | ".join(re.sub(r"\s+", " ", value).replace("|", "\\|").strip()
                                  for value in padded) + " |"
    lines = [render([f"Column {index + 1}" for index in range(column_count)]),
             "| " + " | ".join(["---"] * column_count) + " |"]
    lines.extend(render([cell["text"] for cell in row["cells"]]) for row in rows)
    return "\n".join(lines)


def build_indexes(pages: list[dict[str, Any]]) -> dict[str, Any]:
    sections: list[dict[str, Any]] = []
    captions: list[dict[str, Any]] = []
    equations: list[dict[str, Any]] = []
    tables: list[dict[str, Any]] = []
    active_sections: list[dict[str, Any]] = []
    table_by_label: dict[str, dict[str, Any]] = {}
    for page in pages:
        by_id = {b["id"]: b for b in page["blocks"]}
        ordered = [by_id[block_id] for block_id in page["reading_order"]]
        for position, block in enumerate(ordered):
            kind = block["kind"]
            if kind == "heading":
                level = block.get("section_level", 1)
                while active_sections and active_sections[-1]["level"] >= level:
                    active_sections.pop()
                section = {
                    "id": f"section-{len(sections) + 1:04d}", "title": re.sub(r"\s+", " ", block["text"]),
                    "level": level, "heading_block_id": block["id"], "content_block_ids": [],
                    "source": block["source"],
                }
                sections.append(section)
                active_sections.append(section)
            elif active_sections and kind in {"body", "reference", "footnote_candidate"}:
                active_sections[-1]["content_block_ids"].append(block["id"])
            if kind in {"figure_caption", "table_caption"}:
                captions.append({"block_id": block["id"], "kind": kind, "label": block.get("label"),
                                 "text": block["text"], "source": block["source"]})
            if kind == "equation_candidate":
                equations.append({"block_id": block["id"], "label": block.get("label"),
                                  "raw_text": block.get("raw_text", block["text"]),
                                  "text": block["text"], "source": block["source"],
                                  "uncertainty": block["uncertainty"]})
            if kind == "table_caption":
                before_rows, before_ids, before_supplemental = geometric_table_rows(page, block, "before")
                after_rows, after_ids, after_supplemental = geometric_table_rows(page, block, "after")
                if len(before_rows) >= len(after_rows):
                    rows, row_block_ids = before_rows, before_ids
                    supplemental_rows, caption_position = before_supplemental, "below_table"
                else:
                    rows, row_block_ids = after_rows, after_ids
                    supplemental_rows, caption_position = after_supplemental, "above_table"
                if len(rows) >= 2:
                    for source_id in row_block_ids:
                        source_block = by_id[source_id]
                        if source_block["kind"] == "body":
                            source_block["kind"] = "table_text"
                            source_block["table_caption_id"] = block["id"]
                    label = block.get("label") or f"table-{len(tables) + 1}"
                    continued = bool(re.search(r"continued|continuation|\bcont\.?\b|续表", block["text"], re.I))
                    row_boxes = [row["line_bbox"] for row in rows + supplemental_rows]
                    table = {
                        "id": f"table-{len(tables) + 1:04d}", "label": label,
                        "page": page["page"],
                        "bbox": union_bbox(row_boxes),
                        "caption_block_id": block["id"], "source": block["source"],
                        "caption_position": caption_position,
                        "continued": continued, "continues_table_id": None,
                        "continued_by_table_id": None, "continuation_evidence": None,
                        "rows": rows, "supplemental_rows": supplemental_rows,
                        "row_block_ids": row_block_ids,
                        "row_count": len(rows), "column_count": max(len(row["cells"]) for row in rows),
                        "markdown": table_markdown(rows),
                        "structure_status": "candidate",
                        "uncertainty": [
                            "Rows use same-baseline grouping; cells use a table-wide x-gutter model when supported, otherwise per-line gaps.",
                            "Fixed column_index values preserve leading and internal empty cells; provisional row-level evidence controls supplemental-row status.",
                            "Single-cell lines between multi-cell rows are retained separately as supplemental_rows, not promoted to verified cells.",
                            "Merged cells, multi-level headers, alignment and empty cells require visual verification; Column N labels in Markdown are rendering labels only.",
                        ],
                    }
                    key = re.sub(r"\s+", " ", str(label).lower())
                    if continued and key in table_by_label:
                        previous = table_by_label[key]
                        table["continues_table_id"] = previous["id"]
                        previous["continued_by_table_id"] = table["id"]
                        evidence = {"type": "explicit_continuation_caption", "label": label,
                                    "caption_block_id": block["id"]}
                        table["continuation_evidence"] = evidence
                    table_by_label[key] = table
                    tables.append(table)
    figures = [{"caption_block_id": caption["block_id"], "label": caption["label"],
                "text": caption["text"], "source": caption["source"],
                "content_block_ids": [b["id"] for page in pages for b in page["blocks"]
                                      if b.get("figure_caption_id") == caption["block_id"]]}
               for caption in captions if caption["kind"] == "figure_caption"]
    return {"sections": sections, "captions": captions, "figures": figures,
            "equation_candidates": equations, "table_candidates": tables}


def run_command(command: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, check=False)


def tool_version(command: str, args: list[str]) -> str:
    executable = shutil.which(command)
    if not executable:
        return "unavailable"
    try:
        completed = run_command([executable, *args], 20)
        return (completed.stdout + completed.stderr).strip().splitlines()[0]
    except (OSError, subprocess.TimeoutExpired, IndexError):
        return "unknown"


def parse_page_selection(specification: str, page_count: int) -> list[int]:
    selected: set[int] = set()
    if not specification:
        return []
    for item in specification.split(","):
        item = item.strip()
        if not item:
            continue
        if "-" in item:
            start_text, end_text = item.split("-", 1)
            start, end = int(start_text), int(end_text)
            selected.update(range(start, end + 1))
        else:
            selected.add(int(item))
    invalid = [page for page in selected if page < 1 or page > page_count]
    if invalid:
        raise ValueError(f"Requested pages outside 1..{page_count}: {invalid}")
    return sorted(selected)


def ocr_page(pdf: Path, page: dict[str, Any], work_dir: Path, language: str, dpi: int,
             timeout: int) -> list[dict[str, Any]]:
    number = page["page"]
    tesseract = shutil.which("tesseract")
    pdftoppm = shutil.which("pdftoppm")
    if not tesseract or not pdftoppm:
        page["ocr"] = {"status": "unavailable", "reason": "tesseract and pdftoppm are required for automatic OCR"}
        return []
    work_dir.mkdir(parents=True, exist_ok=True)
    prefix = work_dir / f"page-{number:04d}"
    rendered = run_command([pdftoppm, "-f", str(number), "-l", str(number), "-r", str(dpi),
                            "-png", "-singlefile", str(pdf), str(prefix)], timeout)
    image = prefix.with_suffix(".png")
    if rendered.returncode != 0 or not image.exists():
        page["ocr"] = {"status": "failed", "reason": rendered.stderr.strip() or "page rendering failed"}
        return []
    recognized = run_command([tesseract, str(image), "stdout", "-l", language, "tsv"], timeout)
    if recognized.returncode != 0:
        page["ocr"] = {"status": "failed", "reason": recognized.stderr.strip() or "tesseract failed"}
        return []
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    confidences: list[float] = []
    for row in csv.DictReader(io.StringIO(recognized.stdout), delimiter="\t"):
        token = (row.get("text") or "").strip()
        if not token:
            continue
        try:
            confidence = float(row.get("conf", "-1"))
            scale = 72.0 / dpi
            word = {
                "text": token,
                "bbox": [float(row["left"]) * scale, float(row["top"]) * scale,
                         (float(row["left"]) + float(row["width"])) * scale,
                         (float(row["top"]) + float(row["height"])) * scale],
                "ocr_confidence": confidence,
            }
        except (KeyError, TypeError, ValueError):
            continue
        key = (row.get("block_num", "0"), row.get("par_num", "0"), row.get("line_num", "0"), row.get("page_num", "1"))
        grouped.setdefault(key, []).append(word)
        if confidence >= 0:
            confidences.append(confidence)
    lines_by_paragraph: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for (block_num, par_num, _, _), words in grouped.items():
        words.sort(key=lambda w: (w["bbox"][1], w["bbox"][0]))
        line = {"bbox": union_bbox([w["bbox"] for w in words]), "text": join_words(words), "words": words}
        lines_by_paragraph.setdefault((block_num, par_num), []).append(line)
    blocks: list[dict[str, Any]] = []
    for index, lines in enumerate(lines_by_paragraph.values(), start=1):
        lines.sort(key=lambda line: (line["bbox"][1], line["bbox"][0]))
        box = union_bbox([line["bbox"] for line in lines])
        block_id = f"p{number:04d}-ocr{index:04d}"
        blocks.append({
            "id": block_id, "page": number, "bbox": box, "native_index": len(page["blocks"]) + index - 1,
            "kind": "body", "text": "\n".join(line["text"] for line in lines), "lines": lines,
            "source": {"page": number, "bbox": box,
                       "coordinate_system": "PDF points; origin at top-left; [x0,y0,x1,y1]",
                       "extraction": f"tesseract TSV OCR at {dpi} dpi"},
            "uncertainty": ["OCR text is not verbatim until checked against the page image."],
        })
    mean = sum(confidences) / len(confidences) if confidences else None
    page["ocr"] = {
        "status": "success" if blocks else "empty", "language": language, "dpi": dpi,
        "mean_word_confidence": mean,
        "low_confidence_words": sum(1 for value in confidences if 0 <= value < 70),
    }
    return blocks


def render_pages(pdf: Path, pages: list[int], output_dir: Path, dpi: int, timeout: int) -> list[dict[str, Any]]:
    executable = shutil.which("pdftoppm")
    if not executable or not pages:
        return [{"page": page, "status": "unavailable" if not executable else "not_requested"} for page in pages]
    preview_dir = output_dir / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for page in pages:
        prefix = preview_dir / f"page-{page:04d}"
        completed = run_command([executable, "-f", str(page), "-l", str(page), "-r", str(dpi),
                                 "-png", "-singlefile", str(pdf), str(prefix)], timeout)
        target = prefix.with_suffix(".png")
        records.append({"page": page, "status": "success" if completed.returncode == 0 and target.exists() else "failed",
                        "path": str(target) if target.exists() else None,
                        "error": completed.stderr.strip() if completed.returncode != 0 else None})
    return records


def token_coverage(pages: list[dict[str, Any]], plain_text: str) -> dict[str, Any]:
    bbox_tokens = Counter(word["text"] for page in pages for block in page["blocks"]
                          if not str(block["id"]).startswith(f"p{page['page']:04d}-ocr")
                          for line in block["lines"] for word in line["words"])
    raw_bbox_word_count = sum(
        len(line.get("raw_words", line["words"]))
        for page in pages for block in page["blocks"]
        if not str(block["id"]).startswith(f"p{page['page']:04d}-ocr")
        for line in block["lines"]
    )
    plain_tokens = Counter(plain_text.split())
    matched = sum((bbox_tokens & plain_tokens).values())
    continuous_tokens = Counter(
        token for page in pages for block in page["blocks"]
        if not str(block["id"]).startswith(f"p{page['page']:04d}-ocr")
        for token in block.get("continuous_text", block["text"]).split()
    )
    continuous_matched = sum((continuous_tokens & plain_tokens).values())
    plain_total = sum(plain_tokens.values())
    return {
        "definition": "Multiset agreement between reconstructed bbox-layout words and pdftotext plain output; this is internal extractor consistency, not visual transcription accuracy.",
        "bbox_word_count": sum(bbox_tokens.values()),
        "raw_bbox_word_count": raw_bbox_word_count,
        "plain_word_count": plain_total,
        "matched_word_count": matched, "agreement": matched / plain_total if plain_total else None,
        "continuous_text_word_count": sum(continuous_tokens.values()),
        "continuous_text_matched_word_count": continuous_matched,
        "continuous_text_agreement": continuous_matched / plain_total if plain_total else None,
    }


def markdown_document(document: dict[str, Any]) -> str:
    lines = ["# Layout-aware PDF extraction", "",
             f"- Status: `{document['status']}`", f"- Source file: `{document['source']['file_name']}`",
             f"- Source SHA-256: `{document['source']['sha256']}`", 
             f"- Parser SHA-256: `{document['source'].get('parser_sha256', 'unrecorded')}`", "",
             "Coordinates are PDF points from the top-left: `[x0, y0, x1, y1]`. Candidate structures require visual verification.",
             "Body blocks below use the line-joined `continuous_text` view; original line breaks remain in `document.json` as `text`.", ""]
    for page in document["pages"]:
        lines.extend([f"## Page {page['page']}", "", f"Page size: {page['width']} × {page['height']} pt; native words: {page['native_word_count']}.", ""])
        by_id = {block["id"]: block for block in page["blocks"]}
        for block_id in page["reading_order"]:
            block = by_id[block_id]
            box = ", ".join(f"{value:.2f}" for value in block["bbox"])
            lines.extend([f"### {block_id} · {block['kind']}", "",
                          f"Source: page {page['page']}; bbox `[{box}]`; extraction: `{block['source']['extraction']}`.", "",
                          block.get("continuous_text", block["text"]), ""])
            for note in block["uncertainty"]:
                lines.extend([f"> Uncertainty: {note}", ""])
        for block_id in page["peripheral_blocks"]:
            block = by_id[block_id]
            lines.extend([f"### {block_id} · {block['kind']} (kept outside body order)", "", block["text"], ""])
        if page.get("ocr_blocks"):
            lines.extend([f"### Page {page['page']} OCR supplement (outside native reading order)", "",
                          "OCR is unverified and may duplicate native text; use the rendered page to resolve overlap.", ""])
            for block in page["ocr_blocks"]:
                lines.extend([f"#### {block['id']} · bbox `{block['bbox']}`", "", block["text"], ""])
    if document["table_candidates"]:
        lines.extend(["## Table candidates", ""])
        for table in document["table_candidates"]:
            lines.extend([f"### {table['id']} · {table['label']}", "",
                          f"Caption source: `{table['caption_block_id']}`; status: `{table['structure_status']}`; "
                          f"page: {table['page']}; bbox: `{table['bbox']}`.", ""])
            if table.get("continues_table_id"):
                lines.extend([f"Continues: `{table['continues_table_id']}`; evidence: explicit continuation caption.", ""])
            if table.get("continued_by_table_id"):
                lines.extend([f"Continued by: `{table['continued_by_table_id']}`.", ""])
            lines.extend([table["markdown"], ""])
            if table.get("supplemental_rows"):
                lines.extend(["#### Single-cell supplemental candidates", "",
                              "These lines are retained for review but are not asserted to be complete table rows.", ""])
                for row in table["supplemental_rows"]:
                    text = " ".join(cell["text"] for cell in row["cells"] if cell["text"]).replace("|", "\\|")
                    lines.append(f"- `{row['line_ids']}`: {text}")
                lines.append("")
            for note in table["uncertainty"]:
                lines.extend([f"> Uncertainty: {note}", ""])
    return "\n".join(lines).rstrip() + "\n"


def parse_pdf(args: argparse.Namespace) -> dict[str, Any]:
    pdf = args.pdf.resolve()
    if not pdf.is_file() or pdf.stat().st_size == 0:
        raise ValueError(f"PDF is missing or empty: {pdf}")
    pdftotext = shutil.which("pdftotext")
    if not pdftotext:
        raise RuntimeError("pdftotext is unavailable; use the declared PDF text tool or install Poppler before retrying")
    args.work_dir.mkdir(parents=True, exist_ok=True)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    bbox_path = args.work_dir / "bbox.xhtml"
    plain_path = args.work_dir / "plain.txt"
    command = [pdftotext, "-q", "-bbox-layout", "-enc", "UTF-8", str(pdf), str(bbox_path)]
    completed = run_command(command, args.timeout)
    if completed.returncode != 0 or not bbox_path.exists():
        raise RuntimeError(f"pdftotext bbox extraction failed: {completed.stderr.strip() or 'no XHTML output'}")
    plain = run_command([pdftotext, "-q", "-enc", "UTF-8", str(pdf), str(plain_path)], args.timeout)
    if plain.returncode != 0:
        raise RuntimeError(f"pdftotext plain extraction failed: {plain.stderr.strip()}")
    pages = parse_bbox_xhtml(bbox_path)
    if not pages:
        raise RuntimeError("No PDF pages were parsed")
    source_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    parser_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    uncertainties: list[dict[str, Any]] = []
    for page in pages:
        page["native_word_count"] = sum(len(line["words"]) for block in page["blocks"] for line in block["lines"])
        if args.ocr != "off" and page["native_word_count"] < 20:
            ocr_blocks = ocr_page(pdf, page, args.work_dir / "ocr", args.ocr_language, args.ocr_dpi, args.timeout)
            if page["native_word_count"] == 0:
                page["blocks"].extend(ocr_blocks)
                page["ocr"]["scope"] = "primary_text_layer"
                if page["ocr"]["status"] != "success":
                    uncertainties.append({"page": page["page"], "type": "missing_text_layer",
                                          "message": "No native words; automatic OCR did not produce a usable text layer."})
            else:
                # Keep mixed-page OCR outside native reading order. Otherwise the same
                # printed sentence can appear twice and OCR figure labels can replace
                # a valid embedded text layer without visual evidence.
                page["ocr_blocks"] = ocr_blocks
                page["ocr"]["scope"] = "separate_supplement"
                uncertainties.append({
                    "page": page["page"], "type": "mixed_text_scan_risk",
                    "ocr_supplement_block_count": len(ocr_blocks),
                    "message": "Fewer than 20 native words; OCR is a separate supplement, not merged into native reading order. Inspect the rendered page before using it.",
                })
        elif page["native_word_count"] < 20:
            uncertainties.append({"page": page["page"], "type": "low_text",
                                  "message": "Fewer than 20 native words; inspect for mixed text/scan content and render this page."})
        mark_repeated_periphery([page]) if len(pages) == 1 else None
    mark_repeated_periphery(pages) if len(pages) > 1 else None
    plain_text = plain_path.read_text(encoding="utf-8", errors="replace")
    glyph_repairs = (repair_touching_words(pages, plain_text)
                     if args.glyph_repair == "plain-confirmed" else [])
    for page in pages:
        merge_heading_parts(page)
        merge_detached_line_labels(page)
    line_joins = add_continuous_text(pages, plain_text)
    in_references = False
    for page in pages:
        for block in page["blocks"]:
            if block.get("merged_from") and block.get("continuous_text") != block.get("text"):
                raise RuntimeError(f"Merged heading text views are inconsistent: {block['id']}")
        order_page_blocks(page)
        in_references = classify_blocks(page, in_references)
        mark_figure_regions(page)
    front_matter = mark_front_matter(pages)
    coverage = token_coverage(pages, plain_text)
    replacement_count = sum(block["text"].count("\ufffd") for page in pages for block in page["blocks"])
    agreement = coverage.get("agreement")
    if agreement is not None and agreement < 0.98:
        uncertainties.append({"type": "extractor_disagreement", "agreement": agreement,
                              "message": "BBox and plain pdftotext word multisets disagree by more than 2%; inspect split glyphs and use page renders before claiming verbatim text."})
    if replacement_count:
        uncertainties.append({"type": "encoding", "count": replacement_count,
                              "message": "Replacement characters are present; affected glyphs need font/render inspection."})
    ambiguous_line_join_count = sum(bool(join.get("ambiguous")) for join in line_joins)
    detached_line_label_count = sum(len(block.get("merged_line_labels", []))
                                    for page in pages for block in page["blocks"])
    document: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "status": "partial" if uncertainties else "success",
        "source": {"file_name": pdf.name, "sha256": source_sha, "bytes": pdf.stat().st_size,
                   "parser_sha256": parser_sha},
        "created_at": utc_now(),
        "tools": {"pdftotext": tool_version("pdftotext", ["-v"]),
                  "pdftoppm": tool_version("pdftoppm", ["-v"]),
                  "tesseract": tool_version("tesseract", ["--version"])},
        "coordinate_system": "PDF points; origin at top-left; [x0,y0,x1,y1]",
        "pages": pages,
        "unextracted_regions": [
            {"page": note["page"], "reason": note["type"], "message": note["message"]}
            for note in uncertainties if "page" in note
        ],
        "front_matter": front_matter,
        "uncertainty": uncertainties,
        "audit": {"internal_token_coverage": coverage, "replacement_character_count": replacement_count,
                  "touching_glyph_reconstruction_count": len(glyph_repairs),
                  "touching_glyph_reconstruction_policy": args.glyph_repair,
                  "plain_confirmed_line_join_count": len(line_joins),
                  "ambiguous_line_join_count": ambiguous_line_join_count,
                  "detached_line_label_merge_count": detached_line_label_count,
                  "native_order_retained": True,
                  "ordering_note": "Reading order is a deterministic layout hypothesis; compare native_block_order and render ambiguous pages."},
        "changes": [{"at": utc_now(), "action": "initial_extraction",
                     "details": "Created structured blocks, evidence coordinates, layout indexes and audit."}]
                    + ([{"at": utc_now(), "action": "reconstruct_touching_glyphs",
                         "details": f"Merged {len(glyph_repairs)} touching fragment runs confirmed by the plain text layer; raw text and words retained.",
                         "repairs": glyph_repairs}] if glyph_repairs else [])
                    + ([{"at": utc_now(), "action": "create_continuous_text_view",
                          "details": f"Created line-joined block text with {len(line_joins)} evidence-checked hyphen joins ({ambiguous_line_join_count} ambiguous); original text and line breaks retained.",
                          "joins": line_joins}] if line_joins else []),
        "previews": [],
    }
    document.update(build_indexes(pages))
    selected = parse_page_selection(args.render_pages, len(pages))
    low_text = sorted({note["page"] for note in uncertainties if "page" in note})
    selected = sorted(set(selected).union(low_text))
    document["previews"] = render_pages(pdf, selected, args.output_dir, args.render_dpi, args.timeout)
    return document


def failure_document(pdf: Path, error: Exception) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION, "status": "failed",
        "source": {"file_name": pdf.name, "sha256": None, "bytes": None},
        "created_at": utc_now(), "tools": {}, "coordinate_system": None, "pages": [],
        "front_matter": {"title_block_id": None, "other_block_ids": []},
        "unextracted_regions": [],
        "sections": [], "captions": [], "figures": [], "equation_candidates": [], "table_candidates": [],
        "uncertainty": [{"type": "execution_failure", "message": str(error)}],
        "audit": {}, "changes": [{"at": utc_now(), "action": "extraction_failed", "details": str(error)}],
        "previews": [],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--work-dir", type=Path, required=True)
    parser.add_argument("--ocr", choices=["auto", "off"], default="auto")
    parser.add_argument("--glyph-repair", choices=["off", "plain-confirmed"], default="plain-confirmed",
                        help="Plain-text-confirmed touching-glyph reconstruction by default; off preserves bbox tokens")
    parser.add_argument("--ocr-language", default="eng", help="Installed Tesseract language expression, e.g. eng or chi_sim+eng")
    parser.add_argument("--ocr-dpi", type=int, default=300)
    parser.add_argument("--render-pages", default="", help="Comma-separated pages/ranges, e.g. 1,3-5; low-text pages are added automatically")
    parser.add_argument("--render-dpi", type=int, default=180)
    parser.add_argument("--timeout", type=int, default=120, help="Timeout in seconds for each external tool call")
    args = parser.parse_args(argv)
    try:
        document = parse_pdf(args)
        write_json(args.output_dir / "document.json", document)
        write_text(args.output_dir / "document.md", markdown_document(document))
        write_json(args.output_dir / "extraction_audit.json", {
            "status": document["status"], "source": document["source"], "tools": document["tools"],
            "page_count": len(document["pages"]), "audit": document["audit"],
            "uncertainty": document["uncertainty"], "previews": document["previews"],
            "counts": {"blocks": sum(len(page["blocks"]) for page in document["pages"]),
                       "sections": len(document["sections"]), "captions": len(document["captions"]),
                       "equation_candidates": len(document["equation_candidates"]),
                       "table_candidates": len(document["table_candidates"]),
                       "table_supplemental_rows": sum(len(table["supplemental_rows"]) for table in document["table_candidates"]),
                       "ocr_supplement_blocks": sum(len(page.get("ocr_blocks", [])) for page in document["pages"]),
                       "unextracted_regions": len(document["unextracted_regions"]),
                       "touching_glyph_reconstructions": document["audit"]["touching_glyph_reconstruction_count"],
                       "plain_confirmed_line_joins": document["audit"]["plain_confirmed_line_join_count"],
                       "ambiguous_line_joins": document["audit"]["ambiguous_line_join_count"],
                       "detached_line_label_merges": document["audit"]["detached_line_label_merge_count"]},
        })
        print(json.dumps({"status": document["status"], "pages": len(document["pages"]),
                          "document": str(args.output_dir / "document.json")}, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RuntimeError, ET.ParseError, subprocess.TimeoutExpired) as error:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        document = failure_document(args.pdf, error)
        write_json(args.output_dir / "document.json", document)
        write_text(args.output_dir / "document.md", f"# PDF extraction failed\n\n{html.escape(str(error))}\n")
        print(json.dumps({"status": "failed", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
