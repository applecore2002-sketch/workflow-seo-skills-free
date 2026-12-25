---
name: llms-txt-geo-architect
description: Generate and audit a clean /llms.txt index and optional /llms-full.txt companion for static sites, docs, and developer tools without drifting from the canonical sitemap.
version: 1.0.0
tier: free
license: MIT
owner: workflow-seo-geo-skills
status: ready
---

# llms-txt-geo-architect

## Purpose

Produce a plain-text, UTF-8 `/llms.txt` index (and optional `/llms-full.txt` Markdown bundle) that presents a site's canonical pages in a predictable format for AI assistants and developer tools that choose to read it. Keep it synchronized with your sitemap so outdated URLs do not linger.

## When to Use

- Launching a new documentation site, static portfolio, or developer tool hub.
- Restructuring routes across docs, guides, comparisons, or workflow templates.
- Preparing an automated build-time check to catch dead or non-canonical entries in `/llms.txt`.

## Inputs Required

- Canonical origin (single scheme and host, e.g. `https://example.com`).
- Sitemap XML or curated URL list with page `<title>` and one-line summary per URL.
- Section taxonomy (e.g. `Core Product`, `Docs`, `Guides`, `Templates`, `Changelog`).
- Optional: local HTML or Markdown source directory to build `/llms-full.txt`.

## Outputs

- `llms.txt`: UTF-8 plain text with H1 site name, one-paragraph blockquote summary, and `## Section` link lists.
- `llms-full.txt` (optional): cleaned Markdown bodies for high-value documentation pages, with nav/footer/cookie chrome removed.
- `llms-audit.json` (optional): list of dropped, redirected, non-canonical, or duplicate URLs.

## Procedure

1. Lock one canonical origin (`https://host`). Reject HTTP, staging hosts, and duplicate `www` vs apex variants.
2. Filter the candidate URL list: keep only HTTP 200, indexable, canonical pages. Exclude `noindex` pages, login walls, pagination duplicates, and thin stub pages.
3. Group kept URLs into clear H2 sections (`## Docs`, `## Guides`, `## Templates`, `## Changelog`). Put the most useful reference pages first within each section.
4. Draft the file header:
   - Line 1: `# Site Name`
   - Next block: `> One-to-two sentence factual summary stating what the site is and who it serves.`
   - Entry format: `- [Concise Page Title](https://example.com/path/): One factual sentence describing what this specific page covers.`
5. Strip marketing adjectives and unverifiable claims from every summary line. Describe scope and honest boundaries plainly.
6. If generating `llms-full.txt`, extract main content only (`<main>` or `<article>`), drop `<script>`, `<style>`, `<nav>`, `<footer>`, and cookie banners.
7. Run the companion offline validator `scripts/check_llms_geo.py` against both your `llms.txt` and built HTML directory.
8. Add generation and validation to your static build step so renamed or removed routes fail CI instead of silently drifting.

## Verification Checks

- [ ] `/llms.txt` is served as `text/plain; charset=utf-8` with no HTML tags.
- [ ] Every URL is absolute, uses `https://`, and matches the single canonical host.
- [ ] No redirecting, 404, staging, or `noindex` URL appears in the file.
- [ ] Every description line describes that specific page rather than repeating the homepage tagline.
- [ ] No unverifiable speed, ranking, or citation-rate claims appear anywhere in the file.
- [ ] Build or review step verifies parity with `sitemap.xml`.

## Failure Modes & Anti-Patterns

- Dumping all 500 sitemap URLs into `/llms.txt` (defeats the purpose of a curated index).
- Copying empty or truncated meta descriptions as entry summaries.
- Treating `/llms.txt` as a substitute for standard HTML structure, clear headings, and crawlable links (note: major search engines vary in whether they read `/llms.txt`).
- Editing `/llms.txt` manually while routes change in CI.

## Honest Scope & Boundaries

This skill organizes factual documentation cleanly for tools and crawlers that opt to consume `/llms.txt`. It does not control whether any search engine or AI system reads, indexes, or cites your site, and it makes no ranking or traffic promises.

## Quick Prompt Snippet

```text
Use the llms-txt-geo-architect skill on ./dist and sitemap.xml.
Canonical origin: https://example.com
Exclude legal, tag, and pagination routes. Write a draft to ./drafts/llms.txt
only (do not modify production files), then list every excluded URL with a reason.
```
