#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_thin_pages.py — Offline thin-page and near-duplicate shingle auditor.
Pure Python 3.12 standard library. Zero third-party dependencies. Zero network calls.

Scans a static HTML or Markdown directory, strips sitewide chrome (script/style/nav/header/footer),
computes visible word counts and 5-gram shingle Jaccard similarity pairs, and emits advisory
keep / review-enrich / review-merge reports. Makes no ranking or indexing promises.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

SKIP_TAGS = frozenset({"script", "style", "noscript", "svg", "nav", "header", "footer"})
TOKEN_RE = re.compile(r"[a-z0-9]+")


class _BodyTextExtractor(HTMLParser):
    """Extracts visible main-body text while dropping navigation, header, footer, script, and style."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_stack: list[str] = []
        self._in_title = False
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = True
        if t in SKIP_TAGS:
            self._skip_stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = False
        if self._skip_stack and self._skip_stack[-1] == t:
            self._skip_stack.pop()

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)
            return
        if self._skip_stack:
            return
        cleaned = " ".join(data.split())
        if cleaned:
            self.text_parts.append(cleaned)


def extract_page_tokens(path: Path) -> tuple[str, list[str]]:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() in (".html", ".htm"):
        parser = _BodyTextExtractor()
        parser.feed(raw)
        parser.close()
        title = " ".join(" ".join(parser.title_parts).split()).strip()
        body = " ".join(parser.text_parts)
    else:
        # Strip YAML frontmatter and fenced code markers lightly
        body = re.sub(r"^---\s*\n.*?\n---\s*\n", "", raw, count=1, flags=re.DOTALL)
        m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
        title = m.group(1).strip() if m else path.stem
    tokens = TOKEN_RE.findall(body.lower())
    return title, tokens


def build_shingles(tokens: list[str], k: int = 5) -> set[tuple[str, ...]]:
    if len(tokens) < k:
        return {tuple(tokens)} if tokens else set()
    return {tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)}


def jaccard_similarity(a: set[tuple[str, ...]], b: set[tuple[str, ...]]) -> float:
    if not a and not b:
        return 0.0
    union = len(a | b)
    return round(len(a & b) / union, 4) if union else 0.0


def analyze_directory(
    dist_dir: Path,
    min_words: int = 180,
    near_dup_threshold: float = 0.80,
    partial_dup_threshold: float = 0.55,
    shingle_size: int = 5,
) -> dict[str, Any]:
    files = sorted(
        p
        for p in dist_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in (".html", ".htm", ".md")
    )

    pages: list[dict[str, Any]] = []
    shingle_map: dict[str, set[tuple[str, ...]]] = {}

    for fp in files:
        rel = str(fp.relative_to(dist_dir)).replace("\\", "/")
        title, tokens = extract_page_tokens(fp)
        wc = len(tokens)
        unique_ratio = round(len(set(tokens)) / wc, 3) if wc else 0.0
        shingles = build_shingles(tokens, k=shingle_size)
        shingle_map[rel] = shingles
        pages.append(
            {
                "path": rel,
                "title": title,
                "word_count": wc,
                "unique_token_ratio": unique_ratio,
                "is_thin": wc < min_words,
                "max_similarity": 0.0,
                "most_similar_peer": None,
                "decision": "keep",
                "reason": "Meets minimum visible word threshold with low overlap",
            }
        )

    duplicate_pairs: list[dict[str, Any]] = []
    page_by_path = {p["path"]: p for p in pages}
    rels = [p["path"] for p in pages]
    for i in range(len(rels)):
        for j in range(i + 1, len(rels)):
            p1, p2 = rels[i], rels[j]
            sim = jaccard_similarity(shingle_map[p1], shingle_map[p2])
            if sim > page_by_path[p1]["max_similarity"]:
                page_by_path[p1]["max_similarity"] = sim
                page_by_path[p1]["most_similar_peer"] = p2
            if sim > page_by_path[p2]["max_similarity"]:
                page_by_path[p2]["max_similarity"] = sim
                page_by_path[p2]["most_similar_peer"] = p1
            if sim >= partial_dup_threshold:
                kind = "near-duplicate" if sim >= near_dup_threshold else "partial-overlap"
                duplicate_pairs.append(
                    {
                        "page_a": p1,
                        "page_b": p2,
                        "similarity": sim,
                        "kind": kind,
                    }
                )

    duplicate_pairs.sort(key=lambda x: (-x["similarity"], x["page_a"], x["page_b"]))

    thin_count = 0
    near_dup_pages = 0
    for p in pages:
        if p["max_similarity"] >= near_dup_threshold:
            near_dup_pages += 1
            p["decision"] = "review-merge"
            p["reason"] = (
                f"Near-duplicate overlap ({p['max_similarity']:.2f}) with {p['most_similar_peer']}; "
                "review manually before merging"
            )
        elif p["is_thin"]:
            thin_count += 1
            p["decision"] = "review-enrich"
            p["reason"] = (
                f"Visible body word count {p['word_count']} is below threshold {min_words}; "
                "add concrete examples or mark review-noindex"
            )

    return {
        "dist_dir": str(dist_dir),
        "settings": {
            "min_words": min_words,
            "near_dup_threshold": near_dup_threshold,
            "partial_dup_threshold": partial_dup_threshold,
            "shingle_size": shingle_size,
        },
        "summary": {
            "total_pages": len(pages),
            "thin_pages": thin_count,
            "near_duplicate_pages": near_dup_pages,
            "flagged_pairs": len(duplicate_pairs),
        },
        "duplicate_pairs": duplicate_pairs,
        "pages": pages,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline thin-page and duplicate shingle checker.")
    parser.add_argument("--dist", type=Path, required=True, help="Static HTML/Markdown directory to scan")
    parser.add_argument("--min-words", type=int, default=180)
    parser.add_argument("--near-dup", type=float, default=0.80)
    parser.add_argument("--partial-dup", type=float, default=0.55)
    parser.add_argument("--json", action="store_true", dest="print_json")
    parser.add_argument("--strict", action="store_true", help="Exit 1 if thin or near-duplicate pages exist")
    args = parser.parse_args(argv)

    if not args.dist.exists() or not args.dist.is_dir():
        sys.stderr.write(f"[check_thin_pages] Directory not found: {args.dist}\n")
        return 2

    report = analyze_directory(
        args.dist,
        min_words=args.min_words,
        near_dup_threshold=args.near_dup,
        partial_dup_threshold=args.partial_dup,
    )
    if args.print_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        sm = report["summary"]
        print(
            f"[check_thin_pages] pages={sm['total_pages']} thin={sm['thin_pages']} "
            f"near_dup={sm['near_duplicate_pages']} pairs={sm['flagged_pairs']}"
        )
        for p in report["pages"]:
            if p["decision"] != "keep":
                print(f"  - [{p['decision']}] {p['path']} (words={p['word_count']}, sim={p['max_similarity']})")

    if args.strict and (
        report["summary"]["thin_pages"] > 0 or report["summary"]["near_duplicate_pages"] > 0
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
