#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_internal_links.py — Offline static-site internal link graph & orphan finder.
Pure Python 3.12 standard library. Zero third-party dependencies. Zero network calls.

Detects orphan pages (0 inbound excluding root), near-orphans (1 inbound), dead ends
(0 outbound), and broken local links inside a built HTML folder.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from collections import deque
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(r"[a-z0-9]{3,}")
STOP_TOKENS = frozenset({"the", "and", "for", "with", "from", "index", "html", "page", "site"})


class _LinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links: list[str] = []
        self._in_title = False
        self.title_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t == "title":
            self._in_title = True
        if t == "a":
            attr_map = {k.lower(): (v or "") for k, v in attrs}
            rel = attr_map.get("rel", "").lower()
            href = attr_map.get("href", "").strip()
            if href and "nofollow" not in rel:
                self.links.append(href)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_parts.append(data)


def _route_for_file(rel_posix: str) -> str:
    if rel_posix == "index.html":
        return "/"
    if rel_posix.endswith("/index.html"):
        return "/" + rel_posix[: -len("index.html")]
    return "/" + rel_posix


def _normalize_target(current_route: str, href: str) -> str | None:
    h = href.strip()
    if not h or h.startswith("#"):
        return None
    lower = h.lower()
    if lower.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "data:")):
        return None
    parsed = urllib.parse.urlsplit(h)
    path = parsed.path
    if not path:
        return None
    joined = urllib.parse.urljoin(current_route, path)
    if not joined.startswith("/"):
        joined = "/" + joined
    # Normalize /foo/index.html -> /foo/
    if joined.endswith("/index.html"):
        joined = joined[: -len("index.html")]
    return joined


def _route_tokens(route: str, title: str) -> set[str]:
    raw = f"{route.replace('/', ' ').replace('-', ' ')} {title}".lower()
    return {t for t in TOKEN_RE.findall(raw) if t not in STOP_TOKENS}


def analyze_links(dist_dir: Path, ignore_routes: set[str] | None = None) -> dict[str, Any]:
    ignored = ignore_routes or set()
    html_files = sorted(dist_dir.rglob("*.html"))

    route_to_file: dict[str, str] = {}
    route_titles: dict[str, str] = {}
    raw_edges: dict[str, list[str]] = {}

    for fp in html_files:
        rel = str(fp.relative_to(dist_dir)).replace("\\", "/")
        route = _route_for_file(rel)
        route_to_file[route] = rel
        parser = _LinkParser()
        parser.feed(fp.read_text(encoding="utf-8", errors="replace"))
        parser.close()
        route_titles[route] = " ".join(" ".join(parser.title_parts).split()).strip()
        targets: list[str] = []
        for href in parser.links:
            norm = _normalize_target(route, href)
            if norm and norm != route:
                targets.append(norm)
        raw_edges[route] = targets

    known_routes = set(route_to_file.keys())
    inbound: dict[str, set[str]] = {r: set() for r in known_routes}
    outbound: dict[str, set[str]] = {r: set() for r in known_routes}
    broken: list[dict[str, str]] = []

    for src, targets in raw_edges.items():
        for tgt in targets:
            # Accept matching route with or without trailing slash
            resolved = tgt if tgt in known_routes else (tgt + "/" if tgt + "/" in known_routes else None)
            if resolved is None:
                broken.append({"source": src, "target": tgt})
                continue
            if resolved == src:
                continue
            outbound[src].add(resolved)
            inbound[resolved].add(src)

    # BFS click depth from "/"
    depth: dict[str, int | None] = {r: None for r in known_routes}
    if "/" in known_routes:
        depth["/"] = 0
        q: deque[str] = deque(["/"])
        while q:
            cur = q.popleft()
            cur_d = depth[cur]
            assert cur_d is not None
            for nxt in sorted(outbound[cur]):
                if depth[nxt] is None:
                    depth[nxt] = cur_d + 1
                    q.append(nxt)

    tokens_by_route = {r: _route_tokens(r, route_titles.get(r, "")) for r in known_routes}
    orphans: list[str] = []
    near_orphans: list[str] = []
    dead_ends: list[str] = []
    pages_out: list[dict[str, Any]] = []

    for r in sorted(known_routes):
        in_cnt = len(inbound[r])
        out_cnt = len(outbound[r])
        flags: list[str] = []
        suggestions: list[dict[str, Any]] = []

        if r != "/" and r not in ignored:
            if in_cnt == 0:
                orphans.append(r)
                flags.append("orphan")
            elif in_cnt == 1:
                near_orphans.append(r)
                flags.append("near-orphan")
        if out_cnt == 0 and len(known_routes) > 1:
            dead_ends.append(r)
            flags.append("dead-end")

        if "orphan" in flags or "near-orphan" in flags:
            r_toks = tokens_by_route[r]
            cands = []
            for peer in sorted(known_routes):
                if peer == r or peer in inbound[r]:
                    continue
                overlap = len(r_toks & tokens_by_route[peer])
                cands.append((overlap, peer))
            cands.sort(key=lambda x: (-x[0], x[1]))
            for ov, peer in cands[:2]:
                suggestions.append({"candidate_source": peer, "shared_tokens": ov})

        pages_out.append(
            {
                "route": r,
                "file": route_to_file[r],
                "inbound_count": in_cnt,
                "outbound_count": out_cnt,
                "depth_from_root": depth[r],
                "flags": flags,
                "suggested_sources": suggestions,
            }
        )

    return {
        "dist_dir": str(dist_dir),
        "summary": {
            "total_pages": len(known_routes),
            "orphan_count": len(orphans),
            "near_orphan_count": len(near_orphans),
            "dead_end_count": len(dead_ends),
            "broken_local_links": len(broken),
        },
        "broken_links": broken,
        "pages": pages_out,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline internal link graph and orphan finder.")
    parser.add_argument("--dist", type=Path, required=True, help="Static HTML directory to scan")
    parser.add_argument("--ignore", action="append", default=[], help="Route to exclude from orphan checks (repeatable, e.g. /thank-you/)")
    parser.add_argument("--json", action="store_true", dest="print_json")
    parser.add_argument("--strict", action="store_true", help="Exit 1 on broken links or orphans")
    args = parser.parse_args(argv)

    if not args.dist.exists() or not args.dist.is_dir():
        sys.stderr.write(f"[check_internal_links] Directory not found: {args.dist}\n")
        return 2

    report = analyze_links(args.dist, ignore_routes=set(args.ignore))
    if args.print_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        sm = report["summary"]
        print(
            f"[check_internal_links] pages={sm['total_pages']} orphans={sm['orphan_count']} "
            f"near_orphans={sm['near_orphan_count']} dead_ends={sm['dead_end_count']} "
            f"broken={sm['broken_local_links']}"
        )
        for b in report["broken_links"]:
            print(f"  - [broken] {b['source']} -> {b['target']}")

    if args.strict and (
        report["summary"]["broken_local_links"] > 0 or report["summary"]["orphan_count"] > 0
    ):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
