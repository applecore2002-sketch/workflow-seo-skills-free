---
name: internal-link-orphan-finder
description: Build a directed internal link graph for a static or templated site to find orphan pages, near-orphans, dead ends, and broken local targets with concrete anchor suggestions.
version: 1.0.0
tier: free
license: MIT
owner: workflow-seo-geo-skills
status: ready
---

# internal-link-orphan-finder

## Purpose

Map how internal pages actually link to one another so important guides, integration pages, and templates are reachable from core navigation and related content rather than stranded with zero inbound links.

## When to Use

- After publishing a batch of programmatic pages, guides, or n8n workflow docs.
- After renaming folders or changing trailing-slash conventions on a static site.
- During a pre-launch crawl audit to eliminate broken internal hrefs and dead-end pages.

## Inputs Required

- Built static HTML directory (e.g. `./dist`) or a full crawl export containing source URL, target URL, anchor text, and HTTP status.
- Optional: `sitemap.xml` URL list for reconciling sitemap-only pages against crawled links.
- Explicit exclusion list for intentionally unlinked utility pages (e.g. `/privacy/`, `/thank-you/`, error pages).

## Outputs

- `link-graph-report.json`: per-URL inbound count, outbound count, depth estimate, and issue classifications.
- `link-fixes.csv`: `target_url, issue_type, inbound, outbound, candidate_source, suggested_anchor, reason`.

## Procedure

1. Normalize every internal URL before building edges: strip `#fragments` and tracking query parameters, unify trailing-slash style, and drop `mailto:`, `tel:`, and external hosts.
2. Ignore `rel="nofollow"` and redirect-only stub pages when counting editorial inbound links.
3. Build the directed adjacency graph (`source -> set(targets)`) and run a breadth-first walk from `/` to record minimum click depth.
4. Classify each page:
   - `orphan`: 0 inbound links (excluding `/`).
   - `near-orphan`: exactly 1 inbound link (often buried in a single footer or archive).
   - `dead-end`: 0 internal outbound links back to the site.
   - `broken-local`: href resolves to a missing file inside the static build directory.
5. Reconcile against `sitemap.xml`: flag URLs present in the sitemap with 0 inbound links, and internal links pointing to URLs missing from the sitemap.
6. For each `orphan` or `near-orphan`, pick 1–2 candidate source pages that share concrete topic tokens (from `<title>`, `<h1>`, or URL slug) and have room for a natural contextual link.
7. Write descriptive anchor text stating what the linked page solves (e.g. "Airtable to OG card workflow template"), never "click here" or "read more".
8. Re-run `scripts/check_internal_links.py` after edits to verify counts actually changed.

## Verification Checks

- [ ] Root `/` is excluded from orphan alerts.
- [ ] All intentionally unlinked utility/legal pages are explicitly listed rather than silently ignored.
- [ ] Zero `broken-local` links remain across the built output directory.
- [ ] Every suggested source page is topically related to the target page.
- [ ] Anchor text is descriptive and free of generic filler phrases.
- [ ] Re-run after applying edits confirms inbound count increased for every fixed URL.

## Failure Modes & Anti-Patterns

- Counting header/footer sitewide links as proof that a deep guide has editorial context (track body links separately when possible).
- Treating trailing-slash variants (`/guide` vs `/guide/`) as two distinct nodes in the graph.
- Adding irrelevant cross-links purely to lower the orphan counter.
- Running the script against raw JSX/Markdown templates instead of the final built HTML.

## Honest Scope & Boundaries

This skill finds structural link gaps and broken local paths inside your own build artifacts. It cannot force crawlers to discover or prioritize pages, and it makes no promises about indexing timing or search positions.

## Quick Prompt Snippet

```text
Use the internal-link-orphan-finder skill on ./dist.
Run scripts/check_internal_links.py --dist ./dist --json, then produce a
prioritized Markdown fix table pairing each orphan or near-orphan page with
topically related source pages and natural anchor text. Do not edit files yet.
```
