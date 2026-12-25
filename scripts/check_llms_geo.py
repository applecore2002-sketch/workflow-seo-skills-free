#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
check_llms_geo.py — Offline /llms.txt, robots.txt AI-crawler, and direct-answer HTML checker.
Pure Python 3.12 standard library. Zero third-party dependencies. Zero network calls.

Checks format hygiene and crawler directives locally. Makes no ranking, traffic, or
AI-citation guarantees.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

CRITICAL_AI_BOTS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "Claude-SearchBot",
    "PerplexityBot",
)

MD_LINK_RE = re.compile(r"^\s*-\s*\[([^\]]+)\]\(([^)]+)\)(?:\s*:\s*(.*))?\s*$")
HTML_TAG_RE = re.compile(r"<[a-zA-Z][^>]*>")
UNVERIFIED_CLAIM_RE = re.compile(
    r"\b(?:\d{1,4}\s*ms\b|guaranteed\s+#?1|guaranteed\s+rankings?|100%\s+cited)\b",
    re.IGNORECASE,
)


class _HeadingLeadParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._cap: str | None = None
        self._buf: list[str] = []
        self._skip = 0
        self.h1s: list[str] = []
        self.paragraphs: list[str] = []
        self.canonical = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}
        if t in ("script", "style", "noscript", "svg"):
            self._skip += 1
            return
        if t == "link" and "canonical" in attr_map.get("rel", "").lower().split():
            if not self.canonical:
                self.canonical = attr_map.get("href", "").strip()
        if t in ("h1", "p") and self._cap is None:
            self._cap = t
            self._buf = []

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in ("script", "style", "noscript", "svg"):
            if self._skip > 0:
                self._skip -= 1
            return
        if self._cap == t:
            txt = " ".join("".join(self._buf).split()).strip()
            if txt:
                if t == "h1":
                    self.h1s.append(txt)
                elif t == "p":
                    self.paragraphs.append(txt)
            self._cap = None
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._skip > 0:
            return
        if self._cap is not None:
            self._buf.append(data)


