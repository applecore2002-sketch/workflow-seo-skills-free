---
name: og-card-and-meta-preflight
description: Audit HTML title, meta description, canonical, Open Graph, and Twitter card tags across a static site or launch folder before deployment to catch missing, duplicate, or relative social tags.
version: 1.0.0
tier: free
license: MIT
owner: workflow-seo-geo-skills
status: ready
---

# og-card-and-meta-preflight

## Purpose

Catch broken link previews, missing canonical links, duplicate titles, and accidental `noindex` directives before publishing a release or sharing a URL on social platforms and developer chats.

## When to Use

- Before launching a new landing page, blog post, or documentation section.
- After editing a shared HTML `<head>` template or static site generator layout.
- When shared links display blank titles, wrong thumbnails, or mismatched descriptions.

## Inputs Required

- Built HTML files (e.g. `./dist/**/*.html`) or rendered `<head>` snippets.
- Canonical production origin (e.g. `https://example.com`).
- Optional: expected Open Graph image dimensions (typically `1200x630` for landscape cards) and local asset paths.

## Outputs

- `meta-preflight.csv`: `path, check_name, status (PASS|WARN|FAIL), actual_value, fix_note`.
- `head-summary.md`: concise list of duplicate titles, duplicate descriptions, missing canonicals, and broken or relative OG image URLs.

## Procedure

1. Extract `<title>`, `<meta name="description">`, `<link rel="canonical">`, `<meta name="robots">`, all `og:*` properties, and all `twitter:*` tags from each built HTML page.
2. Verify uniqueness and cardinality: every indexable page must have exactly one `<title>`, one meta description, and one canonical link.
3. Check length guidance without truncating meaning:
   - `<title>`: aim for ~45–65 characters so key terms stay visible.
   - `<meta name="description">`: aim for ~120–160 characters stating the page's concrete contents.
4. Check canonical hygiene: canonical must be absolute (`https://`), point to the canonical production host (never `localhost` or preview domains), and match the page's own route.
5. Check social card fields: `og:title`, `og:description`, `og:url`, `og:type`, and `twitter:card` should all be present. If `og:image` is set, confirm it is an absolute HTTPS URL (relative paths fail on most parsers) and note declared `og:image:width`/`og:image:height`.
6. Flag accidental `noindex` or `nofollow` directives on pages listed in `sitemap.xml`.
7. Check copy hygiene: flag placeholder text (`TBD`, `Lorem ipsum`, `Untitled`) and unverifiable superlatives or synthetic speed claims.
8. Report findings cleanly without mutating production HTML automatically.

## Verification Checks

- [ ] Zero duplicate `<title>` values across indexable pages.
- [ ] Zero duplicate `<meta name="description">` values across indexable pages.
- [ ] Every canonical link is absolute HTTPS and matches the final production origin.
- [ ] Zero accidental `noindex` tags on pages intended for search discovery.
- [ ] Any declared `og:image` or `twitter:image` uses an absolute HTTPS URL, not a relative path.
- [ ] Output is report-only unless the user approves applying specific fixes.

## Failure Modes & Anti-Patterns

- Using relative paths like `/images/og.png` in `og:image` (many messaging clients ignore them).
- Copying the homepage `<title>` and `<meta name="description">` onto every subpage.
- Leaving preview deployment URLs (`*.pages.dev` or `localhost`) inside canonical tags meant for a custom domain.
- Stuffing keywords into `<title>` until it reads unnaturally to humans.

## Honest Scope & Boundaries

This skill verifies static `<head>` metadata completeness and hygiene before deploy. Social platforms cache previews independently and may still refresh on their own schedule after a fix; clean tags do not guarantee specific click-through rates or search placement.

## Quick Prompt Snippet

```text
Use the og-card-and-meta-preflight skill on ./dist with canonical origin
https://example.com. List every missing, duplicate, relative, or placeholder
head tag in a PASS/WARN/FAIL table, without editing the HTML files.
```
