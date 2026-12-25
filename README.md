# Workflow SEO & GEO Skills (Free MIT Starter Pack)

Three drop-in English `SKILL.md` playbooks and three zero-dependency Python 3.12 standard-library offline check scripts for static sites, documentation hubs, and n8n workflow repos.

MIT licensed. Zero API keys. Zero network calls. Zero third-party packages.

## 3-Line Install

Copy the `skills/` folders straight into your coding agent's skills directory (or adapt each `SKILL.md` as a rule file):

```bash
git clone https://github.com/applecore2002-sketch/workflow-seo-skills-free.git
cp -R workflow-seo-skills-free/skills/* .claude/skills/      # Claude Code
# Cursor: copy into .cursor/rules/ (as .mdc) | Codex: reference from AGENTS.md
```

## Included Free Skills (MIT)

| Skill | What It Does | Companion Script |
| --- | --- | --- |
| [`internal-link-orphan-finder`](skills/internal-link-orphan-finder/SKILL.md) | Builds a directed internal link graph for static HTML to flag orphan pages, near-orphans, dead ends, and broken local targets with topical anchor suggestions. | `scripts/check_internal_links.py` |
| [`llms-txt-geo-architect`](skills/llms-txt-geo-architect/SKILL.md) | Generates and audits a canonical UTF-8 `/llms.txt` index (and optional `/llms-full.txt`) without drifting from `sitemap.xml`. | `scripts/check_llms_geo.py` |
| [`og-card-and-meta-preflight`](skills/og-card-and-meta-preflight/SKILL.md) | Checks `<title>`, meta description, canonical, robots, Open Graph, and Twitter card tags before deploy to catch missing, duplicate, or relative social tags. | — |

## Offline Python CLI Examples (Python 3.12+, Zero Dependencies)

Run directly against any built static site folder (for example `./dist`):

```bash
python3 scripts/check_internal_links.py --dist ./dist --ignore /thank-you/ --json
python3 scripts/check_llms_geo.py --dist ./dist --llms ./dist/llms.txt --robots ./dist/robots.txt --expected-host example.com
python3 scripts/check_thin_pages.py --dist ./dist --min-words 180 --strict
```

All three scripts use only the Python standard library and inspect local files read-only.

## Free Browser Tools (No Signup)

Use the companion client-side utilities directly in your browser:

- [SKILL.md Builder](https://locafact-workflow-skills.applecore-mcp.workers.dev/skill-builder/) — draft and validate `SKILL.md` frontmatter and checklists.
- [robots.txt AI Crawler Checker](https://locafact-workflow-skills.applecore-mcp.workers.dev/robots-ai-checker/) — inspect `Allow`/`Disallow` rules for common AI search and crawler user-agents.
- [llms.txt Validator](https://locafact-workflow-skills.applecore-mcp.workers.dev/llms-txt-validator/) — lint `/llms.txt` formatting, HTTPS URLs, and host consistency.

## Repository Layout

```text
workflow-seo-skills-free/
├── skills/
│   ├── internal-link-orphan-finder/SKILL.md
│   ├── llms-txt-geo-architect/SKILL.md
│   └── og-card-and-meta-preflight/SKILL.md
├── scripts/
│   ├── check_internal_links.py
│   ├── check_llms_geo.py
│   └── check_thin_pages.py
├── tests/
│   └── smoke_test.py
├── LICENSE
└── README.md
```

## Self-Check

```bash
python3 -B -X utf8 tests/smoke_test.py
```

## Honest Scope & Boundaries

- Local static-file inspection and plain Markdown playbooks only — no dashboard, no cloud uploads, no tracking cookies, and no automatic edits.
- Checks link structure, duplicate text overlap, `/llms.txt` formatting, `robots.txt` directives, and HTML metadata hygiene.
- Makes no promises about search engine rankings, indexing speed, traffic, or AI citation rates.

## Optional Pro Pack

Optional Pro Pack (9 additional skills, `$19` early bird / `$29` standard one-time) at https://locafact-workflow-skills.applecore-mcp.workers.dev/

## License

[MIT License](LICENSE)