def validate_llms_txt(text: str, expected_host: str | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    lines = [ln.rstrip("\r") for ln in text.splitlines()]
    non_empty = [ln.strip() for ln in lines if ln.strip()]

    if not non_empty:
        return {"passed": False, "link_count": 0, "errors": ["llms.txt is empty"], "warnings": []}

    if not non_empty[0].startswith("# "):
        errors.append("Line 1 must start with an H1 site name ('# Site Name')")

    if not any(ln.startswith("> ") for ln in non_empty[1:6]):
        warnings.append("Missing blockquote summary ('> ...') near top of llms.txt")

    if HTML_TAG_RE.search(text):
        errors.append("llms.txt must be plain text / Markdown with no HTML tags")

    link_count = 0
    seen_urls: set[str] = set()
    for ln in lines:
        m = MD_LINK_RE.match(ln)
        if not m:
            continue
        link_count += 1
        title, url, desc = m.group(1).strip(), m.group(2).strip(), (m.group(3) or "").strip()
        if not url.startswith("https://"):
            errors.append(f"Non-HTTPS or relative URL in llms.txt: {url}")
        elif expected_host:
            parsed = urllib.parse.urlsplit(url)
            if parsed.netloc.lower() != expected_host.lower():
                errors.append(f"Host mismatch in llms.txt ({parsed.netloc} != {expected_host}): {url}")
        if url in seen_urls:
            warnings.append(f"Duplicate URL listed in llms.txt: {url}")
        seen_urls.add(url)
        if not desc:
            warnings.append(f"Missing one-line description for '{title}'")

    if link_count == 0:
        errors.append("llms.txt contains zero Markdown link entries")

    if UNVERIFIED_CLAIM_RE.search(text):
        errors.append("llms.txt contains unverified latency or ranking-guarantee phrasing")

    return {
        "passed": len(errors) == 0,
        "link_count": link_count,
        "errors": errors,
        "warnings": warnings,
    }


def audit_robots_txt(robots_text: str) -> dict[str, Any]:
    rules: dict[str, list[tuple[str, str]]] = {}
    current_agents: list[str] = []
    seen_directive = False

    for raw in robots_text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            seen_directive = False
            continue
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        key = k.strip().lower()
        val = v.strip()
        if key == "user-agent":
            if seen_directive:
                current_agents = []
                seen_directive = False
            ag = val.lower()
            if ag:
                current_agents.append(ag)
                rules.setdefault(ag, [])
        elif key in ("allow", "disallow") and current_agents:
            seen_directive = True
            for ag in current_agents:
                rules[ag].append((key, val))

    blocked: list[str] = []
    statuses: dict[str, str] = {}
    for bot in CRITICAL_AI_BOTS:
        grp = bot.lower() if bot.lower() in rules else ("*" if "*" in rules else None)
        if grp is None:
            statuses[bot] = "ALLOWED"
            continue
        best_allow = -1
        best_disallow = -1
        for d, p in rules[grp]:
            if d == "disallow" and p == "":
                continue
            if p == "/":
                if d == "allow":
                    best_allow = max(best_allow, len(p))
                else:
                    best_disallow = max(best_disallow, len(p))
        if best_disallow > best_allow:
            statuses[bot] = "DISALLOWED"
            blocked.append(bot)
        else:
            statuses[bot] = "ALLOWED"

    return {
        "passed": len(blocked) == 0,
        "blocked_bots": blocked,
        "bot_statuses": statuses,
    }


def audit_html_dir(dist_dir: Path) -> dict[str, Any]:
    pages: list[dict[str, Any]] = []
    for fp in sorted(dist_dir.rglob("*.html")):
        raw = fp.read_text(encoding="utf-8", errors="replace")
        parser = _HeadingLeadParser()
        parser.feed(raw)
        parser.close()
        lead = next((p for p in parser.paragraphs if len(p.split()) >= 10), "")
        issues: list[str] = []
        if not parser.h1s:
            issues.append("missing_h1")
        if not lead:
            issues.append("missing_substantive_lead_paragraph")
        if not parser.canonical.startswith("https://"):
            issues.append("missing_https_canonical")
        if UNVERIFIED_CLAIM_RE.search(raw):
            issues.append("unverified_speed_or_ranking_claim")
        pages.append(
            {
                "path": str(fp.relative_to(dist_dir)).replace("\\", "/"),
                "h1": parser.h1s[0] if parser.h1s else None,
                "has_lead_answer": bool(lead),
                "has_https_canonical": parser.canonical.startswith("https://"),
                "issues": issues,
            }
        )
    return {
        "total_html_pages": len(pages),
        "pages_with_issues": sum(1 for p in pages if p["issues"]),
        "pages": pages,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Offline llms.txt, robots.txt AI crawler, and HTML lead checker.")
    parser.add_argument("--dist", type=Path, default=None)
    parser.add_argument("--llms", type=Path, default=None)
    parser.add_argument("--robots", type=Path, default=None)
    parser.add_argument("--expected-host", type=str, default=None)
    parser.add_argument("--json", action="store_true", dest="print_json")
    args = parser.parse_args(argv)

    if not args.dist and not args.llms and not args.robots:
        sys.stderr.write("[check_llms_geo] Provide at least one of --dist, --llms, or --robots\n")
        return 2

    out: dict[str, Any] = {}
    failed = False

    if args.llms:
        if not args.llms.exists():
            sys.stderr.write(f"[check_llms_geo] llms.txt not found: {args.llms}\n")
            return 2
        res = validate_llms_txt(args.llms.read_text(encoding="utf-8", errors="replace"), args.expected_host)
        out["llms_txt"] = res
        if not res["passed"]:
            failed = True

    if args.robots:
        if not args.robots.exists():
            sys.stderr.write(f"[check_llms_geo] robots.txt not found: {args.robots}\n")
            return 2
        res = audit_robots_txt(args.robots.read_text(encoding="utf-8", errors="replace"))
        out["robots_txt"] = res
        if not res["passed"]:
            failed = True

    if args.dist:
        if not args.dist.exists() or not args.dist.is_dir():
            sys.stderr.write(f"[check_llms_geo] dist dir not found: {args.dist}\n")
            return 2
        res = audit_html_dir(args.dist)
        out["html_audit"] = res
        if any("unverified_speed_or_ranking_claim" in p["issues"] for p in res["pages"]):
            failed = True

    if args.print_json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        parts = []
        if "llms_txt" in out:
            parts.append(f"llms={'PASS' if out['llms_txt']['passed'] else 'FAIL'}({out['llms_txt']['link_count']})")
        if "robots_txt" in out:
            parts.append(f"robots={'PASS' if out['robots_txt']['passed'] else 'FAIL'}(blocked={len(out['robots_txt']['blocked_bots'])})")
        if "html_audit" in out:
            parts.append(f"html={out['html_audit']['total_html_pages']}(issues={out['html_audit']['pages_with_issues']})")
        print("[check_llms_geo] " + " ".join(parts))

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
